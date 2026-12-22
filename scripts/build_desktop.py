"""Build on the TARGET OS; PyInstaller does not cross-compile."""
from __future__ import annotations
import os
import sys
from pathlib import Path
import PyInstaller.__main__

root = Path(__file__).resolve().parents[1]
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
