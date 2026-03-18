from __future__ import annotations

from pathlib import Path

from openclaw_remediator.models import AuditContext, Finding, FixChange, FixPlanItem
from openclaw_remediator.utils import deep_get, deep_set, serialize_structured


def build_fix_plan(context: AuditContext, findings: list[Finding]) -> list[FixPlanItem]:
    plan: list[FixPlanItem] = []
    for finding in findings:
        if finding.rule_id.startswith("CFG"):
            plan.append(_config_fix(context, finding))
        elif finding.rule_id == "PERM001":
            plan.append(_permission_fix(finding))
        elif finding.rule_id.startswith("DOCKER"):
            plan.append(_compose_patch_fix(context, finding))
        elif finding.rule_id == "PLUGIN001":
            plan.append(_plugin_fix(context, finding))
        elif finding.rule_id.startswith("VER"):
            plan.append(_version_fix(context, finding))
    return _dedupe_patch_fixes(plan)


def _config_fix(context: AuditContext, finding: Finding) -> FixPlanItem:
    if not context.config_path or not context.config_format:
        return _fallback_manual_fix(finding)
    updated = dict(context.config)
    if finding.rule_id == "CFG001":
        deep_set(updated, "gateway.bind", "loopback")
    elif finding.rule_id == "CFG002":
        deep_set(updated, "controlUi.dangerouslyDisableDeviceAuth", False)
    elif finding.rule_id == "CFG003":
        current = deep_get(updated, "tools.deny", [])
        if not isinstance(current, list):
            current = [str(current)]
        normalized = [str(item) for item in current]
        if "sessions_spawn" not in {item.lower() for item in normalized}:
            normalized.append("sessions_spawn")
        deep_set(updated, "tools.deny", normalized)
    elif finding.rule_id == "CFG004":
        deep_set(updated, "agents.defaults.subagents.allowAgents", ["main"])
    change = FixChange(
        file_path=context.config_path,
        change_type="config",
        summary=f"Apply {finding.rule_id} to OpenClaw config",
        before=serialize_structured(context.config_format, context.config),
        after=serialize_structured(context.config_format, updated),
    )
    return FixPlanItem(
        fix_id=f"FIX-{finding.rule_id}",
        rule_id=finding.rule_id,
        title=finding.title,
        severity=finding.severity,
        fix_type="auto",
        safe_to_apply=True,
        requires_restart=finding.requires_restart,
        backup_paths=[context.config_path],
        rollback_steps=[f"Restore {context.config_path.name} from backup"],
        verification_steps=[f"Re-run audit and confirm {finding.rule_id} is cleared"],
        changes=[change],
    )


def _permission_fix(finding: Finding) -> FixPlanItem:
    files = [Path(item[0]) for item in finding.evidence.get("files", [])]
    changes = [
        FixChange(
            file_path=file_path,
            change_type="permission",
            summary=f"chmod 600 {file_path.name}",
            before=finding.evidence.get("files", [])[index][1],
            after="0o600",
        )
        for index, file_path in enumerate(files)
    ]
    return FixPlanItem(
        fix_id="FIX-PERM001",
        rule_id=finding.rule_id,
        title=finding.title,
        severity=finding.severity,
        fix_type="auto",
        safe_to_apply=True,
        requires_restart=False,
        backup_paths=files,
        rollback_steps=["Restore original file modes from rollback manifest"],
        verification_steps=["Re-run audit and confirm sensitive files are hardened"],
        changes=changes,
    )


