"""Sarvam Voice Agents signed-URL proxy.

The browser SDK (@sarvam/voice-agents-sdk/browser) is pointed at baseUrl
"/api/sarvam/" with an empty apiKey. The SDK requests:

  GET <baseUrl>orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url
      ?interaction_type=call&version=<optional>

This route forwards that exact request to the official Sarvam app-runtime API
and adds X-API-Key on the server. No API key ever reaches the browser.
"""
from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, HTTPException, Request

from app.core.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/sarvam", tags=["voice"])

ALLOWED_QUERY_KEYS = {"interaction_type", "version"}


@router.get("/orgs/{org_id}/workspaces/{workspace_id}/apps/{app_id}/url")
async def proxy_signed_url(org_id: str, workspace_id: str, app_id: str, request: Request) -> dict:
    settings = get_settings()
    if not settings.sarvam_configured:
        raise HTTPException(
            status_code=503,
            detail="Sarvam Voice Agents is not configured on this server. Set SARVAM_API_KEY, SARVAM_ORG_ID, SARVAM_WORKSPACE_ID and SARVAM_APP_ID.",
        )
    # Only the configured agent may be signed. This is not an open proxy.
    if (
        org_id != settings.sarvam_org_id
        or workspace_id != settings.sarvam_workspace_id
        or app_id != settings.sarvam_app_id
    ):
        raise HTTPException(status_code=404, detail="Configured Sarvam agent not found.")

    params: dict[str, str] = {}
    for key in ALLOWED_QUERY_KEYS:
        value = request.query_params.get(key)
        if value is not None:
            params[key] = value
    if "interaction_type" in params and params["interaction_type"] not in {"call", "chat"}:
        raise HTTPException(status_code=422, detail="Unsupported interaction_type for the voice proxy.")
    if "version" in params:
        if not params["version"].isdigit():
            raise HTTPException(status_code=422, detail="version must be a committed agent version number.")

    upstream_url = (
        settings.sarvam_base_url.rstrip("/")
        + f"/orgs/{settings.sarvam_org_id}/workspaces/{settings.sarvam_workspace_id}/apps/{settings.sarvam_app_id}/url"
    )
    headers = {
        "X-API-Key": settings.sarvam_api_key,
        "Accept": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            upstream = await client.get(upstream_url, params=params or None, headers=headers)
    except httpx.TimeoutException as exc:
        logger.warning("Sarvam signed URL request timed out")
        raise HTTPException(status_code=504, detail="Sarvam signed URL request timed out. Try again.") from exc
    except httpx.HTTPError as exc:
        logger.warning("Sarvam signed URL request failed: %s", exc.__class__.__name__)
        raise HTTPException(status_code=502, detail="Could not reach Sarvam. Check network access and try again.") from exc

    if upstream.status_code >= 400:
        logger.warning("Sarvam signed URL upstream status %s", upstream.status_code)
        if upstream.status_code in {401, 403}:
            detail = "Sarvam rejected the server credentials. Check SARVAM_API_KEY and the agent identifiers."
        elif upstream.status_code == 404:
            detail = "Sarvam could not find the configured agent. Check SARVAM_ORG_ID, SARVAM_WORKSPACE_ID and SARVAM_APP_ID, and confirm the agent has a committed version."
        elif upstream.status_code == 429:
            detail = "Sarvam rate limit reached. Wait and try again."
        else:
            detail = f"Sarvam signed URL request failed with status {upstream.status_code}."
        raise HTTPException(status_code=upstream.status_code if upstream.status_code in {401, 403, 404, 429} else 502, detail=detail)

    try:
        payload = upstream.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Sarvam returned an unexpected response.") from exc
    if not isinstance(payload, dict) or "url" not in payload or "reference_id" not in payload:
        raise HTTPException(
            status_code=502,
            detail="Sarvam did not return a signed URL. Confirm that the agent has a committed version.",
        )
    return payload
