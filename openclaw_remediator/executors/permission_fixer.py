from __future__ import annotations

import os
from pathlib import Path

from openclaw_remediator.models import FixPlanItem


def apply_permission_fix(fix: FixPlanItem) -> None:
    for change in fix.changes:
        if change.change_type == "permission":
            os.chmod(Path(change.file_path), 0o600)
