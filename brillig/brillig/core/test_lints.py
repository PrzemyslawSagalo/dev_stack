"""Pure AST test-quality linter for Python test files."""

from __future__ import annotations

import ast

from brillig.core.models import LintViolation

_LINTER_TOOLS = frozenset({"ruff", "flake8", "mypy", "pyright", "black", "isort"})
_SUBPROCESS_CALLS = frozenset(
    {"run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"}
)
_OS_SHELL_CALLS = frozenset({"system", "popen"})
_SLEEP_ROOTS = frozenset({"time", "asyncio"})


def _dotted_name(node: ast.AST) -> str | None:
    """Return dotted attribute chain for Name/Attribute nodes, or None."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _dotted_name(node.value)
        if parent is not None:
            return f"{parent}.{node.attr}"
    return None


def _command_tokens(arg: ast.AST) -> list[str]:
    """Extract literal command tokens from a subprocess/os call argument."""
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return arg.value.split()
    if isinstance(arg, (ast.List, ast.Tuple)):
        tokens: list[str] = []
        for item in arg.elts:
            if isinstance(item, ast.Constant) and isinstance(item.value, str):
                tokens.append(item.value)
        return tokens
    return []


def _extract_linter_from_tokens(tokens: list[str]) -> str | None:
    """Detect whether command tokens invoke a forbidden linter tool."""
    if not tokens:
        return None
    first_base = tokens[0].rsplit("/", 1)[-1]
    if first_base in _LINTER_TOOLS:
        return first_base
    for idx, token in enumerate(tokens[:-1]):
        if token == "-m" and tokens[idx + 1] in _LINTER_TOOLS:
            return tokens[idx + 1]
    return None


class _TestLintVisitor(ast.NodeVisitor):
    """AST visitor collecting deterministic test-quality violations."""

    def __init__(self, file_path: str) -> None:
        self.file_path = file_path
        self.violations: list[LintViolation] = []
        self._sleep_module_aliases: dict[str, str] = {}
        self._sleep_func_aliases: set[str] = set()
        self._subprocess_aliases: set[str] = {"subprocess"}
        self._subprocess_func_aliases: set[str] = set()
        self._os_aliases: set[str] = {"os"}
        self._os_func_aliases: set[str] = set()

    def _add(self, node: ast.AST, rule_id: str, message: str) -> None:
        self.violations.append(
            LintViolation(
                file=self.file_path,
                line=getattr(node, "lineno", 1),
                col=getattr(node, "col_offset", 0),
                rule_id=rule_id,
                message=message,
            )
        )

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            top = alias.name.split(".")[0]
            local_name = alias.asname or top
            if top in _LINTER_TOOLS:
                self._add(
                    node,
                    "no-linter-in-pytest",
                    f"Direct import of linter '{alias.name}' in test file",
                )
            if alias.name in _SLEEP_ROOTS:
                self._sleep_module_aliases[local_name] = alias.name
            elif alias.name == "subprocess":
                self._subprocess_aliases.add(local_name)
            elif alias.name == "os":
                self._os_aliases.add(local_name)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.module:
            top = node.module.split(".")[0]
            if top in _LINTER_TOOLS:
                self._add(
                    node,
                    "no-linter-in-pytest",
                    f"Import from linter '{node.module}' in test file",
                )
            if node.module in _SLEEP_ROOTS:
                for alias in node.names:
                    if alias.name == "sleep":
                        self._sleep_func_aliases.add(alias.asname or alias.name)
            elif node.module == "subprocess":
                for alias in node.names:
                    if alias.name in _SUBPROCESS_CALLS:
                        self._subprocess_func_aliases.add(alias.asname or alias.name)
            elif node.module == "os":
                for alias in node.names:
                    if alias.name in _OS_SHELL_CALLS:
                        self._os_func_aliases.add(alias.asname or alias.name)
        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and (
            node.value == "/tmp" or node.value.startswith("/tmp/")
        ):
            self._add(
                node,
                "no-hardcoded-tmp",
                f"Hardcoded temporary path '{node.value}'; use pytest tmp_path",
            )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        dotted = _dotted_name(node.func)
        if dotted is not None:
            if self._is_sleep_call(dotted):
                self._add(
                    node,
                    "no-test-sleep",
                    f"Blocking sleep call '{dotted}' is forbidden in tests",
                )
            if self._is_subprocess_or_os_call(dotted):
                self._check_linter_command(node)
        self.generic_visit(node)

    def _is_sleep_call(self, dotted: str) -> bool:
        if dotted in {"time.sleep", "asyncio.sleep", "vim.uv.sleep"}:
            return True
        if dotted in self._sleep_func_aliases:
            return True
        if "." in dotted:
            root, attr = dotted.split(".", 1)
            if root in self._sleep_module_aliases and attr == "sleep":
                return True
        return False

    def _is_subprocess_or_os_call(self, dotted: str) -> bool:
        if dotted in self._subprocess_func_aliases or dotted in self._os_func_aliases:
            return True
        if "." in dotted:
            root, attr = dotted.split(".", 1)
            if root in self._subprocess_aliases and attr in _SUBPROCESS_CALLS:
                return True
            if root in self._os_aliases and attr in _OS_SHELL_CALLS:
                return True
        return False

    def _check_linter_command(self, node: ast.Call) -> None:
        candidate_args: list[ast.AST] = []
        if node.args:
            candidate_args.append(node.args[0])
        for kw in node.keywords:
            if kw.arg in {"args", "cmd"}:
                candidate_args.append(kw.value)

        for arg in candidate_args:
            tokens = _command_tokens(arg)
            linter = _extract_linter_from_tokens(tokens)
            if linter is not None:
                self._add(
                    node,
                    "no-linter-in-pytest",
                    f"Subprocess invocation of linter '{linter}' in test file",
                )
                return


def lint_python_test_source(source: str, file_path: str) -> tuple[LintViolation, ...]:
    """Lint Python test source code for determinism and isolation violations."""
    try:
        tree = ast.parse(source, filename=file_path)
    except SyntaxError as exc:
        line = exc.lineno if exc.lineno is not None else 1
        col = (exc.offset - 1) if exc.offset is not None and exc.offset > 0 else 0
        return (
            LintViolation(
                file=file_path,
                line=line,
                col=col,
                rule_id="syntax-error",
                message=exc.msg,
            ),
        )

    visitor = _TestLintVisitor(file_path=file_path)
    visitor.visit(tree)
    visitor.violations.sort(key=lambda item: (item.line, item.col, item.rule_id))
    return tuple(visitor.violations)
