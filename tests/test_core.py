from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from urllib.error import URLError
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from yasora_studio.paths import source_items
from yasora_studio.converter import convert_one
from yasora_studio.ollama import list_models, summarize_markdown
from yasora_studio.updates import installed_engine_version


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
            paths = [str(r) for _, r in pairs]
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
