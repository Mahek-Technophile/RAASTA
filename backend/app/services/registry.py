"""Read access to the seeded regulatory source registry and rules."""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RegulatorySource, RequirementRule


def load_sources(db: Session) -> dict[str, dict[str, Any]]:
    rows = db.scalars(select(RegulatorySource).order_by(RegulatorySource.id)).all()
    return {row.id: serialize_source(row) for row in rows}


def list_sources(db: Session) -> list[dict[str, Any]]:
    rows = db.scalars(select(RegulatorySource).order_by(RegulatorySource.id)).all()
    return [serialize_source(row) for row in rows]


def get_source(db: Session, source_id: str) -> dict[str, Any] | None:
    row = db.get(RegulatorySource, source_id)
    return serialize_source(row) if row else None


def serialize_source(row: RegulatorySource) -> dict[str, Any]:
    return {
        "id": row.id,
        "title": row.title,
        "authority": row.authority,
        "official_url": row.official_url,
        "document_type": row.document_type,
        "publication_date": row.publication_date,
        "effective_date": row.effective_date,
        "last_verified_date": row.last_verified_date,
        "relevant_section": row.relevant_section,
        "supports_summary": row.supports_summary,
        "version_notes": row.version_notes,
        "confidence": row.confidence,
        "status": row.status,
        "is_available": bool(row.is_available),
        "needs_verification": (not row.is_available) or row.status in {
            "UNAVAILABLE", "OUTDATED", "NEEDS_VERIFICATION", "SUPERSEDED",
        },
    }


def list_rules(db: Session, rule_type: str | None = None) -> list[RequirementRule]:
    stmt = select(RequirementRule).where(RequirementRule.active.is_(True)).order_by(RequirementRule.sort_order)
    if rule_type:
        stmt = stmt.where(RequirementRule.rule_type == rule_type)
    return list(db.scalars(stmt).all())


def serialize_rule(rule: RequirementRule) -> dict[str, Any]:
    return {
        "id": rule.id,
        "rule_type": rule.rule_type,
        "code": rule.code,
        "route_code": rule.route_code,
        "field_key": rule.field_key,
        "label": rule.label,
        "description": rule.description,
        "question": rule.question,
        "required": bool(rule.required),
        "stage": rule.stage,
        "category": rule.category,
        "source_id": rule.source_id,
        "technical_confirmation": bool(rule.technical_confirmation),
    }
