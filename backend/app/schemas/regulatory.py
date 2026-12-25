"""Regulatory engine request schemas."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RouteEvaluateRequest(BaseModel):
    business_id: str | None = None
    facts: dict[str, Any] | None = None
    persist: bool = True


class ValidateCaseRequest(BaseModel):
    business_id: str | None = None
    case_id: str | None = None
    data: dict[str, Any] | None = None


class RequirementQuery(BaseModel):
    business_id: str | None = None


class ToolSourceRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    source_id: str | None = Field(default=None, max_length=80)
    topic: str | None = Field(default=None, max_length=120)
    business_id: str | None = None
