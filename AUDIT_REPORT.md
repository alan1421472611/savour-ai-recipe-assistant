# Savour AI — Deep Technical Audit

Audit date: 2026-12-03

## Executive summary

The previous version had a working demonstration flow, but several correctness and production-readiness gaps were hidden by the small curated corpus. This audit prioritized correctness over adding more UI features.

## Findings fixed

### 1. Course parsing
**Finding:** Parsing depended on splitting the entire prompt on commas and semicolons. This could truncate ingredient phrases and made the parser sensitive to punctuation.

**Change:** Parse course labels with word boundaries and support colon-, dash-, and suffix-labelled phrases. Commas inside a dish phrase are retained.

**Coverage:** Inline labels, colon labels, dash labels, comma-containing phrases, partial course labels, and substring false positives are covered by regression tests. A shared 13-query golden set now reports Accuracy@1, Hit Rate@3, and MRR@3 in CI.

### 2. Cross-course evidence leakage
**Finding:** Retrieval selected the global BM25 top-k first, then filtered by course. If the selected pool had no item in the requested course, the old code fell back to unrelated recipes. This could put a main dish under Starter or Dessert.

**Change:** Build a separate corpus for each course and run BM25 inside that corpus. The reranker independently rejects candidates whose course metadata does not match. Empty evidence stays empty.

### 3. Recipe classification
**Finding:** The old classifier used a few title substrings and defaulted every unrecognized title to Main.

**Change:** All 16 curated records now have explicit course metadata. Legacy title heuristics are conservative; unknown recipes return no category rather than silently becoming Main.

**Remaining:** Any future imported recipe dataset needs a trustworthy course-labeling process and data-quality review.

### 4. Reranker scoring
**Finding:** Course fit was a 25% score bonus even after filtering candidates to the requested course. That component was constant and did not distinguish candidates.

**Change:** Course membership is now a hard eligibility constraint. The lexical reranker uses:
- 50% query-term coverage
- 30% title-term match
- 20% normalized BM25

Scores remain ranking signals, not probabilities. The weights are heuristic and have not been tuned on a large human-labelled relevance dataset.

### 5. Grounded generation and citations
**Finding:** The old prompt asked the model not to invent citations, but the application did not verify the returned source IDs.

**Change:** Groq generation uses strict JSON Schema output. A second validation layer checks:
- Exactly three course objects and the expected fields
- Source ID exists in the matching course only
- Generated dish title exactly matches the cited recipe title
- Courses with no evidence return a null source and empty text
- Unknown, cross-course, fabricated, or malformed citations are rejected

The UI displays the recipe title from trusted local evidence, not the model's title string.

**Remaining:** Source-ID and title checks do not prove every sentence in a generated summary is factually correct. Human review is still required.

### 6. Model lifecycle
**Finding:** The previous default model, llama-3.3-70b-versatile, was deprecated for free/developer-tier usage and had a shutdown date of 16 August 2026.

**Change:** The default is now openai/gpt-oss-120b, which supports Groq strict structured outputs. Configured legacy model IDs fall back to the new default.

### 7. Public API quota exposure
**Finding:** A server-side Groq key in a publicly accessible app can be consumed by visitors. The app has no global authentication or global rate limiter.

**Change:** Generation now requires both GROQ_API_KEY and the explicit GROQ_PUBLIC_DEMO_ENABLED=true opt-in. The default is false. The UI warns that the brief and curated evidence are sent to Groq when enabled.

**Remaining:** There is still no global user authentication or shared rate limit. Keep public generation disabled unless provider-side budget and usage controls are acceptable.

### 8. Error handling
**Finding:** The previous UI displayed raw exception text, which could reveal implementation details.

**Change:** Provider failures show a generic message; verified retrieval evidence remains visible. Raw provider exceptions are not rendered to the user.

### 9. Retrieval performance
**Finding:** BM25 token frequencies, average document length, and document frequencies were rebuilt for every query.

**Change:** Course-specific BM25 corpus statistics are cached per process. A cache-clear function is available if the in-memory recipe corpus is replaced.

### 10. Test and maintenance coverage
**Finding:** The previous CI only compiled and ran a small set of unit tests.

