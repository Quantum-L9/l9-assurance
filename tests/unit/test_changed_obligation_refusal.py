"""Evidence admitted under one obligation is refused when the obligation changes.

CI-CONVERGENCE-2026-12-13, lane C, directive CICV-M43 (portable evidence,
refusal case c). The refusals exercised here already exist in the evaluator;
these tests pin them so a regression cannot silently re-admit evidence under
an obligation it no longer meets:

* a check version the check registry revokes is not admitted
  (``evidence/admission.py``, ``EVIDENCE_CHECK_UNAUTHORIZED``);
* a control whose ``minimumCheckVersion`` rises above the evidence's check
  version no longer counts that evidence, so the control is undecided and
  the decision is never ``pass`` (``controls/evaluate.py``
  ``_matches_requirement``);
* an evaluation selecting a profile or policy version other than the
  configured one is refused before any evidence is read
  (``cli/app.py`` ``_assert_selections``).
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from l9_assurance.cli import AssuranceEngine, run_cli

CLOCK = "2026-07-21T00:00:02.000Z"
TESTS_CONTROL = "L9.CI.TESTS"


def _control(decision: dict[str, Any], control_id: str) -> dict[str, Any]:
    return next(item for item in decision["controlResults"] if item["controlId"] == control_id)


def _evaluate_argv(profile: str, policy: str) -> list[str]:
    return [
        "evaluate",
        "--profile",
        profile,
        "--policy",
        policy,
        "--subject",
        "unused-subject.json",
        "--evidence",
        "unused-evidence",
        "--evaluation-time",
        CLOCK,
        "--output",
        "unused-output",
    ]


def test_baseline_tests_control_passes_on_the_valid_set(
    engine: AssuranceEngine, subject: dict, accepted: list[dict]
) -> None:
    # Control for the cases below: unchanged obligation, the same evidence passes.
    decision = engine.evaluate(subject, accepted, evaluation_time=CLOCK)
    assert _control(decision, TESTS_CONTROL)["status"] == "pass"


def test_revoked_check_version_is_not_admitted(
    trusted_config: dict, subject: dict, valid_observations: list[dict]
) -> None:
    config = deepcopy(trusted_config)
    tests = next(obs for obs in valid_observations if obs["check"]["id"] == "l9.tests")
    entry = next(
        item
        for item in config["checkRegistry"]["checks"]
        if item["id"] == "l9.tests" and item["version"] == tests["check"]["version"]
    )
    entry["revoked_versions"] = [tests["check"]["version"]]

    report = AssuranceEngine(config, clock=lambda: CLOCK).admit(
        subject, [tests], received_at=CLOCK
    )

    assert report["accepted"] == []
    assert report["rejectedCount"] == 1
    assert [reason["code"] for reason in report["results"][0]["reasons"]] == [
        "EVIDENCE_CHECK_UNAUTHORIZED"
    ]


def test_raised_minimum_check_version_does_not_count_older_evidence(
    trusted_config: dict, subject: dict, accepted: list[dict]
) -> None:
    config = deepcopy(trusted_config)
    control = next(item for item in config["controls"] if item["id"] == TESTS_CONTROL)
    for requirement in control["evidenceRequirements"]:
        requirement["minimumCheckVersion"] = "2.0.0"

    decision = AssuranceEngine(config, clock=lambda: CLOCK).evaluate(
        subject, accepted, evaluation_time=CLOCK
    )

    result = _control(decision, TESTS_CONTROL)
    assert result["status"] == "indeterminate"
    assert [reason["code"] for reason in result["reasons"]] == ["CONTROL_CARDINALITY_VIOLATION"]
    assert decision["verdict"] != "pass"


def test_profile_selection_at_another_version_is_refused() -> None:
    errors: list[str] = []
    code = run_cli(
        _evaluate_argv("l9.pull-request@2", "l9.organization-default@1"),
        stdout=lambda _: None,
        stderr=errors.append,
    )
    assert code == 41
    assert "Unsupported profile l9.pull-request@2" in errors[0]


def test_policy_selection_at_another_version_is_refused() -> None:
    errors: list[str] = []
    code = run_cli(
        _evaluate_argv("l9.pull-request@1", "l9.organization-default@2"),
        stdout=lambda _: None,
        stderr=errors.append,
    )
    assert code == 41
    assert "Unsupported policy l9.organization-default@2" in errors[0]
