"""PDF exports for the application draft and readiness report.

Every page carries a draft-only or not-an-approval notice. Fonts fall back to
Helvetica if the optional Noto font files are absent.
"""
from __future__ import annotations

import io
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.regulatory.constants import (
    DRAFT_BANNER,
    NOT_APPROVAL_DISCLAIMER,
    OFFICIAL_APPLICATION_URL,
    TO_BE_CONFIRMED,
)
from app.regulatory.fields import (
    DECLARATION_SOURCE_NOTE,
    DECLARATION_TEXT,
    FIELD_SPECS,
    SECTION_LABELS,
)

NAVY = colors.HexColor("#0B1F33")
TEAL = colors.HexColor("#0E7C6B")
AMBER = colors.HexColor("#B45309")
RED = colors.HexColor("#B91C1C")
SLATE = colors.HexColor("#475569")
LIGHT = colors.HexColor("#F1F5F8")
MINT = colors.HexColor("#E6F4F0")
BORDER = colors.HexColor("#D7DEE5")
WHITE = colors.white

FONT_REGULAR = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FONT_ITALIC = "Helvetica-Oblique"
_FONTS_REGISTERED = False


def _register_fonts() -> None:
    global FONT_REGULAR, FONT_BOLD, FONT_ITALIC, _FONTS_REGISTERED
    if _FONTS_REGISTERED:
        return
    _FONTS_REGISTERED = True
    candidates = [
        (Path(__file__).resolve().parents[1] / "assets" / "fonts" / "NotoSans-Regular.ttf",
         Path(__file__).resolve().parents[1] / "assets" / "fonts" / "NotoSans-Bold.ttf"),
        (Path("C:/Windows/Fonts/NotoSans-Regular.ttf"), Path("C:/Windows/Fonts/NotoSans-Bold.ttf")),
        (Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")),
    ]
    for regular, bold in candidates:
        try:
            if regular.exists() and bold.exists():
                pdfmetrics.registerFont(TTFont("RaastaSans", str(regular)))
                pdfmetrics.registerFont(TTFont("RaastaSans-Bold", str(bold)))
                FONT_REGULAR = "RaastaSans"
                FONT_BOLD = "RaastaSans-Bold"
                FONT_ITALIC = "RaastaSans"
                break
        except Exception:
            continue


def _styles() -> dict[str, ParagraphStyle]:
    _register_fonts()
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("RaastaTitle", parent=base["Title"], fontName=FONT_BOLD, fontSize=20, leading=24, textColor=NAVY, alignment=TA_LEFT, spaceAfter=4),
        "subtitle": ParagraphStyle("RaastaSubtitle", parent=base["Normal"], fontName=FONT_REGULAR, fontSize=10.5, leading=14.5, textColor=SLATE, spaceAfter=6),
        "h1": ParagraphStyle("RaastaH1", parent=base["Heading1"], fontName=FONT_BOLD, fontSize=14, leading=18, textColor=NAVY, spaceBefore=12, spaceAfter=6),
        "h2": ParagraphStyle("RaastaH2", parent=base["Heading2"], fontName=FONT_BOLD, fontSize=11.5, leading=15, textColor=NAVY, spaceBefore=8, spaceAfter=4),
        "body": ParagraphStyle("RaastaBody", parent=base["BodyText"], fontName=FONT_REGULAR, fontSize=9.3, leading=13, textColor=colors.HexColor("#16202C"), spaceAfter=4),
        "small": ParagraphStyle("RaastaSmall", parent=base["BodyText"], fontName=FONT_REGULAR, fontSize=8, leading=10.5, textColor=SLATE),
        "small_bold": ParagraphStyle("RaastaSmallBold", parent=base["BodyText"], fontName=FONT_BOLD, fontSize=8, leading=10.5, textColor=NAVY),
        "label": ParagraphStyle("RaastaLabel", parent=base["BodyText"], fontName=FONT_BOLD, fontSize=8.8, leading=12, textColor=NAVY),
        "value": ParagraphStyle("RaastaValue", parent=base["BodyText"], fontName=FONT_REGULAR, fontSize=8.8, leading=12, textColor=colors.HexColor("#16202C")),
        "missing": ParagraphStyle("RaastaMissing", parent=base["BodyText"], fontName=FONT_BOLD, fontSize=8.4, leading=11.5, textColor=AMBER),
        "banner": ParagraphStyle("RaastaBanner", parent=base["Normal"], fontName=FONT_BOLD, fontSize=10, leading=13, textColor=WHITE, alignment=TA_LEFT),
        "banner_small": ParagraphStyle("RaastaBannerSmall", parent=base["Normal"], fontName=FONT_REGULAR, fontSize=8, leading=10.5, textColor=WHITE),
        "link": ParagraphStyle("RaastaLink", parent=base["BodyText"], fontName=FONT_REGULAR, fontSize=8.3, leading=11, textColor=TEAL, wordWrap="CJK"),
    }


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text)).replace("\n", "<br/>"), style)


