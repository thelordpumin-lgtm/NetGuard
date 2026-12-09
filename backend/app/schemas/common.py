"""Shared response, pagination, and error schemas for NetGuard API."""

from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class PaginationMeta(BaseModel):
    """Pagination metadata returned with list endpoints."""

    model_config = ConfigDict(from_attributes=True)

    total: int = Field(ge=0)
    page: int = Field(ge=1)
    per_page: int = Field(ge=1)
    total_pages: int = Field(ge=0)


class ApiResponse(BaseModel, Generic[T]):
    """Standard single-resource API envelope."""

    model_config = ConfigDict(from_attributes=True)

    data: T


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated collection API envelope."""

    model_config = ConfigDict(from_attributes=True)

    data: list[T]
    meta: PaginationMeta


class ErrorDetail(BaseModel):
    """Structured detail item inside an error response."""

    model_config = ConfigDict(from_attributes=True, extra="allow")

    field: str | None = None
    message: str
    code: str | None = None


class ErrorBody(BaseModel):
    """Standard error payload body."""

    model_config = ConfigDict(from_attributes=True)

    code: str
    message: str
    details: list[Any] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    """Standard top-level error envelope."""

    model_config = ConfigDict(from_attributes=True)

    error: ErrorBody
