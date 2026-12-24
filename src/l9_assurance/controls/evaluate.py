from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from l9_assurance.evidence.canonical import CanonicalizationError, canonical_json
from l9_assurance.evidence.semver import compare_semver


def assess_control(
    control: Mapping[str, Any],
    evidence: Sequence[Mapping[str, Any]],
    subject: Mapping[str, Any],
) -> dict[str, Any]:
    applicability = control.get("applicability")
    if isinstance(applicability, Mapping) and applicability.get("subjectKind") != subject.get(
        "kind"
    ):
        return _result(
            "not-applicable",
            [],
            [("CONTROL_NOT_APPLICABLE", "subject kind does not match control applicability")],
        )
    evaluation_type = control["evaluation"]["type"]
    if evaluation_type == "exact-subject-consistency":
        return _assess_subject_consistency(evidence, subject)
    matches = [
        item
        for requirement in control["evidenceRequirements"]
        for item in evidence
        if _matches_requirement(item, requirement)
    ]
    refs = _unique(item["envelope"]["evidenceId"] for item in matches)
    if evaluation_type == "no-matching-findings":
        return _assess_findings(control, matches, refs)
    basis = _producer_not_applicable(control, evidence)
    if basis is not None:
        return _result(
            "not-applicable",
            refs,
            [("CONTROL_NOT_APPLICABLE", f"the producer proved it does not apply: {basis}")],
        )
    return _assess_requirements(control, evidence, refs)


#: Producer marker for Core's authoritative empty selection (Core #588,
#: CICV-Q5). The `l9.tests` producer sets it only when Core's receipt records
#: that the scope tool authoritatively selected no test and none ran.
EMPTY_SELECTION_CHECK = "l9.tests"
EMPTY_SELECTION_EXTENSION = "l9.tests"
EMPTY_SELECTION_MARKER = "authoritative_empty"


def _authoritative_empty_selection(item: Mapping[str, Any]) -> bool:
    """True only for a skipped `l9.tests` observation carrying the producer's marker.

    Authority comes only from the producer's explicit marker
    (`extensions["l9.tests"] == {"selection": "authoritative_empty",
    "executed": 0}`), never from a missing or empty list. A skipped observation
    without that exact marker stays indeterminate.
    """
    observation = item["observation"]
    if observation["check"]["id"] != EMPTY_SELECTION_CHECK:
        return False
    if observation["execution"]["status"] != "skipped":
        return False
    extensions = observation.get("extensions")
    if not isinstance(extensions, Mapping):
        return False
    marker = extensions.get(EMPTY_SELECTION_EXTENSION)
    if not isinstance(marker, Mapping) or set(marker) != {"selection", "executed"}:
        return False
    executed = marker["executed"]
    # Compare by canonical form, not Python type: admission keeps the parsed
    # value, and canonicalization writes 0, 0.0 and -0.0 alike as "0", so they
    # share one evidence identity and must share one verdict (replay boundary).
    # A boolean is never a count.
    if isinstance(executed, bool) or not isinstance(executed, (int, float)):
        return False
    try:
        zero = canonical_json(executed) == "0"
    except CanonicalizationError:
        return False
    return marker["selection"] == EMPTY_SELECTION_MARKER and zero


#: The checks whose producer may prove that they do not apply to a subject, and
#: the only facts that prove it (D-013). The marker is
#: `extensions[check] == {"applicability": "not_applicable", "basis": basis}`.
NOT_APPLICABLE_BASES: Mapping[str, frozenset[str]] = {
    "l9.transport-packet": frozenset({"no_gate_sdk_dependency"}),
    "l9.gate-sdk-alignment": frozenset({"no_gate_sdk_dependency", "defines_gate_sdk"}),
}


