"""Open-with intake + generated registrations + local rating (no network, no real browser)."""
import os, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))
os.environ["YASFORMA_DISABLE_UPDATE_CHECK"] = "1"
from yasforma import openwith, rating, settings, updater  # noqa: E402
from yasforma.paths import SUPPORTED  # noqa: E402


class FileTypes(unittest.TestCase):
    def test_every_converted_format_is_registered(self):
        self.assertEqual(set(openwith.FILE_TYPES), SUPPORTED)
        exts = openwith.plist_document_types()[0]["CFBundleTypeExtensions"]
        self.assertEqual({"." + e for e in exts}, SUPPORTED)
        for ext in SUPPORTED:
            self.assertIn(f"Classes\\{ext}\\OpenWithProgids", openwith.inno_registry())
        for mime, _ in openwith.FILE_TYPES.values():
            self.assertIn(mime, openwith.desktop_entry())

    def test_committed_registration_files_match_generator(self):
        iss = (ROOT_DIR / "packaging/windows/openwith.iss").read_bytes().decode("utf-8").replace("\r\n", "\n")
        self.assertEqual(iss, openwith.inno_registry())
        self.assertEqual((ROOT_DIR / "packaging/linux/YasForma.desktop").read_text(encoding="utf-8"), openwith.desktop_entry())
        self.assertIn('#include "openwith.iss"', (ROOT_DIR / "packaging/windows/YasForma.iss").read_text(encoding="utf-8"))

    def test_desktop_entry_takes_file_arguments(self):
        self.assertIn("Exec=YasForma %F", openwith.desktop_entry())


