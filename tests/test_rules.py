from pathlib import Path

from openclaw_remediator.collectors import collect_config
from openclaw_remediator.engine import run_audit
from openclaw_remediator.rules import evaluate_config_rules, evaluate_version_rules


def test_config_rules_detect_risky_settings(tmp_path: Path) -> None:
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
    _, _, config = collect_config(tmp_path)
    findings = evaluate_config_rules(config)
    assert {finding.rule_id for finding in findings} == {"CFG001", "CFG002", "CFG003", "CFG004"}


def test_config_rules_accept_loopback_baseline(tmp_path: Path) -> None:
    config_path = tmp_path / "openclaw.json"
    config_path.write_text(
        (
            "{"
            "\"gateway\": {\"bind\": \"loopback\"}, "
            "\"controlUi\": {\"dangerouslyDisableDeviceAuth\": false}, "
            "\"tools\": {\"deny\": [\"sessions_spawn\"]}, "
            "\"agents\": {\"defaults\": {\"subagents\": {\"allowAgents\": [\"main\"]}}}"
            "}"
        ),
        encoding="utf-8",
    )
    _, _, config = collect_config(tmp_path)
    findings = evaluate_config_rules(config)
    assert findings == []


def test_permission_rule_detects_broad_modes(tmp_path: Path) -> None:
    secret_file = tmp_path / "openclaw.secret"
    secret_file.write_text("token=abc", encoding="utf-8")
    secret_file.chmod(0o644)
    report = run_audit(tmp_path)
    assert any(finding.rule_id == "PERM001" for finding in report.findings)


def test_version_catalog_rule_matches_range() -> None:
    catalog = Path("openclaw_remediator/feeds/vuln_catalog.json")
    findings = evaluate_version_rules("1.8.0", catalog)
    assert any(finding.rule_id == "VER001" for finding in findings)
