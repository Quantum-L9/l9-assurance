# Assurance qualification against a genuine green CI run (2026-12-12)

Campaign `ci-activation-12-12`, lane A (ASSURANCE, P0). Read-only evidence;
nothing here promotes Assurance, makes it blocking, or changes a policy,
registry, threshold, workflow or schedule (L9-PROMOTION-001, L9-EVIDENCE-001).

## Released versions

| Component | Release | Tag object | Commit | Release id / published |
|---|---|---|---|---|
| Assurance (evaluator) | `l9-assurance` **v2.1.1** | `59578ab8f6ade9513dce27bd8f12ad92ddf18834` | `3ed260355a13c8bd40886fc833bf2bb1fef8cc4d` | 477938931, 2026-12-11T09:18:49Z |
| SDK (producer) | `l9-ci-sdk` **v2.1.1** | `94a9eec6325dad24ef316fecf8dc495fbd72e30d` | `0ce94d7dff969cc0dc2c5474875ed33774ef796a` | 479072281, 2026-12-12T01:56:07Z |

The evaluator was installed from tag `v2.1.1` (`pip install .` in a fresh
Python 3.12 venv) and ran with its embedded protocol bundle (no `--root`).

**Finding F1: no completed green CI run carries SDK v2.1.1 observations
yet.** The qualifying input below was produced by SDK **2.1.0**. The only run
whose observations are SDK 2.1.1 is the Core SDK-pin step-2 canary
(run 48921825258), and that run concluded `failure` (see the supplementary
section). The SDK v2.1.1 observations are therefore evaluated in
evaluation-only mode, not as the qualifying input.

## Step 1: which producer registry Assurance v2.1.1 trusts

- `l9-assurance evaluate` and `evidence admit` build their configuration with
  `load_configuration` (`src/l9_assurance/cli/config.py:23-30`). Without
  `--root` the protocol root is the embedded bundle
  `src/l9_assurance/protocol/release-zero` (`config.py:19-20`), and the
  producer registry is `<root>/registry/producers.yaml` (`config.py:30`).
- That file trusts `l9-ci-sdk`: `"authorization_status": "trusted"`,
  `"candidate_version_range": ">=2.0.0 <3.0.0"`,
  `"allowed_versions": ">=2.0.0 <3.0.0"`
  (`src/l9_assurance/protocol/release-zero/registry/producers.yaml:7-9`). It is
  byte-identical to the top-level `registry/producers.yaml`.
- `fixtures/compatibility/producer-registry.pending.json` (pending,
  `allowed_versions: null`) and `producer-registry.trusted.json` are test
  fixtures. They are read only when passed explicitly through
  `--producer-registry` to `conformance producer`
  (`src/l9_assurance/cli/app.py:126-130`); no decision path reads them.

SDK 2.x is trusted, so the evaluation is not limited to evaluation-only mode.

**Finding F2 (documentation drift):** `docs/producers/l9-ci-sdk.md` still says
"The checked-in production registry remains `pending`". The registry the code
loads says `trusted` (D-009). That document is outside this lane's write paths
and is left unchanged here.

## Input (qualifying): a completed green CI run

