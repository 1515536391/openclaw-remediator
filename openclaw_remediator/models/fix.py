from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from .finding import Severity


FixType = Literal["auto", "guided", "manual"]
FixStatus = Literal["planned", "dry-run", "applied", "skipped", "failed"]


class FixChange(BaseModel):
    file_path: Path
    change_type: Literal["config", "permission", "patch", "report"]
    summary: str
    before: str | None = None
    after: str | None = None


class FixPlanItem(BaseModel):
    fix_id: str
    rule_id: str
    title: str
    severity: Severity
    fix_type: FixType
    safe_to_apply: bool
    requires_restart: bool
    backup_paths: list[Path] = Field(default_factory=list)
    rollback_steps: list[str] = Field(default_factory=list)
    verification_steps: list[str] = Field(default_factory=list)
    changes: list[FixChange] = Field(default_factory=list)
    command_hint: str | None = None
    status: FixStatus = "planned"


class FixResult(BaseModel):
    planned_fixes: list[FixPlanItem] = Field(default_factory=list)
    applied_fixes: list[FixPlanItem] = Field(default_factory=list)
    skipped_fixes: list[FixPlanItem] = Field(default_factory=list)
    report_paths: list[Path] = Field(default_factory=list)


class RollbackManifest(BaseModel):
    manifest_id: str
    created_at: str
    target_path: Path
    backup_root: Path
    entries: list[dict[str, str]] = Field(default_factory=list)
