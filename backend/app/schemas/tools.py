"""Sarvam agent tool request schemas (all tools use POST + JSON + shared secret)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ToolBaseRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    business_id: str | None = None
    session_id: str | None = None
    interaction_id: str | None = Field(default=None, max_length=120)
    idempotency_key: str | None = Field(default=None, max_length=120)


class GetBusinessProfileRequest(ToolBaseRequest):
    business_id: str


class EvaluateRouteRequest(ToolBaseRequest):
    business_id: str
    facts: dict[str, Any] | None = None


class GetApplicationRequirementsRequest(ToolBaseRequest):
    business_id: str


class SaveBusinessAnswerRequest(ToolBaseRequest):
    business_id: str
    answers: dict[str, Any] = Field(default_factory=dict)
    confirmed: bool = False


class GetMissingInformationRequest(ToolBaseRequest):
    business_id: str
    limit: int = Field(default=3, ge=1, le=15)


class GetDocumentChecklistRequest(ToolBaseRequest):
    business_id: str


class ValidateApplicationDataRequest(ToolBaseRequest):
    business_id: str


class GenerateApplicationDraftRequest(ToolBaseRequest):
    business_id: str


class GenerateReadinessReportRequest(ToolBaseRequest):
    business_id: str


class GetRegulatorySourceRequest(ToolBaseRequest):
    source_id: str | None = None
    topic: str | None = None
