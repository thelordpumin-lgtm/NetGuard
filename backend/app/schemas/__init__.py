"""Pydantic schema exports for NetGuard API."""

from app.schemas.audit_log import AuditLogRead
from app.schemas.common import (
    ApiResponse,
    ErrorBody,
    ErrorDetail,
    ErrorResponse,
    PaginatedResponse,
    PaginationMeta,
)
from app.schemas.device import DeviceCreate, DeviceRead, DeviceStatus, DeviceType, DeviceUpdate
from app.schemas.health import HealthRead
from app.schemas.scope import AuthorizedScopeCreate, AuthorizedScopeRead, AuthorizedScopeUpdate
from app.schemas.setting import SettingsRead, SettingsUpdate

__all__ = [
    "ApiResponse",
    "AuditLogRead",
    "AuthorizedScopeCreate",
    "AuthorizedScopeRead",
    "AuthorizedScopeUpdate",
    "DeviceCreate",
    "DeviceRead",
    "DeviceStatus",
    "DeviceType",
    "DeviceUpdate",
    "ErrorBody",
    "ErrorDetail",
    "ErrorResponse",
    "HealthRead",
    "PaginatedResponse",
    "PaginationMeta",
    "SettingsRead",
    "SettingsUpdate",
]
