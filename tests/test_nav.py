"""Nav bar switches by width: floating top bar on wide screens, bottom bar on small ones (desktop and Android)."""
import re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from yasforma.app import NAV_BREAKPOINT, nav_placement  # noqa: E402


class NavSwitching(unittest.TestCase):
    def test_desktop_breakpoint(self):
        self.assertEqual(nav_placement(NAV_BREAKPOINT - 1), "bottom")
        self.assertEqual(nav_placement(NAV_BREAKPOINT), "top")
        self.assertEqual(nav_placement(1200), "top")

    def test_android_breakpoint_and_logical_layout(self):
        d = ROOT / "android/app/src/main/java/org/yasoralabs/yasforma"
        nav = (d / "NavLayout.java").read_text()
        dp = int(re.search(r"BREAKPOINT_DP = (\d+)", nav).group(1))
        self.assertIn("return widthDp < BREAKPOINT_DP", nav)
        src = (d / "MainActivity.java").read_text()
        self.assertGreater(dp, 0)
        self.assertNotRegex(src, r"\.(left|right)Margin\b")  # start/end margins only, so mirroring is automatic
        self.assertIn('supportsRtl="true"', (ROOT / "android/app/src/main/AndroidManifest.xml").read_text())

    def test_no_text_direction_in_ui_strings(self):
        for f in ("src/yasforma/app.py", "android/app/src/main/java/org/yasoralabs/yasforma/MainActivity.java"):
            strings = " ".join(re.findall(r'"([^"\n]*)"', (ROOT / f).read_text()))
            self.assertNotRegex(strings, r"(?i)\brtl\b|\bltr\b|right-to-left|left-to-right|direction")


if __name__ == "__main__":
    unittest.main()
