"""Unit, Hypothesis property, and multi-seed DST tests for ledger_slice."""

from __future__ import annotations

import pytest
from assertpy import assert_that
from brillig.core.dst import generate_fault_schedule
from hypothesis import given
from hypothesis import strategies as st

from ledger_slice.core import LedgerState, apply_transfer
from ledger_slice.shell import run_transfer_simulation


def given_funded_accounts_when_valid_transfer_applied_then_balances_update_atomically() -> None:
    initial = LedgerState(balances={"alice": 100, "bob": 50})

    result = apply_transfer(initial, "alice", "bob", 40)

    assert_that(result.status).is_equal_to("APPLIED")
    assert_that(result.state.balances).is_equal_to({"alice": 60, "bob": 90})
    assert_that(result.state.total_balance()).is_equal_to(150)


def given_insufficient_funds_when_transfer_applied_then_state_is_unchanged() -> None:
    initial = LedgerState(balances={"alice": 20, "bob": 50})

    result = apply_transfer(initial, "alice", "bob", 25)

    assert_that(result.status).is_equal_to("REJECTED")
    assert_that(result.state).is_equal_to(initial)


@pytest.mark.parametrize(
    ("src", "dst", "amount"),
    [
        ("alice", "bob", 0),
        ("alice", "bob", -10),
        ("alice", "alice", 10),
        ("unknown", "bob", 10),
        ("alice", "unknown", 10),
    ],
)
def given_invalid_transfer_inputs_when_applied_then_transfer_is_rejected(
    src: str,
    dst: str,
    amount: int,
) -> None:
    initial = LedgerState(balances={"alice": 100, "bob": 50})

    result = apply_transfer(initial, src, dst, amount)

    assert_that(result.status).is_equal_to("REJECTED")
    assert_that(result.state.balances).is_equal_to({"alice": 100, "bob": 50})


@given(
    alice_bal=st.integers(min_value=0, max_value=10_000),
    bob_bal=st.integers(min_value=0, max_value=10_000),
    amount=st.integers(min_value=-100, max_value=10_000),
)
def given_arbitrary_balances_when_transfer_applied_then_total_value_is_conserved(
    alice_bal: int,
    bob_bal: int,
    amount: int,
) -> None:
    initial = LedgerState(balances={"alice": alice_bal, "bob": bob_bal})

    result = apply_transfer(initial, "alice", "bob", amount)

    assert_that(result.state.total_balance()).is_equal_to(initial.total_balance())
    assert_that(all(v >= 0 for v in result.state.balances.values())).is_true()


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
def given_multi_seed_dst_faults_when_transfers_replayed_then_invariants_and_determinism_hold(
    seed: int,
) -> None:
    initial = {"alice": 500, "bob": 500, "carol": 500}
    transfers = [
        ("alice", "bob", 50),
        ("bob", "carol", 30),
        ("carol", "alice", 20),
        ("alice", "carol", 100),
    ] * 5
    schedule_a = generate_fault_schedule(seed=seed, steps=len(transfers), fault_rate=0.3)
    schedule_b = generate_fault_schedule(seed=seed, steps=len(transfers), fault_rate=0.3)

    final_a = run_transfer_simulation(initial, transfers, schedule_a)
    final_b = run_transfer_simulation(initial, transfers, schedule_b)

    assert_that(final_a).is_equal_to(final_b)
    assert_that(final_a.total_balance()).is_equal_to(1500)
    assert_that(all(v >= 0 for v in final_a.balances.values())).is_true()