class AcceptPath(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.d = Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()

    def test_good_file_is_absolute_and_normalised(self):
        (self.d / "sub").mkdir(); f = self.d / "a.docx"; f.write_bytes(b"x")
        got, why = openwith.accept_path(str(self.d / "sub" / ".." / "a.docx"))
        self.assertEqual((got, why), (Path(os.path.abspath(f)), ""))
        self.assertNotIn("..", got.parts)

    def test_rejections(self):
        (self.d / "run.exe").write_bytes(b"MZ"); (self.d / "big.txt").write_bytes(b"x"); real = self.d / "real.txt"; real.write_bytes(b"x")
        cases = ["", "   ", "a\0b.txt", "https://evil.example/x.txt", "file:///etc/passwd", str(self.d / "missing.txt"),
                 str(self.d / "run.exe"), "x" * 5000]
        if hasattr(os, "symlink"):
            os.symlink(real, self.d / "link.txt"); cases.append(str(self.d / "link.txt"))
        for raw in cases:
            with self.subTest(raw=raw[:40]):
                self.assertIsNone(openwith.accept_path(raw)[0])
        with patch.object(openwith, "MAX_BYTES", 0):
            self.assertIsNone(openwith.accept_path(str(self.d / "big.txt"))[0])

    def test_folder_allowed_for_convert_folder_verb(self):
        self.assertEqual(openwith.accept_path(str(self.d))[0], Path(os.path.abspath(self.d)))

    def test_unicode_name(self):
        f = self.d / "größe 文書.pdf"; f.write_bytes(b"%PDF-")
        self.assertEqual(openwith.accept_path(str(f))[0].name, "größe 文書.pdf")

    def test_opening_never_executes_or_modifies(self):
        f = self.d / "n.txt"; f.write_bytes(b"x"); before = f.stat().st_mtime_ns
        with patch("subprocess.Popen") as popen, patch("os.system") as system:
            openwith.accept_path(str(f))
        popen.assert_not_called(); system.assert_not_called()
        self.assertEqual(f.stat().st_mtime_ns, before)


class Forwarding(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.d = Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()

    def test_no_running_instance_means_open_here(self):
        self.assertFalse(openwith.forward(["/a.txt"], self.d))

    def test_forward_then_drain_roundtrip(self):
        openwith.heartbeat(self.d)
        self.assertTrue(openwith.forward(["/a/ü.txt", "/b.pdf"], self.d))
        self.assertEqual(sorted(openwith.drain(self.d)), ["/a/ü.txt", "/b.pdf"])
        self.assertEqual(openwith.drain(self.d), [])

    def test_stale_heartbeat_not_trusted_and_old_inbox_dropped(self):
        openwith.heartbeat(self.d)
        old = time.time() - 60
        os.utime(self.d / "instance.alive", (old, old))
        self.assertFalse(openwith.forward(["/a.txt"], self.d))
        openwith.heartbeat(self.d); openwith.forward(["/a.txt"], self.d)
        for f in (self.d / "inbox").glob("*.path"):
            os.utime(f, (old, old))
        self.assertEqual(openwith.drain(self.d), [])


class Rating(unittest.TestCase):
    def test_review_url_is_prefilled_issue_with_rating_in_title(self):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(rating.review_url(4, "0.4.0", "Linux"))
        self.assertEqual((u.scheme, u.netloc, u.path), ("https", "github.com", f"/{updater.REPO}/issues/new"))
        q = parse_qs(u.query)
        self.assertIn("4/5", q["title"][0]); self.assertIn("Linux", q["body"][0])

    def test_discussions_url_when_enabled(self):
        with patch.object(rating, "DISCUSSIONS_ENABLED", True):
            self.assertIn("/discussions/new", rating.review_url(5))

    def test_stars_validated(self):
        for bad in (0, 6, -1):
            with self.assertRaises(ValueError): rating.review_url(bad)

    def test_prompt_once_per_version_and_never(self):
        self.assertTrue(rating.should_prompt({}, "1"))
        self.assertFalse(rating.should_prompt({"rating_prompted": "1"}, "1"))
        self.assertTrue(rating.should_prompt({"rating_prompted": "1"}, "2"))
        self.assertFalse(rating.should_prompt({"rating_never": True}, "2"))

    def test_rtl_detection(self):
        self.assertTrue(rating.is_rtl("fa_IR.UTF-8")); self.assertTrue(rating.is_rtl("ar"))
        self.assertFalse(rating.is_rtl("en_US.UTF-8"))

    def test_settings_roundtrip_and_hostile_values(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.json"
            settings.save_settings({"rating": 4, "rating_prompted": "0.4.0", "rating_never": True}, p)
            got = settings.load_settings(p)
            self.assertEqual((got["rating"], got["rating_prompted"], got["rating_never"]), (4, "0.4.0", True))
            settings.save_settings({"rating": 99, "rating_never": "yes", "rating_prompted": 5}, p)
            got = settings.load_settings(p)
            self.assertEqual((got["rating"], got["rating_never"], got["rating_prompted"]), (0, False, ""))
        self.assertNotIn("token", str(settings.default_settings()).lower())


class UpdaterAssets(unittest.TestCase):
    A = {n: "u" for n in ("YasForma-Windows-x64-Setup.exe", "YasForma-Windows-x64-portable.zip", "YasForma-Linux-amd64.deb",
                          "YasForma-Linux-x86_64.AppImage", "YasForma-macOS-arm64.dmg", "YasForma-macOS-x86_64.dmg")}

    def pick(self, plat, frozen=False, exe="/x/YasForma.exe", env=None, machine="arm64", exists=False):
        with patch.object(sys, "platform", plat), patch.object(sys, "frozen", frozen, create=True), patch.object(sys, "executable", exe), \
                patch.dict(os.environ, env or {}, clear=False), patch("platform.machine", return_value=machine), \
                patch.object(Path, "exists", return_value=exists):
            os.environ.pop("APPIMAGE", None) if not env else None
            return updater.platform_asset_name(self.A)

    def test_per_os_selection(self):
        self.assertEqual(self.pick("darwin"), "YasForma-macOS-arm64.dmg")
        self.assertEqual(self.pick("darwin", machine="x86_64"), "YasForma-macOS-x86_64.dmg")
        self.assertEqual(self.pick("win32", frozen=False), "YasForma-Windows-x64-Setup.exe")
        self.assertEqual(self.pick("win32", frozen=True, exists=True), "YasForma-Windows-x64-Setup.exe")
        self.assertEqual(self.pick("win32", frozen=True, exists=False), "YasForma-Windows-x64-portable.zip")
        self.assertEqual(self.pick("linux"), "YasForma-Linux-amd64.deb")
        self.assertEqual(self.pick("linux", env={"APPIMAGE": "/a.AppImage"}), "YasForma-Linux-x86_64.AppImage")

    def test_portable_assets_are_not_run(self):
        with patch("subprocess.Popen") as popen, patch.object(sys, "platform", "linux"):
            updater.open_installer(Path("/t/YasForma-Linux-x86_64.AppImage"))
        self.assertEqual(popen.call_args[0][0], ["xdg-open", "/t"])


try:
    import tkinter as tk
    ROOT = tk.Tk(); ROOT.withdraw()
except Exception:  # noqa: BLE001 - no display
    ROOT = None


@unittest.skipUnless(ROOT, "no display available for Tk")
class Gui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):  # one Studio for the class: extra Studios on the shared root leave live timers behind
        cls.tmp = tempfile.TemporaryDirectory(); cls.home = Path(cls.tmp.name)
        env = {"HOME": str(cls.home), "USERPROFILE": str(cls.home), "APPDATA": str(cls.home / "AppData"), "XDG_CONFIG_HOME": str(cls.home / ".config")}
        cls.patches = [patch.dict(os.environ, env), patch.object(Path, "home", return_value=cls.home)]
        for p in cls.patches: p.start()
        from yasforma import app
        cls.studio = app.Studio(ROOT)

    @classmethod
    def tearDownClass(cls):
        for p in reversed(cls.patches): p.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.studio.settings.update(rating=0, rating_prompted="", rating_never=False)

    def tearDown(self):
        for w in ROOT.winfo_children():
            if isinstance(w, tk.Toplevel): w.destroy()

    def test_open_paths_queues_valid_and_reports_invalid(self):
        good = self.home / "r.docx"; good.write_bytes(b"x"); bad = self.home / "r.exe"; bad.write_bytes(b"x")
        self.studio.open_paths([str(good), str(bad)])
        names = [p.name for p in self.studio.sources]
        self.assertIn("r.docx", names); self.assertNotIn("r.exe", names)
        self.assertIn("does not convert", self.studio.status.get())

    def test_forwarded_inbox_is_opened_by_running_instance(self):
        good = self.home / "f.txt"; good.write_bytes(b"x")
        openwith.heartbeat(self.studio.data_dir)
        self.assertTrue(openwith.forward([str(good)], self.studio.data_dir))
        self.studio._poll_inbox()
        self.assertIn("f.txt", [p.name for p in self.studio.sources])

    def test_rating_dialog_saves_locally_and_opens_only_github_urls(self):
        from yasforma.rating_ui import RatingDialog
        dlg = RatingDialog(self.studio)
        with patch("webbrowser.open") as opened:
            dlg.choose(4)
            self.assertEqual(self.studio.settings["rating"], 4)
            self.assertEqual(settings.load_settings()["rating"], 4)  # persisted to the local settings file
            dlg.star_page(); dlg.review_page()
        urls = [c.args[0] for c in opened.call_args_list]
        self.assertEqual(urls[0], rating.REPO_URL)
        self.assertTrue(urls[1].startswith(f"https://github.com/{updater.REPO}/issues/new?title="))
        self.assertIn("4 of 5", dlg.caption.get())

    def test_keyboard_rating_and_dont_ask_again(self):
        from yasforma.rating_ui import RatingDialog
        dlg = RatingDialog(self.studio, prompt=True)
        class E: char = "5"; keysym = "5"
        dlg._key(E)
        self.assertEqual(self.studio.settings["rating"], 5)
        dlg.never()
        self.assertFalse(rating.should_prompt(self.studio.settings))

    def test_rtl_dialog_orders_stars_right_to_left(self):
        from yasforma.rating_ui import RatingDialog
        with patch.object(rating, "is_rtl", return_value=True):
            dlg = RatingDialog(self.studio)
        self.assertEqual(dlg.side, "right")
        self.assertEqual(dlg.buttons[0].pack_info()["side"], "right")

    def test_prompt_after_finished_batch_only_once_per_version(self):
        shown = []
        with patch("yasforma.app.RatingDialog", side_effect=lambda *a, **k: shown.append(k)), patch.object(self.studio.root, "after", side_effect=lambda ms, fn=None, *a: fn() if ms == 800 else None):
            for _ in range(2):
                self.studio.events.put(("finished", (1, 0, 0, False, "")))
                self.studio._drain_events()
        self.assertEqual(len(shown), 1)


if __name__ == "__main__":
    unittest.main()
