"""Course-aware recipe retrieval, ranking, and grounded-output validation.

This module intentionally has no Streamlit or network dependency so core logic
can be tested deterministically in CI.
"""
import math
import re
import time
import heapq
from collections import Counter
from functools import lru_cache
from public_corpus import PUBLIC_RECIPES, is_public_recipe, public_recipe_copy

COURSES = ("Starter", "Main", "Dessert")

# No environment path, private loader or CSV dependency in public retrieval.
CURATED_RECIPES = [dict(item) for item in PUBLIC_RECIPES]
RECIPES = list(CURATED_RECIPES)
CORPUS_STATUS = {"mode": "public-original", "imported_records": 0, "error": None}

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
    "starter": "Starter",
    "appetizer": "Starter",
    "appetiser": "Starter",
    "first course": "Starter",
    "main": "Main",
    "main course": "Main",
    "main dish": "Main",
    "entree": "Main",
    "entrée": "Main",
    "dessert": "Dessert",
    "sweet course": "Dessert",
}
_ALIAS_PATTERN = re.compile(
    r"(?<![a-z])(" + "|".join(
        re.escape(alias)
        for alias in sorted(COURSE_ALIASES, key=len, reverse=True)
    ) + r")(?![a-z])",
    flags=re.IGNORECASE,
)

def tokens(text):
    """Lowercase English lexical tokens with generic prompt filler removed."""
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
        return False, "Please include at least one English ingredient, dish, or cuisine keyword."
    return True, ""

def extract_course_queries(prompt):
    """Parse colon-labelled, dash-labelled, and suffix-labelled course phrases.

    Examples:
      Starter: tomato soup; Main: mushroom risotto; Dessert: lemon cake
      tomato soup starter, mushroom risotto main, lemon cake dessert

    If a course is not explicitly named, its query falls back to the overall
    brief; course filtering still prevents cross-course evidence leakage.
    """
    text = re.sub(r"\s+", " ", str(prompt)).strip()
    matches = list(_ALIAS_PATTERN.finditer(text))
    base_query = " ".join(tokens(text))
    if not matches:
        return {course: base_query for course in COURSES}

    extracted = {course: [] for course in COURSES}
    for index, match in enumerate(matches):
        course = COURSE_ALIASES[match.group(0).casefold()]
        previous_end = matches[index - 1].end() if index else 0
        next_start = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        before = text[previous_end:match.start()]
        after = text[match.end():next_start]

        label_separator = re.match(r"\s*[:\-]\s*", after)
        if label_separator:
            phrase = after[label_separator.end():]
        else:
            phrase = before if tokens(before) else after

        cleaned = " ".join(tokens(phrase))
        if cleaned:
            extracted[course].append(cleaned)

    return {
        course: " ".join(dict.fromkeys(extracted[course])) if extracted[course] else base_query
        for course in COURSES
    }

def classify_recipe(recipe):
    """Return explicit recipe metadata; unknown records are not guessed as Main."""
    if not isinstance(recipe, dict):
        return None
    explicit_course = recipe.get("course")
    if explicit_course in COURSES:
        return explicit_course

    # Imported records must never be heuristically assigned a menu course.
    if "split" in recipe or "course" in recipe:
        return None

    # Conservative fallback for legacy records only. New corpus entries should
    # always declare their course explicitly.
    title = str(recipe.get("title", "")).casefold()
    if any(word in title for word in ("cake", "cheesecake", "crumble", "parfait")):
        return "Dessert"
    if any(word in title for word in ("soup", "salad", "prawn")):
        return "Starter"
    if any(word in title for word in ("chicken", "pasta", "risotto", "lasagna", "fried rice")):
        return "Main"
    return None

def _validate_top_k(top_k):
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer.")

@lru_cache(maxsize=4)
def _build_bm25_index(course):
    """Build immutable-per-process BM25 statistics once per corpus/course."""
    return _make_bm25_index(course, RECIPES)


