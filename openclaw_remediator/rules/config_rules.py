from __future__ import annotations

from typing import Any

from openclaw_remediator.models import Finding, Rule
from openclaw_remediator.utils import deep_get


CONFIG_RULES = [
    Rule(
        id="CFG001",
        type="config",
        title="Gateway bind is not loopback-only",
        severity="high",
        description="Gateway should listen on loopback unless intentionally reverse proxied.",
        references=["https://docs.openclaw.example/security/network-binding"],
        remediation="Set gateway.bind to 127.0.0.1.",
        temporary_mitigation="Restrict ingress at the host firewall until the config is updated.",
    ),
    Rule(
        id="CFG002",
        type="config",
        title="Device auth is dangerously disabled",
        severity="high",
        description="Device auth should remain enabled on local deployments.",
        references=["https://docs.openclaw.ai/web/control-ui"],
        remediation="Set controlUi.dangerouslyDisableDeviceAuth to false.",
    ),
    Rule(
        id="CFG003",
        type="config",
        title="sessions_spawn is overly permissive",
        severity="high",
        description="Session spawning should be denied by default.",
        references=["https://docs.openclaw.ai/gateway/security"],
        remediation="Add sessions_spawn to tools.deny.",
    ),
    Rule(
        id="CFG004",
        type="config",
        title="subagents.allowAgents is too broad",
        severity="medium",
        description="Subagent allowlists should be explicit and minimal.",
        references=["https://docs.openclaw.ai/session-tool"],
        remediation="Replace wildcard or broad lists with an explicit minimal allowlist such as [\"main\"].",
    ),
]


def evaluate_config_rules(config: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    gateway_bind = str(deep_get(config, "gateway.bind", ""))
    if gateway_bind and gateway_bind not in {"127.0.0.1", "localhost", "::1", "loopback"}:
        findings.append(
            _finding(
                CONFIG_RULES[0],
                message=f"gateway.bind is set to {gateway_bind}",
                evidence={"current": gateway_bind, "expected": "loopback"},
                fixable=True,
                safe_to_apply=True,
                requires_restart=True,
            )
        )

    device_auth_disabled = deep_get(config, "controlUi.dangerouslyDisableDeviceAuth")
    if device_auth_disabled is None:
        device_auth_disabled = deep_get(config, "auth.dangerouslyDisableDeviceAuth")
    if device_auth_disabled is True:
        findings.append(
            _finding(
                CONFIG_RULES[1],
                message="dangerouslyDisableDeviceAuth is enabled",
                evidence={"current": True, "expected": False},
                fixable=True,
                safe_to_apply=True,
                requires_restart=True,
            )
        )

    tools_deny = deep_get(config, "tools.deny", [])
    if not _denies_sessions_spawn(tools_deny):
        findings.append(
            _finding(
                CONFIG_RULES[2],
                message="sessions_spawn is not denied in tools.deny",
                evidence={"current": tools_deny, "expected": ["sessions_spawn"]},
                fixable=True,
                safe_to_apply=True,
                requires_restart=True,
            )
        )

    allow_agents = deep_get(config, "subagents.allowAgents")
    if allow_agents is None:
        allow_agents = deep_get(config, "agents.defaults.subagents.allowAgents")
    if allow_agents is not None and _is_broad_allowlist(allow_agents):
        findings.append(
            _finding(
                CONFIG_RULES[3],
                message=f"allowAgents is too broad: {allow_agents}",
                evidence={"current": allow_agents, "expected": ["main"]},
                fixable=True,
                safe_to_apply=True,
                requires_restart=True,
            )
        )
    return findings


def _is_broad_allowlist(value: Any) -> bool:
    if value == "*":
        return True
    if isinstance(value, list):
        lowered = {str(item).lower() for item in value}
        return "*" in lowered or "all" in lowered or len(lowered) > 3
    if isinstance(value, str):
        return value.lower() in {"*", "all", "any"}
    return False


def _denies_sessions_spawn(value: Any) -> bool:
    if isinstance(value, list):
        lowered = {str(item).lower() for item in value}
        return "sessions_spawn" in lowered or "group:sessions" in lowered or "*" in lowered
    if isinstance(value, str):
        return value.lower() in {"sessions_spawn", "group:sessions", "*"}
    return False


def _finding(
    rule: Rule,
    *,
    message: str,
    evidence: dict[str, Any],
    fixable: bool,
    safe_to_apply: bool,
    requires_restart: bool,
) -> Finding:
    return Finding(
        finding_id=f"{rule.id}-finding",
        rule_id=rule.id,
        title=rule.title,
        severity=rule.severity,
        category=rule.type,
        message=message,
        evidence=evidence,
        references=rule.references,
        remediation=rule.remediation,
        temporary_mitigation=rule.temporary_mitigation,
        fixable=fixable,
        safe_to_apply=safe_to_apply,
        requires_restart=requires_restart,
    )
