from __future__ import annotations

from openclaw_remediator.models import Finding, Rule


PERMISSION_RULE = Rule(
    id="PERM001",
    type="permission",
    title="Sensitive file permissions are too broad",
    severity="high",
    description="Config, secrets, transcripts, and environment files should not be world-accessible.",
    references=["https://docs.openclaw.example/security/file-permissions"],
    remediation="Set permissions to owner read/write only where supported.",
)


def evaluate_permission_rules(permission_modes: dict[str, str]) -> list[Finding]:
    offenders: list[tuple[str, str]] = []
    for path, mode in permission_modes.items():
        numeric_mode = int(mode, 8)
        if numeric_mode & 0o077:
            offenders.append((path, mode))
    if not offenders:
        return []
    return [
        Finding(
            finding_id="PERM001-finding",
            rule_id=PERMISSION_RULE.id,
            title=PERMISSION_RULE.title,
            severity=PERMISSION_RULE.severity,
            category=PERMISSION_RULE.type,
            message=f"{len(offenders)} sensitive files are too permissive",
            evidence={"files": offenders},
            references=PERMISSION_RULE.references,
            remediation=PERMISSION_RULE.remediation,
            fixable=True,
            safe_to_apply=True,
            requires_restart=False,
        )
    ]
