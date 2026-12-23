"""MarkItDown-powered local file converter (not a reimplementation of Microsoft code)."""
from __future__ import annotations
import io
import os
from pathlib import Path
from typing import Callable
import uuid
import zipfile


VALID_COLLISION_POLICIES = {"skip", "suffix", "overwrite"}


def resolve_destination(destination: Path, policy: str = "skip") -> Path | None:
    """Resolve output path according to collision policy ('skip', 'suffix', 'overwrite')."""
    if policy not in VALID_COLLISION_POLICIES:
        raise ValueError(f"Invalid collision policy: {policy}")
    if not destination.exists() or policy == "overwrite":
        return destination
    if policy == "skip":
        return None
    index = 2
    while True:
        candidate = destination.with_name(f"{destination.stem}-{index}{destination.suffix}")
        if not candidate.exists():
            return candidate
        index += 1


_ZIP_EXT = {".docx", ".pptx", ".xlsx", ".epub", ".zip"}
_ZIP_MAGIC = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
MAX_ZIP_ENTRIES = 500
MAX_ZIP_TOTAL_BYTES = 100 * 1024 * 1024
MAX_ZIP_RATIO = 100.0
MAX_ZIP_DEPTH = 2


def _check_zip_limits(zf: zipfile.ZipFile, label: str, depth: int = 0) -> None:
    if depth > MAX_ZIP_DEPTH:
        raise ValueError(f"ZIP nesting depth limit exceeded in {label}")
    infos = zf.infolist()
    if len(infos) > MAX_ZIP_ENTRIES:
        raise ValueError(f"Too many archive entries in {label} ({len(infos)} > {MAX_ZIP_ENTRIES})")
    total_uncompressed = 0
    for info in infos:
        total_uncompressed += info.file_size
        if total_uncompressed > MAX_ZIP_TOTAL_BYTES:
            raise ValueError(f"Archive uncompressed size limit exceeded in {label}")
        if info.compress_size > 0 and (info.file_size / info.compress_size) > MAX_ZIP_RATIO and info.file_size > 1024 * 1024:
            raise ValueError(f"Suspicious compression ratio in {label}: {info.filename}")
        if info.filename.lower().endswith(".zip") and info.file_size <= MAX_ZIP_TOTAL_BYTES:
            if depth >= MAX_ZIP_DEPTH:
                raise ValueError(f"ZIP nesting depth limit exceeded in {label}")
            with zf.open(info, "r") as nested_fh:
                nested_bytes = nested_fh.read(MAX_ZIP_TOTAL_BYTES + 1)
            if len(nested_bytes) > MAX_ZIP_TOTAL_BYTES:
                raise ValueError(f"Nested archive size limit exceeded in {label}")
            try:
                with zipfile.ZipFile(io.BytesIO(nested_bytes), "r") as nested_zf:
                    _check_zip_limits(nested_zf, f"{label}:{info.filename}", depth + 1)
            except zipfile.BadZipFile:
                pass


def check_well_formed(source: Path) -> None:
    """Reject corrupt binary files and zip-bombs before invoking MarkItDown."""
    ext = source.suffix.lower()
    with source.open("rb") as handle:
        head = handle.read(1024)
    if ext in _ZIP_EXT:
        if not head.startswith(_ZIP_MAGIC):
            raise ValueError(f"Malformed {ext} file (not a valid ZIP container): {source.name}")
        try:
            with zipfile.ZipFile(source, "r") as zf:
                _check_zip_limits(zf, source.name)
        except zipfile.BadZipFile as exc:
            raise ValueError(f"Malformed {ext} file (corrupt ZIP archive): {source.name}") from exc
    if ext == ".pdf" and not head.startswith(b"%PDF-"):
        raise ValueError(f"Malformed PDF file (missing %PDF header): {source.name}")


def convert_one(
    source: Path,
    destination: Path,
    *,
    overwrite: bool = False,
    collision_policy: str | None = None,
    factory: Callable | None = None,
) -> str:
    """Convert one local file safely and atomically; return 'converted' or 'skipped'."""
    source, destination = Path(source), Path(destination)
    if not source.is_file() or source.is_symlink():
        raise ValueError(f"Not a regular local file: {source}")
    if source.resolve() == destination.resolve(strict=False):
        raise ValueError("Source and output must be different")
    check_well_formed(source)
    policy = collision_policy if collision_policy is not None else ("overwrite" if overwrite else "skip")
    target = resolve_destination(destination, policy)
    if target is None:
        return "skipped"
    if factory is None:
        from markitdown import MarkItDown
        factory = MarkItDown
    engine = factory()
    # convert_local avoids accepting remote URLs from the user-facing app.
    result = engine.convert_local(str(source))
    markdown = result.markdown
    if not isinstance(markdown, str):
        raise TypeError("The conversion engine returned no Markdown string")
    # Engines such as the ZIP converter echo the absolute source path; keep local paths out of the output.
    for local in {str(source), str(source.resolve())}:
        markdown = markdown.replace(local, source.name)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name("." + target.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with tmp.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(markdown)
            handle.flush()
            os.fsync(handle.fileno())
        if target.exists() and policy == "skip":
            return "skipped"
        if target.exists() and policy == "suffix":
            target = resolve_destination(destination, "suffix") or target
        os.replace(tmp, target)
        return "converted"
    finally:
        if tmp.exists():
            tmp.unlink()
