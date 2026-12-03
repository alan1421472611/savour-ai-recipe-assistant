# CSV data audit — 2026-12-03

## Inputs and schema

Inspected the three local files supplied by the user as replacements for the
referenced `/mnt/data/*(1).csv` paths. The original attachment bytes were not
available for hash comparison; this audit applies to the local hashes below.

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

No license/source file was present in the data directory. A targeted search of
adjacent course notebooks did not establish redistribution terms. The user
confirmed the source/license is unknown and requested that original data stay
private and the public provenance display show only dish names.

The implementation applies title-only display and blocks sending external data
to Groq. These controls do not independently establish usage rights. **Data
activation and redistribution remain blocked pending verified source terms.**
No license is inferred from filenames, related repositories or a code license.
No raw CSV or recipe content has been uploaded to GitHub by this change.
The active fallback is still 16 curated records; the real corpus has not yet
been expanded. Code supports gated expansion and synthetic integration tests.

## Input fingerprints

```text
train 51ebc13d520cdd1314ebc6abed0b45dd6be4d988fee4fbe9e6d8b7dd5a8e0902
dev   7919c6fd69ac6fc5781eccf6a75d2c3c6afe4b09a6d2799bc0b93f0c7958fb38
test  9ae9a7eca023033c6e48c75e511931def23b33951ec578807bd46e030aba434c
```

`data/audit.json` is the machine-readable audit. See `DATA_PIPELINE.md` for
reproduction, manifest requirements, privacy controls and deployment implications.
