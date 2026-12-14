# Assurance operational activation (CI-ASSURANCE-ACTIVATION-2026-12-13)

Independent evaluation of evidence Core already produced, with the released
evaluator, and the binding that makes it routine. Shadow and advisory
throughout: nothing here promotes Assurance, makes it a required check, or
changes a policy, registry, threshold or Core verdict (L9-PROMOTION-001,
L9-EVIDENCE-001).

## Coordinates

| Component | Revision |
|---|---|
| Evaluator | `l9-assurance` v2.1.1, commit `3ed260355a13c8bd40886fc833bf2bb1fef8cc4d`, embedded protocol bundle, profile `l9.pull-request`, policy `l9.organization-default` |
| Producer | `l9-ci-sdk` v2.1.1 (tag object `94a9eec6`, commit `0ce94d7dff969cc0dc2c5474875ed33774ef796a`); observation schema sha256 `219cbd11edb958e09578d0450469acdd85c357d18ca1de9356cd270290c56b6a` |
| Evidence | `Quantum-L9/l9-ci-core` run [49089340838](https://github.com/Quantum-L9/l9-ci-core/actions/runs/49089340838), "Nightly findings sink (Core)", `schedule`, attempt 1, head `afbaa1aab457683d71fa75f3dd9543b7eafaebed`, conclusion `failure` |

No CI run was rerun or redispatched.

## WP1: the existing nightly evidence

**Census.** The run planned 29 repositories and uploaded 29
`l9-assurance-observations-shadow-nightly-*` artifacts. All 29 were retrieved
through the REST API. Every zip's sha256 equals the digest GitHub reports, and
none had expired (they expire 2026-12-27). That is 67 observations: 29
`l9.mandatory-findings`, 29 `l9.sdk-validation`, and 9
`l9.repository-metadata`. All 67 are `l9-ci-sdk` 2.1.1, none carries
`producer.buildDigest`, and all 67 validate against the pinned SDK schema.
No artifact was rejected or unavailable.

**Binding.** Each subject's revision comes from the run's Plan job log
(`tools/nightly_sink.py plan`, job 151002054050), one `owner/name@sha` line per
planned repository. It is not taken from the observations or from the run head
(`afbaa1aa…`), which is Core's workflow revision. The four repositories with
local clones (Assurance `cc475c4a`, Core `afbaa1aa`, SDK `0ce94d7d`, Harness
`c0d16f43`) match their main heads. Every observation's own subject equals the
planned subject. The nightly checks out `main` directly, so there is no merge
revision.

**Admission and evaluation.** For each subject: `evidence admit` received the
original bytes, with received-at set to the latest `execution.completedAt`. Then
`evaluate` ran twice with that evaluation time, and `verify` checked the
decision. Result: 67 accepted, 0 rejected, 0 quarantined, and 0 duplicates.
Both evaluations were byte-identical for all 29 subjects, and every decision
verified `valid: true` (unsigned, `signatureStatus: not-present`).

| Verdict | Subjects |
|---|---|
| `fail` | 11 |
| `indeterminate` | 18 |
| `pass` | 0 |

**Negative controls**, executed on the Harness subject: without
`l9.mandatory-findings`, `L9.CI.MANDATORY_FINDINGS_ABSENT` is `indeterminate`
(`CONTROL_EVIDENCE_MISSING`). A wrong revision is rejected with
`EVIDENCE_REVISION_MISMATCH`, a wrong repository with
`EVIDENCE_SUBJECT_MISMATCH`, and a tampered artifact digest with
`EVIDENCE_PAYLOAD_DIGEST_MISMATCH`.

### Decision matrix (every subject)

Controls in order: revision consistency, SDK validation, mandatory findings,
repository metadata, lint, tests, transport packet (P pass, F fail, I
indeterminate). "CI" is the leg job's conclusion. Every red leg failed only
"Update the nightly findings issue and apply the ratchet" (open-count rise);
`l9-constellation-ingest` also failed `pip-audit`.

| Subject | Revision | Artifact | Obs | Verdict | Decision digest | CI | Controls |
|---|---|---|---|---|---|---|---|
| .github | `56e0bb2570e3` | 16666325489 | 2 | indeterminate | `b918de2abb7b` | failure | P P P I I I I |
| Cognitive.Engine.Graphs | `bd6c2b379c5f` | 16665667489 | 2 | fail | `bbdca563ae1f` | failure | P P F I I I I |
| Constellation.Gate | `1f96144df8fc` | 16665578103 | 2 | indeterminate | `e35a14401426` | success | P P P I I I I |
| Cursor-Governance | `3a6f5297356d` | 16665608234 | 2 | indeterminate | `41a4dd04020a` | failure | P P P I I I I |
| Enrichment.Inference.Engine | `bf904a5a840f` | 16665578341 | 2 | indeterminate | `59ad07531688` | failure | P P P I I I I |
| Gate_SDK | `398e3f094bef` | 16666130906 | 2 | indeterminate | `4e2570283eac` | success | P P P I I I I |
| **l9-assurance** | `cc475c4a81ee` | 16666101393 | 3 | fail | `fe64efe2b84e` | failure | P P P F I I I |
| **l9-ci-core** | `afbaa1aab457` | 16666031576 | 2 | fail | `139fb4600029` | failure | P P F I I I I |
| **l9-ci-debt-intelligence** | `1c71bb33aecd` | 16665453351 | 2 | indeterminate | `507020ae653e` | failure | P P P I I I I |
| **l9-ci-debt-lsp** | `5a6172f07575` | 16665906816 | 2 | indeterminate | `dd4e23572392` | failure | P P P I I I I |
| **l9-ci-debt-resolver** | `93c7da384142` | 16666300583 | 2 | indeterminate | `dae29fcb4ac4` | failure | P P P I I I I |
| **l9-ci-sdk** | `0ce94d7dff96` | 16665846997 | 3 | indeterminate | `ec05b7be80ef` | failure | P P P P I I I |
| l9-cognitive-runtime | `50621935a3b7` | 16665263075 | 2 | indeterminate | `5d4ae42a5d9a` | success | P P P I I I I |
| l9-conformance | `e16c04774cc5` | 16665512770 | 2 | indeterminate | `33bc6672b70c` | failure | P P P I I I I |
| l9-constellation-ingest | `eb900366acb0` | 16665902170 | 2 | indeterminate | `11f2288adf61` | failure | P P P I I I I |
| l9-constellation-topology | `1ddf7cf94464` | 16666130901 | 3 | fail | `05f577552539` | failure | P P P F I I I |
| l9-deploy | `ffff24128d24` | 16665378903 | 3 | fail | `d346bb76a50b` | failure | P P P F I I I |
| l9-graphiti-memory | `d284586ae383` | 16665347739 | 2 | fail | `dbbd6d6a775d` | success | P P F I I I I |
| **l9-harness** | `c0d16f4312df` | 16665292979 | 3 | fail | `8a06b662d8b6` | failure | P P P F I I I |
| l9-meta-injector | `67fccdbd9542` | 16666006135 | 2 | indeterminate | `df6fd6e19dde` | failure | P P P I I I I |
| l9-node-template | `5c2d93ae9273` | 16665581871 | 3 | fail | `0336a2f67f64` | failure | P P P F I I I |
| **l9-observability-core** | `c99b1d105933` | 16665906809 | 2 | indeterminate | `aabdba6bed94` | success | P P P I I I I |
| **l9-pr-repair** | `771659663836` | 16665746627 | 3 | fail | `333c76e6f96a` | success | P P P F I I I |
| l9-repo-template | `13ad0e40e240` | 16666211282 | 2 | indeterminate | `e598c84a9d1a` | failure | P P P I I I I |
| l9-semantic-compiler-engine | `0f3e789fc55a` | 16665996552 | 2 | indeterminate | `e37d3cf757ee` | failure | P P P I I I I |
| l9-state | `6e95a0a3f323` | 16666111290 | 2 | indeterminate | `65d66e39b14d` | failure | P P P I I I I |
| Quantum-Website-Cursor | `2ca0a961e0c1` | 16666135774 | 2 | indeterminate | `3171cc1a7c9f` | success | P P P I I I I |
| SEO-Bot | `bce953fbdfc7` | 16665078913 | 3 | fail | `f4e757e8f320` | success | P P P F I I I |
| Website-Bot | `41f2573bfff2` | 16665667388 | 3 | fail | `a8419e308e12` | success | P P P F I I I |

The nine CI constellation repositories are in bold.

**Comparison with CI.** Compared at the verdict level, there are 7
agreements (Assurance `fail`, leg `failure`), 4 disagreements (Assurance
`fail`, leg `success`: graphiti-memory, pr-repair, SEO-Bot, Website-Bot) and 18
incomparable subjects (Assurance `indeterminate`). Even in the agreements the
reasons differ. The nightly leg judges a findings ratchet, while Assurance
judges the `l9.pull-request` controls. The pull-request profile is the only one
Release-zero defines, so a nightly subject is evaluated against controls written
for a pull request.

### Why the failures fail

- **`L9.CI.MANDATORY_FINDINGS_ABSENT`** fails on 3 subjects (4 findings). The
  same Semgrep rule causes every one:
  `python.lang.security.audit.dangerous-subprocess-use-tainted-env-args`.
  - Core: `.github/actions/validate-bundle/validate.py:74` and
    `.github/actions/run-repository-verification/run.py:1417`.
  - Cognitive.Engine.Graphs: `tools/scanner_outcomes.py:296`.
  - l9-graphiti-memory: `tools/phase6/scripts/collect_host_evidence.py:90`.

  See WP4.
- **`L9.CI.REPOSITORY_METADATA`** fails on 8 subjects and passes on the SDK. The
  observation records genuine drift: the committed `MANIFEST.md` differs from
  the one the SDK's projector renders from repository truth. That was confirmed
  independently, not taken from the observation. Rendering the SDK manifest
  locally at the planned revision reproduces the observation's artifact digest
  byte for byte (Harness `76cc7fdf…`, Assurance `dcb6bfc0…`), and it differs
  from the committed file (Harness `6082c072…`, Assurance `12da2f88…`); the
  SDK's own manifest matches (`83f03ccf…`). The cause is an ownership
  conflict, not stale files: Harness and Assurance generate `MANIFEST.md` with
  their own generators, in their own formats ("# Manifest", bound into their
  own source-identity checks), while `l9.repository-metadata` compares it with
  the SDK's "# Consolidated Manifest". Regenerating either side would break the
  other side's check. Routed (blocker B3).

## WP2: Harness evidence compatibility (Quantum-L9/l9-harness)

| Defect | Disposition |
|---|---|
| D1: the six `fixtures/sdk/valid` fixtures fail the SDK 2.1.1 schema | Fixed. The extension namespace `quantum-l9.fixture` is renamed to `l9.fixture`, which matches the SDK's `propertyNames` pattern, and the null `subject.revision.treeDigest` is dropped (the schema allows an omitted digest, not a null one). The fixtures keep their intent. The fixture manifest and derived inventories are regenerated by the repository's own generators. All 6 pass the pinned schema. `fixtures/sdk/invalid/missing-fields.json` still fails it. |
| D2: the diagnostic validator required `producer.buildDigest` | Fixed at the consumer. The producer contract (SDK schema) and Assurance's `ProducerIdentity` both require only `id` and `version`, and the SDK emits a build digest only when one is supplied. The diagnostic validator now requires the same two fields, and still rejects a `buildDigest` that is present but not a sha256 digest object. Build-identity qualification remains production authority (`contracts/sdk.py` `validate_sdk_authority`), unchanged. |
| Production SDK manifest | Deferred, as directed. No manifest was built, and `plan` and `run` were not used. |

Evidence: all 67 genuine nightly observations are rejected by the pre-fix
validator (`producer:missing-buildDigest`). After the fix, `l9-harness collect`
indexes 67/67 as structurally valid. Both collections are byte-identical, both
packages are byte-identical, and `l9-harness replay` reports `pass` for all 29
subjects. The new tests fail against the pre-fix validator (12 of 23).
Repository validation passes 27/27 in a clean tree.

## WP3: evidence supply for the seven controls

| Control | Family | Producer path today | State |
|---|---|---|---|
| `EVIDENCE_REVISION_CONSISTENCY` | (all admitted) | Assurance itself | Evaluated: pass on 29/29 |
| `SDK_VALIDATION` | `l9.sdk-validation` | SDK `observation project-sdk-validation`, invoked by Core `central-semgrep.yml` and its renders (nightly sink, canary scan leg) | Supplied on 29/29 nightly subjects |
| `MANDATORY_FINDINGS_ABSENT` | `l9.mandatory-findings` | SDK `observation project-mandatory-findings`, same invocation | Supplied on 29/29 |
| `REPOSITORY_METADATA` | `l9.repository-metadata` | SDK `observation project-repository-metadata`, same invocation, only where a `MANIFEST.md` is committed | Supplied on 9/29. Format conflict: B3 |
| `LINT` | `l9.lint` | none | Blocked: B1 |
| `TESTS` | `l9.tests` | none | Blocked: B1 |
| `TRANSPORT_PACKET` | `l9.transport-packet` | none | Blocked: B2 |

Every control's requirement is the same: producer `l9-ci-sdk`, minimum check
version 1.0.0, cardinality 1..1 and exact-revision binding. All seven are
mandatory under `l9.organization-default`.

- **B1 (lint, tests).** The only factual source is Core's
  `l9.core-analyze-receipt/v4`, and it never exists at a revision the nightly
  evaluates.
  - Organization CI (Analyze) runs on `pull_request` only, and its receipts bind
    the PR revision. For example, l9-harness run 48931705166 binds `25a2fb4f…`,
    not main.
  - The nightly runs scans, not tests. `nightly-full-suite.yml` does run every
    repository's whole `test` phase at the same planned main heads through
    `run-repository-verification`, which writes `phases.json` and the pytest
    session report. That workflow writes and uploads no receipt, though.
  - Even a receipt would not prove a pass today. The Harness receipt above is
    `verdict.result: incomplete`, because Core's `.l9/pr-classes.json` declares
    no test roots for it (`collection_complete: unknown`). Its `check` phase is
    `pass` with no typed lint result.

  The SDK has no projector that derives `l9.tests` or `l9.lint` from a receipt.
  `observation build --status` would assert a status, which is exactly what must
  not stand in for evidence. Core's owner decision on #144 (2026-11-18, option
  A) keeps these families out of Core until a named producer exists. The
  smallest transition is two steps:
  1. An SDK projector `observation project-tests --receipt` mapping receipt
     `verdict.result` `pass` to `passed`, `fail` to `failed`, and `incomplete`,
     `unknown` or `cancelled` to `error`, never `passed`.
  2. A Core binding in `nightly-full-suite.yml` that writes the existing receipt
     (`tools/analyze_receipt.py write`) and invokes that projector.

  Core's nightly workflows are actively owned by campaign `cir-2026-12-12`
  (#572 merged 2026-12-13, #573 open), so this is handed off, not implemented.
  Lint needs the same receipt, plus a decision on whether the make-v2 `check`
  phase is the lint obligation.
- **B2 (transport packet).** No validator exists. The SDK has a
  `PacketEnvelope` migration-debt scanner and Semgrep rules, which are not a
  packet validation, and no workflow validates a transport packet. Nothing may
  be inferred from artifact upload or bundle validation. The control stays
  indeterminate. The prerequisite is a named validator and an applicability
  rule, because most repositories carry no transport packet.
- **B3 (repository metadata).** This is the ownership conflict described under
  WP1. The owner of `MANIFEST.md`'s format has to be named: the SDK projector,
  or each repository's own generator (in which case the projector reads the
  repository's declared generator).

No new scan, lint run, test run or transport invocation was introduced.

## WP4: the policy disagreement

The finding Assurance #70 recorded still exists at Core `afbaa1aa`. The two
`high` findings are now at `validate.py:74` and `run.py:1417-1429`, both
`disposition: open`, and the same rule fails two more repositories (above).

- Core's org finding policy, `semgrep-policy.yaml` version 4, classifies this
  rule `actions.env-sourced-argv` as `advisory`. Its stated reason: composite
  actions receive inputs only through env, the argv lists run with
  `shell=False` after validation, and the rule's only sanitizer (`shlex.quote`)
  is for shell strings. The policy also says such findings are "reviewed per
  finding".
- Assurance's `L9.CI.MANDATORY_FINDINGS_ABSENT` fails any open `high` or
  `critical` finding (`no-matching-findings`, `controls/ci/mandatory-findings.yaml`).
  Under the SDK integration contract, Assurance owns which severities are
  mandatory.
- No admitted record resolves the conflict:
  - Core's finding-waiver ledger (`finding-waivers.yaml`) is empty.
  - The SDK projects every finding as `disposition: open`
    (`l9_ci/integration/observation.py`), so a per-finding review could not
    reach Assurance even if one were recorded.
  - An Assurance waiver is limited to 7 days and the repository-owner or
    security-owner roles, so it cannot carry a standing org classification.

This is a genuine authority conflict, so a decision packet goes to the Founder
(final campaign report). Nothing was suppressed, severity is unchanged, and
Assurance continues to report `fail`. The conflict blocks promotion, not shadow
evaluation.

## WP5: routine shadow consumption

No recurring consumer of these artifacts exists:

- `core-nightly-feedback.yml` hands failed sinks to the Resolver.
- Assurance's `cross-repo-sdk.yml` proves the SDK seam on synthetic output.

**Owner.** The recurring consumer belongs to Core, not to Assurance or Harness:

- Assurance's `AGENTS.md` forbids network clients, CI orchestration and GitHub
  publication. Its `.l9/repo-spec.yaml` (`transport.rationale`) says "l9-ci-core
  owns transport and publication".
- Harness's `SPECIFICATION.md` (conflict rule, section 187) gives Core
  "authoritative orchestration, byte-preserving transport, and publication". It
  also says Core "MAY invoke Harness in non-authoritative shadow mode" (section
  1909).

A first implementation in Assurance (a REST collector plus a scheduled job on
`cross-repo-sdk.yml`) crossed that boundary. It was withdrawn from this change
before merge.

**Smallest binding (Core, handed off).** Core's nightly workflows are actively
owned by campaign `cir-2026-12-12`: #572 merged 2026-12-13 and #573 is open. So
this is a handoff, not a Core change. Add one job to `nightly-sink.yml`
(generated by `tools/nightly_sink.py`):

- **Trigger.** `needs: [plan, nightly]`, `if: always()` once the plan resolved.
  It reads the same run's artifacts with `actions/download-artifact`, so there
  is no cross-repository download, no new token and no new schedule.
- **Subject.** Bind each subject from `needs.plan.outputs.matrix`
  (`repository`, `revision`), which is the plan the scan ran on, never from the
  observations.
- **Tooling.** Install the released evaluator `l9-assurance` at `3ed26035`
  (v2.1.1) and `l9-harness` at the merge commit of Quantum-L9/l9-harness#45,
  both by full SHA. Without #45, Harness rejects every genuine observation.
- **Per subject:**
  1. `l9-harness collect`, then `l9-harness package`, on the downloaded
     observations.
  2. `l9-assurance evidence admit` on the original bytes.
  3. `evaluate` twice with the same evaluation time, which is the latest
     `execution.completedAt`.
  4. `verify`.
  5. Require byte-identical replay.
- **Categories.** Compare each decision with the leg job's conclusion and
  record it as `agreement`, `disagreement`, `missing-evidence`,
  `invalid-evidence` (digest, archive or subject mismatch, or Assurance
  rejection) or `malfunction` (unexpected exit code, unverifiable decision, or
  non-identical replay).
- **Publication.** Write a step summary and upload one artifact. The job is red
  only on malfunction. It is advisory, never in the sink's verdict and never a
  required check.

**Evidence that this binding works.** The withdrawn implementation was tested
locally against run 49089340838 before removal:

- It reproduced all 29 WP1 decisions byte for byte: 7 `agreement`, 4
  `disagreement` and 18 `missing-evidence`.
- Two consecutive runs gave identical output.
- Fetching took about 20 s, and evaluating 29 subjects about 29 s.
- Its tests covered every category: a tampered archive, an unavailable
  artifact, a wrong revision, a path-traversal archive, a contract-violating
  evaluator and a nondeterministic evaluator.

The withdrawn code (`scripts/shadow_consume.py` and its tests) is commit `50d8fad` on this change's branch, kept as a reference for Core's job. Inside Core, the fetch step becomes `download-artifact`. Recurring hosted
operation is **not demonstrated** until Core lands the job.

## Remaining authority-promotion prerequisites

1. Every mandatory control has a producer (B1 to B3).
2. The WP4 policy conflict is resolved.
3. A completed green run carries a full evidence set and agrees.
4. Decisions are signed: they are unsigned today (local trust).
5. The Harness production SDK authority manifest exists (deferred).
6. A separate authorization to promote is given.
