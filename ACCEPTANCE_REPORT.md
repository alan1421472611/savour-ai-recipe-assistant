# Acceptance report — 2026-12-03

## Data audit

PASS: all 165,045 supplied local records audited and split hashes recorded.
Two empty ingredient arrays rejected. Same-title leakage checks leave 76,127
training candidates before curated-seed exclusion. No original raw records are
committed. See DATA_AUDIT_REPORT.md and data/audit.json.

## Ingestion and privacy

IMPLEMENTED: strict schema/JSON validation, deterministic train-only selection,
held-out title/body/content exclusions, rights record bound to input hashes,
bundle checksum/row validation, visible curated fallback, no course guessing,
and BM25 postings for expanded retrieval.

External recipe text is not displayed or downloadable through the app. Its
public display is title-only, and external evidence is rejected before any Groq
client is constructed. Raw CSVs and private bundles remain ignored by Git.

BLOCKED: production ingestion and corpus expansion. Source/license is unknown;
title-only display and a private GitHub repository do not establish usage rights.
The actual fallback remains 16 curated records. A candidate count is not a
deployed record count. No fabricated license or placeholder grant is accepted.

## Automated checks

- Local Python 3.11.9 compilation: PASS.
- Core retrieval and data-pipeline tests: 41 PASS (26 existing + 15 ingestion).
- Reproducible bundle tests use original synthetic fixtures only, never the
  unknown-license CSVs.
- Expanded retrieval test uses 5,000 synthetic records; this verifies functional
  behavior, not real-corpus relevance or hosting capacity.
- 13 development regression queries: PASS (top-1/hit@3/MRR@3 all 1.0 on curated
  data only). These are not independent held-out accuracy estimates.
- Full GitHub CI on Python 3.12.16: PASS, 46/46 tests, including 5 application
  smoke/privacy tests. Ruff, compilation and all 13 regression queries PASS.
- Dependency audit in that same CI environment: no known vulnerabilities found.
- Evidence: [Quality checks run 47038462896](https://github.com/alan1421472611/savour-ai-recipe-assistant/actions/runs/47038462896),
  tested code commit `d62117c89072fcd916993a88e66375861d4f6e46`.
- The first local dependency download failed a checksum check. A fresh download
  with integrity checks retained succeeded. Local Ruff and compilation PASS;
  the five Windows page/privacy tests also PASS with normal local permissions
  after a restricted run stalled. The completed Linux CI is the full-suite result.

## Deployment review

Reviewed remote-path availability, private artifact provisioning, restart-based
activation, cold-start index memory/latency, dependency drift and rollback.
Deployment instructions and official references are in DATA_PIPELINE.md.

Not verified: Streamlit Cloud deployment of this revision, server logs,
browser/mobile visual acceptance, full-corpus host performance, or real LLM calls.
No Groq API key was configured or exposed. Retrieval works without one.

## Release decision

Code can be reviewed independently. Keep the CSV import disabled until source
terms are verified. Do not claim that the live site has been expanded or that
this dataset achieved measured retrieval accuracy. Future held-out evaluation
needs independent labels and isolation of dev/test's 106 shared titles.

