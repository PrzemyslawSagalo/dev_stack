"""Pure, undecorated ledger transfer logic."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

TransferStatus = Literal["APPLIED", "REJECTED"]


@dataclass(frozen=True)
class LedgerState:
    """Immutable map of account IDs to non-negative integer balances (in cents)."""

    balances: dict[str, int]

    def total_balance(self) -> int:
        return sum(self.balances.values())


@dataclass(frozen=True)
class TransferResult:
    """Result of evaluating a pure transfer against a LedgerState."""

    status: TransferStatus
    state: LedgerState
    reason: str


def apply_transfer(
    state: LedgerState,
    source_id: str,
    target_id: str,
    amount: int,
) -> TransferResult:
    """Apply an atomic balance transfer while preserving non-negativity and total sum."""
    if amount <= 0:
        return TransferResult(status="REJECTED", state=state, reason="Amount must be positive")
    if source_id == target_id:
        return TransferResult(status="REJECTED", state=state, reason="Self-transfer is forbidden")
    if source_id not in state.balances or target_id not in state.balances:
        return TransferResult(status="REJECTED", state=state, reason="Unknown account")

    source_balance = state.balances[source_id]
    if source_balance < amount:
        return TransferResult(status="REJECTED", state=state, reason="Insufficient funds")

    updated = dict(state.balances)
    updated[source_id] = source_balance - amount
    updated[target_id] = updated[target_id] + amount
    return TransferResult(
        status="APPLIED",
        state=LedgerState(balances=updated),
        reason="Transfer applied",
    )