def _producer_not_applicable(
    control: Mapping[str, Any], evidence: Sequence[Mapping[str, Any]]
) -> str | None:
    """The proven basis on which the control does not apply, or None.

    Every requirement must hold exactly one `skipped` observation carrying the
    marker. A missing observation, a second one, any other status or value, or a
    check not listed above leaves the control to its requirements, so missing
    evidence is never read as "does not apply".
    """
    basis = None
    for requirement in control["evidenceRequirements"]:
        matches = [item for item in evidence if _matches_requirement(item, requirement)]
        if len(matches) != 1:
            return None
        observation = matches[0]["observation"]
        extensions = observation.get("extensions")
        check = requirement["check"]
        marker = extensions.get(check) if isinstance(extensions, Mapping) else None
        if (
            observation["execution"]["status"] != "skipped"
            or not isinstance(marker, Mapping)
            or set(marker) != {"applicability", "basis"}
            or marker["applicability"] != "not_applicable"
            or not isinstance(marker["basis"], str)
            or marker["basis"] not in NOT_APPLICABLE_BASES.get(check, frozenset())
        ):
            return None
        basis = marker["basis"]
    return basis


def _assess_requirements(
    control: Mapping[str, Any],
    evidence: Sequence[Mapping[str, Any]],
    all_refs: list[str],
) -> dict[str, Any]:
    reasons: list[tuple[str, str]] = []
    status = "pass"
    missing = False
    for requirement in control["evidenceRequirements"]:
        matches = [item for item in evidence if _matches_requirement(item, requirement)]
        minimum = requirement["cardinality"]["minimum"]
        maximum = requirement["cardinality"]["maximum"]
        if len(matches) < minimum or len(matches) > maximum:
            if status != "fail":
                status = "indeterminate"
            missing = missing or len(matches) < minimum
            reasons.append(
                (
                    "CONTROL_CARDINALITY_VIOLATION",
                    f"{requirement['check']} cardinality {len(matches)} outside {minimum}..{maximum}",
                )
            )
            continue
        unauthorized = [
            item
            for item in matches
            if item["observation"]["execution"]["status"]
            not in requirement["acceptedExecutionStatus"]
        ]
        if unauthorized:
            if status != "fail":
                status = "indeterminate"
            reasons.append(
                (
                    "CONTROL_EVIDENCE_ERROR",
                    f"{requirement['check']} reported a status not admitted by the control",
                )
            )
            continue
        statuses = [item["observation"]["execution"]["status"] for item in matches]
        if "failed" in statuses:
            status = "fail"
            reasons.append(
                ("CONTROL_POSITIVE_FAILURE", f"{requirement['check']} positively reported failure")
            )
        elif "error" in statuses:
            if status != "fail":
                status = "indeterminate"
            reasons.append(
                ("CONTROL_EVIDENCE_ERROR", f"{requirement['check']} reported execution error")
            )
        elif "skipped" in statuses and all(
            _authoritative_empty_selection(item) for item in matches
        ):
            reasons.append(
                (
                    "CONTROL_REQUIREMENT_SATISFIED_EMPTY_SELECTION",
                    f"{requirement['check']} satisfied by an authoritative empty selection: "
                    "no test was selected and none ran "
                    "(selection authoritative_empty, executed 0)",
                )
            )
        elif "skipped" in statuses:
            if status != "fail":
                status = "indeterminate"
            reasons.append(("CONTROL_EVIDENCE_SKIPPED", f"{requirement['check']} was skipped"))
        else:
            reasons.append(("CONTROL_REQUIREMENT_SATISFIED", f"{requirement['check']} passed"))
    result = {
        "status": status,
        "evidenceRefs": all_refs,
        "reasons": _sort_reasons(reasons),
    }
    if status == "indeterminate":
        result["unknownCategory"] = "missing-evidence" if missing else "environment-uncertainty"
    return result


