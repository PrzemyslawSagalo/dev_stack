"""Thin CLI dispatch for Brillig verification subcommands."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from brillig.core.models import StageOutcome, VerdictStatus, VerificationReport
from brillig.core.verdicts import aggregate_verdicts, build_provenance
from brillig.shell.gate_runner import (
    run_arch_check,
    run_dst_check,
    run_mutmut_check,
    run_test_lints,
    verify_project,
)
from brillig.shell.reporter import render_json_report, render_markdown_report

_EXIT_CODES: dict[VerdictStatus, int] = {
    "PASS": 0,
    "FAIL": 1,
    "UNKNOWN": 2,
}


def _single_stage_report(
    outcome: StageOutcome,
    what: str,
    blind_spots: Sequence[str] = (),
) -> VerificationReport:
    overall = aggregate_verdicts((outcome,))
    spots = list(blind_spots)
    if outcome.status == "UNKNOWN" and outcome.details:
        spots.append(f"{outcome.stage}:{outcome.name} ({outcome.details})")
    certainty = "HIGH" if overall == "PASS" and not spots else "LOW" if overall == "UNKNOWN" else "MEDIUM"
    return VerificationReport(
        overall=overall,
        stages=(outcome,),
        provenance=build_provenance(
            what=what,
            why=outcome.details or f"Gate {outcome.name} finished with {outcome.status}",
            certainty=certainty,
            blind_spots=spots,
        ),
    )


def _emit_report(report: VerificationReport, fmt: str) -> int:
    rendered = render_json_report(report) if fmt == "json" else render_markdown_report(report)
    print(rendered)
    return _EXIT_CODES[report.overall]


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI parser for `brillig`."""
    parser = argparse.ArgumentParser(prog="brillig", description="Brillig verification engine")
    subparsers = parser.add_subparsers(dest="command", required=True)

    arch_p = subparsers.add_parser("arch-check", help="Check code imports against LikeC4 model")
    arch_p.add_argument("path", nargs="?", default=".", help="Project directory to inspect")
    arch_p.add_argument("--model-dir", default=None, help="Directory containing LikeC4 .c4 files")
    arch_p.add_argument("--likec4-json", default=None, help="Pre-exported LikeC4 JSON path")
    arch_p.add_argument("--package-root", default=None, help="Python package root to scan")
    arch_p.add_argument("--format", choices=("markdown", "json"), default="markdown")

    lint_p = subparsers.add_parser("lint-tests", help="Run AST test-quality lints")
    lint_p.add_argument("paths", nargs="*", default=["tests"], help="Test files or directories")
    lint_p.add_argument("--format", choices=("markdown", "json"), default="markdown")

    dst_p = subparsers.add_parser("dst", help="Run deterministic simulation fault scheduler")
    dst_p.add_argument("--seeds", type=int, default=5)
    dst_p.add_argument("--steps", type=int, default=50)
    dst_p.add_argument("--fault-rate", type=float, default=0.2)
    dst_p.add_argument("--targets", nargs="+", default=["io", "clock", "network"])
    dst_p.add_argument("--format", choices=("markdown", "json"), default="markdown")

    mut_p = subparsers.add_parser("mutate", help="Run mutmut mutation testing gate")
    mut_p.add_argument("path", nargs="?", default=".", help="Project directory")
    mut_p.add_argument("--min-kill-rate", type=float, default=0.6)
    mut_p.add_argument("--format", choices=("markdown", "json"), default="markdown")

    ver_p = subparsers.add_parser("verify", help="Run full verification pipeline")
    ver_p.add_argument("path", nargs="?", default=".", help="Project directory")
    ver_p.add_argument("--model-dir", default=None, help="Directory containing LikeC4 .c4 files")
    ver_p.add_argument("--likec4-json", default=None, help="Pre-exported LikeC4 JSON path")
    ver_p.add_argument("--package-root", default=None, help="Python package root to scan")
    ver_p.add_argument("--skip-mutmut", action="store_true", help="Skip Stage 4 mutmut run")
    ver_p.add_argument("--min-kill-rate", type=float, default=0.6)
    ver_p.add_argument("--format", choices=("markdown", "json"), default="markdown")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint returning exit code 0 (PASS), 1 (FAIL), or 2 (UNKNOWN)."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "arch-check":
        project_dir = Path(args.path).resolve()
        outcome, _ = run_arch_check(
            project_dir=project_dir,
            model_dir=Path(args.model_dir).resolve() if args.model_dir else None,
            likec4_json_path=Path(args.likec4_json).resolve() if args.likec4_json else None,
            package_root=Path(args.package_root).resolve() if args.package_root else None,
        )
        return _emit_report(
            _single_stage_report(outcome, f"Checked architecture subgraph for {project_dir}"),
            args.format,
        )

    if args.command == "lint-tests":
        targets = [Path(p).resolve() for p in args.paths]
        outcome, _ = run_test_lints(targets)
        return _emit_report(
            _single_stage_report(outcome, f"Linted Python test files in {', '.join(args.paths)}"),
            args.format,
        )

    if args.command == "dst":
        outcome, _ = run_dst_check(
            seeds=args.seeds,
            steps=args.steps,
            fault_rate=args.fault_rate,
            targets=args.targets,
        )
        return _emit_report(
            _single_stage_report(outcome, f"Verified DST schedule determinism across {args.seeds} seed(s)"),
            args.format,
        )

    if args.command == "mutate":
        project_dir = Path(args.path).resolve()
        outcome = run_mutmut_check(project_dir=project_dir, min_kill_rate=args.min_kill_rate)
        return _emit_report(
            _single_stage_report(outcome, f"Evaluated mutation testing for {project_dir}"),
            args.format,
        )

    if args.command == "verify":
        project_dir = Path(args.path).resolve()
        report = verify_project(
            project_dir=project_dir,
            model_dir=Path(args.model_dir).resolve() if args.model_dir else None,
            likec4_json_path=Path(args.likec4_json).resolve() if args.likec4_json else None,
            package_root=Path(args.package_root).resolve() if args.package_root else None,
            include_mutmut=not args.skip_mutmut,
            min_kill_rate=args.min_kill_rate,
        )
        return _emit_report(report, args.format)

    parser.error(f"Unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
