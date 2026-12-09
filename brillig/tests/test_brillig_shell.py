"""Integration and unit tests for brillig.shell and brillig.cli."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from assertpy import assert_that

from brillig.cli import main
from brillig.core.models import ProvenanceSummary, StageOutcome, VerificationReport
from brillig.shell.gate_runner import (
    run_arch_check,
    run_dst_check,
    run_mutmut_check,
    run_pytest_check,
    run_ruff_check,
    run_test_lints,
    verify_project,
)
from brillig.shell.import_graph import scan_python_imports
from brillig.shell.likec4_adapter import CommandOutput, export_likec4_json, validate_likec4
from brillig.shell.reporter import render_json_report, render_markdown_report


def given_missing_likec4_binary_when_validated_then_returns_unknown(tmp_path: Path) -> None:
    outcome = validate_likec4(tmp_path, which=lambda _name: None)

    assert_that(outcome.status).is_equal_to("UNKNOWN")
    assert_that(outcome.stage).is_equal_to("stage0")


def given_likec4_timeout_when_validated_then_returns_unknown(tmp_path: Path) -> None:
    def timeout_runner(_cmd: Sequence[str], _cwd: Path, _timeout: float) -> CommandOutput:
        return CommandOutput(returncode=124, stdout="", stderr="timed out", timed_out=True)

    outcome = validate_likec4(tmp_path, runner=timeout_runner, which=lambda _name: "/usr/bin/likec4")

    assert_that(outcome.status).is_equal_to("UNKNOWN")


def given_valid_likec4_export_output_when_exported_then_parses_json_dict(tmp_path: Path) -> None:
    payload = {"elements": {"a": {"id": "a", "kind": "module"}}, "relations": {}}

    def ok_runner(cmd: Sequence[str], _cwd: Path, _timeout: float) -> CommandOutput:
        out_idx = list(cmd).index("-o") + 1
        Path(cmd[out_idx]).write_text(json.dumps(payload), encoding="utf-8")
        return CommandOutput(returncode=0, stdout="", stderr="")

    data, reason = export_likec4_json(
        tmp_path,
        runner=ok_runner,
        which=lambda name: "/usr/bin/npx" if name == "npx" else None,
    )

    assert_that(reason).is_equal_to("ok")
    assert_that(data).is_equal_to(payload)


def given_python_package_tree_when_imports_scanned_then_extracts_modeled_edges(tmp_path: Path) -> None:
    pkg = tmp_path / "sample_pkg"
    (pkg / "core").mkdir(parents=True)
    (pkg / "shell").mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "shell" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core" / "logic.py").write_text("import json\n", encoding="utf-8")
    (pkg / "shell" / "adapter.py").write_text(
        "from ..core import logic\nimport sample_pkg.core.logic\n",
        encoding="utf-8",
    )

    edges = scan_python_imports(
        pkg,
        frozenset({"sample_pkg.shell", "sample_pkg.core"}),
    )

    assert_that(edges).is_equal_to(frozenset({("sample_pkg.shell", "sample_pkg.core")}))


def given_zero_collected_tests_when_pytest_gate_runs_then_returns_unknown(tmp_path: Path) -> None:
    def zero_tests_runner(_cmd: Sequence[str], _cwd: Path, _timeout: float) -> CommandOutput:
        return CommandOutput(returncode=5, stdout="collected 0 items\nno tests ran", stderr="")

    outcome = run_pytest_check(tmp_path, runner=zero_tests_runner, which=lambda _n: "pytest")

    assert_that(outcome.status).is_equal_to("UNKNOWN")


def given_tool_timeout_when_ruff_runs_then_returns_unknown(tmp_path: Path) -> None:
    def timeout_runner(_cmd: Sequence[str], _cwd: Path, _timeout: float) -> CommandOutput:
        return CommandOutput(returncode=124, stdout="", stderr="timeout", timed_out=True)

    outcome = run_ruff_check(tmp_path, runner=timeout_runner, which=lambda _n: "ruff")

    assert_that(outcome.status).is_equal_to("UNKNOWN")


def given_mutmut_cicd_stats_when_evaluated_then_returns_pass_or_fail(tmp_path: Path) -> None:
    mutants_dir = tmp_path / "mutants"
    mutants_dir.mkdir()
    (mutants_dir / "mutmut-cicd-stats.json").write_text(
        json.dumps({"killed": 8, "survived": 2, "timeout": 0, "no_tests": 0, "skipped": 0}),
        encoding="utf-8",
    )

    def ok_runner(_cmd: Sequence[str], _cwd: Path, _timeout: float) -> CommandOutput:
        return CommandOutput(returncode=0, stdout="", stderr="")

    outcome = run_mutmut_check(tmp_path, min_kill_rate=0.6, runner=ok_runner, which=lambda _n: "mutmut")

    assert_that(outcome.status).is_equal_to("PASS")


def given_mutmut_decorated_skips_when_evaluated_then_returns_fail(tmp_path: Path) -> None:
    def results_runner(cmd: Sequence[str], _cwd: Path, _timeout: float) -> CommandOutput:
        if "results" in cmd:
            return CommandOutput(
                returncode=0,
                stdout="    pkg.core.f__mutmut_1: killed\n    pkg.core.g__mutmut_1: skipped\n",
                stderr="",
            )
        return CommandOutput(returncode=0, stdout="", stderr="")

    outcome = run_mutmut_check(tmp_path, min_kill_rate=0.6, runner=results_runner, which=lambda _n: "mutmut")

    assert_that(outcome.status).is_equal_to("FAIL")


def given_preexported_likec4_json_and_clean_package_when_arch_checked_then_returns_pass(
    tmp_path: Path,
) -> None:
    pkg = tmp_path / "app"
    (pkg / "core").mkdir(parents=True)
    (pkg / "shell").mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "shell" / "__init__.py").write_text("from app.core import domain\n", encoding="utf-8")
    (pkg / "core" / "domain.py").write_text("VALUE = 1\n", encoding="utf-8")

    likec4_json = tmp_path / "likec4.json"
    likec4_json.write_text(
        json.dumps(
            {
                "elements": {
                    "app.shell": {"id": "app.shell", "kind": "module"},
                    "app.core": {"id": "app.core", "kind": "module"},
                },
                "relations": {
                    "r1": {"source": {"model": "app.shell"}, "target": {"model": "app.core"}},
                },
            }
        ),
        encoding="utf-8",
    )

    outcome, arch_res = run_arch_check(
        tmp_path,
        likec4_json_path=likec4_json,
        package_root=pkg,
    )

    assert_that(outcome.status).is_equal_to("PASS")
    assert_that(arch_res.forbidden_edges).is_empty()


def given_clean_test_file_when_run_test_lints_invoked_then_returns_pass(tmp_path: Path) -> None:
    test_file = tmp_path / "test_example.py"
    test_file.write_text(
        "def given_x_when_y_then_z():\n    assert 1 == 1\n",
        encoding="utf-8",
    )

    outcome, violations = run_test_lints([tmp_path])

    assert_that(outcome.status).is_equal_to("PASS")
    assert_that(violations).is_empty()


def given_verification_report_when_rendered_as_json_and_markdown_then_includes_provenance() -> None:
    report = VerificationReport(
        overall="UNKNOWN",
        stages=(
            StageOutcome(stage="stage2", name="ruff", status="PASS", required=True, details="ok"),
            StageOutcome(stage="stage4", name="mutmut", status="UNKNOWN", required=True, details="missing"),
        ),
        provenance=ProvenanceSummary(
            what="Verified project",
            why="Evaluated 2 gates",
            certainty="MEDIUM",
            blind_spots=("stage4:mutmut (missing)",),
        ),
    )

    parsed_json = json.loads(render_json_report(report))
    markdown = render_markdown_report(report)

    assert_that(parsed_json["overall"]).is_equal_to("UNKNOWN")
    assert_that(parsed_json["provenance"]["blind_spots"]).is_equal_to(["stage4:mutmut (missing)"])
    assert_that(markdown).contains("Two-Stage Provenance")
    assert_that(markdown).contains("stage4:mutmut (missing)")


def given_dst_cli_command_when_invoked_then_exits_zero_with_json_report(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(["dst", "--seeds", "3", "--steps", "10", "--fault-rate", "0.2", "--format", "json"])
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert_that(code).is_equal_to(0)
    assert_that(payload["overall"]).is_equal_to("PASS")


def given_lint_tests_cli_with_missing_dir_when_invoked_then_exits_two_for_unknown(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(["lint-tests", str(tmp_path / "missing"), "--format", "json"])
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert_that(code).is_equal_to(2)
    assert_that(payload["overall"]).is_equal_to("UNKNOWN")


def given_verify_project_with_all_passing_runners_when_executed_then_returns_pass(
    tmp_path: Path,
) -> None:
    pkg = tmp_path / "demo"
    (pkg / "core").mkdir(parents=True)
    (pkg / "shell").mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "shell" / "__init__.py").write_text("from demo.core import calc\n", encoding="utf-8")
    (pkg / "core" / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_calc.py").write_text(
        "def given_ints_when_added_then_returns_sum():\n    assert 1 + 1 == 2\n",
        encoding="utf-8",
    )
    (tmp_path / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
    likec4_json = tmp_path / "likec4.json"
    likec4_json.write_text(
        json.dumps(
            {
                "elements": {
                    "demo.shell": {"id": "demo.shell", "kind": "module"},
                    "demo.core": {"id": "demo.core", "kind": "module"},
                },
                "relations": {
                    "r1": {"source": {"model": "demo.shell"}, "target": {"model": "demo.core"}},
                },
            }
        ),
        encoding="utf-8",
    )
    mutants_dir = tmp_path / "mutants"
    mutants_dir.mkdir()
    (mutants_dir / "mutmut-cicd-stats.json").write_text(
        json.dumps({"killed": 5, "survived": 0, "timeout": 0, "no_tests": 0, "skipped": 0}),
        encoding="utf-8",
    )

    def passing_runner(_cmd: Sequence[str], _cwd: Path, _timeout: float) -> CommandOutput:
        return CommandOutput(returncode=0, stdout="1 passed", stderr="")

    report = verify_project(
        project_dir=tmp_path,
        likec4_json_path=likec4_json,
        package_root=pkg,
        include_mutmut=True,
        runner=passing_runner,
        which=lambda name: f"/usr/bin/{name}",
    )

    assert_that(report.overall).is_equal_to("PASS")
    assert_that(report.provenance.certainty).is_equal_to("HIGH")
    assert_that(report.provenance.blind_spots).is_empty()


def given_dst_step_check_when_run_then_returns_schedules_for_all_seeds() -> None:
    outcome, schedules = run_dst_check(seeds=4, steps=15, fault_rate=0.5)

    assert_that(outcome.status).is_equal_to("PASS")
    assert_that(schedules.keys()).contains_only(0, 1, 2, 3)
