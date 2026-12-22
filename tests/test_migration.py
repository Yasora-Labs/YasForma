"""Pre-rename (Yasora Markdown Studio) settings/output layout migrates to YasForma without data loss."""
import json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from yasforma import settings  # noqa: E402


class MigrationTests(unittest.TestCase):
    def run_with_home(self, home: Path):
        env = {"HOME": str(home), "USERPROFILE": str(home), "APPDATA": str(home / "AppData" / "Roaming"), "XDG_CONFIG_HOME": str(home / ".config")}
        return patch.dict(os.environ, env), patch.object(Path, "home", return_value=home)

    def test_old_layout_to_new_layout_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            p1, p2 = self.run_with_home(home)
            with p1, p2:
                old = settings.default_settings_path(legacy=True)
                old_out = settings.default_output(settings.LEGACY_NAME)
                old.parent.mkdir(parents=True)
                (old_out).mkdir(parents=True)
                (old_out / "keep.md").write_text("precious", encoding="utf-8")
                old.write_text(json.dumps({"output_dir": str(old_out), "collision_policy": "suffix", "ollama_enabled": True}), encoding="utf-8")
                self.assertTrue(settings.migrate_legacy())
                cfg = settings.load_settings()
                self.assertEqual(cfg["collision_policy"], "suffix")
                self.assertTrue(cfg["ollama_enabled"])
                self.assertEqual(cfg["output_dir"], str(settings.default_output()))
                self.assertEqual((settings.default_output() / "keep.md").read_text(encoding="utf-8"), "precious")
                self.assertTrue(old.exists())  # old settings untouched
                self.assertFalse(settings.migrate_legacy())  # idempotent
                self.assertEqual(settings.load_settings(), cfg)

    def test_custom_output_dir_kept_and_existing_new_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            p1, p2 = self.run_with_home(home)
            with p1, p2:
                old = settings.default_settings_path(legacy=True)
                old.parent.mkdir(parents=True)
                old.write_text(json.dumps({"output_dir": str(home / "Unicode ü文書")}), encoding="utf-8")
                settings.migrate_legacy()
                self.assertEqual(settings.load_settings()["output_dir"], str(home / "Unicode ü文書"))
                new = settings.default_settings_path()
                new.write_text(json.dumps({"output_dir": "/x"}), encoding="utf-8")
                self.assertFalse(settings.migrate_legacy())
                self.assertEqual(settings.load_settings()["output_dir"], "/x")


if __name__ == "__main__":
    unittest.main()
