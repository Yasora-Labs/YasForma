"""Per-user settings persistence (output folder, collision policy, theme, local AI opt-in)."""
from __future__ import annotations
import json
import os
from pathlib import Path
import sys
from typing import Any
import uuid
from .paths import default_output

VALID_POLICIES = ("skip", "suffix", "overwrite")
VALID_THEMES = ("jasmine-dark",)


def default_settings_path() -> Path:
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
        return base / "YasoraMarkdownStudio" / "settings.json"
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / "YasoraMarkdownStudio" / "settings.json"
    base = Path(os.environ.get("XDG_CONFIG_HOME", str(home / ".config")))
    return base / "yasora-markdown-studio" / "settings.json"


def default_settings() -> dict[str, Any]:
    return {
        "output_dir": str(default_output()),
        "collision_policy": "skip",
        "theme": "jasmine-dark",
        "ollama_enabled": False,
    }


def _normalize(raw: dict[str, Any]) -> dict[str, Any]:
    cfg = default_settings()
    out = raw.get("output_dir")
    if isinstance(out, str) and out.strip():
        cfg["output_dir"] = out.strip()
    policy = raw.get("collision_policy")
    if isinstance(policy, str) and policy in VALID_POLICIES:
        cfg["collision_policy"] = policy
    theme = raw.get("theme")
    if isinstance(theme, str) and theme in VALID_THEMES:
        cfg["theme"] = theme
    ollama = raw.get("ollama_enabled")
    if isinstance(ollama, bool):
        cfg["ollama_enabled"] = ollama
    return cfg


def load_settings(path: Path | None = None) -> dict[str, Any]:
    target = path or default_settings_path()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return _normalize(data)
    except (OSError, ValueError, TypeError):
        pass
    return default_settings()


def save_settings(data: dict[str, Any], path: Path | None = None) -> Path:
    target = path or default_settings_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    normalized = _normalize(data)
    tmp = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(normalized, indent=2) + "\n", encoding="utf-8", newline="\n")
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink()
    return target
