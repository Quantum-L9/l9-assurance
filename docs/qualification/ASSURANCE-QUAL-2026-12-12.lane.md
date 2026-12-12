# Lane A (ASSURANCE, P0): lane spec

Campaign `ci-activation-12-12`, lane A, master M-ASN-CI-222. Repository
`Quantum-L9/l9-assurance`. Write paths: `tests/fixtures/**` and
`docs/qualification/**` only. Report:
[`ASSURANCE-QUAL-2026-12-12.md`](ASSURANCE-QUAL-2026-12-12.md).

## Input

A genuine SDK observation bundle from a completed green CI run (preserved
artifact), bound to that run's head_sha and repository, downloaded read-only,
with run id, artifact id and sha256 recorded.

## Steps

1. Determine which producer registry Assurance v2.1.1 actually trusts
   (`fixtures/compatibility/producer-registry.pending.json` versus the trusted
   one), with file:line. If SDK 2.x is not trusted, record it as a finding and
   continue in evaluation-only mode.
2. Admit the bundle against its exact revision.
3. Evaluate it under `docs/profiles/pull-request.md` (the seven mandatory
   controls).
4. Compare the decision with the CI conclusion.
5. Replay it and obtain an identical decision digest.

## Negative controls, run for real

- A missing mandatory family gives INDETERMINATE (never PASS).
- A wrong head_sha is refused.
- A wrong repository is refused.
- A tampered artifact digest is refused.

## Accept

A `docs/qualification` report PR in `l9-assurance` stating the exact released
versions (Assurance v2.1.1, SDK v2.1.1) and every id and digest.

## Non-goals

No nightly or manual redispatch of anything; no Assurance blocking
promotion; no edits to CI workflows, schedules or canary lists; nothing new
(format, registry, secret). Missing evidence is INDETERMINATE.
