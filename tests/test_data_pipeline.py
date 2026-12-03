import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import recipe_logic
from data_pipeline import FIELDS, SPLITS, build_bundle, digest, inspect, json_bytes, normalize_row
from recipe_corpus import load_bundle


def row(title, ingredient="synthetic saffron", step="Synthetic preparation example."):
    return {"Title": title, "Ingredients": json.dumps([ingredient]), "Recipe": json.dumps([step])}


class DataPipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.paths = {split: self.root / (split + ".csv") for split in SPLITS}
        self.write("train", [row("Synthetic Pilaf"), row("Duplicate Pilaf", "synthetic cumin"),
                             row("DUPLICATE PILAF", "synthetic cumin"), row("Heldout Stew")])
        self.write("dev", [row("Heldout Stew", "different", "Different preparation.")])
        self.write("test", [row("Test Tart", "artificial berry", "Synthetic chill step.")])

    def tearDown(self):
        recipe_logic.clear_bm25_index_cache()
        self.temp.cleanup()

    def write(self, split, rows, fields=FIELDS):
        with self.paths[split].open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def rights(self, report):
        return {"license": "CC0-1.0", "redistribution_permitted": True,
                "source_url": "https://example.invalid/synthetic-test-fixtures",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "attribution": "Synthetic test fixtures only; not a license for user CSVs.",
                "reviewed_by": "unit-test", "reviewed_on": "2026-12-03",
                "evidence": "Original synthetic fixtures authored solely for tests.",
                "input_sha256": {split: report["splits"][split]["sha256"] for split in SPLITS}}

    def build(self, name="bundle"):
        report, selected = inspect(self.paths)
        output = self.root / name
        build_bundle(report, selected, self.rights(report), output)
        return output

    def test_all_rows_counted_and_title_overlap_excluded(self):
        report, selected = inspect(self.paths)
        self.assertEqual(report["splits"]["train"]["rows"], 4)
        self.assertEqual([item["title"] for item in selected], ["Synthetic Pilaf", "Duplicate Pilaf"])
        self.assertEqual(report["overlaps_unique_keys"]["train_dev"]["title"], 1)
        self.assertEqual(report["selection"]["excluded"]["heldout_overlap"], 1)

    def test_body_duplicate_with_different_title_is_removed(self):
        self.write("train", [row("One"), row("Another Name")])
        report, selected = inspect(self.paths)
        self.assertEqual(len(selected), 1)
        self.assertEqual(report["splits"]["train"]["duplicates"]["body"], 1)

    def test_body_overlap_excludes_train_even_with_different_title(self):
        self.write("train", [row("Training Pilaf")])
        self.write("test", [row("Heldout Renamed")])
        _, selected = inspect(self.paths)
        self.assertEqual(selected, [])

    def test_missing_split_and_reused_input_fail(self):
        with self.assertRaises(ValueError):
            inspect({"train": self.paths["train"]})
        with self.assertRaises(ValueError):
            inspect({split: self.paths["train"] for split in SPLITS})

    def test_unexpected_schema_fails(self):
        self.write("test", [{"title": "wrong"}], fields=("title",))
        with self.assertRaises(ValueError):
            inspect(self.paths)

    def test_json_is_strict_and_does_not_execute_python(self):
        for bad in ("__import__('os').system('exit')", "['not JSON']", "[]", '[null]', '[42]', '[""]'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                normalize_row({**row("Bad"), "Ingredients": bad})

    def test_invalid_rows_are_counted_and_not_selected(self):
        self.write("train", [row("Good"), {**row("Invalid"), "Recipe": "[]"}])
        report, selected = inspect(self.paths)
        self.assertEqual(report["splits"]["train"]["invalid_rows"], 1)
        self.assertEqual(len(selected), 1)
        self.assertEqual(report["splits"]["train"]["rejection_reasons"], {"Recipe:empty_or_non_list": 1})

    def test_missing_rights_blocks_output(self):
        report, selected = inspect(self.paths)
        output = self.root / "denied"
        with self.assertRaises(ValueError):
            build_bundle(report, selected, None, output)
        self.assertFalse(output.exists())

    def test_rights_bound_to_all_input_hashes_and_redistribution(self):
        report, selected = inspect(self.paths)
        for change in ({"input_sha256": {}}, {"redistribution_permitted": False},
                       {"license": "unknown"}, {"evidence": ""}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                build_bundle(report, selected, {**self.rights(report), **change}, self.root / "denied")

    def test_build_reproducible_and_loads_train_only(self):
        one, two = self.build("one"), self.build("two")
        for name in ("recipes.json", "manifest.json", "ATTRIBUTION.txt"):
            self.assertEqual((one / name).read_bytes(), (two / name).read_bytes())
        records, _ = load_bundle(one)
        self.assertTrue(all(item["split"] == "train" and item["course"] is None for item in records))

    def test_private_bundle_cannot_be_written_inside_public_tree(self):
        report, selected = inspect(self.paths)
        output = Path(__file__).resolve().parents[1] / "data" / "denied-private"
        with self.assertRaisesRegex(ValueError, "outside the public"):
            build_bundle(report, selected, self.rights(report), output)
        self.assertFalse(output.exists())

    def test_private_manifest_prohibits_display_and_external_generation(self):
        _, manifest = load_bundle(self.build())
        self.assertEqual(manifest["usage"], "private_offline_only")
        self.assertIs(manifest["public_display"], False)
        self.assertIs(manifest["external_generation"], False)

    def test_output_cannot_overwrite_existing_bundle(self):
        output = self.build()
        report, selected = inspect(self.paths)
        with self.assertRaises(ValueError):
            build_bundle(report, selected, self.rights(report), output)

    def test_tampered_bundle_rejected(self):
        output = self.build()
        (output / "recipes.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(ValueError):
            load_bundle(output)

    def test_loader_rejects_heldout_even_with_updated_checksum(self):
        output = self.build()
        payload = json.loads((output / "recipes.json").read_text(encoding="utf-8"))
        payload["records"][0]["split"] = "test"
        data = json_bytes(payload)
        (output / "recipes.json").write_bytes(data)
        manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
        manifest["corpus_sha256"] = digest(data)
        (output / "manifest.json").write_bytes(json_bytes(manifest))
        with self.assertRaises(ValueError):
            load_bundle(output)

    def test_private_records_excluded_from_public_search_and_courses(self):
        records, _ = load_bundle(self.build())
        imported = {**records[0], "title": "Synthetic Chicken Soup"}
        self.assertIsNone(recipe_logic.classify_recipe(imported))
        with patch.object(recipe_logic, "RECIPES", [*recipe_logic.CURATED_RECIPES, imported]):
            recipe_logic.clear_bm25_index_cache()
            self.assertEqual(recipe_logic.bm25_search("saffron"), [])
            self.assertEqual(recipe_logic.bm25_search("saffron", course="Starter"), [])

    def test_large_private_corpus_cannot_enter_public_index(self):
        synthetic = [{"title": f"Synthetic meal {index}", "ingredients": f"token{index}",
                      "steps": "Synthetic instruction.", "course": None, "split": "train"}
                     for index in range(5000)]
        with patch.object(recipe_logic, "RECIPES", synthetic):
            recipe_logic.clear_bm25_index_cache()
            self.assertEqual(recipe_logic.bm25_search("token4099"), [])
            self.assertEqual(recipe_logic.bm25_search("synthetic", top_k=10), [])


if __name__ == "__main__":
    unittest.main()
