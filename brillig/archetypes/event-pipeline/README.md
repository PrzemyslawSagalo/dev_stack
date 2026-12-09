# Archetype: `event-pipeline`

Starter template for deterministic event-driven pipelines using Functional Core / Imperative Shell.

## Module Boundaries

- `pipeline.core`: Pure event reducers, schema validation, and idempotency state transitions (undecorated for `mutmut`).
- `pipeline.shell`: Queue consumers, clock adapters, and storage sinks injected via protocols.
- `pipeline.cli`: Process entrypoint and configuration wiring.

## Verification Profile

See [`oracle.json`](oracle.json) and [`model.c4`](model.c4).
