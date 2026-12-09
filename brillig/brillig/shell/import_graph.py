"""AST Python import-graph extractor and import-linter runner."""

from __future__ import annotations

import ast
import shutil
import sys
from pathlib import Path

from brillig.core.models import StageOutcome
from brillig.shell.likec4_adapter import (
    BinaryLookup,
    CommandRunner,
    default_command_runner,
    resolve_binary,
)

_IGNORED_DIRS = frozenset({".venv", "venv", "mutants", "__pycache__", ".git", ".pytest_cache"})


def resolve_module_alias(module_name: str, modeled_modules: frozenset[str]) -> str | None:
    """Map a concrete Python module path to its most specific modeled module prefix."""
    best_match: str | None = None
    for candidate in modeled_modules:
        if (module_name == candidate or module_name.startswith(f"{candidate}.")) and (
            best_match is None or len(candidate) > len(best_match)
        ):
            best_match = candidate
    return best_match


def _file_to_module_name(py_file: Path, import_root: Path) -> tuple[str, str]:
    """Return (dotted_module_name, package_name) for a Python source file."""
    rel_parts = py_file.relative_to(import_root).with_suffix("").parts
    if rel_parts[-1] == "__init__":
        pkg_parts = rel_parts[:-1]
        mod_name = ".".join(pkg_parts)
        return mod_name, mod_name
    mod_name = ".".join(rel_parts)
    pkg_name = ".".join(rel_parts[:-1])
    return mod_name, pkg_name


def _resolve_relative_base(package_name: str, level: int, module: str | None) -> str:
    """Resolve relative import base module name from package context."""
    parts = package_name.split(".") if package_name else []
    up = level - 1
    if up > len(parts):
        return module or ""
    anchor = parts[: len(parts) - up] if up > 0 else parts
    if module:
        return ".".join([*anchor, module]) if anchor else module
    return ".".join(anchor)


def scan_python_imports(
    package_root: Path,
    modeled_modules: frozenset[str],
) -> frozenset[tuple[str, str]]:
    """Scan Python files under package_root and extract modeled inter-module edges."""
    if not package_root.is_dir() or not modeled_modules:
        return frozenset()

    import_root = package_root.parent if (package_root / "__init__.py").is_file() else package_root
    edges: set[tuple[str, str]] = set()

    for py_file in sorted(package_root.rglob("*.py")):
        if any(part in _IGNORED_DIRS for part in py_file.parts):
            continue
        src_mod_name, pkg_name = _file_to_module_name(py_file, import_root)
        src_alias = resolve_module_alias(src_mod_name, modeled_modules)
        if src_alias is None:
            continue

        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        except SyntaxError:
            continue

        for node in ast.walk(tree):
            targets: list[str] = []
            if isinstance(node, ast.Import):
                targets.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = (
                    _resolve_relative_base(pkg_name, node.level, node.module)
                    if node.level > 0
                    else (node.module or "")
                )
                if base:
                    targets.append(base)
                for alias in node.names:
                    if alias.name != "*":
                        targets.append(f"{base}.{alias.name}" if base else alias.name)

            for target in targets:
                dst_alias = resolve_module_alias(target, modeled_modules)
                if dst_alias is not None:
                    edges.add((src_alias, dst_alias))

    return frozenset(edges)


def run_import_linter(
    project_dir: Path,
    runner: CommandRunner = default_command_runner,
    which: BinaryLookup = shutil.which,
    timeout: float = 30.0,
) -> StageOutcome:
    """Run `lint-imports` in project_dir and map result to a three-valued StageOutcome."""
    local_bin = Path(sys.executable).parent / "lint-imports"
    cmd_prefix = (
        [str(local_bin)]
        if local_bin.is_file()
        else resolve_binary((("lint-imports",),), which=which)
    )
    if cmd_prefix is None:
        return StageOutcome(
            stage="stage2",
            name="import-linter",
            status="UNKNOWN",
            required=True,
            details="'lint-imports' binary is not available",
        )

    result = runner(cmd_prefix, project_dir, timeout)
    if result.missing_binary or result.timed_out:
        reason = "timed out" if result.timed_out else "binary missing"
        return StageOutcome(
            stage="stage2",
            name="import-linter",
            status="UNKNOWN",
            required=True,
            details=f"lint-imports {reason}: {result.stderr.strip()}",
        )

    if result.returncode != 0:
        detail = (result.stdout or result.stderr).strip() or f"exit code {result.returncode}"
        return StageOutcome(
            stage="stage2",
            name="import-linter",
            status="FAIL",
            required=True,
            details=detail,
        )

    return StageOutcome(
        stage="stage2",
        name="import-linter",
        status="PASS",
        required=True,
        details="All import-linter contracts kept",
    )
