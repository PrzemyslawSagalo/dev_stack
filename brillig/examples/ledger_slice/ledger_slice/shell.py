"""Imperative shell for ledger transfers with deterministic fault injection."""

from __future__ import annotations

from collections.abc import Sequence

from brillig.core.models import FaultEvent

from ledger_slice.core import LedgerState, TransferResult, apply_transfer


class InMemoryLedgerRepository:
    """Stateful repository simulating persistence and DST fault injection."""

    def __init__(self, initial_balances: dict[str, int]) -> None:
        self._state = LedgerState(balances=dict(initial_balances))

    @property
    def state(self) -> LedgerState:
        return self._state

    def execute_transfer(
        self,
        source_id: str,
        target_id: str,
        amount: int,
        fault: FaultEvent | None = None,
    ) -> TransferResult:
        """Execute a transfer; injected io/network faults abort cleanly without partial writes."""
        if fault is not None and fault.target in {"io", "network"}:
            return TransferResult(
                status="REJECTED",
                state=self._state,
                reason=f"Aborted due to injected {fault.target} {fault.fault_kind} at step {fault.step}",
            )

        result = apply_transfer(self._state, source_id, target_id, amount)
        if result.status == "APPLIED":
            self._state = result.state
        return result


def run_transfer_simulation(
    initial_balances: dict[str, int],
    transfers: Sequence[tuple[str, str, int]],
    fault_schedule: Sequence[FaultEvent],
) -> LedgerState:
    """Replay transfers across steps while injecting matching DST faults."""
    repo = InMemoryLedgerRepository(initial_balances)
    faults_by_step = {event.step: event for event in fault_schedule}
    for step, (src, dst, amount) in enumerate(transfers):
        repo.execute_transfer(src, dst, amount, fault=faults_by_step.get(step))
    return repo.state
