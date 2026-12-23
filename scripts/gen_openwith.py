"""Regenerate the committed 'Open with' registration files from yasforma.openwith.FILE_TYPES (tests fail on drift)."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from yasforma import openwith  # noqa: E402

(root / "packaging/windows/openwith.iss").write_text(openwith.inno_registry(), encoding="utf-8", newline="\r\n")
(root / "packaging/linux/YasForma.desktop").write_text(openwith.desktop_entry(), encoding="utf-8", newline="\n")
print("written")
