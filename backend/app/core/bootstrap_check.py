"""Shared API helper functions."""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Business
from app.services.profile_service import get_business_or_404 as _get_business


def require_business(db: Session, business_id: str) -> Business:
    try:
        return _get_business(db, business_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
