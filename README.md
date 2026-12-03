# Savour AI

A publicly accessible Streamlit portfolio demo of course-aware recipe retrieval
and optional grounded menu generation. Anyone with the demo link can visit.
This is a portfolio demonstration, with no payments or user accounts.

## Public corpus and private coursework data

The public app searches **24 project-original, AI-assisted recipe sketches**.
Their text was newly written for this project; source, per-record attribution,
stable IDs and the CC0-1.0 dedication are documented in [PUBLIC_CORPUS.md](PUBLIC_CORPUS.md).
The previous 16 seed descriptions were replaced and eight new sketches added.
These are concise retrieval examples rather than tested, fully specified recipes.

The school-provided **165,045-row dataset remains private/offline**. No school
CSV, title, ingredient/instruction text, embedding, index, derived corpus bundle
or downloadable copy belongs in this repository or on the public app host.
Non-commercial/demo intent is not a grant of redistribution or hosting rights.
The actual school/course and original source terms have not been supplied.
Public hosting/display of that dataset remains blocked pending explicit rights
evidence and a separate reviewed change. This PR cannot activate it.

The public application does not load `SAVOUR_CORPUS_DIR` or import the offline
loader. BM25 and the reranker admit only exact matches to the approved public
corpus. Groq revalidates and reconstructs evidence from that same immutable
corpus before creating a client. Changing a record's split/license label cannot
authorize it. Offline audit/build tools are described in [DATA_PIPELINE.md](DATA_PIPELINE.md).

## Run locally

Use Python 3.12 (matching CI), install `requirements.txt`, then run:

```sh
streamlit run app.py
```

No API key is needed for retrieval. The public demo defaults to
`GROQ_PUBLIC_DEMO_ENABLED = "false"`; the generation function also defaults off.
No real API key is supplied, configured, printed or needed by CI. Optional
future Groq enablement requires a separately managed server-side credential
and explicit owner opt-in. When enabled, only the visitor's brief and approved
public evidence are transmitted. Never enter school data or sensitive text in
the public prompt. Tests use mocks and make no real Groq calls.

## What the demo does

- Parse Starter/Main/Dessert preferences from an English-language brief.
- Retrieve public recipes with course-filtered BM25 and cached term postings.
- Rerank with query coverage, title overlap and normalized BM25.
- Show public recipe evidence, attribution and license in the interface.
- Optionally validate Groq structured output against exact course citations.

The reranker is lexical. Semantic embeddings, neural reranking and a larger
licensed collection are not implemented by this change. No held-out school-data
quality metrics are claimed. The 13 development queries are regression checks.

## Checks

```sh
python public_release_check.py
ruff check --select E4,E7,E9,F .
python -m unittest discover -s tests -v
python retrieval_eval.py
pip-audit
```

CI also compiles the application modules. It rejects files outside the reviewed
public release inventory, including force-added data, indexes and secrets.
Tests cover private-path isolation, excluded private titles/text, evidence
tampering, mocked outbound payloads and disabled-by-default generation.
See [ACCEPTANCE_REPORT.md](ACCEPTANCE_REPORT.md) and the PR's current checks.

## Deployment settings and release status

Target: public Streamlit Community Cloud, entry point `app.py`, Python 3.12.
Static file serving is explicitly disabled. There are no data downloads,
remote corpus fetches, uploads, private mounts or ingestion startup commands.
Only reviewed repository files may be present on the public host; ignore rules
are an additional guard, not permission to upload private files.

PR #5 was merged with user authorization on 2026-12-03. The live public demo is
[available here](https://savour-ai-recipe-assistant.streamlit.app/). Streamlit
was verified to track `main/app.py`; its Python setting is now 3.12. The app's
public-sharing switch was enabled and confirmed saved. The previously enabled
Groq switch was changed to false, preserving the existing API credential.
Runtime menu submissions display the disabled-generation message.

Live checks found all 24 original recipe titles through individual searches,
verified standard and newly added three-course combinations, checked a missing
dessert without cross-course substitution, and checked no-result/short-input
messages. Sample expanded recipes display original text and CC0 attribution.
School data remains local/offline; no private data was uploaded. See
ACCEPTANCE_REPORT.md and PR #5 for detailed validation and CI links.

The top metric cards use a responsive grid so a narrow browser pane does not
squeeze each label/value into a tall column. CI has no deployment or data
artifact-upload step; Streamlit follows the approved main branch.

Limitations: small English corpus; no nutrition/allergen guarantees, no user
accounts or saved history, no global authentication/rate limiting for optional
Groq usage. Citation validation does not verify every generated summary claim.
Check ingredients and safe cooking guidance before preparing any dish.

## Optional private PostgreSQL catalog

The deployed app can retrieve its **24 project-original recipes** from a
dedicated PostgreSQL database. School CSVs, their derivatives, and credentials
must never be copied into the database or committed. The seeder has no CSV input.

1. Create a dedicated database with PostgreSQL over certificate-verified TLS.
2. Set `SAVOUR_SEED_DB_URL` in your private environment using the database
   owner credential, then run `python postgres_catalog.py`. It seeds only the
   checked-in approved catalog, verifies all rows in one transaction, and can
   be safely rerun. It does not overwrite unexpected or changed rows.
3. Create a separate LOGIN role for the app. As the database owner, grant that
   role `USAGE` on schema `savour_demo` and `SELECT` on table
   `savour_demo.recipes`; do not grant writes or membership in the owner role.
4. Set `SAVOUR_RECIPE_DB_URL` privately in Streamlit App settings → Secrets
   with the read-only connection URL. Do not paste the URL into a chat or PR.
   Submit a menu brief and a recipe search. The app rejects any database
   snapshot that does not exactly match the approved catalog.
5. With no database URL configured, the app continues using the checked-in
   catalog. With a database URL configured, a connection or validation error
   stops retrieval with a generic message instead of silently using stale or
   unapproved data. Remove the setting to return to bundled mode.

Neon reads use its certificate-verified HTTPS SQL endpoint; other PostgreSQL
hosts use a certificate-verified PostgreSQL connection.

The PostgreSQL snapshot is cached for up to 60 seconds per app instance. Search
and reranking still run in Python; database storage does not change the scoring
algorithm or enable Groq.
