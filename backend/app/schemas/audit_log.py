"""Audit log response schema."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator


class AuditLogRead(BaseModel):
    """Serialized immutable audit log entry."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    actor: str
    action: str
    resource_type: str
    resource_id: str | None = None
    status: str
    outcome: str = ""
    details: dict[str, Any] = Field(
        default_factory=dict,
        validation_alias=AliasChoices("details", "details_json"),
    )
    created_at: datetime

    @field_validator("details", mode="before")
    @classmethod
    def _parse_details_json(cls, value: Any) -> dict[str, Any]:
        if value is None:
            return {}
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
                return parsed if isinstance(parsed, dict) else {"raw": parsed}
            except json.JSONDecodeError:
                return {"raw": value}
        if isinstance(value, dict):
            return value
        return {}

    @model_validator(mode="after")
    def _populate_outcome(self) -> AuditLogRead:
        if not self.outcome:
            raw_outcome = self.details.get("outcome")
            self.outcome = str(raw_outcome) if raw_outcome else self.status
        return self
