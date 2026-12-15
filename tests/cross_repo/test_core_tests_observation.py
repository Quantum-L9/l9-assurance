"""Real Core-projected ``l9.tests`` observations through admission and evaluation.

Core's nightly full suite projects one ``l9.tests`` observation per repository
with the SDK (``l9-ci-sdk`` 2.2.0, shadow mode) and hands it to assurance.
Every earlier proof of this seam fed an observation built inside the test;
this one feeds the observations Core actually produced, copied byte for byte
from the night's artifact (``tests/fixtures/core-full-suite-49517522402/SOURCE``
records the run, the artifact and each file's sha256), so a drift between what
Core emits and what assurance admits fails here (CICV-M62 AS-1).

Each observation is admitted against its own subject (the repository and
revision Core tested) with the live registries, and evaluated with the live
pull-request profile. The assertions are the execution-status mappings of
``L9.CI.TESTS`` only: ``passed`` satisfies it and ``error`` leaves it
indeterminate. Nothing is asserted about an empty test selection.

No SDK import is needed: the producer's output is the fixture.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "tests/fixtures/core-full-suite-49517522402"
RUN_ID = "49517522402"
RECEIVED = "2026-12-15T12:00:00Z"
EVALUATED = "2026-12-15T12:00:01Z"

#: The observation files and the sha256 SOURCE records for each.
OBSERVATIONS = {
    "l9-ci-sdk.passed.json": ("3443e2351e6a5571017d5437a29596a64d54d95925842367ee2f5e51a39e540b"),
    "cursor-governance.error.json": (
        "b55f364a77ff64ab7022a6303c1dd2594e36682e1038f62ee1ea74a8b1334d13"
    ),
}


def _observation(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURE / "observations" / name).read_text(encoding="utf-8"))
    return data


def _configuration() -> dict[str, Any]:
    from l9_assurance.cli import load_configuration

    return load_configuration()


def _admit(observation: dict[str, Any]) -> dict[str, Any]:
    from l9_assurance.evidence import admit_observations

    configuration = _configuration()
    report: dict[str, Any] = admit_observations(
        [observation],
        {
            "subject": observation["subject"],
            "producerRegistry": configuration["producerRegistry"],
            "checkRegistry": configuration["checkRegistry"],
            "receivedAt": RECEIVED,
            "channel": "local",
        },
    )
    return report


def _tests_control(observation: dict[str, Any]) -> dict[str, Any]:
    from l9_assurance.controls.resolve import resolve_profile
    from l9_assurance.evaluator import evaluate

    configuration = _configuration()
    report = _admit(observation)
    decision = evaluate(
        observation["subject"],
        resolve_profile(configuration["profile"], configuration["controls"]),
        {"policy": configuration["policy"], "waivers": []},
        report["accepted"],
        {"decisionId": "dec_core_tests_observation", "evaluationTime": EVALUATED},
    )
    result: dict[str, Any] = next(
        item for item in decision["controlResults"] if item["controlId"] == "L9.CI.TESTS"
    )
    return result


@pytest.mark.parametrize("name", sorted(OBSERVATIONS))
def test_the_fixture_is_the_artifacts_bytes(name: str) -> None:
    """The files are what SOURCE says Core produced, never hand-edited."""
    data = (FIXTURE / "observations" / name).read_bytes()
    assert hashlib.sha256(data).hexdigest() == OBSERVATIONS[name]
    assert RUN_ID in (FIXTURE / "SOURCE").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", sorted(OBSERVATIONS))
def test_a_real_core_observation_is_admitted(name: str) -> None:
    observation = _observation(name)
    assert observation["check"]["id"] == "l9.tests"
    assert observation["execution"]["runId"] == RUN_ID
    report = _admit(observation)
    assert report["rejectedCount"] == 0
    assert report["quarantinedCount"] == 0
    assert [result["status"] for result in report["results"]] == ["accepted"]


def test_passed_satisfies_the_tests_control() -> None:
    observation = _observation("l9-ci-sdk.passed.json")
    assert observation["execution"]["status"] == "passed"
    result = _tests_control(observation)
    assert result["status"] == "pass"
    assert [r["code"] for r in result["reasons"]] == ["CONTROL_REQUIREMENT_SATISFIED"]


def test_error_leaves_the_tests_control_indeterminate() -> None:
    observation = _observation("cursor-governance.error.json")
    assert observation["execution"]["status"] == "error"
    result = _tests_control(observation)
    assert result["status"] == "indeterminate"
    assert [r["code"] for r in result["reasons"]] == ["CONTROL_EVIDENCE_ERROR"]
