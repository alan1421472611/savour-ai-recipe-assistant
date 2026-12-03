import importlib
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import recipe_logic
from generation import generate_grounded_menu
from public_corpus import PUBLIC_RECIPES, is_public_recipe
from public_release_check import check_inventory


class PublicIsolationTests(unittest.TestCase):
    def tearDown(self):
        recipe_logic.clear_bm25_index_cache()

    def test_private_environment_path_never_invokes_loader(self):
        with patch.dict(os.environ, {"SAVOUR_CORPUS_DIR": "/private/school-bundle"}), patch(
            "recipe_corpus.load_bundle", side_effect=AssertionError("Private loader invoked")
        ) as loader:
            importlib.reload(recipe_logic)
            self.assertEqual(len(recipe_logic.RECIPES), 24)
            self.assertEqual(recipe_logic.CORPUS_STATUS["imported_records"], 0)
            loader.assert_not_called()

    def test_license_metadata_and_immutable_originals(self):
        self.assertEqual(len(PUBLIC_RECIPES), 24)
        self.assertEqual(len({x["recipe_id"] for x in PUBLIC_RECIPES}), 24)
        for item in PUBLIC_RECIPES:
            self.assertTrue(is_public_recipe(dict(item)))
            self.assertEqual(item["license"], "CC0-1.0")
            self.assertEqual(item["source"], "PUBLIC_CORPUS.md")
            self.assertIn("AI-assisted", item["attribution"])
        with self.assertRaises(TypeError):
            PUBLIC_RECIPES[0]["steps"] = "tamper"

    def test_modified_text_and_forged_license_never_enter_index(self):
        for changes in ({"ingredients": "PRIVATE_SENTINEL"}, {"steps": "PRIVATE_SENTINEL"},
                        {"title": "PRIVATE_SENTINEL"}, {"split": "train"},
                        {"recipe_id": "forged", "license": "CC0-1.0"}):
            with self.subTest(changes=changes), patch.object(
                recipe_logic, "RECIPES", [{**PUBLIC_RECIPES[0], **changes}]
            ):
                recipe_logic.clear_bm25_index_cache()
                self.assertEqual(recipe_logic.bm25_search("chicken PRIVATE_SENTINEL"), [])

    def test_groq_rejects_unapproved_or_modified_evidence_before_network(self):
        source = {**PUBLIC_RECIPES[0], "source_id": "S1"}
        for change in ({"steps": "PRIVATE_SENTINEL"}, {"ingredients": "PRIVATE_SENTINEL"},
                       {"title": "PRIVATE_SENTINEL"}, {"split": "dev"},
                       {"recipe_id": "unapproved"}, {"course": "Main"}):
            with self.subTest(change=change), patch("generation.OpenAI") as client:
                with self.assertRaises(ValueError):
                    generate_grounded_menu("Public brief", {
                        "Starter": [{**source, **change}], "Main": [], "Dessert": []
                    }, "test-placeholder", "test-model", public_demo_enabled=True)
                client.assert_not_called()

    def test_cached_public_evidence_cannot_be_mutated_through_caller_records(self):
        record = {**PUBLIC_RECIPES[0], "private_extra": "PRIVATE_SENTINEL"}
        with patch.object(recipe_logic, "RECIPES", [record]):
            recipe_logic.clear_bm25_index_cache()
            before = recipe_logic.bm25_search("chicken soup")
            record["steps"] = "PRIVATE_SENTINEL"
            after = recipe_logic.bm25_search("chicken soup")
        self.assertEqual(before, after)
        self.assertNotIn("PRIVATE_SENTINEL", json.dumps(after))

    def test_direct_generation_also_defaults_off(self):
        with patch("generation.OpenAI") as client, self.assertRaisesRegex(ValueError, "disabled by default"):
            generate_grounded_menu("Public brief", {c: [] for c in recipe_logic.COURSES},
                                   "test-placeholder", "test-model")
        client.assert_not_called()

    def test_opted_in_mock_sends_only_canonical_public_evidence(self):
        evidence = recipe_logic.retrieve_menu("Starter: chicken soup; Main: pasta; Dessert: cake")["course_results"]
        payload = {c.casefold(): {"source_id": items[0]["source_id"], "dish": items[0]["title"],
                                 "summary": "Demo summary", "why_it_matches": "Demo reason"}
                   for c, items in evidence.items()}
        # Extra caller fields must never reach the provider, even on approved recipes.
        for items in evidence.values():
            items[0]["extra_private_field"] = "PRIVATE_SENTINEL"
        with patch("generation.OpenAI") as factory:
            factory.return_value.chat.completions.create.return_value = SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))])
            self.assertEqual(generate_grounded_menu("Public brief", evidence, "test-placeholder",
                             "test-model", public_demo_enabled=True), payload)
            sent = factory.return_value.chat.completions.create.call_args.kwargs
        wire = json.dumps(sent)
        self.assertNotIn("PRIVATE_SENTINEL", wire)
        self.assertNotIn("test-placeholder", wire)
        for items in evidence.values():
            self.assertIn(items[0]["title"], wire)

    def test_release_inventory_rejects_data_indexes_downloads_and_secrets(self):
        for path in ("school.csv", "static/recipes.json", "data/embeddings.npy", "school.faiss",
                     "data/bundles/v1/recipes.json", ".streamlit/secrets.toml", "titles.txt"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                check_inventory(["app.py", path])

    def test_deployment_has_no_static_serving_or_default_groq_key(self):
        root = Path(__file__).resolve().parents[1]
        config = (root / ".streamlit/config.toml").read_text()
        secrets = (root / ".streamlit/secrets.example.toml").read_text()
        self.assertIn("enableStaticServing = false", config)
        self.assertIn('GROQ_PUBLIC_DEMO_ENABLED = "false"', secrets)
        self.assertNotIn("GROQ_API_KEY =", secrets)


if __name__ == "__main__":
    unittest.main()
