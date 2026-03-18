from __future__ import annotations

from typing import Any

from openclaw_remediator.utils import deep_get


def collect_bind_addresses(config: dict[str, Any]) -> list[str]:
    bind = deep_get(config, "gateway.bind")
    if bind:
        return [str(bind)]
    host = deep_get(config, "gateway.host")
    if host:
        return [str(host)]
    return []
