"""Code-blind adversary differential oracle and Hypothesis property test suite.

Derived strictly from Stage-0 artifacts (`architecture/spec.md` and
`architecture/model.c4`).
"""

from __future__ import annotations

from collections.abc import Sequence

import pytest
from assertpy import assert_that
from hypothesis import assume, given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, precondition, rule

from brillig.core.arch_graph import parse_likec4_allowed_edges, verify_arch_subgraph
from brillig.core.dst import generate_fault_schedule
from brillig.core.models import (
    ArchCheckResult,
    FaultEvent,
    LintViolation,
    ProvenanceSummary,
    StageId,
    StageOutcome,
    VerdictStatus,
)
from brillig.core.test_lints import lint_python_test_source
from brillig.core.verdicts import (
    aggregate_verdicts,
    build_provenance,
    evaluate_mutation_verdict,
)

STAGES: tuple[StageId, ...] = ("stage0", "stage1", "stage2", "stage3", "stage4")
STATUSES: tuple[VerdictStatus, ...] = ("PASS", "FAIL", "UNKNOWN")
MODELED_MODULES: frozenset[str] = frozenset({"brillig.cli", "brillig.shell", "brillig.core"})
CANONICAL_ARCH_EDGES: frozenset[tuple[str, str]] = frozenset(
    {
        ("brillig.cli", "brillig.shell"),
        ("brillig.cli", "brillig.core"),
        ("brillig.shell", "brillig.core"),
    }
)


def _oracle_aggregate_verdicts(outcomes: Sequence[tuple[VerdictStatus, bool]]) -> VerdictStatus:
    """Independent reference oracle for DMN Table 1."""
    if not outcomes:
        return "UNKNOWN"
    if any(status == "FAIL" for status, _ in outcomes):
        return "FAIL"
    if any(status == "UNKNOWN" and required for status, required in outcomes):
        return "UNKNOWN"
    return "PASS"


def _oracle_evaluate_mutation_verdict(
    killed: int,
    survived: int,
    timeout: int,
    no_tests: int,
    skipped_decorated: int,
    min_kill_rate: float,
) -> VerdictStatus:
    """Independent reference oracle for DMN Table 3."""
    total_mutants = killed + survived + timeout + no_tests + skipped_decorated
    if timeout > 0 or total_mutants == 0:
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


def _oracle_verify_arch_subgraph(
    arch_edges: set[tuple[str, str]] | frozenset[tuple[str, str]] | None,
    code_edges: set[tuple[str, str]] | frozenset[tuple[str, str]],
    modeled_modules: set[str] | frozenset[str],
) -> tuple[VerdictStatus, list[tuple[str, str]]]:
    """Independent reference oracle for DMN Table 2."""
    if arch_edges is None:
        return "UNKNOWN", []
    forbidden = sorted(
        (src, dst)
        for src, dst in code_edges
        if src != dst and src in modeled_modules and dst in modeled_modules and (src, dst) not in arch_edges
    )
    if forbidden:
        return "FAIL", forbidden
    return "PASS", []


@st.composite
def _stage_outcome_tuples(draw: st.DrawFn) -> tuple[StageId, VerdictStatus, bool]:
    stage = draw(st.sampled_from(STAGES))
    status = draw(st.sampled_from(STATUSES))
    required = draw(st.booleans())
    return stage, status, required


@given(outcome_specs=st.lists(_stage_outcome_tuples(), min_size=0, max_size=20))
def test_given_arbitrary_stage_outcomes_when_aggregating_verdicts_then_matches_dmn_oracle(
    outcome_specs: list[tuple[StageId, VerdictStatus, bool]],
) -> None:
    outcomes = [
        StageOutcome(stage=stage, status=status, required=required)
        for stage, status, required in outcome_specs
    ]
    expected = _oracle_aggregate_verdicts([(status, required) for _, status, required in outcome_specs])

    actual = aggregate_verdicts(outcomes)

    assert_that(actual).is_equal_to(expected)


def test_given_empty_outcomes_when_aggregating_verdicts_then_returns_unknown_not_pass() -> None:
    actual = aggregate_verdicts([])

    assert_that(actual).is_equal_to("UNKNOWN")
    assert_that(actual).is_not_equal_to("PASS")


