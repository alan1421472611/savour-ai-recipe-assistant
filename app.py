import os
import streamlit as st
from openai import OpenAI

from recipe_logic import RECIPES, retrieve_menu, validate_prompt, llm_enabled

st.set_page_config(page_title="Savour AI | Recipe Intelligence", page_icon="🍋", layout="wide")

def get_secret(name, default=""):
    value = os.getenv(name, "").strip()
    if value:
        return value
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return default

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
.stApp{background:#fbfcfa;color:#17231f}.main .block-container{max-width:1180px;padding-top:1.5rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#f2f6ef}.hero{background:#17231f;border-radius:22px;padding:34px;color:white;margin:10px 0 22px}
.hero h1{font-family:'Playfair Display',serif;color:white;font-size:2.7rem;margin:0}.hero p{color:#d6dfd8;max-width:680px}
.metric{background:white;border:1px solid #e7ece7;border-radius:14px;padding:15px}.muted{color:#718078}
.stButton>button[kind="primary"]{background:#d8f36a;color:#17231f;border:0;border-radius:10px;font-weight:700}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🍋 savour.ai")
    st.caption("Recipe Intelligence Workspace")
    st.markdown("---")
    candidates_per_course = st.slider("BM25 candidates per course", 3, 16, 12)
    final_per_course = st.slider("Final sources per course", 1, 3, 2)
    st.markdown("---")
    st.caption("Retrieval: BM25")
    st.caption("Reranking: course-aware hybrid")
    st.caption("Generation: Groq API (optional)")
    st.caption(f"Demo corpus: {len(RECIPES)} curated recipes")

st.markdown(
    '<div class="hero"><div style="color:#d8f36a;font-weight:700;letter-spacing:.12em">RECIPE INTELLIGENCE WORKSPACE</div><h1>Make every ingredient count.</h1><p>Turn a natural-language brief into a balanced menu, grounded in course-specific recipe evidence.</p></div>',
    unsafe_allow_html=True,
)

c1, c2, c3, c4 = st.columns(4)
for col, label, value in [
    (c1, "Recipe records", str(len(RECIPES))),
    (c2, "First-stage retrieval", "BM25"),
    (c3, "Second-stage ranker", "Course-aware hybrid"),
    (c4, "LLM", get_secret("GROQ_MODEL", "Optional")),
]:
    with col:
        st.markdown(f'<div class="metric"><div class="muted">{label}</div><h3>{value}</h3></div>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["✨ Menu Studio", "↗ How it works", "ⓘ About this MVP"])
with tab1:
    st.markdown("### What are we cooking today?")
    st.caption("Describe the dishes you want for each course. Use inline labels or Starter:, Main:, Dessert:.")
    with st.form("menu_form"):
        prompt = st.text_area(
            "Your brief",
            value="Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake",
            height=125,
            max_chars=1200,
        )
        submitted = st.form_submit_button("Generate my menu →", type="primary", use_container_width=True)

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
                    )
                generated = None
                api_key = get_secret("GROQ_API_KEY")
                if llm_enabled(api_key) and result["total_sources"]:
                    try:
                        client = OpenAI(
                            api_key=api_key,
                            base_url="https://api.groq.com/openai/v1",
                            timeout=30.0,
                            max_retries=1,
                        )
                        evidence_parts = []
                        for course in ("Starter", "Main", "Dessert"):
                            for item in result["course_results"][course]:
                                evidence_parts.append(
                                    f"[{item['source_id']}] Course: {course}\n"
                                    f"Title: {item['title']}\n"
                                    f"Ingredients: {item['ingredients']}\n"
                                    f"Preparation: {item['steps']}"
                                )
                        evidence = "\n\n".join(evidence_parts)
                        completion = client.chat.completions.create(
                            model=get_secret("GROQ_MODEL", "llama-3.3-70b-versatile"),
                            messages=[
                                {
                                    "role": "system",
                                    "content": (
                                        "You are a careful menu designer. Use only the provided "
                                        "course-matched recipe evidence. Do not cite a source under "
                                        "a different course. Do not invent source titles or source IDs. "
                                        "If a course has no evidence, say so."
                                    ),
                                },
                                {
                                    "role": "user",
                                    "content": (
                                        f"User request:\n{prompt}\n\nEvidence grouped by course:\n"
                                        f"{evidence}\n\nCreate a concise menu with Starter, Main, "
                                        "and Dessert. For each course, state the dish, source title, "
                                        "short preparation summary, why it matches, and cite the exact "
                                        "source ID in square brackets, e.g. [S1], [M1], [D1]."
                                    ),
                                },
                            ],
                            temperature=0.2,
                            max_tokens=1000,
                        )
                        generated = completion.choices[0].message.content
                    except Exception:
                        st.error("Groq generation failed. Check the private API configuration, model availability, and quota.")
                st.session_state["result"] = {"retrieval": result, "generated": generated}
            except Exception as exc:
                st.error("The menu request could not be processed. Please try a more specific brief.")
                st.caption(str(exc)[:240])

    saved = st.session_state.get("result")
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
            st.markdown(saved["generated"])
        else:
            st.info("BM25 retrieval and course-aware reranking are available. Add GROQ_API_KEY in Streamlit App Settings → Secrets to enable LLM menu generation.")

        st.markdown("### Course-specific recipe evidence")
        course_icons = {"Starter": "🥣", "Main": "🍝", "Dessert": "🍰"}
        for course in ("Starter", "Main", "Dessert"):
            items = result["course_results"][course]
            st.markdown(f"#### {course_icons[course]} {course}")
            if not items:
                st.warning(f"No reliable {course.lower()} evidence found for this request.")
                continue
            for item in items:
                with st.expander(f"{item['source_id']} · {item['title']}"):
                    left, right, fit = st.columns(3)
                    left.metric("Hybrid score", f"{item['rerank_score']:.3f}")
                    right.metric("BM25 score", f"{item['bm25_score']:.3f}")
                    fit.metric("Course match", "Yes" if item["course_match"] else "Fallback")
                    st.caption("Matched terms: " + (", ".join(item["matched_terms"]) or "none"))
                    st.write("**Ingredients**")
                    st.write(item["ingredients"])
                    st.write("**Preparation**")
                    st.write(item["steps"])
        with st.expander("View course query rewriting"):
            for course, query in result["course_queries"].items():
                st.write(f"**{course}:** {query}")

with tab2:
    st.markdown("### From brief to balanced menu")
    steps = [
        ("01", "Parse course intent", "Extract Starter, Main, and Dessert phrases from inline or colon-labelled requests."),
        ("02", "Retrieve candidates", "Run BM25 separately for each course-specific query."),
        ("03", "Rerank within course", "Combine lexical coverage, title match, normalized BM25, and course-category match."),
        ("04", "Generate with evidence", "Optionally call Groq using source IDs grouped by course, so citations remain traceable."),
    ]
    for number, title, description in steps:
        st.markdown(f"**{number} · {title}**  \n{description}")
        st.markdown("---")
    st.info("Hybrid scores are ranking signals, not probabilities. This MVP uses a transparent lexical reranker, not a neural cross-encoder.")

with tab3:
    st.markdown("### Portfolio MVP")
    st.write(
        "Savour AI demonstrates course-aware retrieval-augmented menu generation: intent parsing, "
        "BM25 candidate retrieval, hybrid reranking, and optional Groq generation."
    )
    st.write(f"**Corpus:** {len(RECIPES)} curated demonstration recipes, embedded in the repository.")
    st.write("**Not the full coursework dataset:** the 165,045-row source dataset is not included in this hosted demo.")
    st.write("**Limitations:** English prompts, no user accounts or saved history, no nutrition validation, and no allergy or medical-diet guarantees.")
    st.write("Always verify allergens, dietary claims, and food safety before cooking.")

st.caption("SAVOUR AI · Portfolio MVP · Verify allergens and food safety before cooking.")
