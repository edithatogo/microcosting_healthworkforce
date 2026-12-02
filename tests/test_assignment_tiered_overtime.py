# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Tiered salary overtime across an explicitly reviewed assignment change."""

import json
from datetime import date, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.assignment_overtime import (
    AssignmentOvertimeRequest,
    AssignmentTieredOvertimeCost,
    AssignmentTieredOvertimeRequest,
    cost_assignment_overtime,
    cost_assignment_tiered_overtime,
)
from microcosting_healthworkforce.conditions_cli import main
from microcosting_healthworkforce.roster_costing import OvertimeRule
from microcosting_healthworkforce.tiered_overtime import (
    OvertimeTier,
    TieredOvertimeRule,
    cost_tiered_overtime,
)
from tests.checks import assert_that
from tests.test_assignment_costing import CHANGE
from tests.test_assignment_overtime import path_with_overtime_source, request


def tiered_request() -> AssignmentTieredOvertimeRequest:
    """Two fictional tiers and a reviewed continuous $50-to-$60 assignment."""
    original = request()
    return AssignmentTieredOvertimeRequest(
        period=original.period,
        activities=original.activities,
        continuity_reviewed=True,
        continuity_basis=original.continuity_basis,
        rule=TieredOvertimeRule(
            rule_id="fictional-tiered-overtime",
            tiers=(
                OvertimeTier(
                    threshold_hours=Decimal("9.5"),
                    multiplier=Decimal("1.55"),
                ),
                OvertimeTier(
                    threshold_hours=Decimal("10.5"),
                    multiplier=Decimal("2.05"),
                ),
            ),
            source_id="fictional-overtime",
            source_sha256="b" * 64,
            citation="Fictional cumulative tier interpretation",
            effective_from=date(2026, 1, 1),
            effective_to=date(2027, 1, 1),
            reviewed=True,
        ),
    )


def test_tiers_carry_over_assignment_change_and_count_base_once() -> None:
    """Half-hours at $50 and $60 cross both thresholds without rounding."""
    current, spec = path_with_overtime_source(), tiered_request()
    with localcontext() as context:
        context.prec = 2
        result = cost_assignment_tiered_overtime(current, spec)
    assert_that(result.assignment.total == Fraction(110))
    assert_that(
        [tier.premium for tier in result.tiers] == [Fraction(187, 4), Fraction(15)],
    )
    assert_that(result.premium == Fraction(247, 4))
    assert_that(result.total == Fraction(687, 4))
    expected_states = ["first", "second"]
    assert_that(
        [row.assignment.state_id for row in result.tiers[1].rows] == expected_states,
    )
    assert_that(
        [row.cumulative_before for row in result.tiers[1].rows]
        == [Fraction(9), Fraction(10)],
    )
    assert_that(
        all(
            row.rule.source_sha256 == "b" * 64
            for tier in result.tiers
            for row in tier.rows
        ),
    )

    first = spec.rule.tiers[0]
    single = OvertimeRule(
        rule_id=spec.rule.rule_id,
        threshold_hours=first.threshold_hours,
        multiplier=first.multiplier,
        source_id=spec.rule.source_id,
        source_sha256=spec.rule.source_sha256,
        citation=spec.rule.citation,
        effective_from=spec.rule.effective_from,
        effective_to=spec.rule.effective_to,
        reviewed=spec.rule.reviewed,
    )
    original = AssignmentOvertimeRequest(
        period=spec.period,
        rules=(single,),
        activities=spec.activities,
        continuity_reviewed=True,
        continuity_basis=spec.continuity_basis,
    )
    one_tier = spec.model_copy(
        update={"rule": spec.rule.model_copy(update={"tiers": (first,)})},
    )
    assert_that(
        cost_assignment_tiered_overtime(current, one_tier).total
        == cost_assignment_overtime(current, original).total,
    )


def test_assignment_tiers_resume_with_exact_work_history() -> None:
    """Restart after forty minutes with the same cumulative tiers and assignments."""
    current, spec = path_with_overtime_source(), tiered_request()
    whole = spec.activities[0]
    cutoff = whole.starts_at + timedelta(minutes=40)
    first = whole.model_copy(update={"ends_at": cutoff})
    rest = whole.model_copy(update={"activity_id": "rest", "starts_at": cutoff})
    history = spec.period.model_copy(
        update={"history_through": cutoff, "prior_hours": Fraction(29, 3)},
    )
    early = cost_assignment_tiered_overtime(
        current,
        spec.model_copy(update={"activities": (first,)}),
    )
    resumed = cost_assignment_tiered_overtime(
        current,
        spec.model_copy(update={"period": history, "activities": (rest,)}),
    )
    uninterrupted = cost_assignment_tiered_overtime(current, spec)
    assert_that(resumed.request.period.prior_hours == Fraction(29, 3))
    assert_that(early.total == Fraction(455, 12))
    assert_that(resumed.total == Fraction(803, 6))
    assert_that(early.total + resumed.total == uninterrupted.total == Fraction(687, 4))


