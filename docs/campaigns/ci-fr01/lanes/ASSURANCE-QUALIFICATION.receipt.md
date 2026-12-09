# CI-FR01 Lane E receipt: Assurance qualification

Captured 2026-12-09. Spec: [`ASSURANCE-QUALIFICATION.md`](ASSURANCE-QUALIFICATION.md).

## Outcome

The SDK-to-Assurance seam passes against the SDK revision Core consumes. No
compatibility failure exists at that revision, so no runtime code changed.
The scheduled seam proved SDK `main` only. This lane adds a leg that reads
Core's pin at run time, so the revision that produces Core's observations is
now proven every day. Two Harness production prerequisites are satisfied with
evidence. Four are parked with named blockers.

## Revisions

| Role | Repository | Revision | Source |
|---|---|---|---|
| SDK pin consumed by Core | `Quantum-L9/l9-ci-sdk` | `7de738e9d33193f2ca72bbd6f8de4d1b92f5011c` (version 2.0.0) | `l9-ci-core@4f31153b` `.l9/sdk-compatibility.yaml:9` (`default.revision`). Fallbacks: `.github/actions/provision-sdk/provision.py:19` and `action.yml:21` |
| SDK main, for comparison | `Quantum-L9/l9-ci-sdk` | `9a178c53fb8c16c711048be3b1149f53e76a763e` | `main` on 2026-12-09 |
| Consumer | `Quantum-L9/l9-assurance` | `42fd8d578601b1517d6449ad565f3ba4a336f321` (evaluator 2.1.1) | `main` |

## Seam entry point

The entry point is `.github/workflows/cross-repo-sdk.yml`. It installs both
packages and runs `pytest tests/cross_repo` with
`L9_CROSS_REPO_SDK_REQUIRED=1`. Producer trust comes from
`registry/producers.yaml`, where `l9-ci-sdk` is `trusted` for
`>=2.0.0 <3.0.0` under D-009.

## Execution at Core's pin

