"""Stage 2, Stage 3, and Stage 4 verification gate runners."""

from __future__ import annotations

import json
import re
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path

from brillig.core.arch_graph import parse_likec4_allowed_edges, verify_arch_subgraph
from brillig.core.dst import generate_fault_schedule
from brillig.core.models import (
    ArchCheckResult,
    FaultEvent,
    LintViolation,
    StageId,
    StageOutcome,
    VerificationReport,
)
from brillig.core.test_lints import lint_python_test_source
from brillig.core.verdicts import (
    aggregate_verdicts,
    build_provenance,
    evaluate_mutation_verdict,
)
from brillig.shell.import_graph import run_import_linter, scan_python_imports
from brillig.shell.likec4_adapter import (
    BinaryLookup,
    CommandRunner,
    default_command_runner,
    export_likec4_json,
    resolve_binary,
    validate_likec4,
)

_IGNORED_TEST_DIRS = frozenset({".venv", "venv", "mutants", "__pycache__", ".git"})


def _resolve_tool(binary_name: str, which: BinaryLookup) -> list[str] | None:
    """Prefer sibling venv executable beside sys.executable, then PATH lookup."""
    sibling = Path(sys.executable).parent / binary_name
    if sibling.is_file():
        return [str(sibling)]
    return resolve_binary(((binary_name,),), which=which)


def _run_simple_tool_gate(
    *,
    stage: StageId,
    name: str,
    binary_name: str,
    args: Sequence[str],
    project_dir: Path,
    required: bool,
    runner: CommandRunner,
    which: BinaryLookup,
    timeout: float,
) -> StageOutcome:
    """Execute a CLI tool and map missing/timeout -> UNKNOWN, 0 -> PASS, non-zero -> FAIL."""
    cmd_prefix = _resolve_tool(binary_name, which)
    if cmd_prefix is None:
        return StageOutcome(
            stage=stage,
            name=name,
            status="UNKNOWN",
            required=required,
            details=f"'{binary_name}' binary is not available",
        )

    result = runner([*cmd_prefix, *args], project_dir, timeout)
    if result.missing_binary or result.timed_out:
        reason = "timed out" if result.timed_out else "binary missing"
        return StageOutcome(
            stage=stage,
            name=name,
            status="UNKNOWN",
            required=required,
            details=f"{binary_name} {reason}: {result.stderr.strip()}",
        )

    if result.returncode != 0:
        detail = (result.stdout or result.stderr).strip() or f"exit code {result.returncode}"
        return StageOutcome(
            stage=stage,
            name=name,
            status="FAIL",
            required=required,
            details=detail,
        )

    return StageOutcome(
        stage=stage,
        name=name,
        status="PASS",
        required=required,
        details=f"{binary_name} passed",
    )


def run_ruff_check(
    project_dir: Path,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 30.0,
) -> StageOutcome:
    """Run `ruff check .` in project_dir."""
    return _run_simple_tool_gate(
        stage="stage2",
        name="ruff",
        binary_name="ruff",
        args=("check", "."),
        project_dir=project_dir,
        required=True,
        runner=runner,
        which=which,
        timeout=timeout,
    )


def run_pyright_check(
    project_dir: Path,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 60.0,
) -> StageOutcome:
    """Run `pyright` in project_dir."""
    return _run_simple_tool_gate(
        stage="stage2",
        name="pyright",
        binary_name="pyright",
        args=(),
        project_dir=project_dir,
        required=True,
        runner=runner,
        which=which,
        timeout=timeout,
    )


def discover_python_test_files(paths: Sequence[Path]) -> list[Path]:
    """Collect Python test files under the provided files or directories."""
    collected: list[Path] = []
    for path in paths:
        if path.is_file() and path.suffix == ".py":
            collected.append(path)
        elif path.is_dir():
            for candidate in sorted(path.rglob("*.py")):
                if any(part in _IGNORED_TEST_DIRS for part in candidate.parts):
                    continue
                if candidate.name.startswith("test_") or candidate.name.endswith("_test.py"):
                    collected.append(candidate)
    return sorted(set(collected))


