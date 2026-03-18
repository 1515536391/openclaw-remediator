from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import yaml

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None


def ensure_directory(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def deep_get(data: dict[str, Any], path: str, default: Any = None) -> Any:
    current: Any = data
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return default
        current = current[part]
    return current


def deep_set(data: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    current = data
    for part in parts[:-1]:
        existing = current.get(part)
        if not isinstance(existing, dict):
            existing = {}
            current[part] = existing
        current = existing
    current[parts[-1]] = value


def read_structured_file(path: Path) -> tuple[str, dict[str, Any]]:
    suffix = path.suffix.lower()
    raw = path.read_text(encoding="utf-8")
    if suffix == ".json":
        return "json", json.loads(raw)
    if suffix in {".yaml", ".yml"}:
        return "yaml", yaml.safe_load(raw) or {}
    if suffix == ".toml":
        if tomllib is None:
            raise RuntimeError("TOML support requires Python 3.11+")
        return "toml", tomllib.loads(raw)
    raise ValueError(f"Unsupported config file format: {path}")


def write_structured_file(path: Path, file_format: str, data: dict[str, Any]) -> str:
    content = serialize_structured(file_format, data)
    path.write_text(content, encoding="utf-8")
    return content


def serialize_structured(file_format: str, data: dict[str, Any]) -> str:
    if file_format == "json":
        return json.dumps(data, indent=2, sort_keys=True) + os.linesep
    if file_format == "yaml":
        return yaml.safe_dump(data, sort_keys=False)
    if file_format == "toml":
        return _dump_toml(data)
    raise ValueError(f"Unsupported config file format: {file_format}")


def _dump_toml(data: dict[str, Any]) -> str:
    lines: list[str] = []
    _write_toml_table(lines, [], data)
    return os.linesep.join(lines).rstrip() + os.linesep


def _write_toml_table(lines: list[str], prefix: list[str], data: dict[str, Any]) -> None:
    scalar_items: list[tuple[str, Any]] = []
    nested_items: list[tuple[str, dict[str, Any]]] = []
    for key, value in data.items():
        if isinstance(value, dict):
            nested_items.append((key, value))
        else:
            scalar_items.append((key, value))
    if prefix:
        lines.append(f"[{'.'.join(prefix)}]")
    for key, value in scalar_items:
        lines.append(f"{key} = {_toml_value(value)}")
    if prefix and (scalar_items or nested_items):
        lines.append("")
    for index, (key, value) in enumerate(nested_items):
        _write_toml_table(lines, prefix + [key], value)
        if index != len(nested_items) - 1:
            lines.append("")


def _toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    return json.dumps(str(value))


def safe_relpath(path: Path, start: Path) -> str:
    try:
        return str(path.relative_to(start))
    except ValueError:
        return str(path)
