from __future__ import annotations

from pathlib import Path

from openclaw_remediator.models import AuditReport
from openclaw_remediator.utils import ensure_directory


def write_markdown_report(report: AuditReport, destination: Path) -> Path:
    ensure_directory(destination.parent)
    lines: list[str] = []
    lines.append("# OpenClaw Remediator Report")
    lines.append("")
    lines.append("## Risk Summary")
    lines.append("")
    lines.append(f"- Installation type: `{report.context.install_type}`")
    lines.append(f"- OpenClaw version: `{report.context.openclaw_version or 'unknown'}`")
    lines.append(f"- Node.js version: `{report.context.node_version or 'unknown'}`")
    lines.append(f"- Findings: `{len(report.findings)}`")
    lines.append(f"- Planned fixes: `{len(report.planned_fixes)}`")
    lines.append(f"- Applied fixes: `{len(report.applied_fixes)}`")
    lines.append("")
    lines.append("## Findings")
    lines.append("")
    if not report.findings:
        lines.append("- No findings.")
    else:
        for finding in report.findings:
            lines.append(f"- `{finding.rule_id}` [{finding.severity}] {finding.message}")
    lines.append("")
    lines.append("## Fix Plan")
    lines.append("")
    if not report.planned_fixes:
        lines.append("- No planned fixes.")
    else:
        for fix in report.planned_fixes:
            lines.append(f"- `{fix.fix_id}` [{fix.fix_type}] {fix.title}")
            if fix.command_hint:
                lines.append(f"  Upgrade hint: `{fix.command_hint}`")
    lines.append("")
    lines.append("## Applied Fixes")
    lines.append("")
    if not report.applied_fixes:
        lines.append("- No fixes applied.")
    else:
        for fix in report.applied_fixes:
            lines.append(f"- `{fix.fix_id}` status=`{fix.status}`")
    lines.append("")
    lines.append("## Verification")
    lines.append("")
    if not report.verification_results:
        lines.append("- Verification not run.")
    else:
        for result in report.verification_results:
            lines.append(f"- success=`{result.success}` {result.summary}")
    lines.append("")
    lines.append("## Rollback")
    lines.append("")
    if report.rollback_manifest is None:
        lines.append("- No rollback manifest available.")
    else:
        lines.append(f"- Manifest: `{report.rollback_manifest.manifest_id}`")
        lines.append(f"- Entries: `{len(report.rollback_manifest.entries)}`")
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return destination
