"""PDF text extraction and image OCR.

Primary path: PyMuPDF text layer for digital PDFs, then RapidOCR (ONNX) for
images and scanned PDFs. Tesseract is used only if RapidOCR is unavailable and
the tesseract binary is installed. OCR output is treated as untrusted text.
"""
from __future__ import annotations

import io
import logging
import re
import shutil
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

_RAPIDOCR_ENGINE = None
_RAPIDOCR_FAILED = False


@dataclass
class OCRResult:
    text: str
    engine: str
    page_count: int | None
    readability_score: float
    readability_label: str
    ok: bool
    notes: list[str] = field(default_factory=list)


def assess_readability(text: str, page_count: int | None = None) -> tuple[float, str]:
    """Heuristic OCR readability. Not a legal or authenticity assessment."""
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    length = len(cleaned)
    pages = max(1, page_count or 1)
    chars_per_page = length / pages
    if length == 0:
        return 0.0, "LOW"
    alnum = sum(1 for ch in cleaned if ch.isalnum())
    printable = sum(1 for ch in cleaned if ch.isprintable())
    density = min(1.0, chars_per_page / 180.0)
    quality = (alnum / length) * 0.6 + (printable / length) * 0.4
    score = round(max(0.0, min(1.0, density * 0.6 + quality * 0.4)), 2)
    if length < 25:
        return round(min(score, 0.2), 2), "LOW"
    if score >= 0.62:
        return score, "HIGH"
    if score >= 0.38:
        return score, "MEDIUM"
    return score, "LOW"


def _get_rapidocr():
    global _RAPIDOCR_ENGINE, _RAPIDOCR_FAILED
    if _RAPIDOCR_ENGINE is not None or _RAPIDOCR_FAILED:
        return _RAPIDOCR_ENGINE
    try:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore

        _RAPIDOCR_ENGINE = RapidOCR()
        logger.info("RapidOCR engine initialised")
    except Exception as exc:  # pragma: no cover - optional dependency
        _RAPIDOCR_FAILED = True
        logger.warning("RapidOCR unavailable: %s", exc.__class__.__name__)
    return _RAPIDOCR_ENGINE


def _rapidocr_image(image) -> tuple[str, list[str]]:
    engine = _get_rapidocr()
    if engine is None:
        return "", ["RapidOCR is not available in this environment."]
    try:
        import numpy as np  # type: ignore

        array = np.array(image.convert("RGB"))
        result, _elapse = engine(array)
    except Exception as exc:
        return "", [f"OCR engine failed: {exc.__class__.__name__}."]
    if not result:
        return "", ["OCR engine found no readable text."]
    lines: list[str] = []
    scores: list[float] = []
    for item in result:
        try:
            _box, text, score = item[0], item[1], item[2]
        except Exception:
            continue
        if text and str(text).strip():
            lines.append(str(text).strip())
            try:
                scores.append(float(score))
            except (TypeError, ValueError):
                pass
    notes = []
    if scores:
        notes.append(f"OCR mean confidence {sum(scores) / len(scores):.2f}.")
    return "\n".join(lines), notes


def _tesseract_available() -> bool:
    return shutil.which("tesseract") is not None


def _tesseract_image(image) -> tuple[str, list[str]]:
    if not _tesseract_available():
        return "", ["Tesseract binary is not installed."]
    try:
        import pytesseract  # type: ignore

        text = pytesseract.image_to_string(image)
        return text.strip(), ["Tesseract OCR used."]
    except Exception as exc:
        return "", [f"Tesseract OCR failed: {exc.__class__.__name__}."]


def _ocr_image(image) -> tuple[str, str, list[str]]:
    text, notes = _rapidocr_image(image)
    if text.strip():
        return text, "rapidocr", notes
    tess_text, tess_notes = _tesseract_image(image)
    if tess_text.strip():
        return tess_text, "tesseract", notes + tess_notes
    return "", "unavailable", notes + tess_notes