def _make_bm25_index(course, recipes):
    if course is not None and course not in COURSES:
        raise ValueError(f"course must be one of {COURSES}.")
    corpus = tuple(
        public_recipe_copy(recipe) for recipe in recipes
        if is_public_recipe(recipe) and (course is None or classify_recipe(recipe) == course)
    )
    frequencies = tuple(
        Counter(tokens(item["title"] + " " + item["ingredients"] + " " + item["steps"]))
        for item in corpus
    )
    n_docs = len(corpus)
    avgdl = (
        sum(sum(freq.values()) for freq in frequencies) / n_docs
        if n_docs else 0.0
    )
    document_frequency = Counter(
        term for freq in frequencies for term in freq
    )
    postings = {}
    lengths = []
    for index, freq in enumerate(frequencies):
        lengths.append(sum(freq.values()))
        for term in freq:
            postings.setdefault(term, []).append(index)
    return corpus, frequencies, avgdl, document_frequency, postings, lengths

def clear_bm25_index_cache():
    """Clear cached corpus statistics after replacing the in-memory recipe corpus."""
    _build_bm25_index.cache_clear()

def bm25_index_cache_info():
    """Expose cache counters for diagnostics and deterministic tests."""
    return _build_bm25_index.cache_info()

def bm25_search(query, top_k=12, course=None, *, catalog=None):
    """BM25 over the full corpus or a strictly filtered, cached course corpus."""
    _validate_top_k(top_k)
    if course is not None and course not in COURSES:
        raise ValueError(f"course must be one of {COURSES}.")
    query_terms = list(dict.fromkeys(tokens(query)))
    if not query_terms:
        return []

    index = _build_bm25_index(course) if catalog is None else _make_bm25_index(course, catalog)
    corpus, frequencies, avgdl, document_frequency, postings, lengths = index
    if not corpus:
        return []

    n_docs = len(corpus)
    scored = []
    k1, b = 1.5, 0.75

    matching_ids = set()
    for term in query_terms:
        matching_ids.update(postings.get(term, ()))
    for index in sorted(matching_ids):
        recipe, term_frequencies = corpus[index], frequencies[index]
        doc_len = lengths[index]
        score = 0.0
        for term in query_terms:
            term_frequency = term_frequencies[term]
            if not term_frequency:
                continue
            df = document_frequency[term]
            inverse_document_frequency = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
            denominator = term_frequency + k1 * (
                1 - b + b * doc_len / max(avgdl, 1)
            )
            score += inverse_document_frequency * (
                term_frequency * (k1 + 1)
            ) / denominator
        if score > 0:
            scored.append({**recipe, "bm25_score": score})

    return heapq.nlargest(top_k, scored, key=lambda item: item["bm25_score"])


def hybrid_rerank(query, candidates, course, top_k=3):
    """Rerank only eligible course evidence using transparent lexical features."""
    _validate_top_k(top_k)
    if course not in COURSES:
        raise ValueError(f"course must be one of {COURSES}.")
    started = time.perf_counter()

    eligible = []
    for item in candidates:
        score = item.get("bm25_score") if isinstance(item, dict) else None
        if (
            isinstance(score, (int, float))
            and math.isfinite(score)
            and score > 0
            and is_public_recipe(item)
            and classify_recipe(item) == course
        ):
            eligible.append(item)

    if not eligible:
        return [], time.perf_counter() - started

    query_terms = set(tokens(query))
    bm25_values = [float(item["bm25_score"]) for item in eligible]
    low, high = min(bm25_values), max(bm25_values)
    ranked = []

    for item in eligible:
        document_terms = set(tokens(
            item["title"] + " " + item["ingredients"] + " " + item["steps"]
        ))
        title_terms = set(tokens(item["title"]))
        coverage = len(query_terms & document_terms) / max(len(query_terms), 1)
        title_match = len(query_terms & title_terms) / max(len(query_terms), 1)
        normalized_bm25 = (
            (float(item["bm25_score"]) - low) / (high - low)
            if high > low else 1.0
        )
        # Category is a hard eligibility constraint, not a score bonus.
        score = 0.50 * coverage + 0.30 * title_match + 0.20 * normalized_bm25
        ranked.append({
            **item,
            "course": course,
            "course_match": True,
            "rerank_score": score,
            "matched_terms": sorted(query_terms & document_terms),
        })

    ranked.sort(
        key=lambda item: (item["rerank_score"], item["bm25_score"]),
        reverse=True,
    )
    return ranked[:top_k], time.perf_counter() - started

