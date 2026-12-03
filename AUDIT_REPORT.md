# Public demo code review — 2026-12-03

This report supersedes earlier release descriptions of a 16-record fallback
with optional title-only imported data. Those descriptions must not be used
as deployment instructions for option A.

Reviewed paths: app.py, recipe_logic.py, public_corpus.py, generation.py,
offline data_pipeline.py/recipe_corpus.py, tests, CI and Streamlit settings.

The principal issue was the environment-configurable school-corpus loader in
public retrieval. Merely hiding instructions still exposed titles and kept
private data on the server. That path is removed. Only exact approved public
records enter BM25/reranking; Groq reconstructs validated canonical public
evidence instead of trusting split/license flags or arbitrary caller fields.
Existing saved retrieval evidence is validated before rendering.

The original 16 seed texts had no detailed provenance ledger. Public descriptions
were therefore newly authored for the project and eight new examples added,
with stable IDs, attribution and an explicit public-use dedication documented in
PUBLIC_CORPUS.md. No school recipe titles/text informed this new writing.

The workflow rejects unknown tracked artifacts, runs isolation and app tests,
and has no deployment/upload step or user credentials. Static file serving is
off. Ignore rules cover common corpus/embedding/index formats. Human review is
still required for source-code edits; inventory checks cannot establish rights
for arbitrary text intentionally placed in approved code files.

School data rights remain unresolved. No cloud admin settings, live service,
provider quota, API secret or real generation was checked/changed here. See
ACCEPTANCE_REPORT.md and PR #5's current CI results for release evidence.
