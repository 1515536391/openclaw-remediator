from __future__ import annotations

import os
import stat
from pathlib import Path


SENSITIVE_PATTERNS = ["*secret*", "*token*", "*config*", "*transcript*", "*.env"]


def collect_sensitive_permissions(target_path: Path) -> tuple[list[Path], dict[str, str]]:
    files: list[Path] = []
    for pattern in SENSITIVE_PATTERNS:
        files.extend(path for path in target_path.rglob(pattern) if path.is_file())
    unique_files = sorted(set(files))
    modes: dict[str, str] = {}
    for file_path in unique_files:
        try:
            file_mode = stat.S_IMODE(os.stat(file_path).st_mode)
            modes[str(file_path)] = oct(file_mode)
        except FileNotFoundError:
            continue
    return unique_files, modes