def _p_markup(markup: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(markup, style)


class _NumberedCanvas:
    """Adds page numbers and the persistent banner to each page."""

    def __init__(self, *args, banner: str = DRAFT_BANNER, footer: str = NOT_APPROVAL_DISCLAIMER, **kwargs):
        from reportlab.pdfgen import canvas as _canvas

        self._banner = banner
        self._footer = footer
        self._buf = io.BytesIO()
        self._canvas = _canvas.Canvas(self._buf, pagesize=A4)
        self._saved = []

    # SimpleDocTemplate calls the canvasmaker with (filename, pagesize=...).
    def __new__(cls, *args, **kwargs):
        from reportlab.pdfgen import canvas as _canvas

        banner = kwargs.pop("banner", DRAFT_BANNER)
        footer = kwargs.pop("footer", NOT_APPROVAL_DISCLAIMER)
        obj = _canvas.Canvas(*args, **kwargs)

        def _on_page(canv, doc):
            width, height = A4
            canv.saveState()
            canv.setFillColor(NAVY)
            canv.rect(0, height - 22 * mm, width, 22 * mm, stroke=0, fill=1)
            canv.setFillColor(WHITE)
            canv.setFont("Helvetica-Bold", 9.5)
            canv.drawString(18 * mm, height - 12.5 * mm, "RAASTA  |  Regulatory Assistance & Smart Trade Access")
            canv.setFont("Helvetica-Bold", 8.5)
            canv.drawRightString(width - 18 * mm, height - 12.5 * mm, banner)
            canv.setFont("Helvetica", 7.3)
            canv.setFillColor(colors.HexColor("#D5DEE7"))
            canv.drawString(18 * mm, height - 17.5 * mm, "Your voice. Your business. Your way through regulation.")
            canv.setStrokeColor(BORDER)
            canv.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
            canv.setFillColor(SLATE)
            canv.setFont("Helvetica", 7)
            canv.drawString(18 * mm, 10 * mm, footer[:150])
            canv.drawRightString(width - 18 * mm, 10 * mm, f"Page {doc.page}")
            canv.restoreState()

        # Monkey-patch showPage to run the page decoration first.
        original_show_page = obj.showPage

        def show_page():
            _on_page(obj, obj._doc)  # type: ignore[attr-defined]
            original_show_page()

        obj.showPage = show_page
        return obj


def _doc_template(buffer: io.BytesIO, title: str, banner: str, footer: str) -> SimpleDocTemplate:
    _register_fonts()

    def make_canvas(*args, **kwargs):
        from reportlab.pdfgen import canvas as _canvas

        canv = _canvas.Canvas(*args, **kwargs)
        width, height = A4
        original_show = canv.showPage

        def decorate():
            canv.saveState()
            canv.setFillColor(NAVY)
            canv.rect(0, height - 22 * mm, width, 22 * mm, stroke=0, fill=1)
            canv.setFillColor(WHITE)
            canv.setFont("Helvetica-Bold", 9.5)
            canv.drawString(18 * mm, height - 12.5 * mm, "RAASTA  |  Regulatory Assistance & Smart Trade Access")
            canv.setFont("Helvetica-Bold", 8.5)
            canv.drawRightString(width - 18 * mm, height - 12.5 * mm, banner)
            canv.setFont("Helvetica", 7.3)
            canv.setFillColor(colors.HexColor("#D5DEE7"))
            canv.drawString(18 * mm, height - 17.5 * mm, "Your voice. Your business. Your way through regulation.")
            canv.setStrokeColor(BORDER)
            canv.line(18 * mm, 14 * mm, width - 18 * mm, 14 * mm)
            canv.setFillColor(SLATE)
            canv.setFont("Helvetica", 6.8)
            canv.drawString(18 * mm, 10 * mm, footer[:170])
            canv.drawRightString(width - 18 * mm, 10 * mm, f"Page {canv.getPageNumber()}")
            canv.restoreState()

        original_show_page = canv.showPage

        def show_page():
            decorate()
            original_show_page()

        canv.showPage = show_page
        return canv

    return SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=28 * mm, bottomMargin=20 * mm, title=title, author="RAASTA",
        subject=banner, creator="RAASTA", canvasmaker=make_canvas,
    )


