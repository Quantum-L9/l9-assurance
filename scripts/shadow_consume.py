#!/usr/bin/env python3
"""Shadow consumption of Core's nightly Assurance observations.

Core's scheduled "Nightly findings sink (Core)" (``nightly-sink.yml``) projects
SDK observations for every planned repository and uploads one artifact per
repository, ``l9-assurance-observations-shadow-nightly-<slug>-<attempt>``. This
tool turns those existing artifacts into independently evaluated,
revision-bound Assurance decisions. It reruns nothing and produces no evidence:
it only reads.

Two stages, so the evaluation can be replayed offline from the same bytes:

``fetch``
    Reads one completed run (by id, or the latest completed scheduled run on
    ``main``) through the GitHub REST API: the run, its jobs, the Plan job log
    and every shadow-observation artifact. Writes them unmodified to a layout
    directory. Needs a token in ``GH_TOKEN`` or ``GITHUB_TOKEN`` that can read
    the (public) Core repository's Actions data.

``evaluate``
    Works offline on a layout directory. For each artifact: verifies the zip
    against the digest GitHub reported, binds the subject from the Plan job
    log (never from the observations), admits the original observation bytes
    with the given ``l9-assurance`` executable, evaluates twice with the same
    evaluation time, verifies the decision, requires byte-identical replay and
    compares the verdict with the leg job's CI conclusion.

Every subject lands in exactly one category:

``agreement`` / ``disagreement``
    The decision is determinate (``pass`` or ``fail``) and matches, or does
    not match, the leg's CI conclusion. A nightly leg's conclusion includes
    the findings ratchet, so the two verdicts answer related but different
    questions; the per-control results are recorded so a reader can see why.
``missing-evidence``
    The decision is ``indeterminate`` because a mandatory control had no
    evidence. Never coerced into agreement or a pass.
``invalid-evidence``
    The artifact's bytes do not match GitHub's digest, the archive is not a
    flat set of JSON observations, no planned subject matches it, or Assurance
    rejected or quarantined an observation.
``malfunction``
    The evaluator or verifier behaved outside its contract: an unexpected exit
    code, a missing or unverifiable decision, or a replay that is not
    byte-identical.

Shadow only: the exit status is 0 whatever the verdicts are. It is non-zero
only when the collector itself cannot run (exit 2) or any subject is a
``malfunction`` (exit 3). Nothing here is a required check, and no verdict
changes Core's CI result.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

API = "https://api.github.com"
CORE = "Quantum-L9/l9-ci-core"
WORKFLOW = "nightly-sink.yml"
ARTIFACT_PREFIX = "l9-assurance-observations-shadow-nightly-"
PLAN_JOB = "Plan the nightly sink"
LEG_PREFIX = "Nightly "
PROFILE = "l9.pull-request"
POLICY = "l9.organization-default"
MAX_MEMBER_BYTES = 8 * 1024 * 1024
MAX_MEMBERS = 32
# l9-assurance exit codes (src/l9_assurance/constants.py EXIT_CODES).
DETERMINATE_EXITS = {0: "pass", 10: "conditional", 20: "fail", 30: "indeterminate"}
_PLAN_LINE = re.compile(r"(?:^|\s)([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)@([0-9a-f]{40})\s*$")
_LOG_PREFIX = re.compile(r"^\S+Z\s")
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class CollectorError(RuntimeError):
    """The collector could not read its inputs; not a statement about evidence."""


def canonical(value: Any) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# ---------------------------------------------------------------- fetch


class _DropCredentialsOnRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward the token off api.github.com.

    Artifact and log downloads redirect to pre-signed storage URLs. urllib
    copies request headers onto the redirect, so the bearer token would reach
    the storage host, which then refuses the request (401). Credentials stay
    on the host they were issued for.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if (
            new is not None
            and urllib.parse.urlsplit(newurl).hostname
            != urllib.parse.urlsplit(req.full_url).hostname
        ):
            new.remove_header("Authorization")
        return new


_OPENER = urllib.request.build_opener(_DropCredentialsOnRedirect)


def _request(url: str, token: str, accept: str = "application/vnd.github+json") -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": accept,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "l9-assurance-shadow-consume",
        },
    )
    try:
        with _OPENER.open(request, timeout=60) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise CollectorError(f"GET {url}: HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise CollectorError(f"GET {url}: {error.reason}") from error


def _paged(url: str, token: str, key: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page = 1
    while True:
        separator = "&" if "?" in url else "?"
        body = json.loads(_request(f"{url}{separator}per_page=100&page={page}", token))
        batch = body[key]
        items.extend(batch)
        if len(batch) < 100 or len(items) >= body.get("total_count", len(items)):
            return items
        page += 1


def fetch(layout: Path, token: str, run_id: int | None, repository: str = CORE) -> Path:
    base = f"{API}/repos/{repository}/actions"
    if run_id is None:
        runs = json.loads(
            _request(
                f"{base}/workflows/{WORKFLOW}/runs?branch=main&event=schedule"
                "&status=completed&per_page=1",
                token,
            )
        )["workflow_runs"]
        if not runs:
            raise CollectorError(f"no completed scheduled {WORKFLOW} run on main")
        run = runs[0]
    else:
        run = json.loads(_request(f"{base}/runs/{run_id}", token))
    if run.get("status") != "completed":
        raise CollectorError(f"run {run['id']} is {run.get('status')}, not completed")
    attempt = run["run_attempt"]
    target = layout / f"{run['id']}-{attempt}"
    (target / "archives").mkdir(parents=True, exist_ok=True)
    jobs = _paged(f"{base}/runs/{run['id']}/attempts/{attempt}/jobs", token, "jobs")
    artifacts = [
        item
        for item in _paged(f"{base}/runs/{run['id']}/artifacts", token, "artifacts")
        if item["name"].startswith(ARTIFACT_PREFIX)
    ]
    plan = [job for job in jobs if job["name"] == PLAN_JOB]
    if len(plan) != 1:
        raise CollectorError(f"expected one {PLAN_JOB!r} job, found {len(plan)}")
    log = _request(f"{base}/jobs/{plan[0]['id']}/logs", token, accept="*/*")
    (target / "plan-job.txt").write_bytes(log)
    for item in artifacts:
        if item.get("expired"):
            continue
        data = _request(f"{base}/artifacts/{item['id']}/zip", token, accept="*/*")
        (target / "archives" / f"{item['id']}.zip").write_bytes(data)
    (target / "run.json").write_text(canonical(_run_record(run)))
    (target / "jobs.json").write_text(canonical([_job_record(job) for job in jobs]))
    (target / "artifacts.json").write_text(
        canonical([_artifact_record(item) for item in artifacts])
    )
    return target


def _run_record(run: Mapping[str, Any]) -> dict[str, Any]:
    keys = ("id", "run_attempt", "name", "path", "event", "head_sha", "head_branch")
    return {key: run.get(key) for key in (*keys, "status", "conclusion", "html_url")}


def _job_record(job: Mapping[str, Any]) -> dict[str, Any]:
    keys = ("id", "name", "status", "conclusion", "run_attempt", "head_sha")
    return {key: job.get(key) for key in keys}


def _artifact_record(item: Mapping[str, Any]) -> dict[str, Any]:
    keys = ("id", "name", "size_in_bytes", "digest", "expired", "expires_at")
    return {key: item.get(key) for key in keys}


# ---------------------------------------------------------------- evaluate


def plan_subjects(log: bytes) -> dict[str, tuple[str, str, str]]:
    """``slug -> (owner, name, commit)`` from the Plan job's own output lines."""
    subjects: dict[str, tuple[str, str, str]] = {}
    for raw in log.decode("utf-8", errors="replace").splitlines():
        line = _LOG_PREFIX.sub("", _ANSI.sub("", raw)).strip()
        match = _PLAN_LINE.fullmatch(" " + line)
        if not match or line.startswith(("uses:", "Download action")):
            continue
        owner, name, commit = match.groups()
        key = slug(f"{owner}-{name}")
        if key in subjects and subjects[key] != (owner, name, commit):
            raise CollectorError(f"plan log names {owner}/{name} at two revisions")
        subjects[key] = (owner, name, commit)
    return subjects