@given(
    prefix=st.lists(_stage_outcome_tuples(), min_size=0, max_size=5),
    suffix=st.lists(_stage_outcome_tuples(), min_size=0, max_size=5),
    stage=st.sampled_from(STAGES),
)
def test_given_required_unknown_without_fail_when_aggregating_then_never_returns_pass(
    prefix: list[tuple[StageId, VerdictStatus, bool]],
    suffix: list[tuple[StageId, VerdictStatus, bool]],
    stage: StageId,
) -> None:
    filtered: list[tuple[StageId, VerdictStatus, bool]] = [
        (s, st_val, req) for s, st_val, req in prefix + suffix if st_val != "FAIL"
    ]
    outcomes = [StageOutcome(stage=s, status=st_val, required=req) for s, st_val, req in filtered]
    outcomes.append(StageOutcome(stage=stage, status="UNKNOWN", required=True))

    actual = aggregate_verdicts(outcomes)

    assert_that(actual).is_equal_to("UNKNOWN")
    assert_that(actual).is_not_equal_to("PASS")


@given(
    outcome_specs=st.lists(_stage_outcome_tuples(), min_size=0, max_size=12),
    data=st.data(),
)
def test_given_permuted_outcomes_when_aggregating_verdicts_then_order_invariant(
    outcome_specs: list[tuple[StageId, VerdictStatus, bool]],
    data: st.DataObject,
) -> None:
    permuted = data.draw(st.permutations(outcome_specs))
    original = [StageOutcome(stage=s, status=st_val, required=req) for s, st_val, req in outcome_specs]
    shuffled = [StageOutcome(stage=s, status=st_val, required=req) for s, st_val, req in permuted]

    assert_that(aggregate_verdicts(shuffled)).is_equal_to(aggregate_verdicts(original))


@given(
    killed=st.integers(min_value=0, max_value=500),
    survived=st.integers(min_value=0, max_value=500),
    timeout=st.integers(min_value=0, max_value=100),
    no_tests=st.integers(min_value=0, max_value=100),
    skipped_decorated=st.integers(min_value=0, max_value=50),
    min_kill_rate=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
)
def test_given_mutation_counts_when_evaluating_verdict_then_matches_dmn_oracle(
    killed: int,
    survived: int,
    timeout: int,
    no_tests: int,
    skipped_decorated: int,
    min_kill_rate: float,
) -> None:
    expected = _oracle_evaluate_mutation_verdict(
        killed=killed,
        survived=survived,
        timeout=timeout,
        no_tests=no_tests,
        skipped_decorated=skipped_decorated,
        min_kill_rate=min_kill_rate,
    )

    actual = evaluate_mutation_verdict(
        killed=killed,
        survived=survived,
        timeout=timeout,
        no_tests=no_tests,
        skipped_decorated=skipped_decorated,
        min_kill_rate=min_kill_rate,
    )

    assert_that(actual).is_equal_to(expected)


def test_given_zero_mutants_when_evaluating_mutation_verdict_then_returns_unknown_not_pass() -> None:
    actual = evaluate_mutation_verdict(
        killed=0,
        survived=0,
        timeout=0,
        no_tests=0,
        skipped_decorated=0,
        min_kill_rate=0.0,
    )

    assert_that(actual).is_equal_to("UNKNOWN")
    assert_that(actual).is_not_equal_to("PASS")


@given(
    killed=st.integers(min_value=1, max_value=500),
    timeout=st.integers(min_value=1, max_value=50),
    min_kill_rate=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
)
def test_given_mutation_timeouts_when_evaluating_verdict_then_returns_unknown_not_pass(
    killed: int,
    timeout: int,
    min_kill_rate: float,
) -> None:
    actual = evaluate_mutation_verdict(
        killed=killed,
        survived=0,
        timeout=timeout,
        no_tests=0,
        skipped_decorated=0,
        min_kill_rate=min_kill_rate,
    )

    assert_that(actual).is_equal_to("UNKNOWN")
    assert_that(actual).is_not_equal_to("PASS")


@given(
    killed=st.integers(min_value=1, max_value=500),
    skipped_decorated=st.integers(min_value=1, max_value=20),
    min_kill_rate=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
)
def test_given_decorator_masked_mutants_when_evaluating_verdict_then_fails(
    killed: int,
    skipped_decorated: int,
    min_kill_rate: float,
) -> None:
    actual = evaluate_mutation_verdict(
        killed=killed,
        survived=0,
        timeout=0,
        no_tests=0,
        skipped_decorated=skipped_decorated,
        min_kill_rate=min_kill_rate,
    )

    assert_that(actual).is_equal_to("FAIL")


