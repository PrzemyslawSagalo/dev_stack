"""Pure LikeC4 JSON parser and architectural subgraph verifier."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from brillig.core.models import ArchCheckResult


def _iter_records(container: Any) -> list[tuple[str | None, Mapping[str, Any]]] | None:
    """Normalize a LikeC4 dict-or-list collection into (optional_key, record) pairs."""
    if isinstance(container, Mapping):
        records: list[tuple[str | None, Mapping[str, Any]]] = []
        for key, value in container.items():
            if not isinstance(key, str) or not isinstance(value, Mapping):
                return None
            records.append((key, value))
        return records
    if isinstance(container, Sequence) and not isinstance(container, (str, bytes, bytearray)):
        records = []
        for item in container:
            if not isinstance(item, Mapping):
                return None
            records.append((None, item))
        return records
    return None


def parse_likec4_allowed_edges(
    likec4_data: Mapping[str, Any],
) -> tuple[frozenset[str], frozenset[tuple[str, str]]] | None:
    """Extract modeled module IDs and allowed (source.model, target.model) edges."""
    if not isinstance(likec4_data, Mapping):
        return None
    if "elements" not in likec4_data or "relations" not in likec4_data:
        return None

    element_records = _iter_records(likec4_data["elements"])
    relation_records = _iter_records(likec4_data["relations"])
    if element_records is None or relation_records is None:
        return None

    module_ids: set[str] = set()
    for fallback_key, element in element_records:
        raw_id = element.get("id", fallback_key)
        kind = element.get("kind")
        if not isinstance(raw_id, str) or not raw_id or not isinstance(kind, str) or not kind:
            return None
        if kind == "module":
            module_ids.add(raw_id)

    allowed_edges: set[tuple[str, str]] = set()
    for _, relation in relation_records:
        source = relation.get("source")
        target = relation.get("target")
        if not isinstance(source, Mapping) or not isinstance(target, Mapping):
            return None
        src_model = source.get("model")
        dst_model = target.get("model")
        if (
            not isinstance(src_model, str)
            or not src_model
            or not isinstance(dst_model, str)
            or not dst_model
        ):
            return None
        allowed_edges.add((src_model, dst_model))

    return frozenset(module_ids), frozenset(allowed_edges)


def verify_arch_subgraph(
    arch_edges: frozenset[tuple[str, str]] | None,
    code_edges: Iterable[tuple[str, str]],
    modeled_modules: frozenset[str],
) -> ArchCheckResult:
    """Verify inter-module code edges form a subgraph of allowed architecture edges."""
    if arch_edges is None or not modeled_modules:
        return ArchCheckResult(
            status="UNKNOWN",
            forbidden_edges=(),
            reason="Architecture edges or modeled modules missing or malformed",
        )

    forbidden: set[tuple[str, str]] = set()
    for src, dst in code_edges:
        if (
            src != dst
            and src in modeled_modules
            and dst in modeled_modules
            and (src, dst) not in arch_edges
        ):
            forbidden.add((src, dst))

    sorted_forbidden = tuple(sorted(forbidden))
    if sorted_forbidden:
        return ArchCheckResult(
            status="FAIL",
            forbidden_edges=sorted_forbidden,
            reason=f"Detected {len(sorted_forbidden)} forbidden inter-module edge(s)",
        )

    return ArchCheckResult(
        status="PASS",
        forbidden_edges=(),
        reason="All inter-module code edges are permitted by architecture model",
    )
