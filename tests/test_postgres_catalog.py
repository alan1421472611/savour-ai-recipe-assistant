import unittest
from unittest.mock import MagicMock, patch

from postgres_catalog import _validate_rows, load_catalog, seed_catalog
from public_corpus import PUBLIC_RECIPES
from recipe_logic import bm25_search, retrieve_menu


class PostgresCatalogTests(unittest.TestCase):
    def setUp(self):
        self.rows = [(item["recipe_id"], dict(item)) for item in PUBLIC_RECIPES]

    def test_read_only_loader_and_search(self):
        with patch("postgres_catalog._connect") as connect:
            cursor = connect.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value
            cursor.fetchall.return_value = list(reversed(self.rows))
            catalog = load_catalog("not-a-secret")
        self.assertEqual(len(catalog), 24)
        self.assertEqual(catalog[0]["recipe_id"], self.rows[0][0])
        self.assertEqual(cursor.execute.call_args_list[0].args[0], "SET TRANSACTION READ ONLY")
        self.assertEqual(bm25_search("chicken soup", catalog=catalog)[0]["title"], "Classic Chicken Noodle Soup")
        brief = "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake"
        result = retrieve_menu(brief, catalog=catalog)["course_results"]
        self.assertEqual([result[c][0]["title"] for c in result],
                         ["Classic Chicken Noodle Soup", "Chicken Alfredo Pasta", "Chocolate Fudge Cake"])

    def test_catalog_rejects_missing_duplicate_changed_and_extra_records(self):
        recipe_id, recipe = self.rows[0]
        for rows in (
            self.rows[1:],
            self.rows + [self.rows[0]],
            [(recipe_id, {**recipe, "title": "unexpected"})] + self.rows[1:],
            [(recipe_id, {**recipe, "unapproved_field": "private"})] + self.rows[1:],
            self.rows + [("unknown", {**recipe, "recipe_id": "unknown"})],
        ):
            with self.subTest(rows=len(rows)), self.assertRaises(ValueError):
                _validate_rows(rows)

    def test_seed_only_uses_built_in_catalog_and_checks_result(self):
        with patch("postgres_catalog._connect") as connect:
            conn = connect.return_value.__enter__.return_value
            cursor = MagicMock()
            conn.cursor.return_value.__enter__.return_value = cursor
            cursor.fetchall.return_value = self.rows
            self.assertEqual(seed_catalog("not-a-secret"), 24)
        statement, rows = cursor.executemany.call_args.args
        self.assertIn("ON CONFLICT (recipe_id) DO NOTHING", statement)
        self.assertEqual([(key, payload.obj) for key, payload in rows], self.rows)
