# Changelog

## Unreleased

- `L9.CI.TRANSPORT_PACKET` and the new mandatory `L9.CI.GATE_SDK_ALIGNMENT` apply only to repositories that depend on the Gate SDK. Each is `not-applicable` only on the `l9-ci-sdk` producer's explicit marker, never on missing evidence. The `l9.pull-request` profile is `1.1.0` (D-013).
- Admission no longer reports the `lineage` validation as `pass`. The envelope is created with an empty lineage and no admission step reads one, so the validation stays `skipped` (schema-allowed; no schema change). Only the admission report's bytes change.
- A decision in which no mandatory control applied (none declared, all overridden away, or none applicable to the subject) is `indeterminate`, not `pass`, and its `controlSatisfaction` dimension is `0.0`, not `1.0`. The verifier now recomputes the reduction for a decision with no control results, so a `pass` over nothing is rejected. The shipped profile is unaffected: its controls are mandatory.
- A decision names the execution modes its evidence declares under `extensions["l9.assurance.evidence-modes"]` (for example `["shadow"]`). A control matches evidence by producer, check and version and never by mode, so the mode is stated instead of left to be assumed. Absent when no evidence declares a mode, so existing decisions and the replay fixture are byte-identical.
- `MANIFEST.md` is now `RESPONSIBILITY_MAP.md`. It was a hand-written map, and tracking the old name adopts the SDK's manifest contract, so `L9.CI.REPOSITORY_METADATA` failed for this repository every night. Its stale `release` line is gone; `pyproject.toml` states the version.

## 2.2.0 - 2026-12-16

- An authoritative empty test selection satisfies `L9.CI.TESTS` explicitly, under its own reason code `CONTROL_REQUIREMENT_SATISFIED_EMPTY_SELECTION`, read only from the `l9-ci-sdk` `extensions["l9.tests"]` producer marker, so "nothing ran" never reads as "tests passed" (D-012, #76).
- Cross-repository witnesses on genuine bytes: real Core `l9.tests` observations through admission and evaluation (#75), and the shadow PR path from a Core `l9.core-analyze-receipt/v4` to an Assurance decision, covering pass, fail, error and empty selection (#77).
- Admission refuses evidence submitted under a changed obligation; pinned by test (#74).
- Qualified against a genuine green Core canary run (#70); activation campaign report and SDK producer-trust documentation corrected (#73).
- Retired the copied `l9-analysis.yml` caller pinned to Core `0894c11c`; organization analysis is Core's required workflow (#69).
- The evaluator identity in decisions is now `2.2.0`; the replay fixture and the embedded Release-zero protocol bundle manifest are regenerated for it. No schema, control, profile or policy change beyond D-012.

## 2.1.1 - 2026-12-11

- Admitted `sdkVersion` on artifact references so `l9-ci-sdk` finding-carrying observations pass the schema gate, keeping `unevaluatedProperties: false` (D-010).
- Activated `l9-ci-sdk` producer trust for `>=2.0.0 <3.0.0`, resolving UNKNOWN-001 (D-009).
- Added an executed cross-repository seam proof that admits real SDK output with real assurance admission, and a CI job that fails rather than skips when the SDK is absent.
- Added a pending producer-registry fixture so the pending-producer quarantine path keeps coverage now that the live registry is trusted.
- Added a `pytest`-level protocol-bundle drift guard alongside the existing `scripts/ci.py` sync check.
- Documented the v0.1 constellation boundary, including what assurance intentionally does not do.
- Backfilled L9 metadata coverage for `uv.lock`, `.github/dependabot.yml`, and `.pre-commit-config.yaml`.

- Added centralized per-file L9 metadata and a machine-enforced repository specification.
- Added an agent operating contract, recursive alignment report, and convergence record.
- Made replay state bounded, append-only, conflict-detecting, and fail-closed at capacity.
- Added a dedicated L9 alignment gate covering transport applicability, Gate boundaries, deterministic config parsing, runtime isolation, and metadata coverage.
- Hardened isolated wheel validation to prove the installed package is loaded from the clean environment rather than an ambient installation.
- Deduplicated repository file enumeration across inventory, metadata, and completeness gates.

## 2.1.0 - Unreleased

- Migrated the authoritative runtime from TypeScript/npm to Python 3.11+.
- Preserved JSON Schema authority, canonicalization, CLI routes, evidence semantics, controls, policies, verdicts, and artifact formats.
- Added one installable Python distribution and console entry point.
- Embedded and digest-verified the Release-zero protocol bundle in the wheel.
- Added strict Python behavior, architecture, conformance, replay, security, and performance tests.
- Removed Node.js, npm workspaces, JavaScript build tooling, and duplicate runtime-language governance.
- Added ADR-0002 and a Python-authoritative migration specification.

## 2.0.1

- Hardened the TypeScript reference implementation before migration.

## 2.0.0

- Clean rewrite of the legacy broad assurance/testing platform as a narrow trust plane.