def test_tiered_assignment_is_segment_invariant_and_reduces_to_one_release() -> None:
    """Splitting work or selecting one assignment preserves the same tier method."""
    current, spec = path_with_overtime_source(), tiered_request()
    whole = spec.activities[0]
    split_at = CHANGE + timedelta(minutes=15)
    pieces = (
        whole.model_copy(update={"activity_id": "first-piece", "ends_at": split_at}),
        whole.model_copy(update={"activity_id": "second-piece", "starts_at": split_at}),
    )
    unsplit = cost_assignment_tiered_overtime(current, spec)
    split = cost_assignment_tiered_overtime(
        current,
        spec.model_copy(update={"activities": pieces}),
    )
    assert_that(unsplit.total == split.total)
    assert_that(
        [tier.premium for tier in unsplit.tiers]
        == [tier.premium for tier in split.tiers],
    )

    one_activity = whole.model_copy(update={"ends_at": CHANGE})
    one_period = spec.period.model_copy(update={"prior_hours": Decimal(10)})
    one = spec.model_copy(update={"activities": (one_activity,), "period": one_period})
    composed = cost_assignment_tiered_overtime(current, one)
    existing = cost_tiered_overtime(
        current.states[0].release,
        one_period,
        spec.rule,
        (one_activity,),
        "UTC",
    )
    assert_that(
        composed.total
        == Fraction(existing.exact_total_numerator, existing.exact_total_denominator),
    )


def test_tiered_assignment_rejects_unreviewed_or_unscoped_inputs() -> None:
    """Tier composition cannot bypass continuity or scoped source evidence."""
    current, spec = path_with_overtime_source(), tiered_request()
    with pytest.raises(ValueError, match="continuity_reviewed"):
        cost_assignment_tiered_overtime(
            current,
            spec.model_copy(update={"continuity_reviewed": False}),
        )
    bad_rule = spec.rule.model_copy(update={"source_sha256": "c" * 64})
    with pytest.raises(ValueError, match="hash"):
        cost_assignment_tiered_overtime(
            current,
            spec.model_copy(update={"rule": bad_rule}),
        )


def test_tiered_assignment_cli_matches_library_without_overwrite(
    tmp_path: Path,
) -> None:
    """Explicit JSON mode produces the same rational ledger as the shared API."""
    current, spec = path_with_overtime_source(), tiered_request()
    examples = Path(__file__).resolve().parents[1] / "examples/dapane"
    timeline = examples / "assignment-tiered-synthetic-timeline.json"
    request_path = examples / "assignment-tiered-synthetic-request.json"
    output = tmp_path / "result.json"
    assert_that(
        json.loads(timeline.read_bytes()) == json.loads(current.model_dump_json()),
    )
    assert_that(
        json.loads(request_path.read_bytes()) == json.loads(spec.model_dump_json()),
    )
    args = [
        "--timeline",
        str(timeline),
        "--assignment-tiered-overtime",
        str(request_path),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    actual = json.loads(output.read_bytes())
    expected = cost_assignment_tiered_overtime(current, spec)
    assert_that(
        actual
        == json.loads(TypeAdapter(AssignmentTieredOvertimeCost).dump_json(expected)),
    )
    assert_that(Fraction(actual["total"]) == Fraction(687, 4))
    with pytest.raises(FileExistsError):
        main(args)

    for option in (
        "--compare-assignment-request",
        "--reimbursements",
        "--alternative-timeline",
    ):
        rejected = tmp_path / f"{option[2:]}.json"
        conflicting = [*args[:-1], str(rejected), option, "unused.json"]
        with pytest.raises(SystemExit):
            main(conflicting)
        assert_that(not rejected.exists())
    rejected = tmp_path / "wrong-source.json"
    wrong_source = [
        "--release",
        "unused.json",
        "--assignment-tiered-overtime",
        str(request_path),
        "--output",
        str(rejected),
    ]
    with pytest.raises(SystemExit):
        main(wrong_source)
    assert_that(not rejected.exists())