| Where | Result |
|---|---|
| Hosted: [run 48396321451](https://github.com/Quantum-L9/l9-assurance/actions/runs/48396321451), `workflow_dispatch` with `sdk-ref=7de738e9…` | success. The log shows `HEAD is now at 7de738e`, `l9-ci-sdk producer version: 2.0.0` and `19 passed in 1.12s` on Python 3.12.16 |
| Local, CPython 3.12.13, the SDK tree exported from `7de738e9`, `pytest==9.1.1` | `19 passed in 1.97s` |

Before this lane, the daily scheduled runs (for example run 48244539940 on
2026-12-09) proved SDK `main` only.

## Native evidence and decisions

These are real observations emitted by the SDK at `7de738e9`, admitted by
`admit_observations` against the live registries and then evaluated with the
`l9.pull-request` profile and the `l9.organization-default` policy. The subject
is `fixtures/valid/subject.json`. Each observation digest equals the
`evidenceManifest` digest that Assurance recorded.

| Case | Check | Execution | Admission | Decision verdict | Control result | Observation digest | Decision digest |
|---|---|---|---|---|---|---|---|
| finding bundle with one blocking finding | `l9.mandatory-findings` | passed | 1 accepted, 0 rejected, 0 quarantined, no reason codes | `fail` | `L9.CI.MANDATORY_FINDINGS_ABSENT` fail (`CONTROL_MANDATORY_FINDING_PRESENT`) | `sha256:c3be66de626601ac81477fccb5e40b18d5b7a6e4ce228b8d13ff573441ff9311` | `sha256:6eee8a8076cf3dede372b7504765df8050c7f2bf5ac88702a91c31c783bb4160` |
| valid bundle | `l9.sdk-validation` | passed | 1 / 0 / 0, none | `indeterminate` | `L9.CI.SDK_VALIDATION` pass (`CONTROL_REQUIREMENT_SATISFIED`) | `sha256:eafa3bb03d6f9f32f30c7780bc2fb070718b9699cc1f1cd3270af7856906b68c` | `sha256:20cac49097c6e6080e3d405591f48e4e7f09913f22a55bc0ee1774606e1e3619` |
| bundle with an absolute `repository_root` | `l9.sdk-validation` | failed | 1 / 0 / 0, none | `fail` | `L9.CI.SDK_VALIDATION` fail (`CONTROL_POSITIVE_FAILURE`) | `sha256:267703245a17d30a97543e3daf360a35963d627fffa127c2f23ef364f5dff23c` | `sha256:ab3afed15a47c4f0b184b78807499e1d717fe4493d5eaf19c02ba0222a68fccb` |

In every case the dimensions show `producerTrust` 1.0 and `evidenceFreshness`
1.0. Controls that have no observation remain `indeterminate`, each carrying a
`missing-evidence` Unknown. None was coerced to a pass. Decisions are unsigned
and use local trust (UNKNOWN-005). The digests are SHA-256 of canonical JSON
(sorted keys, compact separators), computed with the fixed timestamps used by
`tests/cross_repo`.

## Compatibility failures

There are none at `7de738e9`. The `sdkVersion` drift was already fixed under
D-010 and is covered by `tests/cross_repo/test_sdk_assurance_observation.py`.

The defect fixed here is one of coverage, not of runtime code.
`cross-repo-sdk.yml` checked out `l9-ci-sdk@main`, which is not the revision
Core runs, so the seam could stay green while Core's pin was never exercised.
The workflow now runs a `core-pin` leg and a `main` leg. The `core-pin` leg
reads `default.revision` from `l9-ci-core@main` at run time and fails closed
unless the value is a full 40-character SHA. No test, threshold or promotion
criterion changed.

## Harness production prerequisites

The prerequisites are listed in [`docs/operations/authority-promotion.md`](../../../operations/authority-promotion.md).

| # | Prerequisite | State | Evidence or blocker |
|---|---|---|---|
| 1 | Approved `l9-ci-sdk` version and build identity | **Satisfied (version), Unknown (build)** | D-009 trusts `>=2.0.0 <3.0.0`, and Core's pin reports 2.0.0, which is admitted with `producerTrust` 1.0. A build identity approved by the Assurance release owner is not recorded. Core's exact-revision pin is Core's admission, not Assurance's. Owner: Assurance release owner (operator). Smallest unblocker: a decision-log entry that approves `7de738e9` or a build-identity rule. |
| 2 | Hosted CI on protected branches | **Satisfied for `main`** | Ruleset 21895545, "L9 canonical CI required", is active and requires `Analyze (central Core)`. Hosted `ci.yml` [run 45546914590](https://github.com/Quantum-L9/l9-assurance/actions/runs/45546914590) on `42fd8d57` succeeded, and so did the seam run above. Classic branch protection is absent (404). The ruleset is the active gate. |
| 3 | Shadow-mode parity with no unresolved mandatory mismatch (UNKNOWN-003) | **Parked** | Core emits shadow observations as the artifact `l9-assurance-observations-shadow-*` (`l9-ci-core` `.github/workflows/promotion-canary.yml:4423-4581`). No step evaluates them or compares them with Core's verdict, and this session has no REST access to Core's Actions artifacts. Owner: CTO. Smallest unblocker: REST read of `Quantum-L9/l9-ci-core` Actions artifacts for one `promotion-canary` run, then `l9-assurance evaluate` over those observations and comparison with that run's Core verdict. |
| 4 | Tested rollback | **Parked** | No rollback test or runbook exists in this repository (grep for `rollback` matches only the prerequisite list). Owner: Assurance release owner. Smallest unblocker: a recorded rollback drill. Building one is out of scope here because it would be a new feature. |
| 5 | Package-channel installation (UNKNOWN-004) | **Parked** | This repository has no GitHub release or published package. Owner: operator, who decides the package channel. Smallest unblocker: one pinned install from the approved channel. |
| 6 | Governance approval | **Parked** | This depends on items 1 and 3–5. Owner: operator. |

Assurance stays shadow-only. This receipt promotes nothing and grants no
authority (L9-PROMOTION-001, L9-EVIDENCE-001).

## Observability Core

Unchanged. No existing runtime consumer has a handoff that can be activated
immediately.
