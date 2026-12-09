"""Algebraic sum types and immutable domain models for Brillig."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

VerdictStatus = Literal["PASS", "FAIL", "UNKNOWN"]
StageId = Literal["stage0", "stage1", "stage2", "stage3", "stage4"]
ArchetypeId = Literal["event-pipeline", "rest-api", "cli-tool", "lua-tooling"]


@dataclass(frozen=True)
class StageOutcome:
    """Outcome of a single verification stage or sub-check."""

    stage: StageId
    name: str = ""
    status: VerdictStatus = "UNKNOWN"
    required: bool = True
    details: str = ""


@dataclass(frozen=True)
class ProvenanceSummary:
    """Two-stage provenance explaining evidence and blind spots."""

    what: str
    why: str
    certainty: str
    blind_spots: tuple[str, ...]


@dataclass(frozen=True)
class LintViolation:
    """Deterministic AST test-quality lint violation."""

    file: str
    line: int
    col: int
    rule_id: str
    message: str


@dataclass(frozen=True)
class ArchCheckResult:
    """Result of verifying code dependency edges against LikeC4 architecture."""

    status: VerdictStatus
    forbidden_edges: tuple[tuple[str, str], ...]
    reason: str = ""


@dataclass(frozen=True)
class FaultEvent:
    """Deterministic fault injection event produced by the DST scheduler."""

    step: int
    fault_kind: str
    target: str

    @property
    def step_index(self) -> int:
        """Alias for `step` matching spec terminology."""
        return self.step


@dataclass(frozen=True)
class VerificationReport:
    """Top-level three-valued verification report with provenance."""

    overall: VerdictStatus
    stages: tuple[StageOutcome, ...]
    provenance: ProvenanceSummary
