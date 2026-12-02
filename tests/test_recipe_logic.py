import unittest

from recipe_logic import (
    STOPWORDS, tokens, validate_prompt, extract_course_queries,
    classify_recipe, bm25_search, hybrid_rerank, retrieve_menu, llm_enabled,
)

class RecipeLogicTests(unittest.TestCase):
    def test_stopwords_remove_articles_and_prompt_filler(self):
        self.assertEqual(tokens("Suggest a chicken soup starter for the dinner menu"), ["chicken", "soup"])

    def test_stopword_set_contains_article_a(self):
        self.assertIn("a", STOPWORDS)

    def test_extract_inline_course_phrases(self):
        parsed = extract_course_queries(
            "Suggest a three-course dinner: chicken soup starter, "
            "Italian chicken pasta main dish, and chocolate cake dessert."
        )
        self.assertEqual(parsed["Starter"], "chicken soup")
        self.assertEqual(parsed["Main"], "italian chicken pasta")
        self.assertEqual(parsed["Dessert"], "chocolate cake")

    def test_extract_colon_labeled_course_phrases(self):
        parsed = extract_course_queries(
            "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake"
        )
        self.assertEqual(parsed["Starter"], "chicken soup")
        self.assertEqual(parsed["Main"], "italian chicken pasta")
        self.assertEqual(parsed["Dessert"], "chocolate cake")

    def test_bm25_returns_relevant_soup_and_cake(self):
        self.assertEqual(bm25_search("chicken soup starter", 16)[0]["title"], "Classic Chicken Noodle Soup")
        self.assertEqual(bm25_search("chocolate cake dessert", 16)[0]["title"], "Chocolate Fudge Cake")

    def test_course_classifier(self):
        self.assertEqual(classify_recipe({"title":"Classic Chicken Noodle Soup"}), "Starter")
        self.assertEqual(classify_recipe({"title":"Chicken Alfredo Pasta"}), "Main")
        self.assertEqual(classify_recipe({"title":"Chocolate Fudge Cake"}), "Dessert")

    def test_course_aware_retrieval_has_three_categories(self):
        result = retrieve_menu("Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake")
        grouped = result["course_results"]
        self.assertTrue(grouped["Starter"] and grouped["Main"] and grouped["Dessert"])
        self.assertEqual(grouped["Starter"][0]["title"], "Classic Chicken Noodle Soup")
        self.assertEqual(grouped["Main"][0]["title"], "Chicken Alfredo Pasta")
        self.assertEqual(grouped["Dessert"][0]["title"], "Chocolate Fudge Cake")

    def test_reranker_does_not_return_stopword_a(self):
        candidates = bm25_search("chicken pasta", 10)
        ranked, _ = hybrid_rerank("a chicken pasta", candidates, "Main", 5)
        self.assertTrue(ranked)
        self.assertNotIn("a", ranked[0]["matched_terms"])

    def test_missing_api_key_disables_optional_generation(self):
        self.assertFalse(llm_enabled(None))
        self.assertFalse(llm_enabled("  "))
        self.assertTrue(llm_enabled("configured-key"))

    def test_prompt_validation(self):
        self.assertFalse(validate_prompt("")[0])
        self.assertFalse(validate_prompt("short")[0])
        self.assertFalse(validate_prompt("chicken " * 200)[0])
        self.assertTrue(validate_prompt("chicken soup with carrots")[0])

if __name__ == "__main__":
    unittest.main()
