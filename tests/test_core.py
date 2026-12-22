from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from urllib.error import URLError
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from yasforma.paths import source_items
from yasforma.converter import convert_one, resolve_destination
from yasforma.ollama import list_models, summarize_markdown
from yasforma.settings import default_settings, load_settings, save_settings
from yasforma.updates import RELEASES, installed_engine_version, latest_versions


class FakeEngine:
    def convert_local(self, path):
        return SimpleNamespace(markdown="# Test\n\n" + Path(path).read_text(encoding="utf-8"))


class ConversionTests(unittest.TestCase):
    def test_folder_output_exclusion_and_collision(self):
        with TemporaryDirectory() as root:
            base = Path(root)
            source = base / "source"
            source.mkdir()
            (source / "report.html").write_text("report", encoding="utf-8")
            (source / "report.txt").write_text("report", encoding="utf-8")
            sub = source / "sub"
            sub.mkdir()
            (sub / "a.json").write_text("{}", encoding="utf-8")
            output = source / "output"
            output.mkdir()
            (output / "previous.md").write_text("previous", encoding="utf-8")
            pairs = source_items([source], output)
            self.assertEqual(len(pairs), 3)
            paths = [r.as_posix() for _, r in pairs]
            self.assertIn("source/report.html.md", paths)
            self.assertIn("source/report.txt.md", paths)
            self.assertIn("source/sub/a.json.md", paths)

    def test_atomic_conversion_skip_overwrite(self):
        with TemporaryDirectory() as root:
            base = Path(root)
            src = base / "in.html"
            dst = base / "out.md"
            src.write_text("hello", encoding="utf-8")
            self.assertEqual(convert_one(src, dst, factory=FakeEngine), "converted")
            self.assertEqual(convert_one(src, dst, factory=FakeEngine), "skipped")
            self.assertEqual(dst.read_text(encoding="utf-8"), "# Test\n\nhello")
            src.write_text("changed", encoding="utf-8")
            self.assertEqual(convert_one(src, dst, overwrite=True, factory=FakeEngine), "converted")
            self.assertIn("changed", dst.read_text(encoding="utf-8"))
            self.assertFalse(list(base.glob(".*.tmp")))

    def test_empty_output_and_bad_input(self):
        with TemporaryDirectory() as root:
            self.assertRaises(ValueError, convert_one, Path(root) / "missing.pdf", Path(root) / "out.md", factory=FakeEngine)

    def test_engine_info_offline(self):
        self.assertIsInstance(installed_engine_version(), str)
        self.assertIn("Yasora-Labs/YasForma", RELEASES)

    def test_collision_policy_suffix_and_validation(self):
        with TemporaryDirectory() as root:
            base = Path(root)
            src = base / "in.html"
            dst = base / "out.md"
            src.write_text("first", encoding="utf-8")
            self.assertEqual(convert_one(src, dst, collision_policy="suffix", factory=FakeEngine), "converted")
            src.write_text("second", encoding="utf-8")
            self.assertEqual(convert_one(src, dst, collision_policy="suffix", factory=FakeEngine), "converted")
            self.assertIn("first", dst.read_text(encoding="utf-8"))
            self.assertIn("second", (base / "out-2.md").read_text(encoding="utf-8"))
            self.assertRaises(ValueError, resolve_destination, dst, "unknown-policy")


class SettingsTests(unittest.TestCase):
    def test_settings_round_trip_and_fallbacks(self):
        with TemporaryDirectory() as root:
            cfg_path = Path(root) / "nested" / "settings.json"
            self.assertEqual(load_settings(cfg_path), default_settings())

            saved = {
                "output_dir": str(Path(root) / "Exports"),
                "collision_policy": "suffix",
                "theme": "jasmine-dark",
                "ollama_enabled": True,
            }
            save_settings(saved, cfg_path)
            reloaded = load_settings(cfg_path)
            self.assertEqual(reloaded["output_dir"], saved["output_dir"])
            self.assertEqual(reloaded["collision_policy"], "suffix")
            self.assertTrue(reloaded["ollama_enabled"])

            cfg_path.write_text("{corrupt-json", encoding="utf-8")
            self.assertEqual(load_settings(cfg_path), default_settings())

            cfg_path.write_text(json.dumps({"collision_policy": "invalid", "output_dir": ""}), encoding="utf-8")
            sanitized = load_settings(cfg_path)
            self.assertEqual(sanitized["collision_policy"], "skip")
            self.assertEqual(sanitized["output_dir"], default_settings()["output_dir"])


