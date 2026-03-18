from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field


Severity = Literal["low", "medium", "high", "critical"]


class AuditContext(BaseModel):
    target_path: Path
    install_type: str = "unknown"
    install_evidence: list[str] = Field(default_factory=list)
    openclaw_version: str | None = None
    node_version: str | None = None
    config_path: Path | None = None
    config_format: str | None = None
    config: dict[str, Any] = Field(default_factory=dict)
    plugins: list[str] = Field(default_factory=list)
    sensitive_files: list[Path] = Field(default_factory=list)
    permission_modes: dict[str, str] = Field(default_factory=dict)
    compose_path: Path | None = None
    compose_data: dict[str, Any] = Field(default_factory=dict)
    bound_addresses: list[str] = Field(default_factory=list)
    timestamps: dict[str, str] = Field(default_factory=dict)


class Finding(BaseModel):
    finding_id: str
    rule_id: str
    title: str
    severity: Severity
    category: str
    message: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    references: list[str] = Field(default_factory=list)
    remediation: str
    temporary_mitigation: str | None = None
    fixable: bool = False
    safe_to_apply: bool = False
    requires_restart: bool = False
