"""Requirement reduction inside one control must not mask a positive failure.

Regression for R-ASSUR-F1 (campaign rem-ci-meta-topo): ``_assess_requirements``
set ``status = "indeterminate"`` on a cardinality violation without the
``status != "fail"`` guard every other non-pass branch carries. A control whose
first requirement positively failed and whose second requirement had no
evidence therefore reported ``indeterminate``, and the same evidence produced a
different status depending on requirement order.
"""

from __future__ import annotations

from itertools import permutations
from typing import Any

import pytest

from l9_assurance.controls.evaluate import assess_control

SUBJECT: dict[str, Any] = {
    "kind": "pull-request",
    "repository": {"host": "github.com", "owner": "Quantum-L9", "name": "example"},
    "revision": {"commit": "0" * 40},
}


def _requirement(check: str) -> dict[str, Any]:
    return {
        "producer": "l9-ci-sdk",
        "check": check,
        "cardinality": {"minimum": 1, "maximum": 1},
        "acceptedExecutionStatus": ["passed", "failed", "error", "skipped"],
    }


def _evidence(check: str, status: str) -> dict[str, Any]:
    return {
        "envelope": {"evidenceId": f"ev-{check}"},
        "observation": {
            "producer": {"id": "l9-ci-sdk"},
            "check": {"id": check, "version": "1.0.0"},
            "execution": {"status": status},
        },
    }


def _control(requirements: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "id": "L9.TEST.MULTI",
        "evaluation": {"type": "all-requirements-satisfied"},
        "evidenceRequirements": requirements,
    }


@pytest.mark.parametrize(
    "order",
    list(permutations(["l9.check.failed", "l9.check.missing"])),
    ids=lambda order: ">".join(order),
)
def test_positive_failure_is_not_masked_by_a_missing_requirement(order: tuple[str, ...]) -> None:
    control = _control([_requirement(check) for check in order])
    evidence = [_evidence("l9.check.failed", "failed")]

    result = assess_control(control, evidence, SUBJECT)

    assert result["status"] == "fail"
    assert "unknownCategory" not in result
    codes = {reason["code"] for reason in result["reasons"]}
    assert {"CONTROL_POSITIVE_FAILURE", "CONTROL_CARDINALITY_VIOLATION"} <= codes


@pytest.mark.parametrize(
    "order",
    list(permutations(["l9.check.failed", "l9.check.over"])),
    ids=lambda order: ">".join(order),
)
def test_positive_failure_is_not_masked_by_an_excess_requirement(order: tuple[str, ...]) -> None:
    control = _control([_requirement(check) for check in order])
    evidence = [
        _evidence("l9.check.failed", "failed"),
        _evidence("l9.check.over", "passed"),
        {**_evidence("l9.check.over", "passed"), "envelope": {"evidenceId": "ev-over-2"}},
    ]

    result = assess_control(control, evidence, SUBJECT)

    assert result["status"] == "fail"


def test_missing_requirement_alone_stays_indeterminate() -> None:
    control = _control([_requirement("l9.check.passed"), _requirement("l9.check.missing")])
    evidence = [_evidence("l9.check.passed", "passed")]

    result = assess_control(control, evidence, SUBJECT)

    assert result["status"] == "indeterminate"
    assert result["unknownCategory"] == "missing-evidence"
