"""Unit and property tests for brillig.core."""

from __future__ import annotations

import pytest
from assertpy import assert_that
from hypothesis import given
from hypothesis import strategies as st

from brillig.core.arch_graph import parse_likec4_allowed_edges, verify_arch_subgraph
from brillig.core.dst import generate_fault_schedule
from brillig.core.models import (
    ArchCheckResult,
    FaultEvent,
    ProvenanceSummary,
    StageOutcome,
)
from brillig.core.test_lints import lint_python_test_source
from brillig.core.verdicts import (
    aggregate_verdicts,
    build_provenance,
    evaluate_mutation_verdict,
)


def given_empty_outcomes_when_aggregated_then_returns_unknown() -> None:
    verdict = aggregate_verdicts([])

    assert_that(verdict).is_equal_to("UNKNOWN")


def given_any_fail_outcome_when_aggregated_then_returns_fail() -> None:
    outcomes = [
        StageOutcome(stage="stage2", name="ruff", status="PASS", required=True),
        StageOutcome(stage="stage4", name="crosshair", status="FAIL", required=False),
        StageOutcome(stage="stage3", name="pytest", status="UNKNOWN", required=True),
    ]

    verdict = aggregate_verdicts(outcomes)

    assert_that(verdict).is_equal_to("FAIL")


def given_required_unknown_without_fail_when_aggregated_then_returns_unknown() -> None:
    outcomes = [
        StageOutcome(stage="stage2", name="ruff", status="PASS", required=True),
        StageOutcome(stage="stage3", name="pytest", status="UNKNOWN", required=True),
    ]

    verdict = aggregate_verdicts(outcomes)

    assert_that(verdict).is_equal_to("UNKNOWN")


def given_all_required_pass_and_optional_unknown_when_aggregated_then_returns_pass() -> None:
    outcomes = [
        StageOutcome(stage="stage2", name="ruff", status="PASS", required=True),
        StageOutcome(stage="stage3", name="pytest", status="PASS", required=True),
        StageOutcome(stage="stage4", name="crosshair", status="UNKNOWN", required=False),
    ]

    verdict = aggregate_verdicts(outcomes)

    assert_that(verdict).is_equal_to("PASS")


def given_only_optional_unknown_when_aggregated_then_returns_pass_per_dmn_table() -> None:
    outcomes = [StageOutcome(stage="stage4", name="crosshair", status="UNKNOWN", required=False)]

    verdict = aggregate_verdicts(outcomes)

    assert_that(verdict).is_equal_to("PASS")


@pytest.mark.parametrize(
    ("killed", "survived", "timeout", "no_tests", "skipped_decorated", "min_rate", "expected"),
    [
        (0, 0, 0, 0, 0, 0.6, "UNKNOWN"),
        (8, 2, 1, 0, 0, 0.6, "UNKNOWN"),
        (10, 0, 0, 0, 1, 0.6, "FAIL"),
        (5, 5, 0, 0, 0, 0.6, "FAIL"),
        (6, 4, 0, 0, 0, 0.6, "PASS"),
        (6, 2, 0, 2, 0, 0.6, "PASS"),
        (-1, 2, 0, 0, 0, 0.6, "UNKNOWN"),
    ],
)
def given_mutation_counts_when_evaluated_then_returns_expected_verdict(
    killed: int,
    survived: int,
    timeout: int,
    no_tests: int,
    skipped_decorated: int,
    min_rate: float,
    expected: str,
) -> None:
    verdict = evaluate_mutation_verdict(
        killed=killed,
        survived=survived,
        timeout=timeout,
        no_tests=no_tests,
        skipped_decorated=skipped_decorated,
        min_kill_rate=min_rate,
    )

    assert_that(verdict).is_equal_to(expected)


def given_provenance_fields_when_built_then_returns_immutable_summary() -> None:
    summary = build_provenance(
        what="Verified brillig",
        why="All required gates passed",
        certainty="HIGH",
        blind_spots=["stage4:crosshair"],
    )

    assert_that(summary).is_equal_to(
        ProvenanceSummary(
            what="Verified brillig",
            why="All required gates passed",
            certainty="HIGH",
            blind_spots=("stage4:crosshair",),
        )
    )


