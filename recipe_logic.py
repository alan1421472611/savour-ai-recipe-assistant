"""Core retrieval and course-aware ranking logic for Savour AI."""
import math
import re
import time
from collections import Counter

RECIPES = [
    {"title":"Classic Chicken Noodle Soup","ingredients":"chicken breast carrot celery onion garlic egg noodles chicken stock parsley","steps":"Simmer chicken with onion, carrot and celery in stock. Shred chicken, add noodles and cook until tender. Finish with parsley."},
    {"title":"Creamy Tomato Basil Soup","ingredients":"tomato onion garlic vegetable stock cream basil olive oil","steps":"Soften onion and garlic. Add tomatoes and stock, simmer, blend until smooth and finish with cream and basil."},
    {"title":"Roasted Pumpkin Soup","ingredients":"pumpkin onion garlic vegetable stock cream nutmeg olive oil","steps":"Roast pumpkin until tender. Simmer with onion, garlic and stock, blend smooth and season with nutmeg."},
    {"title":"Lemon Garlic Roast Chicken","ingredients":"chicken thighs lemon garlic rosemary olive oil black pepper salt","steps":"Season chicken with lemon, garlic, rosemary and oil. Roast until cooked through and the skin is golden."},
    {"title":"Chicken Alfredo Pasta","ingredients":"chicken breast fettuccine parmesan cream garlic butter black pepper","steps":"Cook pasta. Pan-cook seasoned chicken, make a garlic cream and parmesan sauce, then toss with pasta."},
    {"title":"Herb Grilled Chicken","ingredients":"chicken breast oregano thyme lemon olive oil garlic salad greens","steps":"Marinate chicken with herbs, lemon and oil. Grill until cooked through and serve with salad greens."},
    {"title":"Mushroom Risotto","ingredients":"arborio rice mushroom onion garlic vegetable stock parmesan butter white wine","steps":"Cook mushrooms and onion. Add rice and gradually stir in warm stock until creamy. Finish with parmesan."},
    {"title":"Vegetable Lasagna","ingredients":"lasagna sheets zucchini spinach tomato ricotta mozzarella basil","steps":"Layer pasta sheets with tomato sauce, vegetables and cheeses. Bake until bubbling and golden."},
    {"title":"Chocolate Fudge Cake","ingredients":"flour cocoa powder sugar eggs butter milk baking powder dark chocolate","steps":"Mix dry ingredients. Whisk in eggs, milk and melted butter. Bake until set and cover with chocolate ganache."},
    {"title":"Classic Vanilla Sponge Cake","ingredients":"flour sugar eggs butter milk vanilla extract baking powder","steps":"Cream butter and sugar, beat in eggs and vanilla, fold in flour and milk, then bake until springy."},
    {"title":"Apple Cinnamon Crumble","ingredients":"apple cinnamon brown sugar flour oats butter lemon juice","steps":"Toss sliced apples with cinnamon and lemon. Top with an oat, flour, sugar and butter crumble; bake until golden."},
    {"title":"Lemon Cheesecake","ingredients":"cream cheese lemon sugar eggs digestive biscuits butter vanilla","steps":"Press biscuit crumbs and butter into a tin. Beat filling ingredients, pour over base and bake gently until set."},
    {"title":"Garlic Butter Prawns","ingredients":"prawns garlic butter lemon parsley chilli olive oil","steps":"Sauté garlic in butter, add prawns and cook until opaque. Finish with lemon, parsley and a little chilli."},
    {"title":"Greek Salad","ingredients":"cucumber tomato red onion feta olives oregano olive oil lemon","steps":"Chop vegetables, add feta and olives, then dress with olive oil, lemon and oregano."},
    {"title":"Vegetable Fried Rice","ingredients":"rice peas carrot spring onion egg soy sauce sesame oil garlic","steps":"Stir-fry vegetables and garlic, add rice, push aside to scramble egg, then season with soy and sesame oil."},
    {"title":"Berry Yogurt Parfait","ingredients":"greek yogurt berries honey granola mint","steps":"Layer Greek yogurt with berries and granola. Drizzle with honey and finish with mint."},
]

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "than", "for", "to",
    "of", "in", "on", "at", "by", "from", "with", "without", "into", "onto",
    "about", "as", "is", "are", "was", "were", "be", "been", "being", "it",
    "its", "this", "that", "these", "those", "i", "we", "you", "they", "me",
    "my", "our", "your", "their", "please", "can", "could", "would", "should",
    "want", "need", "like", "make", "create", "suggest", "generate", "give",
    "recommend", "show", "provide", "help", "find", "prepare", "build",
    "three", "3", "course", "courses", "threecourse", "dinner", "meal",
    "menu", "dish", "dishes", "recipe", "recipes", "food", "today",
    "starter", "appetizer", "appetiser", "first", "main", "entree", "entrée",
    "dessert", "sweet", "second",
}
COURSE_ALIASES = {
    "Starter": ("starter", "appetizer", "appetiser", "first course"),
    "Main": ("main", "main course", "main dish", "entree", "entrée"),
    "Dessert": ("dessert", "sweet course"),
}
COURSE_HINTS = {
    "Starter": "soup salad appetizer",
    "Main": "main pasta chicken rice",
    "Dessert": "dessert cake sweet",
}

