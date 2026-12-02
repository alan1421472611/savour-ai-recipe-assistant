# Savour AI — Course-aware Recipe Intelligence

A portfolio MVP demonstrating course-aware retrieval-augmented menu generation.

## Features
- Parses inline and colon-labelled Starter, Main, and Dessert requests.
- Removes common English stopwords and generic prompt filler before retrieval.
- Runs a separate BM25 candidate search for each course.
- Applies a transparent second-stage hybrid lexical reranker using lexical coverage, title match, normalized BM25, and course-category fit.
- Displays evidence grouped by course with BM25 and hybrid scores.
- Optionally generates a grounded menu through the Groq OpenAI-compatible API, with course-specific source IDs.
- Works without an API key for retrieval and reranking.

## Hosted corpus and scope
The hosted demo contains **16 curated demonstration recipes** embedded in recipe_logic.py. It does **not** contain the full 165,045-row coursework dataset. This keeps the public demo small and self-contained.

## Architecture
1. Input validation and course-intent extraction (recipe_logic.py).
2. Stopword-filtered lexical query construction.
3. Independent BM25 candidate retrieval for each course.
4. Course-aware hybrid reranking:
   - 42% query-term coverage
   - 20% title-term match
   - 13% normalized BM25 score
   - 25% course-category match
5. Optional Groq generation from grouped evidence with source IDs [S1], [M1], [D1].

Hybrid scores are ranking signals, **not probabilities or accuracy percentages**. The reranker is deterministic and lexical, not a neural cross-encoder.

## Run locally
Python 3.10+ recommended.

~~~bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
~~~

## Configure Groq (optional)
Create .streamlit/secrets.toml locally; never commit this file:

~~~toml
GROQ_API_KEY = "your-new-key"
GROQ_MODEL = "llama-3.3-70b-versatile"
~~~

For Streamlit Community Cloud, open App settings → Secrets and add the same TOML values. Do not send API keys through chat or place them in source files. If an old key was exposed in a notebook, revoke it and use a newly generated key.

Without GROQ_API_KEY, BM25 and reranking still work; AI-generated prose is disabled.

## Tests
Run independent logic tests without requiring Streamlit or an API key:

~~~bash
python -m unittest discover -s tests -v
~~~

A GitHub Actions workflow runs the same tests on pushes and pull requests.

## Acceptance checklist
- [ ] App loads from the deployed Streamlit URL.
- [ ] Blank and too-short prompts show validation messages.
- [ ] Prompt: Suggest a three-course dinner: chicken soup starter, Italian chicken pasta main dish, and chocolate cake dessert.
- [ ] Starter top result: Classic Chicken Noodle Soup.
- [ ] Main top result: Chicken Alfredo Pasta.
- [ ] Dessert top result: Chocolate Fudge Cake.
- [ ] Each course has its own evidence list and score display.
- [ ] Generic stopwords such as a do not appear in matched terms.
- [ ] Hybrid scores and BM25 scores are displayed separately.
- [ ] Without a Groq key, retrieval still works and the app explains how to enable generation.
- [ ] With a valid Groq key, generated source IDs map to the correct course evidence.
- [ ] Streamlit Cloud deployment completes without startup errors.

## Deployment
Deploy app.py from the repository root on Streamlit Community Cloud. Keep requirements.txt at the repository root. Configure secrets through Streamlit App Settings. Commits to the connected GitHub branch trigger app updates automatically.

## Limitations
- English-language, curated 16-recipe demonstration corpus.
- No authentication, user profiles, persistence, or payments.
- No nutrition calculation, allergen verification, or medical dietary advice.
- Recipe classification is rule-based and the hybrid reranker is lexical.