def run_test_lints(test_paths: Sequence[Path]) -> tuple[StageOutcome, tuple[LintViolation, ...]]:
    """Run deterministic AST test-quality lints over Python test files."""
    files = discover_python_test_files(test_paths)
    if not files:
        return (
            StageOutcome(
                stage="stage2",
                name="test-lints",
                status="UNKNOWN",
                required=True,
                details="No Python test files discovered to lint",
            ),
            (),
        )

    violations: list[LintViolation] = []
    for file_path in files:
        source = file_path.read_text(encoding="utf-8")
        violations.extend(lint_python_test_source(source, str(file_path)))

    ordered = tuple(sorted(violations, key=lambda v: (v.file, v.line, v.col, v.rule_id)))
    if ordered:
        summary = "; ".join(f"{v.file}:{v.line}:{v.col} [{v.rule_id}]" for v in ordered[:5])
        return (
            StageOutcome(
                stage="stage2",
                name="test-lints",
                status="FAIL",
                required=True,
                details=f"Found {len(ordered)} test lint violation(s): {summary}",
            ),
            ordered,
        )

    return (
        StageOutcome(
            stage="stage2",
            name="test-lints",
            status="PASS",
            required=True,
            details=f"Linted {len(files)} test file(s) with 0 violations",
        ),
        (),
    )


