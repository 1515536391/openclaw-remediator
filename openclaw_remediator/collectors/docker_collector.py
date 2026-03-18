from __future__ import annotations

from pathlib import Path

import yaml


COMPOSE_FILES = ["docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"]


def collect_docker(target_path: Path) -> tuple[Path | None, dict]:
    for compose_name in COMPOSE_FILES:
        candidate = target_path / compose_name
        if candidate.exists():
            return candidate, yaml.safe_load(candidate.read_text(encoding="utf-8")) or {}
    return None, {}
