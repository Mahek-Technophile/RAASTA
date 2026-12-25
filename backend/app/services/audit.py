"""Audit helper. Details contain identifiers and status codes, never document text
or secrets."""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditEvent


def record_audit(
    db: Session,
    *,
    event_type: str,
    entity_type: str,
    entity_id: str | None = None,
    session_id: str | None = None,
    detail: dict[str, Any] | None = None,
) -> AuditEvent:
    event = AuditEvent(
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        session_id=session_id,
        detail=detail or {},
    )
    db.add(event)
    return event