def tokens(text):
    """Lowercase lexical tokens with generic prompt filler removed."""
    return [
        term for term in re.findall(r"[a-z0-9]+", str(text).lower())
        if term not in STOPWORDS and len(term) > 1
    ]

def validate_prompt(prompt, max_chars=1200):
    """Return (is_valid, message) without throwing on non-string input."""
    if not isinstance(prompt, str) or not prompt.strip():
        return False, "Please enter a menu brief."
    if len(prompt.strip()) < 8:
        return False, "Please add a little more detail (at least 8 characters)."
    if len(prompt) > max_chars:
        return False, f"Please keep the brief under {max_chars} characters."
    if not tokens(prompt):
        return False, "Please include at least one ingredient, dish, or cuisine keyword."
    return True, ""

def _course_label_pattern(course):
    aliases = COURSE_ALIASES[course]
    return r"(?:%s)" % "|".join(re.escape(alias) for alias in sorted(aliases, key=len, reverse=True))

def extract_course_queries(prompt):
    """Handle both 'Starter: chicken soup' and 'chicken soup starter' formats."""
    text = re.sub(r"\s+", " ", str(prompt)).strip()
    segments = [part.strip() for part in re.split(r"[,;\n]+", text) if part.strip()]
    extracted = {}
    for course in ("Starter", "Main", "Dessert"):
        label = _course_label_pattern(course)
        for segment in segments:
            match = re.search(label, segment, flags=re.IGNORECASE)
            if not match:
                continue
            before = segment[:match.start()]
            after = segment[match.end():]
            if re.match(r"\s*[:\-]\s*", after):
                phrase = re.sub(r"^\s*[:\-]\s*", "", after)
            else:
                phrase = before
                if not tokens(phrase):
                    phrase = after
            cleaned = " ".join(tokens(phrase))
            if cleaned:
                extracted[course] = cleaned
                break
    if not extracted:
        base = " ".join(tokens(text))
        extracted = {course: base for course in ("Starter", "Main", "Dessert")}
    else:
        base = " ".join(tokens(text))
        for course in ("Starter", "Main", "Dessert"):
            extracted.setdefault(course, base)
    return extracted

def classify_recipe(recipe):
    """Map a recipe to the menu course it most naturally belongs to."""
    title = recipe.get("title", "").lower()
    if any(word in title for word in ("cake", "cheesecake", "crumble", "parfait")):
        return "Dessert"
    if any(word in title for word in ("soup", "salad", "prawn")):
        return "Starter"
    return "Main"