def given_valid_likec4_json_when_parsed_then_extracts_modules_and_edges() -> None:
    likec4_data = {
        "elements": {
            "brillig": {"id": "brillig", "kind": "system"},
            "brillig.cli": {"id": "brillig.cli", "kind": "module"},
            "brillig.shell": {"id": "brillig.shell", "kind": "module"},
            "brillig.core": {"id": "brillig.core", "kind": "module"},
        },
        "relations": {
            "r1": {"source": {"model": "brillig.cli"}, "target": {"model": "brillig.shell"}},
            "r2": {"source": {"model": "brillig.shell"}, "target": {"model": "brillig.core"}},
        },
    }

    parsed = parse_likec4_allowed_edges(likec4_data)

    assert_that(parsed).is_equal_to(
        (
            frozenset({"brillig.cli", "brillig.shell", "brillig.core"}),
            frozenset({("brillig.cli", "brillig.shell"), ("brillig.shell", "brillig.core")}),
        )
    )


@pytest.mark.parametrize(
    "bad_data",
    [
        {},
        {"elements": 123, "relations": {}},
        {"elements": {"a": {"id": "a", "kind": "module"}}, "relations": [{"source": "bad"}]},
        {"elements": {"a": "not-a-dict"}, "relations": {}},
    ],
)
def given_malformed_likec4_json_when_parsed_then_returns_none(bad_data: dict[str, object]) -> None:
    assert_that(parse_likec4_allowed_edges(bad_data)).is_none()


def given_missing_arch_edges_when_verified_then_returns_unknown() -> None:
    result = verify_arch_subgraph(
        arch_edges=None,
        code_edges=[("brillig.shell", "brillig.core")],
        modeled_modules=frozenset({"brillig.shell", "brillig.core"}),
    )

    assert_that(result.status).is_equal_to("UNKNOWN")
    assert_that(result.forbidden_edges).is_empty()


def given_forbidden_inter_module_edges_when_verified_then_returns_sorted_fail() -> None:
    modules = frozenset({"brillig.cli", "brillig.shell", "brillig.core"})
    allowed = frozenset({("brillig.cli", "brillig.shell"), ("brillig.shell", "brillig.core")})
    code_edges = [
        ("brillig.core", "brillig.shell"),
        ("brillig.core", "brillig.cli"),
        ("brillig.core", "brillig.core"),
        ("brillig.shell", "external_pkg"),
    ]

    result = verify_arch_subgraph(allowed, code_edges, modules)

    assert_that(result).is_equal_to(
        ArchCheckResult(
            status="FAIL",
            forbidden_edges=(("brillig.core", "brillig.cli"), ("brillig.core", "brillig.shell")),
            reason="Detected 2 forbidden inter-module edge(s)",
        )
    )


def given_valid_subgraph_edges_when_verified_then_returns_pass() -> None:
    modules = frozenset({"brillig.cli", "brillig.shell", "brillig.core"})
    allowed = frozenset({("brillig.cli", "brillig.shell"), ("brillig.shell", "brillig.core")})
    code_edges = [("brillig.cli", "brillig.shell"), ("brillig.shell", "brillig.core")]

    result = verify_arch_subgraph(allowed, code_edges, modules)

    assert_that(result.status).is_equal_to("PASS")
    assert_that(result.forbidden_edges).is_empty()


@given(
    extra_edges=st.lists(
        st.tuples(
            st.sampled_from(["brillig.cli", "brillig.shell", "brillig.core"]),
            st.sampled_from(["brillig.cli", "brillig.shell", "brillig.core"]),
        )
    )
)
def given_existing_forbidden_edge_when_more_edges_added_then_verdict_never_becomes_pass(
    extra_edges: list[tuple[str, str]],
) -> None:
    modules = frozenset({"brillig.cli", "brillig.shell", "brillig.core"})
    allowed = frozenset({("brillig.shell", "brillig.core")})
    base_edges = [("brillig.core", "brillig.shell")]

    result = verify_arch_subgraph(allowed, [*base_edges, *extra_edges], modules)

    assert_that(result.status).is_equal_to("FAIL")


