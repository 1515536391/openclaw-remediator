from __future__ import annotations

from pathlib import Path

from openclaw_remediator.models import AuditReport
from openclaw_remediator.utils import ensure_directory


def write_json_report(report: AuditReport, destination: Path) -> Path:
    ensure_directory(destination.parent)
    destination.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return destination