def extract_from_bytes(data: bytes, content_type: str, filename: str = "") -> OCRResult:
    is_pdf = data[:5] == b"%PDF-" or content_type == "application/pdf" or filename.lower().endswith(".pdf")
    notes: list[str] = []
    if is_pdf:
        try:
            import pymupdf  # type: ignore

            doc = pymupdf.open(stream=data, filetype="pdf")
            page_count = doc.page_count
            text_parts = [page.get_text("text") or "" for page in doc]
            text = "\n".join(text_parts).strip()
            compact_len = len(re.sub(r"\s+", "", text))
            if compact_len >= max(30, 40 * max(1, page_count)):
                score, label = assess_readability(text, page_count)
                return OCRResult(
                    text=text, engine="pymupdf_text", page_count=page_count,
                    readability_score=score, readability_label=label, ok=True,
                    notes=[f"Extracted the PDF text layer across {page_count} page(s). No OCR needed."],
                )
            # Scanned PDF: rasterise up to 4 pages and OCR.
            notes.append("PDF text layer was empty or very small; used OCR on rendered pages.")
            ocr_parts: list[str] = []
            engines: set[str] = set()
            from PIL import Image  # type: ignore

            for index, page in enumerate(doc):
                if index >= 4:
                    notes.append("OCR stopped after 4 pages. Review the full document manually.")
                    break
                pix = page.get_pixmap(dpi=200)
                image = Image.open(io.BytesIO(pix.tobytes("png")))
                page_text, engine, page_notes = _ocr_image(image)
                engines.add(engine)
                for note in page_notes:
                    if note not in notes:
                        notes.append(note)
                if page_text:
                    ocr_parts.append(page_text)
            doc.close()
            combined = "\n".join(ocr_parts).strip()
            score, label = assess_readability(combined, page_count)
            engine_name = "+".join(sorted(engines)) if engines else "unavailable"
            if not combined:
                return OCRResult(
                    text="", engine=engine_name, page_count=page_count, readability_score=score,
                    readability_label=label, ok=False,
                    notes=notes + ["OCR could not read text from this PDF. Try a clearer scan."],
                )
            return OCRResult(
                text=combined, engine=engine_name, page_count=page_count,
                readability_score=score, readability_label=label, ok=True, notes=notes,
            )
        except Exception as exc:
            logger.info("PDF extraction error: %s", exc.__class__.__name__)
            return OCRResult(
                text="", engine="pdf_error", page_count=None, readability_score=0.0,
                readability_label="LOW", ok=False,
                notes=[f"Could not read the PDF ({exc.__class__.__name__}). Check that the file is not damaged or password-protected."],
            )

    # Image upload
    try:
        from PIL import Image  # type: ignore

        image = Image.open(io.BytesIO(data))
        image.load()
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        text, engine, ocr_notes = _ocr_image(image)
        notes.extend(ocr_notes)
        score, label = assess_readability(text, 1)
        if not text.strip():
            return OCRResult(
                text="", engine=engine, page_count=1, readability_score=score, readability_label=label,
                ok=False, notes=notes + ["OCR could not read text from this image. Upload a sharper, well-lit scan."],
            )
        return OCRResult(
            text=text, engine=engine, page_count=1, readability_score=score,
            readability_label=label, ok=True, notes=notes,
        )
    except Exception as exc:
        return OCRResult(
            text="", engine="image_error", page_count=1, readability_score=0.0,
            readability_label="LOW", ok=False,
            notes=[f"Could not read the image ({exc.__class__.__name__}). Upload a valid PDF, JPG or PNG."],
        )


def available_engines() -> dict[str, bool]:
    import importlib.util

    rapid_ok = _RAPIDOCR_ENGINE is not None or (
        not _RAPIDOCR_FAILED and importlib.util.find_spec("rapidocr_onnxruntime") is not None
    )
    return {
        "pdf_text_layer": True,
        "rapidocr": rapid_ok,
        "tesseract": _tesseract_available(),
    }
