"""Create tables and upsert the source registry, field rules and document rules."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import SessionLocal, engine
from app.models import RegulatorySource, RequirementRule
from app.models.entities import Base
from app.regulatory.checklist import DOCUMENT_REQUIREMENTS
from app.regulatory.fields import FIELD_SPECS
from app.regulatory.sources import SOURCE_SEED

logger = logging.getLogger(__name__)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    get_settings().resolved_upload_dir.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        seed_reference_data(db)


def seed_reference_data(db: Session) -> None:
    now = datetime.now(timezone.utc)
    for item in SOURCE_SEED:
        existing = db.get(RegulatorySource, item["id"])
        if existing is None:
            db.add(RegulatorySource(**item))
        else:
            # Keep runtime availability/status edits (used for source-outage QA and
            # operations) while refreshing descriptive content.
            for key in (
                "title", "authority", "official_url", "document_type", "publication_date",
                "effective_date", "relevant_section", "supports_summary", "version_notes",
                "confidence",
            ):
                setattr(existing, key, item[key])
            existing.last_verified_date = item["last_verified_date"]
            existing.updated_at = now

    order = 0
    for spec in FIELD_SPECS:
        rule_id = f"FIELD-{spec['key']}"
        order += 1
        existing = db.get(RequirementRule, rule_id)
        values = {
            "rule_type": "FIELD",
            "code": f"FIELD_{spec['key'].upper()}",
            "route_code": "MSEDCL_EVCS_NEW_CONNECTION",
            "field_key": spec["key"],
            "label": spec["label"],
            "description": spec.get("help") or spec["label"],
            "question": spec["question"],
            "required": spec["required"],
            "stage": "APPLICATION",
            "category": spec["section"].upper(),
            "source_id": spec["source_id"],
            "technical_confirmation": spec["technical_confirmation"],
            "active": True,
            "sort_order": order,
        }
        if existing is None:
            db.add(RequirementRule(id=rule_id, **values))
        else:
            for key, value in values.items():
                setattr(existing, key, value)

    for item in DOCUMENT_REQUIREMENTS:
        rule_id = f"DOC-{item['code']}"
        order += 1
        existing = db.get(RequirementRule, rule_id)
        values = {
            "rule_type": "DOCUMENT",
            "code": item["code"],
            "route_code": "MSEDCL_EVCS_NEW_CONNECTION",
            "field_key": None,
            "label": item["title"],
            "description": item["description"],
            "question": item["question"],
            "required": bool(item["required_for_application"] or item["required_for_release"]),
            "stage": item["stage"],
            "category": "DOCUMENT",
            "source_id": item["source_id"],
            "technical_confirmation": False,
            "active": True,
            "sort_order": order,
        }
        if existing is None:
            db.add(RequirementRule(id=rule_id, **values))
        else:
            for key, value in values.items():
                setattr(existing, key, value)

    db.commit()
    logger.info("Reference data ready: %s sources, %s requirement rules", len(SOURCE_SEED), order)
