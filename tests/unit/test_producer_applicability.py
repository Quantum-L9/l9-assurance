"""A Gate SDK control is not-applicable only on the producer's marker (D-013)."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest

from l9_assurance.cli import AssuranceEngine

PACKET, ALIGNMENT = "l9.transport-packet", "l9.gate-sdk-alignment"
CONTROLS = {PACKET: "L9.CI.TRANSPORT_PACKET", ALIGNMENT: "L9.CI.GATE_SDK_ALIGNMENT"}
NO_SDK = {"applicability": "not_applicable", "basis": "no_gate_sdk_dependency"}
DEFINES = {"applicability": "not_applicable", "basis": "defines_gate_sdk"}


def _decide(
    engine: AssuranceEngine,
    subject: dict[str, Any],
    observations: list[dict[str, Any]],
) -> tuple[str, dict[str, dict[str, Any]]]:
    report = engine.admit(subject, observations, received_at="2026-07-21T00:00:02.000Z")
    assert report["rejectedCount"] == 0
    decision = engine.evaluate(
        subject,
        report["accepted"],
        evaluation_time="2026-07-21T00:00:03.000Z",
        admission_report=report,
    )
    return decision["verdict"], {r["controlId"]: r for r in decision["controlResults"]}


def _with(
    observations: list[dict[str, Any]], check: str, status: str, extensions: Any = None
) -> list[dict[str, Any]]:
    changed = deepcopy(observations)
    [target] = [o for o in changed if o["check"]["id"] == check]
    target["execution"]["status"] = status
    if extensions is not None:
        target["extensions"] = extensions
    return changed


def test_a_repository_without_the_sdk_passes_with_both_controls_not_applicable(
    engine: AssuranceEngine, subject: dict[str, Any], valid_observations: list[dict[str, Any]]
) -> None:
    observations = valid_observations
    for check in CONTROLS:
        observations = _with(observations, check, "skipped", {check: NO_SDK})
    verdict, results = _decide(engine, subject, observations)
    assert verdict == "pass"
    for control in CONTROLS.values():
        assert results[control]["status"] == "not-applicable"
        assert len(results[control]["evidenceRefs"]) == 1
        [reason] = results[control]["reasons"]
        assert reason["code"] == "CONTROL_NOT_APPLICABLE"
        assert "no_gate_sdk_dependency" in reason["message"]


@pytest.mark.parametrize(
    ("check", "status"), [(ALIGNMENT, "not-applicable"), (PACKET, "indeterminate")]
)
def test_the_sdk_itself_is_exempt_from_alignment_only(
    engine: AssuranceEngine,
    subject: dict[str, Any],
    valid_observations: list[dict[str, Any]],
    check: str,
    status: str,
) -> None:
    observations = _with(valid_observations, check, "skipped", {check: DEFINES})
    verdict, results = _decide(engine, subject, observations)
    assert results[CONTROLS[check]]["status"] == status
    assert verdict == ("pass" if status == "not-applicable" else "indeterminate")


@pytest.mark.parametrize("check", list(CONTROLS))
@pytest.mark.parametrize(
    ("status", "marker", "expected"),
    [
        ("skipped", None, "indeterminate"),
        ("skipped", {"applicability": "not_applicable"}, "indeterminate"),
        ("skipped", {**NO_SDK, "extra": "x"}, "indeterminate"),
        ("skipped", {**NO_SDK, "basis": "because"}, "indeterminate"),
        ("skipped", {**NO_SDK, "basis": ["no_gate_sdk_dependency"]}, "indeterminate"),
        ("skipped", {**NO_SDK, "applicability": True}, "indeterminate"),
        ("error", NO_SDK, "indeterminate"),
        ("failed", NO_SDK, "fail"),
        ("passed", NO_SDK, "pass"),
    ],
)
def test_nothing_else_is_not_applicable(
    engine: AssuranceEngine,
    subject: dict[str, Any],
    valid_observations: list[dict[str, Any]],
    check: str,
    status: str,
    marker: Any,
    expected: str,
) -> None:
    extensions = None if marker is None else {check: marker}
    observations = _with(valid_observations, check, status, extensions)
    _, results = _decide(engine, subject, observations)
    assert results[CONTROLS[check]]["status"] == expected


@pytest.mark.parametrize("check", list(CONTROLS))
def test_missing_evidence_is_never_not_applicable(
    engine: AssuranceEngine,
    subject: dict[str, Any],
    valid_observations: list[dict[str, Any]],
    check: str,
) -> None:
    observations = [o for o in valid_observations if o["check"]["id"] != check]
    verdict, results = _decide(engine, subject, observations)
    assert (verdict, results[CONTROLS[check]]["status"]) == ("indeterminate", "indeterminate")


def test_the_marker_means_nothing_on_another_control(
    engine: AssuranceEngine, subject: dict[str, Any], valid_observations: list[dict[str, Any]]
) -> None:
    observations = _with(valid_observations, "l9.lint", "skipped", {"l9.lint": NO_SDK})
    _, results = _decide(engine, subject, observations)
    assert results["L9.CI.LINT"]["status"] == "indeterminate"


def test_an_old_sdk_fails_alignment_and_not_the_packet(
    engine: AssuranceEngine, subject: dict[str, Any], valid_observations: list[dict[str, Any]]
) -> None:
    verdict, results = _decide(engine, subject, _with(valid_observations, ALIGNMENT, "failed"))
    assert verdict == "fail"
    assert results[CONTROLS[ALIGNMENT]]["status"] == "fail"
    assert results[CONTROLS[PACKET]]["status"] == "pass"
