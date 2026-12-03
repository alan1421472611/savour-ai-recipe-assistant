import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
import recipe_logic
from generation import generate_grounded_menu


class AppSmokeTests(unittest.TestCase):
    def setUp(self):
        # No test in this suite may contact Groq, even on a configured machine.
        guard = patch("generation.OpenAI", side_effect=AssertionError("Network generation forbidden in smoke tests"))
        guard.start()
        self.addCleanup(guard.stop)

    def test_app_renders_without_configured_secrets(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=20).run()
        self.assertEqual(len(app.exception), 0)

    def test_form_submission_does_not_call_groq_without_public_opt_in(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        with patch.dict(
            os.environ,
            {"GROQ_API_KEY": "test-placeholder-key", "GROQ_PUBLIC_DEMO_ENABLED": "false"},
        ):
            app = AppTest.from_file(str(app_path), default_timeout=20).run()
            app.text_area[0].set_value(
                "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake"
            )
            app.button[0].click().run()
        self.assertEqual(len(app.exception), 0)
        info_messages = [str(item.value) for item in app.info]
        self.assertTrue(any("disabled by default" in message for message in info_messages))

    def test_form_submission_shows_retrieval_without_groq_key(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path), default_timeout=20).run()
        app.text_area[0].set_value(
            "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake"
        )
        app.button[0].click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertGreaterEqual(len(app.metric), 3)
        self.assertGreaterEqual(len(app.expander), 3)
        info_messages = [str(item.value) for item in app.info]
        self.assertTrue(any("Optional AI generation" in message for message in info_messages))

    def test_recipe_search_excludes_private_titles_and_text(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        imported = {"title": "Synthetic Saffron Bowl", "course": None, "split": "train",
                    "ingredients": "PRIVATE_INGREDIENT_SENTINEL saffron",
                    "steps": "PRIVATE_STEPS_SENTINEL", "source_row": 777}
        with patch.object(recipe_logic, "RECIPES", [*recipe_logic.CURATED_RECIPES, imported]):
            recipe_logic.clear_bm25_index_cache()
            app = AppTest.from_file(str(app_path), default_timeout=20).run()
            app.text_input[0].set_value("saffron")
            app.button[1].click().run()
            self.assertEqual(len(app.exception), 0)
            self.assertFalse(any(item.label == imported["title"] for item in app.expander))
            displayed = " ".join(str(item.value) for kind in (app.text, app.markdown, app.caption) for item in kind)
            self.assertNotIn(imported["title"], displayed)
            self.assertNotIn("PRIVATE_INGREDIENT_SENTINEL", displayed)
            self.assertNotIn("PRIVATE_STEPS_SENTINEL", displayed)
        recipe_logic.clear_bm25_index_cache()

    def test_generation_rejects_imported_evidence_before_client_creation(self):
        with self.assertRaisesRegex(ValueError, "cannot be sent"):
            generate_grounded_menu(
                "Synthetic query", {"Starter": [{"split": "train"}], "Main": [], "Dessert": []},
                "unused-placeholder", "unused-model", public_demo_enabled=True,
            )


if __name__ == "__main__":
    unittest.main()

