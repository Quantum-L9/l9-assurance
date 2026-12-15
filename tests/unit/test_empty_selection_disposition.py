"""`L9.CI.TESTS` disposition of an empty test selection (CICV-Q5, Core #588).

Core #588 records an authoritative empty selection (the scope tool selected no
test and none ran) as receipt v4's `pass` with nothing run. The `l9.tests`
producer projects it as `skipped` and marks it explicitly with
`extensions["l9.tests"] == {"selection": "authoritative_empty", "executed": 0}`.

CICV-Q5 (CTO answer MC-A280) binds the disposition:

- an authoritative empty selection satisfies the control, with nothing run;
- a non-authoritative empty selection stays indeterminate;
- the decision carries the empty selection explicitly, so "nothing ran" never
  reads as "tests passed" (its own reason code and message);
- authority comes only from the producer's marker, never from a missing or
  empty list;
- no change to the control, its policy class or any schema.

Each observation is admitted with the live registries and evaluated with the
live pull-request profile.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from l9_assurance.testing.builders import build_observation

RECEIVED = "2026-12-15T12:00:00Z"
EVALUATED = "2026-12-15T12:00:01Z"
MARKER = {"selection": "authoritative_empty", "executed": 0}


def _configuration() -> dict[str, Any]:
    from l9_assurance.cli import load_configuration

    return load_configuration()


def _tests_control(observation: dict[str, Any]) -> dict[str, Any]:
    from l9_assurance.controls.resolve import resolve_profile
    from l9_assurance.evaluator import evaluate
    from l9_assurance.evidence import admit_observations

    configuration = _configuration()
    report = admit_observations(
        [observation],
        {
            "subject": observation["subject"],
            "producerRegistry": configuration["producerRegistry"],
            "checkRegistry": configuration["checkRegistry"],
            "receivedAt": RECEIVED,
            "channel": "local",
        },
    )
    assert [result["status"] for result in report["results"]] == ["accepted"]
    decision = evaluate(
        observation["subject"],
        resolve_profile(configuration["profile"], configuration["controls"]),
        {"policy": configuration["policy"], "waivers": []},
        report["accepted"],
        {"decisionId": "dec_empty_selection", "evaluationTime": EVALUATED},
    )
    result: dict[str, Any] = next(
        item for item in decision["controlResults"] if item["controlId"] == "L9.CI.TESTS"
    )
    return result


def _observation(status: str, extensions: Any = None) -> dict[str, Any]:
    observation = build_observation(status=status)
    if extensions is not None:
        observation["extensions"] = extensions
    return observation


def test_authoritative_empty_selection_satisfies_the_tests_control_explicitly() -> None:
    result = _tests_control(_observation("skipped", {"l9.tests": dict(MARKER)}))
    assert result["status"] == "pass"
    assert "unknownCategory" not in result
    [reason] = result["reasons"]
    # Its own code: never the code a run that executed tests reports.
    assert reason["code"] == "CONTROL_REQUIREMENT_SATISFIED_EMPTY_SELECTION"
    assert reason["code"] != "CONTROL_REQUIREMENT_SATISFIED"
    assert "authoritative_empty" in reason["message"]
    assert "executed 0" in reason["message"]


@pytest.mark.parametrize("executed", [0.0, -0.0], ids=["zero-float", "negative-zero"])
def test_a_canonically_zero_count_is_the_same_marker(executed: float) -> None:
    # canonical_json writes 0, 0.0 and -0.0 alike as "0": one evidence
    # identity, so one verdict (replay boundary).
    marker = {"selection": "authoritative_empty", "executed": executed}
    result = _tests_control(_observation("skipped", {"l9.tests": marker}))
    assert result["status"] == "pass"
    assert [r["code"] for r in result["reasons"]] == [
        "CONTROL_REQUIREMENT_SATISFIED_EMPTY_SELECTION"
    ]


def test_the_verdict_survives_a_canonical_round_trip() -> None:
    from l9_assurance.evidence.canonical import canonical_json

    for executed in (0, 0.0):
        observation = _observation(
            "skipped", {"l9.tests": {"selection": "authoritative_empty", "executed": executed}}
        )
        reloaded = json.loads(canonical_json(observation))
        assert canonical_json(reloaded) == canonical_json(observation)
        assert _tests_control(reloaded)["status"] == _tests_control(observation)["status"]


def test_skipped_without_a_marker_stays_indeterminate() -> None:
    result = _tests_control(_observation("skipped"))
    assert result["status"] == "indeterminate"
    assert [r["code"] for r in result["reasons"]] == ["CONTROL_EVIDENCE_SKIPPED"]


@pytest.mark.parametrize(
    "extensions",
    [
        {},
        {"l9.tests": {}},
        {"l9.tests": {"selection": "authoritative_empty"}},
        {"l9.tests": {"executed": 0}},
        {"l9.tests": {"selection": "empty", "executed": 0}},
        {"l9.tests": {"selection": None, "executed": 0}},
        {"l9.tests": {"selection": "authoritative_empty", "executed": 1}},
        {"l9.tests": {"selection": "authoritative_empty", "executed": False}},
        {"l9.tests": {"selection": "authoritative_empty", "executed": "0"}},
        {"l9.tests": {"selection": "authoritative_empty", "executed": 0.5}},
        {"l9.tests": {"selection": "authoritative_empty", "executed": None}},
        {"l9.tests": {**MARKER, "note": "extra"}},
        {"l9.tests": ["authoritative_empty", 0]},
        {"l9.other": dict(MARKER)},
    ],
    ids=[
        "no-namespace",
        "empty-marker",
        "no-executed",
        "no-selection",
        "non-authoritative",
        "null-selection",
        "executed-one",
        "executed-bool",
        "executed-string",
        "executed-fraction",
        "executed-null",
        "extra-key",
        "not-an-object",
        "other-namespace",
    ],
)
def test_a_non_authoritative_or_malformed_marker_stays_indeterminate(extensions: Any) -> None:
    result = _tests_control(_observation("skipped", extensions))
    assert result["status"] == "indeterminate"
    assert [r["code"] for r in result["reasons"]] == ["CONTROL_EVIDENCE_SKIPPED"]


def test_the_marker_never_changes_a_failed_or_passed_result() -> None:
    marked = {"l9.tests": dict(MARKER)}
    failed = _tests_control(_observation("failed", marked))
    assert failed["status"] == "fail"
    assert [r["code"] for r in failed["reasons"]] == ["CONTROL_POSITIVE_FAILURE"]
    passed = _tests_control(_observation("passed", marked))
    assert passed["status"] == "pass"
    assert [r["code"] for r in passed["reasons"]] == ["CONTROL_REQUIREMENT_SATISFIED"]
    error = _tests_control(_observation("error", marked))
    assert error["status"] == "indeterminate"
    assert [r["code"] for r in error["reasons"]] == ["CONTROL_EVIDENCE_ERROR"]


def test_the_marker_only_applies_to_the_tests_check() -> None:
    from l9_assurance.controls.evaluate import assess_control

    control = {
        "id": "L9.TEST.OTHER",
        "evaluation": {"type": "all-requirements-satisfied"},
        "evidenceRequirements": [
            {
                "producer": "l9-ci-sdk",
                "check": "l9.lint",
                "cardinality": {"minimum": 1, "maximum": 1},
                "acceptedExecutionStatus": ["passed", "failed", "error", "skipped"],
            }
        ],
    }
    evidence = [
        {
            "envelope": {"evidenceId": "ev-lint"},
            "observation": {
                "producer": {"id": "l9-ci-sdk"},
                "check": {"id": "l9.lint", "version": "1.0.0"},
                "execution": {"status": "skipped"},
                "extensions": {"l9.tests": dict(MARKER)},
            },
        }
    ]
    result = assess_control(control, evidence, {"kind": "git-revision"})
    assert result["status"] == "indeterminate"
    assert [r["code"] for r in result["reasons"]] == ["CONTROL_EVIDENCE_SKIPPED"]
