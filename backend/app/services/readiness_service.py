"""Readiness evaluation and report assembly."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.documents.checklist import build_document_checklist
from app.models import AuditEvent, Business, ReadinessCase
from app.regulatory.constants import (
    NOT_APPROVAL_DISCLAIMER,
    OFFICIAL_APPLICATION_URL,
    OFFICIAL_CHECKLIST_URL,
    READINESS_LABELS,
    ROUTE_OUTCOME_LABELS,
)
from app.regulatory.fields import FIELD_SPECS, FIELD_BY_KEY
from app.regulatory.validation import validate_application_data
from app.services.audit import record_audit
from app.services.draft_service import _find_idempotency, _record_idempotency
from app.services.profile_service import (
    collect_application_data,
    get_business_or_404,
    serialize_business,
    serialize_site,
)
from app.services.regulatory_service import evaluate_route_for_business, get_case_or_create
from app.services.registry import list_sources, load_sources

DOC_EXTRACTION_SOURCE_KEYS = {"SRC-MSEDCL-EVCS-FORM", "SRC-MSEDCL-EVCS-DOCS", "SRC-MOP-EVCI-2024", "SRC-MERC-MYT-2025"}


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def _selected_sources(source_ids: set[str], sources: dict[str, dict]) -> list[dict[str, Any]]:
    result = []
    for sid in sorted(source_ids):
        src = sources.get(sid)
        if not src:
            continue
        result.append({
            "id": src["id"], "title": src["title"], "authority": src["authority"],
            "official_url": src["official_url"], "document_type": src["document_type"],
            "publication_date": src["publication_date"], "effective_date": src["effective_date"],
            "last_verified_date": src["last_verified_date"], "relevant_section": src["relevant_section"],
            "status": src["status"], "is_available": src["is_available"],
            "needs_verification": src["needs_verification"],
        })
    return result


def _build_human_review_actions(
    *,
    route: dict[str, Any],
    validation: dict[str, Any],
    checklist: dict[str, Any],
    business: Business,
    readiness_status: str,
) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(code: str, text: str, priority: str = "NORMAL", source_ids: list[str] | None = None) -> None:
        if code in seen:
            return
        seen.add(code)
        actions.append({"code": code, "text": text, "priority": priority, "source_ids": source_ids or []})

    if readiness_status == "NOT_THIS_ROUTE":
        add(
            "REVIEW_ROUTE",
            route.get("not_this_route_explanation")
            or "The facts do not fit the MSEDCL EVCS new-connection journey. Check the applicable route with the right authority.",
            "HIGH", ["SRC-MSEDCL-EVCS-FORM"],
        )
    for item in route.get("human_review_reasons", []):
        add(
            f"ROUTE_REVIEW_{item['code']}",
            item["text"], "HIGH", item.get("source_ids", []),
        )
    if not business.site or not business.site.occupancy_type:
        add(
            "CONFIRM_OCCUPANCY_TYPE",
            "Record whether the site is owned, leased, licensed or unclear. MSEDCL's checklist requires occupancy/ownership proof.",
            "HIGH", ["SRC-MSEDCL-EVCS-DOCS"],
        )
    if validation["missing_fields"]:
        labels = [item["label"].rstrip(" *") for item in validation["missing_fields"]]
        add(
            "COMPLETE_MISSING_FIELDS",
            "Complete the missing application fields: " + "; ".join(labels[:8]) + ("; …" if len(labels) > 8 else "") + ".",
            "HIGH", ["SRC-MSEDCL-EVCS-FORM"],
        )
    if validation["errors"]:
        add(
            "FIX_VALIDATION_ERRORS",
            "Fix the validation errors shown on the draft: " + "; ".join(err["message"] for err in validation["errors"][:4]) + ".",
            "HIGH", ["SRC-MSEDCL-EVCS-FORM"],
        )
    if not business.declaration_accepted:
        add(
            "ACCEPT_DECLARATION_PERSONALLY",
            "Read the official MSEDCL declaration and accept it yourself. RAASTA cannot accept it on your behalf. OTP verification and submission stay on the official portal.",
            "HIGH", ["SRC-MSEDCL-EVCS-FORM"],
        )
    for card in checklist["cards"]:
        status = card["status"]
        if status == "MATCHED_NEEDS_HUMAN_REVIEW":
            continue
        if card.get("required_for_application"):
            if status == "NOT_UPLOADED":
                add(f"UPLOAD_{card['code']}", f"Upload {card['title']}. {card['help']}", "HIGH", [card["source_id"]])
            elif status == "UPLOADED":
                add(f"EXTRACT_{card['code']}", f"Run OCR extraction on the uploaded {card['short_title']} and check readability.", "HIGH", [card["source_id"]])
            elif status == "EXTRACTED_NEEDS_CONFIRMATION":
                add(f"CONFIRM_{card['code']}", f"Review and confirm the extracted fields for {card['short_title']}. OCR does not prove authenticity.", "HIGH", [card["source_id"]])
        elif card.get("required_for_release"):
            add(
                f"PRE_RELEASE_{card['code']}",
                f"Before release of the connection: {card['title']} — {card['description']} RAASTA records this from the official checklist; confirm timing with MSEDCL.",
                "PRE_RELEASE", [card["source_id"]],
            )
    mismatches = checklist["summary"]["all_mismatches"]
    for mismatch in mismatches:
        add(
            f"MISMATCH_{mismatch['code']}",
            mismatch["message"] + " A human should review the original document and the application entry.",
            "HIGH", ["SRC-MSEDCL-EVCS-DOCS"],
        )
    for doc in business.documents:
        if doc.prompt_injection_flags:
            add(
                f"INJECTION_{doc.id}",
                "An uploaded document contains untrusted text that looks like instructions to the AI. It was treated as data only. A human must review the document and ignore those instructions.",
                "HIGH", ["SRC-MSEDCL-EVCS-DOCS"],
            )
    for item in validation["technical_confirmations"]:
        if item["status"] == "MISSING":
            add(
                f"TECHNICAL_{item['key']}",
                item["message"], "HIGH", [item["source_id"]],
            )
    if any(not item["status"] == "MISSING" for item in validation["technical_confirmations"]):
        add(
            "PROFESSIONAL_LOAD_SIGNOFF",
            "Get requested load and contract demand checked and signed off by a qualified electrical professional. RAASTA does not certify electrical values.",
            "HIGH", ["SRC-MSEDCL-EVCS-FORM"],
        )
    for item in validation["unverified_requirements"]:
        add(
            f"OFFICIAL_CONFIRMATION_{item['source_id']}",
            item["message"], "HIGH", [item["source_id"]],
        )
    add(
        "HUMAN_REVIEW_AND_OFFICIAL_SUBMISSION",
        "A human must review this report, the draft, the original documents and the technical values. Then continue yourself on the official MSEDCL portal, including OTP verification and any payment. RAASTA never submits or approves an application.",
        "NORMAL", ["SRC-MSEDCL-EVCS-FORM"],
    )
    return actions


def _document_extraction_summary(checklist: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for card in checklist["cards"]:
        for doc in card["documents"]:
            vr = doc.get("validation_result") or {}
            rows.append({
                "document_id": doc["id"],
                "requirement_code": doc["requirement_code"],
                "requirement_title": card["title"],
                "original_filename": doc["original_filename"],
                "status": doc["status"],
                "status_label": doc["status_label"],
                "doc_type": doc["doc_type"],
                "doc_type_label": doc["doc_type_label"],
                "classification_confidence": doc["classification_confidence"],
                "readability_label": doc["readability_label"],
                "ocr_engine": doc["ocr_engine"],
                "is_synthetic": doc["is_synthetic"],
                "is_verified": False,
                "extracted_fields": [
                    {
                        "field_key": field["field_key"], "label": field["label"], "value": field["value"],
                        "confidence": field["confidence"], "confirmed": field["confirmed"],
                    }
                    for field in doc["fields"]
                ],
                "mismatches": vr.get("mismatches", []),
                "warnings": vr.get("warnings", []),
                "prompt_injection_flags": doc["prompt_injection_flags"],
                "authenticity_note": doc["authenticity_note"],
            })
    for doc in checklist.get("unassigned_documents", []):
        rows.append({
            "document_id": doc["id"], "requirement_code": None, "requirement_title": "Unassigned",
            "original_filename": doc["original_filename"], "status": doc["status"],
            "status_label": doc["status_label"], "doc_type": doc["doc_type"],
            "doc_type_label": doc["doc_type_label"], "classification_confidence": doc["classification_confidence"],
            "readability_label": doc["readability_label"], "ocr_engine": doc["ocr_engine"],
            "is_synthetic": doc["is_synthetic"], "is_verified": False, "extracted_fields": doc["fields"],
            "mismatches": [], "warnings": [], "prompt_injection_flags": doc["prompt_injection_flags"],
            "authenticity_note": doc["authenticity_note"],
        })
    return rows


def build_readiness_report(
    db: Session,
    business: Business,
    route: dict[str, Any],
    *,
    event_source: str = "api",
) -> dict[str, Any]:
    sources = load_sources(db)
    data = collect_application_data(business)
    validation = validate_application_data(data, sources)
    checklist = build_document_checklist(db, business)

    has_injection = any(doc.prompt_injection_flags for doc in business.documents)
    has_mismatch = bool(checklist["summary"]["all_mismatches"])
    route_outcome = route["outcome"]

    occupancy_known = bool(business.site and business.site.occupancy_type)
    if route_outcome == "NOT_THIS_ROUTE":
        readiness_status = "NOT_THIS_ROUTE"
    elif route_outcome == "HUMAN_REVIEW_REQUIRED":
        readiness_status = "HUMAN_REVIEW_REQUIRED"
    elif route_outcome == "ACTION_REQUIRED":
        readiness_status = "ACTION_REQUIRED"
    elif has_mismatch or has_injection:
        readiness_status = "HUMAN_REVIEW_REQUIRED"
    elif validation["missing_fields"] or validation["errors"]:
        readiness_status = "ACTION_REQUIRED"
    elif not checklist["summary"]["initial_documents_complete"]:
        readiness_status = "ACTION_REQUIRED"
    elif not business.declaration_accepted:
        readiness_status = "ACTION_REQUIRED"
    elif not occupancy_known:
        readiness_status = "ACTION_REQUIRED"
    elif validation["needs_official_confirmation"]:
        readiness_status = "ACTION_REQUIRED"
    else:
        readiness_status = "READY_FOR_HUMAN_REVIEW"

    actions = _build_human_review_actions(
        route=route, validation=validation, checklist=checklist, business=business,
        readiness_status=readiness_status,
    )

    source_ids: set[str] = {"SRC-MSEDCL-EVCS-FORM", "SRC-MSEDCL-EVCS-DOCS", "SRC-MOP-EVCI-2024", "SRC-MERC-MYT-2025", "SRC-MSEDCL-TARIFF-PAGE"}
    source_ids.discard(None)

    collected_values: dict[str, dict[str, Any]] = {}
    for spec in FIELD_SPECS:
        key = spec["key"]
        value = data.get(key)
        if key == "chargers":
            present = bool(value)
            display_value = value if present else None
        elif key == "declaration_accepted":
            present = bool(value)
            display_value = bool(value)
        elif isinstance(value, str):
            present = bool(value.strip())
            display_value = value if present else None
        elif isinstance(value, list):
            present = bool(value)
            display_value = value if present else None
        elif isinstance(value, bool):
            present = True
            display_value = value
        else:
            present = value is not None
            display_value = value if present else None
        collected_values[key] = {
            "label": spec["label"],
            "section": spec["section"],
            "value": display_value,
            "present": present,
            "source_id": spec["source_id"],
            "technical_confirmation": spec["technical_confirmation"],
        }

    mandatory_fields = []
    for spec in FIELD_SPECS:
        status = validation["field_status"].get(spec["key"], {})
        if not spec["required"] or not status.get("applicable", True):
            continue
        mandatory_fields.append({
            "key": spec["key"],
            "label": spec["label"],
            "section": spec["section_label"],
            "required": True,
            "filled": bool(status.get("filled")),
            "source_id": spec["source_id"],
            "technical_confirmation": spec["technical_confirmation"],
            "verification_required": bool(status.get("verification_required")),
            "display_value": collected_values[spec["key"]]["value"] if status.get("filled") else "TO_BE_CONFIRMED",
        })

    doc_warnings: list[dict[str, Any]] = []
    for card in checklist["cards"]:
        for doc in card["documents"]:
            for warning in (doc.get("validation_result") or {}).get("warnings", []):
                doc_warnings.append({"document_id": doc["id"], "requirement_code": card["code"], **warning})

    route_warnings = route.get("warnings", [])
    technical_requirements = list(validation["technical_confirmations"])
    technical_requirements.append({
        "key": "d1_premises_test",
        "label": "D-1 premises test report",
        "status": "BEFORE_CONNECTION_RELEASE",
        "professional_confirmation_required": True,
        "message": checklist["summary"]["d1_stage_note"],
        "source_id": "SRC-MSEDCL-EVCS-DOCS",
    })

    report = {
        "case_id": None,  # filled by caller
        "business_id": business.id,
        "readiness_status": readiness_status,
        "readiness_label": READINESS_LABELS[readiness_status],
        "ready_for_human_review": readiness_status == "READY_FOR_HUMAN_REVIEW",
        "is_approval": False,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": NOT_APPROVAL_DISCLAIMER,
        "official_application_id": None,
        "event_source": event_source,
        "business_profile": {
            "business": serialize_business(business),
            "site": serialize_site(business.site),
            "chargers": [
                {
                    "charger_type": charger.charger_type, "quantity": charger.quantity,
                    "other_description": charger.other_description,
                }
                for charger in (business.site.chargers if business.site else [])
            ],
        },
        "selected_route": {
            "route_code": route["route_code"],
            "title": route["title"],
            "outcome": route["outcome"],
            "outcome_label": ROUTE_OUTCOME_LABELS.get(route["outcome"], route["outcome"]),
            "summary": route["summary"],
        },
        "why_this_route": {
            "reasons": route.get("reasons", []),
            "not_this_route_reasons": route.get("not_this_route_reasons", []),
            "human_review_reasons": route.get("human_review_reasons", []),
            "not_this_route_explanation": route.get("not_this_route_explanation"),
            "de_licensed_distinction": route.get("de_licensed_distinction"),
            "tariff_category_note": route.get("tariff_category_note"),
        },
        "applicable_sources": _selected_sources(source_ids, sources),
        "mandatory_fields": mandatory_fields,
        "collected_values": collected_values,
        "missing_information": {
            "missing_fields": validation["missing_fields"],
            "route_missing_facts": route.get("missing_facts", []),
            "completeness": validation["completeness"],
        },
        "document_checklist": {
            "cards": checklist["cards"],
            "summary": checklist["summary"],
        },
        "document_extraction_results": _document_extraction_summary(checklist),
        "technical_review_requirements": technical_requirements,
        "contradictions_and_warnings": {
            "route_warnings": route_warnings,
            "validation_warnings": validation["warnings"],
            "validation_errors": validation["errors"],
            "document_mismatches": checklist["summary"]["all_mismatches"],
            "document_warnings": doc_warnings,
            "unverified_requirements": validation["unverified_requirements"],
            "needs_official_confirmation": validation["needs_official_confirmation"],
        },
        "human_review_actions": actions,
        "official_links": {
            "application": OFFICIAL_APPLICATION_URL,
            "document_checklist": OFFICIAL_CHECKLIST_URL,
        },
    }
    return report


def evaluate_readiness(
    db: Session,
    business_id: str,
    *,
    idempotency_key: str | None = None,
    event_source: str = "api",
) -> dict[str, Any]:
    business = get_business_or_404(db, business_id)
    if idempotency_key:
        existing = _find_idempotency(db, idempotency_key, "generate_readiness_report")
        if existing and existing.entity_id:
            case = db.get(ReadinessCase, existing.entity_id)
            if case is not None and case.business_id == business.id and (case.evaluation or {}).get("readiness"):
                report = dict(case.evaluation["readiness"])
                report["idempotent_replay"] = True
                return report
    route_bundle = evaluate_route_for_business(db, business_id, event_source=event_source)
    route = {key: value for key, value in route_bundle.items() if key != "case_id"}
    case = get_case_or_create(db, business)
    report = build_readiness_report(db, business, route, event_source=event_source)
    report["case_id"] = case.id
    case.readiness_status = report["readiness_status"]
    case.route_outcome = route["outcome"]
    evaluation = dict(case.evaluation or {})
    evaluation["route"] = route
    evaluation["readiness"] = report
    case.evaluation = evaluation
    case.updated_at = datetime.now(timezone.utc)
    business.latest_case_id = case.id
    db.flush()
    record_audit(
        db, event_type="readiness_evaluated", entity_type="readiness_case", entity_id=case.id,
        session_id=business.session_id,
        detail={
            "readiness_status": report["readiness_status"],
            "route_outcome": route["outcome"],
            "missing_fields": len(report["missing_information"]["missing_fields"]),
            "actions": len(report["human_review_actions"]),
            "source": event_source,
        },
    )
    if idempotency_key:
        _record_idempotency(db, idempotency_key, "generate_readiness_report", case.id, business.session_id)
    return report


def get_report_for_case(db: Session, case_id: str) -> dict[str, Any]:
    case = db.get(ReadinessCase, case_id)
    if case is None:
        raise LookupError(f"Readiness case '{case_id}' was not found.")
    report = (case.evaluation or {}).get("readiness")
    if report:
        return report
    business = get_business_or_404(db, case.business_id)
    if business.latest_case_id != case.id:
        business.latest_case_id = case.id
    report = evaluate_readiness(db, business.id, event_source="report_fetch")
    if report.get("case_id") != case.id:
        # evaluate_readiness reuses the business's latest case; make sure this case has data.
        latest = db.get(ReadinessCase, report["case_id"]) if report.get("case_id") else None
        if latest is not None and latest.business_id == business.id:
            case = latest
    return report


def get_report_for_business(db: Session, business_id: str) -> dict[str, Any] | None:
    business = get_business_or_404(db, business_id)
    if business.latest_case_id:
        case = db.get(ReadinessCase, business.latest_case_id)
        if case and (case.evaluation or {}).get("readiness"):
            return case.evaluation["readiness"]
    return None
