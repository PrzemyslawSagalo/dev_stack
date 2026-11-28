---
name: sql-data-gen
description: Generates deterministic, constraint-compliant SQL seed scripts, fixtures, or ORM test data from DDL schemas, SQLAlchemy models, or migrations using off-the-shelf libraries.
argument-hint: "<schema-or-model-path> [<row-count-or-target>]"
---

# SQL Data Generator

## Trigger

- Runs when generating deterministic SQL `INSERT` seed scripts, database fixtures, or ORM test datasets from DDL (`CREATE TABLE`), SQLAlchemy/ORM models, or Alembic/migration files.

## Inputs

- `<schema-or-model-path>`: Path to SQL DDL files, ORM models, or migration scripts.
- `<row-count-or-target>` (optional): Target row counts, SQL dialect, or output format (`.sql` seed file, test fixture, or ORM factory).
- Stop and ask the user if `<schema-or-model-path>` or target dialect/output format is missing or ambiguous.

## Workflow

### Phase 1: Schema & Tooling Audit

- **Read Standards:** Read `../../standards/code-quality.md` and project `AGENTS.md` (if present).
- **Audit Ecosystem Tools (Off-The-Shelf Gate):** Inspect installed project dependencies before writing custom generators or parsers, and adopt established libraries:
  - **Schema Introspection:** Use `sqlglot` for multi-dialect SQL DDL AST parsing or `SQLAlchemy` (`MetaData`, `inspect`) / Alembic models for ORM schemas; avoid hand-rolled regex DDL parsers.
  - **Seeded Synthetic Data:** Use `Mimesis` (`seed=...`), `Faker` (`Faker.seed(...)`), or `Polyfactory` (`SQLAlchemyFactory`, model factories) instead of custom random string, email, or date generators.
  - **Disposable Validation Engine:** Use `sqlite3` (Python stdlib `:memory:`) or `DuckDB` (`:memory:`) for fast local checks, or a target-engine transaction wrapped in `ROLLBACK` when dialect-specific enums, `CHECK` expressions, or triggers require native execution.
- **Extract Schema Graph:** Identify tables, columns, data types, length/precision bounds, defaults, `NOT NULL`, `UNIQUE` (single and composite), `CHECK` constraints, `ENUM` values, composite primary keys, and foreign keys.

### Phase 2: Topological Ordering & Deterministic Generation

- **Compute Insertion Order:** Topologically sort tables by foreign-key dependencies (parents before children; junction tables after referenced parents).
- **Handle Cycles & Self-References:** Break self-referential FKs or mutual cycles by inserting initial rows with `NULL` in nullable FK columns followed by deterministic `UPDATE` statements, or by using `DEFERRABLE INITIALLY DEFERRED` constraints where supported.
- **Satisfy Constraints Deterministically:**
  - Pin all PRNG seeds (`Mimesis(..., seed=...)`, `Faker.seed(...)`, `random.Random(...)`) so generated datasets are reproducible across runs.
  - Guarantee uniqueness for `PRIMARY KEY` and `UNIQUE` columns (including composite unique tuples) using deterministic index/sequence derivation rather than unbounded random retries.
  - Respect `CHECK` ranges/predicates, `VARCHAR(n)` / `DECIMAL(p, s)` bounds, `ENUM` members, and explicit column lists in `INSERT INTO <table> (<columns>) VALUES ...`.

### Phase 3: Disposable Database Verification

- **Validate in Isolation:** Execute the schema/migrations and generated `INSERT` script or fixture against an isolated disposable database (`sqlite3` / `duckdb` in-memory) or an explicitly rolled-back test transaction—never against shared or production databases.
- **Verify Integrity:** Enable foreign-key enforcement (`PRAGMA foreign_keys = ON;` in SQLite) and confirm zero `FOREIGN KEY`, `NOT NULL`, `UNIQUE`, or `CHECK` failures along with expected row counts and join consistency.

## Constraints

- **Off-The-Shelf First:** Prefer `sqlglot`, `SQLAlchemy`, `Mimesis`, `Faker`, and `Polyfactory` over custom DDL parsers or data generators.
- **Deterministic & Non-Destructive:** Pin PRNG seeds, omit destructive `DROP`/`TRUNCATE` statements unless explicitly requested for isolated fixtures, and never read or emit real credentials, PII, or production data dumps.
- **Dialect Fidelity:** Match the target SQL dialect (`PostgreSQL`, `MySQL`, `SQLite`, `DuckDB`) for identifier quoting, boolean/timestamp literals, and generated identity columns.
