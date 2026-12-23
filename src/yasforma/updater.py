"""In-app update from GitHub Releases: check, verify (SHA256SUMS), back up user data, hand off to the OS installer.

No token is bundled. A private repo answers 404 without credentials; the user may add a read-only token,
stored in the OS keyring when available, else in a 0600 file (documented shortcut). Only the configured
repo's assets over HTTPS are accepted, and downloaded code is only ever opened by the platform installer.
"""
from __future__ import annotations
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import VERSION
from .settings import default_settings_path

REPO = "Yasora-Labs/YasForma"  # configurable: owner/repo
API = "https://api.github.com"
USER_AGENT = "YasoraUpdater/1"  # generic on purpose: no version, machine or user data
CHECK_INTERVAL = 24 * 3600
MAX_DOWNLOAD = 1 << 30
ASSET_HOSTS = ("github.com", "api.github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com",
               "github-releases.githubusercontent.com")
PRIVATE_MESSAGE = "Updates unavailable: repository is private, add an access token in Settings"


class UpdateError(Exception):
    pass


# ---- versions -----------------------------------------------------------------------------------------------
def parse_version(text: str) -> tuple:
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.\-]+))?(?:\+.*)?", text.strip())
    if not m:
        raise ValueError(f"not a semantic version: {text!r}")
    pre = m.group(4)
    # A release outranks any prerelease of the same core; prerelease ids compare numerically then lexically.
    ids = () if pre is None else tuple((0, int(p), "") if p.isdigit() else (1, 0, p) for p in pre.split("."))
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), pre is None, ids)


def is_newer(candidate: str, installed: str = VERSION) -> bool:
    try:
        return parse_version(candidate) > parse_version(installed)
    except ValueError:
        return False


# ---- results ------------------------------------------------------------------------------------------------
@dataclass
class CheckResult:
    status: str  # available | current | private | bad_token | offline
    version: str = ""
    notes: str = ""
    assets: dict[str, str] = field(default_factory=dict)  # name -> download url

    @property
    def message(self) -> str:
        return {"private": PRIVATE_MESSAGE, "bad_token": "The access token was rejected or cannot read this repository",
                "current": "YasForma is up to date", "offline": "", "available": f"Update available: {self.version}"}[self.status]


