# Savour AI — Recipe Intelligence

A portfolio MVP demonstrating retrieval-augmented menu generation.

## What it does
- Accepts a natural-language menu brief.
- Expands the brief into course-specific search queries.
- Retrieves candidate recipes with a transparent BM25 implementation.
- Applies a second-stage hybrid lexical reranker (query coverage + title match + normalized BM25).
- Optionally generates a grounded three-course menu with a Groq-hosted model.
- Displays retrieved evidence and ranking scores.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Configure Groq
Create `.streamlit/secrets.toml` locally (never commit it):
```toml
GROQ_API_KEY = "your-new-key"
GROQ_MODEL = "llama-3.3-70b-versatile"
```

For Streamlit Community Cloud, add the same values in App settings → Secrets.

## Dataset note
This repository starts with a small, curated demonstration corpus embedded in `app.py` so the public demo can deploy without a large data upload. It is a prototype corpus, not the full 165,045-row coursework dataset. The full dataset can be connected later through a private storage or downloadable data source.

## Current limitations
- English-language sample recipes only.
- The reranker is deterministic and lexical, not a neural cross-encoder.
- No user accounts, saved history, payments, nutrition validation, or allergy guarantees.
- Verify allergens, dietary claims, and food safety before cooking.

## Deployment
Deploy this repository from https://share.streamlit.io/ with entrypoint `app.py`. Add the Groq key through Streamlit Secrets. Do not commit API keys or passwords.
