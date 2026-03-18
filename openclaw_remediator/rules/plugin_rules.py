from __future__ import annotations

from openclaw_remediator.models import Finding, Rule


PLUGIN_RULE = Rule(
    id="PLUGIN001",
    type="plugin",
    title="High-risk shell plugin is enabled",
    severity="medium",
    description="Shell-capable plugins should be disabled when an advisory requires temporary mitigation.",
    references=["https://docs.openclaw.example/security/plugins"],
    remediation="Disable the affected plugin until a fixed plugin or OpenClaw version is installed.",
    temporary_mitigation="Temporarily remove shell-exec from the enabled plugin list.",
)


def evaluate_plugin_rules(plugins: list[str]) -> list[Finding]:
    risky_plugins = {"shell-exec", "terminal-agent"}
    enabled = sorted(risky_plugins.intersection(set(plugins)))
    if not enabled:
        return []
    return [
        Finding(
            finding_id="PLUGIN001-finding",
            rule_id=PLUGIN_RULE.id,
            title=PLUGIN_RULE.title,
            severity=PLUGIN_RULE.severity,
            category=PLUGIN_RULE.type,
            message=f"High-risk plugins enabled: {', '.join(enabled)}",
            evidence={"enabled_plugins": enabled},
            references=PLUGIN_RULE.references,
            remediation=PLUGIN_RULE.remediation,
            temporary_mitigation=PLUGIN_RULE.temporary_mitigation,
            fixable=True,
            safe_to_apply=True,
            requires_restart=True,
        )
    ]
