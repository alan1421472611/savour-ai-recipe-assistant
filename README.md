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

Keep PR #5 draft and unmerged while reviewing. This task does not merge or
deploy. Do not connect the draft branch to a live auto-deploy service. CI is
read-only and contains no deployment step, credentials or artifacts containing
corpus data. A later release must verify the actual cloud branch, entry point,
Python version, files/mounts, static setting and Groq opt-in. Remote Streamlit
settings and existing secrets are not changed or verified by this PR.

Limitations: small English corpus; no nutrition/allergen guarantees, no user
accounts or saved history, no global authentication/rate limiting for optional
Groq usage. Citation validation does not verify every generated summary claim.
Check ingredients and safe cooking guidance before preparing any dish.
