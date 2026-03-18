from pathlib import Path

from openclaw_remediator.engine import run_fix, run_rollback


def test_rollback_restores_previous_config(tmp_path: Path) -> None:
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
    run_fix(tmp_path, dry_run=False, apply=True)
    assert config_path.read_text(encoding="utf-8") != before
    run_rollback(tmp_path)
    assert config_path.read_text(encoding="utf-8") == before