def _extract(data: bytes, destination: Path) -> list[str]:
    """Write a flat archive of JSON members; refuse anything else."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = archive.infolist()
        if not members or len(members) > MAX_MEMBERS:
            raise ValueError(f"archive has {len(members)} members")
        names = []
        for member in members:
            path = PurePosixPath(member.filename)
            if member.is_dir() or len(path.parts) != 1 or path.suffix != ".json":
                raise ValueError(f"unexpected archive member {member.filename!r}")
            if member.file_size > MAX_MEMBER_BYTES:
                raise ValueError(f"archive member {member.filename!r} is too large")
            names.append(path.name)
        destination.mkdir(parents=True, exist_ok=True)
        for member in members:
            (destination / member.filename).write_bytes(archive.read(member))
    return sorted(names)


Runner = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]


def _runner(executable: str) -> Runner:
    def run(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run([executable, *args], capture_output=True, text=True, check=False)

    return run


def evaluate_subject(
    artifact: Mapping[str, Any],
    zip_bytes: bytes | None,
    subjects: Mapping[str, tuple[str, str, str]],
    legs: Mapping[str, Mapping[str, Any]],
    work: Path,
    run: Runner,
) -> dict[str, Any]:
    name = artifact["name"]
    key = re.sub(r"-\d+$", "", name.removeprefix(ARTIFACT_PREFIX))
    record: dict[str, Any] = {"artifactId": artifact["id"], "artifactName": name}
    reported = artifact.get("digest")
    record["artifactDigest"] = reported

    def outcome(category: str, detail: str) -> dict[str, Any]:
        record.update({"category": category, "detail": detail})
        return record

    if zip_bytes is None:
        return outcome("invalid-evidence", "artifact unavailable (expired or not downloaded)")
    actual = "sha256:" + sha256(zip_bytes)
    record["zipSha256"] = actual
    if reported != actual:
        return outcome("invalid-evidence", f"zip digest {actual} differs from reported {reported}")
    if key not in subjects:
        return outcome("invalid-evidence", "no planned subject matches the artifact name")
    owner, repo, commit = subjects[key]
    record.update({"repository": f"{owner}/{repo}", "revision": commit})
    leg = legs.get(f"{owner}/{repo}".lower())
    record["ciConclusion"] = leg.get("conclusion") if leg else None
    record["ciJobId"] = leg.get("id") if leg else None

    directory = work / key
    observations = directory / "observations"
    try:
        members = _extract(zip_bytes, observations)
    except (ValueError, zipfile.BadZipFile) as error:
        return outcome("invalid-evidence", f"archive refused: {error}")
    record["observations"] = {
        member: "sha256:" + sha256((observations / member).read_bytes()) for member in members
    }
    completed = []
    for member in members:
        try:
            completed.append(
                json.loads((observations / member).read_bytes())["execution"]["completedAt"]
            )
        except (ValueError, KeyError, TypeError):
            continue
    if not completed:
        return outcome("invalid-evidence", "no observation carries execution.completedAt")
    evaluation_time = max(completed)
    record["evaluationTime"] = evaluation_time

    subject = {
        "kind": "git-revision",
        "repository": {"host": "github.com", "owner": owner, "name": repo},
        "revision": {"commit": commit},
    }
    (directory / "subject.json").write_text(canonical(subject))
    admitted = directory / "admitted"
    admit = run(
        [
            "evidence",
            "admit",
            "--subject",
            str(directory / "subject.json"),
            "--input",
            str(observations),
            "--received-at",
            evaluation_time,
            "--output",
            str(admitted),
        ]
    )
    report_path = admitted / "admission-report.json"
    if admit.returncode != 0 or not report_path.exists():
        return outcome("malfunction", f"evidence admit exited {admit.returncode}")
    report = json.loads(report_path.read_bytes())
    record["admission"] = {
        "accepted": len(report.get("accepted", [])),
        "rejected": report.get("rejectedCount"),
        "quarantined": report.get("quarantinedCount"),
        "duplicates": report.get("duplicateCount"),
        "reasons": sorted(
            {
                reason.get("code", "")
                for result in report.get("results", [])
                for reason in result.get("reasons", [])
            }
        ),
        "reportSha256": "sha256:" + sha256(report_path.read_bytes()),
    }
    if report.get("rejectedCount") or report.get("quarantinedCount"):
        return outcome("invalid-evidence", "Assurance rejected or quarantined an observation")

    decisions = []
    for attempt in ("evaluation-1", "evaluation-2"):
        result = run(
            [
                "evaluate",
                "--subject",
                str(directory / "subject.json"),
                "--evidence",
                str(admitted / "accepted"),
                "--profile",
                PROFILE,
                "--policy",
                POLICY,
                "--evaluation-time",
                evaluation_time,
                "--output",
                str(directory / attempt),
            ]
        )
        decision = directory / attempt / "decision.json"
        if result.returncode not in DETERMINATE_EXITS or not decision.exists():
            return outcome("malfunction", f"evaluate exited {result.returncode}")
        decisions.append((result.returncode, decision.read_bytes()))
    if decisions[0][1] != decisions[1][1]:
        return outcome("malfunction", "replay produced a different decision")
    verify = run(["verify", "--decision", str(directory / "evaluation-1" / "decision.json")])
    try:
        verified = json.loads(verify.stdout)
    except ValueError:
        verified = {}
    if verify.returncode != 0 or verified.get("valid") is not True:
        return outcome("malfunction", "decision did not verify")

    decision = json.loads(decisions[0][1])
    verdict = decision["verdict"]
    if DETERMINATE_EXITS[decisions[0][0]] != verdict:
        return outcome("malfunction", f"exit {decisions[0][0]} disagrees with verdict {verdict}")
    record.update(
        {
            "verdict": verdict,
            "decisionId": decision.get("decisionId"),
            "decisionSha256": "sha256:" + sha256(decisions[0][1]),
            "decisionDigest": verified.get("digest"),
            "replayByteIdentical": True,
            "controls": {
                item["controlId"]: {
                    "status": item["status"],
                    "reasons": [reason["code"] for reason in item.get("reasons", [])],
                }
                for item in decision["controlResults"]
            },
        }
    )
    conclusion = record["ciConclusion"]
    if verdict == "indeterminate":
        return outcome("missing-evidence", "a mandatory control has no admissible evidence")
    if conclusion not in {"success", "failure"}:
        return outcome("missing-evidence", f"no comparable CI conclusion ({conclusion})")
    expected = "pass" if conclusion == "success" else "fail"
    category = "agreement" if verdict == expected else "disagreement"
    return outcome(category, f"Assurance {verdict}; CI {conclusion}")


def evaluate(
    layout: Path, executable: str, output: Path, run: Runner | None = None
) -> dict[str, Any]:
    run = run or _runner(executable)
    try:
        run_record = json.loads((layout / "run.json").read_text())
        jobs = json.loads((layout / "jobs.json").read_text())
        artifacts = json.loads((layout / "artifacts.json").read_text())
        subjects = plan_subjects((layout / "plan-job.txt").read_bytes())
    except (OSError, ValueError) as error:
        raise CollectorError(f"layout {layout} is unreadable: {error}") from error
    legs = {
        job["name"].removeprefix(LEG_PREFIX).lower(): job
        for job in jobs
        if job["name"].startswith(LEG_PREFIX)
    }
    output.mkdir(parents=True, exist_ok=True)
    subjects_out = []
    for artifact in sorted(artifacts, key=lambda item: item["name"]):
        path = layout / "archives" / f"{artifact['id']}.zip"
        data = path.read_bytes() if path.exists() else None
        subjects_out.append(
            evaluate_subject(artifact, data, subjects, legs, output / "subjects", run)
        )
    covered = {record.get("repository", "").lower() for record in subjects_out}
    unmatched = sorted(
        f"{owner}/{name}"
        for owner, name, _ in subjects.values()
        if f"{owner}/{name}".lower() not in covered
    )
    counts: dict[str, int] = {}
    for record in subjects_out:
        counts[record["category"]] = counts.get(record["category"], 0) + 1
    summary = {
        "schema": "l9.assurance.shadow-consumption/v1",
        "authoritative": False,
        "source": run_record,
        "profile": PROFILE,
        "policy": POLICY,
        "census": {
            "planned": len(subjects),
            "artifacts": len(artifacts),
            "plannedWithoutArtifact": unmatched,
            "categories": dict(sorted(counts.items())),
        },
        "subjects": subjects_out,
    }
    (output / "shadow-consumption.json").write_text(canonical(summary))
    (output / "shadow-consumption.md").write_text(render(summary))
    return summary


def render(summary: Mapping[str, Any]) -> str:
    source = summary["source"]
    census = summary["census"]
    lines = [
        "# Assurance shadow consumption (advisory, not a check)",
        "",
        f"Source: {CORE} run {source['id']} attempt {source['run_attempt']} "
        f"({source.get('event')}, {source.get('conclusion')}), head `{source.get('head_sha')}`.",
        f"Planned {census['planned']}; artifacts {census['artifacts']}; "
        + ", ".join(f"{key} {value}" for key, value in census["categories"].items())
        + ".",
        "",
    ]
    if census["plannedWithoutArtifact"]:
        lines += ["Planned without an artifact: " + ", ".join(census["plannedWithoutArtifact"]), ""]
    lines += [
        "| Subject | Revision | Verdict | CI | Category | Detail |",
        "|---|---|---|---|---|---|",
    ]
    for record in summary["subjects"]:
        lines.append(
            f"| {record.get('repository', record['artifactName'])} "
            f"| `{(record.get('revision') or '')[:12]}` | {record.get('verdict', '-')} "
            f"| {record.get('ciConclusion', '-')} | {record['category']} | {record['detail']} |"
        )
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    fetch_parser = commands.add_parser("fetch")
    fetch_parser.add_argument("--layout", type=Path, required=True)
    fetch_parser.add_argument("--run-id", type=int)
    evaluate_parser = commands.add_parser("evaluate")
    evaluate_parser.add_argument("--layout", type=Path, required=True)
    evaluate_parser.add_argument("--assurance", default="l9-assurance")
    evaluate_parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "fetch":
            token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
            if not token:
                raise CollectorError("GH_TOKEN or GITHUB_TOKEN is required")
            print(fetch(args.layout, token, args.run_id))
            return 0
        summary = evaluate(args.layout, args.assurance, args.output)
    except CollectorError as error:
        print(f"shadow-consume: collector error: {error}", file=sys.stderr)
        return 2
    print(render(summary), end="")
    return 3 if "malfunction" in summary["census"]["categories"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
