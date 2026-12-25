"""Shared-secret authentication for Sarvam agent tools."""
from __future__ import annotations

import hmac

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def verify_tool_key(x_raasta_tool_key: str | None = Header(default=None)) -> None:
    """Validate the shared secret used by Sarvam HTTP tools.

    The comparison is constant-time. The endpoint returns 401 when the header
    is missing or wrong, so internal tools are not exposed publicly.
    """
    expected = get_settings().tool_api_key
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Tool authentication is not configured.",
        )
    if not x_raasta_tool_key or not hmac.compare_digest(x_raasta_tool_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing tool key.",
        )