def _assess_findings(
    control: Mapping[str, Any], matches: Sequence[Mapping[str, Any]], refs: list[str]
) -> dict[str, Any]:
    if not matches:
        return {
            "status": "indeterminate",
            "evidenceRefs": [],
            "reasons": [
                {
                    "code": "CONTROL_EVIDENCE_MISSING",
                    "message": "mandatory findings observation is missing",
                }
            ],
            "unknownCategory": "missing-evidence",
        }
    unauthorized = False
    for item in matches:
        requirement = next(
            (
                candidate
                for candidate in control["evidenceRequirements"]
                if candidate["producer"] == item["observation"]["producer"]["id"]
                and candidate["check"] == item["observation"]["check"]["id"]
            ),
            None,
        )
        if (
            requirement is None
            or item["observation"]["execution"]["status"]
            not in requirement["acceptedExecutionStatus"]
        ):
            unauthorized = True
            break
    if unauthorized:
        return {
            "status": "indeterminate",
            "evidenceRefs": refs,
            "reasons": [
                {
                    "code": "CONTROL_EVIDENCE_ERROR",
                    "message": "mandatory findings status is not admitted by the control",
                }
            ],
            "unknownCategory": "environment-uncertainty",
        }
    severities = set(control["evaluation"].get("mandatoryFindingSeverities", ["critical", "high"]))
    blocking = [
        finding
        for item in matches
        for finding in item["observation"]["findings"]
        if finding["disposition"] == "open" and finding["severity"] in severities
    ]
    if blocking:
        return _result(
            "fail",
            refs,
            [
                (
                    "CONTROL_MANDATORY_FINDING_PRESENT",
                    f"{len(blocking)} open mandatory finding(s) present",
                )
            ],
        )
    if any(item["observation"]["execution"]["status"] != "passed" for item in matches):
        return {
            "status": "indeterminate",
            "evidenceRefs": refs,
            "reasons": [
                {
                    "code": "CONTROL_EVIDENCE_ERROR",
                    "message": "mandatory findings check did not positively establish absence",
                }
            ],
            "unknownCategory": "environment-uncertainty",
        }
    return _result(
        "pass",
        refs,
        [("CONTROL_REQUIREMENT_SATISFIED", "no open mandatory findings were reported")],
    )


def _assess_subject_consistency(
    evidence: Sequence[Mapping[str, Any]], subject: Mapping[str, Any]
) -> dict[str, Any]:
    if not evidence:
        return {
            "status": "indeterminate",
            "evidenceRefs": [],
            "reasons": [
                {
                    "code": "CONTROL_EVIDENCE_MISSING",
                    "message": "no admitted evidence exists for consistency evaluation",
                }
            ],
            "unknownCategory": "missing-evidence",
        }
    inconsistent = []
    for item in evidence:
        item_subject = item["observation"]["subject"]
        if (
            item_subject["repository"]["host"].lower() != subject["repository"]["host"].lower()
            or item_subject["repository"]["owner"] != subject["repository"]["owner"]
            or item_subject["repository"]["name"].removesuffix(".git")
            != subject["repository"]["name"].removesuffix(".git")
            or item_subject["revision"]["commit"].lower() != subject["revision"]["commit"].lower()
        ):
            inconsistent.append(item)
    refs = _unique(item["envelope"]["evidenceId"] for item in evidence)
    if inconsistent:
        return _result(
            "fail",
            refs,
            [
                (
                    "CONTROL_POSITIVE_FAILURE",
                    f"{len(inconsistent)} admitted evidence item(s) reference a different subject",
                )
            ],
        )
    return _result(
        "pass",
        refs,
        [
            (
                "CONTROL_SUBJECT_CONSISTENT",
                "all admitted evidence references the exact subject revision",
            )
        ],
    )


def _matches_requirement(item: Mapping[str, Any], requirement: Mapping[str, Any]) -> bool:
    observation = item["observation"]
    return (
        observation["producer"]["id"] == requirement["producer"]
        and observation["check"]["id"] == requirement["check"]
        and compare_semver(
            observation["check"]["version"], requirement.get("minimumCheckVersion", "0.0.0")
        )
        >= 0
    )


def _result(status: str, refs: Sequence[str], reasons: Sequence[tuple[str, str]]) -> dict[str, Any]:
    return {"status": status, "evidenceRefs": _unique(refs), "reasons": _sort_reasons(reasons)}


def _sort_reasons(reasons: Sequence[tuple[str, str]]) -> list[dict[str, str]]:
    return [
        {"code": code, "message": message}
        for code, message in sorted(reasons, key=lambda item: (item[0], item[1]))
    ]


def _unique(values: Sequence[str] | Any) -> list[str]:
    return sorted(set(values))
