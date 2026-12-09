# Brillig Verification Framework

Brillig is a standalone, evidence-based 5-stage software verification engine built on **Functional Core / Imperative Shell** boundaries, **three-valued verdicts** (`PASS`, `FAIL`, `UNKNOWN`), and **Two-Stage Provenance**.

## Architecture

- [`architecture/model.c4`](architecture/model.c4) — LikeC4 module boundary model (`cli -> shell`, `cli -> core`, `shell -> core`)
- [`architecture/spec.md`](architecture/spec.md) — DMN decision tables, algebraic sum types, and explicit soundness invariants
- `brillig/core/` — Pure, undecorated Functional Core (`models.py`, `verdicts.py`, `arch_graph.py`, `test_lints.py`, `dst.py`)
- `brillig/shell/` — Dependency-injected Imperative Shell (`likec4_adapter.py`, `import_graph.py`, `gate_runner.py`, `reporter.py`)
- `brillig/cli.py` — Thin `argparse` CLI (`brillig`)

## Installation

```bash
cd brillig
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
```

## CLI Subcommands

| Command | Purpose |
| :--- | :--- |
| `brillig arch-check [PATH]` | Verify code imports are a subgraph of the LikeC4 model |
| `brillig lint-tests [PATH...]` | Run deterministic AST lints (`no-test-sleep`, `no-hardcoded-tmp`, `no-linter-in-pytest`) |
| `brillig dst` | Verify deterministic multi-seed fault-injection schedule generation |
| `brillig mutate [PATH]` | Run `mutmut` v3 and score kill rate against threshold |
| `brillig verify [PATH]` | Run all available stages and emit JSON or Markdown report with provenance |

Exit codes follow three-valued soundness: `0` = `PASS`, `1` = `FAIL`, `2` = `UNKNOWN`.

## Archetypes & Vertical Slice

- [`archetypes/`](archetypes/) — Starter templates for `event-pipeline`, `rest-api`, `cli-tool`, and `lua-tooling`
- [`examples/ledger_slice/`](examples/ledger_slice/) — Runnable LikeC4 + core/shell + Hypothesis + multi-seed DST + `mutmut` vertical slice
- [`skills/brillig/SKILL.md`](skills/brillig/SKILL.md) — Agent workflow skill

## Extracting as a Standalone Repository

Brillig has zero coupling to the parent repository and can be split cleanly into its own repository via `git subtree`:

```bash
git subtree split --prefix=brillig -b brillig-standalone
```
