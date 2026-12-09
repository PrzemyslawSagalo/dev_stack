# Archetype: `rest-api`

Starter template for HTTP/REST services separating HTTP transport from pure domain policies.

## Module Boundaries

- `service.api`: HTTP routes, request/response serialization, and dependency wiring.
- `service.shell`: Database repositories and external HTTP clients.
- `service.core`: Pure domain invariants, authorization decisions, and state transitions.

## Verification Profile

See [`oracle.json`](oracle.json) and [`model.c4`](model.c4).
