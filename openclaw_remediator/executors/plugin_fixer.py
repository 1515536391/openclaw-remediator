from __future__ import annotations

from openclaw_remediator.models import FixPlanItem
from openclaw_remediator.utils import read_structured_file, write_structured_file


def apply_plugin_fix(fix: FixPlanItem) -> None:
    config_changes = [change for change in fix.changes if change.change_type == "config"]
    if not config_changes:
        return
    path = config_changes[0].file_path
    file_format, data = read_structured_file(path)
    risky_plugins = {"shell-exec", "terminal-agent"}
    existing = data.get("plugins", [])
    if isinstance(existing, list):
        data["plugins"] = [
            item
            for item in existing
            if not (
                (isinstance(item, str) and item in risky_plugins)
                or (isinstance(item, dict) and item.get("name") in risky_plugins)
            )
        ]
    elif isinstance(existing, dict):
        for plugin_name in risky_plugins:
            if plugin_name in existing:
                existing[plugin_name] = False
    write_structured_file(path, file_format, data)
