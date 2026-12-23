"""In-app updater with the HTTP layer mocked (no real network)."""
import hashlib, io, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from yasforma import updater as u  # noqa: E402


class Resp(io.BytesIO):
    def __init__(self, body: bytes, headers=None):
        super().__init__(body); self.headers = headers or {}
    def __enter__(self): return self
    def __exit__(self, *a): self.close()


def release(tag, prerelease=False, draft=False, assets=()):
    return {"tag_name": tag, "prerelease": prerelease, "draft": draft, "body": "notes " + tag,
            "assets": [{"name": n, "url": f"https://api.github.com/repos/{u.REPO}/releases/assets/{i}",
                        "browser_download_url": f"https://github.com/{u.REPO}/releases/download/{tag}/{n}"} for i, n in enumerate(assets)]}


def opener_for(payload=None, error=None, seen=None):
    def op(req, timeout):
        if seen is not None: seen.append(req)
        if error: raise error
        return Resp(json.dumps(payload).encode())
    return op


class Versions(unittest.TestCase):
    def test_compare(self):
        self.assertTrue(u.is_newer("0.5.0", "0.4.0-alpha"))
        self.assertTrue(u.is_newer("v0.4.0", "0.4.0-alpha"))  # release beats its prerelease
        self.assertTrue(u.is_newer("0.4.0-beta.2", "0.4.0-beta.1"))
        self.assertFalse(u.is_newer("0.4.0-alpha", "0.4.0-alpha"))
        self.assertFalse(u.is_newer("0.3.9", "0.4.0"))
        self.assertTrue(u.is_newer("0.10.0", "0.9.0"))
        self.assertFalse(u.is_newer("garbage", "0.4.0"))


class Check(unittest.TestCase):
    def test_available_and_generic_user_agent_no_token(self):
        seen = []
        r = u.check_latest(opener=opener_for(release("v0.5.0", assets=["a.dmg"]), seen=seen), installed="0.4.0-alpha")
        self.assertEqual((r.status, r.version), ("available", "0.5.0"))
        self.assertEqual(seen[0].get_header("User-agent"), u.USER_AGENT)
        self.assertIsNone(seen[0].get_header("Authorization"))
        self.assertNotIn(os.getlogin() if hasattr(os, "getlogin") else "-", u.USER_AGENT)

    def test_current(self):
        self.assertEqual(u.check_latest(opener=opener_for(release("v0.4.0-alpha")), installed="0.4.0-alpha").status, "current")

    def test_private_repo_message_and_bad_token(self):
        err = HTTPError("u", 404, "nf", {}, None)
        r = u.check_latest(opener=opener_for(error=err))  # repo probe also 404s
        self.assertEqual(r.status, "private")
        self.assertEqual(r.message, "Updates unavailable: repository is private, add an access token in Settings")
        self.assertEqual(u.check_latest(token="t", opener=opener_for(error=err)).status, "bad_token")

    def test_public_repo_without_releases_is_not_private(self):
        def op(req, timeout):
            if req.full_url.endswith("/releases/latest"):
                raise HTTPError(req.full_url, 404, "nf", {}, None)
            return Resp(b"{}")
        self.assertEqual(u.check_latest(opener=op).status, "current")

    def test_offline_and_rate_limit_are_silent(self):
        self.assertEqual(u.check_latest(opener=opener_for(error=URLError("offline"))).status, "offline")
        limited = HTTPError("u", 403, "rl", {"X-RateLimit-Remaining": "0"}, None)
        self.assertEqual(u.check_latest(opener=opener_for(error=limited)).status, "offline")

    def test_beta_toggle_and_drafts(self):
        payload = [release("v0.6.0-beta.1", prerelease=True), release("v0.7.0", draft=True), release("v0.5.0")]
        stable = u.check_latest(beta=False, opener=opener_for(release("v0.5.0")), installed="0.4.0")
        self.assertEqual(stable.version, "0.5.0")
        self.assertEqual(u.check_latest(beta=True, opener=opener_for(payload), installed="0.4.0").version, "0.6.0-beta.1")
        self.assertEqual(u.check_latest(beta=False, opener=opener_for(release("v9.0.0", prerelease=True)), installed="0.4.0").status, "current")

    def test_token_only_sent_when_supplied_and_uses_api_asset_url(self):
        seen = []
        r = u.check_latest(token="ghp_x", opener=opener_for(release("v0.5.0", assets=["a.dmg"]), seen=seen), installed="0.4.0")
        self.assertEqual(seen[0].get_header("Authorization"), "Bearer ghp_x")
        self.assertTrue(r.assets["a.dmg"].startswith("https://api.github.com/repos/"))

    def test_rate_limit_24h(self):
        self.assertTrue(u.should_check({"update_auto_check": True, "update_last_check": 0}, now=100000))
        self.assertFalse(u.should_check({"update_auto_check": True, "update_last_check": 100000 - 3600}, now=100000))
        self.assertTrue(u.should_check({"update_auto_check": True, "update_last_check": 100000 - 86401}, now=100000))
        self.assertFalse(u.should_check({"update_auto_check": False, "update_last_check": 0}, now=100000))

    def test_skip_version_only_for_auto(self):
        r = u.CheckResult("available", "0.5.0")
        self.assertFalse(u.worth_proposing(r, {"update_skipped": "0.5.0"}, manual=False))
        self.assertTrue(u.worth_proposing(r, {"update_skipped": "0.5.0"}, manual=True))


