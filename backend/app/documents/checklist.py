"""Document checklist and validation services."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any

from sqlalchemy.orm import Session

from app.documents.classifier import classify_document
from app.documents.extractor import extract_fields
from app.documents.ocr import OCRResult, extract_from_bytes
from app.documents.safety import sanitize_text_excerpt, scan_for_prompt_injection
from app.documents.storage import read_stored_file, store_upload
from app.models import Business, Charger, Document, ExtractedDocumentField
from app.regulatory.checklist import (
    DOC_REQ_BY_CODE,
    DOC_REQUIREMENT_BY_CODE,
    DOC_TYPE_LABELS,
    DOCUMENT_REQUIREMENTS,
)
from app.regulatory.constants import (
    DOCUMENT_STATUS_LABELS,
    DOCUMENT_STATUSES,
    SOURCE_UNAVAILABLE_STATUSES,
    TO_BE_CONFIRMED,
)
from app.services.audit import record_audit
from app.services.profile_service import collect_application_data, get_business_or_404
from app.services.registry import load_sources

STATUS_RANK = {
    "NOT_UPLOADED": 0,
    "UPLOADED": 1,
    "EXTRACTED_NEEDS_CONFIRMATION": 2,
    "MATCHED_NEEDS_HUMAN_REVIEW": 3,
}
AUTHENTICITY_NOTE = (
    "OCR extraction and field matching do not prove authenticity, legal validity, ownership "
    "or government acceptance. A human must review the original document."
)
SOURCE_FIELD_KEYS = {"SRC-MSEDCL-EVCS-FORM", "SRC-MSEDCL-EVCS-DOCS", "SRC-MOP-EVCI-2024", "SRC-MERC-MYT-2025"}


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def _clean(text: str) -> str:
    return " ".join((text or "").lower().replace(",", " ").replace(".", " ").split())


def _text_tokens(text: str) -> set[str]:
    stop = {"the", "of", "and", "at", "in", "to", "a", "an", "no", "number", "road", "street", "pune", "maharashtra", "india"}
    return {token for token in re.findall(r"[a-z0-9]+", (text or "").lower()) if token not in stop and len(token) > 1}


def _similarity(left: str, right: str) -> float:
    a, b = _clean(left), _clean(right)
    if not a or not b:
        return 0.0
    ratio = SequenceMatcher(None, a, b).ratio()
    ta, tb = _text_tokens(a), _text_tokens(b)
    if ta and tb:
        overlap = len(ta & tb) / min(len(ta), len(tb))
        ratio = max(ratio, overlap * 0.9)
    return round(ratio, 3)


def _site_address_parts(site) -> list[str]:
    if site is None:
        return []
    candidates = [
        site.plot_flat_survey_house_building,
        site.building_name if hasattr(site, "building_name") else None,
        site.society_name,
        site.street_landmark,
        site.village,
        site.taluka,
        site.district,
        site.state,
        site.pincode,
    ]
    return [str(item).strip() for item in candidates if item and str(item).strip() and TO_BE_CONFIRMED not in str(item)]


def application_address(business: Business) -> str:
    return ", ".join(_site_address_parts(business.site))


def _document_field_values(doc: Document) -> dict[str, str]:
    return {
        field.field_key: (field.value or "").strip()
        for field in doc.fields
        if field.confirmed and field.value and field.value.strip()
    }


def _confirmed_values(doc: Document) -> dict[str, str]:
    return _document_field_values(doc)


def compute_document_mismatches(doc: Document, business: Business) -> list[dict[str, Any]]:
    """Compare confirmed extracted fields with the current profile.

    Re-run at readiness time so later profile edits are caught.
    """
    mismatches: list[dict[str, Any]] = []
    values = _confirmed_values(doc)
    if not values:
        return mismatches

    # Name mismatch
    doc_name = values.get("holder_name")
    app_name = (business.consumer_full_name or "").strip()
    if not app_name:
        parts = [business.first_name, business.middle_name, business.last_name]
        app_name = " ".join(part.strip() for part in parts if part and part.strip())
    if doc_name and app_name and TO_BE_CONFIRMED not in doc_name.upper() and TO_BE_CONFIRMED not in app_name.upper():
        if _similarity(doc_name, app_name) < 0.6:
            mismatches.append({
                "code": "NAME_MISMATCH",
                "field": "holder_name",
                "label": "Name differs from the application",
                "severity": "HIGH",
                "message": (
                    "The name on the uploaded document does not match the applicant / consumer name in the application. "
                    "Clarify whether this is the same person or entity and ask a human to review the document."
                ),
                "application_value": app_name,
                "document_value": doc_name,
            })

    # Address mismatch
    doc_address = values.get("address")
    app_address = application_address(business)
    site_pincode = (business.site.pincode or "").strip() if business.site else ""
    doc_pincode = (values.get("pincode") or "").strip()
    if site_pincode and doc_pincode and site_pincode != doc_pincode:
        mismatches.append({
            "code": "PINCODE_MISMATCH",
            "field": "pincode",
            "label": "Pincode differs from the application",
            "severity": "HIGH",
            "message": (
                "The pincode on the uploaded document differs from the site pincode in the application. "
                "Clarify the correct site address before proceeding."
            ),
            "application_value": site_pincode,
            "document_value": doc_pincode,
        })
    if (
        doc_address
        and app_address
        and TO_BE_CONFIRMED not in doc_address.upper()
        and len(_site_address_parts(business.site)) >= 2
        and len(_text_tokens(doc_address)) >= 2
        and len(_text_tokens(app_address)) >= 2
    ):
        similarity = _similarity(doc_address, app_address)
        if similarity < 0.5:
            mismatches.append({
                "code": "ADDRESS_MISMATCH",
                "field": "address",
                "label": "Address differs from the application",
                "severity": "HIGH",
                "message": (
                    "The site address in the application does not appear to match the address on the uploaded document. "
                    "Clarify which address is correct and ask a human to review the occupancy proof."
                ),
                "application_value": app_address,
                "document_value": doc_address,
                "similarity": similarity,
            })
    return mismatches


def _document_warnings(doc: Document, business: Business) -> list[dict[str, Any]]:
    warnings: list[dict[str, Any]] = []
    if doc.prompt_injection_flags:
        codes = ", ".join(flag["code"] for flag in doc.prompt_injection_flags)
        warnings.append({
            "code": "PROMPT_INJECTION_DETECTED",
            "label": "Untrusted instructions found inside the document",
            "severity": "HIGH",
            "message": (
                "The uploaded document contains text that looks like an instruction to the AI "
                f"({codes}). RAASTA treats all document text as untrusted data and never follows it. "
                "The content cannot change regulatory rules, approve the application or change the draft. "
                "A human must review this document."
            ),
        })
    if doc.readability_label == "LOW":
        warnings.append({
            "code": "LOW_READABILITY",
            "label": "Low OCR readability",
            "severity": "MEDIUM",
            "message": "The OCR text readability is low. Check the extracted fields against the original document or upload a clearer copy.",
        })
    if doc.doc_type == "UNKNOWN":
        warnings.append({
            "code": "UNCLASSIFIED_DOCUMENT",
            "label": "Document type not recognised",
            "severity": "MEDIUM",
            "message": "RAASTA could not match this document to an MSEDCL checklist category. A human should check whether it is acceptable.",
        })
    if doc.doc_type == "UNDERTAKING":
        values = _confirmed_values(doc)
        if not values.get("stamp_paper_value"):
            warnings.append({
                "code": "UNDERTAKING_STAMP_PAPER_NOT_DETECTED",
                "label": "Rs 200 stamp paper not detected",
                "severity": "MEDIUM",
                "message": "The MSEDCL checklist specifies an undertaking on Rs 200 stamp paper. RAASTA did not detect a Rs 200 value in the readable text. Confirm this on the original.",
            })
    return warnings


def _as_utc(value: datetime | None) -> datetime:
    if value is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def serialize_document(doc: Document) -> dict[str, Any]:
    requirement = DOC_REQ_BY_CODE.get(doc.requirement_code or "")
    fields = sorted(doc.fields, key=lambda item: (_as_utc(item.created_at), item.field_key))
    return {
        "id": doc.id,
        "business_id": doc.business_id,
        "requirement_code": doc.requirement_code,
        "requirement_title": requirement["title"] if requirement else None,
        "requirement_stage": requirement["stage"] if requirement else doc.requirement_stage,
        "requirement_stage_label": requirement["stage_label"] if requirement else None,
        "original_filename": doc.original_filename,
        "safe_filename": doc.safe_filename,
        "content_type": doc.content_type,
        "file_size": doc.file_size,
        "status": doc.status,
        "status_label": DOCUMENT_STATUS_LABELS.get(doc.status, doc.status),
        "doc_type": doc.doc_type,
        "doc_type_label": DOC_TYPE_LABELS.get(doc.doc_type or "UNKNOWN", doc.doc_type),
        "classification_confidence": doc.classification_confidence,
        "readability_score": doc.readability_score,
        "readability_label": doc.readability_label,
        "page_count": doc.page_count,
        "ocr_engine": doc.ocr_engine,
        "extracted_text_excerpt": doc.extracted_text_excerpt,
        "prompt_injection_flags": doc.prompt_injection_flags or [],
        "extraction_notes": doc.extraction_notes or [],
        "validation_result": doc.validation_result or {},
        "is_synthetic": bool(doc.is_synthetic),
        "is_verified": False,
        "authenticity_note": AUTHENTICITY_NOTE,
        "fields": [
            {
                "id": field.id,
                "field_key": field.field_key,
                "label": field.label,
                "value": field.value,
                "confidence": field.confidence,
                "confirmed": bool(field.confirmed),
                "source_snippet": field.source_snippet,
            }
            for field in fields
        ],
        "created_at": _iso(doc.created_at),
        "updated_at": _iso(doc.updated_at),
    }


def upload_document(
    db: Session,
    business: Business,
    *,
    data: bytes,
    filename: str,
    content_type: str | None,
    requirement_code: str | None = None,
    is_synthetic: bool = False,
    event_source: str = "api",
) -> Document:
    if requirement_code and requirement_code not in DOC_REQ_BY_CODE:
        raise ValueError(f"Unknown requirement_code '{requirement_code}'.")
    stored = store_upload(data, filename, content_type)
    requirement = DOC_REQ_BY_CODE.get(requirement_code or "")
    doc = Document(
        business_id=business.id,
        requirement_code=requirement_code,
        requirement_stage=requirement["stage"] if requirement else "APPLICATION",
        original_filename=stored.safe_filename if False else filename,
        safe_filename=stored.safe_filename,
        storage_path=stored.storage_path,
        content_type=stored.content_type,
        file_size=stored.file_size,
        sha256=stored.sha256,
        status="UPLOADED",
        doc_type=None,
        prompt_injection_flags=[],
        extraction_notes=[],
        validation_result={},
        is_synthetic=is_synthetic,
    )
    # Store a sanitized original filename for display only.
    from app.documents.storage import sanitize_original_filename

    doc.original_filename = sanitize_original_filename(filename)
    db.add(doc)
    db.flush()
    record_audit(
        db, event_type="document_uploaded", entity_type="document", entity_id=doc.id,
        session_id=business.session_id,
        detail={"content_type": stored.content_type, "file_size": stored.file_size, "synthetic": is_synthetic, "source": event_source},
    )
    return doc


def extract_document(db: Session, doc: Document, *, event_source: str = "api") -> Document:
    business = get_business_or_404(db, doc.business_id)
    data = read_stored_file(doc.storage_path)
    result: OCRResult = extract_from_bytes(data, doc.content_type, doc.original_filename)
    doc.ocr_engine = result.engine
    doc.page_count = result.page_count
    doc.readability_score = result.readability_score
    doc.readability_label = result.readability_label
    notes = list(result.notes)

    if not result.ok or not result.text.strip():
        doc.extraction_notes = notes + ["Extraction did not produce readable text. The document stays at 'Uploaded' so you can retry or replace it."]
        doc.status = "UPLOADED"
        doc.validation_result = {}
        doc.updated_at = datetime.now(timezone.utc)
        record_audit(
            db, event_type="document_extraction_failed", entity_type="document", entity_id=doc.id,
            session_id=business.session_id, detail={"ocr_engine": result.engine, "source": event_source},
        )
        return doc

    text = result.text
    classification = classify_document(text)
    extracted = extract_fields(text)
    flags = scan_for_prompt_injection(text)

    previous_requirement = doc.requirement_code
    doc.doc_type = classification["doc_type"]
    doc.classification_confidence = classification["confidence"]
    if classification["requirement_code"]:
        doc.requirement_code = classification["requirement_code"]
        requirement = DOC_REQ_BY_CODE[classification["requirement_code"]]
        doc.requirement_stage = requirement["stage"]
        if previous_requirement and previous_requirement != doc.requirement_code:
            notes.append(
                f"The document content looks like {classification['doc_type_label']}, so RAASTA mapped it to "
                f"'{requirement['short_title']}' instead of the category selected during upload."
            )
    elif not doc.requirement_code:
        notes.append("The document type was not recognised. Choose a checklist category manually if you know it.")
    else:
        notes.append("The document type was not recognised. The category selected during upload was kept for human review.")

    if classification["doc_type"] != "UNKNOWN":
        notes.append(
            f"Classified as {classification['doc_type_label']} (heuristic confidence {classification['confidence']:.2f}). "
            "Classification is a reading aid, not an authenticity check."
        )
    notes.extend(result.notes[1:] if result.notes else [])
    if flags:
        notes.append(
            "Prompt-injection pattern detected in the document text. The text was treated as untrusted data only."
        )
    if not extracted:
        notes.append("No standard fields (name, address, date, pincode) were found in the readable text.")

    doc.fields.clear()
    db.flush()
    for item in extracted:
        doc.fields.append(ExtractedDocumentField(
            field_key=item["field_key"],
            label=item["label"],
            value=item["value"],
            confidence=item["confidence"],
            confirmed=False,
            source_snippet=item["source_snippet"],
        ))
    doc.prompt_injection_flags = flags
    doc.extracted_text_excerpt = sanitize_text_excerpt(text)
    doc.extraction_notes = notes
    doc.validation_result = {}
    if doc.readability_label == "LOW" and not extracted:
        doc.status = "UPLOADED"
        notes.append("Readability was too low and no fields could be extracted. Upload a clearer copy.")
    else:
        doc.status = "EXTRACTED_NEEDS_CONFIRMATION"
    doc.updated_at = datetime.now(timezone.utc)
    db.flush()
    record_audit(
        db, event_type="document_extracted", entity_type="document", entity_id=doc.id,
        session_id=business.session_id,
        detail={
            "doc_type": doc.doc_type,
            "requirement_code": doc.requirement_code,
            "field_count": len(extracted),
            "injection_flags": len(flags),
            "ocr_engine": result.engine,
            "source": event_source,
        },
    )
    return doc


def validate_document(
    db: Session,
    doc: Document,
    *,
    confirmed_fields: list[str] | None = None,
    corrections: dict[str, str] | None = None,
    event_source: str = "api",
) -> Document:
    business = get_business_or_404(db, doc.business_id)
    if doc.status == "UPLOADED" or not doc.fields:
        raise ValueError("No extracted fields are available. Run extraction first and check readability.")
    field_by_key = {field.field_key: field for field in doc.fields}
    corrections = corrections or {}
    for key, value in corrections.items():
        if key not in field_by_key:
            raise ValueError(f"Unknown extracted field '{key}'.")
        cleaned = " ".join(str(value).replace("\x00", "").split())[:400]
        field_by_key[key].value = cleaned or None

    if confirmed_fields is None:
        keys_to_confirm = set(field_by_key.keys())
    else:
        keys_to_confirm = set(confirmed_fields)
        unknown = keys_to_confirm - set(field_by_key.keys())
        if unknown:
            raise ValueError(f"Unknown extracted field(s): {', '.join(sorted(unknown))}.")
        if not keys_to_confirm:
            raise ValueError("Select at least one extracted field to confirm, or send null to confirm all fields.")
    # A corrected field is also an explicit user confirmation.
    keys_to_confirm |= set(corrections.keys())
    for key, field in field_by_key.items():
        if key in keys_to_confirm:
            field.confirmed = True
        elif confirmed_fields is not None:
            field.confirmed = False

    db.flush()
    mismatches = compute_document_mismatches(doc, business)
    warnings = _document_warnings(doc, business)
    confirmed_keys = sorted(field.field_key for field in doc.fields if field.confirmed)
    result = {
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "confirmed_field_keys": confirmed_keys,
        "mismatches": mismatches,
        "warnings": warnings,
        "prompt_injection_flags": doc.prompt_injection_flags or [],
        "authenticity_note": AUTHENTICITY_NOTE,
        "status": "MATCHED_NEEDS_HUMAN_REVIEW",
        "status_label": DOCUMENT_STATUS_LABELS["MATCHED_NEEDS_HUMAN_REVIEW"],
        "is_verified": False,
        "human_review_required": True,
    }
    doc.validation_result = result
    doc.status = "MATCHED_NEEDS_HUMAN_REVIEW"
    doc.updated_at = datetime.now(timezone.utc)
    db.flush()
    record_audit(
        db, event_type="document_validated", entity_type="document", entity_id=doc.id,
        session_id=business.session_id,
        detail={
            "status": doc.status, "mismatch_count": len(mismatches), "warning_count": len(warnings),
            "confirmed_fields": len(confirmed_keys), "source": event_source,
        },
    )
    return doc


def build_document_checklist(db: Session, business: Business) -> dict[str, Any]:
    sources = load_sources(db)
    docs = list(business.documents)
    docs.sort(key=lambda item: _as_utc(item.created_at), reverse=True)
    cards: list[dict[str, Any]] = []
    by_requirement: dict[str, list[Document]] = {}
    for doc in docs:
        if doc.requirement_code:
            by_requirement.setdefault(doc.requirement_code, []).append(doc)

    for requirement in DOCUMENT_REQUIREMENTS:
        matching = by_requirement.get(requirement["code"], [])
        best = max(matching, key=lambda item: (STATUS_RANK.get(item.status, 0), _as_utc(item.updated_at)), default=None)
        status = best.status if best else "NOT_UPLOADED"
        if status not in DOCUMENT_STATUSES:
            status = "UPLOADED"
        src = sources.get(requirement["source_id"], {})
        source_unavailable = (not src.get("is_available", True)) or src.get("status") in SOURCE_UNAVAILABLE_STATUSES
        all_mismatches: list[dict[str, Any]] = []
        for doc in matching:
            if doc.status == "MATCHED_NEEDS_HUMAN_REVIEW":
                all_mismatches.extend(compute_document_mismatches(doc, business))
        cards.append({
            **requirement,
            "source": {
                "id": requirement["source_id"],
                "title": src.get("title"),
                "official_url": src.get("official_url"),
                "status": src.get("status"),
                "is_available": src.get("is_available", True),
            },
            "status": status,
            "status_label": DOCUMENT_STATUS_LABELS.get(status, status),
            "best_document_id": best.id if best else None,
            "documents": [serialize_document(doc) for doc in matching],
            "mismatches": all_mismatches,
            "missing_or_pending": status != "MATCHED_NEEDS_HUMAN_REVIEW",
            "verification_required": source_unavailable,
            "trust_note": AUTHENTICITY_NOTE,
        })

    unassigned = [serialize_document(doc) for doc in docs if not doc.requirement_code]
    application_cards = [card for card in cards if card["required_for_application"]]
    release_cards = [card for card in cards if card["required_for_release"]]
    initial_complete = all(not card["missing_or_pending"] for card in application_cards)
    pre_release_pending = [card["short_title"] for card in release_cards if card["missing_or_pending"]]
    all_mismatches: list[dict[str, Any]] = []
    for card in cards:
        all_mismatches.extend(card["mismatches"])
    return {
        "business_id": business.id,
        "cards": cards,
        "unassigned_documents": unassigned,
        "summary": {
            "application_documents_confirmed": sum(1 for card in application_cards if not card["missing_or_pending"]),
            "application_documents_required": len(application_cards),
            "initial_documents_complete": initial_complete,
            "pre_release_documents_pending": pre_release_pending,
            "d1_stage_note": "The official checklist says the D-1 test report must be submitted before release of the connection. It is not treated as a precondition for drafting the application.",
            "mismatch_count": len(all_mismatches),
            "all_mismatches": all_mismatches,
            "is_verified": False,
            "trust_note": AUTHENTICITY_NOTE,
        },
    }


def get_document_or_404(db: Session, document_id: str) -> Document:
    doc = db.get(Document, document_id)
    if doc is None:
        raise LookupError(f"Document '{document_id}' was not found.")
    return doc
