"""Pure three-valued verdict aggregation, mutation scoring, and provenance."""

from __future__ import annotations

from collections.abc import Sequence
from typing import assert_never

from brillig.core.models import ProvenanceSummary, StageOutcome, VerdictStatus


def aggregate_verdicts(outcomes: Sequence[StageOutcome]) -> VerdictStatus:
    """Aggregate stage outcomes using three-valued soundness semantics."""
    if not outcomes:
        return "UNKNOWN"

    has_required_unknown = False

    for outcome in outcomes:
        match outcome.status:
            case "FAIL":
                return "FAIL"
            case "UNKNOWN":
                if outcome.required:
                    has_required_unknown = True
            case "PASS":
                pass
            case other:
                assert_never(other)

    if has_required_unknown:
        return "UNKNOWN"
    return "PASS"


def evaluate_mutation_verdict(
    killed: int,
    survived: int,
    timeout: int,
    no_tests: int,
    skipped_decorated: int,
    min_kill_rate: float = 0.6,
) -> VerdictStatus:
    """Evaluate Stage 4 mutation testing results against DMN thresholds."""
    if (
        killed < 0
        or survived < 0
        or timeout < 0
        or no_tests < 0
        or skipped_decorated < 0
        or min_kill_rate < 0.0
        or min_kill_rate > 1.0
    ):
        return "UNKNOWN"

    if timeout > 0:
        return "UNKNOWN"

    total_mutants = killed + survived + timeout + no_tests + skipped_decorated
    if total_mutants == 0:
        return "UNKNOWN"

    if skipped_decorated > 0:
        return "FAIL"

    denominator = killed + survived + no_tests
    if denominator == 0:
        return "UNKNOWN"

    kill_rate = killed / denominator
    if kill_rate < min_kill_rate:
        return "FAIL"
    return "PASS"


def build_provenance(
    what: str,
    why: str,
    certainty: str,
    blind_spots: Sequence[str],
) -> ProvenanceSummary:
    """Construct an immutable Two-Stage Provenance summary."""
    return ProvenanceSummary(
        what=what,
        why=why,
        certainty=certainty,
        blind_spots=tuple(blind_spots),
    )
