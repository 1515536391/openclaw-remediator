from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from openclaw_remediator.engine import (
    run_audit,
    run_fix,
    run_plan,
    run_rollback,
    run_update_feed,
    run_verify,
)
from openclaw_remediator.reporters import render_fix_diff


app = typer.Typer(help="Remediation-first security CLI for local OpenClaw deployments.")
console = Console()


def _target(path: str) -> Path:
    return Path(path).resolve()


@app.command()
def audit(target: str = typer.Option(".", help="OpenClaw deployment path")) -> None:
    report = run_audit(_target(target))
    _print_report_summary("Audit", report)


@app.command()
def plan(target: str = typer.Option(".", help="OpenClaw deployment path")) -> None:
    report = run_plan(_target(target))
    _print_report_summary("Plan", report)
    _print_fix_table(report)


@app.command()
def fix(
    target: str = typer.Option(".", help="OpenClaw deployment path"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Preview fixes only"),
    apply: bool = typer.Option(False, "--apply", help="Apply safe automatic fixes"),
    apply_upgrades: bool = typer.Option(False, help="Also allow upgrade actions when implemented"),
) -> None:
    report = run_fix(_target(target), dry_run=dry_run, apply=apply, apply_upgrades=apply_upgrades)
    _print_report_summary("Fix", report)
    if dry_run:
        for fix_item in report.planned_fixes:
            diff = render_fix_diff(fix_item)
            if diff:
                console.print(f"[bold]{fix_item.fix_id}[/bold]")
                console.print(diff)


@app.command()
def verify(target: str = typer.Option(".", help="OpenClaw deployment path")) -> None:
    report = run_verify(_target(target))
    _print_report_summary("Verify", report)


@app.command()
def rollback(target: str = typer.Option(".", help="OpenClaw deployment path")) -> None:
    report = run_rollback(_target(target))
    _print_report_summary("Rollback", report)


@app.command("update-feed")
def update_feed(
    target: str = typer.Option(".", help="OpenClaw deployment path"),
    source_url: str | None = typer.Option(None, help="Feed JSON URL"),
) -> None:
    destination = run_update_feed(_target(target), source_url=source_url)
    console.print(f"Updated advisory catalog: {destination}")


def _print_report_summary(label: str, report) -> None:
    console.print(f"{label} complete")
    console.print(f"Findings: {len(report.findings)}")
    console.print(f"Planned fixes: {len(report.planned_fixes)}")
    if report.applied_fixes:
        console.print(f"Applied fixes: {len(report.applied_fixes)}")
    for report_path in report.report_paths:
        console.print(f"Report: {report_path}")


def _print_fix_table(report) -> None:
    if not report.planned_fixes:
        return
    table = Table("Fix ID", "Severity", "Type", "Restart", "Title")
    for fix in report.planned_fixes:
        table.add_row(
            fix.fix_id,
            fix.severity,
            fix.fix_type,
            "yes" if fix.requires_restart else "no",
            fix.title,
        )
    console.print(table)


if __name__ == "__main__":
    app()
