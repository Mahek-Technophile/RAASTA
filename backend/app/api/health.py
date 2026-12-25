"""Health and configuration status endpoints (no secrets are returned)."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.config import get_settings
from app.database.session import database_backend
from app.documents.ocr import available_engines
from app.regulatory.constants import (
    DEMO_BUSINESS_NAME,
    OFFICIAL_APPLICATION_URL,
    OFFICIAL_CHECKLIST_URL,
    ROUTE_CODE,
    ROUTE_TITLE,
)

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "time": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/api/config/status")
def config_status() -> dict:
    settings = get_settings()
    engines = available_engines()
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "demo_mode": settings.demo_mode,
        "database": {
            "backend": database_backend(),
            "configured": True,
        },
        "sarvam": {
            "configured": settings.sarvam_configured,
            "proxy_ready": settings.sarvam_configured,
            "missing_variables": settings.sarvam_missing_variables,
            "api_key_set": bool(settings.sarvam_api_key),
            "org_id_set": bool(settings.sarvam_org_id),
            "workspace_id_set": bool(settings.sarvam_workspace_id),
            "app_id_set": bool(settings.sarvam_app_id),
            "agent_version_set": bool(settings.sarvam_agent_version.strip()),
            "base_url": settings.sarvam_base_url,
            "note": (
                "Voice is ready. The browser uses the backend signed-URL proxy; the API key is never sent to the client."
                if settings.sarvam_configured
                else "Voice is not connected until all four Sarvam variables are set. Text guide and the rest of RAASTA work without them."
            ),
        },
        "tool_api": {
            "configured": bool(settings.tool_api_key),
            "uses_default_key": settings.tool_key_is_default,
            "header": "X-RAASTA-Tool-Key",
        },
        "ocr": engines,
        "limits": {
            "max_upload_mb": settings.max_upload_mb,
            "rate_limit_per_minute": settings.rate_limit_per_minute,
            "rate_limit_enabled": settings.rate_limit_enabled,
        },
        "official_application_url": OFFICIAL_APPLICATION_URL,
        "official_checklist_url": OFFICIAL_CHECKLIST_URL,
        "route_code": ROUTE_CODE,
        "route_title": ROUTE_TITLE,
        "demo_business_name": DEMO_BUSINESS_NAME,
        "privacy_notice": (
            "RAASTA stores the profile, transcripts and uploaded documents on this server for the demo. "
            "Use synthetic data. Do not upload real identity documents unless you are ready to store them locally."
        ),
    }


@router.get("/api/voice/config")
def voice_config() -> dict:
    """Public connection details for the browser SDK.

    The API key is never included. The SDK points baseUrl at /api/sarvam/ and
    sends an empty apiKey; the backend proxy adds X-API-Key server-side.
    """
    settings = get_settings()
    if not settings.sarvam_configured:
        return {
            "available": False,
            "reason": "Sarvam Voice Agents is not configured. Set the missing environment variables on the backend.",
            "missing_variables": settings.sarvam_missing_variables,
        }
    return {
        "available": True,
        "proxy_base": "/api/sarvam/",
        "org_id": settings.sarvam_org_id,
        "workspace_id": settings.sarvam_workspace_id,
        "app_id": settings.sarvam_app_id,
        "agent_version": settings.sarvam_version_value,
        "api_key_exposed": False,
        "initial_language_names": {
            "en": "English",
            "hi": "Hindi",
            "mr": "Marathi",
        },
        "note": "API key stays on the backend. The proxy only signs a WebSocket URL for the configured agent.",
    }
