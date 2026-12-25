"""High-level regulatory operations used by APIs and Sarvam tools."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models import Business, ReadinessCase
from app.regulatory.checklist import DOCUMENT_REQUIREMENTS
from app.regulatory.constants import (
    DRAFT_BANNER,
    NOT_APPROVAL_DISCLAIMER,
    OFFICIAL_APPLICATION_URL,
    ROUTE_CODE,
    ROUTE_TITLE,
)
from app.regulatory.fields import (
    DECLARATION_SOURCE_NOTE,
    DECLARATION_TEXT,
    FIELD_SPECS,
    get_field_specs,
)
from app.regulatory.rules import evaluate_route
from app.regulatory.validation import validate_application_data
from app.services.audit import record_audit
from app.services.profile_service import (
    build_route_facts,
    collect_application_data,
    get_business_or_404,
    get_or_create_case,
)
from app.services.registry import (
    list_rules,
    list_sources,
    load_sources,
    serialize_rule,
)


def get_case_or_create(db: Session, business: Business) -> ReadinessCase:
    if business.latest_case_id:
        case = db.get(ReadinessCase, business.latest_case_id)
        if case is not None and case.business_id == business.id:
            return case
    case = ReadinessCase(
        business_id=business.id,
        route_code=ROUTE_CODE,
        facts={},
        evaluation={},
    )
    db.add(case)
    db.flush()
    business.latest_case_id = case.id
    return case


def evaluate_route_for_business(
    db: Session,
    business_id: str,
    overrides: dict[str, Any] | None = None,
    *,
    persist: bool = True,
    event_source: str = "api",
) -> dict[str, Any]:
    business = get_business_or_404(db, business_id)
    facts = build_route_facts(business)
    if overrides:
        facts.update(overrides)
    sources = load_sources(db)
    result = evaluate_route(facts, sources)
    case_id = None
    if persist:
        case = get_case_or_create(db, business)
        case.route_outcome = result["outcome"]
        case.facts = facts
        evaluation = dict(case.evaluation or {})
        evaluation["route"] = result
        case.evaluation = evaluation
        case.updated_at = datetime.now(timezone.utc)
        db.flush()
        case_id = case.id
        record_audit(
            db, event_type="route_evaluated", entity_type="readiness_case", entity_id=case.id,
            session_id=business.session_id, detail={"outcome": result["outcome"], "source": event_source},
        )
    return {"case_id": case_id, **result}


def validate_for_business(
    db: Session,
    business: Business,
    data_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    data = collect_application_data(business)
    if data_override:
        data.update(data_override)
    sources = load_sources(db)
    return validate_application_data(data, sources)


def validate_case(
    db: Session,
    *,
    business_id: str | None = None,
    case_id: str | None = None,
    data_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if business_id:
        business = get_business_or_404(db, business_id)
    elif case_id:
        case = db.get(ReadinessCase, case_id)
        if case is None:
            raise LookupError(f"Readiness case '{case_id}' was not found.")
        business = get_business_or_404(db, case.business_id)
    else:
        raise ValueError("Provide business_id or case_id.")
    result = validate_for_business(db, business, data_override)
    return {"business_id": business.id, "case_id": business.latest_case_id, **result}


def get_requirements_payload(db: Session, business_id: str | None = None) -> dict[str, Any]:
    sources = load_sources(db)
    rules = list_rules(db)
    rule_by_field = {rule.field_key: rule for rule in rules if rule.rule_type == "FIELD"}
    fields: list[dict[str, Any]] = []
    for spec in FIELD_SPECS:
        rule = rule_by_field.get(spec["key"])
        field = dict(spec)
        field["rule_id"] = rule.id if rule else f"FIELD-{spec['key']}"
        field["rule_code"] = rule.code if rule else f"FIELD_{spec['key'].upper()}"
        fields.append(field)

    docs: list[dict[str, Any]] = []
    for item in DOCUMENT_REQUIREMENTS:
        doc = dict(item)
        src = sources.get(item["source_id"], {})
        doc["source"] = {
            "id": item["source_id"],
            "title": src.get("title"),
            "official_url": src.get("official_url"),
            "is_available": src.get("is_available", True),
            "status": src.get("status"),
        }
        doc["verification_required"] = (not src.get("is_available", True)) or src.get("status") in {
            "UNAVAILABLE", "OUTDATED", "NEEDS_VERIFICATION", "SUPERSEDED",
        }
        docs.append(doc)

    source_items = []
    for src in sources.values():
        affected_fields = [spec["label"].rstrip(" *") for spec in FIELD_SPECS if spec["source_id"] == src["id"]]
        affected_docs = [item["title"] for item in DOCUMENT_REQUIREMENTS if item["source_id"] == src["id"]]
        route_statements: list[str] = []
        if src["id"] == "SRC-MOP-EVCI-2024":
            route_statements.append("EV charging station setting up and operation is de-licensed, subject to guidelines")
        if src["id"] in {"SRC-MERC-MYT-2025", "SRC-MSEDCL-TARIFF-PAGE"}:
            route_statements.append("Separate MSEDCL LT/HT EV charging tariff categories exist; category must be confirmed")
        if src["id"] == "SRC-MSEDCL-EVCS-FORM":
            route_statements.extend(["Dedicated EVCS form fields and options", "Official declaration and OTP handoff"])
        source_items.append({
            **src,
            "used_by": {
                "fields": affected_fields,
                "documents": affected_docs,
                "route_statements": route_statements,
            },
        })

    payload: dict[str, Any] = {
        "route_code": ROUTE_CODE,
        "route_title": ROUTE_TITLE,
        "fields": fields,
        "documents": docs,
        "sources": source_items,
        "declaration": {
            "paragraphs": DECLARATION_TEXT,
            "source_note": DECLARATION_SOURCE_NOTE,
            "source_id": "SRC-MSEDCL-EVCS-FORM",
            "manual_acceptance_required": True,
        },
        "official_application_url": OFFICIAL_APPLICATION_URL,
        "banner": DRAFT_BANNER,
        "disclaimer": NOT_APPROVAL_DISCLAIMER,
        "rules": [serialize_rule(rule) for rule in rules],
    }
    if business_id:
        business = get_business_or_404(db, business_id)
        validation = validate_for_business(db, business)
        payload["validation_summary"] = {
            "missing_fields": validation["missing_fields"],
            "completeness": validation["completeness"],
            "needs_official_confirmation": validation["needs_official_confirmation"],
        }
    return payload