**Change:** CI now includes:
- Ruff lint
- Python syntax compilation
- Unit and regression tests
- Streamlit app smoke test and no-key form-submission test
- pip-audit dependency vulnerability scan
- Dependabot weekly updates for Python dependencies and GitHub Actions
- SECURITY.md and a safe example secrets file

## Verification snapshot

The latest completed full quality run before this report:
- 29 tests passed
- Ruff passed
- Python compile passed
- pip-audit reported no known vulnerabilities
- GitHub Actions upgraded to Node 24-compatible checkout/setup-python releases

The expanded 13-query golden set checks expected top results across Starter, Main, and Dessert. The latest CI run achieved Accuracy@1 = 1.00, Hit Rate@3 = 1.00, and MRR@3 = 1.00. It is a small regression set, not a statistically representative retrieval benchmark.

## Remaining gaps and recommended next work

| Priority | Gap | Why it matters | Recommended next step |
|---|---|---|---|
| P0 | Full 165,045-row dataset is absent from this repository | Current public demo is only 16 curated records | Locate the original dataset, confirm licence/redistribution rights, define a repeatable ingestion pipeline |
| P0 | Live Streamlit deployment not re-verified after latest commits | CI cannot prove Community Cloud has deployed or rendered the latest commit | Refresh the app and inspect Community Cloud logs and browser behaviour |
| P1 | Main branch is not protected | CI runs, but a failing change can still be pushed directly to main without a required status check | Enable a GitHub branch ruleset requiring the Quality checks workflow before merge |
| P0 | Real Groq call not tested | No live key was supplied and public generation is disabled by default | Configure a private key and explicit opt-in, then test one request and revoke/rotate any exposed key |
| P1 | No global auth or global rate limiter | Enabling public LLM generation exposes the configured quota to visitors | Keep generation disabled or add authentication and a shared rate-limit/budget service |
| P1 | No neural semantic reranker or embedding retrieval | Current ranking is lexical and may miss semantic matches | Benchmark BM25 against embeddings and a cross-encoder on labelled recipe queries before choosing a more complex stack |
| P1 | No minimum relevance / abstention threshold | A weak one-term lexical overlap can still be shown as a candidate | Tune a calibrated abstention threshold against a larger held-out relevance set; do not infer confidence from the current hybrid score |
| P1 | No large-scale retrieval evaluation | 13 curated examples cannot establish general precision or recall | Build a held-out labelled query set and report Recall@k, Precision@k, MRR, and latency |
| P1 | Imported data needs course metadata quality checks | Incorrect labels contaminate course-specific retrieval | Add ingestion validation, duplicate detection, missing-field checks, and human-reviewed course labels |
| P2 | No browser/mobile visual test | AppTest verifies logic and form flow, not visual layout across devices | Manually inspect desktop and mobile layouts after deployment |
| P2 | No dependency lockfile | requirements.txt uses version ranges, so future installs may resolve different dependency versions | Generate and commit a reproducible lock/constraints file, then update it through Dependabot |
| P2 | No nutrition/allergen verification | Recipe text cannot safely substantiate dietary or medical claims | Keep disclaimers; integrate a trusted validated nutrition/allergen source only if the product scope requires it |
| P2 | English-only tokenization | Non-English prompts are not meaningfully tokenized | Add multilingual parsing and retrieval tests before advertising multilingual support |
| P2 | No persistent user history or saved menus | Each session is transient | Add storage only if user accounts and privacy requirements are defined |

## Data and deployment boundaries

- The repository contains 16 curated recipes, not the full 165,045-row source dataset.
- The public app URL could not be independently opened in this audit environment. Browser-level deployment acceptance remains outstanding.
- No real Groq API request was made during this audit.
- No secrets were added to the repository.
- Public LLM generation remains disabled unless explicitly enabled in Streamlit Secrets.

# Data ingestion supplement (2026-12-03)

The historical review below predates this ingestion change. Current data findings
are in [DATA_AUDIT_REPORT.md](DATA_AUDIT_REPORT.md), the implemented contract is
in [DATA_PIPELINE.md](DATA_PIPELINE.md), and current verified checks are in
[ACCEPTANCE_REPORT.md](ACCEPTANCE_REPORT.md). The external dataset was located
and audited; production import remains blocked by unknown source rights.

