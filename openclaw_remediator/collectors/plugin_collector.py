from __future__ import annotations

from typing import Any


def collect_plugins(config: dict[str, Any]) -> list[str]:
    raw_plugins = config.get("plugins", [])
    plugins: list[str] = []
    if isinstance(raw_plugins, list):
        for item in raw_plugins:
            if isinstance(item, str):
                plugins.append(item)
            elif isinstance(item, dict) and item.get("name"):
                plugins.append(str(item["name"]))
    elif isinstance(raw_plugins, dict):
        for key, value in raw_plugins.items():
            if value not in (False, None):
                plugins.append(str(key))
    return sorted(set(plugins))
