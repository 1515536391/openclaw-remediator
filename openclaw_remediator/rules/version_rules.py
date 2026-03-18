from __future__ import annotations

import json
from pathlib import Path

from packaging.version import InvalidVersion, Version

from openclaw_remediator.models import Finding, Rule


def evaluate_version_rules(openclaw_version: str | None, catalog_path: Path) -> list[Finding]:
    if not openclaw_version:
        return []
    try:
        current = Version(_normalize(openclaw_version))
    except InvalidVersion:
        return []

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    findings: list[Finding] = []
    for entry in catalog.get("rules", []):
        rule = Rule.model_validate(entry)
        if _matches(current, rule.affected_range or ""):
            findings.append(
                Finding(
                    finding_id=f"{rule.id}-finding",
                    rule_id=rule.id,
                    title=rule.title,
                    severity=rule.severity,
                    category=rule.type,
                    message=f"OpenClaw {openclaw_version} matches affected range {rule.affected_range}",
                    evidence={
                        "current_version": openclaw_version,
                        "affected_range": rule.affected_range,
                        "fixed_version": rule.fixed_version,
                    },
                    references=rule.references,
                    remediation=rule.remediation,
                    temporary_mitigation=rule.temporary_mitigation,
                    fixable=False,
                    safe_to_apply=False,
                    requires_restart=True,
                )
            )
    return findings


def _normalize(version: str) -> str:
    return version.strip().lstrip("^~")


def _matches(current: Version, affected_range: str) -> bool:
    if not affected_range:
        return False
    parts = [part.strip() for part in affected_range.split(",") if part.strip()]
    for part in parts:
        if part.startswith("<="):
            if not current <= Version(part[2:].strip()):
                return False
        elif part.startswith(">="):
            if not current >= Version(part[2:].strip()):
                return False
        elif part.startswith("=="):
            if not current == Version(part[2:].strip()):
                return False
        elif part.startswith("<"):
            if not current < Version(part[1:].strip()):
                return False
        elif part.startswith(">"):
            if not current > Version(part[1:].strip()):
                return False
    return True