def given_sleep_calls_in_test_source_when_linted_then_flags_no_test_sleep() -> None:
    source = (
        "import time\n"
        "from asyncio import sleep as async_sleep\n"
        "def test_x():\n"
        "    time.sleep(0.1)\n"
        "    async_sleep(0.2)\n"
        "    vim.uv.sleep(10)\n"
    )

    violations = lint_python_test_source(source, "tests/test_sample.py")

    assert_that([v.rule_id for v in violations]).is_equal_to(
        ["no-test-sleep", "no-test-sleep", "no-test-sleep"]
    )
    assert_that([v.line for v in violations]).is_equal_to([4, 5, 6])


def given_hardcoded_tmp_literal_when_linted_then_flags_no_hardcoded_tmp() -> None:
    tmp_prefix = "/" + "tmp"
    source = f'def test_x():\n    p = "{tmp_prefix}/file.txt"\n    root = "{tmp_prefix}"\n'

    violations = lint_python_test_source(source, "tests/test_tmp.py")

    assert_that([v.rule_id for v in violations]).is_equal_to(
        ["no-hardcoded-tmp", "no-hardcoded-tmp"]
    )
    assert_that([v.line for v in violations]).is_equal_to([2, 3])


def given_linter_invocations_in_test_when_linted_then_flags_no_linter_in_pytest() -> None:
    source = (
        "import subprocess\n"
        "import os\n"
        "import ruff\n"
        "def test_lint():\n"
        "    subprocess.run(['pyright', '.'])\n"
        "    os.system('flake8 tests')\n"
    )

    violations = lint_python_test_source(source, "tests/test_lint.py")

    assert_that([v.rule_id for v in violations]).is_equal_to(
        ["no-linter-in-pytest", "no-linter-in-pytest", "no-linter-in-pytest"]
    )
    assert_that([v.line for v in violations]).is_equal_to([3, 5, 6])


def given_clean_test_source_when_linted_then_returns_empty_tuple() -> None:
    source = (
        "from assertpy import assert_that\n"
        "def given_valid_input_when_run_then_passes(tmp_path):\n"
        "    target = tmp_path / 'out.txt'\n"
        "    target.write_text('ok')\n"
        "    assert_that(target.read_text()).is_equal_to('ok')\n"
    )

    violations = lint_python_test_source(source, "tests/test_clean.py")

    assert_that(violations).is_empty()


def given_seed_and_parameters_when_fault_schedule_generated_twice_then_outputs_are_identical() -> None:
    first = generate_fault_schedule(seed=42, steps=25, fault_rate=0.4)
    second = generate_fault_schedule(seed=42, steps=25, fault_rate=0.4)

    assert_that(first).is_equal_to(second)
    assert_that(first).is_not_empty()
    assert_that(all(isinstance(ev, FaultEvent) for ev in first)).is_true()


def given_zero_or_full_fault_rate_when_generated_then_matches_boundary_counts() -> None:
    none_schedule = generate_fault_schedule(seed=1, steps=10, fault_rate=0.0)
    full_schedule = generate_fault_schedule(seed=1, steps=10, fault_rate=1.0)

    assert_that(none_schedule).is_empty()
    assert_that(full_schedule).is_length(10)


@pytest.mark.parametrize(
    ("steps", "fault_rate", "targets"),
    [
        (-1, 0.5, ("io",)),
        (10, -0.1, ("io",)),
        (10, 1.1, ("io",)),
        (10, 0.5, ()),
    ],
)
def given_invalid_dst_arguments_when_generated_then_raises_value_error(
    steps: int,
    fault_rate: float,
    targets: tuple[str, ...],
) -> None:
    with pytest.raises(ValueError):
        generate_fault_schedule(seed=0, steps=steps, fault_rate=fault_rate, targets=targets)
