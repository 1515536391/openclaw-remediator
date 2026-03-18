from __future__ import annotations

from pathlib import Path

from openclaw_remediator.collectors import (
    collect_bind_addresses,
    collect_config,
    collect_docker,
    collect_plugins,
    collect_sensitive_permissions,
    collect_versions,
    detect_installation,
)
from openclaw_remediator.executors import (
    BackupManager,
    apply_compose_patch,
    apply_config_fix,
    apply_permission_fix,
    apply_plugin_fix,
    rollback_latest,
)
from openclaw_remediator.feeds import load_catalog_path, update_catalog
from openclaw_remediator.models import AuditContext, AuditReport, FixPlanItem, VerifyResult
from openclaw_remediator.planners import build_fix_plan
from openclaw_remediator.reporters import write_json_report, write_markdown_report
from openclaw_remediator.rules import (
    evaluate_config_rules,
    evaluate_docker_rules,
    evaluate_permission_rules,
    evaluate_plugin_rules,
    evaluate_version_rules,
)
from openclaw_remediator.utils import ensure_directory


def collect_context(target_path: Path) -> AuditContext:
    install_type, install_evidence = detect_installation(target_path)
    openclaw_version, node_version = collect_versions(target_path)
    config_path, config_format, config = collect_config(target_path)
    compose_path, compose_data = collect_docker(target_path)
    sensitive_files, permission_modes = collect_sensitive_permissions(target_path)
    plugins = collect_plugins(config)
    bound_addresses = collect_bind_addresses(config)
    return AuditContext(
        target_path=target_path,
        install_type=install_type,
        install_evidence=install_evidence,
        openclaw_version=openclaw_version,
        node_version=node_version,
        config_path=config_path,
        config_format=config_format,
        config=config,
        plugins=plugins,
        sensitive_files=sensitive_files,
        permission_modes=permission_modes,
        compose_path=compose_path,
        compose_data=compose_data,
        bound_addresses=bound_addresses,
    )


def run_audit(target_path: Path) -> AuditReport:
    context = collect_context(target_path)
    findings = []
    findings.extend(evaluate_version_rules(context.openclaw_version, load_catalog_path()))
    findings.extend(evaluate_config_rules(context.config))
    findings.extend(evaluate_permission_rules(context.permission_modes))
    findings.extend(evaluate_plugin_rules(context.plugins))
    findings.extend(evaluate_docker_rules(context.compose_data))
    report = AuditReport(context=context, findings=findings, planned_fixes=build_fix_plan(context, findings))
    return _write_reports(report, target_path, "audit")


def run_plan(target_path: Path) -> AuditReport:
    report = run_audit(target_path)
    return _write_reports(report, target_path, "plan")


def run_fix(target_path: Path, *, dry_run: bool, apply: bool, apply_upgrades: bool = False) -> AuditReport:
    if dry_run == apply:
        raise ValueError("Choose exactly one of --dry-run or --apply.")
    report = run_audit(target_path)
    if dry_run:
        for fix in report.planned_fixes:
            fix.status = "dry-run"
        return _write_reports(report, target_path, "fix-dry-run")

    applicable = [
        fix
        for fix in report.planned_fixes
        if fix.fix_type == "auto" and (fix.safe_to_apply or apply_upgrades)
    ]
    manager = BackupManager(target_path)
    manifest = manager.create_manifest(_collect_backup_paths(applicable))
    for fix in applicable:
        _apply_fix(fix)
        fix.status = "applied"
    verification_report = run_audit(target_path)
    report.applied_fixes = applicable
    report.rollback_manifest = manifest
    report.findings = verification_report.findings
    report.planned_fixes = verification_report.planned_fixes
    report.verification_results = [build_verify_result(verification_report)]
    return _write_reports(report, target_path, "fix-apply")


def run_verify(target_path: Path) -> AuditReport:
    report = run_audit(target_path)
    report.verification_results = [build_verify_result(report)]
    return _write_reports(report, target_path, "verify")


def run_rollback(target_path: Path) -> AuditReport:
    manifest = rollback_latest(target_path)
    report = run_audit(target_path)
    if manifest is None:
        report.verification_results = [
            VerifyResult(success=False, summary="No rollback manifest found", remaining_findings=report.findings)
        ]
        return _write_reports(report, target_path, "rollback")
    report.rollback_manifest = manifest
    report.verification_results = [build_verify_result(report)]
    return _write_reports(report, target_path, "rollback")


def run_update_feed(target_path: Path, source_url: str | None = None) -> Path:
    destination = ensure_directory(target_path / ".openclaw-remediator" / "feeds") / "vuln_catalog.json"
    return update_catalog(destination, source_url=source_url)


def build_verify_result(report: AuditReport) -> VerifyResult:
    remaining = [finding for finding in report.findings if finding.fixable]
    success = len(remaining) == 0
    summary = "No remaining auto-fixable findings" if success else f"{len(remaining)} fixable findings remain"
    return VerifyResult(success=success, remaining_findings=remaining, summary=summary)


def _collect_backup_paths(fixes: list[FixPlanItem]) -> list[Path]:
    paths: list[Path] = []
    seen: set[str] = set()
    for fix in fixes:
        for path in fix.backup_paths:
            key = str(path)
            if key in seen:
                continue
            seen.add(key)
            paths.append(path)
    return paths


def _apply_fix(fix: FixPlanItem) -> None:
    if fix.rule_id.startswith("CFG"):
        apply_config_fix(fix)
    elif fix.rule_id == "PERM001":
        apply_permission_fix(fix)
    elif fix.rule_id.startswith("DOCKER"):
        apply_compose_patch(fix)
    elif fix.rule_id == "PLUGIN001":
        apply_plugin_fix(fix)


def _write_reports(report: AuditReport, target_path: Path, prefix: str) -> AuditReport:
    reports_dir = ensure_directory(target_path / ".openclaw-remediator" / "reports")
    markdown_path = reports_dir / f"{prefix}.md"
    json_path = reports_dir / f"{prefix}.json"
    write_markdown_report(report, markdown_path)
    write_json_report(report, json_path)
    report.report_paths = [markdown_path, json_path]
    return report
