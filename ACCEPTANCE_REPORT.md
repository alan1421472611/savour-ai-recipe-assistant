# Public demo acceptance — 2026-12-03

## Implemented scope

Option A: anyone with the link may visit the planned Streamlit portfolio demo.
The public corpus is 24 newly authored, AI-assisted recipe sketches with explicit
CC0-1.0 provenance/attribution. All previous seed descriptions were replaced;
eight new sketches expand coverage without importing school data.

The public application has no private bundle activation path. Public BM25 and
reranking require exact approved corpus fields. Groq validates and reconstructs
public evidence before client creation and also defaults off at its entry point.
Private titles/text are excluded, including records with removed/forged labels.
Stored page results are checked before rendering. Search/evidence display shows
public attribution and license. Streamlit static serving is explicitly off.

Offline audit, strict train-only selection, input-bound review and checksum
validation remain available as local tools. Private bundles now prohibit public
display/external generation and cannot be written into the app or Git checkouts.
No private embeddings/indexes or derived corpus downloads were produced.

## Rights block

School/course license evidence has not been supplied. All 165,045 school records
remain private/offline and unavailable to the public app/Groq. Demonstration or
non-commercial intent does not remove this block. Any later public school-data
proposal needs actual hosting/display permission and a separate reviewed change.

The prior aggregate audit is retained without recipe text/titles. Its 76,127
candidate count is not a public corpus count. This revision does not repeat the
school-data audit or claim independent verification of its original attachment
bytes. No held-out school-data relevance metrics are claimed.

## Validation contract

CI runs the reviewed-file inventory, Ruff, compilation, the unit/application
suite, 13 public-corpus development regression queries and pip-audit. Isolation
tests cover a mistakenly configured private path, private title/text exclusion,
5,000 injected private fixtures, forged license/split metadata, modified public
text, default-off generation and mocked outbound evidence reconstruction.
All data-pipeline tests use newly authored synthetic fixtures, not school CSVs.

See PR #5 checks for exact commit SHA, completed run links and final counts.
Historical 46-test results on the old title-only design do not validate this
revision. No real Groq call or user's key is needed for these checks. Dependency
audit results apply only to the environment and time of the actual CI run.

## Live deployment verification — 2026-12-03

PR #5 is merged at `a28f837e204c52d51a1e6ecabd191fe9ff3cd5d0`.
[Post-merge CI passed](https://github.com/alan1421472611/savour-ai-recipe-assistant/actions/runs/47058225450).
The public demo runs from `alan1421472611/savour-ai-recipe-assistant/main/app.py`:
https://savour-ai-recipe-assistant.streamlit.app/

The owner completed sign-in. The cloud application was already running the
24-record revision, but sharing was private and Groq's opt-in was true.
Public sharing was enabled and its saved checked state re-opened/verified.
Python was changed from 3.14 to the CI-matching 3.12 and confirmed saved.
Only GROQ_PUBLIC_DEMO_ENABLED was changed from true to false in the existing
settings; the API credential was preserved and never output or configured.
Subsequent menu submissions explicitly displayed generation disabled.

Live browser checks:
- All 24 unique public recipe titles were individually searched and found.
- Standard soup/chicken-pasta/chocolate-cake retrieval returned correct courses.
- Pea Mint Cups / Smoky Lentil Peppers / Coconut Mango Cups returned as the
  respective Starter/Main/Dessert evidence.
- A requested anchovy-pizza dessert returned no dessert evidence, without
  substituting a Starter or Main.
- A synthetic unmatched search returned the no-evidence message.
- A two-character brief was rejected with the minimum-length message.
- Sample expanded recipes showed public preparation text, course and CC0
  attribution; the About page states that school data is unavailable to the app
  and Groq.
- A visual check found excessive metric-card wrapping in a narrow browser pane.
  Cards were changed to a responsive grid; the follow-up commit's CI and live
  visual check are recorded in PR #5.

The 24 title checks establish live search availability, not independent
retrieval relevance or cooking quality. No real Groq API generation was run.
The school data was not read, re-audited, uploaded or deployed in this work.
Cloud administrative filesystem/mount inventory and mobile-device acceptance
were not independently audited. Code isolation remains covered by the 57-test
CI suite; only public original content is present in the reviewed repository.
