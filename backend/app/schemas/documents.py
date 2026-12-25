"""Document upload and validation schemas."""
from __future__ import annotations

from pydantic import BaseModel, Field


class DocumentValidateRequest(BaseModel):
    confirmed_fields: list[str] | None = None
    corrections: dict[str, str] = Field(default_factory=dict)
    confirmation_note: str | None = Field(default=None, max_length=300)


class SampleDocumentsRequest(BaseModel):
    business_id: str
    include_d1: bool = False
    auto_extract: bool = True
