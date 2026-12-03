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

## Release status and remaining checks

Keep PR #5 draft/unmerged. This work does not merge or deploy. CI has no deployment
step and does not upload data artifacts. Do not connect the draft branch to live
auto-deployment before review. Source-controlled settings were reviewed; the
existing Streamlit Cloud deployment branch, entry point, Python version, remote
secrets, mounts/files and actual opt-in state have not been verified or changed.
The prior chat reported an enabled cloud Groq switch; this PR does not confirm
that it is currently off on the live service.

Still unverified: live cloud deployment of this revision, browser/mobile visual
acceptance, real Groq output and provider-side quota settings. No claim is made
that the live demo already contains these 24 records. Later deployment must
confirm only approved public files are present and keep Groq disabled by default.
