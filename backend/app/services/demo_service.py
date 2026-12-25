"""Synthetic VoltForge ChargePoint demonstration profile and sample documents.

Nothing here is real identity, ownership, government or contact data. Every
sample document is watermarked as synthetic.
"""
from __future__ import annotations

import io
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.documents.checklist import extract_document, upload_document
from app.models import Business, UserSession
from app.regulatory.constants import DEMO_BUSINESS_NAME, TO_BE_CONFIRMED
from app.services.audit import record_audit
from app.services.profile_service import (
    apply_data,
    create_business,
)
from app.services.text_agent import welcome_message_for

SYNTHETIC_NOTICE = (
    "SYNTHETIC SAMPLE — NOT A REAL DOCUMENT. Generated only for the RAASTA demonstration. "
    "It contains no real identity, ownership, lease, government or contact data."
)


def _draw_wrapped(c, text: str, x: float, y: float, max_width: float, line_height: float = 16, font: str = "Helvetica", size: int = 11) -> float:
    c.setFont(font, size)
    words = text.split()
    line = ""
    for word in words:
        trial = f"{line} {word}".strip()
        if c.stringWidth(trial, font, size) <= max_width:
            line = trial
            continue
        c.drawString(x, y, line)
        y -= line_height
        line = word
    if line:
        c.drawString(x, y, line)
        y -= line_height
    return y


def _text_pdf(title: str, lines: list[str]) -> bytes:
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    left, right = 54, width - 54
    y = height - 64
    c.setFillColorRGB(0.05, 0.15, 0.23)
    c.setFont("Helvetica-Bold", 15)
    for wrapped_line in _wrap_title(title, c, right - left, 15):
        c.drawString(left, y, wrapped_line)
        y -= 22
    y -= 4
    c.setFont("Helvetica-Oblique", 9)
    c.setFillColorRGB(0.55, 0.23, 0.08)
    for notice_line in _wrap_title(SYNTHETIC_NOTICE, c, right - left, 9):
        c.drawString(left, y, notice_line)
        y -= 13
    y -= 10
    c.setStrokeColorRGB(0.8, 0.82, 0.85)
    c.line(left, y, right, y)
    y -= 24
    c.setFillColorRGB(0.08, 0.1, 0.14)
    for raw in lines:
        if raw.startswith("##"):
            y -= 6
            c.setFont("Helvetica-Bold", 12)
            y = _draw_wrapped(c, raw[2:].strip(), left, y, right - left, 16, "Helvetica-Bold", 12)
            y -= 4
            c.setFillColorRGB(0.08, 0.1, 0.14)
        else:
            y = _draw_wrapped(c, raw, left, y, right - left, 15, "Helvetica", 10.5)
            y -= 4
        if y < 80:
            c.setFont("Helvetica-Oblique", 8)
            c.setFillColorRGB(0.4, 0.42, 0.46)
            c.drawString(left, 42, SYNTHETIC_NOTICE[:130])
            c.showPage()
            y = height - 64
            c.setFillColorRGB(0.08, 0.1, 0.14)
    c.setFont("Helvetica-Oblique", 8)
    c.setFillColorRGB(0.4, 0.42, 0.46)
    c.drawString(left, 42, "Synthetic sample only — not valid for any official submission.")
    c.save()
    return buffer.getvalue()