def test_given_provenance_fields_when_building_provenance_then_preserves_all_fields() -> None:
    summary = build_provenance(
        what="Mutation testing on brillig.core",
        why="Verify Stage 1 test adequacy",
        certainty="PASS",
        blind_spots=["External CLI subprocesses"],
    )

    assert_that(summary).is_instance_of(ProvenanceSummary)
    assert_that(summary.what).is_equal_to("Mutation testing on brillig.core")
    assert_that(summary.why).is_equal_to("Verify Stage 1 test adequacy")
    assert_that(summary.certainty).is_equal_to("PASS")
    assert_that(list(summary.blind_spots)).is_equal_to(["External CLI subprocesses"])


@st.composite
def _module_edge(draw: st.DrawFn, modules: Sequence[str]) -> tuple[str, str]:
    src = draw(st.sampled_from(modules))
    dst = draw(st.sampled_from(modules))
    return src, dst


@given(
    code_edges=st.sets(_module_edge(["brillig.cli", "brillig.shell", "brillig.core", "tests.unit"]), max_size=16),
)
def test_given_none_arch_edges_when_verifying_subgraph_then_returns_unknown(
    code_edges: set[tuple[str, str]],
) -> None:
    result = verify_arch_subgraph(None, code_edges, MODELED_MODULES)

    assert_that(result).is_instance_of(ArchCheckResult)
    assert_that(result.status).is_equal_to("UNKNOWN")
    assert_that(result.status).is_not_equal_to("PASS")


@given(
    code_edges=st.sets(_module_edge(["brillig.cli", "brillig.shell", "brillig.core", "external.pkg"]), max_size=20),
)
def test_given_code_edges_when_verifying_subgraph_then_matches_dmn_oracle(
    code_edges: set[tuple[str, str]],
) -> None:
    expected_status, expected_forbidden = _oracle_verify_arch_subgraph(
        CANONICAL_ARCH_EDGES,
        code_edges,
        MODELED_MODULES,
    )

    result = verify_arch_subgraph(CANONICAL_ARCH_EDGES, code_edges, MODELED_MODULES)

    assert_that(result.status).is_equal_to(expected_status)
    assert_that(list(result.forbidden_edges)).is_equal_to(expected_forbidden)


@given(
    base_edges=st.sets(_module_edge(["brillig.cli", "brillig.shell", "brillig.core"]), max_size=12),
    forbidden_edge=st.sampled_from(
        [
            ("brillig.core", "brillig.shell"),
            ("brillig.core", "brillig.cli"),
            ("brillig.shell", "brillig.cli"),
        ]
    ),
)
def test_given_any_base_graph_when_adding_forbidden_edge_then_never_passes(
    base_edges: set[tuple[str, str]],
    forbidden_edge: tuple[str, str],
) -> None:
    before = verify_arch_subgraph(CANONICAL_ARCH_EDGES, base_edges, MODELED_MODULES)
    after = verify_arch_subgraph(CANONICAL_ARCH_EDGES, base_edges | {forbidden_edge}, MODELED_MODULES)

    assert_that(after.status).is_equal_to("FAIL")
    assert_that(after.forbidden_edges).contains(forbidden_edge)
    if before.status == "FAIL":
        assert_that(after.status).is_not_equal_to("PASS")


class ArchSubgraphMonotonicityMachine(RuleBasedStateMachine):
    """Stateful property verifier for DMN Table 2 subgraph monotonicity."""

    def __init__(self) -> None:
        super().__init__()
        self.arch_edges = frozenset(CANONICAL_ARCH_EDGES)
        self.modeled_modules = frozenset(MODELED_MODULES)
        self.code_edges: set[tuple[str, str]] = set()
        self.ever_failed = False

    @rule(edge=st.sampled_from(sorted(CANONICAL_ARCH_EDGES)))
    def add_allowed_edge(self, edge: tuple[str, str]) -> None:
        self.code_edges.add(edge)

    @rule(
        edge=st.sampled_from(
            [
                ("brillig.core", "brillig.shell"),
                ("brillig.core", "brillig.cli"),
                ("brillig.shell", "brillig.cli"),
            ]
        )
    )
    def add_forbidden_edge(self, edge: tuple[str, str]) -> None:
        self.code_edges.add(edge)

    @rule(module=st.sampled_from(sorted(MODELED_MODULES)))
    def add_self_loop(self, module: str) -> None:
        self.code_edges.add((module, module))

    @rule(
        src=st.sampled_from(["brillig.core", "external.lib"]),
        dst=st.sampled_from(["external.lib", "pytest"]),
    )
    def add_unmodeled_edge(self, src: str, dst: str) -> None:
        assume(not (src in self.modeled_modules and dst in self.modeled_modules))
        self.code_edges.add((src, dst))

    @precondition(lambda self: bool(self.code_edges))
    @invariant()
    def monotonicity_and_oracle_equivalence(self) -> None:
        expected_status, expected_forbidden = _oracle_verify_arch_subgraph(
            self.arch_edges,
            self.code_edges,
            self.modeled_modules,
        )
        result = verify_arch_subgraph(self.arch_edges, self.code_edges, self.modeled_modules)

        assert_that(result.status).is_equal_to(expected_status)
        assert_that(list(result.forbidden_edges)).is_equal_to(expected_forbidden)
        if self.ever_failed:
            assert_that(result.status).is_equal_to("FAIL")
            assert_that(result.status).is_not_equal_to("PASS")
        if result.status == "FAIL":
            self.ever_failed = True


