"""Health check and runtime capability schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class HealthRead(BaseModel):
    """Runtime health and capability snapshot."""

    model_config = ConfigDict(from_attributes=True)

    status: str
    database: str
    demo_mode: bool
    nmap_available: bool
    nmap_path: str | None = None
    scheduler_running: bool = False
    version: str
    environment: str
