"""Regulatory engine endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database.session import get_db
from app.regulatory.rules import evaluate_route
from app.schemas.regulatory import RouteEvaluateRequest, ValidateCaseRequest
from app.services import regulatory_service
from app.services.registry import list_sources, load_sources

router = APIRouter(prefix="/api/regulatory", tags=["regulatory"])


@router.post("/evaluate-route")
def evaluate_evcs_route(payload: RouteEvaluateRequest, db=Depends(get_db)) -> dict:
    if payload.business_id:
        try:
            result = regulatory_service.evaluate_route_for_business(
                db, payload.business_id, overrides=payload.facts, persist=payload.persist,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if payload.persist:
            db.commit()
        return result
    if payload.facts is None:
        raise HTTPException(status_code=422, detail="Provide business_id or a facts object.")
    sources = load_sources(db)
    return evaluate_route(payload.facts, sources)


@router.get("/requirements")
def get_requirements(business_id: str | None = Query(default=None), db=Depends(get_db)) -> dict:
    try:
        return regulatory_service.get_requirements_payload(db, business_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/validate-case")
def validate_case(payload: ValidateCaseRequest, db=Depends(get_db)) -> dict:
    try:
        return regulatory_service.validate_case(
            db, business_id=payload.business_id, case_id=payload.case_id, data_override=payload.data,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/sources")
def get_sources(db=Depends(get_db)) -> dict:
    payload = regulatory_service.get_requirements_payload(db)
    sources = payload["sources"]
    return {
        "items": sources,
        "total": len(sources),
        "last_verified_date": "2026-12-24",
        "governance_note": (
            "Every displayed regulatory requirement points to a source ID. If a source is unavailable, "
            "outdated or contradictory, the affected requirement is marked 'Needs official confirmation'. "
            "RAASTA never invents fees, deadlines, tariff values, load limits or approval timelines."
        ),
        "official_links": {
            "application": payload["official_application_url"],
            "checklist": next(
                (item["official_url"] for item in sources if item["id"] == "SRC-MSEDCL-EVCS-DOCS"), None
            ),
        },
    }
