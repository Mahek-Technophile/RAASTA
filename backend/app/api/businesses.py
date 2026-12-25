"""Business, site, charger and declaration endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.database.session import get_db
from app.models import Charger, Site
from app.schemas.business import (
    BusinessCreate,
    BusinessPatch,
    ChargerCreate,
    DeclarationAccept,
    SiteCreate,
    SitePatch,
)
from app.services import profile_service
from app.services.audit import record_audit

router = APIRouter(tags=["business"])


class ChargerListReplace(BaseModel):
    chargers: list[ChargerCreate] = Field(default_factory=list)


def _detail(db, business_id: str) -> dict:
    return profile_service.get_business_detail(db, business_id)


@router.post("/api/businesses", status_code=status.HTTP_201_CREATED)
def create_business(payload: BusinessCreate, db=Depends(get_db)) -> dict:
    if payload.session_id:
        from app.models import UserSession

        session = db.get(UserSession, payload.session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found.")
        if session.business is not None:
            raise HTTPException(status_code=409, detail="This session already has a business profile.")
    business = profile_service.create_business(
        db,
        name=payload.name,
        session_id=payload.session_id,
        is_synthetic=payload.is_synthetic,
        business_type=payload.business_type,
        entity_type=payload.entity_type,
        description=payload.description,
        is_establishing_ev_station=payload.is_establishing_ev_station,
    )
    if payload.station_facility_type:
        profile_service.apply_data(db, business, {"station_facility_type": payload.station_facility_type})
    db.commit()
    db.refresh(business)
    return _detail(db, business.id)


@router.get("/api/businesses/{business_id}")
def get_business(business_id: str, db=Depends(get_db)) -> dict:
    try:
        return _detail(db, business_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/api/businesses/{business_id}")
def patch_business(business_id: str, payload: BusinessPatch, db=Depends(get_db)) -> dict:
    business = profile_service.get_business_or_404(db, business_id)
    changes = payload.model_dump(exclude_unset=True)
    if changes:
        changed = profile_service.apply_data(db, business, changes)
        record_audit(
            db, event_type="business_updated", entity_type="business", entity_id=business.id,
            session_id=business.session_id, detail={"fields": changed},
        )
        db.commit()
        db.refresh(business)
    return _detail(db, business.id)


@router.post("/api/businesses/{business_id}/site")
def upsert_site(business_id: str, payload: SiteCreate, db=Depends(get_db)) -> dict:
    business = profile_service.get_business_or_404(db, business_id)
    changes = payload.model_dump(exclude_unset=True)
    if changes:
        changed = profile_service.apply_data(db, business, changes)
        record_audit(
            db, event_type="site_updated", entity_type="site", entity_id=business.site.id if business.site else None,
            session_id=business.session_id, detail={"fields": changed},
        )
        db.commit()
        db.refresh(business)
    return _detail(db, business.id)


@router.patch("/api/sites/{site_id}")
def patch_site(site_id: str, payload: SitePatch, db=Depends(get_db)) -> dict:
    site = db.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found.")
    business = profile_service.get_business_or_404(db, site.business_id)
    changes = payload.model_dump(exclude_unset=True)
    if changes:
        changed = profile_service.apply_data(db, business, changes)
        record_audit(
            db, event_type="site_updated", entity_type="site", entity_id=site.id,
            session_id=business.session_id, detail={"fields": changed},
        )
        db.commit()
        db.refresh(business)
    return _detail(db, business.id)


@router.post("/api/sites/{site_id}/chargers", status_code=status.HTTP_201_CREATED)
def add_charger(site_id: str, payload: ChargerCreate, db=Depends(get_db)) -> dict:
    site = db.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found.")
    business = profile_service.get_business_or_404(db, site.business_id)
    rows = profile_service.canonical_charger_rows([payload.model_dump()])
    if not rows:
        raise HTTPException(status_code=422, detail="charger_type is required.")
    row = rows[0]
    existing = next((item for item in site.chargers if item.charger_type == row["charger_type"]), None)
    if existing:
        existing.quantity = row["quantity"]
        existing.other_description = row["other_description"]
        existing.notes = payload.notes
    else:
        db.add(Charger(site_id=site.id, notes=payload.notes, **row))
    db.flush()
    record_audit(
        db, event_type="charger_saved", entity_type="site", entity_id=site.id,
        session_id=business.session_id, detail={"charger_type": row["charger_type"]},
    )
    db.commit()
    db.refresh(business)
    return _detail(db, business.id)


@router.put("/api/sites/{site_id}/chargers")
def replace_chargers(site_id: str, payload: ChargerListReplace, db=Depends(get_db)) -> dict:
    site = db.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found.")
    business = profile_service.get_business_or_404(db, site.business_id)
    rows = [item.model_dump() for item in payload.chargers]
    changed = profile_service.apply_data(db, business, {"chargers": rows})
    record_audit(
        db, event_type="chargers_replaced", entity_type="site", entity_id=site.id,
        session_id=business.session_id, detail={"fields": changed, "count": len(payload.chargers)},
    )
    db.commit()
    db.refresh(business)
    return _detail(db, business.id)


@router.delete("/api/sites/{site_id}/chargers/{charger_id}")
def delete_charger(site_id: str, charger_id: str, db=Depends(get_db)) -> dict:
    site = db.get(Site, site_id)
    if site is None:
        raise HTTPException(status_code=404, detail="Site not found.")
    charger = db.get(Charger, charger_id)
    if charger is None or charger.site_id != site.id:
        raise HTTPException(status_code=404, detail="Charger not found.")
    business = profile_service.get_business_or_404(db, site.business_id)
    db.delete(charger)
    record_audit(
        db, event_type="charger_deleted", entity_type="site", entity_id=site.id,
        session_id=business.session_id, detail={"charger_type": charger.charger_type},
    )
    db.commit()
    db.refresh(business)
    return _detail(db, business.id)


@router.post("/api/businesses/{business_id}/declaration/accept")
def accept_declaration(business_id: str, payload: DeclarationAccept, db=Depends(get_db)) -> dict:
    business = profile_service.get_business_or_404(db, business_id)
    if not payload.confirmed_by_user:
        raise HTTPException(
            status_code=422,
            detail="The user must personally read and confirm the official declaration. confirmed_by_user must be true.",
        )
    if payload.accepted and not payload.place and not business.declaration_place:
        raise HTTPException(
            status_code=422,
            detail="Enter the place for the declaration (Place is required on the official MSEDCL form).",
        )
    profile_service.accept_declaration(db, business, accepted=payload.accepted, place=payload.place)
    db.commit()
    db.refresh(business)
    return _detail(db, business.id)
