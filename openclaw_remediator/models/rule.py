from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .finding import Severity


RuleType = Literal["version", "config", "permission", "plugin", "docker"]


class Rule(BaseModel):
    id: str
    type: RuleType
    title: str
    severity: Severity
    description: str
    references: list[str] = Field(default_factory=list)
    remediation: str
    temporary_mitigation: str | None = None
    affected_range: str | None = None
    fixed_version: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
