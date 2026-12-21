#!/usr/bin/env python3
from __future__ import annotations

import os
import shutil
import site
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = "2.2.0"

COMMANDS = [
    [sys.executable, "scripts/sync_protocol_bundle.py", "--check"],
    [sys.executable, "-m", "compileall", "-q", "src", "scripts", "tests"],
    [sys.executable, "scripts/validate_schemas.py"],
    [sys.executable, "scripts/validate_registries.py"],
    [sys.executable, "scripts/validate_boundaries.py"],
    [sys.executable, "scripts/validate_l9_alignment.py"],
    [sys.executable, "scripts/validate_fixtures.py"],
    [sys.executable, "-m", "pytest", "-q"],
    [sys.executable, "scripts/verify_replay.py"],
    [sys.executable, "scripts/benchmark.py"],
    [sys.executable, "scripts/generate_inventory.py", "--check"],
    [sys.executable, "scripts/generate_l9_meta.py", "--check"],
    [sys.executable, "scripts/validate_completeness.py"],
]

#: The commands that run tests (TEST-NIGHTLY, founder decision 2026-12-21: no
#: test run on a pull request into main or a push; the nightly runs them).
#: ``--no-tests`` leaves them out and keeps every gate and the wheel exercise.
TEST_COMMANDS = (
    [sys.executable, "-m", "pytest", "-q"],
    [sys.executable, "scripts/verify_replay.py"],
    [sys.executable, "scripts/benchmark.py"],
)


RESIDUE_DIR_NAMES = (
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "build",
    "dist",
    "htmlcov",
)
# Never walk into these while hunting residue. A virtualenv is the dangerous
# one: pip's own tree contains pip/_internal/operations/build, so an unscoped
# rglob("build") + rmtree deleted part of the installed pip and the very next
# step -- _exercise_wheel's `python -m pip wheel` -- then died inside pip with
# ModuleNotFoundError. Any dependency shipping a build/ or dist/ subpackage was
# corrupted the same way. .git is listed for the same reason: this function
# deletes, so it must never be pointed at anything it does not own.
UNOWNED_TREES = frozenset({".git", ".venv", "venv", "node_modules"})


def _clean_residue() -> None:
    def owned(path: Path) -> bool:
        return not any(part in UNOWNED_TREES for part in path.relative_to(ROOT).parts)

    for name in RESIDUE_DIR_NAMES:
        for path in ROOT.rglob(name):
            if path.is_dir() and owned(path):
                shutil.rmtree(path, ignore_errors=True)
    for path in ROOT.rglob("*.py[co]"):
        if owned(path):
            path.unlink(missing_ok=True)
    for path in ROOT.rglob("*.egg-info"):
        if path.is_dir() and owned(path):
            shutil.rmtree(path, ignore_errors=True)
    for name in (".coverage",):
        (ROOT / name).unlink(missing_ok=True)


def _exercise_wheel(env: dict[str, str]) -> None:
    isolated_env = {
        key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "PYTHONHOME"}
    }
    isolated_env["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(prefix="l9-assurance-wheel-") as directory:
        workspace = Path(directory)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "wheel",
                ".",
                "--no-deps",
                "--no-build-isolation",
                "--wheel-dir",
                directory,
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )
        wheels = list(workspace.glob("*.whl"))
        if len(wheels) != 1:
            raise RuntimeError(f"Expected one wheel, found {len(wheels)}")
        wheel = wheels[0]
        print(f"Wheel built: {wheel.name}")

        venv = workspace / "venv"
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        python = venv / "bin" / "python"
        subprocess.run(
            [str(python), "-m", "pip", "install", "--force-reinstall", "--no-deps", str(wheel)],
            check=True,
            env=isolated_env,
        )

        venv_site = Path(
            subprocess.check_output(
                [str(python), "-c", "import site; print(site.getsitepackages()[0])"],
                text=True,
                env=isolated_env,
            ).strip()
        )
        approved_dependency_paths = [path for path in site.getsitepackages() if Path(path).is_dir()]
        (venv_site / "l9_assurance_approved_dependencies.pth").write_text(
            "\n".join(approved_dependency_paths) + "\n",
            encoding="utf-8",
        )

        metadata_check = (
            "from importlib.metadata import requires, version; "
            f"assert version('l9-assurance') == '{RELEASE}'; "
            "required = requires('l9-assurance') or []; "
            "assert any(item.startswith('jsonschema') for item in required); "
            "assert any(item.startswith('referencing') for item in required); "
            "assert any(item.startswith('PyYAML') for item in required)"
        )
        subprocess.run([str(python), "-c", metadata_check], check=True, env=isolated_env)
        origin_check = (
            "from pathlib import Path; import l9_assurance; "
            f"origin = Path(l9_assurance.__file__).resolve(); venv = Path({str(venv_site)!r}).resolve(); "
            "assert origin.is_relative_to(venv), (origin, venv)"
        )
        subprocess.run([str(python), "-c", origin_check], check=True, env=isolated_env)
        subprocess.run(
            [str(python), "-m", "l9_assurance", "capabilities", "--json"],
            check=True,
            stdout=subprocess.DEVNULL,
            env=isolated_env,
        )
        plan = workspace / "plan.json"
        subprocess.run(
            [
                str(python),
                "-m",
                "l9_assurance",
                "plan",
                "--profile",
                "l9.pull-request@1",
                "--subject",
                str(ROOT / "fixtures" / "valid" / "subject.json"),
                "--output",
                str(plan),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            env=isolated_env,
        )
        subprocess.run(
            [str(python), "-m", "l9_assurance", "verify-plan", "--plan", str(plan)],
            check=True,
            stdout=subprocess.DEVNULL,
            env=isolated_env,
        )
        print(
            "Wheel installed and exercised from the isolated environment without repository checkout"
        )


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args not in ([], ["--no-tests"]):
        raise SystemExit(f"usage: ci.py [--no-tests] (got {args})")
    commands = (
        [command for command in COMMANDS if command not in TEST_COMMANDS]
        if args == ["--no-tests"]
        else COMMANDS
    )
    env = {
        **os.environ,
        "PYTHONPATH": str(ROOT / "src"),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    for index, command in enumerate(commands, start=1):
        if command[-1] == "scripts/validate_completeness.py":
            _clean_residue()
        print(f"[{index}/{len(commands)}] {' '.join(command)}", flush=True)
        subprocess.run(command, cwd=ROOT, env=env, check=True)
    _exercise_wheel(env)
    _clean_residue()
    print("L9 Assurance Python CI: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
