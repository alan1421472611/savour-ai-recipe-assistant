# Savour AI — Acceptance Report

Date: 2026-12-03

## Repository state

- Repository: alan1421472611/savour-ai-recipe-assistant
- Branch: main
- Verified code and audit commit: ad026eeb6e9df56ac2bf646d1eb581dc33c8c7b3
- Main branch protection: not enabled at the time of this check.

## Latest verified quality run

- GitHub Actions run: https://github.com/alan1421472611/savour-ai-recipe-assistant/actions/runs/46932797158
- Tested code commit: 8576f61807b5e5bcccc0ae764f662deaf7448f46
- Unit and app tests: 29 passed, 0 failed
- Ruff lint: passed
- Python syntax compilation: passed
- Golden retrieval evaluation (13 manually labelled queries): Accuracy@1 = 1.00, Hit Rate@3 = 1.00, MRR@3 = 1.00
- pip-audit: no known vulnerabilities found
- GitHub Actions: checkout@v7 and setup-python@v7 completed without Node.js 20 deprecation warnings

The commits after the tested code commit updated documentation and audit notes only.

## Automated scenarios covered

- Stopword removal and input validation
- Colon-, dash-, and suffix-labelled course parsing
- Comma-containing dish phrases and course-label word boundaries
- Course-specific BM25 retrieval and strict category filtering
- No cross-course fallback when a course has no evidence
- Conservative classification of unknown recipes
- Hybrid reranking and stopword-free matched terms
- 13 golden query/title pairs across Starter, Main, and Dessert
- Generated JSON schema contract
- Rejection of fabricated, cross-course, malformed, and title-mismatched citations
- No evidence means no invented dish
- BM25 index cache reuse
- Explicit opt-in required for public Groq generation, including a Streamlit form test proving a configured key is not used when opt-in is false
- Streamlit app initial render without configured secrets
- Streamlit form submission and retrieval without a Groq key

## Important deployment and external-service checks still outstanding

- The latest Streamlit Community Cloud deployment has not been independently confirmed in a browser. The app URL could not be opened from this audit environment.
- A live Groq request has not been made. No API key was supplied to this audit, and public generation is disabled by default.
- Mobile visual and cross-browser layout checks remain manual.
- The main branch is currently unprotected, so GitHub Actions checks are not enforced as required status checks. Enable branch protection / a ruleset in GitHub settings and require the Quality checks workflow before merging or pushing directly to main.

## Public demo scope

The hosted application uses 16 curated recipes embedded in the repository. It does not include the full 165,045-row coursework dataset.

## Manual final acceptance

1. Open https://savour-ai-recipe-assistant.streamlit.app/
2. Wait for the latest GitHub commit to finish deploying, then refresh.
3. Submit: "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake".
4. Confirm evidence is grouped into Starter, Main, Dessert and the expected top results are:
   - Starter: Classic Chicken Noodle Soup
   - Main: Chicken Alfredo Pasta
   - Dessert: Chocolate Fudge Cake
5. Confirm a course with no match remains empty instead of receiving another course's recipe.
6. Without GROQ_API_KEY, confirm retrieval works and the app explains configuration.
7. With GROQ_API_KEY but GROQ_PUBLIC_DEMO_ENABLED=false, confirm no Groq request is made.
8. Only if the owner intentionally accepts public quota use, set GROQ_PUBLIC_DEMO_ENABLED=true privately in Streamlit Secrets and verify one real Groq response. Check source IDs and exact dish titles before relying on generated summaries.
9. Inspect the app at desktop and mobile widths.
