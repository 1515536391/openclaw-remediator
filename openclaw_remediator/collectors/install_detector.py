from __future__ import annotations

import json
from pathlib import Path


def detect_installation(target_path: Path) -> tuple[str, list[str]]:
    evidence: list[str] = []
    package_json = target_path / "package.json"
    if package_json.exists():
        try:
            data = json.loads(package_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        name = str(data.get("name", ""))
        deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        if "openclaw" in name.lower() or "openclaw" in deps:
            if (target_path / "pnpm-lock.yaml").exists():
                evidence.extend(["package.json references openclaw", "pnpm-lock.yaml present"])
                return "pnpm", evidence
            if (target_path / "package-lock.json").exists():
                evidence.extend(["package.json references openclaw", "package-lock.json present"])
                return "npm", evidence
            evidence.append("package.json references openclaw")
            return "source", evidence

    for compose_name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
        compose_path = target_path / compose_name
        if compose_path.exists() and "openclaw" in compose_path.read_text(encoding="utf-8").lower():
            evidence.append(f"{compose_name} references openclaw")
            return "docker-compose", evidence

    dockerfile = target_path / "Dockerfile"
    if dockerfile.exists() and "openclaw" in dockerfile.read_text(encoding="utf-8").lower():
        evidence.append("Dockerfile references openclaw")
        return "docker", evidence

    systemd_service = Path("/etc/systemd/system/openclaw.service")
    if systemd_service.exists():
        evidence.append("systemd service found")
        return "systemd", evidence

    if (target_path / "node_modules" / "openclaw").exists():
        evidence.append("node_modules/openclaw present")
        return "npm", evidence

    return "unknown", evidence