def _banner_table(title: str, subtitle: str, color: colors.Color, styles) -> Table:
    table = Table(
        [[_p(title, styles["banner"])], [_p(subtitle, styles["banner_small"])]],
        colWidths=[174 * mm],
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), color),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def _kv_table(rows: list[tuple[str, Any, bool]], styles, col_widths=(54 * mm, 120 * mm)) -> Table:
    data = []
    for label, value, is_missing in rows:
        value_style = styles["missing"] if is_missing else styles["value"]
        display = TO_BE_CONFIRMED if is_missing else str(value)
        data.append([_p(label, styles["label"]), _p(display, value_style)])
    table = Table(data, colWidths=list(col_widths), repeatRows=0)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table


def _format_value(key: str, value: Any) -> Any:
    if value is None or value == "":
        return TO_BE_CONFIRMED
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if key == "chargers":
        if not isinstance(value, list) or not value:
            return TO_BE_CONFIRMED
        lines = []
        for row in value:
            qty = row.get("quantity") if isinstance(row, dict) else None
            charger_type = row.get("charger_type") if isinstance(row, dict) else str(row)
            description = row.get("other_description") if isinstance(row, dict) else None
            line = f"{charger_type}: {qty if qty is not None else TO_BE_CONFIRMED}"
            if description:
                line += f" ({description})"
            lines.append(line)
        return "\n".join(lines)
    if isinstance(value, list):
        return ", ".join(str(item) for item in value) if value else TO_BE_CONFIRMED
    return value


def _field_is_missing(key: str, value: Any) -> bool:
    if key == "declaration_accepted":
        return value is not True
    if key == "chargers":
        if not isinstance(value, list) or not value:
            return True
        return not any(isinstance(row, dict) and row.get("quantity") not in (None, 0, "") for row in value)
    if isinstance(value, list):
        return len(value) == 0
    if isinstance(value, bool):
        return False
    return value is None or (isinstance(value, str) and not value.strip())


