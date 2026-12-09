---
name: brillig
description: Evidence-based 5-stage verification workflow using LikeC4 boundaries, AST test lints, Hypothesis/DST, and mutmut mutation testing.
---

# Brillig Verification Workflow

Use Brillig to produce three-valued (`PASS`, `FAIL`, `UNKNOWN`) verification verdicts backed by Two-Stage Provenance.

## Core Rules

- Keep domain logic in an undecorated `core` module with zero filesystem, subprocess, or network I/O.
- Inject external tools, clocks, and persistence through the `shell` module.
- Never treat `UNKNOWN` (missing binary, timeout, 0 collected tests/mutants) as `PASS`.
- Never place decorators on `core` functions that `mutmut` v3 mutates.

## Five-Stage Pipeline

1. **Stage 0 (Model):** Define module boundaries in a LikeC4 `.c4` file and validate via `likec4 validate --no-layout`.
2. **Stage 1 (Contracts):** Specify algebraic verdicts, decision tables, and invariants before implementation.
3. **Stage 2 (Static & Subgraph):** Run `ruff`, `pyright`, `brillig lint-tests`, `lint-imports`, and `brillig arch-check`.
4. **Stage 3 (Properties & DST):** Run `pytest`, Hypothesis property tests, and multi-seed `brillig dst`.
5. **Stage 4 (Mutation):** Run `brillig mutate` (`mutmut` v3) against `core` and verify kill rate meets threshold.

## CLI Reference

```bash
brillig arch-check <project_dir> [--likec4-json <file>]
brillig lint-tests <tests_dir>
brillig dst --seeds 5 --steps 50 --fault-rate 0.2
brillig mutate <project_dir> --min-kill-rate 0.6
brillig verify <project_dir> [--format json|markdown]
```

Exit codes: `0` = `PASS`, `1` = `FAIL`, `2` = `UNKNOWN`.
