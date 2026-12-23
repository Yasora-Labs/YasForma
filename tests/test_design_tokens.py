"""WCAG AA contrast for the pinned Yasora Design System v0.4.0 palette (desktop and Android, Midnight dark)."""
import re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def lum(rgb):
    c = [v / 255 for v in rgb]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


class Contrast(unittest.TestCase):
    def test_desktop_dark(self):
        from yasforma import app as a
        for fg in (a.TEXT, a.SECONDARY, a.MUTED, a.ACCENT):
            for bg in (a.BG, a.SURFACE, a.RAISED):
                self.assertGreaterEqual(ratio(hexrgb(fg), hexrgb(bg)), 4.5, (fg, bg))
        self.assertGreaterEqual(ratio(hexrgb(a.ACCENT_TEXT), hexrgb(a.ACCENT)), 4.5)

    def test_lilac_accent_pinned_to_ds_v050(self):
        """DS v0.5.0 (commit 169a708): dark #bdb4ea on ink #1b1b1a, light #5b4bc4 on #ffffff; >=4.5:1 on both themes."""
        from yasforma import widgets as w
        self.assertEqual((w.ACCENT.lower(), w.ACCENT_LIGHT.lower(), w.ACCENT_TEXT.lower()), ("#bdb4ea", "#5b4bc4", "#1b1b1a"))
        self.assertGreaterEqual(ratio(hexrgb(w.ACCENT_LIGHT), (255, 255, 255)), 4.5)  # light: white ink on lilac, and lilac text on white
        for bg in (w.BG, w.SURFACE, w.RAISED, w.EDITOR_BG):
            self.assertGreaterEqual(ratio(hexrgb(w.ACCENT), hexrgb(bg)), 4.5, bg)

    def test_android_dark(self):
        src = (ROOT / "android/app/src/main/java/org/yasoralabs/yasforma/MainActivity.java").read_text()
        c = {k: tuple(map(int, v.split(","))) for k, v in re.findall(r"(COLOR_\w+) = Color\.rgb\(([\d, ]+)\)", src)}
        for fg in ("COLOR_TEXT", "COLOR_SECONDARY", "COLOR_MUTED", "COLOR_ACCENT"):
            for bg in ("COLOR_BG", "COLOR_SURFACE", "COLOR_PREVIEW"):
                self.assertGreaterEqual(ratio(c[fg], c[bg]), 4.5, (fg, bg))
        self.assertGreaterEqual(ratio(c["COLOR_PREVIEW"], c["COLOR_ACCENT"]), 4.5)
        self.assertEqual(c["COLOR_ACCENT"], (189, 180, 234))  # DS v0.5.0 lilac #bdb4ea
        self.assertGreaterEqual(ratio(c["COLOR_ACCENT_INK"], c["COLOR_ACCENT"]), 4.5)


if __name__ == "__main__":
    unittest.main()
