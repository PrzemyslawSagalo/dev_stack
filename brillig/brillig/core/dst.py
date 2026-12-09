"""Pure deterministic simulation testing (DST) fault scheduler."""

from __future__ import annotations

import random
from collections.abc import Sequence

from brillig.core.models import FaultEvent

_FAULT_KINDS: tuple[str, ...] = ("timeout", "error", "drop", "skew", "corrupt")


def generate_fault_schedule(
    seed: int,
    steps: int,
    fault_rate: float,
    targets: Sequence[str] = ("io", "clock", "network"),
) -> tuple[FaultEvent, ...]:
    """Generate a deterministic fault schedule for a given seed and step count."""
    if steps < 0:
        raise ValueError(f"steps must be >= 0, got {steps}")
    if not (0.0 <= fault_rate <= 1.0):
        raise ValueError(f"fault_rate must be between 0.0 and 1.0, got {fault_rate}")
    if not targets:
        raise ValueError("targets must not be empty")

    rng = random.Random(seed)
    target_choices = tuple(targets)
    events: list[FaultEvent] = []

    for step in range(steps):
        if rng.random() < fault_rate:
            fault_kind = rng.choice(_FAULT_KINDS)
            target = rng.choice(target_choices)
            events.append(FaultEvent(step=step, fault_kind=fault_kind, target=target))

    return tuple(events)
