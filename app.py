import math
import os
import re
import time
from collections import Counter

import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="Savour AI | Recipe Intelligence", page_icon="🍋", layout="wide")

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

STOP = {"the","and","for","with","from","into","your","are","you","that","this","dish","recipe","menu","course","please","make","suggest","create","three","threecourse"}
def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", str(text).lower()) if t not in STOP]

def expand_queries(query):
    q = query.lower()
    qs = []
    if "soup" in q: qs.append("soup starter")
    if "starter" in q and "soup" not in q: qs.append("starter appetizer")
    if "chicken" in q: qs.append("chicken main")
    if "pasta" in q: qs.append("pasta main")
    if "vegetarian" in q: qs.append("vegetarian vegetable")
    if "cake" in q or "dessert" in q: qs.append("cake dessert sweet")
    if "italian" in q: qs.append("Italian pasta")
    return qs or [query]

def bm25_search(query, top_k=10):
    q_terms = list(dict.fromkeys(tokens(query)))
    docs = [tokens(r["title"] + " " + r["ingredients"] + " " + r["steps"]) for r in RECIPES]
    n = len(docs)
    avgdl = sum(map(len, docs)) / max(n, 1)
    df = Counter(term for doc in docs for term in set(doc))
    scored = []
    k1, b = 1.5, 0.75
    for recipe, doc in zip(RECIPES, docs):
        tf = Counter(doc)
        dl = len(doc)
        score = 0.0
        for term in q_terms:
            freq = tf[term]
            if not freq: continue
            idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
            score += idf * (freq * (k1 + 1)) / (freq + k1 * (1 - b + b * dl / max(avgdl, 1)))
        if score > 0:
            scored.append({**recipe, "bm25_score": score})
    scored.sort(key=lambda x: x["bm25_score"], reverse=True)
    return scored[:top_k]

def hybrid_rerank(query, candidates, top_k=10):
    started = time.perf_counter()
    q_terms = set(tokens(query))
    if not candidates: return [], time.perf_counter() - started
    lo = min(x["bm25_score"] for x in candidates)
    hi = max(x["bm25_score"] for x in candidates)
    out = []
    for item in candidates:
        doc_terms = set(tokens(item["title"] + " " + item["ingredients"] + " " + item["steps"]))
        title_terms = set(tokens(item["title"]))
        coverage = len(q_terms & doc_terms) / max(len(q_terms), 1)
        title_match = len(q_terms & title_terms) / max(len(q_terms), 1)
        norm_bm25 = (item["bm25_score"] - lo) / (hi - lo) if hi > lo else 1.0
        score = 0.55 * coverage + 0.25 * title_match + 0.20 * norm_bm25
        out.append({**item, "rerank_score": score, "matched_terms": sorted(q_terms & doc_terms)})
    out.sort(key=lambda x: x["rerank_score"], reverse=True)
    return out[:top_k], time.perf_counter() - started

