"""A check that did not run, and a decision that evaluated nothing, are not `pass`.

Three places reported success without evaluating anything:

* admission recorded the `lineage` validation as `pass` although the envelope
  is created with an empty lineage and no admission step reads one;
* `reduce_verdict` returned `pass` when no mandatory control applied;
* `verify_decision` skipped the reduction check for a decision with no control
  results, so a hand-written `pass` over nothing verified.

The decision also names the execution modes its evidence declares, because a
control matches evidence by producer, check and version and never by mode.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from l9_assurance.evaluator import verify_decision
from l9_assurance.evaluator.evaluate import evaluate, reduce_verdict

SUBJECT: dict[str, Any] = {
    "kind": "pull-request",
    "repository": {"host": "github.com", "owner": "Quantum-L9", "name": "example"},
    "revision": {"commit": "0" * 40},
}
CONTEXT: dict[str, Any] = {"decisionId": "decision-1", "evaluationTime": "2026-12-22T00:00:00Z"}
POLICY: dict[str, Any] = {
    "policy": {
        "id": "l9.test-policy",
        "version": "1.0.0",
        "mandatoryFindingSeverities": ["critical", "high"],
        "unknownHandling": {"mandatory": "indeterminate", "advisory": "ignore"},
    },
    "waivers": [],
}


def _control(control_id: str, check: str, severity: str) -> dict[str, Any]:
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
                "acceptedExecutionStatus": ["passed"],
            }
        ],
        "dependencies": [],
    }


def _evidence(check: str, mode: str | None = None) -> dict[str, Any]:
    observed: dict[str, Any] = {"id": check, "version": "1.0.0"}
    if mode is not None:
        observed["mode"] = mode
    return {
        "envelope": {
            "evidenceId": f"ev-{check}",
            "evidenceType": "observation",
            "payloadDigest": {"algorithm": "sha256", "value": "0" * 64},
        },
        "observation": {
            "producer": {"id": "l9-ci-sdk"},
            "check": observed,
            "execution": {"status": "passed"},
        },
    }


def _profile(*controls: dict[str, Any]) -> dict[str, Any]:
    return {
        "profile": {"id": "l9.test@1", "version": "1.0.0", "outputClaims": []},
        "controls": list(controls),
    }


def test_accepted_evidence_does_not_claim_a_lineage_check(engine, subject, valid_observations):
    admission = engine.admit(subject, valid_observations, received_at="2026-07-21T00:00:02Z")

    accepted = [item for item in admission["results"] if item["status"] == "accepted"]
    assert accepted, "the fixture must admit at least one observation"
    for item in accepted:
        assert item["validations"]["lineage"] == {"status": "skipped"}
    # The neighbouring checks that do run still report their result.
    assert all(item["validations"]["integrity"]["status"] == "pass" for item in accepted)
    # The envelope carries no lineage, which is why nothing could be checked.
    assert all(item["envelope"]["lineage"] == [] for item in admission["accepted"])


def test_no_applicable_mandatory_control_reduces_to_indeterminate() -> None:
    assert reduce_verdict([]) == "indeterminate"
    assert reduce_verdict([{"severity": "advisory", "status": "pass"}]) == "indeterminate"
    assert (
        reduce_verdict([{"severity": "mandatory", "status": "not-applicable"}]) == "indeterminate"
    )
    # One satisfied mandatory control is still enough for `pass`.
    assert reduce_verdict([{"severity": "mandatory", "status": "pass"}]) == "pass"


def test_an_all_advisory_profile_is_indeterminate_even_when_every_control_passes() -> None:
    decision = evaluate(
        SUBJECT,
        _profile(_control("L9.TEST.ONLY", "only", "advisory")),
        POLICY,
        [_evidence("only")],
        CONTEXT,
    )

    assert [item["status"] for item in decision["controlResults"]] == ["pass"]
    assert decision["verdict"] == "indeterminate"


def test_a_decision_with_no_control_results_scores_no_control_satisfaction() -> None:
    decision = evaluate(SUBJECT, _profile(), POLICY, [], CONTEXT)

    assert decision["controlResults"] == []
    assert decision["verdict"] == "indeterminate"
    assert decision["dimensions"]["controlSatisfaction"] == 0.0


def test_the_verifier_refuses_a_pass_over_no_control_results(engine, subject, valid_observations):
    admission = engine.admit(subject, valid_observations, received_at="2026-07-21T00:00:02Z")
    decision = engine.evaluate(
        subject, admission["accepted"], evaluation_time="2026-07-21T00:00:03Z"
    )
    emptied = deepcopy(decision)
    emptied["controlResults"] = []
    emptied["verdict"] = "pass"

    report = verify_decision(emptied)

    assert not report["valid"]
    assert any(
        "pass does not match control reduction indeterminate" in reason
        for reason in report["reasons"]
    )


def test_the_decision_names_the_modes_its_evidence_declares() -> None:
    profile = _profile(
        _control("L9.TEST.A", "a", "mandatory"), _control("L9.TEST.B", "b", "mandatory")
    )

    shadow = evaluate(SUBJECT, profile, POLICY, [_evidence("a", "shadow"), _evidence("b")], CONTEXT)
    assert shadow["verdict"] == "pass"
    assert shadow["extensions"] == {"l9.assurance.evidence-modes": ["shadow"]}

    mixed = evaluate(
        SUBJECT, profile, POLICY, [_evidence("a", "shadow"), _evidence("b", "enforcing")], CONTEXT
    )
    assert mixed["extensions"] == {"l9.assurance.evidence-modes": ["enforcing", "shadow"]}


def test_a_decision_whose_evidence_declares_no_mode_is_unchanged() -> None:
    profile = _profile(_control("L9.TEST.A", "a", "mandatory"))

    decision = evaluate(SUBJECT, profile, POLICY, [_evidence("a")], CONTEXT)

    assert "extensions" not in decision