def build_application_pdf(draft: dict[str, Any], business: dict[str, Any]) -> bytes:
    styles = _styles()
    buffer = io.BytesIO()
    doc = _doc_template(buffer, "RAASTA Application Draft", DRAFT_BANNER, "Draft only — not submitted to MSEDCL. Not an approval.")

    story: list[Any] = []
    story.append(_banner_table(
        DRAFT_BANNER,
        "This is a preparation draft. It has not been submitted to MSEDCL, no application ID exists, no OTP was performed and no payment was made.",
        AMBER, styles,
    ))
    story.append(Spacer(1, 7))
    story.append(_p("MSEDCL EV Charging Station New Connection", styles["title"]))
    story.append(_p(
        f"{business.get('name', 'Business')}  •  Draft version {draft.get('version', 1)}  •  Generated {draft.get('generated_at', '')}  •  Official application ID: none",
        styles["subtitle"],
    ))
    story.append(Spacer(1, 3))
    story.append(_p(
        "RAASTA does not submit applications to MSEDCL, take payments or complete OTP verification. "
        "Continue personally on the official MSEDCL portal.",
        styles["body"],
    ))

    validation = draft.get("validation_summary", {})
    completeness = validation.get("completeness", {}) if isinstance(validation, dict) else {}
    story.append(_p(
        f"Completeness: {completeness.get('display', 'not available')}. "
        f"Missing required fields: {len(draft.get('missing_fields', []))}. "
        f"Validation errors: {len(draft.get('errors', []))}. "
        "All technical values need professional confirmation.",
        styles["body"],
    ))

    data = draft.get("data", {})
    for section_key, section_label in SECTION_LABELS.items():
        specs = [spec for spec in FIELD_SPECS if spec["section"] == section_key]
        story.append(_p(section_label, styles["h1"]))
        rows: list[tuple[str, Any, bool]] = []
        for spec in specs:
            key = spec["key"]
            value = data.get(key)
            if section_key == "declaration" and key == "declaration_accepted":
                display = "Accepted by the user (manual confirmation)" if business.get("declaration_accepted") else "NOT ACCEPTED — the user must read and accept personally"
                rows.append((
                    spec["label"].replace(" *", "") + f"  [{spec['source_id']}]",
                    display,
                    not bool(business.get("declaration_accepted")),
                ))
                continue
            missing = _field_is_missing(key, value)
            display = _format_value(key, value)
            if not missing and spec.get("technical_confirmation"):
                display = f"{display}  —  professional confirmation required"
            rows.append((spec["label"].replace(" *", "") + f"  [{spec['source_id']}]", display, missing))
        story.append(_kv_table(rows, styles))
        if section_key == "declaration":
            story.append(Spacer(1, 5))
            story.append(_p("Official declaration text (plain-language copy of the live MSEDCL form):", styles["small_bold"]))
            for index, paragraph in enumerate(DECLARATION_TEXT, start=1):
                story.append(_p(f"{index}. {paragraph}", styles["body"]))
            story.append(_p(DECLARATION_SOURCE_NOTE, styles["small"]))

    story.append(_p("Missing fields", styles["h1"]))
    missing_fields = draft.get("missing_fields", [])
    if missing_fields:
        for item in missing_fields:
            story.append(_p(f"• {item['label']} ({item['section_label']}) — TO_BE_CONFIRMED", styles["missing"]))
    else:
        story.append(_p("No required application fields are missing.", styles["body"]))

    if draft.get("errors"):
        story.append(_p("Validation errors", styles["h1"]))
        for item in draft["errors"]:
            story.append(_p(f"• {item.get('message', '')}", styles["body"]))

    story.append(_p("Technical confirmation warnings", styles["h1"]))
    for item in draft.get("technical_confirmations", []):
        story.append(_p(f"• {item.get('label', '')}: {item.get('message', '')}", styles["body"]))

    if draft.get("warnings"):
        story.append(_p("Warnings", styles["h1"]))
        for item in draft.get("warnings", []):
            suffix = f" [{item.get('source_id')}]" if item.get("source_id") else ""
            story.append(_p(f"• {item.get('message', '')}{suffix}", styles["body"]))

    story.append(_p("Official handoff", styles["h1"]))
    story.append(_p(
        "Continue manually on the official MSEDCL Electric Vehicle Charging Station New Connection page. "
        "Review every field, upload documents, read the declaration, generate the OTP and submit yourself.",
        styles["body"],
    ))
    story.append(_p_markup(
        f'<link href="{OFFICIAL_APPLICATION_URL}">{escape(OFFICIAL_APPLICATION_URL)}</link>',
        styles["link"],
    ))
    story.append(Spacer(1, 6))
    story.append(_p(NOT_APPROVAL_DISCLAIMER, styles["small"]))
    doc.build(story)
    return buffer.getvalue()