class _StripAuthOnRedirect(HTTPRedirectHandler):
    """Never forward the token to another host (asset redirects go to a CDN) and never leave HTTPS."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlparse(newurl).scheme != "https":
            raise UpdateError("Redirect left HTTPS")
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urlparse(newurl).netloc != urlparse(req.full_url).netloc:
            new.remove_header("Authorization")
        return new


def default_opener(req: Request, timeout: float):
    return build_opener(_StripAuthOnRedirect).open(req, timeout=timeout)


Opener = Callable[[Request, float], object]


def _request(url: str, token: str | None, accept: str) -> Request:
    headers = {"User-Agent": USER_AGENT, "Accept": accept}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return Request(url, headers=headers)


def allowed_asset_url(url: str, repo: str = REPO) -> bool:
    u = urlparse(url)
    if u.scheme != "https" or u.netloc not in ASSET_HOSTS:
        return False
    if u.netloc == "github.com":
        return u.path.startswith(f"/{repo}/releases/download/")
    if u.netloc == "api.github.com":
        return u.path.startswith(f"/repos/{repo}/releases/assets/")
    return True  # signed CDN URLs are only reached by redirect from an allowed URL


# ---- check --------------------------------------------------------------------------------------------------
def check_latest(token: str | None = None, beta: bool = False, installed: str = VERSION, repo: str = REPO,
                 opener: Opener = default_opener, timeout: float = 7) -> CheckResult:
    url = f"{API}/repos/{repo}/releases" + ("?per_page=20" if beta else "/latest")
    try:
        with opener(_request(url, token, "application/vnd.github+json"), timeout) as resp:
            data = json.load(resp)
    except HTTPError as exc:
        if exc.code in (401, 404) or (exc.code == 403 and not _rate_limited(exc)):
            if not token and exc.code == 404 and _repo_is_public(repo, opener, timeout):
                return CheckResult("current")  # public repo, no release published yet
            return CheckResult("bad_token" if token else "private")
        return CheckResult("offline")  # rate limit or server error: stay silent
    except (URLError, OSError, ValueError, UpdateError):
        return CheckResult("offline")
    releases = data if isinstance(data, list) else [data]
    best = None
    for rel in releases:
        if not isinstance(rel, dict) or rel.get("draft") or (rel.get("prerelease") and not beta):
            continue
        try:
            tag = str(rel["tag_name"])
            parse_version(tag)
        except (KeyError, ValueError):
            continue
        if best is None or parse_version(tag) > parse_version(best["tag_name"]):
            best = rel
    if best is None:
        return CheckResult("current")
    version = best["tag_name"].lstrip("v")
    if not is_newer(version, installed):
        return CheckResult("current", version)
    assets = {}
    for a in best.get("assets", []):
        # With a token private assets are only downloadable via the API URL; otherwise the public URL.
        link = a.get("url") if token else a.get("browser_download_url")
        if isinstance(a.get("name"), str) and isinstance(link, str) and allowed_asset_url(link, repo):
            assets[a["name"]] = link
    return CheckResult("available", version, str(best.get("body") or "")[:4000], assets)


def _repo_is_public(repo: str, opener: Opener, timeout: float) -> bool:
    try:
        with opener(_request(f"{API}/repos/{repo}", None, "application/vnd.github+json"), timeout):
            return True
    except Exception:  # noqa: BLE001 - any failure means we cannot claim it is public
        return False


def _rate_limited(exc: HTTPError) -> bool:
    return exc.headers is not None and exc.headers.get("X-RateLimit-Remaining") == "0"


def should_check(settings: dict, now: float | None = None) -> bool:
    now = time.time() if now is None else now
    return bool(settings.get("update_auto_check", True)) and now - float(settings.get("update_last_check", 0)) >= CHECK_INTERVAL


def worth_proposing(result: CheckResult, settings: dict, manual: bool) -> bool:
    return result.status == "available" and (manual or result.version != settings.get("update_skipped"))


# ---- assets, download, integrity ---------------------------------------------------------------------------
def platform_asset_name(assets: dict[str, str]) -> str | None:
    if sys.platform == "darwin":
        want = "macOS-arm64.dmg" if platform.machine() == "arm64" else "macOS-x86_64.dmg"
    elif sys.platform == "win32":
        # Inno Setup puts unins000.exe beside the app; an unzipped portable build has none.
        portable = getattr(sys, "frozen", False) and not Path(sys.executable).with_name("unins000.exe").exists()
        want = "Windows-x64-portable.zip" if portable else "Windows-x64-Setup.exe"
    else:
        want = "Linux-x86_64.AppImage" if os.environ.get("APPIMAGE") else "Linux-amd64.deb"
    return next((n for n in assets if n.endswith(want)), None)


def parse_sums(text: str) -> dict[str, str]:
    out = {}
    for line in text.splitlines():
        m = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(.+)", line.strip())
        if m:
            out[Path(m.group(2)).name] = m.group(1).lower()
    return out


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_sha256(path: Path, expected: str) -> None:
    if sha256_file(path) != expected.lower():
        path.unlink(missing_ok=True)
        raise UpdateError("SHA256 mismatch: the download was discarded")


def download(url: str, dest: Path, token: str | None = None, repo: str = REPO, opener: Opener = default_opener,
             progress: Callable[[int, int], None] | None = None) -> Path:
    if not allowed_asset_url(url, repo):
        raise UpdateError("Refusing a download outside the configured repository")
    req = _request(url, token, "application/octet-stream")
    dest.parent.mkdir(parents=True, exist_ok=True)
    done = 0
    try:
        with opener(req, 60) as resp, open(dest, "wb") as out:
            total = int(resp.headers.get("Content-Length") or 0)
            while chunk := resp.read(1 << 18):
                done += len(chunk)
                if done > MAX_DOWNLOAD:
                    raise UpdateError("Download is larger than the safety limit")
                out.write(chunk)
                if progress:
                    progress(done, total)
    except (URLError, OSError) as exc:
        dest.unlink(missing_ok=True)
        raise UpdateError(f"Download failed: {exc}") from exc
    except UpdateError:
        dest.unlink(missing_ok=True)
        raise
    return dest


def fetch_verified(result: CheckResult, tmp_dir: Path, token: str | None = None, repo: str = REPO,
                   opener: Opener = default_opener, progress=None) -> Path:
    """Download the platform installer plus SHA256SUMS and refuse unless the hash matches."""
    name = platform_asset_name(result.assets)
    sums_name = next((n for n in result.assets if n in ("SHA256SUMS", "SHA256SUMS.txt")), None)
    if not name or not sums_name:
        raise UpdateError("The release has no installer for this system or no SHA256SUMS asset")
    sums_path = download(result.assets[sums_name], tmp_dir / sums_name, token, repo, opener)
    expected = parse_sums(sums_path.read_text(encoding="utf-8", errors="replace")).get(name)
    if not expected:
        raise UpdateError("SHA256SUMS does not list the installer")
    path = download(result.assets[name], tmp_dir / name, token, repo, opener, progress)
    verify_sha256(path, expected)
    return path


def is_portable_asset(name: str) -> bool:
    return name.lower().endswith((".zip", ".appimage"))


def done_hint(name: str) -> str:
    if is_portable_asset(name):
        return f"Verified {name}. Its folder is open: replace your current copy with it, then restart."
    how = "drag YasForma to Applications, then restart" if sys.platform == "darwin" else "finish it, then restart YasForma"
    return f"Verified {name}. The installer is open: {how}."


def open_installer(path: Path) -> None:
    """The only place downloaded code is touched: the platform's own installer (DMG mount, Setup.exe, package manager)."""
    if is_portable_asset(path.name):  # nothing to run: show the verified file; the user swaps it in themselves
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path.parent)])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    elif sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open", str(path)])


