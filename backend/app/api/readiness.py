"""Readiness evaluation, report and PDF endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response

from app.database.session import get_db
from app.reports.pdf import build_readiness_pdf
from app.schemas.application import ReadinessEvaluateRequest
from app.services import readiness_service

router = APIRouter(prefix="/api/readiness", tags=["readiness"])


@router.post("/evaluate")
def evaluate_readiness(payload: ReadinessEvaluateRequest, db=Depends(get_db)) -> dict:
    try:
        report = readiness_service.evaluate_readiness(
            db, payload.business_id, idempotency_key=payload.idempotency_key, event_source="api",
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    db.commit()
    return report


@router.get("/{case_id}/report")
def get_readiness_report(case_id: str, db=Depends(get_db)) -> dict:
    try:
        report = readiness_service.get_report_for_case(db, case_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    db.commit()
    return report


@router.get("/{case_id}/export/pdf")
def export_readiness_pdf(case_id: str, db=Depends(get_db)) -> Response:
    try:
        report = readiness_service.get_report_for_case(db, case_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    db.commit()
    pdf = build_readiness_pdf(report)
    filename = f"RAASTA_readiness_report_{case_id[:8]}.pdf"
    return Response(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
