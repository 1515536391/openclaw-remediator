from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from .finding import AuditContext, Finding
from .fix import FixPlanItem, RollbackManifest


class VerifyResult(BaseModel):
    success: bool
    remaining_findings: list[Finding] = Field(default_factory=list)
    summary: str


class AuditReport(BaseModel):
    context: AuditContext
    findings: list[Finding] = Field(default_factory=list)
    planned_fixes: list[FixPlanItem] = Field(default_factory=list)
    applied_fixes: list[FixPlanItem] = Field(default_factory=list)
    verification_results: list[VerifyResult] = Field(default_factory=list)
    rollback_manifest: RollbackManifest | None = None
    report_paths: list[Path] = Field(default_factory=list)
