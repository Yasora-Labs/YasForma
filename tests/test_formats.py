"""Format verification: synthetic fixtures generated at test time, compared with golden Markdown."""
import sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).parent))
from yasforma.converter import convert_one  # noqa: E402
from fixtures import make  # noqa: E402

GOLDEN = Path(__file__).parent / "golden"
NAMES = ["txt", "md", "csv", "json", "xml", "html", "docx", "xlsx", "pptx", "pdf", "epub"]


class FormatGoldenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.src = Path(cls.tmp.name) / "in"
        make(cls.src)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def convert(self, name):
        out = Path(self.tmp.name) / "out" / (name + ".md")
        convert_one(self.src / name, out, overwrite=True)
        return out.read_text(encoding="utf-8")

    def test_golden(self):
        for ext in NAMES:
            with self.subTest(ext=ext):
                got = self.convert(f"sample.{ext}").strip()
                self.assertEqual(got, (GOLDEN / f"sample.{ext}.md").read_text(encoding="utf-8").strip())

    def test_zip_contains_inner_text_without_absolute_path(self):
        got = self.convert("sample.zip")
        self.assertIn("Héllo Wörld", got)
        self.assertNotIn(self.tmp.name, got)
        self.assertIn("sample.zip", got)

    def test_malformed_binary_rejected(self):
        for name in ("malformed.docx", "malformed.pdf"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.convert(name)

    def test_unicode_filename_and_large_document(self):
        big = self.src / "größe_документ_文書.txt"
        big.write_text(("line ünï\n" * 200_000), encoding="utf-8")
        out = Path(self.tmp.name) / "out" / "big.md"
        self.assertEqual(convert_one(big, out, overwrite=True), "converted")
        self.assertEqual(out.read_text(encoding="utf-8").count("line ünï"), 200_000)


if __name__ == "__main__":
    unittest.main()
