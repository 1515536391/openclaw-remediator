from __future__ import annotations

from openclaw_remediator.models import FixPlanItem
from openclaw_remediator.utils import deep_set, read_structured_file, write_structured_file


def apply_config_fix(fix: FixPlanItem) -> None:
    config_changes = [change for change in fix.changes if change.change_type == "config"]
    if not config_changes:
        return
    path = config_changes[0].file_path
    file_format, data = read_structured_file(path)
    if fix.rule_id == "CFG001":
        deep_set(data, "gateway.bind", "loopback")
    elif fix.rule_id == "CFG002":
        deep_set(data, "controlUi.dangerouslyDisableDeviceAuth", False)
    elif fix.rule_id == "CFG003":
        tools_deny = data.get("tools", {}).get("deny", [])
        if not isinstance(tools_deny, list):
            tools_deny = [str(tools_deny)]
        if "sessions_spawn" not in {str(item).lower() for item in tools_deny}:
            tools_deny.append("sessions_spawn")
        deep_set(data, "tools.deny", tools_deny)
    elif fix.rule_id == "CFG004":
        deep_set(data, "agents.defaults.subagents.allowAgents", ["main"])
    write_structured_file(path, file_format, data)
