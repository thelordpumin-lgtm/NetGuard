"""API v1 router aggregating all resource endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import audit_logs, devices, health, settings

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(devices.router)
api_v1_router.include_router(settings.router)
api_v1_router.include_router(audit_logs.router)
