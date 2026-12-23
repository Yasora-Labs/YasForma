"""'Open with' support: file-type table, safe argv/Apple-event path intake, single-instance forwarding.

Paths from the OS are only ever *queued for conversion* (read, never executed or imported).
"""
from __future__ import annotations
import os
import stat
import time
import uuid
from pathlib import Path
from typing import Iterable

from .paths import SUPPORTED

# ext -> (freedesktop MIME type, macOS UTI or ""). Keys MUST equal paths.SUPPORTED (tests enforce it).
FILE_TYPES: dict[str, tuple[str, str]] = {
    ".pdf": ("application/pdf", "com.adobe.pdf"),
    ".docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "org.openxmlformats.wordprocessingml.document"),
    ".pptx": ("application/vnd.openxmlformats-officedocument.presentationml.presentation", "org.openxmlformats.presentationml.presentation"),
    ".xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "org.openxmlformats.spreadsheetml.sheet"),
    ".xls": ("application/vnd.ms-excel", "com.microsoft.excel.xls"),
    ".html": ("text/html", "public.html"),
    ".htm": ("text/html", "public.html"),
    ".csv": ("text/csv", "public.comma-separated-values-text"),
    ".json": ("application/json", "public.json"),
    ".xml": ("application/xml", "public.xml"),
    ".txt": ("text/plain", "public.plain-text"),
    ".md": ("text/markdown", "net.daringfireball.markdown"),
    ".msg": ("application/vnd.ms-outlook", ""),
    ".epub": ("application/epub+zip", "org.idpf.epub-container"),
    ".jpg": ("image/jpeg", "public.jpeg"),
    ".jpeg": ("image/jpeg", "public.jpeg"),
    ".png": ("image/png", "public.png"),
    ".wav": ("audio/x-wav", "com.microsoft.waveform-audio"),
    ".mp3": ("audio/mpeg", "public.mp3"),
    ".zip": ("application/zip", "public.zip-archive"),
}
assert set(FILE_TYPES) == SUPPORTED, "FILE_TYPES drifted from paths.SUPPORTED"

MAX_BYTES = 512 * 1024 * 1024  # refuse to queue absurdly large single files
STALE_SECONDS = 5.0            # heartbeat age after which the running instance is presumed dead
INBOX_MAX_AGE = 60.0           # forwarded paths older than this are dropped, never opened late


def accept_path(raw: str) -> tuple[Path | None, str]:
    """Validate one OS-supplied path. Returns (absolute path, "") or (None, reason)."""
    if not isinstance(raw, str) or not raw.strip() or "\0" in raw or len(raw) > 4096:
        return None, "Not a usable file path"
    if "://" in raw:
        return None, "Only local files can be opened"
    path = Path(raw.strip()).expanduser()
    try:
        path = Path(os.path.abspath(path))  # normalises '..' without following links
        st = path.lstat()
    except OSError:
        return None, f"Cannot read {path.name or raw}"
    if stat.S_ISLNK(st.st_mode):
        return None, f"{path.name} is a link; open the real file instead"
    if stat.S_ISDIR(st.st_mode):
        return path, ""  # folders are the existing 'Convert folder' context-menu verb
    if not stat.S_ISREG(st.st_mode):
        return None, f"{path.name} is not a regular file"
    if path.suffix.lower() not in SUPPORTED:
        return None, f"{path.name}: YasForma does not convert {path.suffix or 'this'} files"
    if st.st_size > MAX_BYTES:
        return None, f"{path.name} is larger than {MAX_BYTES // (1024 * 1024)} MB"
    return path, ""


# ---- single-instance forwarding: a heartbeat file + an inbox of one-path files in the user's data dir ------------
# shortcut: two launches within the same ~0.5 s can both start; upgrade to a socket/named mutex if that matters.
def _inbox(d: Path) -> Path:
    box = d / "inbox"
    box.mkdir(parents=True, exist_ok=True, mode=0o700)
    return box


