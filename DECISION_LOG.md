# Decision Log

## D-001: Preserve the narrow assurance plane

Accepted. Runtime migration must not restore scanners, plugins, orchestration, publication, repair, debt, or LSP responsibilities.

## D-002: Python is the authoritative runtime

Accepted for 2.1. The direct constellation siblings and consumers are Python-native. One runtime reduces toolchain, packaging, canonicalization, debugging, and supply-chain complexity.

## D-003: JSON Schema remains language-neutral authority

Accepted. Python implementation details cannot redefine the wire contract.

## D-004: Preserve CLI and artifact contracts

Accepted. Existing coordinators invoke an executable and exchange files; they do not depend on TypeScript APIs. The migration keeps those seams stable.

## D-005: No dual-authoritative implementation

Accepted. The TypeScript source remains historical in Git, not active in the release tree.

## D-006: Centralize per-file L9 metadata

Accepted. Canonical protocol artifacts cannot safely accept embedded metadata. A deterministic manifest covers every release file and is validated in CI.

## D-007: Bound replay state without eviction

Accepted. Replay detection is weakened by eviction and endangered by unbounded growth. The store is append-only, conflict-detecting, capacity-bounded, and fail-closed.

## D-008: Record Gate non-applicability explicitly

Accepted. Assurance has no runtime egress. Gate routing remains outside this repository rather than being implemented as empty scaffolding.

## D-009: Activate `l9-ci-sdk` producer trust for `>=2.0.0 <3.0.0`

Accepted for v0.1 by the release owner, resolving UNKNOWN-001.

`registry/producers.yaml` previously carried `authorization_status: pending`
with `allowed_versions: null`, so every observation the SDK can produce was
quarantined with `EVIDENCE_POLICY_INADMISSIBLE`. That was correct fail-closed
behaviour for an unreviewed producer, but it left the constellation with no
admitted finding path at all.

`allowed_versions` is set to the already-recorded `candidate_version_range`
rather than a wider expression, so a future major SDK requires a new decision.
Trust activation makes SDK observations *admissible*; it does not make
assurance authoritative over any repository's CI. Assurance remains shadow-only
downstream (UNKNOWN-003).

`fixtures/compatibility/producer-registry.pending.json` was added so the
pending-producer quarantine path keeps its coverage now that the live registry
is trusted.

## D-010: `sdkVersion` is admissible provenance on an artifact reference

Accepted. `l9-ci` unconditionally attaches `sdkVersion` to the finding-bundle
artifact it references, and assurance owns the consumer contract. The property
is added to `artifact-reference.schema.json` with a semantic-version pattern;
`unevaluatedProperties: false` is retained, so this admits one reviewed
provenance field and nothing else.

The drift was invisible because each repository validated only against its own
schemas. `tests/cross_repo/` and the `cross-repo-sdk-seam` workflow now run the
real producer against the real consumer, which is the actual fix -- the schema
property alone would leave the next drift equally silent.

## D-011: Approve `l9-ci-sdk` build `7de738e9` (2.0.0) as the release-owner-approved build

The release owner (operator) accepted this on 2026-12-09 at 21:23:29 UTC,
which is 4:23 PM EST. The approval is the operator's own comment on PR #62
(https://github.com/Quantum-L9/l9-assurance/pull/62#issuecomment-7566272623),
posted directly and not through an app integration. Its text is:
"Approved: l9-ci-sdk build 7de738e9d33193f2ca72bbd6f8de4d1b92f5011c (2.0.0) as
the release-owner-approved build for Assurance. Record as D-011".

The approved build identity is `Quantum-L9/l9-ci-sdk` at
`7de738e9d33193f2ca72bbd6f8de4d1b92f5011c` (version 2.0.0). This is the
revision that `l9-ci-core` admits as `default.revision` in
`.l9/sdk-compatibility.yaml`, so it is the revision that emits Core's
observations.

The seam has run at this build:

- The `Admit real SDK observations (core-pin)` leg passed on PR #62
  (https://github.com/Quantum-L9/l9-assurance/actions/runs/48407253150/job/148672792325).
- The dispatched seam run passed with 19 tests
  (https://github.com/Quantum-L9/l9-assurance/actions/runs/48396321451).

The details are in
`docs/campaigns/ci-fr01/lanes/ASSURANCE-QUALIFICATION.receipt.md`.

This entry records the approved SDK build only, which satisfies
authority-promotion prerequisite 1. **It does not authorize promoting
Assurance.** It does not widen D-009's admissible range (`>=2.0.0 <3.0.0`),
and it does not make Assurance authoritative anywhere. Prerequisites 3–6 stay
parked as the receipt records them:

- shadow parity (UNKNOWN-003, where two mandatory mismatches were measured);
- tested rollback;
- package-channel installation (UNKNOWN-004);
- governance approval.

## D-012: An authoritative empty test selection satisfies `L9.CI.TESTS`, explicitly

Accepted (CI-CONVERGENCE-2026-12-13, CICV-Q5, CTO answer MC-A280). Core #588
records an authoritative empty selection as receipt v4's `pass` with nothing
run: the scope tool selected no test and none ran. The `l9.tests` producer
projects it as `skipped` and marks it with
`extensions["l9.tests"] == {"selection": "authoritative_empty", "executed": 0}`.

- A `skipped` `l9.tests` observation carrying exactly that marker satisfies
  the requirement. The decision says so with its own reason code,
  `CONTROL_REQUIREMENT_SATISFIED_EMPTY_SELECTION`, and a message naming
  `authoritative_empty` and `executed 0`. "Nothing ran" therefore never reads
  as "tests passed" (`CONTROL_REQUIREMENT_SATISFIED`).
- Authority comes only from the producer's marker. A `skipped` observation
  without it, or with any other value, extra key or type, stays
  `indeterminate` (`CONTROL_EVIDENCE_SKIPPED`). A missing or empty list is
  never read as authoritative.
- `failed`, `error` and `passed` are unchanged, whatever the marker says.
- No control, policy class, profile, registry or schema changes. The marker
  uses the observation's existing `extensions` slot.

## D-013: A producer may prove that a Gate SDK control does not apply; SDK currency is its own control

Accepted (founder decision 2026-12-22, CI-SELECTIVE-REUSE-01 P2): the transport packet and
the Gate SDK version are judged only for a repository that depends on the Gate SDK, and they
are two controls, so an old version never reads as a broken packet.

- `L9.CI.GATE_SDK_ALIGNMENT` (check `l9.gate-sdk-alignment`, mandatory) is new. The profile
  `l9.pull-request` is `1.1.0`: eight controls, none removed or weakened.
- A `skipped` observation of either check carrying exactly
  `extensions[check] == {"applicability": "not_applicable", "basis": BASIS}` makes its control
  `not-applicable`. `BASIS` is `no_gate_sdk_dependency`, or for alignment alone
  `defines_gate_sdk`. The decision keeps the evidence reference and names the basis.
- A missing observation, a second one, any other status, value, extra key or check stays
  what it was. An unreadable manifest is the producer's `error`, so it stays indeterminate.
- The claim of a not-applicable control stays `unsupported`, as for every other
  not-applicable control: nothing supports it. The aggregate claim reads applicable controls.
- No schema changes. The marker uses the observation's existing `extensions` slot.
