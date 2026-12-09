"""System settings and authorized network scope endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import build_pagination_meta, get_client_ip, get_db
from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.scope import AuthorizedScopeCreate, AuthorizedScopeRead, AuthorizedScopeUpdate
from app.schemas.setting import SettingsRead, SettingsUpdate
from app.services import settings_service

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=ApiResponse[SettingsRead])
def get_settings_endpoint(db: Session = Depends(get_db)) -> ApiResponse[SettingsRead]:
    """Return current typed application settings."""
    return ApiResponse(data=settings_service.get_runtime_settings(db))


@router.put("", response_model=ApiResponse[SettingsRead])
def update_settings_endpoint(
    payload: SettingsUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> ApiResponse[SettingsRead]:
    """Update typed runtime settings and record an audit trail."""
    updated = settings_service.update_runtime_settings(
        db,
        payload,
        source_ip=get_client_ip(request),
    )
    return ApiResponse(data=updated)


@router.get("/scopes", response_model=PaginatedResponse[AuthorizedScopeRead])
def list_scopes(
    is_active: bool | None = Query(default=None),
    is_demo_scope: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AuthorizedScopeRead]:
    """List configured authorized network scopes."""
    items, total = settings_service.list_scopes(
        db,
        is_active=is_active,
        is_demo_scope=is_demo_scope,
        page=page,
        per_page=per_page,
    )
    return PaginatedResponse(
        data=[AuthorizedScopeRead.model_validate(item) for item in items],
        meta=build_pagination_meta(total, page, per_page),
    )


@router.post(
    "/scopes",
    response_model=ApiResponse[AuthorizedScopeRead],
    status_code=status.HTTP_201_CREATED,
)
def create_scope(
    payload: AuthorizedScopeCreate,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> ApiResponse[AuthorizedScopeRead]:
    """Create a validated authorized scope allowlist entry."""
    created = settings_service.create_scope(db, payload, source_ip=get_client_ip(request))
    response.headers["Location"] = f"/api/v1/settings/scopes/{created.id}"
    return ApiResponse(data=AuthorizedScopeRead.model_validate(created))


@router.patch("/scopes/{scope_id}", response_model=ApiResponse[AuthorizedScopeRead])
def update_scope(
    scope_id: int,
    payload: AuthorizedScopeUpdate,
    request: Request,
    db: Session = Depends(get_db),
) -> ApiResponse[AuthorizedScopeRead]:
    """Update an authorized scope after re-validating ScopeGuard constraints."""
    updated = settings_service.update_scope(
        db,
        scope_id,
        payload,
        source_ip=get_client_ip(request),
    )
    return ApiResponse(data=AuthorizedScopeRead.model_validate(updated))


@router.delete("/scopes/{scope_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scope(
    scope_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    """Delete an authorized scope entry."""
    settings_service.delete_scope(db, scope_id, source_ip=get_client_ip(request))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
