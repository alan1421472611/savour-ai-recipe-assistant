import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class AppSmokeTests(unittest.TestCase):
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
        self.assertTrue(any("GROQ_API_KEY" in message for message in info_messages))


if __name__ == "__main__":
    unittest.main()