def bm25_search(query, top_k=12):
    """Small-corpus BM25 implementation. Returns positive matches."""
    query_terms = list(dict.fromkeys(tokens(query)))
    if not query_terms:
        return []
    documents = [
        tokens(item["title"] + " " + item["ingredients"] + " " + item["steps"])
        for item in RECIPES
    ]
    n_docs = len(documents)
    avgdl = sum(len(doc) for doc in documents) / max(n_docs, 1)
    document_frequency = Counter(term for doc in documents for term in set(doc))
    scored = []
    k1, b = 1.5, 0.75
    for recipe, doc in zip(RECIPES, documents):
        frequencies = Counter(doc)
        doc_len = len(doc)
        score = 0.0
        for term in query_terms:
            tf = frequencies[term]
            if not tf:
                continue
            df = document_frequency[term]
            idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
            denominator = tf + k1 * (1 - b + b * doc_len / max(avgdl, 1))
            score += idf * (tf * (k1 + 1)) / denominator
        if score > 0:
            scored.append({**recipe, "bm25_score": score})
    scored.sort(key=lambda item: item["bm25_score"], reverse=True)
    return scored[:max(1, top_k)]

def hybrid_rerank(query, candidates, course, top_k=3):
    """Course-aware second-stage reranking; score is not a probability."""
    started = time.perf_counter()
    if not candidates:
        return [], time.perf_counter() - started
    query_terms = set(tokens(query))
    bm25_values = [float(item["bm25_score"]) for item in candidates]
    low, high = min(bm25_values), max(bm25_values)
    ranked = []
    for item in candidates:
        document_terms = set(tokens(item["title"] + " " + item["ingredients"] + " " + item["steps"]))
        title_terms = set(tokens(item["title"]))
        coverage = len(query_terms & document_terms) / max(len(query_terms), 1)
        title_match = len(query_terms & title_terms) / max(len(query_terms), 1)
        normalized_bm25 = ((float(item["bm25_score"]) - low) / (high - low) if high > low else 1.0)
        course_match = 1.0 if classify_recipe(item) == course else 0.0
        score = 0.42 * coverage + 0.20 * title_match + 0.13 * normalized_bm25 + 0.25 * course_match
        ranked.append({
            **item, "course": course, "course_match": course_match,
            "rerank_score": score, "matched_terms": sorted(query_terms & document_terms),
        })
    ranked.sort(key=lambda item: (item["rerank_score"], item["bm25_score"]), reverse=True)
    return ranked[:top_k], time.perf_counter() - started

def retrieve_menu(prompt, candidates_per_course=12, final_per_course=3):
    """Retrieve and rerank independent evidence pools for Starter/Main/Dessert."""
    valid, message = validate_prompt(prompt)
    if not valid:
        raise ValueError(message)
    course_queries = extract_course_queries(prompt)
    course_results = {}
    query_latency = 0.0
    rerank_latency = 0.0
    for course in ("Starter", "Main", "Dessert"):
        query = course_queries[course]
        search_query = f"{query} {COURSE_HINTS[course]}"
        started = time.perf_counter()
        candidates = bm25_search(search_query, top_k=candidates_per_course)
        query_latency += time.perf_counter() - started
        course_candidates = [item for item in candidates if classify_recipe(item) == course]
        if not course_candidates:
            course_candidates = candidates
        ranked, elapsed = hybrid_rerank(search_query, course_candidates, course=course, top_k=final_per_course)
        rerank_latency += elapsed
        for rank, item in enumerate(ranked, start=1):
            item["course_rank"] = rank
            item["source_id"] = f"{course[0]}{rank}"
            item["course_query"] = query
        course_results[course] = ranked
    return {
        "course_queries": course_queries,
        "course_results": course_results,
        "retrieval_latency": query_latency,
        "reranking_latency": rerank_latency,
        "total_sources": sum(len(items) for items in course_results.values()),
    }


def llm_enabled(api_key):
    """Whether optional hosted generation can be attempted."""
    return bool(str(api_key or "").strip())
