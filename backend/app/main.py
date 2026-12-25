"""FastAPI application entry point for RAASTA."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import applications, businesses, demo, documents, health, readiness, regulatory, sessions, tools, voice
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.core.rate_limit import RateLimitMiddleware
from app.database.init_db import init_db
from app.documents.storage import UploadValidationError
from app.regulatory.constants import DRAFT_BANNER, NOT_APPROVAL_DISCLAIMER, OFFICIAL_APPLICATION_URL
from app.services.profile_service import FieldError

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings = get_settings()
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.environment)
    init_db()
    logger.info("Database ready; Sarvam configured=%s; upload dir=%s", settings.sarvam_configured, settings.resolved_upload_dir)
    yield
    logger.info("Stopping RAASTA API")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="RAASTA API",
        version=settings.app_version,
        description=(
            "Regulatory Assistance & Smart Trade Access. A multilingual, voice-first navigator for the "
            "MSEDCL Electric Vehicle Charging Station New Connection application. RAASTA prepares "
            "drafts and readiness reports. It never submits applications, takes payments, performs OTP "
            "verification or grants approvals."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    if settings.rate_limit_enabled:
        app.add_middleware(RateLimitMiddleware, limit_per_minute=settings.rate_limit_per_minute)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-RAASTA-Tool-Key", "Authorization"],
        expose_headers=["Content-Disposition"],
    )

    @app.exception_handler(FieldError)
    async def field_error_handler(request: Request, exc: FieldError):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(UploadValidationError)
    async def upload_error_handler(request: Request, exc: UploadValidationError):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(LookupError)
    async def lookup_error_handler(request: Request, exc: LookupError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(PermissionError)
    async def permission_error_handler(request: Request, exc: PermissionError):
        return JSONResponse(status_code=403, content={"detail": str(exc)})

    @app.exception_handler(FileNotFoundError)
    async def file_error_handler(request: Request, exc: FileNotFoundError):
        return JSONResponse(status_code=404, content={"detail": "Requested file was not found."})

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception):
        # No request body, document text or personal data is written to logs.
        logger.error("Unhandled %s on %s %s", exc.__class__.__name__, request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred. Check the backend log for the error type."},
        )

    app.include_router(health.router)
    app.include_router(sessions.router)
    app.include_router(demo.router)
    app.include_router(businesses.router)
    app.include_router(regulatory.router)
    app.include_router(documents.router)
    app.include_router(applications.router)
    app.include_router(readiness.router)
    app.include_router(tools.router)
    app.include_router(voice.router)

    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "name": "RAASTA API",
            "full_form": "Regulatory Assistance & Smart Trade Access",
            "tagline": "Your voice. Your business. Your way through regulation.",
            "docs": "/docs",
            "health": "/health",
            "config_status": "/api/config/status",
            "official_application_url": OFFICIAL_APPLICATION_URL,
            "banner": DRAFT_BANNER,
            "disclaimer": NOT_APPROVAL_DISCLAIMER,
        }

    return app


app = create_app()
