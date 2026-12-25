"""Application draft endpoints. RAASTA never submits to MSEDCL."""
from __future__ import annotations

import json
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse

from app.database.session import get_db
from app.reports.pdf import build_application_pdf
from app.schemas.application import DraftGenerateRequest, DraftPatchRequest
from app.services import draft_service
from app.services.profile_service import get_business_or_404

router = APIRouter(prefix="/api/applications", tags=["application"])


@router.post("/draft", status_code=status.HTTP_201_CREATED)
def generate_application_draft(payload: DraftGenerateRequest, db=Depends(get_db)) -> dict:
    try:
        draft, business, reused = draft_service.generate_draft(
            db, payload.business_id, idempotency_key=payload.idempotency_key, event_source="api",
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    db.commit()
    db.refresh(draft)
    return draft_service.serialize_draft(draft, business, reused=reused)


@router.get("/{application_id}")
def get_application(application_id: str, db=Depends(get_db)) -> dict:
    try:
        draft = draft_service.get_draft_or_404(db, application_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    business = get_business_or_404(db, draft.business_id)
    return draft_service.serialize_draft(draft, business)


@router.patch("/{application_id}")
def patch_application(application_id: str, payload: DraftPatchRequest, db=Depends(get_db)) -> dict:
    try:
        draft = draft_service.get_draft_or_404(db, application_id)
        draft, changed = draft_service.update_draft(db, draft, payload.data, event_source="api")
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    business = get_business_or_404(db, draft.business_id)
    db.commit()
    db.refresh(draft)
    data = draft_service.serialize_draft(draft, business)
    data["changed"] = changed
    return data


@router.get("/{application_id}/export/pdf")
def export_application_pdf(application_id: str, db=Depends(get_db)) -> Response:
    try:
        draft = draft_service.get_draft_or_404(db, application_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    business = get_business_or_404(db, draft.business_id)
    payload = draft_service.serialize_draft(draft, business)
    pdf = build_application_pdf(payload, {
        "name": business.name, "declaration_accepted": business.declaration_accepted,
    })
    filename = f"RAASTA_application_draft_v{draft.version}.pdf"
    return Response(
        content=pdf, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{application_id}/export/json")
def export_application_json(application_id: str, db=Depends(get_db)) -> JSONResponse:
    try:
        draft = draft_service.get_draft_or_404(db, application_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    business = get_business_or_404(db, draft.business_id)
    payload = draft_service.draft_export_json(draft, business)
    raw = json.dumps(payload, ensure_ascii=False, indent=2)
    filename = f"RAASTA_application_draft_v{draft.version}.json"
    return JSONResponse(
        content=json.loads(raw),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
