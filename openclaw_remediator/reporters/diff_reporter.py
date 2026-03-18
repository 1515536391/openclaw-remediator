from __future__ import annotations

import difflib

from openclaw_remediator.models import FixPlanItem


def render_fix_diff(fix: FixPlanItem) -> str:
    chunks: list[str] = []
    for change in fix.changes:
        if change.before is None or change.after is None:
            chunks.append(f"# {change.file_path}\n{change.summary}\n{change.after or ''}")
            continue
        diff = difflib.unified_diff(
            change.before.splitlines(),
            change.after.splitlines(),
            fromfile=f"{change.file_path} (before)",
            tofile=f"{change.file_path} (after)",
            lineterm="",
        )
        chunks.append("\n".join(diff))
    return "\n\n".join(chunk for chunk in chunks if chunk).strip()
