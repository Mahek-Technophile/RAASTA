"""Document upload, OCR extraction, confirmation and checklist endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status

from app.core.config import get_settings
from app.database.session import get_db
from app.documents import checklist as doc_service
from app.documents.storage import UploadValidationError
from app.schemas.documents import DocumentValidateRequest
from app.services.profile_service import get_business_or_404

router = APIRouter(tags=["documents"])


@router.post("/api/documents/upload", status_code=status.HTTP_201_CREATED)
async def upload_document_endpoint(
    business_id: str = Form(...),
    requirement_code: str | None = Form(default=None),
    file: UploadFile = File(...),
    db=Depends(get_db),
) -> dict:
    business = get_business_or_404(db, business_id)
    limit = get_settings().max_upload_bytes
    # Read at most one byte over the limit so a huge upload is not loaded fully.
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise UploadValidationError(
            f"File is larger than the {get_settings().max_upload_mb} MB limit."
        )
    try:
        doc = doc_service.upload_document(
            db, business, data=data, filename=file.filename or "upload",
            content_type=file.content_type, requirement_code=requirement_code or None,
        )
    except UploadValidationError:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    db.commit()
    db.refresh(doc)
    return {**doc_service.serialize_document(doc), "uploaded": True}


@router.get("/api/documents/checklist")
def get_document_checklist(business_id: str = Query(...), db=Depends(get_db)) -> dict:
    business = get_business_or_404(db, business_id)
    return doc_service.build_document_checklist(db, business)


@router.get("/api/businesses/{business_id}/documents")
def list_business_documents(business_id: str, db=Depends(get_db)) -> dict:
    business = get_business_or_404(db, business_id)
    checklist = doc_service.build_document_checklist(db, business)
    documents = [
        doc_service.serialize_document(doc)
        for doc in sorted(business.documents, key=lambda d: doc_service._as_utc(d.created_at), reverse=True)
    ]
    return {"business_id": business.id, "documents": documents, "checklist": checklist}


@router.get("/api/documents/{document_id}")
def get_document(document_id: str, db=Depends(get_db)) -> dict:
    doc = doc_service.get_document_or_404(db, document_id)
    return doc_service.serialize_document(doc)


@router.post("/api/documents/{document_id}/extract")
def extract_document_endpoint(document_id: str, db=Depends(get_db)) -> dict:
    doc = doc_service.get_document_or_404(db, document_id)
    try:
        doc = doc_service.extract_document(db, doc)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except UploadValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    db.commit()
    db.refresh(doc)
    warnings = []
    if doc.status == "UPLOADED":
        warnings.append("Text could not be read reliably. The document stays at 'Uploaded'. Check readability notes.")
    if doc.prompt_injection_flags:
        warnings.append("Untrusted instruction-like text was found inside this document. It was treated as data only and never followed.")
    return {**doc_service.serialize_document(doc), "extracted": doc.status != "UPLOADED", "ui_warnings": warnings}


@router.post("/api/documents/{document_id}/validate")
def validate_document_endpoint(document_id: str, payload: DocumentValidateRequest, db=Depends(get_db)) -> dict:
    doc = doc_service.get_document_or_404(db, document_id)
    try:
        doc = doc_service.validate_document(
            db, doc, confirmed_fields=payload.confirmed_fields, corrections=payload.corrections,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    db.commit()
    db.refresh(doc)
    return doc_service.serialize_document(doc)
