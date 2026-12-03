# Prior private CSV data audit — 2026-12-03

Historical aggregate audit; not rerun in the public-isolation revision.
Public app decision: school data stays private/offline, including all titles.
The public corpus is 24 separately authored sketches; see PUBLIC_CORPUS.md.

## Inputs and schema

Inspected the three local files supplied by the user as replacements for the
referenced `/mnt/data/*(1).csv` paths. The user has now clarified that the
dataset was provided by their school for coursework. The exact course,
original publisher/source, dataset terms and license document have not yet
been supplied, so this provenance statement is user-reported rather than
independently verified. The original attachment bytes were not available for
hash comparison; this audit applies to the local hashes below.

| Split | Rows | Bytes | Valid | Rejected |
|---|---:|---:|---:|---:|
| train | 162,899 | 75,994,139 | 162,897 | 2 |
| dev | 1,065 | 497,520 | 1,065 | 0 |
| test | 1,081 | 494,976 | 1,081 | 0 |
| Total | 165,045 | 76,986,635 | 165,043 | 2 |

All three files have exactly `Title`, `Ingredients`, `Recipe` columns.
`Title` is a string; ingredients and recipe instructions are JSON arrays of
strings. No missing CSV cells were found. Two training rows have empty ingredient
arrays and are rejected. JSON parsing is strict and no Python expressions run.
Titles and whitespace receive Unicode NFKC/whitespace normalization.

Median ingredient count is 7 and median instruction count is 4 in every split.
Training ingredient counts range 1–81; instruction counts range 1–50.
No course, original source URL, license, stable recipe ID, nutrition or allergen
fields exist. Schema validity does not establish culinary correctness or safety.

## Duplicate and leakage risks

| Split | Repeated normalized-title rows | Repeated complete content/body rows |
|---|---:|---:|
| train | 85,759 | 0 |
| dev | 91 | 0 |
| test | 67 | 0 |

| Split pair | Shared normalized titles | Shared complete content/body keys |
|---|---:|---:|
| train/dev | 554 | 0 |
| train/test | 565 | 0 |
| dev/test | 106 | 0 |

Same-name recipes are not necessarily duplicate recipes. Treating names as an
exclusion key is conservative and removes legitimate variants. It prevents
easy same-title leakage but does not detect all paraphrased/renamed recipes.
No stable original IDs are available for stronger source-level grouping.

Selection excludes 35,071 training rows for held-out overlap, then 51,699
within-training duplicate rows. With the 2 invalid rows excluded, **76,127
candidate training records** remain before curated-seed title exclusion.
dev and test are never candidates for import. No held-out quality metric was run.
The 106 dev/test shared titles must be grouped/excluded before a future benchmark.

## Licensing and acceptance decision

The user reports that the dataset was provided by their school for coursework.
This identifies the immediate provenance at a high level, but the exact course,
school data-use notice, original dataset publisher and applicable license or
terms have not yet been verified from a primary document. School-provided
coursework data may be restricted to study or assessment and does not
automatically permit public hosting, redistribution, commercial use or
transmission to a third-party API.

The public application no longer loads any private bundle or displays school
titles. Its approved public corpus contains 24 newly authored recipe sketches.
The 165,045 school records and all recipe-level derivatives stay private/offline.
School/course hosting and public-display rights have not been supplied; public
use remains blocked. A local audit or non-commercial demo purpose is not a grant.
No school CSV, recipe text, title list, embeddings, indexes or derived bundles
are committed by this revision. Input fingerprints and aggregates below are
historical audit evidence, not a public data release or permission record.

## Input fingerprints

```text
train 51ebc13d520cdd1314ebc6abed0b45dd6be4d988fee4fbe9e6d8b7dd5a8e0902
dev   7919c6fd69ac6fc5781eccf6a75d2c3c6afe4b09a6d2799bc0b93f0c7958fb38
test  9ae9a7eca023033c6e48c75e511931def23b33951ec578807bd46e030aba434c
```

`data/audit.json` is the machine-readable audit. See `DATA_PIPELINE.md` for
reproduction, manifest requirements, privacy controls and deployment implications.

