"""A control blocked by a dependency obeys the policy's unknownHandling.

Regression for R-ASSUR-F2 (campaign rem-ci-meta-topo): ``evaluate`` recorded a
dependency-blocked control as a bare ``indeterminate`` with an unknown, and
skipped the ``policy.unknownHandling`` reduction every other unresolved control
goes through. Under ``mandatory: fail`` a blocked mandatory control therefore
stayed ``indeterminate`` (verdict ``indeterminate``, not ``fail``), and under
``advisory: ignore`` a blocked advisory control still recorded an unknown.
"""

from __future__ import annotations

from typing import Any

from l9_assurance.evaluator.evaluate import evaluate

SUBJECT: dict[str, Any] = {
    "kind": "pull-request",
    "repository": {"host": "github.com", "owner": "Quantum-L9", "name": "example"},
    "revision": {"commit": "0" * 40},
}
CONTEXT: dict[str, Any] = {"decisionId": "decision-1", "evaluationTime": "2026-12-11T00:00:00Z"}


def _control(control_id: str, check: str, severity: str, depends_on: str | None) -> dict[str, Any]:
    return {
        "id": control_id,
        "version": "1.0.0",
        "severity": severity,
        "claim": f"l9.claim.{check}",
        "evaluation": {"type": "all-requirements-satisfied"},
        "evidenceRequirements": [
            {
                "producer": "l9-ci-sdk",
                "check": check,
                "cardinality": {"minimum": 1, "maximum": 1},
                "acceptedExecutionStatus": ["passed", "failed"],
            }
        ],
        "dependencies": [] if depends_on is None else [{"id": depends_on}],
    }


def _evidence(check: str, status: str) -> dict[str, Any]:
    return {
        "envelope": {
            "evidenceId": f"ev-{check}",
            "evidenceType": "observation",
            "payloadDigest": {"algorithm": "sha256", "value": "0" * 64},
        },
        "observation": {
            "producer": {"id": "l9-ci-sdk"},
            "check": {"id": check, "version": "1.0.0"},
            "execution": {"status": status},
        },
    }


def _decide(dependent_severity: str, handling: dict[str, str]) -> dict[str, Any]:
    profile = {
        "profile": {"id": "l9.test@1", "version": "1.0.0", "outputClaims": []},
        "controls": [
            # One satisfied mandatory control, so `pass` stays reachable: a
            # decision that evaluated nothing mandatory is `indeterminate`.
            _control("L9.TEST.BASE", "base", "mandatory", None),
            _control("L9.TEST.DEP", "dep", "advisory", None),
            _control("L9.TEST.MAIN", "main", dependent_severity, "L9.TEST.DEP"),
        ],
    }
    policy = {
        "policy": {
            "id": "l9.test-policy",
            "version": "1.0.0",
            "mandatoryFindingSeverities": ["critical", "high"],
            "unknownHandling": handling,
        },
        "waivers": [],
    }
    # The advisory dependency positively fails; the dependent's own evidence passes.
    evidence = [
        _evidence("base", "passed"),
        _evidence("dep", "failed"),
        _evidence("main", "passed"),
    ]
    return evaluate(SUBJECT, profile, policy, evidence, CONTEXT)


def _result(decision: dict[str, Any], control_id: str) -> dict[str, Any]:
    return next(item for item in decision["controlResults"] if item["controlId"] == control_id)


def test_blocked_mandatory_control_fails_when_policy_fails_unknowns() -> None:
    decision = _decide("mandatory", {"mandatory": "fail", "advisory": "indeterminate"})

    blocked = _result(decision, "L9.TEST.MAIN")
    assert blocked["status"] == "fail"
    codes = {reason["code"] for reason in blocked["reasons"]}
    assert {"CONTROL_EVIDENCE_MISSING", "CONTROL_POLICY_UNKNOWN_FAIL"} <= codes
    assert blocked["unknownRefs"] == []
    assert decision["verdict"] == "fail"


def test_blocked_mandatory_control_stays_indeterminate_under_default_handling() -> None:
    decision = _decide("mandatory", {"mandatory": "indeterminate", "advisory": "indeterminate"})

    blocked = _result(decision, "L9.TEST.MAIN")
    assert blocked["status"] == "indeterminate"
    assert blocked["evidenceRefs"] == []
    assert blocked["unknownRefs"] == ["unknown_l9_test_main"]
    unknown = next(u for u in decision["unknowns"] if u["unknownId"] == "unknown_l9_test_main")
    assert unknown["category"] == "external-dependency"
    assert unknown["description"] == "Dependency L9.TEST.DEP did not complete successfully."
    assert decision["verdict"] == "indeterminate"


def test_blocked_advisory_control_records_no_unknown_when_policy_ignores() -> None:
    decision = _decide("advisory", {"mandatory": "indeterminate", "advisory": "ignore"})

    blocked = _result(decision, "L9.TEST.MAIN")
    assert blocked["status"] == "indeterminate"
    assert blocked["unknownRefs"] == []
    assert all(u["unknownId"] != "unknown_l9_test_main" for u in decision["unknowns"])
    assert decision["verdict"] == "pass"
