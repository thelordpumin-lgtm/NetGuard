"""Application configuration and environment detection for NetGuard."""

from __future__ import annotations

import shutil
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
_BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"

_WINDOWS_NMAP_CANDIDATES: tuple[Path, ...] = (
    Path(r"C:\Program Files (x86)\Nmap\nmap.exe"),
    Path(r"C:\Program Files\Nmap\nmap.exe"),
)


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables and `.env`."""

    app_name: str = "NetGuard"
    app_version: str = "0.1.0"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    database_url: str = "sqlite:///./netguard.db"
    demo_mode: bool = True

    default_monitoring_interval_seconds: int = 60
    default_latency_threshold_ms: float = 100.0
    default_packet_loss_threshold_pct: float = 5.0

    max_assessment_hosts: int = 64
    max_cidr_prefix_len: int = 24
    assessment_timeout_seconds: int = 30

    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=(".env", str(_BACKEND_ENV), str(_ROOT_ENV)),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Return non-empty CORS origin strings parsed from comma-separated config."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()


def detect_nmap_path() -> str | None:
    """Detect Nmap executable path on PATH or standard Windows install locations."""
    on_path = shutil.which("nmap")
    if on_path:
        return on_path

    for candidate in _WINDOWS_NMAP_CANDIDATES:
        if candidate.is_file():
            return str(candidate)

    return None