TestArchSubgraphMonotonicity = ArchSubgraphMonotonicityMachine.TestCase


def test_given_likec4_relations_when_parsing_allowed_edges_then_extracts_model_c4_edges() -> None:
    likec4_payload = {
        "elements": {
            "brillig": {"id": "brillig", "kind": "system"},
            "brillig.cli": {"id": "brillig.cli", "kind": "module"},
            "brillig.shell": {"id": "brillig.shell", "kind": "module"},
            "brillig.core": {"id": "brillig.core", "kind": "module"},
        },
        "relations": {
            "r1": {"source": {"model": "brillig.cli"}, "target": {"model": "brillig.shell"}},
            "r2": {"source": {"model": "brillig.cli"}, "target": {"model": "brillig.core"}},
            "r3": {"source": {"model": "brillig.shell"}, "target": {"model": "brillig.core"}},
        },
    }

    parsed = parse_likec4_allowed_edges(likec4_payload)

    assert_that(parsed).is_not_none()
    assert parsed is not None
    modules, edges = parsed
    assert_that(set(modules)).is_equal_to({"brillig.cli", "brillig.shell", "brillig.core"})
    assert_that(set(edges)).is_equal_to(set(CANONICAL_ARCH_EDGES))


def test_given_malformed_likec4_data_when_parsing_allowed_edges_then_returns_none() -> None:
    parsed = parse_likec4_allowed_edges({})

    assert_that(parsed).is_none()


@pytest.mark.parametrize(
    "source_lines",
    [
        [
            "from assertpy import assert_that",
            "",
            "def test_given_clean_input_when_computing_then_succeeds() -> None:",
            "    value = 2 + 2",
            "    assert_that(value).is_equal_to(4)",
        ],
        [
            "import pathlib",
            "",
            "def test_given_tmp_path_when_writing_then_exists(tmp_path: pathlib.Path) -> None:",
            "    target = tmp_path / 'sample.txt'",
            "    target.write_text('ok')",
            "    assert target.exists()",
        ],
    ],
)
def test_given_clean_python_test_source_when_linting_then_returns_zero_violations(
    source_lines: list[str],
) -> None:
    source = "\n".join(source_lines) + "\n"

    violations = lint_python_test_source(source, "tests/test_clean_sample.py")

    assert_that(violations).is_empty()


@pytest.mark.parametrize(
    ("sleep_import", "sleep_call"),
    [
        ("import ti" + "me", "ti" + "me.sleep(0.1)"),
        ("import async" + "io", "async" + "io.sleep(0.1)"),
        ("vim = object()", "vim.uv.sl" + "eep(10)"),
    ],
)
def test_given_sleep_call_in_test_when_linting_then_flags_no_test_sleep(
    sleep_import: str,
    sleep_call: str,
) -> None:
    source = "\n".join(
        [
            sleep_import,
            "",
            "def test_sleepy() -> None:",
            f"    {sleep_call}",
        ]
    )

    violations = lint_python_test_source(source, "tests/test_sleepy.py")

    assert_that(violations).is_not_empty()
    assert_that([v.rule_id for v in violations]).contains("no-test-sleep")


@pytest.mark.parametrize(
    "tmp_literal",
    [
        f"'/{'tmp'}'",
        f"'/{'tmp'}/artifact.json'",
    ],
)
def test_given_hardcoded_tmp_literal_when_linting_then_flags_no_hardcoded_tmp(
    tmp_literal: str,
) -> None:
    source = "\n".join(
        [
            "def test_tmp_literal() -> None:",
            f"    path = {tmp_literal}",
            "    assert path",
        ]
    )

    violations = lint_python_test_source(source, "tests/test_tmp.py")

    assert_that(violations).is_not_empty()
    assert_that([v.rule_id for v in violations]).contains("no-hardcoded-tmp")


