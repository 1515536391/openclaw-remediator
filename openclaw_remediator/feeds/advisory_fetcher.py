from __future__ import annotations

from pathlib import Path

import requests


def load_catalog_path() -> Path:
    return Path(__file__).with_name("vuln_catalog.json")


def update_catalog(destination: Path, source_url: str | None = None) -> Path:
    source_url = source_url or "https://raw.githubusercontent.com/example/openclaw-remediator-feed/main/vuln_catalog.json"
    response = requests.get(source_url, timeout=10)
    response.raise_for_status()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(response.content)
    return destination
