"""Development regression checks. These queries are not a held-out benchmark."""
import json

from recipe_logic import retrieve_menu

GOLDEN_CASES = (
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
)


def evaluate_golden_set(k=3):
    """Return top-1 accuracy, hit-rate@k, and MRR@k for the curated demo set."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer.")

    rows = []
    reciprocal_ranks = []
    hits_at_1 = 0
    hits_at_k = 0

    for course, query, expected_title in GOLDEN_CASES:
        result = retrieve_menu(
            f"{course}: {query}",
            candidates_per_course=16,
            final_per_course=max(3, k),
        )
        ranked = result["course_results"][course]
        rank = next(
            (
                index
                for index, item in enumerate(ranked, start=1)
                if item["title"] == expected_title
            ),
            None,
        )
        if rank == 1:
            hits_at_1 += 1
        if rank is not None and rank <= k:
            hits_at_k += 1
            reciprocal_ranks.append(1.0 / rank)
        else:
            reciprocal_ranks.append(0.0)

        rows.append({
            "course": course,
            "query": query,
            "expected": expected_title,
            "rank": rank,
            "top_result": ranked[0]["title"] if ranked else None,
        })

    total = len(GOLDEN_CASES)
    report = {
        "evaluation_type": "development_regression_only",
        "heldout_dataset_metrics": False,
        "queries": total,
        "accuracy_at_1": hits_at_1 / total,
        "hit_rate_at_k": hits_at_k / total,
        "mrr_at_k": sum(reciprocal_ranks) / total,
        "k": k,
        "results": rows,
    }
    return report


if __name__ == "__main__":
    report = evaluate_golden_set(k=3)
    print(json.dumps(report, indent=2))
    if report["accuracy_at_1"] < 1.0:
        raise SystemExit(1)