@pytest.mark.parametrize(
    ("linter_name", "statement"),
    [
        ("ru" + "ff", "import subprocess\n    subprocess.run(['ru" + "ff', 'check'])"),
        ("py" + "right", "import os\n    os.system('py" + "right')"),
        ("my" + "py", "import my" + "py"),
        ("fl" + "ake8", "import fl" + "ake8"),
        ("bl" + "ack", "import bl" + "ack"),
        ("is" + "ort", "import is" + "ort"),
    ],
)
def test_given_linter_invocation_in_pytest_when_linting_then_flags_no_linter_in_pytest(
    linter_name: str,
    statement: str,
) -> None:
    _ = linter_name
    source = "\n".join(
        [
            "def test_linter_call() -> None:",
            f"    {statement}",
        ]
    )

    violations = lint_python_test_source(source, "tests/test_linter.py")

    assert_that(violations).is_not_empty()
    assert_that([v.rule_id for v in violations]).contains("no-linter-in-pytest")


@given(
    sleep_count=st.integers(min_value=1, max_value=4),
    tmp_count=st.integers(min_value=1, max_value=4),
    linter_count=st.integers(min_value=1, max_value=4),
    data=st.data(),
)
def test_given_multiple_lint_violations_when_linting_then_sorted_by_line_col_rule_id(
    sleep_count: int,
    tmp_count: int,
    linter_count: int,
    data: st.DataObject,
) -> None:
    sleep_stmt = "    ti" + "me.sleep(0.01)"
    tmp_stmt = f"    p = '/{'tmp'}/file.txt'"
    linter_stmt = "    os.system('ru" + "ff check')"
    stmts = [sleep_stmt] * sleep_count + [tmp_stmt] * tmp_count + [linter_stmt] * linter_count
    ordered_stmts = data.draw(st.permutations(stmts))

    source = "\n".join(
        [
            "import os",
            "import ti" + "me",
            "",
            "def test_combined() -> None:",
            *ordered_stmts,
        ]
    )

    violations = lint_python_test_source(source, "tests/test_combined.py")

    assert_that(violations).is_length(sleep_count + tmp_count + linter_count)
    for violation in violations:
        assert_that(violation).is_instance_of(LintViolation)
    sort_keys = [(v.line, v.col, v.rule_id) for v in violations]
    assert_that(sort_keys).is_equal_to(sorted(sort_keys))


@given(
    seed=st.integers(min_value=-10_000, max_value=10_000),
    steps=st.integers(min_value=0, max_value=200),
    fault_rate=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    targets=st.lists(st.sampled_from(["cli", "shell", "core", "mutmut", "likec4"]), min_size=1, max_size=5, unique=True),
)
@settings(max_examples=100)
def test_given_seed_steps_and_fault_rate_when_generating_schedule_then_deterministic_and_bounded(
    seed: int,
    steps: int,
    fault_rate: float,
    targets: list[str],
) -> None:
    schedule_a = generate_fault_schedule(seed=seed, steps=steps, fault_rate=fault_rate, targets=targets)
    schedule_b = generate_fault_schedule(seed=seed, steps=steps, fault_rate=fault_rate, targets=targets)

    assert_that(schedule_a).is_equal_to(schedule_b)
    assert_that(repr(schedule_a)).is_equal_to(repr(schedule_b))

    for event in schedule_a:
        assert_that(event).is_instance_of(FaultEvent)
        assert_that(event.step_index).is_greater_than_or_equal_to(0)
        assert_that(event.step_index).is_less_than(steps)
        assert_that(event.fault_kind).is_not_empty()
        assert_that(targets).contains(event.target)


@given(
    seed=st.integers(min_value=0, max_value=10_000),
    steps=st.integers(min_value=0, max_value=50),
)
def test_given_zero_fault_rate_when_generating_schedule_then_returns_empty(
    seed: int,
    steps: int,
) -> None:
    schedule = generate_fault_schedule(seed=seed, steps=steps, fault_rate=0.0)

    assert_that(schedule).is_empty()


@given(
    seed=st.integers(min_value=0, max_value=10_000),
    fault_rate=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
)
def test_given_zero_steps_when_generating_schedule_then_returns_empty(
    seed: int,
    fault_rate: float,
) -> None:
    schedule = generate_fault_schedule(seed=seed, steps=0, fault_rate=fault_rate)

    assert_that(schedule).is_empty()
