from __future__ import annotations

import json
import subprocess
from pathlib import Path


def collect_versions(target_path: Path) -> tuple[str | None, str | None]:
    return _detect_openclaw_version(target_path), _detect_node_version(target_path)


def _detect_openclaw_version(target_path: Path) -> str | None:
    candidates = [
        target_path / "node_modules" / "openclaw" / "package.json",
        target_path / "package.json",
    ]
    for candidate in candidates:
        if not candidate.exists():
            continue
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if candidate.parent.name == "openclaw":
            return str(data.get("version")) if data.get("version") else None
        deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        version = deps.get("openclaw")
        if version:
            return str(version).lstrip("^~")
    return None


def _detect_node_version(target_path: Path) -> str | None:
    try:
        result = subprocess.run(
            ["node", "--version"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return result.stdout.strip().lstrip("v")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    nvmrc = target_path / ".nvmrc"
    if nvmrc.exists():
        return nvmrc.read_text(encoding="utf-8").strip().lstrip("v")

    package_json = target_path / "package.json"
    if package_json.exists():
        try:
            data = json.loads(package_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        engines = data.get("engines", {})
        node_version = engines.get("node")
        if node_version:
            return str(node_version).lstrip("^>~=v< ")
    return None