def heartbeat(d: Path) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / "instance.alive").touch()


def instance_running(d: Path) -> bool:
    try:
        return time.time() - (d / "instance.alive").stat().st_mtime < STALE_SECONDS
    except OSError:
        return False


def forward(paths: Iterable[str], d: Path) -> bool:
    """Hand paths to the running instance. False means nobody is running: open them here."""
    if not instance_running(d):
        return False
    box = _inbox(d)
    for raw in paths:
        tmp = box / f".{uuid.uuid4().hex}.tmp"
        tmp.write_text(raw, encoding="utf-8")
        os.replace(tmp, box / f"{uuid.uuid4().hex}.path")
    return True


def drain(d: Path, limit: int = 50) -> list[str]:
    """Pop forwarded raw paths (still unvalidated). Old, oversized or unreadable entries are discarded."""
    out: list[str] = []
    box = d / "inbox"
    if not box.is_dir():
        return out
    for entry in sorted(box.glob("*.path"))[:limit]:
        try:
            if time.time() - entry.stat().st_mtime < INBOX_MAX_AGE and entry.stat().st_size <= 4096 * 4:
                out.append(entry.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            pass
        finally:
            entry.unlink(missing_ok=True)
    return out


# ---- per-OS registration data, generated from FILE_TYPES (scripts/gen_openwith.py writes the committed files) -----
def mime_types() -> list[str]:
    return sorted({mime for mime, _ in FILE_TYPES.values()})


def plist_document_types() -> list[dict]:
    """macOS CFBundleDocumentTypes: Viewer role + Alternate rank = listed under 'Open With' without stealing defaults."""
    return [{
        "CFBundleTypeName": "Document YasForma can convert",
        "CFBundleTypeRole": "Viewer",
        "LSHandlerRank": "Alternate",
        "CFBundleTypeExtensions": sorted(e.lstrip(".") for e in FILE_TYPES),
        "LSItemContentTypes": sorted({uti for _, uti in FILE_TYPES.values() if uti}),
    }]


def inno_registry() -> str:
    """Inno Setup [Registry] lines: per-user ProgID + OpenWithProgids per extension (adds to 'Open with', changes no default)."""
    base = "Software\\Classes\\YasForma.Document"
    rows = [
        ("Software\\Classes\\Applications\\YasForma.exe\\shell\\open\\command", "", f'""{{app}}\\YasForma.exe"" ""%1""'),
        (base, "", "YasForma document"),
        (base + "\\DefaultIcon", "", f"{{app}}\\YasForma.exe,0"),
        (base + "\\shell\\open\\command", "", f'""{{app}}\\YasForma.exe"" ""%1""'),
    ]
    out = ["; GENERATED by scripts/gen_openwith.py from yasforma.openwith.FILE_TYPES. Do not edit."]
    for key, name, data in rows:
        out.append(f'Root: HKCU; Subkey: "{key}"; ValueType: string; ValueName: "{name}"; ValueData: "{data}"; Flags: uninsdeletekey; Tasks: openwith')
    for ext in sorted(FILE_TYPES):
        out.append(f'Root: HKCU; Subkey: "Software\\Classes\\{ext}\\OpenWithProgids"; ValueType: string; '
                   f'ValueName: "YasForma.Document"; ValueData: ""; Flags: uninsdeletevalue; Tasks: openwith')
    return "\n".join(out) + "\n"


def desktop_entry(exec_path: str = "YasForma", try_exec: str = "") -> str:
    lines = ["[Desktop Entry]", "Type=Application", "Name=YasForma", "Comment=Convert documents to Markdown locally",
             f"Exec={exec_path} %F", *([f"TryExec={try_exec}"] if try_exec else []), "Icon=yasforma",
             "Categories=Office;Utility;", "Terminal=false", "MimeType=" + ";".join(mime_types()) + ";"]
    return "\n".join(lines) + "\n"
