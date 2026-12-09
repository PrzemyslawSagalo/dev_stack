# Ledger Vertical Slice Example

Minimal runnable vertical slice demonstrating Brillig's end-to-end verification flow:

1. **Stage 0/1 (Architecture):** [`architecture/model.c4`](architecture/model.c4) + [`architecture/likec4.json`](architecture/likec4.json)
2. **Stage 2 (Boundaries + Lints):** `ledger_slice/core.py` is pure and undecorated; `ledger_slice/shell.py` injects DST faults and wraps state mutations.
3. **Stage 3 (Hypothesis + Multi-Seed DST):** [`tests/test_ledger_slice.py`](tests/test_ledger_slice.py) checks value conservation via Hypothesis and replay determinism across 5 DST seeds.
4. **Stage 4 (Mutation Testing):** `pyproject.toml` targets `ledger_slice/core.py` with `mutmut`.

## Running Verification

From `/home/ec2-user/src/dev_stack-214/brillig`:

```bash
.venv/bin/brillig verify examples/ledger_slice \
  --likec4-json examples/ledger_slice/architecture/likec4.json \
  --package-root examples/ledger_slice/ledger_slice
```
