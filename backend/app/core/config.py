"""Environment-backed application settings.

Secrets are read only on the server. The browser receives the public voice
configuration (organisation, workspace and app identifiers), never the API key.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent


def _default_database_url() -> str:
    db_path = (BACKEND_ROOT / "data" / "raasta.db").as_posix()
    return f"sqlite:///{db_path}"


def _default_upload_dir() -> str:
    return str(BACKEND_ROOT / "data" / "uploads")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "RAASTA API"
    app_version: str = "1.0.0"
    environment: str = "development"
    demo_mode: bool = True
    log_level: str = "INFO"

    database_url: str = ""
    upload_dir: str = ""

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"

    sarvam_api_key: str = ""
    sarvam_org_id: str = ""
    sarvam_workspace_id: str = ""
    sarvam_app_id: str = ""
    sarvam_agent_version: str = ""
    sarvam_base_url: str = "https://apps.sarvam.ai/api/app-runtime/"

    tool_api_key: str = "raasta-local-demo-tool-key-change-me"

    max_upload_mb: int = 10
    rate_limit_per_minute: int = 300
    rate_limit_enabled: bool = True
    seed_demo_on_startup: bool = False

    @property
    def resolved_database_url(self) -> str:
        return self.database_url or _default_database_url()

    @property
    def resolved_upload_dir(self) -> Path:
        path = Path(self.upload_dir) if self.upload_dir else Path(_default_upload_dir())
        if not path.is_absolute():
            path = BACKEND_ROOT / path
        return path

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def sarvam_missing_variables(self) -> list[str]:
        required = {
            "SARVAM_API_KEY": self.sarvam_api_key,
            "SARVAM_ORG_ID": self.sarvam_org_id,
            "SARVAM_WORKSPACE_ID": self.sarvam_workspace_id,
            "SARVAM_APP_ID": self.sarvam_app_id,
        }
        return [name for name, value in required.items() if not value.strip()]

    @property
    def sarvam_configured(self) -> bool:
        return not self.sarvam_missing_variables

    @property
    def sarvam_version_value(self) -> int | None:
        raw = self.sarvam_agent_version.strip()
        if raw.isdigit():
            return int(raw)
        return None

    @property
    def tool_key_is_default(self) -> bool:
        return self.tool_api_key == "raasta-local-demo-tool-key-change-me"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
