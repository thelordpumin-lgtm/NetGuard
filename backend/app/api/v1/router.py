"""API v1 router aggregating all resource endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    alerts,
    assessments,
    audit_logs,
    devices,
    findings,
    health,
    metrics,
    monitoring,
    reports,
    settings,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(devices.router)
api_v1_router.include_router(monitoring.router)
api_v1_router.include_router(metrics.router)
api_v1_router.include_router(assessments.router)
api_v1_router.include_router(findings.router)
api_v1_router.include_router(alerts.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(settings.router)
api_v1_router.include_router(audit_logs.router)
