"""Dependency-injected LikeC4 CLI adapter and shared subprocess runner."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from brillig.core.models import StageOutcome


@dataclass(frozen=True)
class CommandOutput:
    """Normalized subprocess result separating execution errors from tool verdicts."""

    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False
    missing_binary: bool = False


CommandRunner = Callable[[Sequence[str], Path, float], CommandOutput]
BinaryLookup = Callable[[str], str | None]


def default_command_runner(cmd: Sequence[str], cwd: Path, timeout: float) -> CommandOutput:
    """Execute a command via subprocess without raising on missing binary or timeout."""
    try:
        completed = subprocess.run(
            list(cmd),
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return CommandOutput(
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )
    except FileNotFoundError as exc:
        return CommandOutput(
            returncode=127,
            stdout="",
            stderr=str(exc),
            missing_binary=True,
        )
    except subprocess.TimeoutExpired as exc:
        return CommandOutput(
            returncode=124,
            stdout=exc.stdout if isinstance(exc.stdout, str) else "",
            stderr=exc.stderr if isinstance(exc.stderr, str) else f"Command timed out after {timeout}s",
            timed_out=True,
        )


def resolve_binary(
    candidates: Sequence[Sequence[str]],
    which: BinaryLookup = shutil.which,
) -> list[str] | None:
    """Return the first available command prefix from candidate invocations."""
    for candidate in candidates:
        if candidate and which(candidate[0]) is not None:
            return list(candidate)
    return None


def _likec4_command(which: BinaryLookup) -> list[str] | None:
    return resolve_binary(
        (
            ("likec4",),
            ("npx", "--no-install", "likec4"),
        ),
        which=which,
    )


def validate_likec4(
    model_dir: Path,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 30.0,
) -> StageOutcome:
    """Run `likec4 validate --no-layout` and return a three-valued StageOutcome."""
    cmd_prefix = _likec4_command(which)
    if cmd_prefix is None:
        return StageOutcome(
            stage="stage0",
            name="likec4-validate",
            status="UNKNOWN",
            required=True,
            details="Neither 'likec4' nor 'npx' binary is available",
        )

    result = runner([*cmd_prefix, "validate", "--no-layout", str(model_dir)], model_dir, timeout)
    if result.missing_binary or result.timed_out:
        reason = "timed out" if result.timed_out else "binary missing"
        return StageOutcome(
            stage="stage0",
            name="likec4-validate",
            status="UNKNOWN",
            required=True,
            details=f"likec4 validate {reason}: {result.stderr.strip()}",
        )

    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or f"exit code {result.returncode}"
        return StageOutcome(
            stage="stage0",
            name="likec4-validate",
            status="FAIL",
            required=True,
            details=detail,
        )

    return StageOutcome(
        stage="stage0",
        name="likec4-validate",
        status="PASS",
        required=True,
        details=f"Validated LikeC4 model in {model_dir}",
    )


def export_likec4_json(
    model_dir: Path,
    output_path: Path | None = None,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 30.0,
) -> tuple[dict[str, Any] | None, str]:
    """Run `likec4 export json --skip-layout` and parse the exported JSON model."""
    cmd_prefix = _likec4_command(which)
    if cmd_prefix is None:
        return None, "Neither 'likec4' nor 'npx' binary is available"

    if output_path is not None:
        return _run_likec4_export(cmd_prefix, model_dir, output_path, runner, timeout)

    with tempfile.TemporaryDirectory() as tmpdir:
        temp_output = Path(tmpdir) / "likec4.json"
        return _run_likec4_export(cmd_prefix, model_dir, temp_output, runner, timeout)


def _run_likec4_export(
    cmd_prefix: Sequence[str],
    model_dir: Path,
    output_path: Path,
    runner: CommandRunner,
    timeout: float,
) -> tuple[dict[str, Any] | None, str]:
    cmd = [*cmd_prefix, "export", "json", "--skip-layout", "-o", str(output_path), str(model_dir)]
    result = runner(cmd, model_dir, timeout)
    if result.missing_binary:
        return None, f"likec4 binary missing: {result.stderr.strip()}"
    if result.timed_out:
        return None, f"likec4 export timed out after {timeout}s"
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or f"exit code {result.returncode}"
        return None, f"likec4 export failed: {detail}"

    raw_text = ""
    if output_path.is_file():
        raw_text = output_path.read_text(encoding="utf-8")
    elif result.stdout.strip():
        raw_text = result.stdout

    if not raw_text.strip():
        return None, "likec4 export produced empty output"

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return None, f"likec4 export produced invalid JSON: {exc}"

    if not isinstance(parsed, dict):
        return None, "likec4 export JSON root must be an object"
    return parsed, "ok"
