"""WP4 shadow witness: the pull-request path, Core receipt to Assurance decision.

Core's PR path (``org-ci.yml`` / ``promotion-canary.yml``) uploads the Analyze
receipt (``l9.core-analyze-receipt/v4``) but projects no ``l9.tests``
observation; only the nightly full suite does (``test_core_tests_observation``).
This witness closes that seam on the consumer side. It carries four genuine
PR-path receipts, one per disposition, byte for byte, with the provenance
``tests/fixtures/core-pr-path-receipts/SOURCE.json`` records (run, artifact,
digests, ``core_sha``, tested revision and consumer head), and the
``l9.tests`` observation SDK 2.3.0 (#208, #210) projects from each. The
observations are derived; SOURCE says how.

What it proves, for pass, fail, error and the authoritative empty selection:

- each observation is bound to the exact receipt and revision it came from
  (receipt digest, tested revision, Core run, and a configuration digest that
  binds ``core_sha``), and admission refuses it against any other revision,
  the consumer's PR head included;
- each is admitted and evaluated by the live registries and pull-request
  profile, with ``L9.CI.TESTS`` reporting the disposition's own outcome and
  reason code;
- nothing is executed twice: each observation's execution is the Core run
  that wrote the receipt, and the same evidence presented again is admitted
  once and counted once.

Shadow only: no control, profile, policy class or enforcement is changed here.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[2]
FIXTURE = REPO / "tests/fixtures/core-pr-path-receipts"
RECEIVED = "2026-12-15T21:00:01Z"
EVALUATED = "2026-12-15T21:00:02Z"

#: disposition -> (execution status, L9.CI.TESTS status, reason codes)
EXPECTED = {
    "pass": ("passed", "pass", ["CONTROL_REQUIREMENT_SATISFIED"]),
    "fail": ("failed", "fail", ["CONTROL_POSITIVE_FAILURE"]),
    "error": ("error", "indeterminate", ["CONTROL_EVIDENCE_ERROR"]),
    "empty_selection": (
        "skipped",
        "pass",
        ["CONTROL_REQUIREMENT_SATISFIED_EMPTY_SELECTION"],
    ),
}


def _source() -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURE / "SOURCE.json").read_text(encoding="utf-8"))
    return data


def _entries() -> dict[str, dict[str, Any]]:
    return {entry["disposition"]: entry for entry in _source()["receipts"]}


def _json(relative: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((FIXTURE / relative).read_text(encoding="utf-8"))
    return data


def _sha256(relative: str) -> str:
    return hashlib.sha256((FIXTURE / relative).read_bytes()).hexdigest()


def _configuration() -> dict[str, Any]:
    from l9_assurance.cli import load_configuration

    return load_configuration()


def _subject(repository: str, commit: str) -> dict[str, Any]:
    owner, name = repository.split("/")
    return {
        "kind": "git-revision",
        "repository": {"host": "github.com", "owner": owner, "name": name},
        "revision": {"commit": commit},
    }


def _admit(observations: list[dict[str, Any]], subject: dict[str, Any]) -> dict[str, Any]:
    from l9_assurance.evidence import admit_observations

    configuration = _configuration()
    report: dict[str, Any] = admit_observations(
        observations,
        {
            "subject": subject,
            "producerRegistry": configuration["producerRegistry"],
            "checkRegistry": configuration["checkRegistry"],
            "receivedAt": RECEIVED,
            "channel": "local",
        },
    )
    return report


def _tests_control(subject: dict[str, Any], accepted: list[dict[str, Any]]) -> dict[str, Any]:
    from l9_assurance.controls.resolve import resolve_profile
    from l9_assurance.evaluator import evaluate

    configuration = _configuration()
    decision = evaluate(
        subject,
        resolve_profile(configuration["profile"], configuration["controls"]),
        {"policy": configuration["policy"], "waivers": []},
        accepted,
        {"decisionId": "dec_core_pr_path_witness", "evaluationTime": EVALUATED},
    )
    result: dict[str, Any] = next(
        item for item in decision["controlResults"] if item["controlId"] == "L9.CI.TESTS"
    )
    return result


def test_every_disposition_is_witnessed_once() -> None:
    assert sorted(_entries()) == sorted(EXPECTED)
    assert len(_source()["receipts"]) == len(EXPECTED)


@pytest.mark.parametrize("disposition", sorted(EXPECTED))
def test_the_fixture_bytes_are_what_source_records(disposition: str) -> None:
    """Receipts are the artifacts' bytes; observations are the recorded projection."""
    entry = _entries()[disposition]
    assert _sha256(entry["file"]) == entry["sha256"]
    assert _sha256(entry["observation"]) == entry["observation_sha256"]


@pytest.mark.parametrize("disposition", sorted(EXPECTED))
def test_the_receipt_is_a_genuine_pull_request_receipt(disposition: str) -> None:
    entry = _entries()[disposition]
    receipt = _json(entry["file"])
    assert receipt["schema"] == "l9.core-analyze-receipt/v4"
    assert receipt["event"] == entry["event"] == "pull_request"
    assert receipt["repository"] == entry["subject_repository"]
    assert receipt["run_id"] == entry["run_id"]
    assert receipt["run_attempt"] == entry["run_attempt"]
    assert receipt["verdict"]["result"] == entry["verdict"]
    assert receipt["core_sha"] == entry["core_sha"]


