import unittest

from recipe_logic import (
    COURSES,
    RECIPES,
    menu_response_format,
    STOPWORDS,
    tokens,
    validate_prompt,
    extract_course_queries,
    classify_recipe,
    bm25_search,
    clear_bm25_index_cache,
    bm25_index_cache_info,
    hybrid_rerank,
    retrieve_menu,
    validate_generated_menu,
    llm_enabled,
    groq_generation_enabled,
)

class RecipeLogicTests(unittest.TestCase):
    def test_stopwords_remove_articles_and_prompt_filler(self):
        self.assertEqual(
            tokens("Suggest a chicken soup starter for the dinner menu"),
            ["chicken", "soup"],
        )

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

    def test_extract_dash_labeled_phrases(self):
        parsed = extract_course_queries(
            "Starter - pumpkin soup; Main - mushroom risotto; Dessert - lemon cheesecake"
        )
        self.assertEqual(parsed["Starter"], "pumpkin soup")
        self.assertEqual(parsed["Main"], "mushroom risotto")
        self.assertEqual(parsed["Dessert"], "lemon cheesecake")

    def test_extract_suffix_labels_without_losing_commas_inside_phrase(self):
        parsed = extract_course_queries(
            "tomato soup with basil, garlic starter; mushroom, parmesan risotto main; "
            "apple, cinnamon crumble dessert"
        )
        self.assertEqual(parsed["Starter"], "tomato soup basil garlic")
        self.assertEqual(parsed["Main"], "mushroom parmesan risotto")
        self.assertEqual(parsed["Dessert"], "apple cinnamon crumble")

    def test_course_alias_matching_uses_word_boundaries(self):
        parsed = extract_course_queries(
            "Starter: tomato soup; Main: pasta; Dessert: cake; the mainstay is unrelated"
        )
        self.assertEqual(parsed["Main"], "pasta")

    def test_missing_course_falls_back_to_brief_but_not_to_wrong_category(self):
        parsed = extract_course_queries("Starter: pumpkin soup; Main: mushroom risotto")
        self.assertEqual(parsed["Dessert"], "pumpkin soup mushroom risotto")
        result = retrieve_menu("Starter: pumpkin soup; Main: mushroom risotto")
        self.assertTrue(all(x["course"] == "Dessert" for x in result["course_results"]["Dessert"]))

    def test_bm25_returns_relevant_soup_and_cake(self):
        self.assertEqual(
            bm25_search("chicken soup", 16, course="Starter")[0]["title"],
            "Classic Chicken Noodle Soup",
        )
        self.assertEqual(
            bm25_search("chocolate cake", 16, course="Dessert")[0]["title"],
            "Chocolate Fudge Cake",
        )

    def test_bm25_index_is_cached_between_queries(self):
        clear_bm25_index_cache()
        bm25_search("tomato soup", course="Starter")
        before = bm25_index_cache_info()
        bm25_search("pumpkin soup", course="Starter")
        after = bm25_index_cache_info()
        self.assertEqual(after.hits, before.hits + 1)
        self.assertEqual(after.misses, 1)

    def test_bm25_course_filter_never_returns_other_categories(self):
        for course in COURSES:
            results = bm25_search("chicken soup cake pasta", 16, course=course)
            self.assertTrue(all(classify_recipe(item) == course for item in results))

    def test_classifier_uses_explicit_metadata_and_does_not_guess_unknown(self):
        self.assertEqual(classify_recipe({"title": "A new recipe", "course": "Starter"}), "Starter")
        self.assertIsNone(classify_recipe({"title": "Mystery bowl"}))

    def test_hybrid_reranker_rejects_cross_course_candidates(self):
        mixed = bm25_search("chicken soup cake pasta", 16)
        ranked, _ = hybrid_rerank("chicken soup cake pasta", mixed, "Dessert", 16)
        self.assertTrue(ranked)
        self.assertTrue(all(item["course"] == "Dessert" for item in ranked))

    def test_golden_queries_retrieve_expected_recipe_titles(self):
        cases = [
            ("Starter", "tomato basil soup", "Creamy Tomato Basil Soup"),
            ("Starter", "pumpkin nutmeg soup", "Roasted Pumpkin Soup"),
            ("Starter", "cucumber feta olives", "Greek Salad"),
            ("Starter", "prawns garlic chilli", "Garlic Butter Prawns"),
            ("Main", "mushroom arborio parmesan", "Mushroom Risotto"),
            ("Main", "chicken fettuccine parmesan", "Chicken Alfredo Pasta"),
            ("Main", "peas soy fried rice", "Vegetable Fried Rice"),
            ("Main", "zucchini spinach lasagna", "Vegetable Lasagna"),
            ("Dessert", "chocolate cocoa cake", "Chocolate Fudge Cake"),
            ("Dessert", "apple cinnamon oats crumble", "Apple Cinnamon Crumble"),
            ("Dessert", "cream cheese lemon cheesecake", "Lemon Cheesecake"),
            ("Dessert", "vanilla sponge cake", "Classic Vanilla Sponge Cake"),
            ("Dessert", "greek yogurt berries parfait", "Berry Yogurt Parfait"),
        ]
        for course, query, expected_title in cases:
            with self.subTest(course=course, query=query):
                result = retrieve_menu(f"{course}: {query}")
                self.assertTrue(result["course_results"][course])
                self.assertEqual(result["course_results"][course][0]["title"], expected_title)

    def test_course_aware_retrieval_has_expected_top_results(self):
        result = retrieve_menu(
            "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake"
        )
        grouped = result["course_results"]
        self.assertTrue(grouped["Starter"] and grouped["Main"] and grouped["Dessert"])
        self.assertEqual(grouped["Starter"][0]["title"], "Classic Chicken Noodle Soup")
        self.assertEqual(grouped["Main"][0]["title"], "Chicken Alfredo Pasta")
        self.assertEqual(grouped["Dessert"][0]["title"], "Chocolate Fudge Cake")
        for course in COURSES:
            self.assertTrue(all(item["course"] == course for item in grouped[course]))

    def test_no_cross_category_fallback_when_course_has_no_match(self):
        result = retrieve_menu("Starter: pumpkin soup; Main: mushroom risotto; Dessert: anchovy pizza")
        self.assertEqual(result["course_results"]["Dessert"], [])

    def test_reranker_matched_terms_exclude_stopwords(self):
        candidates = bm25_search("chicken pasta", 10, course="Main")
        ranked, _ = hybrid_rerank("a chicken pasta", candidates, "Main", 5)
        self.assertTrue(ranked)
        self.assertNotIn("a", ranked[0]["matched_terms"])

    def test_generated_menu_accepts_only_matching_course_sources(self):
        results = retrieve_menu(
            "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake"
        )["course_results"]
        valid_payload = {
            "starter": {
                "source_id": "S1",
                "dish": results["Starter"][0]["title"],
                "summary": "A warming soup.",
                "why_it_matches": "It matches the requested soup.",
            },
            "main": {
                "source_id": "M1",
                "dish": results["Main"][0]["title"],
                "summary": "A creamy pasta.",
                "why_it_matches": "It matches the requested pasta.",
            },
            "dessert": {
                "source_id": "D1",
                "dish": results["Dessert"][0]["title"],
                "summary": "A chocolate cake.",
                "why_it_matches": "It matches the requested dessert.",
            },
        }
        self.assertTrue(validate_generated_menu(valid_payload, results)[0])

    def test_generated_menu_rejects_cross_course_or_fabricated_sources(self):
        results = retrieve_menu(
            "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake"
        )["course_results"]
        payload = {
            "starter": {"source_id": "M1", "dish": "Chicken Alfredo Pasta", "summary": "x", "why_it_matches": "y"},
            "main": {"source_id": "M1", "dish": "Chicken Alfredo Pasta", "summary": "x", "why_it_matches": "y"},
            "dessert": {"source_id": "D1", "dish": "Chocolate Fudge Cake", "summary": "x", "why_it_matches": "y"},
        }
        self.assertFalse(validate_generated_menu(payload, results)[0])
        payload["starter"]["source_id"] = "S999"
        self.assertFalse(validate_generated_menu(payload, results)[0])
        payload["starter"]["source_id"] = ["M1"]
        self.assertFalse(validate_generated_menu(payload, results)[0])
        payload["starter"]["source_id"] = "M1"
        payload["starter"]["unexpected"] = "extra"
        self.assertFalse(validate_generated_menu(payload, results)[0])

    def test_generated_menu_rejects_wrong_title_for_valid_source(self):
        results = retrieve_menu(
            "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake"
        )["course_results"]
        payload = {
            "starter": {"source_id": "S1", "dish": "Fake Soup", "summary": "x", "why_it_matches": "y"},
            "main": {"source_id": "M1", "dish": "Chicken Alfredo Pasta", "summary": "x", "why_it_matches": "y"},
            "dessert": {"source_id": "D1", "dish": "Chocolate Fudge Cake", "summary": "x", "why_it_matches": "y"},
        }
        self.assertFalse(validate_generated_menu(payload, results)[0])

    def test_generated_menu_requires_null_source_when_course_has_no_evidence(self):
        empty_results = {"Starter": [], "Main": [], "Dessert": []}
        payload = {
            "starter": {"source_id": None, "dish": "", "summary": "", "why_it_matches": ""},
            "main": {"source_id": None, "dish": "", "summary": "", "why_it_matches": ""},
            "dessert": {"source_id": None, "dish": "", "summary": "", "why_it_matches": ""},
        }
        self.assertTrue(validate_generated_menu(payload, empty_results)[0])
        payload["dessert"]["source_id"] = "D1"
        self.assertFalse(validate_generated_menu(payload, empty_results)[0])
        payload["dessert"]["source_id"] = None
        payload["dessert"]["dish"] = "Imaginary tart"
        self.assertFalse(validate_generated_menu(payload, empty_results)[0])

    def test_input_validation_and_parameter_validation(self):
        self.assertFalse(validate_prompt("")[0])
        self.assertFalse(validate_prompt("short")[0])
        self.assertFalse(validate_prompt("chicken " * 200)[0])
        self.assertFalse(validate_prompt(None)[0])
        self.assertTrue(validate_prompt("chicken soup with carrots")[0])
        with self.assertRaises(ValueError):
            bm25_search("chicken", top_k=0)
        with self.assertRaises(ValueError):
            retrieve_menu("chicken soup with carrots", candidates_per_course=-1)

    def test_recipe_corpus_has_unique_titles_and_explicit_courses(self):
        titles = [item["title"] for item in RECIPES]
        self.assertEqual(len(titles), len(set(titles)))
        self.assertTrue(all(item.get("course") in COURSES for item in RECIPES))
        self.assertTrue(all(item.get("ingredients") and item.get("steps") for item in RECIPES))

    def test_menu_response_schema_is_strict_and_course_complete(self):
        response_format = menu_response_format()
        schema = response_format["json_schema"]
        self.assertEqual(response_format["type"], "json_schema")
        self.assertTrue(schema["strict"])
        self.assertEqual(schema["schema"]["required"], ["starter", "main", "dessert"])
        for key in ("starter", "main", "dessert"):
            course_schema = schema["schema"]["properties"][key]
            self.assertFalse(course_schema["additionalProperties"])
            self.assertEqual(
                course_schema["required"],
                ["source_id", "dish", "summary", "why_it_matches"],
            )

    def test_missing_api_key_disables_optional_generation(self):
        self.assertFalse(llm_enabled(None))
        self.assertFalse(llm_enabled("  "))
        self.assertTrue(llm_enabled("configured-key"))

    def test_public_llm_generation_requires_explicit_opt_in(self):
        self.assertFalse(groq_generation_enabled("configured-key", None))
        self.assertFalse(groq_generation_enabled("configured-key", "false"))
        self.assertFalse(groq_generation_enabled(None, "true"))
        self.assertTrue(groq_generation_enabled("configured-key", "true"))
        self.assertTrue(groq_generation_enabled("configured-key", "YES"))


if __name__ == "__main__":
    unittest.main()
