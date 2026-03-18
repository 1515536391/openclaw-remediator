from __future__ import annotations

from typing import Any

from openclaw_remediator.models import Finding, Rule


DOCKER_RULES = [
    Rule(
        id="DOCKER001",
        type="docker",
        title="Compose service may run as root",
        severity="medium",
        description="OpenClaw containers should not default to root when a non-root user is available.",
        references=["https://docs.openclaw.example/security/docker-hardening"],
        remediation="Set a non-root user in the service definition.",
    ),
    Rule(
        id="DOCKER002",
        type="docker",
        title="Compose service is not read-only",
        severity="medium",
        description="OpenClaw containers should use a read-only root filesystem unless writes are required.",
        references=["https://docs.openclaw.example/security/docker-hardening"],
        remediation="Set read_only: true and mount only required writable volumes.",
    ),
    Rule(
        id="DOCKER003",
        type="docker",
        title="Compose service does not drop capabilities",
        severity="medium",
        description="Capabilities should be reduced to the minimum required set.",
        references=["https://docs.openclaw.example/security/docker-hardening"],
        remediation="Set cap_drop: [ALL] unless explicitly required otherwise.",
    ),
]


def evaluate_docker_rules(compose_data: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    services = compose_data.get("services", {})
    for service_name, service in services.items():
        image = str(service.get("image", "")).lower()
        if "openclaw" not in image and "openclaw" not in service_name.lower():
            continue
        if not service.get("user") or str(service.get("user")) in {"0", "root"}:
            findings.append(_finding(DOCKER_RULES[0], service_name, f"Service {service_name} has no non-root user configured"))
        if service.get("read_only") is not True:
            findings.append(_finding(DOCKER_RULES[1], service_name, f"Service {service_name} does not declare read_only: true"))
        cap_drop = service.get("cap_drop", [])
        if "ALL" not in cap_drop:
            findings.append(_finding(DOCKER_RULES[2], service_name, f"Service {service_name} does not drop all capabilities"))
    return findings


def _finding(rule: Rule, service_name: str, message: str) -> Finding:
    return Finding(
        finding_id=f"{rule.id}-{service_name}",
        rule_id=rule.id,
        title=rule.title,
        severity=rule.severity,
        category=rule.type,
        message=message,
        evidence={"service": service_name},
        references=rule.references,
        remediation=rule.remediation,
        fixable=True,
        safe_to_apply=True,
        requires_restart=True,
    )