# ---- data safety: backup + rollback offer ------------------------------------------------------------------
def data_dir() -> Path:
    return default_settings_path().parent


def _pending_path(d: Path) -> Path:
    return d.with_name(d.name + ".update-pending.json")


def backup_data(version_to: str, d: Path | None = None) -> Path:
    """Copy the user data dir aside (kept until the new version starts successfully)."""
    d = d or data_dir()
    backup = d.with_name(d.name + ".pre-update")
    if backup.exists():
        shutil.rmtree(backup)
    if d.exists():
        shutil.copytree(d, backup, ignore=shutil.ignore_patterns("update-token"))  # never copy the credential
    else:
        backup.mkdir(parents=True)
    _pending_path(d).write_text(json.dumps({"from": VERSION, "to": version_to, "backup": str(backup), "attempts": 0}), encoding="utf-8")
    return backup


def boot_state(version: str = VERSION, d: Path | None = None) -> str:
    """Call at startup before building the UI. Returns 'none' | 'updated' | 'rollback_offer'."""
    d = d or data_dir()
    p = _pending_path(d)
    try:
        pend = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "none"
    if pend.get("to") != version:
        return "none"  # installer not run yet (or an older build): keep the backup
    if pend.get("attempts", 0) >= 1:
        return "rollback_offer"  # last start of the new version never reached mark_started_ok
    pend["attempts"] = 1
    p.write_text(json.dumps(pend), encoding="utf-8")
    return "updated"


def mark_started_ok(d: Path | None = None) -> None:
    d = d or data_dir()
    try:
        pend = json.loads(_pending_path(d).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    shutil.rmtree(pend.get("backup", ""), ignore_errors=True)
    _pending_path(d).unlink(missing_ok=True)


def rollback_data(d: Path | None = None) -> bool:
    d = d or data_dir()
    p = _pending_path(d)
    try:
        backup = Path(json.loads(p.read_text(encoding="utf-8"))["backup"])
    except (OSError, ValueError, KeyError):
        return False
    if not backup.is_dir():
        return False
    token = get_token_file()  # rollback restores settings, not credentials: keep the current token state
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(backup, d)
    if token is not None:
        _write_token_file(token)
    p.unlink(missing_ok=True)
    shutil.rmtree(backup, ignore_errors=True)
    return True


# ---- token storage ------------------------------------------------------------------------------------------
def _token_file() -> Path:
    return data_dir() / "update-token"


def _write_token_file(token: str) -> None:
    """Single writer: the file is created 0600 from the start (never world-readable, even briefly)."""
    f = _token_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(token)
    os.chmod(f, 0o600)  # also tightens a pre-existing file


def get_token_file() -> str | None:
    try:
        return _token_file().read_text(encoding="utf-8")
    except OSError:
        return None


def get_token() -> str | None:
    try:
        import keyring  # optional; not a dependency
        t = keyring.get_password("YasForma", "update-token")
        if t:
            return t
    except Exception:
        pass
    try:
        return _token_file().read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def set_token(token: str) -> None:
    token = token.strip()
    if not token:
        return clear_token()
    try:
        import keyring
        keyring.set_password("YasForma", "update-token", token)
        return
    except Exception:
        pass
    _write_token_file(token)  # shortcut: 0600 file instead of the OS keyring, until `keyring` ships in the frozen app


def clear_token() -> None:
    try:
        import keyring
        keyring.delete_password("YasForma", "update-token")
    except Exception:
        pass
    _token_file().unlink(missing_ok=True)
