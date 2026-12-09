"""Repository exports for NetGuard."""

from app.repositories import (
    audit_repository,
    device_repository,
    scope_repository,
    setting_repository,
)

__all__ = [
    "audit_repository",
    "device_repository",
    "scope_repository",
    "setting_repository",
]
