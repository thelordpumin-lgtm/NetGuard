"""Shared FastAPI dependencies and pagination helpers."""

from __future__ import annotations

import math

from fastapi import Request

from app.core.database import get_db
from app.schemas.common import PaginationMeta


def get_client_ip(request: Request) -> str:
    """Extract client IP address from request metadata with local fallback."""
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def build_pagination_meta(total: int, page: int, per_page: int) -> PaginationMeta:
    """Compute standardized pagination metadata."""
    total_pages = math.ceil(total / per_page) if total > 0 else 0
    return PaginationMeta(
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
    )


__all__ = ["build_pagination_meta", "get_client_ip", "get_db"]
