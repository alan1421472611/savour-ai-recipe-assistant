# Private coursework audit and experiment tools

## Deployment decision

Option A is a public Streamlit portfolio demo. Public use is limited to the
project-original corpus documented in PUBLIC_CORPUS.md. The school dataset
(165,045 rows) stays private/offline. Free use, coursework provenance and a
completed audit do not establish rights to host, display or redistribute it.
No public title-only exception exists.

Do not commit or copy school CSVs, titles, text, embeddings, indexes, derived
bundles or compressed/downloadable copies into the public repository, deployment
directory, static directory, CI artifacts, cloud mounts, caches or backups.
Keep local coursework artifacts outside every Git checkout and public host.
The public app ignores the former `SAVOUR_CORPUS_DIR` setting completely.
There is no public bundle activation or fallback-to-import mechanism.

## Offline audit

The existing audit report records prior local inspection of train/dev/test.
This revision uses only synthetic fixtures and does not re-read the school data.
Local audit has no network, model, Streamlit or credential dependency:

```sh
python data_pipeline.py audit --train /private/course/train.csv --dev /private/course/dev.csv --test /private/course/test.csv --report /private/course/audit.json
```

Substitute private local paths. The output must be outside the app tree and
every Git checkout. Only aggregates and input hashes are emitted by the audit;
new reports remain private until separately reviewed. The checked-in
`data/audit.json` is the previously reviewed aggregate-only report, without
titles, recipe text, row identities, embeddings or per-recipe fingerprints.

Validation requires exact Title/Ingredients/Recipe columns and strict nonempty
JSON string arrays. All splits are read for audit and exclusion checks. Only
train records can be selected, excluding dev/test title/body/content overlaps
and within-train duplicates. No courses or source licenses are inferred.
76,127 is the prior candidate count, not a public or deployed corpus count.

## Private local bundles and retrieval experiments

`data_pipeline.build_bundle` and `recipe_corpus.load_bundle` are offline-only
utilities for authorized local experiments. Existing conservative license review,
all-input hash binding and checksum/schema gates remain in place. A complete
review record is an attestation rather than independent proof of rights; never
copy synthetic test licenses to school data or fabricate a permission flag.
Do not relabel restrictive school terms as CC0/CC-BY to satisfy these gates.
If coursework terms permit experiments but do not match the supported review
schema, use the audit path and review the offline policy separately.

Any authorized bundle must be created outside the app and Git checkouts. Its
manifest requires `usage: private_offline_only`, `public_display: false` and
`external_generation: false`. An old title-only/public manifest is rejected.
The loader returns data for local research scripts, never public retrieval.
No private embedding/index is built, persisted or uploaded by this revision.

Even verified redistribution rights would not activate school data in this app.
A future proposal must supply the actual school/course license and source
terms explicitly allowing public hosting and display, document attribution and
third-party processing separately, and receive a separate code/data review.
Until then the school dataset is excluded from all public/Groq paths.

## Public corpus expansion

Author original recipes independently or use clearly permissive sources whose
terms allow public display. Document source, exact license, attribution and
review evidence per record before updating public_corpus.py. Changing a JSON
rights flag or environment variable cannot add records to the public app.
CI's release inventory requires explicit review for new files. The currently
approved corpus contains 24 new project-original sketches, with no school data.

## Evaluation and deployment

13 public-corpus queries are development regression checks, not held-out quality
estimates. The previous 5,000-record synthetic expansion test now verifies that
private records cannot enter the public index. Do not use dev/test text in
public retrieval, prompts, labels or tuning. The prior 106 dev/test shared titles
need isolation before any independently designed coursework benchmark.

Streamlit target settings, public-corpus behavior and remaining release checks
are in README.md and ACCEPTANCE_REPORT.md. No deployment, private provisioning,
real Groq request, API credential change or live cloud configuration check is
performed in this revision. Dependencies remain ranges rather than a lockfile;
use the actual CI result for the tested environment, not a permanence claim.
