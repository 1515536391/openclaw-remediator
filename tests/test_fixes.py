from pathlib import Path

from openclaw_remediator.engine import run_fix


def test_fix_dry_run_leaves_config_unchanged(tmp_path: Path) -> None:
    config_path = tmp_path / "openclaw.yaml"
    config_path.write_text(
        "\n".join(
            [
                "gateway:",
                "  bind: lan",
                "controlUi:",
                "  dangerouslyDisableDeviceAuth: true",
                "tools:",
                "  deny: []",
            ]
        ),
        encoding="utf-8",
    )
    before = config_path.read_text(encoding="utf-8")
    report = run_fix(tmp_path, dry_run=True, apply=False)
    assert config_path.read_text(encoding="utf-8") == before
    assert any(fix.status == "dry-run" for fix in report.planned_fixes)


def test_fix_apply_updates_config_and_permissions(tmp_path: Path) -> None:
    config_path = tmp_path / "openclaw.yaml"
    config_path.write_text(
        "\n".join(
            [
                "gateway:",
                "  bind: lan",
                "controlUi:",
                "  dangerouslyDisableDeviceAuth: true",
                "tools:",
                "  deny: []",
                "agents:",
                "  defaults:",
                "    subagents:",
                "      allowAgents:",
                "        - '*'",
            ]
        ),
        encoding="utf-8",
    )
    secret_file = tmp_path / "transcript.log"
    secret_file.write_text("secret", encoding="utf-8")
    secret_file.chmod(0o644)
    report = run_fix(tmp_path, dry_run=False, apply=True)
    updated = config_path.read_text(encoding="utf-8")
    assert "loopback" in updated
    assert "dangerouslyDisableDeviceAuth: false" in updated
    assert "sessions_spawn" in updated
    assert "main" in updated
    assert any(fix.status == "applied" for fix in report.applied_fixes)
