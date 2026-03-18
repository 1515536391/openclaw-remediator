from __future__ import annotations

import os
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from openclaw_remediator.models import RollbackManifest
from openclaw_remediator.utils import ensure_directory, safe_relpath


class BackupManager:
    def __init__(self, target_path: Path) -> None:
        self.target_path = target_path
        self.root = ensure_directory(target_path / ".openclaw-remediator")
        self.backups_dir = ensure_directory(self.root / "backups")

    def create_manifest(self, paths: list[Path]) -> RollbackManifest:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_root = ensure_directory(self.backups_dir / timestamp)
        entries: list[dict[str, str]] = []
        for path in paths:
            if not path.exists():
                continue
            relative = safe_relpath(path, self.target_path)
            backup_path = backup_root / relative
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup_path)
            entries.append(
                {
                    "source": str(path),
                    "backup": str(backup_path),
                    "relative": relative,
                    "mode": oct(os.stat(path).st_mode & 0o777),
                }
            )
        manifest = RollbackManifest(
            manifest_id=timestamp,
            created_at=timestamp,
            target_path=self.target_path,
            backup_root=backup_root,
            entries=entries,
        )
        self.write_manifest(manifest)
        return manifest

    def write_manifest(self, manifest: RollbackManifest) -> Path:
        manifest_path = self.root / "last_rollback_manifest.json"
        manifest_path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
        return manifest_path

    def load_latest_manifest(self) -> RollbackManifest | None:
        manifest_path = self.root / "last_rollback_manifest.json"
        if not manifest_path.exists():
            return None
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return RollbackManifest.model_validate(data)
