# Reproducible recipe data ingestion

## Current status

The user reports that the three supplied CSVs were provided by their school
for coursework. The exact course, school data-use notice, original publisher
and license/terms have not yet been independently verified. The files contain
165,045 logical records in total. No original CSV, recipe text, private bundle,
local path or secret is committed by this change.

**Production/public import remains blocked until the applicable school and
original dataset terms are checked.** The fallback remains 16 curated records.
76,127 is an eligible training-candidate count before curated-title exclusion,
not a deployed corpus count.

## Implementation plan and contract

1. Audit all three immutable byte snapshots; record SHA-256 hashes, schema,
   logical row counts, field quality, lengths, duplicates and cross-split overlap.
2. Require exact `Title,Ingredients,Recipe` columns. Title is text; the other
   fields must be nonempty JSON arrays of nonempty strings. Never execute cells,
   guess column mappings, truncate bad fields or accept an empty ingredient list.
3. Reserve dev/test before selecting any train records. Exclude train entries
   matching held-out normalized titles, ingredient+step bodies or full content.
   Deduplicate the remaining train entries by these same keys, preserving the
   first CSV occurrence. This is deliberately conservative: same-name variants
   are removed even if the instructions differ. Paraphrases can still escape.
4. Require a maintainer-reviewed rights record tied to all three exact input
   hashes. Accepted supported licenses are CC0-1.0, CC-BY-4.0 and CC-BY-3.0.
   Other licenses need a policy review/code change; do not mislabel the data.
   A populated JSON file is an attestation, not an independent legal verification.
5. Build a new immutable-version directory with deterministic JSON and a
   checksum/provenance manifest plus attribution. Existing output is never
   overwritten. Imported IDs derive from normalized content, not CSV row order.
6. Load only an explicitly configured validated bundle. Missing/corrupt bundles
   fall back visibly to the curated corpus. Activation requires process restart.
   No CSV downloads, remote ingestion or automatic data writes occur at runtime.

## Run the audit

From the repository root, substitute your local CSV paths. Renamed uploaded
files such as `train(1).csv` work identically when quoted.

```sh
python data_pipeline.py audit --train /private/train.csv --dev /private/dev.csv --test /private/test.csv --report data/audit.json
```

`data/audit.json` contains aggregates and hashes only; it has no recipe text,
recipe titles, source-row identities or absolute local paths.

## Rights record and build

Before creating a public or production bundle, obtain and review the school's
data-use notice and the original dataset's license/terms. Check specifically
whether the terms permit local coursework use, cloud hosting, public display,
redistribution, commercial/portfolio use, and processing by third-party APIs.
These are separate permissions; do not infer one from another.

Only after checking the original source terms, create ignored
`data/rights.local.json` containing these fields with real verified values:

```json
{
  "license": "REPLACE_WITH_VERIFIED_SUPPORTED_LICENSE",
  "redistribution_permitted": false,
  "source_url": "",
  "license_url": "",
  "attribution": "",
  "reviewed_by": "",
  "reviewed_on": "",
  "evidence": "",
  "input_sha256": {"train": "", "dev": "", "test": ""}
}
```

The incomplete template deliberately fails. Never copy test-fixture licenses
onto the user CSVs. Keep license evidence and attribution with any authorized
artifact. The existing repository's code license would not establish CSV rights.

```sh
python data_pipeline.py build --train /private/train.csv --dev /private/dev.csv --test /private/test.csv --rights data/rights.local.json --output data/bundles/v1 --report data/build-audit.json
```

After reviewing that output, configure `SAVOUR_CORPUS_DIR` as a server-side
environment setting pointing to that private bundle and restart Streamlit.
Leave it unset to preserve the curated fallback. Do not set it to a raw CSV.
The builder removes titles already in the curated seed corpus.

## Display and privacy

The user's requested display policy is **title only for external records**.
Imported ingredients, steps, IDs and original row numbers are not rendered or
offered as downloads. Any imported evidence is rejected before constructing an
external LLM client. Groq settings are unchanged and real API calls are not part
of acceptance. Recipes without verified course labels are searchable in the
all-recipes tab, but cannot enter Starter/Main/Dessert menus through title guesses.

This is a display safeguard, not access control or proof of permission. Keep
raw CSVs and full bundles out of publicly accessible storage. Git ignore rules
cover CSVs, raw data and bundles, but administrators must also protect server
files, backups and any storage URLs. A title list is not proof of original source.
The app does not claim recoverable original URLs because the CSVs contain none.

## Retrieval and evaluation

BM25 caches token counts, document lengths and term postings. Queries score
only documents matching query terms and use a bounded top-k heap. Tie ordering
remains deterministic. Menu eligibility remains a hard course filter.

The existing 13 hand-written queries are **development regression checks**.
They are not a benchmark on these CSVs. No dev/test recipes are indexed,
embedded, sent to Groq, labelled, tuned on, or used to claim accuracy. Dev/test
are read only for schema and exclusion checks. A future relevance benchmark
needs independent labels, query isolation, deduplication/grouping of the 106
dev/test shared titles, and a frozen index/configuration before test access.

## Streamlit deployment review

Community Cloud runs on a remote server and copies repository files; local
Windows/OneDrive paths are unavailable there. This change supplies code, not a
server-side data transfer. Do not put unknown-license recipes into the GitHub
branch merely because the repository is currently private. Provision a reviewed
private artifact through an authorized channel after rights confirmation.

Cold-start index memory and latency need measurement on the actual host before
activating tens of thousands of records. The 5,000-record synthetic test checks
expanded retrieval behavior, not production capacity. Current dependency ranges
remain unpinned, so application environments can drift. CI uses Python 3.12;
local core checks here use Python 3.11.9. Match the deployed Python version and
capture a dependency lock in a future environment-hardening change.

Rollback: unset `SAVOUR_CORPUS_DIR` and restart, restoring the 16-record seed.
Merge/update of a deployment branch is distinct from verifying a live deployment.
No Streamlit deployment logs or live Groq output were verified in this change.

Official references:
- [Streamlit file organization](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization)
- [Deployment dependencies](https://docs.streamlit.io/deploy/concepts/dependencies)
- [Secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