def _wrap_title(text: str, c, max_width: float, size: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    line = ""
    for word in words:
        trial = f"{line} {word}".strip()
        if c.stringWidth(trial, "Helvetica-Bold", size) <= max_width:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def demo_holder_name(business: Business) -> str:
    if business.consumer_full_name and business.consumer_full_name.strip():
        return business.consumer_full_name.strip()
    parts = [business.first_name, business.middle_name, business.last_name]
    joined = " ".join(part.strip() for part in parts if part and part.strip())
    return joined or TO_BE_CONFIRMED


def demo_address(business: Business) -> str:
    site = business.site
    if site is None:
        return f"{TO_BE_CONFIRMED}, Pune, Maharashtra"
    pieces = [
        site.plot_flat_survey_house_building,
        site.society_name,
        site.street_landmark,
        site.village,
        site.taluka,
        site.district,
        site.state,
        site.pincode,
    ]
    cleaned = [str(piece).strip() for piece in pieces if piece and str(piece).strip()]
    if not cleaned:
        return f"{TO_BE_CONFIRMED}, Pune, Maharashtra"
    return ", ".join(cleaned)


def create_demo_session(db: Session, *, mode: str = "demo", language: str = "en", user_identifier: str | None = None) -> UserSession:
    session = UserSession(
        user_identifier=user_identifier or "demo-voltforge",
        mode=mode, language=language, context={},
    )
    db.add(session)
    db.flush()
    business = create_business(
        db,
        name=DEMO_BUSINESS_NAME,
        session_id=session.id,
        is_synthetic=True,
        business_type="Public EV charging station operator (MSME)",
        entity_type="Private Limited Company",
        description=(
            "Synthetic demonstration business. VoltForge ChargePoint Pvt. Ltd. plans to establish a public "
            "EV charging station on a leased commercial plot in Pune, Maharashtra, with four charging points "
            "using a combination of CCS DC fast charging and Type-2 AC charging."
        ),
        is_establishing_ev_station=True,
        station_facility_type="public",
    )
    apply_data(db, business, {
        "new_dedicated_connection_required": True,
        "existing_connection_notes": (
            "Synthetic scenario: no dedicated EV charging connection exists. The general site connection "
            "status is not specified; confirm in a real case."
        ),
        "proposed_charger_count": 4,
        "charger_configuration_note": (
            "Synthetic scenario: four charging points combining CCS DC fast charging and Type-2 AC charging. "
            "The per-type split is not given and is marked TO_BE_CONFIRMED until the user enters it."
        ),
        "district": "Pune",
        "state": "Maharashtra",
        "occupancy_type": "leased",
        "ownership_details": "Public Charging Station",
        "occupancy_notes": (
            "Synthetic scenario: leased commercial plot. No exact address, consumer number, contact detail, "
            "load, contract demand or tax identifier is invented."
        ),
        "jurisdiction_confirmed": True,
        "jurisdiction_notes": (
            "Synthetic demo assumption: the fictional exact site is treated as inside MSEDCL's licensed "
            "distribution area. In a real case, confirm this from a recent bill or the nearest MSEDCL office. "
            "RAASTA does not infer jurisdiction from the city name."
        ),
    })
    welcome = welcome_message_for(language, is_demo=True)
    from app.models import ConversationTranscript

    db.add(ConversationTranscript(
        session_id=session.id, role="bot", content=welcome, language=language, source="text_guide",
    ))
    session.context = {"pending_field": None, "is_demo": True}
    record_audit(
        db, event_type="demo_session_created", entity_type="user_session", entity_id=session.id,
        session_id=session.id, detail={"business_id": business.id, "synthetic": True},
    )
    db.flush()
    return session


def generate_synthetic_documents(db: Session, business: Business, *, include_d1: bool = False) -> dict[str, Any]:
    holder = demo_holder_name(business)
    address = demo_address(business)
    synthetic_date = "01/04/2026"

    lease_pdf = _text_pdf("SYNTHETIC LEASE DEED — DEMO SAMPLE", [
        "This is a synthetic lease sample for the RAASTA demonstration only. It is not a lease, does not create any right or interest, and must never be submitted to any authority.",
        "## Parties",
        "Name of Lessor: Synthetic Demo Lessor (TO_BE_CONFIRMED)",
        f"Name of Lessee: {holder}",
        f"Address of Premises: {address}",
        "## Key terms (synthetic illustration only)",
        "Purpose: public EV charging station on a leased commercial plot (fictional scenario).",
        "Lease Term: 5 years (synthetic illustration only; not a real term).",
        f"Date of Execution: {synthetic_date}",
        f"Name of Applicant: {holder}",
    ])

    identity_pdf = _text_pdf("SYNTHETIC SAMPLE — GOVERNMENT AUTHORISED PHOTO ID (DEMO ONLY)", [
        "This is a synthetic identity-proof sample for the RAASTA demonstration only. It is not a government-issued identity document and does not belong to any real person.",
        "## Sample details",
        f"Name: {holder}",
        f"Address: {address}",
        f"Date of Issue: {synthetic_date}",
        "Document status: SYNTHETIC DEMONSTRATION SAMPLE — NOT VALID FOR ANY OFFICIAL PURPOSE",
    ])

    undertaking_pdf = _text_pdf("SYNTHETIC SAMPLE — UNDERTAKING (DEMO ONLY)", [
        "This is a synthetic undertaking sample for the RAASTA demonstration only. It is not executed on stamp paper and has no legal effect.",
        "## Undertaking on Rs 200 stamp paper — sample text",
        f"I / We, {holder}, undertake that the electricity supply at Address: {address} shall be used only for electric vehicle charging, as described in the MSEDCL EVCS document checklist.",
        "The sample refers to the consequences described in the MSEDCL checklist under sections 126 and 135 of the Electricity Act 2003.",
        f"Name of Applicant: {holder}",
        f"Date: {synthetic_date}",
        "Stamp paper value referred to in the official checklist: Rs 200. This synthetic PDF is not printed on stamp paper.",
    ])

    to_create: list[tuple[str, bytes, str]] = [
        ("synthetic_lease_sample.pdf", lease_pdf, "Lease / occupancy proof sample"),
        ("synthetic_identity_proof_sample.pdf", identity_pdf, "Identity proof sample"),
        ("synthetic_undertaking_sample.pdf", undertaking_pdf, "Undertaking sample"),
    ]
    if include_d1:
        d1_pdf = _text_pdf("SYNTHETIC SAMPLE — D-1 PREMISES TEST REPORT (DEMO ONLY)", [
            "This is a synthetic D-1 sample for the RAASTA demonstration only. It is not a test report, contains no electrical test values, and does not confirm safety or compliance.",
            "## Sample details",
            f"Name of Applicant: {holder}",
            f"Address: {address}",
            f"Date: {synthetic_date}",
            "Official checklist description: D-1 form test of the consumer's premises from a Government-authorised contractor, to be submitted before release of the connection.",
        ])
        to_create.append(("synthetic_d1_test_report_sample.pdf", d1_pdf, "D-1 test report sample"))

    created: list[dict[str, Any]] = []
    for filename, content, label in to_create:
        doc = upload_document(
            db, business, data=content, filename=filename, content_type="application/pdf",
            requirement_code=None, is_synthetic=True, event_source="demo",
        )
        doc = extract_document(db, doc, event_source="demo")
        created.append({
            "id": doc.id,
            "label": label,
            "filename": doc.original_filename,
            "status": doc.status,
            "doc_type": doc.doc_type,
            "requirement_code": doc.requirement_code,
            "is_synthetic": True,
            "is_verified": False,
        })
    record_audit(
        db, event_type="demo_sample_documents_generated", entity_type="business",
        entity_id=business.id, session_id=business.session_id,
        detail={"count": len(created), "include_d1": include_d1, "synthetic": True},
    )
    db.flush()
    return {"created": created, "synthetic": True, "notice": SYNTHETIC_NOTICE}