def run_arch_check(
    project_dir: Path,
    model_dir: Path | None = None,
    likec4_json_path: Path | None = None,
    package_root: Path | None = None,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 30.0,
) -> tuple[StageOutcome, ArchCheckResult]:
    """Verify code imports form a subgraph of the LikeC4 architecture model."""
    likec4_data: dict[str, object] | None = None
    reason = ""

    if likec4_json_path is not None:
        if not likec4_json_path.is_file():
            reason = f"LikeC4 JSON file not found: {likec4_json_path}"
        else:
            try:
                loaded = json.loads(likec4_json_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    likec4_data = loaded
                else:
                    reason = "LikeC4 JSON root is not an object"
            except json.JSONDecodeError as exc:
                reason = f"Invalid LikeC4 JSON: {exc}"
    else:
        resolved_model_dir = model_dir or (project_dir / "architecture")
        if not resolved_model_dir.is_dir():
            reason = f"LikeC4 model directory not found: {resolved_model_dir}"
        else:
            likec4_data, reason = export_likec4_json(
                resolved_model_dir,
                runner=runner,
                which=which,
                timeout=timeout,
            )

    if likec4_data is None:
        unknown_result = ArchCheckResult(status="UNKNOWN", forbidden_edges=(), reason=reason)
        return (
            StageOutcome(
                stage="stage2",
                name="arch-check",
                status="UNKNOWN",
                required=True,
                details=reason,
            ),
            unknown_result,
        )

    parsed = parse_likec4_allowed_edges(likec4_data)
    if parsed is None:
        malformed_reason = "LikeC4 JSON model is malformed"
        unknown_result = ArchCheckResult(
            status="UNKNOWN",
            forbidden_edges=(),
            reason=malformed_reason,
        )
        return (
            StageOutcome(
                stage="stage2",
                name="arch-check",
                status="UNKNOWN",
                required=True,
                details=malformed_reason,
            ),
            unknown_result,
        )

    modeled_modules, arch_edges = parsed
    scan_root = package_root or project_dir
    code_edges = scan_python_imports(scan_root, modeled_modules)
    arch_result = verify_arch_subgraph(arch_edges, code_edges, modeled_modules)
    return (
        StageOutcome(
            stage="stage2",
            name="arch-check",
            status=arch_result.status,
            required=True,
            details=arch_result.reason,
        ),
        arch_result,
    )


def run_pytest_check(
    project_dir: Path,
    target_paths: Sequence[Path] | None = None,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 120.0,
) -> StageOutcome:
    """Run pytest and enforce three-valued soundness (0 tests collected -> UNKNOWN)."""
    cmd_prefix = _resolve_tool("pytest", which)
    if cmd_prefix is None:
        return StageOutcome(
            stage="stage3",
            name="pytest",
            status="UNKNOWN",
            required=True,
            details="'pytest' binary is not available",
        )

    args = [str(p) for p in target_paths] if target_paths else []
    result = runner([*cmd_prefix, *args], project_dir, timeout)
    if result.missing_binary or result.timed_out:
        reason = "timed out" if result.timed_out else "binary missing"
        return StageOutcome(
            stage="stage3",
            name="pytest",
            status="UNKNOWN",
            required=True,
            details=f"pytest {reason}: {result.stderr.strip()}",
        )

    combined = f"{result.stdout}\n{result.stderr}"
    if result.returncode == 5 or "no tests ran" in combined.lower():
        return StageOutcome(
            stage="stage3",
            name="pytest",
            status="UNKNOWN",
            required=True,
            details="pytest collected 0 tests",
        )
    if result.returncode == 1:
        return StageOutcome(
            stage="stage3",
            name="pytest",
            status="FAIL",
            required=True,
            details=combined.strip() or "pytest reported test failures",
        )
    if result.returncode != 0:
        return StageOutcome(
            stage="stage3",
            name="pytest",
            status="UNKNOWN",
            required=True,
            details=f"pytest harness error (exit {result.returncode}): {combined.strip()}",
        )

    return StageOutcome(
        stage="stage3",
        name="pytest",
        status="PASS",
        required=True,
        details="pytest passed",
    )


def run_dst_check(
    seeds: int = 5,
    steps: int = 50,
    fault_rate: float = 0.2,
    targets: Sequence[str] = ("io", "clock", "network"),
) -> tuple[StageOutcome, dict[int, tuple[FaultEvent, ...]]]:
    """Run multi-seed deterministic fault schedule generation and replay-stability check."""
    if seeds <= 0 or steps < 0 or not (0.0 <= fault_rate <= 1.0) or not targets:
        return (
            StageOutcome(
                stage="stage3",
                name="dst",
                status="UNKNOWN",
                required=True,
                details="Invalid DST parameters",
            ),
            {},
        )

    schedules: dict[int, tuple[FaultEvent, ...]] = {}
    for seed in range(seeds):
        first = generate_fault_schedule(seed=seed, steps=steps, fault_rate=fault_rate, targets=targets)
        second = generate_fault_schedule(seed=seed, steps=steps, fault_rate=fault_rate, targets=targets)
        if first != second:
            return (
                StageOutcome(
                    stage="stage3",
                    name="dst",
                    status="FAIL",
                    required=True,
                    details=f"DST non-determinism detected for seed={seed}",
                ),
                schedules,
            )
        schedules[seed] = first

    total_events = sum(len(ev) for ev in schedules.values())
    return (
        StageOutcome(
            stage="stage3",
            name="dst",
            status="PASS",
            required=True,
            details=f"Generated {total_events} deterministic fault events across {seeds} seeds",
        ),
        schedules,
    )


def _parse_mutmut_results_text(text: str) -> dict[str, int]:
    """Parse `mutmut results --all true` lines into status counts."""
    counts = {"killed": 0, "survived": 0, "timeout": 0, "no_tests": 0, "skipped": 0}
    line_pattern = re.compile(r":\s*([a-zA-Z ]+)\s*$")
    for line in text.splitlines():
        match = line_pattern.search(line)
        if not match:
            continue
        status = match.group(1).strip().lower()
        if status == "killed":
            counts["killed"] += 1
        elif status == "survived":
            counts["survived"] += 1
        elif status == "timeout":
            counts["timeout"] += 1
        elif status in {"no tests", "no_tests"}:
            counts["no_tests"] += 1
        elif status == "skipped":
            counts["skipped"] += 1
    return counts


def run_mutmut_check(
    project_dir: Path,
    min_kill_rate: float = 0.6,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 300.0,
) -> StageOutcome:
    """Run mutmut v3 and evaluate kill rate via `evaluate_mutation_verdict`."""
    cmd_prefix = _resolve_tool("mutmut", which)
    if cmd_prefix is None:
        return StageOutcome(
            stage="stage4",
            name="mutmut",
            status="UNKNOWN",
            required=True,
            details="'mutmut' binary is not available",
        )

    run_res = runner([*cmd_prefix, "run"], project_dir, timeout)
    if run_res.missing_binary or run_res.timed_out:
        reason = "timed out" if run_res.timed_out else "binary missing"
        return StageOutcome(
            stage="stage4",
            name="mutmut",
            status="UNKNOWN",
            required=True,
            details=f"mutmut run {reason}: {run_res.stderr.strip()}",
        )

    if run_res.returncode != 0:
        detail = "\n".join(part for part in (run_res.stdout.strip(), run_res.stderr.strip()) if part)
        if not detail:
            detail = f"exit code {run_res.returncode}"
        return StageOutcome(
            stage="stage4",
            name="mutmut",
            status="UNKNOWN",
            required=True,
            details=f"mutmut run failed: {detail}",
        )

    export_res = runner([*cmd_prefix, "export-cicd-stats"], project_dir, timeout)
    stats_path = project_dir / "mutants" / "mutmut-cicd-stats.json"
    counts: dict[str, int] | None = None

    if not export_res.missing_binary and not export_res.timed_out and stats_path.is_file():
        try:
            raw_stats = json.loads(stats_path.read_text(encoding="utf-8"))
            if isinstance(raw_stats, dict):
                counts = {
                    "killed": int(raw_stats.get("killed", 0)),
                    "survived": int(raw_stats.get("survived", 0)),
                    "timeout": int(raw_stats.get("timeout", 0)),
                    "no_tests": int(raw_stats.get("no_tests", 0)),
                    "skipped": int(raw_stats.get("skipped", 0)),
                }
        except (json.JSONDecodeError, ValueError, TypeError):
            counts = None

    if counts is None:
        res_out = runner([*cmd_prefix, "results", "--all", "true"], project_dir, timeout)
        if res_out.missing_binary or res_out.timed_out or res_out.returncode != 0:
            return StageOutcome(
                stage="stage4",
                name="mutmut",
                status="UNKNOWN",
                required=True,
                details="Failed to collect mutmut results",
            )
        counts = _parse_mutmut_results_text(res_out.stdout)

    verdict = evaluate_mutation_verdict(
        killed=counts["killed"],
        survived=counts["survived"],
        timeout=counts["timeout"],
        no_tests=counts["no_tests"],
        skipped_decorated=counts["skipped"],
        min_kill_rate=min_kill_rate,
    )
    return StageOutcome(
        stage="stage4",
        name="mutmut",
        status=verdict,
        required=True,
        details=(
            f"killed={counts['killed']} survived={counts['survived']} "
            f"timeout={counts['timeout']} no_tests={counts['no_tests']} "
            f"skipped={counts['skipped']} (min_kill_rate={min_kill_rate:.2f})"
        ),
    )


def run_crosshair_check(
    project_dir: Path,
    target_paths: Sequence[Path] | None = None,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 60.0,
) -> StageOutcome:
    """Run optional CrossHair symbolic check without failing when unavailable."""
    args = ["check", *(str(p) for p in (target_paths or (project_dir,)))]
    return _run_simple_tool_gate(
        stage="stage4",
        name="crosshair",
        binary_name="crosshair",
        args=args,
        project_dir=project_dir,
        required=False,
        runner=runner,
        which=which,
        timeout=timeout,
    )


def verify_project(
    project_dir: Path,
    model_dir: Path | None = None,
    likec4_json_path: Path | None = None,
    package_root: Path | None = None,
    test_paths: Sequence[Path] | None = None,
    include_mutmut: bool = True,
    min_kill_rate: float = 0.6,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
) -> VerificationReport:
    """Execute the full verification pipeline and build a Provenance-backed report."""
    outcomes: list[StageOutcome] = []
    resolved_model_dir = model_dir or (project_dir / "architecture")

    if likec4_json_path is None and resolved_model_dir.is_dir():
        outcomes.append(validate_likec4(resolved_model_dir, runner=runner, which=which))

    outcomes.append(run_ruff_check(project_dir, runner=runner, which=which))
    outcomes.append(run_pyright_check(project_dir, runner=runner, which=which))

    lint_outcome, _ = run_test_lints(test_paths or (project_dir / "tests",))
    outcomes.append(lint_outcome)

    arch_outcome, _ = run_arch_check(
        project_dir,
        model_dir=resolved_model_dir,
        likec4_json_path=likec4_json_path,
        package_root=package_root,
        runner=runner,
        which=which,
    )
    outcomes.append(arch_outcome)

    if (project_dir / "pyproject.toml").is_file() or (project_dir / ".importlinter").is_file():
        outcomes.append(run_import_linter(project_dir, runner=runner, which=which))

    outcomes.append(run_pytest_check(project_dir, target_paths=test_paths, runner=runner, which=which))
    dst_outcome, _ = run_dst_check()
    outcomes.append(dst_outcome)

    if include_mutmut:
        outcomes.append(
            run_mutmut_check(
                project_dir,
                min_kill_rate=min_kill_rate,
                runner=runner,
                which=which,
            )
        )
    else:
        outcomes.append(
            StageOutcome(
                stage="stage4",
                name="mutmut",
                status="UNKNOWN",
                required=False,
                details="Skipped by caller (--skip-mutmut)",
            )
        )

    outcomes.append(run_crosshair_check(project_dir, runner=runner, which=which))

    overall = aggregate_verdicts(outcomes)
    unknown_names = [f"{o.stage}:{o.name} ({o.details})" for o in outcomes if o.status == "UNKNOWN"]
    failed_names = [f"{o.stage}:{o.name}" for o in outcomes if o.status == "FAIL"]

    if overall == "PASS" and not unknown_names:
        certainty = "HIGH"
    elif overall == "FAIL" or len(unknown_names) <= 2:
        certainty = "MEDIUM"
    else:
        certainty = "LOW"

    why = (
        f"Failed gates: {', '.join(failed_names)}"
        if failed_names
        else f"Evaluated {len(outcomes)} gate(s); {len(unknown_names)} returned UNKNOWN"
    )
    provenance = build_provenance(
        what=f"Verified project at {project_dir} across {len(outcomes)} stage gate(s)",
        why=why,
        certainty=certainty,
        blind_spots=unknown_names,
    )
    return VerificationReport(
        overall=overall,
        stages=tuple(outcomes),
        provenance=provenance,
    )