def get_secret(name, default=""):
    value = os.getenv(name, "").strip()
    if value: return value
    try: return str(st.secrets.get(name, default)).strip()
    except Exception: return default

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
.stApp{background:#fbfcfa;color:#17231f}.main .block-container{max-width:1180px;padding-top:1.5rem}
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
    top_k = st.slider("BM25 candidates", 3, 15, 10)
    final_k = st.slider("Final ranked sources", 3, 12, 8)
    st.markdown("---")
    st.caption("Retrieval: local BM25")
    st.caption("Reranking: hybrid lexical scoring")
    st.caption("Generation: Groq API (optional)")
    st.caption("Demo corpus: 16 curated recipes")

st.markdown('<div class="hero"><div style="color:#d8f36a;font-weight:700;letter-spacing:.12em">RECIPE INTELLIGENCE WORKSPACE</div><h1>Make every ingredient count.</h1><p>Turn a natural-language brief into a thoughtful menu, grounded in searchable recipe evidence.</p></div>', unsafe_allow_html=True)

c1,c2,c3,c4 = st.columns(4)
for col,label,value in [(c1,"Recipe records",str(len(RECIPES))),(c2,"First-stage retrieval","BM25"),(c3,"Second-stage ranker","Hybrid"),(c4,"LLM",get_secret("GROQ_MODEL","Llama 3.3"))]:
    with col: st.markdown(f'<div class="metric"><div class="muted">{label}</div><h3>{value}</h3></div>',unsafe_allow_html=True)

tab1,tab2,tab3 = st.tabs(["✨ Menu Studio","↗ How it works","ⓘ About this MVP"])
with tab1:
    st.markdown("### What are we cooking today?")
    st.caption("Describe ingredients, cuisine, dietary preferences, or the occasion.")
    with st.form("menu_form"):
        prompt = st.text_area("Your brief", value="Suggest a three-course dinner: chicken soup starter, chicken main dish, and chocolate cake dessert.", height=115)
        submitted = st.form_submit_button("Generate my menu →", type="primary", use_container_width=True)
    if submitted:
        if len(prompt.strip()) < 8:
            st.warning("Please add a little more detail.")
        else:
            started = time.perf_counter()
            queries = expand_queries(prompt)
            pool = []
            seen = set()
            for q in queries:
                for item in bm25_search(q, top_k=top_k):
                    if item["title"] not in seen:
                        pool.append(item); seen.add(item["title"])
            ranked, rerank_time = hybrid_rerank(" ".join([prompt] + queries), pool, top_k=final_k)
            retrieval_time = time.perf_counter() - started - rerank_time
            generated = None
            api_key = get_secret("GROQ_API_KEY")
            if api_key and ranked:
                try:
                    client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
                    evidence = "\n\n".join([f"[Source {i}] {x['title']}\nIngredients: {x['ingredients']}\nSteps: {x['steps']}" for i,x in enumerate(ranked,1)])
                    completion = client.chat.completions.create(
                        model=get_secret("GROQ_MODEL","llama-3.3-70b-versatile"),
                        messages=[
                            {"role":"system","content":"You are a careful menu designer. Ground every dish in the supplied recipe evidence. Never invent source titles. Be transparent when a dietary constraint is not verified."},
                            {"role":"user","content":f"User request: {prompt}\n\nRetrieved recipe evidence:\n{evidence}\n\nCreate a concise three-course menu with Starter, Main and Dessert. For each, give dish name, source title, preparation summary and why it matches. Cite [Source N]."}
                        ],
                        temperature=0.3,
                        max_tokens=900,
                    )
                    generated = completion.choices[0].message.content
                except Exception as exc:
                    st.error("Groq generation failed. Check the API key, model name and quota.")
                    st.caption(str(exc)[:300])
            st.session_state["result"] = {"queries":queries,"ranked":ranked,"generated":generated,"retrieval_time":retrieval_time,"rerank_time":rerank_time}
    result = st.session_state.get("result")
    if result:
        st.markdown("---")
        a,b,c = st.columns(3)
        a.metric("Retrieved sources",len(result["ranked"]))
        b.metric("BM25 search",f'{result["retrieval_time"]:.4f}s')
        c.metric("Hybrid reranking",f'{result["rerank_time"]:.4f}s')
        if result["generated"]:
            st.markdown("### 🍽️ Recommended three-course menu")
            st.markdown(result["generated"])
        else:
            st.info("Search and reranking completed. Add GROQ_API_KEY in Streamlit Secrets to enable AI menu generation.")
        with st.expander("View query rewriting"):
            for q in result["queries"]: st.write("• "+q)
        st.markdown("### Recipe evidence")
        for i,item in enumerate(result["ranked"],1):
            with st.expander(f"#{i} · {item['title']}"):
                x,y = st.columns(2)
                x.metric("Hybrid score",f"{item['rerank_score']:.3f}")
                y.metric("BM25 score",f"{item['bm25_score']:.3f}")
                st.caption("Matched terms: "+(", ".join(item["matched_terms"]) or "none"))
                st.write("**Ingredients**")
                st.write(item["ingredients"])
                st.write("**Preparation**")
                st.write(item["steps"])
with tab2:
    st.markdown("### From brief to menu in four stages")
    for n,title,desc in [
        ("01","Understand the brief","The user describes ingredients, cuisine, courses and dietary preferences."),
        ("02","Retrieve candidates","Rule-based query expansion creates focused searches; BM25 retrieves candidates."),
        ("03","Rerank evidence","A hybrid lexical score combines query-term coverage, title match and normalized BM25."),
        ("04","Generate with sources","Groq LLM optionally converts retrieved evidence into a grounded menu with source labels."),
    ]:
        st.markdown(f"**{n} · {title}**  \n{desc}")
        st.markdown("---")
    st.info("The reranker is deterministic and lexical. It is not a neural cross-encoder.")
with tab3:
    st.markdown("### A portfolio-ready RAG prototype")
    st.write("Savour AI demonstrates a compact retrieval-augmented generation workflow: query expansion, BM25 retrieval, hybrid reranking and optional LLM generation.")
    st.write(f"**Corpus:** {len(RECIPES)} curated demonstration recipes.")
    st.write("**Limitations:** English-language sample corpus; no user accounts, saved history, nutrition validation or allergy guarantees. Always verify allergens and food safety.")
st.caption("SAVOUR AI · Portfolio MVP · Verify allergens and food safety before cooking.")
