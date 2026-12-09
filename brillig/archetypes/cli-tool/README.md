# Archetype: `cli-tool`

Starter template for standalone CLI utilities with thin argument parsing and a testable core.

## Module Boundaries

- `tool.cli`: `argparse` dispatch and exit-code mapping.
- `tool.shell`: Filesystem, subprocess, and terminal formatting adapters.
- `tool.core`: Pure transformations, validators, and planners.

## Verification Profile

See [`oracle.json`](oracle.json) and [`model.c4`](model.c4).
