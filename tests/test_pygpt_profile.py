import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "integrations" / "pygpt"))
from anka_memory.profile import (
    ANKA_API_BASE,
    ANKA_CHAT_IDENTITY,
    configure_pygpt_profile,
)


class PyGPTProfileTests(unittest.TestCase):
    def _make_profile(self, root, endpoint=""):
        presets = root / "presets"
        presets.mkdir()
        (root / "models.json").write_text(
            json.dumps({
                "items": {
                    "benim-anka": {
                        "id": "benim-anka",
                        "provider": "ollama",
                        "custom_api_endpoint": endpoint,
                    }
                }
            }),
            encoding="utf-8",
        )
        (root / "config.json").write_text(
            json.dumps({
                "current_model": {"chat": "gpt-4o-mini"},
                "current_preset": {"chat": "current.chat"},
            }),
            encoding="utf-8",
        )
        (presets / "current.chat.json").write_text(
            json.dumps({
                "ai_name": "",
                "prompt": "You are a helpful assistant. Preserve my style settings.",
            }),
            encoding="utf-8",
        )

    def test_configures_local_endpoint_and_active_anka_identity_idempotently(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._make_profile(root)

            configure_pygpt_profile(root)
            configure_pygpt_profile(root)

            models = json.loads((root / "models.json").read_text(encoding="utf-8"))
            config = json.loads((root / "config.json").read_text(encoding="utf-8"))
            preset = json.loads(
                (root / "presets" / "current.chat.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                models["items"]["benim-anka"]["custom_api_endpoint"],
                ANKA_API_BASE,
            )
            self.assertEqual(config["current_model"]["chat"], "benim-anka")
            self.assertEqual(preset["ai_name"], "ANKA")
            self.assertIn("Preserve my style settings.", preset["prompt"])
            self.assertEqual(preset["prompt"].count(ANKA_CHAT_IDENTITY), 1)

    def test_refuses_to_overwrite_an_existing_custom_endpoint(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self._make_profile(root, "https://example.invalid/v1")

            with self.assertRaises(RuntimeError):
                configure_pygpt_profile(root)


if __name__ == "__main__":
    unittest.main()