def _compose_patch_fix(context: AuditContext, finding: Finding) -> FixPlanItem:
    patch_path = context.target_path / ".openclaw-remediator" / "patches" / "docker-compose.hardened.override.yaml"
    service = finding.evidence.get("service", "openclaw")
    patch_content = (
        "services:\n"
        f"  {service}:\n"
        "    user: \"1000:1000\"\n"
        "    read_only: true\n"
        "    cap_drop:\n"
        "      - ALL\n"
    )
    return FixPlanItem(
        fix_id=f"FIX-{finding.rule_id}",
        rule_id=finding.rule_id,
        title=finding.title,
        severity=finding.severity,
        fix_type="auto",
        safe_to_apply=True,
        requires_restart=True,
        rollback_steps=[f"Delete generated patch {patch_path.name} if no longer needed"],
        verification_steps=["Review and apply the generated Compose patch during the next restart"],
        changes=[
            FixChange(
                file_path=patch_path,
                change_type="patch",
                summary=f"Generate Compose hardening patch for {service}",
                before=None,
                after=patch_content,
            )
        ],
    )


def _plugin_fix(context: AuditContext, finding: Finding) -> FixPlanItem:
    if not context.config_path or not context.config_format:
        return _fallback_manual_fix(finding)
    updated = dict(context.config)
    existing = updated.get("plugins", [])
    enabled_plugins = set(finding.evidence.get("enabled_plugins", []))
    if isinstance(existing, list):
        updated["plugins"] = [
            item
            for item in existing
            if not (
                (isinstance(item, str) and item in enabled_plugins)
                or (isinstance(item, dict) and item.get("name") in enabled_plugins)
            )
        ]
    return FixPlanItem(
        fix_id="FIX-PLUGIN001",
        rule_id=finding.rule_id,
        title=finding.title,
        severity=finding.severity,
        fix_type="auto",
        safe_to_apply=True,
        requires_restart=True,
        backup_paths=[context.config_path],
        rollback_steps=[f"Restore {context.config_path.name} from backup"],
        verification_steps=["Re-run audit and confirm high-risk plugins are disabled"],
        changes=[
            FixChange(
                file_path=context.config_path,
                change_type="config",
                summary="Disable high-risk plugins temporarily",
                before=serialize_structured(context.config_format, context.config),
                after=serialize_structured(context.config_format, updated),
            )
        ],
    )


def _version_fix(context: AuditContext, finding: Finding) -> FixPlanItem:
    fixed_version = finding.evidence.get("fixed_version")
    return FixPlanItem(
        fix_id=f"FIX-{finding.rule_id}",
        rule_id=finding.rule_id,
        title=finding.title,
        severity=finding.severity,
        fix_type="guided",
        safe_to_apply=False,
        requires_restart=True,
        rollback_steps=["Restore the previous package version using the deployment package manager"],
        verification_steps=["Re-run audit after completing the version upgrade"],
        command_hint=_upgrade_hint(context.install_type, fixed_version),
    )


def _upgrade_hint(install_type: str, fixed_version: str | None) -> str:
    version = fixed_version or "LATEST_SAFE"
    if install_type == "pnpm":
        return f"pnpm add openclaw@{version}"
    if install_type == "npm":
        return f"npm install openclaw@{version}"
    if install_type == "docker-compose":
        return f"Update the Compose image tag to openclaw:{version} and restart the service"
    if install_type == "docker":
        return f"Update the container image to openclaw:{version}"
    return f"Upgrade OpenClaw to {version} using the deployment workflow"


def _fallback_manual_fix(finding: Finding) -> FixPlanItem:
    return FixPlanItem(
        fix_id=f"FIX-{finding.rule_id}",
        rule_id=finding.rule_id,
        title=finding.title,
        severity=finding.severity,
        fix_type="manual",
        safe_to_apply=False,
        requires_restart=finding.requires_restart,
        verification_steps=[f"Re-run audit after manually addressing {finding.rule_id}"],
    )


def _dedupe_patch_fixes(plan: list[FixPlanItem]) -> list[FixPlanItem]:
    deduped: list[FixPlanItem] = []
    seen_patch_targets: set[str] = set()
    for item in plan:
        if item.changes and item.changes[0].change_type == "patch":
            target = str(item.changes[0].file_path)
            if target in seen_patch_targets:
                continue
            seen_patch_targets.add(target)
        deduped.append(item)
    return deduped
