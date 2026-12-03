# Savour AI — Course-aware Recipe Intelligence

A portfolio MVP demonstrating course-aware retrieval-augmented menu generation.

## Features
- Parses course phrases in colon-labelled, dash-labelled, and suffix-labelled prompts.
- Removes common English stopwords and generic prompt filler before retrieval.
- Runs BM25 over a separately filtered Starter, Main, and Dessert corpus. A result from another course is never used as a fallback.
- Applies a transparent second-stage lexical reranker using query coverage, title match, and normalized BM25.
- Displays course-specific evidence and separate BM25 / hybrid ranking scores.
- Optionally generates a grounded menu through Groq Structured Outputs.
- Validates the generated JSON structure, course-specific source ID, and exact recipe title before displaying model output.
- Works without an API key for retrieval and reranking.

## Hosted corpus and scope
The default fallback contains **16 curated demonstration recipes**. The audited external CSVs total 165,045 rows; 76,127 train candidates survive conservative split isolation and deduplication before seed-title exclusion. The user reports the data was provided by their school for coursework, but the exact course data-use notice and original dataset terms have not yet been verified. The data is **not activated or redistributed**. No corpus expansion or updated live deployment is claimed.

See [data audit](DATA_AUDIT_REPORT.md) and [reproducible ingestion](DATA_PIPELINE.md). A reviewed, checksum-validated train-only bundle can expand retrieval through `SAVOUR_CORPUS_DIR` after rights review. External records appear as titles only in Recipe search, never expose source recipe text, and cannot be sent to Groq. Unlabelled recipes stay out of course menus. Raw CSVs and private bundles are ignored by Git.

## Architecture
1. Input validation and course-intent extraction (recipe_logic.py).
2. Stopword-filtered query construction.
3. Independent BM25 retrieval over each course's own recipe subset, with cached corpus token frequencies and document-frequency statistics for repeat queries.
4. Course-aware lexical reranking:
   - 50% query-term coverage
   - 30% title-term match
   - 20% normalized BM25 score
5. Optional Groq generation with strict JSON schema output.
6. Post-generation validation: every source ID must exist in the matching course, and the generated dish title must exactly match that source's title. If a course has no evidence, the model must return a null source ID and the UI will not invent a dish.

Hybrid scores are ranking signals, **not probabilities or accuracy percentages**. The reranker is deterministic and lexical, not a neural cross-encoder. The generated summary is still model-written prose; citation and title checks do not prove every sentence is factually correct, so review it before relying on it.

## Run locally
Python 3.10+ recommended.

~~~bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
~~~

## Configure Groq (optional)
Copy .streamlit/secrets.example.toml to .streamlit/secrets.toml locally, replace the placeholder key, and never commit the real secrets.toml file:

~~~toml
GROQ_API_KEY = "your-new-key"
GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_PUBLIC_DEMO_ENABLED = "false"
~~~

For Streamlit Community Cloud, open App settings → Secrets and add the same TOML values. Do not send API keys through chat or place them in source files. If an old key was exposed, revoke it and use a newly generated key.

The default model is openai/gpt-oss-120b, which supports Groq strict structured outputs. The former default llama-3.3-70b-versatile was deprecated for free/developer usage with a shutdown date of 16 August 2026. If a legacy model is configured, the app falls back to the current default.

Public Groq generation is disabled by default, even when an API key is present. Set GROQ_PUBLIC_DEMO_ENABLED = "true" only when you intentionally want anyone who can access the app to consume your Groq quota. This demo has no global authentication or global request-rate limiter, so use a key with appropriate limits and monitor usage. If the opt-in remains false, BM25 and reranking still work without an LLM call.

## Tests and quality checks
Run the independent logic tests:

~~~
python -m unittest discover -s tests -v
python retrieval_eval.py
~~~

The GitHub Actions quality workflow runs:
- Ruff lint checks
- Python syntax compilation
- Unit and regression tests, including Streamlit app smoke and form-submission tests
- A 13-query development regression set covering Starter, Main, and Dessert (not held-out dataset accuracy)
- pip-audit dependency vulnerability scanning

Dependabot checks Python dependencies and GitHub Actions weekly.

See AUDIT_REPORT.md for the deep technical review and prioritized remaining gaps, and ACCEPTANCE_REPORT.md for verified checks and manual deployment acceptance steps.

## Acceptance checklist
- [ ] App loads from the deployed Streamlit URL.
- [ ] Blank, too-short, overlong, and non-English-only prompts receive clear validation feedback.
- [ ] Colon-, dash-, and suffix-labelled course phrases are parsed correctly.
- [ ] The sample brief returns:
  - Starter: Classic Chicken Noodle Soup
  - Main: Chicken Alfredo Pasta
  - Dessert: Chocolate Fudge Cake
- [ ] Each course retrieves only recipes carrying that course's metadata.
- [ ] A course with no matching recipe stays empty; it never receives another course's result.
- [ ] Generic stopwords such as a do not appear in matched terms.
- [ ] Hybrid scores and BM25 scores are displayed separately.
- [ ] Without a Groq key, retrieval still works and the app explains how to configure generation.
- [ ] With a Groq key but without GROQ_PUBLIC_DEMO_ENABLED, the app does not call Groq.
- [ ] With both a key and explicit public opt-in, Groq generation is attempted.
- [ ] With Groq configured, strict JSON output is validated against the source IDs and exact recipe titles for each course.
- [ ] Groq errors and malformed citations do not replace verified retrieval evidence.
- [ ] Streamlit Cloud deployment completes without startup errors.
- [ ] Browser visual and mobile interaction checks are completed manually.

## Deployment
Deploy app.py from the repository root on Streamlit Community Cloud. Keep requirements.txt at the repository root. Configure secrets through Streamlit App Settings. Commits to the connected GitHub branch trigger app updates automatically.

## Limitations
- English-language, curated 16-recipe demonstration corpus.
- No authentication, user profiles, persistence, or payments.
- No nutrition calculation, allergen verification, or medical dietary advice.
- Recipe classification is explicit metadata in this curated corpus; future imported datasets need their own reliable course labels.
- The reranker is lexical, not a learned cross-encoder; no retrieval-quality benchmark against human relevance labels has been run.
- Source ID/title validation prevents cross-course and fabricated-source citations, but does not semantically verify every generated summary sentence.
