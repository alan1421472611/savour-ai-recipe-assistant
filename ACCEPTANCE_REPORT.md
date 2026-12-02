# Savour AI — Acceptance Report

Date: 2026-12-02

## Build and automated verification

- GitHub branch: main
- Latest application commit: ea97262ad21dc5d7cad1f116dfd85833f74a0c2b
- GitHub Actions run: https://github.com/alan1421472611/savour-ai-recipe-assistant/actions/runs/46919199140
- Python syntax compilation: passed for app.py and recipe_logic.py
- Unit tests: 10 passed, 0 failed

## Automated scenarios passed

1. English stopword removal removes article "a" and generic prompt filler.
2. Inline course parsing extracts chicken soup, Italian chicken pasta, and chocolate cake.
3. Colon-labelled course parsing extracts the same three course briefs.
4. BM25 returns the chicken soup and chocolate cake target recipes for their respective queries.
5. Rule-based recipe classification identifies Starter, Main, and Dessert categories.
6. Course-aware retrieval returns the expected top evidence:
   - Starter: Classic Chicken Noodle Soup
   - Main: Chicken Alfredo Pasta
   - Dessert: Chocolate Fudge Cake
7. Reranker matched-term output excludes the stopword "a".
8. Empty, too-short, overlong, and valid prompts are handled by the validation function.
9. Missing or whitespace-only API key disables optional LLM generation; a configured value enables the attempt.

## Not yet verified end-to-end

- The public Streamlit page has not been re-opened in a browser after the latest GitHub commit. Community Cloud normally detects repository updates and reflects changes shortly after a push, but the live page must still be manually refreshed and checked.
- A real Groq API request has not been executed in this acceptance run. Add a newly rotated key privately through Streamlit App Settings → Secrets to enable and verify generation.
- Browser-level visual checks for mobile layout and interaction have not been performed.

## Hosted product scope

The current hosted app uses 16 curated recipes embedded in the repository. It does not use the full 165,045-row coursework dataset.

## Manual final acceptance

1. Open https://savour-ai-recipe-assistant.streamlit.app/
2. Wait for the latest commit to finish deploying, then refresh.
3. Submit: "Starter: chicken soup; Main: Italian chicken pasta; Dessert: chocolate cake".
4. Confirm the evidence is grouped into Starter, Main, Dessert and top results match the expected recipes above.
5. Confirm "a" does not appear in matched terms.
6. Without a Groq key, confirm retrieval still works and the UI explains how to enable generation.
7. If a valid Groq key has been added privately, confirm the generated menu cites [S1], [M1], [D1] against the correct course evidence.
