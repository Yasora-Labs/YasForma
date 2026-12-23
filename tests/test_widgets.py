"""YasMemora-style widgets: pill buttons, rounded surfaces, RTL preview tagging."""
import os as _os; _os.environ["YASFORMA_DISABLE_UPDATE_CHECK"] = "1"  # no real network in tests
import sys, tkinter as tk, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from yasforma.widgets import PillButton, RoundBox, has_arabic, round_points  # noqa: E402

try:
    ROOT = tk.Tk(); ROOT.withdraw()
except tk.TclError:
    ROOT = None


class Pure(unittest.TestCase):
    def test_round_points_clamp_to_pill(self):
        pts = round_points(0, 0, 100, 40, 999)  # radius clamps to half the height
        self.assertEqual(min(pts[1::2]), 0)
        self.assertIn(20, pts[1::2])

    def test_rtl_detection(self):
        self.assertTrue(has_arabic("# عنوان سند"))
        self.assertTrue(has_arabic("שלום"))
        self.assertFalse(has_arabic("Hello — ünïcode ✓"))


@unittest.skipUnless(ROOT, "no display available for Tk")
class Gui(unittest.TestCase):
    def test_disabled_pill_does_not_invoke_and_reenables(self):
        hits = []
        b = PillButton(ROOT, "Go", command=lambda: hits.append(1))
        b.configure(state="disabled"); b.invoke()
        self.assertEqual(hits, [])
        b.configure(state="normal"); b.invoke()
        self.assertEqual(hits, [1])

    def test_preview_tags_only_rtl_lines(self):
        import tempfile, os
        from unittest.mock import patch
        from yasforma import app
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"HOME": d}), patch.object(Path, "home", return_value=Path(d)):
            studio = app.Studio(tk.Tk())
            md = Path(d) / "fa.md"; md.write_text("# English\n\nسلام دنیا\n", encoding="utf-8")
            studio._load_preview(md)
            self.assertEqual(studio.editor.tag_names("3.2").count("arabic"), 1)
            self.assertEqual(studio.editor.tag_names("1.2").count("arabic"), 0)
            studio.root.destroy()


if __name__ == "__main__":
    unittest.main()
