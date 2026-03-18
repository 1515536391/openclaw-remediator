from __future__ import annotations

from pathlib import Path

from openclaw_remediator.models import FixPlanItem
from openclaw_remediator.utils import ensure_directory


def apply_compose_patch(fix: FixPlanItem) -> None:
    for change in fix.changes:
        if change.change_type == "patch":
            patch_path = Path(change.file_path)
            ensure_directory(patch_path.parent)
            patch_path.write_text(change.after or "", encoding="utf-8")
