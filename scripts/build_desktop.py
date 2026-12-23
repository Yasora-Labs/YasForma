"""Build on the TARGET OS; PyInstaller does not cross-compile."""
from __future__ import annotations
import os
import plistlib
import subprocess
import sys
from pathlib import Path
import PyInstaller.__main__

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from yasforma import VERSION, openwith  # noqa: E402
short_version = VERSION.split("-", 1)[0]
icon = root / "src" / "yasforma" / "assets" / ("yasforma.ico" if sys.platform == "win32" else "yasforma.icns")
args = [
    str(root / "run_yasforma.py"), "--noconfirm", "--clean", "--onedir", "--windowed",
    "--name", "YasForma", "--paths", str(root / "src"),
    "--distpath", str(root / "dist"), "--workpath", str(root / "build"),
    "--specpath", str(root / "build"),
    "--add-data", str(root / "src/yasforma/assets") + os.pathsep + "yasforma/assets",
    "--collect-all", "markitdown", "--copy-metadata", "markitdown",
    "--collect-all", "magika", "--collect-all", "onnxruntime",
    "--collect-all", "pdfplumber", "--collect-all", "pdfminer", "--collect-all", "pandas",
    "--collect-all", "numpy", "--collect-all", "mammoth",
    "--collect-all", "pptx", "--collect-all", "openpyxl",
    "--collect-all", "azure.ai", "--collect-all", "azure.identity",
    "--exclude-module", "speech_recognition",
    "--collect-submodules", "win32com" if sys.platform == "win32" else "lxml",
]
if sys.platform in {"win32", "darwin"}:
    if not icon.is_file():
        raise SystemExit(f"Missing app icon {icon}")
    args += ["--icon", str(icon)]
if sys.platform == "darwin":
    args += ["--osx-bundle-identifier", "org.yasoralabs.yasforma"]
PyInstaller.__main__.run(args)
if sys.platform == "darwin":
    plist_path = root / "dist" / "YasForma.app" / "Contents" / "Info.plist"
    if plist_path.is_file():
        with plist_path.open("rb") as f:
            plist = plistlib.load(f)
        plist["CFBundleShortVersionString"] = short_version
        plist["CFBundleVersion"] = short_version
        plist["CFBundleDocumentTypes"] = openwith.plist_document_types()  # Finder 'Open With'
        with plist_path.open("wb") as f:
            plistlib.dump(plist, f)
        subprocess.run(
            ["codesign", "--force", "--deep", "--sign", "-", str(root / "dist" / "YasForma.app")],
            check=True,
        )
