"""Application draft and readiness request schemas."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DraftGenerateRequest(BaseModel):
    business_id: str
    idempotency_key: str | None = Field(default=None, max_length=120)


class DraftPatchRequest(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, max_length=120)


class ReadinessEvaluateRequest(BaseModel):
    business_id: str
    idempotency_key: str | None = Field(default=None, max_length=120)
