"""Demo mode: synthetic VoltForge profile and synthetic sample documents."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.database.session import get_db
from app.documents.checklist import build_document_checklist, serialize_document
from app.schemas.documents import SampleDocumentsRequest
from app.services import demo_service
from app.services.profile_service import get_business_detail
from app.services.session_service import create_session, serialize_session

router = APIRouter(prefix="/api/demo", tags=["demo"])


class DemoSessionRequest(BaseModel):
    language: str = Field(default="en", max_length=30)
    mode: str = Field(default="demo", max_length=20)
    user_identifier: str | None = Field(default=None, max_length=120)


@router.post("/session", status_code=status.HTTP_201_CREATED)
def create_demo(payload: DemoSessionRequest | None = None, db=Depends(get_db)) -> dict:
    payload = payload or DemoSessionRequest()
    allowed_languages = {"en", "hi", "mr", "hinglish", "marathi-english"}
    if payload.language not in allowed_languages:
        raise HTTPException(status_code=422, detail=f"language must be one of {sorted(allowed_languages)}")
    session, welcome = create_session(
        db, language=payload.language, mode=payload.mode,
        user_identifier=payload.user_identifier or "demo-voltforge", profile="demo",
    )
    db.commit()
    db.refresh(session)
    data = serialize_session(session)
    data["welcome_message"] = welcome
    data["synthetic"] = True
    data["notice"] = (
        "Synthetic demonstration profile for VoltForge ChargePoint Pvt. Ltd. Unknown values are marked "
        "TO_BE_CONFIRMED. No real address, consumer number, load, contract demand, tax ID or contact detail is invented."
    )
    return data


@router.post("/sample-documents", status_code=status.HTTP_201_CREATED)
def generate_sample_documents(payload: SampleDocumentsRequest, db=Depends(get_db)) -> dict:
    from app.services.profile_service import get_business_or_404

    try:
        business = get_business_or_404(db, payload.business_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    result = demo_service.generate_synthetic_documents(db, business, include_d1=payload.include_d1)
    db.commit()
    checklist = build_document_checklist(db, business)
    return {
        "created": result["created"],
        "synthetic": True,
        "notice": result["notice"],
        "checklist": checklist,
        "profile_progress": get_business_detail(db, business.id)["application_progress"],
    }
