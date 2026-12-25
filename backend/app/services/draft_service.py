"""Application draft generation and editing (never submission)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ApplicationDraft, Business
from app.regulatory.constants import (
    DRAFT_BANNER,
    NOT_APPROVAL_DISCLAIMER,
    OFFICIAL_APPLICATION_URL,
    OFFICIAL_CHECKLIST_URL,
)
from app.regulatory.fields import DECLARATION_SOURCE_NOTE, DECLARATION_TEXT, FIELD_SPECS
from app.regulatory.validation import validate_application_data
from app.services.audit import record_audit
from app.services.profile_service import (
    apply_data,
    collect_application_data,
    get_business_or_404,
)
from app.services.registry import load_sources

SUBMISSION_NOTE = (
    "RAASTA does not submit applications to MSEDCL, does not take payments and does not "
    "complete OTP verification. Continue manually on the official MSEDCL portal."
)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def _source_map(sources: dict[str, dict]) -> dict[str, dict[str, Any]]:
    mapping: dict[str, dict[str, Any]] = {}
    for spec in FIELD_SPECS:
        src = sources.get(spec["source_id"], {})
        mapping[spec["key"]] = {
            "source_id": spec["source_id"],
            "title": src.get("title"),
            "official_url": src.get("official_url"),
            "section": src.get("relevant_section"),
            "is_available": src.get("is_available", True),
            "status": src.get("status"),
        }
    return mapping


def _content_hash(business: Business, data: dict[str, Any]) -> str:
    payload = {
        "data": data,
        "declaration_accepted": bool(business.declaration_accepted),
        "declaration_place": business.declaration_place,
    }
    raw = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_draft_fields(business: Business, sources: dict[str, dict]) -> dict[str, Any]:
    data = collect_application_data(business)
    validation = validate_application_data(data, sources)
    return {
        "data": data,
        "validation": validation,
        "content_hash": _content_hash(business, data),
        "source_map": _source_map(sources),
    }


def _apply_built_fields(draft: ApplicationDraft, built: dict[str, Any]) -> None:
    validation = built["validation"]
    draft.data = built["data"]
    draft.missing_fields = validation["missing_fields"]
    draft.errors = validation["errors"]
    draft.warnings = validation["warnings"]
    draft.technical_confirmations = validation["technical_confirmations"]
    draft.source_map = built["source_map"]
    draft.completeness = validation["completeness"]
    draft.content_hash = built["content_hash"]
    draft.version = max(1, draft.version)
    draft.status = "DRAFT_ONLY"
    draft.banner = DRAFT_BANNER
    draft.generated_at = datetime.now(timezone.utc)
    draft.updated_at = draft.generated_at


def _latest_draft(db: Session, business: Business) -> ApplicationDraft | None:
    if business.latest_application_id:
        draft = db.get(ApplicationDraft, business.latest_application_id)
        if draft is not None and draft.business_id == business.id:
            return draft
    return db.scalars(
        select(ApplicationDraft).where(ApplicationDraft.business_id == business.id)
        .order_by(ApplicationDraft.created_at.desc())
    ).first()


def serialize_draft(draft: ApplicationDraft, business: Business, *, reused: bool = False) -> dict[str, Any]:
    validations = {
        "is_valid": not draft.missing_fields and not draft.errors,
        "completeness": draft.completeness or {},
        "needs_official_confirmation": bool(draft.warnings and any(w.get("code") == "SOURCE_UNAVAILABLE" for w in draft.warnings)),
    }
    return {
        "id": draft.id,
        "business_id": draft.business_id,
        "case_id": draft.case_id,
        "version": draft.version,
        "status": draft.status,
        "banner": draft.banner,
        "is_submitted": False,
        "official_application_id": None,
        "data": draft.data,
        "missing_fields": draft.missing_fields,
        "errors": draft.errors,
        "warnings": draft.warnings,
        "technical_confirmations": draft.technical_confirmations,
        "source_map": draft.source_map,
        "content_hash": draft.content_hash,
        "reused": reused,
        "generated_at": _iso(draft.generated_at),
        "updated_at": _iso(draft.updated_at),
        "official_application_url": OFFICIAL_APPLICATION_URL,
        "official_checklist_url": OFFICIAL_CHECKLIST_URL,
        "declaration": {
            "accepted": bool(business.declaration_accepted),
            "accepted_at": _iso(business.declaration_accepted_at),
            "place": business.declaration_place,
            "paragraphs": DECLARATION_TEXT,
            "source_note": DECLARATION_SOURCE_NOTE,
            "manual_acceptance_required": True,
        },
        "submission_note": SUBMISSION_NOTE,
        "disclaimer": NOT_APPROVAL_DISCLAIMER,
        "validation_summary": validations,
    }


def generate_draft(
    db: Session,
    business_id: str,
    *,
    idempotency_key: str | None = None,
    event_source: str = "api",
) -> tuple[ApplicationDraft, Business, bool]:
    business = get_business_or_404(db, business_id)
    sources = load_sources(db)
    built = build_draft_fields(business, sources)
    latest = _latest_draft(db, business)

    if latest is not None and latest.content_hash == built["content_hash"]:
        # Idempotent: do not create duplicate drafts for unchanged data.
        return latest, business, True

    if idempotency_key:
        existing = _find_idempotency(db, idempotency_key, "generate_application_draft")
        if existing and existing.entity_id:
            draft = db.get(ApplicationDraft, existing.entity_id)
            if draft is not None and draft.business_id == business.id:
                return draft, business, True

    from app.services.profile_service import get_or_create_case

    case = get_or_create_case(db, business)
    next_version = (latest.version + 1) if latest is not None else 1
    draft = ApplicationDraft(
        business_id=business.id,
        case_id=case.id,
        version=next_version,
        status="DRAFT_ONLY",
        banner=DRAFT_BANNER,
        content_hash="",
    )
    db.add(draft)
    db.flush()
    _apply_built_fields(draft, built)
    business.latest_application_id = draft.id
    db.flush()
    record_audit(
        db, event_type="draft_generated", entity_type="application_draft", entity_id=draft.id,
        session_id=business.session_id,
        detail={
            "version": draft.version,
            "missing_count": len(draft.missing_fields),
            "error_count": len(draft.errors),
            "idempotency_key_used": bool(idempotency_key),
            "source": event_source,
        },
    )
    if idempotency_key:
        _record_idempotency(db, idempotency_key, "generate_application_draft", draft.id, business.session_id)
    return draft, business, False


def _find_idempotency(db: Session, key: str, event_type: str):
    from app.models import AuditEvent

    return db.scalars(
        select(AuditEvent).where(
            AuditEvent.event_type == "tool_idempotency",
            AuditEvent.entity_id == key,
            AuditEvent.entity_type == event_type,
        ).order_by(AuditEvent.created_at.desc())
    ).first()


def _record_idempotency(db: Session, key: str, event_type: str, entity_id: str | None, session_id: str | None) -> None:
    record_audit(
        db, event_type="tool_idempotency", entity_type=event_type, entity_id=key,
        session_id=session_id, detail={"operation": event_type, "result_id": entity_id},
    )


def get_draft_or_404(db: Session, application_id: str) -> ApplicationDraft:
    draft = db.get(ApplicationDraft, application_id)
    if draft is None:
        raise LookupError(f"Application draft '{application_id}' was not found.")
    return draft


def update_draft(
    db: Session,
    draft: ApplicationDraft,
    data_patch: dict[str, Any],
    *,
    event_source: str = "api",
) -> tuple[ApplicationDraft, bool]:
    business = get_business_or_404(db, draft.business_id)
    if not data_patch:
        return draft, False
    if "declaration_accepted" in data_patch:
        raise PermissionError(
            "The official declaration cannot be edited through the draft. "
            "Accept it explicitly after reading it yourself."
        )
    changed = apply_data(db, business, data_patch, allow_declaration=False)
    db.flush()
    sources = load_sources(db)
    built = build_draft_fields(business, sources)
    if built["content_hash"] == draft.content_hash:
        return draft, False
    old_hash = draft.content_hash
    _apply_built_fields(draft, built)
    draft.version = max(1, draft.version) + 1
    db.flush()
    record_audit(
        db, event_type="draft_edited", entity_type="application_draft", entity_id=draft.id,
        session_id=business.session_id,
        detail={"changed_fields": changed, "version": draft.version, "hash_changed": old_hash != built["content_hash"], "source": event_source},
    )
    return draft, True


def draft_export_json(draft: ApplicationDraft, business: Business) -> dict[str, Any]:
    payload = serialize_draft(draft, business)
    return {
        "banner": DRAFT_BANNER,
        "status": "DRAFT_ONLY",
        "is_submitted": False,
        "official_application_id": None,
        "application": payload["data"],
        "missing_fields": payload["missing_fields"],
        "errors": payload["errors"],
        "warnings": payload["warnings"],
        "technical_confirmations": payload["technical_confirmations"],
        "source_map": payload["source_map"],
        "declaration": payload["declaration"],
        "official_application_url": OFFICIAL_APPLICATION_URL,
        "submission_note": SUBMISSION_NOTE,
        "disclaimer": NOT_APPROVAL_DISCLAIMER,
        "generated_at": payload["generated_at"],
        "version": payload["version"],
    }
