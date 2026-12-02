"""Tests unitaires pour ai-prompt-studio."""

import os
import tempfile
import unittest
from pathlib import Path

from server import build_prompt, fetch_history, handle_generate


class TestAiPromptStudio(unittest.TestCase):
    def test_build_prompt_valid_and_invalid(self) -> None:
        sys_p, usr_p = build_prompt("synthese", "Point 1. Point 2.")
        self.assertIn("assistant", sys_p.lower())
        self.assertIn("Point 1.", usr_p)

        with self.assertRaises(ValueError):
            build_prompt("inconnu", "Texte")
        with self.assertRaises(ValueError):
            build_prompt("synthese", "   ")

    def test_handle_generate_demo_and_history_persistence(self) -> None:
        old_key = os.environ.pop("OPENAI_API_KEY", None)
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                db_path = Path(tmpdir) / "test_history.db"
                res = handle_generate(
                    "actions",
                    "Automatiser les tests. Rédiger la documentation utilisateur.",
                    db_path=db_path,
                )
                self.assertEqual(res["mode"], "demo")
                self.assertIn("Automatiser les tests.", res["output_text"])

                history = fetch_history(db_path=db_path, limit=5)
                self.assertEqual(len(history), 1)
                self.assertEqual(history[0]["template_id"], "actions")
        finally:
            if old_key is not None:
                os.environ["OPENAI_API_KEY"] = old_key


if __name__ == "__main__":
    unittest.main()
