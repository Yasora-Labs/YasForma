"""Collect existing build outputs into release-assets/ with SHA256SUMS (does not publish anything).

Usage: python scripts/make_release_assets.py [asset ...]   (default: dist/release/*.dmg and the Android APK)
"""
from __future__ import annotations
import hashlib, shutil, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = root / "release-assets"
sources = [Path(a) for a in sys.argv[1:]] or [*sorted((root / "dist/release").glob("*")),
                                              *sorted((root / "android/app/build/outputs/apk").glob("*/*.apk"))]
out.mkdir(exist_ok=True)
lines = []
for src in sources:
    if not src.is_file():
        continue
    # The in-app updater picks "...macOS-arm64.dmg" / "...Windows-x64-Setup.exe" / "...Linux-amd64.deb" / any "*.apk".
    name = "YasForma-Android.apk" if src.suffix == ".apk" else src.name
    shutil.copy2(src, out / name)
    lines.append(f"{hashlib.sha256((out / name).read_bytes()).hexdigest()}  {name}")
(out / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines) or "no assets found", f"\n-> {out}")
