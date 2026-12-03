# Security and data policy

The public portfolio demo accepts only the original public corpus described in
PUBLIC_CORPUS.md. School coursework CSVs and all recipe-level derivatives stay
private/offline, outside Git checkouts and all public application hosts.
Non-commercial intent is not authorization. Titles are also excluded from the
public app; hiding only ingredients/instructions is insufficient.

Public retrieval ignores private paths and rejects unapproved/tampered records.
Before any Groq client is created, evidence must match the approved corpus in
all source fields. Only reconstructed public fields and the visitor's brief can
reach the provider. Do not paste school data or other sensitive material into
the public prompt; arbitrary user-entered text is not a private data channel.

Groq defaults off in both the UI configuration and generation entry point.
No key is included or configured by this change. An owner who later enables
public generation must keep credentials server-side and consider provider
limits; this demo has no accounts or global request-rate limiter. Raw provider
exceptions and credentials are not displayed. Static file serving is disabled;
there are no corpus upload/download endpoints or deployment steps in CI.

Git ignore rules and the CI tracked-file inventory help prevent accidental
publication, but do not detect arbitrary private text disguised in reviewed
source code. Corpus additions still require human source/rights review. No
current school corpus has been committed by this task. Historical audit reports
contain aggregate counts and whole-input hashes only.

Security fixes apply to the latest default branch. Report vulnerabilities
through GitHub private reporting if enabled or contact the maintainer privately.
Never post credentials, private data or exploitable details in public issues.
The demo does not verify allergens, nutrition or medical-diet suitability.
