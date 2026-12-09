# CI-FR01 Lane E: Assurance qualification (CI Activation Sprint II)

Lane spec from the CTO, carried beside the code it governs.

## Objective

Exercise the existing SDK-to-Assurance seam against the SDK revision that Core
consumes, read from Core main's admitted SDK pin. Inspect the native evidence
and the decisions it produces, and fix only existing compatibility failures.
Then check whether the existing Harness production prerequisites can be met
with artifacts that already exist. Where one cannot be met, record the exact
blocker (owner and smallest unblocker) and park it. Leave Observability Core
unchanged unless an existing runtime consumer has a handoff that can be
activated immediately.

## Repositories

- `Quantum-L9/l9-assurance`: push.
- `Quantum-L9/l9-ci-core`, `Quantum-L9/l9-ci-sdk`: read-only.

## Constraints

- Zero new features and zero architectural expansion. Do not write to
  `Quantum-L9/.github` or the Semantic Compiler, and do not depend on a
  Foundation admission that is still pending.
- Reuse the existing implementations, workflows, packages, infrastructure and
  credentials.
- Fix only defects that directly block this lane's activation outcome.
- Reconcile the repository's open corrective PRs before opening a new one.
- Never weaken tests, thresholds or promotion criteria, and keep every Unknown
  recorded as Unknown.

## Acceptance

1. The seam is executed against Core's SDK revision, with the native evidence
   and the decisions recorded (revisions, outputs, digests).
2. Each existing compatibility failure is either fixed with tests or named with
   its owner.
3. Each Harness production prerequisite is checked against the available
   artifacts and is either satisfied with evidence or parked with its exact
   blocker.
4. Required checks are green before any PR merges.

Receipt: [`ASSURANCE-QUALIFICATION.receipt.md`](ASSURANCE-QUALIFICATION.receipt.md).
