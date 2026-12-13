"""Shadow consumption of Core's nightly observations (scripts/shadow_consume.py).

The fixture is a genuine, unmodified slice of Core run 49089340838 attempt 1
("Nightly findings sink (Core)", schedule): run, jobs and Plan job log as the
REST API returned them, and three of its shadow-observation artifacts as
GitHub stored them. Each category the consumer can report is exercised here
against those bytes or a named mutation of them.
"""

from __future__ import annotations

import importlib.util
import io
import json
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/shadow-consumption/nightly-49089340838-1"
_SPEC = importlib.util.spec_from_file_location("shadow_consume", ROOT / "scripts/shadow_consume.py")
assert _SPEC and _SPEC.loader
shadow = importlib.util.module_from_spec(_SPEC)
sys.modules["shadow_consume"] = shadow
_SPEC.loader.exec_module(shadow)

HARNESS = "Quantum-L9/l9-harness"
SEO_BOT = "Quantum-L9/SEO-Bot"
SDK = "Quantum-L9/l9-ci-sdk"


def assurance(args):
    return subprocess.run(
        [sys.executable, "-m", "l9_assurance", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _archive(directory: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for member in sorted(directory.iterdir()):
            archive.writestr(member.name, member.read_bytes())
    return buffer.getvalue()


@pytest.fixture
def layout(tmp_path):
    """The fetched layout, with each archive rebuilt from its genuine members.

    The repository commits no archives, so each zip is rebuilt from the
    preserved members and the reported digest is set to the rebuilt zip's.
    The observation bytes inside are the originals.
    """
    target = tmp_path / "layout"
    target.mkdir()
    for name in ("run.json", "jobs.json", "plan-job.txt"):
        shutil.copy(FIXTURE / name, target / name)
    (target / "archives").mkdir()
    artifacts = json.loads((FIXTURE / "artifacts.json").read_text())
    for item in artifacts:
        data = _archive(FIXTURE / "observations" / str(item["id"]))
        (target / "archives" / f"{item['id']}.zip").write_bytes(data)
        item["digest"] = "sha256:" + shadow.sha256(data)
    (target / "artifacts.json").write_text(json.dumps(artifacts))
    return target


def test_preserved_bytes_match_provenance():
    provenance = json.loads((FIXTURE / "provenance.json").read_text())
    for name, digest in provenance["files"].items():
        assert "sha256:" + shadow.sha256((FIXTURE / name).read_bytes()) == digest
    artifacts = json.loads((FIXTURE / "artifacts.json").read_text())
    assert {str(item["id"]): item["digest"] for item in artifacts} == provenance["archives"]


def by_repository(summary):
    return {
        record.get("repository", record["artifactName"]): record for record in summary["subjects"]
    }


def test_plan_log_binds_every_planned_subject_independently():
    subjects = shadow.plan_subjects((FIXTURE / "plan-job.txt").read_bytes())
    assert len(subjects) == 29
    assert subjects["quantum-l9-l9-harness"] == (
        "Quantum-L9",
        "l9-harness",
        "c0d16f4312df646f10a95c915574401e5f776af3",
    )


def test_plan_log_naming_one_repository_at_two_revisions_is_refused():
    log = (FIXTURE / "plan-job.txt").read_bytes() + (
        b"2026-12-13T08:51:28.0000000Z Quantum-L9/l9-harness@" + b"0" * 40 + b"\n"
    )
    with pytest.raises(shadow.CollectorError):
        shadow.plan_subjects(log)


def test_genuine_nightly_artifacts_are_evaluated_and_compared(layout, tmp_path):
    summary = shadow.evaluate(layout, "unused", tmp_path / "out", run=assurance)
    records = by_repository(summary)
    assert summary["census"]["planned"] == 29
    assert summary["census"]["artifacts"] == 3
    assert len(summary["census"]["plannedWithoutArtifact"]) == 26
    # Assurance fails the manifest-drift observation; the leg failed its ratchet.
    assert records[HARNESS]["verdict"] == "fail"
    assert records[HARNESS]["ciConclusion"] == "failure"
    assert records[HARNESS]["category"] == "agreement"
    assert records[HARNESS]["revision"] == "c0d16f4312df646f10a95c915574401e5f776af3"
    # Same Assurance failure, but the leg was green: a genuine disagreement.
    assert records[SEO_BOT]["verdict"] == "fail"
    assert records[SEO_BOT]["category"] == "disagreement"
    # Lint, tests and transport have no producer: never coerced into a pass.
    assert records[SDK]["verdict"] == "indeterminate"
    assert records[SDK]["category"] == "missing-evidence"
    for record in records.values():
        assert record["replayByteIdentical"] is True
        assert record["admission"]["rejected"] == 0
        assert record["decisionDigest"]
    assert (
        (tmp_path / "out/shadow-consumption.md")
        .read_text()
        .startswith("# Assurance shadow consumption (advisory, not a check)")
    )


def test_consumption_is_idempotent(layout, tmp_path):
    shadow.evaluate(layout, "unused", tmp_path / "a", run=assurance)
    shadow.evaluate(layout, "unused", tmp_path / "b", run=assurance)
    assert (tmp_path / "a/shadow-consumption.json").read_bytes() == (
        tmp_path / "b/shadow-consumption.json"
    ).read_bytes()


def _first_artifact(layout):
    artifacts = json.loads((layout / "artifacts.json").read_text())
    harness = next(item for item in artifacts if item["name"].endswith("-l9-harness-1"))
    return artifacts, harness, layout / "archives" / f"{harness['id']}.zip"


def test_bytes_that_differ_from_the_reported_digest_are_invalid(layout, tmp_path):
    _, _, path = _first_artifact(layout)
    path.write_bytes(path.read_bytes() + b"\0")
    record = by_repository(shadow.evaluate(layout, "unused", tmp_path / "out", run=assurance))
    tampered = record["l9-assurance-observations-shadow-nightly-quantum-l9-l9-harness-1"]
    assert tampered["category"] == "invalid-evidence"
    assert "differs from reported" in tampered["detail"]


def test_unavailable_artifact_is_invalid_not_skipped(layout, tmp_path):
    _, _, path = _first_artifact(layout)
    path.unlink()
    record = by_repository(shadow.evaluate(layout, "unused", tmp_path / "out", run=assurance))
    missing = record["l9-assurance-observations-shadow-nightly-quantum-l9-l9-harness-1"]
    assert missing["category"] == "invalid-evidence"


def test_observation_for_another_revision_is_rejected_by_assurance(layout, tmp_path):
    log = (
        (layout / "plan-job.txt")
        .read_bytes()
        .replace(
            b"Quantum-L9/l9-harness@c0d16f4312df646f10a95c915574401e5f776af3",
            b"Quantum-L9/l9-harness@" + b"1" * 40,
        )
    )
    (layout / "plan-job.txt").write_bytes(log)
    record = by_repository(shadow.evaluate(layout, "unused", tmp_path / "out", run=assurance))
    assert record[HARNESS]["category"] == "invalid-evidence"
    assert "EVIDENCE_REVISION_MISMATCH" in record[HARNESS]["admission"]["reasons"]


def test_archive_that_is_not_flat_json_is_refused(layout, tmp_path):
    artifacts, harness, path = _first_artifact(layout)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("../escape.json", "{}")
    path.write_bytes(buffer.getvalue())
    harness["digest"] = "sha256:" + shadow.sha256(buffer.getvalue())
    (layout / "artifacts.json").write_text(json.dumps(artifacts))
    record = by_repository(shadow.evaluate(layout, "unused", tmp_path / "out", run=assurance))
    refused = record[HARNESS]
    assert refused["category"] == "invalid-evidence"
    assert "unexpected archive member" in refused["detail"]
    assert not (tmp_path / "out/subjects/escape.json").exists()


def test_evaluator_outside_its_contract_is_a_malfunction(layout, tmp_path):
    def broken(args):
        if args[0] == "evaluate":
            return subprocess.CompletedProcess(args, 50, "", "invariant")
        return assurance(args)

    summary = shadow.evaluate(layout, "unused", tmp_path / "out", run=broken)
    assert set(summary["census"]["categories"]) == {"malfunction"}


def test_nondeterministic_evaluator_is_a_malfunction(layout, tmp_path):
    calls = {"n": 0}

    def drifting(args):
        result = assurance(args)
        if args[0] == "evaluate":
            calls["n"] += 1
            decision = Path(args[args.index("--output") + 1]) / "decision.json"
            document = json.loads(decision.read_text())
            document["issuedAt"] = f"2026-12-13T00:00:{calls['n']:02d}Z"
            decision.write_text(json.dumps(document))
        return result

    summary = shadow.evaluate(layout, "unused", tmp_path / "out", run=drifting)
    assert all(record["category"] == "malfunction" for record in summary["subjects"])
    assert all("replay" in record["detail"] for record in summary["subjects"])


def test_main_exit_status_reflects_only_collector_and_malfunction(layout, tmp_path, monkeypatch):
    assert (
        shadow.main(
            ["evaluate", "--layout", str(tmp_path / "absent"), "--output", str(tmp_path / "o")]
        )
        == 2
    )
    monkeypatch.setattr(shadow, "_runner", lambda executable: assurance)
    # Failing and indeterminate verdicts are reported, never turned into a red job.
    assert shadow.main(["evaluate", "--layout", str(layout), "--output", str(tmp_path / "ok")]) == 0


def test_token_is_not_forwarded_to_another_host():
    handler = shadow._DropCredentialsOnRedirect()
    request = urllib.request.Request(
        "https://api.github.com/repos/o/r/actions/artifacts/1/zip",
        headers={"Authorization": "Bearer secret"},
    )
    storage = handler.redirect_request(
        request, None, 302, "Found", {}, "https://storage.example.net/blob?sig=x"
    )
    assert storage is not None
    assert not storage.has_header("Authorization")
    same_host = handler.redirect_request(
        request,
        None,
        302,
        "Found",
        {},
        "https://api.github.com/repositories/1/actions/artifacts/1/zip",
    )
    assert same_host is not None
    assert same_host.has_header("Authorization")