def retrieve_menu(prompt, candidates_per_course=12, final_per_course=3, *, catalog=None):
    """Retrieve and rerank independent, strictly course-filtered evidence pools."""
    valid, message = validate_prompt(prompt)
    if not valid:
        raise ValueError(message)
    _validate_top_k(candidates_per_course)
    _validate_top_k(final_per_course)

    course_queries = extract_course_queries(prompt)
    course_results = {}
    query_latency = 0.0
    rerank_latency = 0.0

    for course in COURSES:
        query = course_queries[course]
        started = time.perf_counter()
        candidates = bm25_search(
            query,
            top_k=candidates_per_course,
            course=course,
            **({"catalog": catalog} if catalog is not None else {}),
        )
        query_latency += time.perf_counter() - started

        ranked, elapsed = hybrid_rerank(
            query,
            candidates,
            course=course,
            top_k=final_per_course,
        )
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

def validate_generated_menu(payload, course_results):
    """Reject malformed or cross-course model citations before anything is shown."""
    if not isinstance(payload, dict):
        return False, "The model response was not a JSON object."

    expected_keys = {course.casefold() for course in COURSES}
    if set(payload) != expected_keys:
        return False, "The model response did not contain exactly the three course fields."

    for course in COURSES:
        key = course.casefold()
        block = payload.get(key)
        if not isinstance(block, dict):
            return False, f"The {course} output was not an object."
        if set(block) != {"source_id", "dish", "summary", "why_it_matches"}:
            return False, f"The {course} output contained missing or unexpected fields."

        allowed = {
            item["source_id"]: item
            for item in course_results.get(course, [])
        }
        source_id = block.get("source_id")

        if not allowed:
            if source_id not in (None, ""):
                return False, f"The {course} output cited a source although no evidence exists."
            if any(str(block.get(field, "")).strip() for field in ("dish", "summary", "why_it_matches")):
                return False, f"The {course} output invented a dish without recipe evidence."
            continue

        if not isinstance(source_id, str) or source_id not in allowed:
            return False, f"The {course} output cited an unknown or cross-course source."

        source = allowed[source_id]
        dish = block.get("dish")
        summary = block.get("summary")
        reason = block.get("why_it_matches")
        if not isinstance(dish, str) or dish.strip().casefold() != source["title"].casefold():
            return False, f"The {course} dish title did not match its cited recipe."
        if not isinstance(summary, str) or not summary.strip() or len(summary) > 1200:
            return False, f"The {course} summary was missing or too long."
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 600:
            return False, f"The {course} match explanation was missing or too long."

    return True, ""

def llm_enabled(api_key):
    """Whether optional hosted generation can be attempted."""
    return bool(str(api_key or "").strip())


def menu_response_format():
    """Return Groq's strict structured-output contract for a three-course menu."""
    course_schema = {
        "type": "object",
        "properties": {
            "source_id": {"type": ["string", "null"]},
            "dish": {"type": "string"},
            "summary": {"type": "string"},
            "why_it_matches": {"type": "string"},
        },
        "required": ["source_id", "dish", "summary", "why_it_matches"],
        "additionalProperties": False,
    }
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "savour_ai_menu",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    course.casefold(): course_schema for course in COURSES
                },
                "required": [course.casefold() for course in COURSES],
                "additionalProperties": False,
            },
        },
    }


def groq_generation_enabled(api_key, public_demo_opt_in):
    """Require both a private API key and an explicit opt-in for public LLM usage."""
    enabled_value = str(public_demo_opt_in or "").strip().casefold()
    return llm_enabled(api_key) and enabled_value in {"true", "1", "yes"}

