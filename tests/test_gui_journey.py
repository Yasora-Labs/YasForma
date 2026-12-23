"""Drives the real Tk Studio window (needs a display; skipped only when Tk cannot open one)."""
import os as _os; _os.environ["YASFORMA_DISABLE_UPDATE_CHECK"] = "1"  # no real network in tests
import os, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).parent))
import tkinter as tk  # noqa: E402

try:
    ROOT = tk.Tk()  # one Tk root per process: re-creating roots crashes Tk on macOS
    DISPLAY = True
except tk.TclError:
    ROOT = None
    DISPLAY = False


@unittest.skipUnless(DISPLAY, "no display available for Tk")
class GuiJourneyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home), "APPDATA": str(self.home / "AppData"), "XDG_CONFIG_HOME": str(self.home / ".config")}
        self.patches = [patch.dict(os.environ, env), patch.object(Path, "home", return_value=self.home),
                        patch("tkinter.messagebox.showinfo"), patch("tkinter.messagebox.showerror"), patch("tkinter.messagebox.showwarning")]
        for p in self.patches:
            p.start()
        from yasforma import app
        self.app = app
        self.root = ROOT
        self.studio = app.Studio(self.root)
        self.data = Path(self.tmp.name) / "data" / "Ünï 文書"
        (self.data / "sub").mkdir(parents=True)
        from fixtures import make
        make(Path(self.tmp.name) / "fx")
        fx = Path(self.tmp.name) / "fx"
        (self.data / "größe.docx").write_bytes((fx / "sample.docx").read_bytes())
        (self.data / "sub" / "tabelle.xlsx").write_bytes((fx / "sample.xlsx").read_bytes())
        (self.data / "bad.docx").write_bytes((fx / "malformed.docx").read_bytes())
        self.out = Path(self.tmp.name) / "out"
        self.studio.output.set(str(self.out))

    def tearDown(self):
        for child in self.root.winfo_children():
            child.destroy()
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def run_queue(self, timeout=60):
        self.studio._start()
        end = time.time() + timeout
        while self.studio.busy and time.time() < end:
            self.root.update()
            time.sleep(0.02)
        for _ in range(20):
            self.root.update()
        self.assertFalse(self.studio.busy)

    def policy(self, label):
        self.studio.collision_policy.set(label)

    def test_batch_recursive_unicode_error_collision_settings(self):
        self.studio.add_sources([self.data])
        self.policy(self.app.POLICY_LABELS["skip"])
        self.run_queue()
        base = self.out / "Ünï 文書"
        self.assertTrue((base / "größe.docx.md").is_file())
        self.assertTrue((base / "sub" / "tabelle.xlsx.md").is_file())
        self.assertFalse((base / "bad.docx.md").exists())  # malformed input reported, not converted
        iid = next(iter(self.studio.row_status))
        self.assertEqual(self.studio.row_status[iid], "Failed")
        self.studio._retry_failed()  # retry keeps failing; no crash
        # collision: skip leaves output untouched
        marker = base / "größe.docx.md"
        marker.write_text("EDITED", encoding="utf-8")
        self.run_queue()
        self.assertEqual(marker.read_text(encoding="utf-8"), "EDITED")
        # collision: suffix keeps original and adds -2
        self.policy(self.app.POLICY_LABELS["suffix"])
        self.run_queue()
        self.assertEqual(marker.read_text(encoding="utf-8"), "EDITED")
        self.assertTrue((base / "größe.docx-2.md").is_file())
        # collision: overwrite replaces
        self.policy(self.app.POLICY_LABELS["overwrite"])
        self.run_queue()
        self.assertNotEqual(marker.read_text(encoding="utf-8"), "EDITED")
        # settings persisted for next launch
        from yasforma.settings import load_settings
        cfg = load_settings()
        self.assertEqual(cfg["output_dir"], str(self.out))
        self.assertEqual(cfg["collision_policy"], "overwrite")

    def test_cancel_stops_queue(self):
        many = Path(self.tmp.name) / "many"
        many.mkdir()
        for i in range(60):
            (many / f"f{i}.txt").write_text("x" * 10, encoding="utf-8")
        self.studio.add_sources([many])
        self.studio._start()
        self.studio.cancel.set()
        end = time.time() + 30
        while self.studio.busy and time.time() < end:
            self.root.update()
            time.sleep(0.01)
        for _ in range(20):
            self.root.update()
        produced = len(list(self.out.rglob("*.md"))) if self.out.exists() else 0
        self.assertLess(produced, 60)


if __name__ == "__main__":
    unittest.main()