class UpdateCheckTests(unittest.TestCase):
    def test_latest_versions_offline_graceful(self):
        from unittest.mock import patch

        with patch("yasforma.updates.urlopen", side_effect=URLError("offline")):
            info = latest_versions(timeout=0.1)
        self.assertEqual(info["engine_latest"], "unavailable")
        self.assertEqual(info["app_latest"], "unavailable")


class OllamaConnectorTests(unittest.TestCase):
    def test_disabled_by_default(self):
        called = False

        def fail_if_called(*_args, **_kwargs):
            nonlocal called
            called = True
            raise AssertionError("Network must not be called when disabled")

        res = summarize_markdown("# Title", opener=fail_if_called)
        self.assertFalse(res.ok)
        self.assertIn("disabled", res.error.lower())
        self.assertEqual(list_models(opener=fail_if_called), [])
        self.assertFalse(called)

    def test_rejects_non_localhost_endpoint(self):
        res = summarize_markdown("# Title", enabled=True, endpoint="https://example.com:11434")
        self.assertFalse(res.ok)
        self.assertIn("local-only", res.error.lower())
        res_userinfo = summarize_markdown("# Title", enabled=True, endpoint="http://evil.com@127.0.0.1:11434")
        self.assertFalse(res_userinfo.ok)
        self.assertIn("local-only", res_userinfo.error.lower())

    def test_zip_and_pdf_magic_and_bomb_limits(self):
        import zipfile

        with TemporaryDirectory() as root:
            base = Path(root)
            fake_zip = base / "fake.docx"
            fake_zip.write_bytes(b"PKnot a real zip")
            self.assertRaises(ValueError, convert_one, fake_zip, base / "out1.md", factory=FakeEngine)

            fake_pdf = base / "fake.pdf"
            fake_pdf.write_bytes(b"hello %PDF-1.4\nnot really a pdf")
            self.assertRaises(ValueError, convert_one, fake_pdf, base / "out2.md", factory=FakeEngine)

            bomb = base / "bomb.zip"
            with zipfile.ZipFile(bomb, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for i in range(501):
                    zf.writestr(f"f{i}.txt", "a")
            self.assertRaises(ValueError, convert_one, bomb, base / "out3.md", factory=FakeEngine)

            ratio_bomb = base / "ratio.zip"
            with zipfile.ZipFile(ratio_bomb, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("big.txt", " " * (2 * 1024 * 1024))
            self.assertRaises(ValueError, convert_one, ratio_bomb, base / "out4.md", factory=FakeEngine)

            nested = base / "nested.zip"
            buf = BytesIO()
            with zipfile.ZipFile(buf, "w") as z3:
                z3.writestr("leaf.txt", "hi")
            buf2 = BytesIO()
            with zipfile.ZipFile(buf2, "w") as z2:
                z2.writestr("d3.zip", buf.getvalue())
            buf1 = BytesIO()
            with zipfile.ZipFile(buf1, "w") as z1:
                z1.writestr("d2.zip", buf2.getvalue())
            with zipfile.ZipFile(nested, "w") as z0:
                z0.writestr("d1.zip", buf1.getvalue())
            self.assertRaises(ValueError, convert_one, nested, base / "out5.md", factory=FakeEngine)

    def test_graceful_fallback_when_absent(self):
        def offline(*_args, **_kwargs):
            raise URLError("Connection refused")

        res = summarize_markdown("# Title", enabled=True, opener=offline)
        self.assertFalse(res.ok)
        self.assertIn("not running", res.error.lower())
        self.assertEqual(list_models(enabled=True, opener=offline), [])

    def test_invalid_json_handled(self):
        class BadResp:
            def __enter__(self):
                return BytesIO(b"not-json")

            def __exit__(self, *_args):
                return False

        res = summarize_markdown("# Title", enabled=True, opener=lambda *_a, **_kw: BadResp())
        self.assertFalse(res.ok)
        self.assertIn("invalid json", res.error.lower())

    def test_success_response_when_opted_in(self):
        class GoodResp:
            def __init__(self, payload: dict):
                self.buf = BytesIO(json.dumps(payload).encode("utf-8"))

            def __enter__(self):
                return self.buf

            def __exit__(self, *_args):
                return False

        res = summarize_markdown(
            "# Document\n\nDetails",
            enabled=True,
            opener=lambda *_a, **_kw: GoodResp({"response": "- Concise summary"}),
        )
        self.assertTrue(res.ok)
        self.assertEqual(res.text, "- Concise summary")
        models = list_models(
            enabled=True,
            opener=lambda *_a, **_kw: GoodResp({"models": [{"name": "llama3.2"}]}),
        )
        self.assertEqual(models, ["llama3.2"])


if __name__ == "__main__":
    unittest.main()