| Field | Value |
|---|---|
| Repository / workflow | `Quantum-L9/l9-ci-core`, `promotion-canary.yml` |
| Run | [48916481816](https://github.com/Quantum-L9/l9-ci-core/actions/runs/48916481816), `pull_request`, attempt 1, conclusion **success** |
| Run head | `c9d3462d05333a7347b35ad460fc319e6e4077b4` (branch `agent/claude-code/CIA-CORE-SDK-PIN-2.1.1`) |
| Leg | `Quantum-L9/l9-ci-core`, planned at `39f4fd54f90bde7c1e09d2db2b2bc9e94aacf745` (Plan job log, 2026-12-12T02:00:51Z) |
| Leg jobs | `Canary Quantum-L9/l9-ci-core` (150446172126) success; `Canary Quantum-L9/l9-ci-core (nightly scan)` (150444699912) success; verdict `Promotion canary (Core)` (150452654333) success |
| Artifact | `l9-assurance-observations-shadow-canary-scan-quantum-l9-l9-ci-core-1`, id **16589739858** |
| Artifact zip sha256 | `969b3f73c44afbc81d33349112ad5513b985aad7dfe072254edd075f18bcdfba` (equals GitHub's `digest`) |
| Retrieval | REST GET only (`actions/artifacts/16589739858/zip`) |

**Binding.** A canary leg runs Core's pins against the leg repository at the
revision the plan resolved, so the observations' subject is
`Quantum-L9/l9-ci-core@39f4fd54…` (the leg's repository and planned revision),
not the run's own head `c9d3462d…`. The admission subject is that exact leg
identity, taken from the Plan job log, not from the observations.

| Observation | File sha256 | `observationId` | Producer | Execution |
|---|---|---|---|---|
| `l9.mandatory-findings` | `6b67b2a928011072170521a5894a8eebe3c78c23fbe69974be57eaa362e35fc4` | `sha256:7b83444b010d7df3c548e06d6a42ddc128605f20a5b5b39dca6712884014e258` | `l9-ci-sdk` 2.1.0 | passed; 4 findings (2 `high`, 2 informational) |
| `l9.sdk-validation` | `f6770d6245983d995cb87d4e105b172f3986f49056681ef9c5b6ff180ae3c0b1` | `sha256:5760d5be47e03a49f180e3591bcd28d39b3e74954af642c03e6ef156366c8556` | `l9-ci-sdk` 2.1.0 | passed |

Both files are preserved byte-identical, with the subject, in
[`tests/fixtures/qualification/core-canary-48916481816/`](../../tests/fixtures/qualification/core-canary-48916481816/),
so the replay below stays reproducible after the artifact expires.

## Step 2: admission against the exact revision

`l9-assurance evidence admit --subject subject.json --input observations --received-at 2026-12-12T02:00:43Z`:
**2 accepted, 0 rejected, 0 quarantined, 0 duplicates**, no reason codes.
Admission report sha256
`c10fbeb8c4221b08dbdbad4d77cecd574fc2cf1900688b89991eefb7fb3776cc`.

## Step 3: evaluation under `l9.pull-request` (seven mandatory controls)

`l9-assurance evaluate --profile l9.pull-request --policy l9.organization-default --evaluation-time 2026-12-12T02:00:43Z`:
verdict **`fail`** (exit 20), decision id
`dec_c92f785959300db97d235a355fdb56d3b34146fd`.

| Control | Result | Reason |
|---|---|---|
| `L9.CI.EVIDENCE_REVISION_CONSISTENCY` | pass | all admitted evidence references the exact subject revision |
| `L9.CI.SDK_VALIDATION` | pass | `l9.sdk-validation` passed |
| `L9.CI.MANDATORY_FINDINGS_ABSENT` | **fail** | 2 open mandatory findings present |
| `L9.CI.REPOSITORY_METADATA` | indeterminate | `l9.repository-metadata` cardinality 0 outside 1..1 |
| `L9.CI.LINT` | indeterminate | `l9.lint` cardinality 0 outside 1..1 |
| `L9.CI.TESTS` | indeterminate | `l9.tests` cardinality 0 outside 1..1 |
| `L9.CI.TRANSPORT_PACKET` | indeterminate | `l9.transport-packet` cardinality 0 outside 1..1 |

Dimensions: `producerTrust` 1, `evidenceFreshness` 1, `evidenceCompleteness`
0.3333, `controlSatisfaction` 0.2857. Four controls carry a `missing-evidence`
Unknown; none was coerced to a pass. The decision is unsigned (local trust,
UNKNOWN-005).

| Output | sha256 |
|---|---|
| `decision.json` | `2a002fe8455fa41395db8455c2f32eb7b8e74b9bc3f991c553f89e1849c76824` |
| `evidence-manifest.json` | `e49de45cb2d70f673935fb95a4d4bb755650df2c3a59e2670b9861c48610ced8` |
| decision digest (`l9-assurance verify`) | `f4b3d060db5468ad41c04260f84ae99ac34866ed871101fa1ebd3c6a6f29ebdc` (`valid: true`, `signatureStatus: not-present`) |

## Step 4: decision versus the CI conclusion

The CI conclusion for this leg is **success**: both leg jobs and the run's
verdict passed. Assurance's decision is **fail**. That is a mismatch on
`L9.CI.MANDATORY_FINDINGS_ABSENT`.

The two `high` findings are Semgrep
`python.lang.security.audit.dangerous-subprocess-use-tainted-env-args` at
`.github/actions/run-repository-verification/run.py` and
`.github/actions/validate-bundle/validate.py`, both `disposition: open`, with
Core's classification `mode: advisory`. This is the same divergence recorded
as Mismatch A in
[`docs/campaigns/ci-fr01/lanes/ASSURANCE-QUALIFICATION.receipt.md`](../campaigns/ci-fr01/lanes/ASSURANCE-QUALIFICATION.receipt.md):

- Assurance owns which severities are mandatory and fails any open `high` or
  `critical` finding (`controls/ci/mandatory-findings.yaml:35-41`).
- Core's Semgrep policy maps this rule to `actions.env-sourced-argv`,
  `mode: advisory`, so Core's scan does not block on it.
- The call-site trace in that receipt found neither site tainted.

The mismatch stays open, unchanged by this lane: it is a policy divergence
between Core gating and Assurance's control (UNKNOWN-003), not an Assurance
defect. The four indeterminate controls have no producer observation in Core's
canary, so they are Unknown, not mismatches.

`L9.CI.SDK_VALIDATION` pass matches the leg's success.

## Step 5: replay

A second, independent `evaluate` over the same admitted evidence with the same
evaluation time produced a byte-identical `decision.json`
(`2a002fe8…76824`) and the same verified decision digest (`f4b3d060…ebdc`).

## Negative controls (executed, not asserted)

All four ran against the same qualifying input with the same received-at time.

| Control | Input change | Outcome | Evidence |
|---|---|---|---|
| Missing mandatory family | only `sdk-validation.json` admitted (no `l9.mandatory-findings`) | verdict **`indeterminate`** (exit 30), never `pass`; `L9.CI.MANDATORY_FINDINGS_ABSENT` indeterminate with `CONTROL_EVIDENCE_MISSING` | decision digest `9b32782075ecc834286505d92a635f430cf20f3ce6d3e53d2f236447397f125d` |
| Wrong head_sha | subject revision `0000…0001` | **refused**: 0 accepted, 2 rejected | `EVIDENCE_REVISION_MISMATCH` |
| Wrong repository | subject repository `Quantum-L9/l9-ci-sdk` | **refused**: 0 accepted, 2 rejected | `EVIDENCE_SUBJECT_MISMATCH` |
| Tampered artifact digest | `artifacts[0].digest.value` set to 64 zeros, `observationId` unchanged (file sha256 `74a2d946…`) | **refused**: 0 accepted, 1 rejected | `EVIDENCE_PAYLOAD_DIGEST_MISMATCH` |

## Supplementary (evaluation-only): SDK v2.1.1 observations

| Field | Value |
|---|---|
| Run | [48921825258](https://github.com/Quantum-L9/l9-ci-core/actions/runs/48921825258), `pull_request`, head `17d3bca4e8434d96d7f3c17d991abae56a2220e0` (`agent/claude-code/CIA-CORE-SDK-PIN-2.1.1-step2`), conclusion **failure** |
| Why the run is red | only the verdict job `Promotion canary (Core)` failed: "the pull request changes the analyze steps, but its embedded base leg is not the base tip's" (a stale render on that pull request, not a scan result). Leg jobs `Canary Quantum-L9/l9-ci-core` (150464365976) and `(nightly scan)` (150462698906) succeeded |
| Leg | `Quantum-L9/l9-ci-core@6d5e866f089486830fe02807b999adb3737e8a03` (Plan job log) |
| Artifact | id **16593947204**, zip sha256 `a850f88aaa519b030f23ff49a17ccfd8410509ce9736cf692331ffdda1039961` (equals GitHub's `digest`) |
| Observations | `mandatory-findings.json` `ac859cbe0ea47465f72f1ea191f48af8845f62b8203d18fb34641e042f5115b3` (`sha256:3ef1dcc7…a99e7`), `sdk-validation.json` `5f3e407d540fd9a30af22980ebe25a1cf3503dd07a2816b3a6d469d7f1142ce6` (`sha256:702f486e…afc37`); producer `l9-ci-sdk` **2.1.1** |
| Admission | 2 accepted, 0 rejected, 0 quarantined |
| Decision | `fail`, `dec_f0cf8e3448c3bebda99abc7f21cf34a22b086ef4`; `decision.json` `fc41e509636bf70cb608a989dd198702a5fce22ce22873f9a2c3db8ed250c6a7`, digest `6faa82b80a2b333247f701d6534928b00dca5d6a035c3ba8c56cd21ac3451711`; replay byte-identical |
| Controls | same as the qualifying input: the same two advisory-classified `high` findings fail `L9.CI.MANDATORY_FINDINGS_ABSENT` (10 findings, 2 `high`); `L9.CI.SDK_VALIDATION` pass; four indeterminate |
| Negative controls | the same four, all with the same outcomes (`indeterminate` / `EVIDENCE_REVISION_MISMATCH` / `EVIDENCE_SUBJECT_MISMATCH` / `EVIDENCE_PAYLOAD_DIGEST_MISMATCH`) |

Fixtures: [`tests/fixtures/qualification/core-canary-48921825258/`](../../tests/fixtures/qualification/core-canary-48921825258/).

SDK v2.1.1 observations admit and evaluate identically to 2.1.0 under
Assurance v2.1.1. They become a qualifying input once a completed green run
carries them (F1).

## Findings

| # | Finding | Owner | State |
|---|---|---|---|
| F1 | No completed green CI run carries SDK v2.1.1 observations yet (the 2.1.1 canary run is red on a stale embedded base) | Core SDK-pin lane (`CIA-CORE-SDK-PIN-2.1.1`) | open; re-run this qualification on its first green run |
| F2 | `docs/producers/l9-ci-sdk.md` says the registry is `pending`; the loaded registry is `trusted` | Assurance docs owner | open; outside this lane's write paths |
| F3 | `L9.CI.MANDATORY_FINDINGS_ABSENT` disagrees with Core's verdict on advisory-classified `high` findings (UNKNOWN-003, Mismatch A of 2026-12-09) | CTO, to assign the Core gating or Assurance policy owner | open; unchanged by this lane |

Assurance stays shadow-only.
