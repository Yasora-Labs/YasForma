"""Per-user settings persistence (output folder, collision policy, theme, local AI opt-in)."""
from __future__ import annotations
import json
import os
import shutil
from pathlib import Path
import sys
from typing import Any
import uuid
from .paths import default_output

VALID_POLICIES = ("skip", "suffix", "overwrite")
VALID_THEMES = ("jasmine-dark",)


LEGACY_NAME = "Yasora Markdown Studio"  # pre-rename product name; only used for one-time data migration


def default_settings_path(legacy: bool = False) -> Path:
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
        return base / ("YasoraMarkdownStudio" if legacy else "YasForma") / "settings.json"
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / ("YasoraMarkdownStudio" if legacy else "YasForma") / "settings.json"
    base = Path(os.environ.get("XDG_CONFIG_HOME", str(home / ".config")))
    return base / ("yasora-markdown-studio" if legacy else "yasforma") / "settings.json"


def default_settings() -> dict[str, Any]:
    return {
        "output_dir": str(default_output()),
        "collision_policy": "skip",
        "theme": "jasmine-dark",
        "ollama_enabled": False,
        "update_auto_check": True,
        "update_beta": False,
        "update_skipped": "",
        "update_last_check": 0,
        "rating": 0,            # 1-5 stars chosen by the user; 0 = not rated. Local only, never transmitted.
        "rating_prompted": "",  # app version the gentle prompt was last shown for
        "rating_never": False,  # "Don't ask again"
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
    for key in ("update_auto_check", "update_beta", "rating_never"):
        if isinstance(raw.get(key), bool):
            cfg[key] = raw[key]
    if isinstance(raw.get("update_skipped"), str) and len(raw["update_skipped"]) <= 50:
        cfg["update_skipped"] = raw["update_skipped"]
    stars = raw.get("rating")
    if isinstance(stars, int) and not isinstance(stars, bool) and 0 <= stars <= 5:
        cfg["rating"] = stars
    if isinstance(raw.get("rating_prompted"), str) and len(raw["rating_prompted"]) <= 50:
        cfg["rating_prompted"] = raw["rating_prompted"]
    last = raw.get("update_last_check")
    if isinstance(last, (int, float)) and not isinstance(last, bool) and last >= 0:
        cfg["update_last_check"] = float(last)
    return cfg


def migrate_legacy(new_path: Path | None = None, old_path: Path | None = None) -> bool:
    """One-time, idempotent copy of pre-rename settings; the old files are left untouched."""
    new_path = new_path or default_settings_path()
    old_path = old_path or default_settings_path(legacy=True)
    if new_path.exists() or not old_path.is_file():
        return False
    try:
        data = json.loads(old_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return False
        legacy_out = default_output(LEGACY_NAME)
        if data.get("output_dir") == str(legacy_out):
            data["output_dir"] = str(default_output())
            # Move the old default output folder only when it cannot overwrite anything.
            if legacy_out.is_dir() and not default_output().exists():
                shutil.move(str(legacy_out), str(default_output()))
            elif default_output().exists():
                data["output_dir"] = str(legacy_out)
        save_settings(data, new_path)
        return True
    except (OSError, ValueError, TypeError):
        return False


def load_settings(path: Path | None = None) -> dict[str, Any]:
    if path is None:
        migrate_legacy()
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