class Integrity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.d = Path(self.tmp.name)
        self.name = {"darwin": "YasForma-macOS-arm64.dmg"}.get(sys.platform, "YasForma-Linux-amd64.deb")
        self.patcher = patch("yasforma.updater.platform_asset_name", return_value=self.name); self.patcher.start()
    def tearDown(self):
        self.patcher.stop(); self.tmp.cleanup()

    def result(self):
        base = f"https://github.com/{u.REPO}/releases/download/v0.5.0/"
        return u.CheckResult("available", "0.5.0", assets={self.name: base + self.name, "SHA256SUMS": base + "SHA256SUMS"})

    def opener(self, payload: bytes, sums_hash: str):
        def op(req, timeout):
            return Resp(f"{sums_hash}  {self.name}\n".encode() if req.full_url.endswith("SHA256SUMS") else payload, {"Content-Length": str(len(payload))})
        return op

    def test_good_hash_installs_file(self):
        data = b"installer-bytes"
        p = u.fetch_verified(self.result(), self.d, opener=self.opener(data, hashlib.sha256(data).hexdigest()))
        self.assertEqual(p.read_bytes(), data)

    def test_mismatch_refused_and_deleted(self):
        with self.assertRaises(u.UpdateError):
            u.fetch_verified(self.result(), self.d, opener=self.opener(b"tampered", hashlib.sha256(b"original").hexdigest()))
        self.assertFalse((self.d / self.name).exists())

    def test_missing_sums_refused(self):
        r = self.result(); del r.assets["SHA256SUMS"]
        with self.assertRaises(u.UpdateError):
            u.fetch_verified(r, self.d, opener=self.opener(b"x", "0" * 64))

    def test_foreign_and_insecure_urls_refused(self):
        for bad in ("http://github.com/%s/releases/download/v1/a" % u.REPO, "https://evil.example/a",
                    "https://github.com/other/repo/releases/download/v1/a", "https://github.com/%s/archive/x.zip" % u.REPO):
            with self.assertRaises(u.UpdateError):
                u.download(bad, self.d / "a", opener=lambda *a: self.fail("must not fetch"))

    def test_parse_sums(self):
        h = "a" * 64
        self.assertEqual(u.parse_sums(f"{h}  dist/x.dmg\n{h.upper()} *y.deb\nbad line"), {"x.dmg": h, "y.deb": h})

    def test_token_not_forwarded_to_other_host(self):
        h = u._StripAuthOnRedirect()
        req = u.Request(f"https://api.github.com/repos/{u.REPO}/releases/assets/1", headers={"Authorization": "Bearer t"})
        new = h.redirect_request(req, None, 302, "Found", {}, "https://objects.githubusercontent.com/x")
        self.assertIsNone(new.get_header("Authorization"))
        with self.assertRaises(u.UpdateError):
            h.redirect_request(req, None, 302, "Found", {}, "http://objects.githubusercontent.com/x")


