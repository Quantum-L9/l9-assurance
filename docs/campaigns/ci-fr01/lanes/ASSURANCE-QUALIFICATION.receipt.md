# CI-FR01 Lane E receipt: Assurance qualification

Captured 2026-12-09. Spec: [`ASSURANCE-QUALIFICATION.md`](ASSURANCE-QUALIFICATION.md).

## Outcome

The SDK-to-Assurance seam passes against the SDK revision Core consumes. No
compatibility failure exists at that revision, so no runtime code changed.
The scheduled seam proved SDK `main` only. This lane adds a leg that reads
Core's pin at run time, so the revision that produces Core's observations is
now proven every day. Two Harness production prerequisites are satisfied with
evidence. Prerequisite 1 is satisfied by operator approval (D-011) and
prerequisite 2 by hosted CI. Shadow parity was measured on one Core run and shows two mandatory
mismatches. Three prerequisites are parked with named blockers.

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
The workflow now runs a `core-pin` leg on every trigger. That leg reads
`default.revision` from `l9-ci-core@main` at run time and fails closed unless
the value is a full 40-character SHA. The other legs are bounded by trust:

- **`pull_request`:** adds a `main` leg (SDK `main`), and only in that
  unprivileged context.
- **`push`, `schedule` and `workflow_dispatch`:** run Core's admitted pin
  only. The daily run keeps proving the revision Core actually runs, and a
  manual run takes no input, so it can only re-run that pin (operator
  decision, 2026-12-09). The `sdk-ref` dispatch input that hosted run
  48396321451 used no longer exists.

The job keeps `permissions: contents: read`, `persist-credentials: false` on
every checkout, and no dependency cache. No test, threshold or promotion
criterion changed.

## Harness production prerequisites

The prerequisites are listed in [`docs/operations/authority-promotion.md`](../../../operations/authority-promotion.md).

