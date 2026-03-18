from __future__ import annotations

from pathlib import Path

from openclaw_remediator.utils import read_structured_file


CONFIG_CANDIDATES = [
    "openclaw.json",
    "openclaw.yaml",
    "openclaw.yml",
    "openclaw.toml",
    "config/openclaw.json",
    "config/openclaw.yaml",
    "config/openclaw.yml",
    "config/openclaw.toml",
]


def collect_config(target_path: Path) -> tuple[Path | None, str | None, dict]:
    for candidate_name in CONFIG_CANDIDATES:
        candidate = target_path / candidate_name
        if candidate.exists():
            file_format, data = read_structured_file(candidate)
            return candidate, file_format, data
    return None, None, {}