class DataSafety(unittest.TestCase):
    def test_backup_keeps_data_and_rollback_restores(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "YasForma"; d.mkdir()
            (d / "settings.json").write_text('{"output_dir": "/keep/me"}')
            backup = u.backup_data("0.5.0", d)
            self.assertEqual((d / "settings.json").read_text(), '{"output_dir": "/keep/me"}')  # untouched by backup
            self.assertEqual((backup / "settings.json").read_text(), '{"output_dir": "/keep/me"}')
            (d / "settings.json").write_text("corrupted by new version")
            self.assertTrue(u.rollback_data(d))
            self.assertEqual((d / "settings.json").read_text(), '{"output_dir": "/keep/me"}')
            self.assertFalse(backup.exists())

    def test_backup_excludes_token_and_rollback_keeps_current_token_state(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "YasForma"; d.mkdir()
            (d / "settings.json").write_text("{}"); (d / "update-token").write_text("secret")
            backup = u.backup_data("0.5.0", d)
            self.assertFalse((backup / "update-token").exists())
            (d / "update-token").unlink()  # user removed the token after the backup
            self.assertTrue(u.rollback_data(d))
            self.assertFalse((d / "update-token").exists())
            (d / "update-token").write_text("kept"); backup = u.backup_data("0.5.0", d); (d / "update-token").unlink()
            (d / "update-token").write_text("current"); (d / "update-token").chmod(0o644)
            with patch("yasforma.updater.data_dir", return_value=d):
                self.assertTrue(u.rollback_data(d))
                if os.name != "nt":
                    self.assertEqual((d / "update-token").stat().st_mode & 0o777, 0o600)
                self.assertEqual((d / "update-token").read_text(), "current")

    def test_boot_state_flow(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "YasForma"; d.mkdir()
            u.backup_data("9.9.9", d)
            self.assertEqual(u.boot_state("0.4.0-alpha", d), "none")  # old build still running: keep backup
            self.assertEqual(u.boot_state("9.9.9", d), "updated")
            self.assertEqual(u.boot_state("9.9.9", d), "rollback_offer")  # previous start never confirmed
            u.mark_started_ok(d)
            self.assertEqual(u.boot_state("9.9.9", d), "none")
            self.assertFalse(d.with_name("YasForma.pre-update").exists())

    def test_token_file_is_0600(self):
        with tempfile.TemporaryDirectory() as t, patch("yasforma.updater.data_dir", return_value=Path(t)), \
                patch.dict(sys.modules, {"keyring": None}):
            u.set_token(" tok ")
            self.assertEqual(u.get_token(), "tok")
            if os.name != "nt":
                self.assertEqual((Path(t) / "update-token").stat().st_mode & 0o777, 0o600)
            u.clear_token()
            self.assertIsNone(u.get_token())


if __name__ == "__main__":
    unittest.main()


class SettingsAndUi(unittest.TestCase):
    def test_settings_roundtrip_and_validation(self):
        from yasforma.settings import _normalize
        cfg = _normalize({"update_auto_check": False, "update_beta": True, "update_skipped": "0.5.0", "update_last_check": 5})
        self.assertEqual((cfg["update_auto_check"], cfg["update_beta"], cfg["update_skipped"], cfg["update_last_check"]), (False, True, "0.5.0", 5.0))
        bad = _normalize({"update_auto_check": "no", "update_skipped": 7, "update_last_check": -1})
        self.assertEqual((bad["update_auto_check"], bad["update_skipped"], bad["update_last_check"]), (True, "", 0))

    def test_prompt_skip_persists_and_make_no_network(self):
        os.environ["YASFORMA_DISABLE_UPDATE_CHECK"] = "1"
        import tkinter as tk
        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("no display")
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, {"HOME": t}), patch.object(Path, "home", return_value=Path(t)):
            from yasforma import app
            from yasforma.update_ui import UpdatePrompt
            studio = app.Studio(root)
            prompt = UpdatePrompt(studio, u.CheckResult("available", "0.5.0", "- fixes"), None)
            root.update()
            prompt.skip.invoke()
            self.assertEqual(studio.settings["update_skipped"], "0.5.0")
            self.assertEqual(app.load_settings()["update_skipped"], "0.5.0")
            self.assertFalse(prompt.winfo_exists())
        root.destroy()