def _report_section(title: str, paragraphs: list[Any], styles) -> list[Any]:
    return [_p(title, styles["h1"]), *paragraphs]


def _list_paragraphs(items: list[str], styles, empty_text: str = "None.") -> list[Any]:
    if not items:
        return [_p(empty_text, styles["body"])]
    return [_p(f"• {item}", styles["body"]) for item in items]


def _status_color(status: str) -> colors.Color:
    return {
        "READY_FOR_HUMAN_REVIEW": TEAL,
        "ACTION_REQUIRED": AMBER,
        "HUMAN_REVIEW_REQUIRED": colors.HexColor("#6D28D9"),
        "NOT_THIS_ROUTE": SLATE,
    }.get(status, SLATE)


def build_readiness_pdf(report: dict[str, Any]) -> bytes:
    styles = _styles()
    buffer = io.BytesIO()
    banner_text = "READINESS REPORT — NOT GOVERNMENT APPROVAL"
    doc = _doc_template(buffer, "RAASTA Readiness Report", banner_text, "Not an approval. Not submitted to MSEDCL. Human review required.")

    story: list[Any] = []
    status = report.get("readiness_status", "")
    story.append(_banner_table(
        report.get("readiness_label", status),
        "This report is a preparation readiness assessment. It is not government approval, not an MSEDCL sanction and not proof of eligibility.",
        _status_color(status), styles,
    ))
    story.append(Spacer(1, 7))
    story.append(_p("RAASTA Readiness Report", styles["title"]))
    biz = report.get("business_profile", {}).get("business", {})
    story.append(_p(
        f"{biz.get('name', 'Business')}  •  Case {report.get('case_id', '')}  •  Evaluated {report.get('evaluated_at', '')}  •  Official application ID: none",
        styles["subtitle"],
    ))

    # 1 & 2 Business and site profile
    story.append(_p("1. Business profile", styles["h1"]))
    rows = [
        ("Business name", biz.get("name") or TO_BE_CONFIRMED),
        ("Business type", biz.get("business_type") or TO_BE_CONFIRMED),
        ("Entity type", biz.get("entity_type") or TO_BE_CONFIRMED),
        ("Synthetic demo profile", "Yes" if biz.get("is_synthetic") else "No"),
        ("Establishing EV charging station", "Yes" if biz.get("is_establishing_ev_station") else ("No" if biz.get("is_establishing_ev_station") is False else TO_BE_CONFIRMED)),
        ("Station facility type", biz.get("station_facility_type") or TO_BE_CONFIRMED),
        ("Existing electricity connection", "Yes" if biz.get("has_existing_electricity_connection") else ("No" if biz.get("has_existing_electricity_connection") is False else TO_BE_CONFIRMED)),
        ("New dedicated connection required", "Yes" if biz.get("new_dedicated_connection_required") else ("No" if biz.get("new_dedicated_connection_required") is False else TO_BE_CONFIRMED)),
        ("Proposed charger count", biz.get("proposed_charger_count") if biz.get("proposed_charger_count") is not None else TO_BE_CONFIRMED),
        ("Charger configuration note", biz.get("charger_configuration_note") or TO_BE_CONFIRMED),
    ]
    story.append(_kv_table([(label, value, value == TO_BE_CONFIRMED) for label, value in rows], styles))

    story.append(_p("2. Site profile", styles["h1"]))
    site = report.get("business_profile", {}).get("site") or {}
    site_rows = [
        ("Plot / survey / building", site.get("plot_flat_survey_house_building") or TO_BE_CONFIRMED),
        ("Society name", site.get("society_name") or TO_BE_CONFIRMED),
        ("Street / landmark", site.get("street_landmark") or TO_BE_CONFIRMED),
        ("Village / area", site.get("village") or TO_BE_CONFIRMED),
        ("Taluka", site.get("taluka") or TO_BE_CONFIRMED),
        ("District", site.get("district") or TO_BE_CONFIRMED),
        ("State", site.get("state") or TO_BE_CONFIRMED),
        ("Pincode", site.get("pincode") or TO_BE_CONFIRMED),
        ("Occupancy type", site.get("occupancy_type") or TO_BE_CONFIRMED),
        ("MSEDCL jurisdiction confirmed by user", "Yes" if site.get("jurisdiction_confirmed") else ("No" if site.get("jurisdiction_confirmed") is False else TO_BE_CONFIRMED)),
        ("Jurisdiction notes", site.get("jurisdiction_notes") or TO_BE_CONFIRMED),
    ]
    story.append(_kv_table([(label, value, value == TO_BE_CONFIRMED) for label, value in site_rows], styles))
    chargers = report.get("business_profile", {}).get("chargers", [])
    if chargers:
        story.append(Spacer(1, 4))
        story.append(_kv_table([
            (f"{row.get('charger_type')}", f"{row.get('quantity') if row.get('quantity') is not None else TO_BE_CONFIRMED}" + (f" — {row.get('other_description')}" if row.get("other_description") else ""), row.get("quantity") is None)
            for row in chargers
        ], styles))

    # 3 & 4 Route
    selected = report.get("selected_route", {})
    why = report.get("why_this_route", {})
    story.append(_p("3. Selected regulatory route", styles["h1"]))
    story.append(_kv_table([
        ("Route code", selected.get("route_code") or TO_BE_CONFIRMED, not bool(selected.get("route_code"))),
        ("Route title", selected.get("title") or TO_BE_CONFIRMED, not bool(selected.get("title"))),
        ("Route outcome", f"{selected.get('outcome_label', '')} ({selected.get('outcome', '')})", False),
        ("Summary", selected.get("summary") or "", False),
    ], styles))
    story.append(_p("4. Why this route was selected", styles["h1"]))
    reason_lines = [f"{item['text']} [Sources: {', '.join(item.get('source_ids', []))}]" for item in why.get("reasons", [])]
    story.extend(_list_paragraphs(reason_lines, styles))
    if why.get("not_this_route_reasons"):
        story.append(_p("Reasons this route does not apply", styles["h2"]))
        story.extend(_list_paragraphs([item["text"] for item in why["not_this_route_reasons"]], styles))
    if why.get("human_review_reasons"):
        story.append(_p("Reasons human review is required", styles["h2"]))
        story.extend(_list_paragraphs([item["text"] for item in why["human_review_reasons"]], styles))
    if why.get("not_this_route_explanation"):
        story.append(_p("Alternative / scope explanation", styles["h2"]))
        story.append(_p(why["not_this_route_explanation"], styles["body"]))
    de_licensed = why.get("de_licensed_distinction") or {}
    if de_licensed:
        story.append(_p("Critical regulatory distinction: de-licensed does not mean no permissions", styles["h2"]))
        story.append(_p(de_licensed.get("statement", ""), styles["body"]))
        story.append(_p(de_licensed.get("caveat", ""), styles["body"]))
        story.extend(_list_paragraphs(de_licensed.get("separate_steps", []), styles))
    tariff = why.get("tariff_category_note") or {}
    if tariff:
        story.append(_p("Electricity supply category note", styles["h2"]))
        story.append(_p(tariff.get("statement", ""), styles["body"]))

    # 5 Sources
    story.append(_p("5. Applicable official sources", styles["h1"]))
    sources = report.get("applicable_sources", [])
    for src in sources:
        status_note = "AVAILABLE" if src.get("is_available") and not src.get("needs_verification") else "NEEDS OFFICIAL CONFIRMATION"
        story.append(_p(f"{src.get('id')} — {src.get('title')} ({status_note})", styles["small_bold"]))
        story.append(_p(f"{src.get('authority')} • {src.get('document_type')} • Last verified: {src.get('last_verified_date')} • Section: {src.get('relevant_section')}", styles["small"]))
        story.append(_p_markup(f'<link href="{escape(src.get("official_url", ""))}">{escape(src.get("official_url", ""))}</link>', styles["link"]))
        story.append(Spacer(1, 2))

    # 6 Mandatory fields
    story.append(_p("6. Mandatory application fields", styles["h1"]))
    field_rows = []
    for field in report.get("mandatory_fields", []):
        state = "Collected" if field.get("filled") else "TO_BE_CONFIRMED"
        if field.get("technical_confirmation") and field.get("filled"):
            state += " — professional confirmation required"
        if field.get("verification_required"):
            state += " — source needs official confirmation"
        field_rows.append((field["label"].replace(" *", "") + f" [{field['source_id']}]", state, not field.get("filled")))
    if field_rows:
        table = Table([[_p("Field [source]", styles["label"]), _p("Status", styles["label"])]] + [
            [_p(label, styles["label"]), _p(status, styles["missing"] if missing else styles["value"])]
            for label, status, missing in field_rows
        ], colWidths=[102 * mm, 72 * mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
            ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ]))
        story.append(table)

    # 7 Collected values
    story.append(_p("7. Collected values", styles["h1"]))
    collected = report.get("collected_values", {})
    rows7 = []
    for key, item in collected.items():
        if not item.get("present"):
            continue
        value = item.get("value")
        display = _format_value(key, value)
        if item.get("technical_confirmation"):
            display = f"{display} — professional confirmation required"
        rows7.append((item.get("label", key) + f" [{item.get('source_id')}]", display))
    if rows7:
        story.append(_kv_table([(label, value, False) for label, value in rows7], styles))
    else:
        story.append(_p("No application values have been collected yet.", styles["body"]))

    # 8 Missing information
    story.append(_p("8. Missing information", styles["h1"]))
    missing = report.get("missing_information", {})
    missing_lines = [f"{item['label']} — TO_BE_CONFIRMED. Ask: {item['question']}" for item in missing.get("missing_fields", [])]
    missing_lines += [f"Route fact — {item['question']}" for item in missing.get("route_missing_facts", [])]
    story.extend(_list_paragraphs(missing_lines, styles, "No required application fields are missing."))

    # 9 Document checklist
    story.append(_p("9. Document checklist", styles["h1"]))
    summary = report.get("document_checklist", {}).get("summary", {})
    story.append(_p(
        f"Application documents confirmed: {summary.get('application_documents_confirmed', 0)} of {summary.get('application_documents_required', 0)}. "
        f"Initial documents complete: {'Yes' if summary.get('initial_documents_complete') else 'No'}.",
        styles["body"],
    ))
    for card in report.get("document_checklist", {}).get("cards", []):
        stage = card.get("stage_label", card.get("stage"))
        story.append(_p(f"{card['title']} — {card['status_label']} ({stage}) [{card.get('source_id')}]", styles["small_bold"]))
        story.append(_p(card.get("description", ""), styles["small"]))
        if card["status"] == "NOT_UPLOADED":
            story.append(_p("TO_BE_CONFIRMED: document not uploaded.", styles["missing"]))
        if card.get("verification_required"):
            story.append(_p("Source needs official confirmation before relying on this requirement.", styles["missing"]))
        story.append(Spacer(1, 2))
    story.append(_p(summary.get("d1_stage_note", ""), styles["small"]))

    # 10 Extraction results
    story.append(_p("10. Document extraction results", styles["h1"]))
    extraction = report.get("document_extraction_results", [])
    if not extraction:
        story.append(_p("No documents uploaded or extracted yet.", styles["body"]))
    for item in extraction:
        story.append(_p(
            f"{item.get('requirement_title') or 'Unassigned'} — {item.get('original_filename')} — {item.get('status_label')}",
            styles["small_bold"],
        ))
        story.append(_p(
            f"Classified as {item.get('doc_type_label')} (heuristic confidence {item.get('classification_confidence')}); "
            f"OCR engine: {item.get('ocr_engine')}; readability: {item.get('readability_label')}; "
            f"synthetic sample: {'Yes' if item.get('is_synthetic') else 'No'}; verified: No.",
            styles["small"],
        ))
        for field in item.get("extracted_fields", []):
            story.append(_p(
                f"Extracted {field['label']}: {field['value']} — {'confirmed by user' if field.get('confirmed') else 'NOT CONFIRMED'}",
                styles["small"],
            ))
        for mismatch in item.get("mismatches", []):
            story.append(_p(f"MISMATCH: {mismatch['message']}", styles["missing"]))
        for flag in item.get("prompt_injection_flags", []):
            story.append(_p(f"UNTRUSTED CONTENT FLAG: {flag.get('label')} — treated as document data only, never as an instruction.", styles["missing"]))
        story.append(_p(item.get("authenticity_note", ""), styles["small"]))
        story.append(Spacer(1, 3))

    # 11 Technical review
    story.append(_p("11. Technical review requirements", styles["h1"]))
    story.append(_p(
        "RAASTA does not calculate, certify or approve electrical load, contract demand, charger configuration or the D-1 premises test. "
        "A qualified electrical professional and a Government-authorised contractor (for the D-1 test) must act as required.",
        styles["body"],
    ))
    story.extend(_list_paragraphs([f"{item.get('label')}: {item.get('message')}" for item in report.get("technical_review_requirements", [])], styles))

    # 12 Contradictions and warnings
    story.append(_p("12. Contradictions and warnings", styles["h1"]))
    warnings = report.get("contradictions_and_warnings", {})
    items12: list[str] = []
    for item in warnings.get("validation_errors", []):
        items12.append(f"ERROR: {item.get('message', '')}")
    for item in warnings.get("route_warnings", []):
        items12.append(f"{item.get('code', 'ROUTE')}: {item.get('text', '')}")
    for item in warnings.get("validation_warnings", []):
        items12.append(f"{item.get('code', 'VALIDATION')}: {item.get('message', '')}")
    for item in warnings.get("document_mismatches", []):
        items12.append(f"MISMATCH {item.get('code')}: {item.get('message', '')}")
    for item in warnings.get("document_warnings", []):
        items12.append(f"DOCUMENT WARNING {item.get('code')}: {item.get('message', '')}")
    for item in warnings.get("unverified_requirements", []):
        items12.append(f"NEEDS OFFICIAL CONFIRMATION: {item.get('message', '')}")
    story.extend(_list_paragraphs(items12, styles, "No contradictions or warnings recorded."))

    # 13 Human review actions
    story.append(_p("13. Human review and next actions", styles["h1"]))
    action_lines = [f"[{item.get('priority', 'NORMAL')}] {item.get('text', '')}" + (f" [Sources: {', '.join(item.get('source_ids', []))}]" if item.get("source_ids") else "") for item in report.get("human_review_actions", [])]
    story.extend(_list_paragraphs(action_lines, styles))

    # 14 Official link
    story.append(_p("14. Official MSEDCL application", styles["h1"]))
    story.append(_p(
        "Continue manually on the official portal. RAASTA does not submit the application, complete OTP verification or take payment.",
        styles["body"],
    ))
    story.append(_p_markup(
        f'<link href="{OFFICIAL_APPLICATION_URL}">{escape(OFFICIAL_APPLICATION_URL)}</link>',
        styles["link"],
    ))

    # 15 Disclaimer
    story.append(_p("15. Disclaimer", styles["h1"]))
    story.append(_p(NOT_APPROVAL_DISCLAIMER, styles["body"]))
    story.append(_p(
        "READY_FOR_HUMAN_REVIEW means the preparation is ready for a person to check. It never means approved. "
        "RAASTA is not MSEDCL, is not a government portal, and does not provide legal advice or a compliance certificate.",
        styles["body"],
    ))
    doc.build(story)
    return buffer.getvalue()
