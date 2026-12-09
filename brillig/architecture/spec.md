# Stage 0 Specification — Brillig Verification Engine

## 1. Module Boundaries (DDD + Functional Core / Imperative Shell)

- `brillig.core`: Pure, undecorated Functional Core. Zero filesystem I/O, zero `subprocess`, zero network, zero wall-clock `time.sleep`.
- `brillig.shell`: Dependency-injected Imperative Shell wrapping `likec4`, `import-linter`, `ruff`, `pyright`, `pytest`, `mutmut`, `shellcheck`/`shfmt`, `luacheck`/`stylua`, `bats`, and `nvim` (`PlenaryBustedDirectory`).
- `brillig.cli`: Thin CLI dispatch (`brillig`) parsing arguments and calling `shell` / `core`.
- **Allowed Dependency Edges ($G_{\text{arch}}$):**
  - `brillig.cli -> brillig.shell`
  - `brillig.cli -> brillig.core`
  - `brillig.shell -> brillig.core`
- **Forbidden Dependency Edges:** `brillig.core -> brillig.shell`, `brillig.core -> brillig.cli`, `brillig.shell -> brillig.cli`.

## 2. Algebraic Sum Types

- `VerdictStatus = Literal["PASS", "FAIL", "UNKNOWN"]`
- `StageId = Literal["stage0", "stage1", "stage2", "stage3", "stage4"]`
- `ArchetypeId = Literal["event-pipeline", "rest-api", "cli-tool", "lua-tooling"]`
- Exhaustive pattern matching on `VerdictStatus` MUST use `typing.assert_never`.

## 3. DMN-Style Decision Tables

### Table 1: `aggregate_verdicts(outcomes: Sequence[StageOutcome]) -> VerdictStatus`
| Condition | Result |
| :--- | :--- |
| `outcomes` is empty | `UNKNOWN` |
| Any outcome has `status == "FAIL"` | `FAIL` |
| No `FAIL`, and any required outcome has `status == "UNKNOWN"` | `UNKNOWN` |
| No `FAIL`, all required outcomes have `status == "PASS"` | `PASS` |

### Table 2: `verify_arch_subgraph(arch_edges, code_edges, module_aliases) -> ArchCheckResult`
| Condition | Result |
| :--- | :--- |
| `arch_edges` missing or malformed | `UNKNOWN` |
| Any `(src, dst)` in `code_edges` (where `src != dst` and both map to modeled modules) is not in `arch_edges` | `FAIL` (with sorted forbidden edges) |
| All inter-module edges in `code_edges` are in `arch_edges` | `PASS` |

### Table 3: `evaluate_mutation_verdict(killed, survived, timeout, no_tests, skipped_decorated, min_kill_rate) -> VerdictStatus`
| Condition | Result |
| :--- | :--- |
| Tool unavailable, timed out (`timeout > 0` without completion), or `total_mutants == 0` | `UNKNOWN` |
| `skipped_decorated > 0` (decorator-masked core functions) | `FAIL` |
| `kill_rate < min_kill_rate` (where `kill_rate = killed / (killed + survived + no_tests)`) | `FAIL` |
| `kill_rate >= min_kill_rate` and `skipped_decorated == 0` | `PASS` |

### Table 4: Deterministic Test-Quality AST Lints (`lint_python_test_source(source, path)`)
- `no-test-sleep`: flags `time.sleep(...)`, `asyncio.sleep(...)`, `vim.uv.sleep(...)` calls in Python test AST.
- `no-hardcoded-tmp`: flags string literals starting with `"/tmp/"` or equal to `"/tmp"` in Python test AST.
- `no-linter-in-pytest`: flags `subprocess.*` / `os.system` / `import` invocations of `ruff`, `flake8`, `mypy`, `pyright`, `black`, `isort` inside pytest files.

### Table 5: Multi-Seed DST Scheduler (`generate_fault_schedule(seed, steps, fault_rate)`)
- Pure PRNG (`random.Random(seed)`) generating deterministic `(step_index, fault_kind, target)` events for `steps >= 0` and `0.0 <= fault_rate <= 1.0`.
- Identical `(seed, steps, fault_rate)` MUST produce byte-identical fault schedules across runs.

## 4. Explicit Invariants

1. **Three-Valued Soundness:** Missing tools, timeouts, non-zero harness errors, or 0 collected tests/mutants MUST NEVER produce `PASS`.
2. **Subgraph Monotonicity:** Adding a forbidden edge to `code_edges` can never change `FAIL` to `PASS`.
3. **AST Lint Determinism:** Violations are deterministically sorted by `(line, col, rule_id)`.
4. **Two-Stage Provenance:** Every verification report includes `what`, `why`, `certainty`, and `blind_spots`.
