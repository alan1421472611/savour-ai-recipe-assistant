import os
from html import escape

import streamlit as st
from generation import generate_grounded_menu
from postgres_catalog import load_catalog
from public_corpus import is_public_recipe

from recipe_logic import (
    COURSES,
    RECIPES,
    CORPUS_STATUS,
    bm25_search,
    llm_enabled,
    groq_generation_enabled,
    retrieve_menu,
    validate_prompt,
)

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEPRECATED_GROQ_MODELS = {"llama-3.3-70b-versatile", "llama-3.1-8b-instant"}
COURSE_KEYS = {course: course.casefold() for course in COURSES}

st.set_page_config(page_title="Savour AI | Recipe Intelligence", page_icon="🍋", layout="wide")


def get_secret(name, default=""):
    value = os.getenv(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default


def get_groq_model():
    configured = get_secret("GROQ_MODEL", DEFAULT_GROQ_MODEL)
    return DEFAULT_GROQ_MODEL if configured in DEPRECATED_GROQ_MODELS else configured



@st.cache_data(ttl=60, max_entries=2, show_spinner=False)
def load_cloud_catalog(dsn):
    return load_catalog(dsn)


catalog_dsn = get_secret("SAVOUR_RECIPE_DB_URL")
catalog = None
if catalog_dsn:
    try:
        catalog = load_cloud_catalog(catalog_dsn)
    except Exception:
        st.error("The approved recipe database is unavailable. Please try again later.")
        st.stop()


st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
.stApp{background:#fbfcfa;color:#17231f}.main .block-container{max-width:1180px;padding-top:1.5rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#f2f6ef}.hero{background:#17231f;border-radius:22px;padding:34px;color:white;margin:10px 0 22px}
.hero h1{font-family:'Playfair Display',serif;color:white;font-size:2.7rem;margin:0}.hero p{color:#d6dfd8;max-width:680px}
.metric-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:14px;margin-bottom:18px}
.metric{background:white;border:1px solid #e7ece7;border-radius:14px;padding:15px;min-width:0}
.metric h3{font-size:1.15rem;line-height:1.4;overflow-wrap:anywhere;word-break:normal;margin-top:8px}.muted{color:#718078}
.stButton>button[kind="primary"]{background:#d8f36a;color:#17231f;border:0;border-radius:10px;font-weight:700}
</style>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## 🍋 savour.ai")
    st.caption("Recipe Intelligence Workspace")
    st.markdown("---")
    candidates_per_course = st.slider("BM25 candidates per course", 3, 16, 12)
    final_per_course = st.slider("Final sources per course", 1, 3, 2)
    st.markdown("---")
    st.caption("Retrieval: course-filtered BM25")
    st.caption("Reranking: lexical hybrid")
    st.caption("Generation: Groq Structured Outputs")
    st.caption(f"Corpus: {len(RECIPES)} project-original public recipes")

if CORPUS_STATUS["error"]:
    st.warning(CORPUS_STATUS["error"])

st.markdown(
    '<div class="hero"><div style="color:#d8f36a;font-weight:700;letter-spacing:.12em">RECIPE INTELLIGENCE WORKSPACE</div><h1>Make every ingredient count.</h1><p>Turn a natural-language brief into a balanced menu, grounded in course-specific recipe evidence.</p></div>',
    unsafe_allow_html=True,
)

metrics = [
    ("Recipe records", str(len(RECIPES if catalog is None else catalog))),
    ("First-stage retrieval", "Course-filtered BM25"),
    ("Second-stage ranker", "Hybrid lexical"),
    ("LLM", get_groq_model()),
]
st.markdown(
    '<div class="metric-grid">' + "".join(
        f'<div class="metric"><div class="muted">{escape(label)}</div><h3>{escape(value)}</h3></div>'
        for label, value in metrics
    ) + "</div>",
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4 = st.tabs(["✨ Menu Studio", "↗ How it works", "ⓘ About this MVP", "Recipe search"])

with tab1:
    st.markdown("### What are we cooking today?")
    st.caption(
        "Describe the dishes you want for each course. Use inline labels or "
        "Starter:, Main:, Dessert:."
    )
    st.caption(
        "If public Groq generation is enabled by the app owner, your brief and the "
        "curated recipe evidence will be sent to Groq. Do not enter personal or sensitive data."
    )
    with st.form("menu_form"):
        prompt = st.text_area(
            "Your brief",
            value="Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake",
            height=125,
            max_chars=1200,
        )
        submitted = st.form_submit_button(
            "Generate my menu →",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        valid, message = validate_prompt(prompt)
        if not valid:
            st.warning(message)
            st.session_state.pop("result", None)
        else:
            try:
                with st.spinner("Retrieving course-specific recipes and reranking evidence..."):
                    result = retrieve_menu(
                        prompt,
                        candidates_per_course=candidates_per_course,
                        final_per_course=final_per_course,
                        **({"catalog": catalog} if catalog is not None else {}),
                    )

                generated = None
                generation_error = None
                api_key = get_secret("GROQ_API_KEY")
                llm_configured = llm_enabled(api_key)
                public_demo_opt_in = get_secret("GROQ_PUBLIC_DEMO_ENABLED", "false")
                generation_enabled = groq_generation_enabled(api_key, public_demo_opt_in)
                model = get_groq_model()
                if generation_enabled and result["total_sources"]:
                    try:
                        generated = generate_grounded_menu(
                            prompt,
                            result["course_results"],
                            api_key,
                            model,
                            public_demo_enabled=generation_enabled,
                        )
                    except Exception:
                        generation_error = (
                            "AI generation was unavailable or its citations failed validation. "
                            "The verified retrieval evidence is still available below."
                        )

                st.session_state["result"] = {
                    "retrieval": result,
                    "generated": generated,
                    "generation_error": generation_error,
                    "llm_configured": llm_configured,
                    "generation_enabled": generation_enabled,
                }
            except ValueError as exc:
                st.warning(str(exc))
                st.session_state.pop("result", None)
            except Exception:
                st.error(
                    "The menu request could not be processed. Please try again with a more specific brief."
                )
                st.session_state.pop("result", None)

    saved = st.session_state.get("result")
    if saved and any(
        not is_public_recipe(item)
        for items in saved["retrieval"]["course_results"].values() for item in items
    ):
        st.session_state.pop("result", None)
        saved = None
    if saved:
        result = saved["retrieval"]
        st.markdown("---")
        st.markdown("### Retrieval performance")
        a, b, c = st.columns(3)
        a.metric("Course evidence", result["total_sources"])
        b.metric("BM25 search", f'{result["retrieval_latency"]:.4f}s')
        c.metric("Hybrid reranking", f'{result["reranking_latency"]:.4f}s')

        if saved["generated"]:
            st.markdown("### 🍽️ AI-generated menu")
            for course in COURSES:
                block = saved["generated"][COURSE_KEYS[course]]
                st.markdown(f"#### {course}")
                if not block["source_id"]:
                    st.info(f"No reliable {course.lower()} evidence was found. No dish was generated.")
                    continue
                source = next(
                    item
                    for item in result["course_results"][course]
                    if item["source_id"] == block["source_id"]
                )
                st.markdown(f"**{source['title']}** · Source {source['source_id']}")
                st.write(block["summary"])
                st.caption(block["why_it_matches"])
        elif saved["generation_error"]:
            st.warning(saved["generation_error"])
        elif not result["total_sources"]:
            st.info("No recipe evidence was retrieved, so the LLM was not called. Try a different brief.")
        elif not saved["llm_configured"]:
            st.info(
                "Public recipe retrieval is ready. Optional AI generation is currently unavailable."
            )
        elif not saved["generation_enabled"]:
            st.info(
                "Groq generation is disabled by default to protect the app owner from "
                "unexpected public API usage. You can still explore the recipe evidence below."
            )
        else:
            st.info("AI generation was not run for this request.")

        st.markdown("### Course-specific recipe evidence")
        course_icons = {"Starter": "🥣", "Main": "🍝", "Dessert": "🍰"}
        for course in COURSES:
            items = result["course_results"][course]
            st.markdown(f"#### {course_icons[course]} {course}")
            if not items:
                st.warning(
                    f"No matching {course.lower()} evidence was found. "
                    "The system will not substitute a recipe from another course."
                )
                continue
            for item in items:
                with st.expander(f"{item['source_id']} · {item['title']}"):
                    left, right = st.columns(2)
                    left.metric("Hybrid score", f"{item['rerank_score']:.3f}")
                    right.metric("BM25 score", f"{item['bm25_score']:.3f}")
                    st.caption("Matched terms: " + (", ".join(item["matched_terms"]) or "none"))
                    st.write("**Ingredients**")
                    st.write(item["ingredients"])
                    st.write("**Preparation sketch**")
                    st.write(item["steps"])
                    st.caption(item["attribution"] + " · " + item["license"])

        with st.expander("View course query parsing"):
            for course, query in result["course_queries"].items():
                st.write(f"**{course}:** {query}")

with tab2:
    st.markdown("### From brief to balanced menu")
    steps = [
        ("01", "Parse course intent", "Extract course phrases from colon-, dash-, and suffix-labelled requests."),
        ("02", "Retrieve candidates", "Run BM25 over a course-filtered corpus for each course."),
        ("03", "Rerank within course", "Combine query coverage, title match, and normalized BM25."),
        ("04", "Validate generated output", "Use Groq strict JSON schema and verify every source ID and dish title against the correct course evidence."),
    ]
    for number, title, description in steps:
        st.markdown(f"**{number} · {title}**  \n{description}")
        st.markdown("---")
    st.info(
        "Hybrid scores are ranking signals, not probabilities. The reranker is a transparent "
        "lexical model, not a neural cross-encoder."
    )

with tab3:
    st.markdown("### Portfolio MVP")
    st.write(
        "Savour AI demonstrates course-aware retrieval-augmented menu generation: "
        "intent parsing, BM25 candidate retrieval, hybrid reranking, and optional Groq generation."
    )
    st.write(f"**Corpus:** {len(RECIPES)} project-original public recipe sketches (CC0-1.0).")
    st.write(
        "Recipe text was newly authored for Savour AI with AI assistance. "
        "School coursework data is private/offline and is unavailable to this demo or Groq."
    )
    st.markdown(
        "[Corpus provenance and permissions](https://github.com/alan1421472611/savour-ai-recipe-assistant/blob/codex/safe-recipe-ingestion/PUBLIC_CORPUS.md)"
    )
    st.write(
        "**Limitations:** English prompts, no user accounts or saved history, no nutrition "
        "validation, and no allergy or medical-diet guarantees."
    )
    st.write("Always verify allergens, dietary claims, and food safety before cooking.")

with tab4:
    st.markdown("### Search public demo recipes")
    st.caption("Only project-original public recipes are searched. This search does not call an AI service.")
    with st.form("recipe_search_form"):
        query = st.text_input("Ingredients or dish", max_chars=240)
        search_submitted = st.form_submit_button("Search recipes")
    if search_submitted and query.strip():
        matches = bm25_search(query, top_k=10, catalog=catalog)
        if not matches:
            st.info("No matching recipe evidence was found.")
        for item in matches:
            with st.expander(item["title"]):
                st.caption("Course: " + (item.get("course") or "Unlabelled"))
                st.text(item["ingredients"])
                st.text(item["steps"])
                st.caption(item["attribution"] + " · " + item["license"])


st.caption("SAVOUR AI · Portfolio MVP · Verify allergens and food safety before cooking.")