@pytest.mark.parametrize("disposition", sorted(EXPECTED))
def test_the_receipt_binds_one_revision(disposition: str) -> None:
    """Core tested the revision it was asked to, and says so in an obligation."""
    entry = _entries()[disposition]
    receipt = _json(entry["file"])
    assert receipt["requested_revision"] == receipt["tested_revision"] == entry["tested_revision"]
    bound = next(row for row in receipt["obligations"] if row["id"] == "revision_bound")
    assert bound == {
        "id": "revision_bound",
        "status": "satisfied",
        "detail": entry["tested_revision"],
    }


@pytest.mark.parametrize("disposition", sorted(EXPECTED))
def test_the_observation_is_bound_to_its_receipt(disposition: str) -> None:
    """Receipt digest, revision, Core run and Core configuration all carry through."""
    entry = _entries()[disposition]
    receipt = _json(entry["file"])
    observation = _json(entry["observation"])

    assert observation["check"]["id"] == "l9.tests"
    assert observation["check"]["mode"] == "shadow"
    assert observation["producer"]["id"] == _source()["projection"]["producer"]
    assert observation["producer"]["version"] == _source()["projection"]["producer_version"]

    artifact = next(a for a in observation["artifacts"] if a["name"] == "core-analyze-receipt")
    assert artifact["digest"] == {"algorithm": "sha256", "value": entry["sha256"]}

    assert observation["subject"] == _subject(receipt["repository"], receipt["tested_revision"])
    assert observation["execution"]["runId"] == str(receipt["run_id"])
    assert observation["execution"]["attempt"] == receipt["run_attempt"]

    identity = f"{receipt['core_sha']}:{receipt['workflow_path']}:{receipt['workflow_blob']}"
    assert observation["check"]["configurationDigest"] == {
        "algorithm": "sha256",
        "value": hashlib.sha256(identity.encode("utf-8")).hexdigest(),
    }


def test_each_core_revision_yields_a_distinct_configuration_digest() -> None:
    digests = {
        _json(entry["observation"])["check"]["configurationDigest"]["value"]
        for entry in _entries().values()
    }
    cores = {entry["core_sha"] for entry in _entries().values()}
    assert len(digests) == len(cores) == len(EXPECTED)


@pytest.mark.parametrize("disposition", sorted(EXPECTED))
def test_the_observation_is_admitted_at_its_own_revision(disposition: str) -> None:
    observation = _json(_entries()[disposition]["observation"])
    report = _admit([observation], observation["subject"])
    assert [result["status"] for result in report["results"]] == ["accepted"]
    assert report["rejectedCount"] == 0
    assert report["quarantinedCount"] == 0


@pytest.mark.parametrize(
    "disposition",
    sorted(d for d in EXPECTED if _entries()[d]["consumer_head"] is not None),
)
def test_the_observation_is_not_admitted_at_the_consumer_head(disposition: str) -> None:
    """A PR run tests the merge revision; its evidence never stands for the PR head."""
    entry = _entries()[disposition]
    assert entry["consumer_head"] != entry["tested_revision"]
    observation = _json(entry["observation"])
    report = _admit([observation], _subject(entry["subject_repository"], entry["consumer_head"]))
    assert [result["status"] for result in report["results"]] != ["accepted"]
    assert report["accepted"] == []


def test_the_observation_is_not_admitted_at_another_receipts_revision() -> None:
    entries = _entries()
    observation = _json(entries["fail"]["observation"])
    other = entries["empty_selection"]
    report = _admit([observation], _subject(other["subject_repository"], other["tested_revision"]))
    assert report["accepted"] == []


@pytest.mark.parametrize("disposition", sorted(EXPECTED))
def test_the_tests_control_reports_the_disposition(disposition: str) -> None:
    execution_status, control_status, codes = EXPECTED[disposition]
    observation = _json(_entries()[disposition]["observation"])
    assert observation["execution"]["status"] == execution_status
    report = _admit([observation], observation["subject"])
    result = _tests_control(observation["subject"], report["accepted"])
    assert result["status"] == control_status
    assert [reason["code"] for reason in result["reasons"]] == codes


def test_only_the_empty_selection_carries_the_producer_marker() -> None:
    for disposition in EXPECTED:
        observation = _json(_entries()[disposition]["observation"])
        marker = (observation.get("extensions") or {}).get("l9.tests")
        if disposition == "empty_selection":
            assert marker == {"selection": "authoritative_empty", "executed": 0}
        else:
            assert marker is None


def test_each_execution_is_the_core_run_that_wrote_the_receipt() -> None:
    """The consumer runs nothing: one Core run, one receipt, one observation."""
    runs = []
    for entry in _entries().values():
        observation = _json(entry["observation"])
        runs.append((observation["execution"]["runId"], observation["execution"]["attempt"]))
        assert observation["execution"]["runId"] == str(entry["run_id"])
    assert len(set(runs)) == len(runs)
    ids = {_json(entry["observation"])["observationId"] for entry in _entries().values()}
    assert len(ids) == len(EXPECTED)


@pytest.mark.parametrize("disposition", sorted(EXPECTED))
def test_the_same_evidence_presented_twice_is_admitted_and_counted_once(
    disposition: str,
) -> None:
    _, control_status, codes = EXPECTED[disposition]
    observation = _json(_entries()[disposition]["observation"])
    report = _admit([observation, json.loads(json.dumps(observation))], observation["subject"])
    assert [result["status"] for result in report["results"]] == ["accepted", "duplicate"]
    assert len(report["accepted"]) == 1
    evidence_id = report["accepted"][0]["envelope"]["evidenceId"]
    assert report["results"][1]["evidenceId"] == evidence_id
    result = _tests_control(observation["subject"], report["accepted"])
    assert result["status"] == control_status
    assert [reason["code"] for reason in result["reasons"]] == codes
    assert result["evidenceRefs"] == [evidence_id]
