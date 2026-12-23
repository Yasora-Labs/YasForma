"""Local-only 1-5 star rating. GitHub has no star ratings, so after rating we only open pages the user submits themselves.

Nothing is sent anywhere and no GitHub credentials are used: the rating lives in the local settings file.
"""
from __future__ import annotations
import locale
import os
import platform
from urllib.parse import quote

from . import VERSION
from .updater import REPO

REPO_URL = f"https://github.com/{REPO}"
# Checked 2026-12-23: Discussions are disabled on the repo, so reviews go to a prefilled issue. Flip if enabled.
DISCUSSIONS_ENABLED = False
RTL_LANGS = {"ar", "fa", "he", "ur", "ps", "ckb", "yi"}


def review_url(stars: int, version: str = VERSION, system: str | None = None) -> str:
    """Prefilled new-issue/discussion URL; the user reviews and submits it on GitHub themselves."""
    if not 1 <= stars <= 5:
        raise ValueError("stars must be 1-5")
    system = system or platform.system() or "unknown"
    title = f"Review: {stars}/5 for YasForma {version}"
    body = (f"Rating: {stars}/5\nVersion: {version}\nSystem: {system}\n\n"
            "What worked well, and what could be better? (Public once you submit it. Delete this line.)")
    q = f"title={quote(title, safe='')}&body={quote(body, safe='')}"
    if DISCUSSIONS_ENABLED:
        return f"{REPO_URL}/discussions/new?category=general&{q}"
    return f"{REPO_URL}/issues/new?{q}"


def should_prompt(settings: dict, version: str = VERSION) -> bool:
    """Gentle: at most once per version, never again after 'Don't ask again'."""
    return not settings.get("rating_never") and settings.get("rating_prompted") != version


def is_rtl(lang: str | None = None) -> bool:
    lang = lang or os.environ.get("LC_ALL") or os.environ.get("LANG") or (locale.getlocale()[0] or "")
    return lang.replace("-", "_").split("_")[0].split(".")[0].lower() in RTL_LANGS