| # | Prerequisite | State | Evidence or blocker |
|---|---|---|---|
| 1 | Approved `l9-ci-sdk` version and build identity | **Satisfied (operator approval, D-011)** | D-009 trusts `>=2.0.0 <3.0.0`. D-011 records the release owner's approval of build `7de738e9d33193f2ca72bbd6f8de4d1b92f5011c` (2.0.0) in the operator's own [comment on #62](https://github.com/Quantum-L9/l9-assurance/pull/62#issuecomment-7566272623) (2026-12-09 21:23:29 UTC). Seam evidence: the `core-pin` leg on #62 ([job 148672792325](https://github.com/Quantum-L9/l9-assurance/actions/runs/48407253150/job/148672792325)) and dispatched run 48396321451. |
| 2 | Hosted CI on protected branches | **Satisfied for `main`** | Ruleset 21895545, "L9 canonical CI required", is active and requires `Analyze (central Core)`. Hosted `ci.yml` [run 45546914590](https://github.com/Quantum-L9/l9-assurance/actions/runs/45546914590) on `42fd8d57` succeeded, and so did the seam run above. Classic branch protection is absent (404). The ruleset is the active gate. |
| 3 | Shadow-mode parity with no unresolved mandatory mismatch (UNKNOWN-003) | **Measured: mandatory mismatch, remains open** | See [Shadow parity](#shadow-parity-one-core-run) below. One Core `promotion-canary` run was evaluated, and Core and Assurance disagree on two mandatory controls. The mismatch is recorded here, not reconciled, because reconciling it would change Core's gating or Assurance's policy, which is outside this lane. Owner: CTO, to assign the Core gating / Assurance policy owner. Smallest unblocker: a decision on whether `l9.mandatory-findings` errors and an `l9.repository-metadata` execution failure should fail Core's canary scan, or whether the Assurance controls are misapplied to canary scans. |
| 4 | Tested rollback | **Parked** | No rollback test or runbook exists in this repository (grep for `rollback` matches only the prerequisite list). Owner: Assurance release owner. Smallest unblocker: a recorded rollback drill. Building one is out of scope here because it would be a new feature. |
| 5 | Package-channel installation (UNKNOWN-004) | **Parked** | This repository has no GitHub release or published package. Owner: operator, who decides the package channel. Smallest unblocker: one pinned install from the approved channel. |
| 6 | Governance approval | **Parked** | This depends on items 1 and 3–5. Owner: operator. |

Assurance stays shadow-only. This receipt promotes nothing and grants no
authority (L9-PROMOTION-001, L9-EVIDENCE-001).

## Shadow parity (one Core run)

**Source:** Core run
[48216578608](https://github.com/Quantum-L9/l9-ci-core/actions/runs/48216578608)
(`promotion-canary.yml`, `workflow_dispatch` on `main` at `eededd3a721ff63b34c267b3893b3d7f7543c476`).
The evaluated artifact is `l9-assurance-observations-shadow-canary-scan-quantum-l9-l9-ci-core-1`
(id 16242902688, zip `sha256:c278490973022e6d78fc9036c30bf2487e46b0f8cdaca73575916e52c5fd202f`).
It was read by REST GET only.

**Producer and subject:** every observation is produced by `l9-ci-sdk` 2.0.0
in `mode: shadow`, with subject `Quantum-L9/l9-ci-core@eededd3a`.

| Observation | File sha256 | SDK execution |
|---|---|---|
| `l9.mandatory-findings` | `b9fc24454dd7aa289accb902f486e9ce62b28149f4bfe7352883be20fb2600c0` | passed. 4 findings: 2 `high` Semgrep `dangerous-subprocess-use-tainted-env-args` (`errorCount` 2) and 2 informational `L9-PYTHON-BROAD-EXCEPT` |
| `l9.repository-metadata` | `5423d164bf37ed2d0089c117b0e67dc3dbd25860e96505fcc0d57391394909b8` | failed, with 0 findings |
| `l9.sdk-validation` | `f91f1e9e48415f5e5b8c89a08326230b9ac5fbb8b5cf4ac68e42a9dcf12beb63` | passed |

**Commands:** `l9-assurance evidence admit` (received-at `2026-12-09T03:13:57Z`)
gave 3 accepted, 0 rejected, 0 quarantined, 0 duplicates. Then `l9-assurance evaluate`
ran with `--profile l9.pull-request --policy l9.organization-default`
(evaluation-time `2026-12-09T03:13:57Z`), on evaluator 2.1.1 at `42fd8d57`.

**Decision:** `fail`, exit 20. Decision sha256 is
`96d8ec76034d3d3c6c0ed976a61d5f5d14031efae1bb0f1cb9cf4d71af907f6f`.
Dimensions: `producerTrust` 1, `evidenceFreshness` 1, `evidenceCompleteness`
0.5, `controlSatisfaction` 0.2857.

| Control | Assurance | Core verdict for the same scan | Parity |
|---|---|---|---|
| `L9.CI.EVIDENCE_REVISION_CONSISTENCY` | pass | (not gated) | n/a |
| `L9.CI.SDK_VALIDATION` | pass (`CONTROL_REQUIREMENT_SATISFIED`) | success | **match** |
| `L9.CI.MANDATORY_FINDINGS_ABSENT` | **fail** (`CONTROL_MANDATORY_FINDING_PRESENT`) | `Canary Quantum-L9/l9-ci-core (nightly scan)`: success | **mandatory mismatch** |
| `L9.CI.REPOSITORY_METADATA` | **fail** (`CONTROL_POSITIVE_FAILURE`) | `Canary Quantum-L9/l9-ci-core`: success | **mandatory mismatch** |
| `L9.CI.LINT`, `L9.CI.TESTS`, `L9.CI.TRANSPORT_PACKET` | indeterminate (`CONTROL_CARDINALITY_VIOLATION`) | no observation emitted | Unknown |

The Core run's overall conclusion is `failure`, but every job of the
`Quantum-L9/l9-ci-core` matrix leg succeeded. That leg is the comparison
basis.

UNKNOWN-003 stays open, now with evidence: two unresolved mandatory mismatches
in the one run evaluated. Nothing here changes a threshold, a policy or Core
gating.

### Reconciliation against governing control semantics

Each mismatch was traced to the control that governs it, the source of that
control's semantics, and its root cause. Neither mismatch comes from an
Assurance defect, so no Assurance code changed and no test was added. Every
finding stays open: nothing was dismissed, waived or weakened, and Core was
not changed.

**Mismatch A: `L9.CI.MANDATORY_FINDINGS_ABSENT`. Classification: genuine
divergence. Assurance is correct by the semantics it owns, and Core's canary
applies a different, Core-owned policy.**

- *Governing control:* `L9.CI.MANDATORY_FINDINGS_ABSENT`, at
  `controls/ci/mandatory-findings.yaml:35-41` and the embedded copy at
  `src/l9_assurance/protocol/release-zero/controls/ci/mandatory-findings.yaml:35-41`.
  It sets `evaluation.type: no-matching-findings` with
  `mandatoryFindingSeverities: [critical, high]`.
  `src/l9_assurance/controls/evaluate.py:149-165` fails the control on any
  `open` finding at those severities.
- *Semantics source:* Assurance owns this policy. The producer contract says
  the same at `l9-ci-sdk@7de738e9` `l9_ci/integration/observation.py:286-287`:
  "All canonical findings are retained. Assurance owns the policy that decides
  which severities are mandatory." The SDK projects every finding with
  `disposition: open` (line 328) and carries Core's rule mode only as opaque
  `metadata.classification`.
- *Evidence:* two `high` Semgrep findings
  `python.lang.security.audit.dangerous-subprocess-use-tainted-env-args`, both
  with `disposition: open`:
  - `l9-ci-core@eededd3a` `.github/actions/validate-bundle/validate.py:74`, a
    `subprocess.run(command, check=False)`. The same line is still present on
    Core main `4f31153b`.
  - `.github/actions/run-repository-verification/run.py:1288-1300`.
- *Why Core's verdict was success:* Core's Semgrep policy
  `.github/actions/resolve-governance/semgrep-policy.yaml:18-21` maps this rule
  to `policy_key: actions.env-sourced-argv` with `mode: advisory`, so the
  canary scan does not block on it. The findings carry that classification
  (`mode: advisory`, `resolution_status: explicit`).
- *Call-site taint trace (Core main `7f4c764f`): neither site is tainted.*
  - `validate-bundle/validate.py:74`:
    - `L9_EXECUTABLE` comes only from `steps.sdk.outputs.executable`, which
      is Core's hash-locked `provision-sdk`. All 8 callers in 7 workflows use
      that source, and `validate_executable` checks it is an absolute,
      executable path.
    - `L9_BUNDLE` is a Core runtime path. `validate_bundle` confines it to
      `GITHUB_WORKSPACE` and requires it to exist.
    - `L9_MINIMUM_SDK_VERSION` is a `workflow_call` input set by the calling
      workflow's author (`normalize-semgrep-report.yml:137,199`).
    - The arguments are passed as a list, with no shell.
  - `run-repository-verification/run.py:1288-1300`:
    - The command is `sys.executable -I` with a fixed tool path
      (`TEST_SCOPE_TOOL`, line 925).
    - `--base` comes from the runner's event payload and is accepted only if
      it matches `^[0-9a-f]{40}$` (`_FULL_SHA`, line 178; lines 1180-1214).
    - The arguments are passed as a list, with no shell.
- *Status: open policy divergence, owned by the CI CTO and the operator.*
  There is no call-site defect to fix. Assurance's policy treats a `high`
  finding as mandatory, while Core classifies this rule as advisory under
  `actions.env-sourced-argv`. Neither side is changed here: Core's policy mode
  stays as it is, no `nosemgrep` was added, and Assurance's policy is not
  weakened. The control's governed waiver (`repository-owner` +
  `security-owner`, up to 7 days) is available to its owners. Using it is
  their decision, not a step taken here.

**Mismatch B: `L9.CI.REPOSITORY_METADATA`. Classification: Core defect.
Core's canary emits a check for a contract Core never adopted. Assurance is
correct.**

- *Governing control:* `L9.CI.REPOSITORY_METADATA`, at
  `controls/ci/repository-metadata.yaml:35-37`
  (`evaluation.type: all-requirements-satisfied`; `waiver.allowed: false`).
  It maps the producer's `failed` to `CONTROL_POSITIVE_FAILURE`.
- *Semantics source:* the check `l9.repository-metadata` is owned by
  `l9-ci-sdk` (`registry/checks.yaml:5-9`). The SDK projector
  (`l9-ci-sdk@7de738e9` `l9_ci/commands/observations.py:348-460`) passes only
  when the committed `MANIFEST.md` equals the manifest derived from the tree.
  A missing manifest compares `None` against the rendered manifest and yields
  `failed`. SDK ADR 0009 makes manifest adoption opt-in: "Downstream consumers
  adopt by copying the workflow".
- *Evidence:* the failure was reproduced locally with SDK `7de738e9` against a
  clean checkout of `l9-ci-core@eededd3a`, using `--tracked-only` exactly as
  `promotion-canary.yml:4460` does. The result was `failed`, and the
  `MANIFEST.md` artifact digest `99e2143b…` equals the hosted observation's.
  `l9-ci-core` tracks no `MANIFEST.md` at `eededd3a` or at main `4f31153b`.
- *Why Core's verdict was success:* Core runs no manifest gate. Core's success
  is therefore silence on this check, not agreement with it.
- *Root:* the Core emitter. Core's shadow `obs_metadata` step is defined in
  `central-semgrep.yml` and rendered into `nightly-sink.yml` and
  `promotion-canary.yml`. It projects the check for every scanned repository.
  The SDK projector cannot tell whether a repository adopted the contract, and
  the Assurance consumer maps `failed` correctly.
- *Root fix:* Core commit `0c6c283525a9b9ef28f04345b3ce9e9d76e5876b` on
  `l9-ci-core` branch `fix/canary-metadata-adoption`, one commit on main
  `7f4c764f`. When the revision tracks no `MANIFEST.md`, the step now emits a
  declared absence instead of running the projector. Repositories that adopted
  the contract are projected exactly as before, and an absence is
  indeterminate in Assurance, never a pass.
  - *Test:* `tests/workflows/test_assurance_shadow_observations.py::
    test_metadata_for_a_repository_without_a_manifest_is_a_declared_absence`
    fails without the change.
  - *Results:* 278 passed and 1 skipped (no `bandit` on PATH) across the
    shadow, canary and sink suites.
  - *Publication:* pending, because the publish gate's overlap check against
    Core #509 is confined to rendered outputs.

## CodeQL alerts on `cross-repo-sdk.yml` (left open for the operator)

At #62 head `913d668`, CodeQL check run 148741504129 reports 2 high alerts:
"Cache Poisoning via execution of untrusted code".

**(a) Query trace.**

- *Query:* CodeQL Actions query `actions/cache-poisoning/poisonable-step`
  (`actions/ql/src/Security/CWE-349/CachePoisoningViaPoisonableStep.ql`).
- *Source:* `steps.sdk.outputs.ref`. It is written at
  `.github/workflows/cross-repo-sdk.yml:97` and consumed by the checkout at
  `:100-106` (`ref: ${{ steps.sdk.outputs.ref }}` at `:104`).
- *Sinks:*
  - Alert 1, `:122-127`: `pip install ./ ./.l9-ci-sdk` builds the checked-out
    SDK.
  - Alert 2, `:138-141`: `python -m pytest -q tests/cross_repo` imports it.
- *Events:* `schedule` (`:20`) and `workflow_dispatch` (`:24`), which the
  query models as externally triggerable.
- *Why the checkout counts as untrusted:* the classification comes from the
  `ActionsMutableRefCheckout` heuristic in `UntrustedCheckoutQuery.qll`. It
  treats any step output whose name matches `.*(head|branch|ref).*` as a
  pull-request head ref. No modelled remote flow source reaches it.
- *Code flows:* not retrievable here. This session's code-scanning API returns
  403 "Resource not accessible by integration". The trace above is taken from
  the check-run annotations and the query source.

**(b) Trust boundary of the checkout on those events.**

- *Revision:* `push`, `schedule` and `workflow_dispatch` run only the
  `core-pin` leg (`:55`). That revision is Core's admitted
  `default.revision`, read from `l9-ci-core@main` `.l9/sdk-compatibility.yaml`
  (`:79`). It is checked to be a full 40-hex SHA, and the job fails closed
  otherwise.
- *No pull-request input:* `workflow_dispatch` takes no input, and no
  `pull_request`-derived ref reaches these legs. SDK `main` runs only on
  `pull_request` (`:55`).
- *Permissions:* `permissions: contents: read` (`:26-27`), and
  `persist-credentials: false` on every checkout (`:60`, `:70`, `:106`).
- *Cache:* none (`:112-113`).

**Dismissal.** Dismissing these two alerts as "false positive" was approved
by an operator decision in chat on 2026-12-09, relayed by the CI CTO. This
session cannot perform it because the code-scanning API returns 403, so it is
left to the operator. Nothing is suppressed globally, and no query
configuration or exclusion is changed.

## Observability Core

Unchanged. No existing runtime consumer has a handoff that can be activated
immediately.
