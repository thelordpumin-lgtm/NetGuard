"""Domain exceptions and uniform FastAPI error response handlers."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


def _normalize_details(details: Any) -> list[Any]:
    """Ensure error details always serialize as a JSON-safe list."""
    if details is None:
        return []
    if isinstance(details, list):
        return details
    if isinstance(details, tuple):
        return list(details)
    return [details]


def _sanitize_validation_errors(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert Pydantic validation error objects into JSON-serializable dicts."""
    sanitized: list[dict[str, Any]] = []
    for err in errors:
        item = dict(err)
        if "ctx" in item and isinstance(item["ctx"], dict):
            item["ctx"] = {k: str(v) for k, v in item["ctx"].items()}
        sanitized.append(item)
    return sanitized


def build_error_payload(code: str, message: str, details: Any = None) -> dict[str, Any]:
    """Build standard NetGuard error envelope."""
    return {
        "error": {
            "code": code,
            "message": message,
            "details": _normalize_details(details),
        }
    }


class NetGuardError(Exception):
    """Base domain exception with structured code, HTTP status, and details."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = _normalize_details(details)


class NotFoundError(NetGuardError):
    """Raised when a requested entity does not exist."""

    def __init__(
        self,
        message: str = "Requested resource was not found.",
        code: str = "NOT_FOUND",
        details: Any = None,
    ) -> None:
        super().__init__(code=code, message=message, status_code=404, details=details)


class ConflictError(NetGuardError):
    """Raised when an operation conflicts with existing state or uniqueness rules."""

    def __init__(
        self,
        message: str = "Resource conflict.",
        code: str = "CONFLICT",
        details: Any = None,
    ) -> None:
        super().__init__(code=code, message=message, status_code=409, details=details)


class ScopeNotAuthorizedError(NetGuardError):
    """Raised when a target or scope violates Mandatory Safety Scope rules."""

    def __init__(
        self,
        message: str = "Target is outside authorized network scope.",
        code: str = "SCOPE_NOT_AUTHORIZED",
        details: Any = None,
    ) -> None:
        super().__init__(code=code, message=message, status_code=403, details=details)


class ValidationDomainError(NetGuardError):
    """Raised when domain input fails structural or safety bounds validation."""

    def __init__(
        self,
        message: str = "Domain validation failed.",
        code: str = "VALIDATION_ERROR",
        details: Any = None,
    ) -> None:
        super().__init__(code=code, message=message, status_code=422, details=details)


class RateLimitExceededError(NetGuardError):
    """Raised when an action exceeds configured rate limits."""

    def __init__(
        self,
        message: str = "Rate limit exceeded.",
        code: str = "RATE_LIMIT_EXCEEDED",
        details: Any = None,
    ) -> None:
        super().__init__(code=code, message=message, status_code=429, details=details)


class AssessmentTimeoutError(NetGuardError):
    """Raised when an assessment exceeds its execution timeout."""

    def __init__(
        self,
        message: str = "Assessment timed out.",
        code: str = "ASSESSMENT_TIMEOUT",
        details: Any = None,
    ) -> None:
        super().__init__(code=code, message=message, status_code=504, details=details)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers producing NetGuard's standard error envelope."""

    @app.exception_handler(NetGuardError)
    async def _handle_netguard_error(_request: Request, exc: NetGuardError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=build_error_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = _sanitize_validation_errors(list(exc.errors()))
        return JSONResponse(
            status_code=422,
            content=build_error_payload(
                code="REQUEST_VALIDATION_ERROR",
                message="Request validation failed.",
                details=details,
            ),
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=500,
            content=build_error_payload(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected internal error occurred.",
                details=[],
            ),
        )
