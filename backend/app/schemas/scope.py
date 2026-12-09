"""Authorized network scope allowlist schemas."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


class AuthorizedScopeCreate(BaseModel):
    """Payload to create an authorized network scope allowlist entry."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(..., min_length=1, max_length=120)
    cidr: str = Field(..., min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=2000)
    owner: str | None = Field(default=None, max_length=120)
    max_hosts: int = Field(default=64, ge=1, le=254)
    expected_services: list[str] = Field(default_factory=list)
    is_active: bool = True
    is_demo_scope: bool = False

    @field_validator("name", "cidr")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("expected_services")
    @classmethod
    def _normalize_services(cls, value: list[str]) -> list[str]:
        return [item.strip().lower() for item in value if item and item.strip()]


class AuthorizedScopeUpdate(BaseModel):
    """Partial update payload for an authorized network scope."""

    model_config = ConfigDict(from_attributes=True)

    name: str | None = Field(default=None, min_length=1, max_length=120)
    cidr: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = Field(default=None, max_length=2000)
    owner: str | None = Field(default=None, max_length=120)
    max_hosts: int | None = Field(default=None, ge=1, le=254)
    expected_services: list[str] | None = None
    is_active: bool | None = None
    is_demo_scope: bool | None = None

    @field_validator("name", "cidr")
    @classmethod
    def _strip_optional_required(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("expected_services")
    @classmethod
    def _normalize_services(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return [item.strip().lower() for item in value if item and item.strip()]


class AuthorizedScopeRead(BaseModel):
    """Serialized authorized network scope record."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    name: str
    cidr: str
    description: str | None = None
    owner: str | None = None
    max_hosts: int
    expected_services: list[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("expected_services", "expected_services_json"),
    )
    is_active: bool
    is_demo_scope: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("expected_services", mode="before")
    @classmethod
    def _parse_expected_services_json(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return [str(item) for item in parsed] if isinstance(parsed, list) else []
            except json.JSONDecodeError:
                return []
        if isinstance(value, list):
            return [str(item) for item in value]
        return []
