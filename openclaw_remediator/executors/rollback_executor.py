from __future__ import annotations

import os
import shutil
from pathlib import Path

from openclaw_remediator.executors.backup_manager import BackupManager
from openclaw_remediator.models import RollbackManifest


def rollback_latest(target_path: Path) -> RollbackManifest | None:
    manager = BackupManager(target_path)
    manifest = manager.load_latest_manifest()
    if manifest is None:
        return None
    for entry in manifest.entries:
        source = Path(entry["source"])
        backup = Path(entry["backup"])
        source.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(backup, source)
        if entry.get("mode"):
            os.chmod(source, int(entry["mode"], 8))
    return manifest
