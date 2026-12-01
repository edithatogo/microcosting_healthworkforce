# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Synthetic minimum engagement with explicitly selected overtime tiers."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction

import pytest

from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.rule_interaction import (
    InteractionRules,
    TieredInteractionRules,
    cost_minimum_with_overtime,
    cost_minimum_with_tiered_overtime,
)
from microcosting_healthworkforce.tiered_overtime import (
    OvertimeTier,
    TieredOvertimeRule,
    incremental_tier_rules,
)
from tests.checks import assert_that
from tests.test_minimum_engagement import rule as minimum_rule
from tests.test_roster_costing import period, release


def rules() -> TieredInteractionRules:
    """Use fictional reviewed interaction and two cumulative overtime tiers."""
    return TieredInteractionRules(
        method="worked_tiered_overtime_ordinary_minimum_v1",
        minimum=minimum_rule(),
        overtime=TieredOvertimeRule(
            rule_id="synthetic-tiered",
            tiers=(
                OvertimeTier(
                    threshold_hours=Decimal("39.5"),
                    multiplier=Decimal("1.55"),
                ),
                OvertimeTier(
                    threshold_hours=Decimal("40.5"),
                    multiplier=Decimal("2.05"),
                ),
            ),
            source_id="synthetic-award-1",
            source_sha256="a" * 64,
            citation="synthetic overtime clause",
            effective_from=date(2026, 1, 1),
            effective_to=date(2027, 1, 1),
            reviewed=True,
        ),
        rule_id="synthetic-interaction",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic interaction clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
    )


def activity() -> Activity:
    """Two hours of actual work with a three-hour ordinary minimum."""
    start = datetime(2026, 6, 2, 9, tzinfo=UTC)
    return Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=2),
        resources=Decimal(1),
    )


def exact(numerator: int, denominator: int) -> Fraction:
    """Keep comparisons independent of Decimal's active precision."""
    return Fraction(numerator, denominator)


def test_tiers_count_minimum_once_and_only_worked_hours_earn_premium() -> None:
    """A $150 minimum plus $41.25 and $12.50 premiums totals $203.75."""
    with localcontext() as context:
        context.prec = 2
        result = cost_minimum_with_tiered_overtime(
            release(),
            period(),
            rules(),
            activity(),
            "UTC",
        )
    assert_that(
        exact(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(815, 4),
    )
    assert_that(
        exact(
            result.minimum_result.exact_total_numerator,
            result.minimum_result.exact_total_denominator,
        )
        == Fraction(150),
    )
    assert_that(
        [
            exact(
                tier.result.overtime_result.exact_premium_numerator,
                tier.result.overtime_result.exact_premium_denominator,
            )
            for tier in result.tiers
        ]
        == [Fraction(165, 4), Fraction(25, 2)],
    )
    assert_that(
        [tier.result.overtime_result.overtime_hours for tier in result.tiers]
        == [Decimal("1.5"), Decimal("0.5")],
    )
    assert_that(result.tiers[0].result.interaction_source_sha256 == "a" * 64)
    assert_that(result.tiers[1].result.overtime_rule_id == "synthetic-tiered")


def test_one_tier_reduces_to_existing_minimum_overtime_method() -> None:
    """Single-tier composition exactly matches the already reviewed method."""
    assert_that(
        tuple(InteractionRules.model_fields)
        == (
            "method",
            "minimum",
            "overtime",
            "rule_id",
            "source_id",
            "source_sha256",
            "citation",
            "effective_from",
            "effective_to",
            "reviewed",
        ),
    )
    selected = rules()
    one = selected.overtime.model_copy(update={"tiers": selected.overtime.tiers[:1]})
    selected = selected.model_copy(update={"overtime": one})
    single = incremental_tier_rules(one)[0][2]
    old = cost_minimum_with_overtime(
        release(),
        period(),
        InteractionRules(
            method="worked_overtime_ordinary_minimum_v1",
            minimum=selected.minimum,
            overtime=single,
            rule_id=selected.rule_id,
            source_id=selected.source_id,
            source_sha256=selected.source_sha256,
            citation=selected.citation,
            effective_from=selected.effective_from,
            effective_to=selected.effective_to,
            reviewed=True,
        ),
        activity(),
        "UTC",
    )
    combined = cost_minimum_with_tiered_overtime(
        release(),
        period(),
        selected,
        activity(),
        "UTC",
    )
    assert_that(
        exact(combined.exact_total_numerator, combined.exact_total_denominator)
        == exact(old.exact_total_numerator, old.exact_total_denominator),
    )
    assert_that(combined.minimum_result == old.minimum_result)


def test_review_source_and_history_are_required() -> None:
    """Neither a copied invalid model nor tier evidence bypasses validation."""
    selected = rules()
    with pytest.raises(ValueError, match="hash"):
        cost_minimum_with_tiered_overtime(
            release(),
            period(),
            selected.model_copy(update={"source_sha256": "b" * 64}),
            activity(),
            "UTC",
        )
    invalid_tier = selected.overtime.model_copy(update={"reviewed": False})
    with pytest.raises(ValueError, match="review"):
        cost_minimum_with_tiered_overtime(
            release(),
            period(),
            selected.model_copy(update={"overtime": invalid_tier}),
            activity(),
            "UTC",
        )
    with pytest.raises(ValueError, match="history"):
        cost_minimum_with_tiered_overtime(
            release(),
            period().model_copy(update={"history_complete": False}),
            selected,
            activity(),
            "UTC",
        )
    with pytest.raises(ValueError, match="review"):
        cost_minimum_with_tiered_overtime(
            release(),
            period(),
            selected.model_copy(update={"reviewed": False}),
            activity(),
            "UTC",
        )


def test_minimum_cannot_cross_a_local_date() -> None:
    """A tiered request retains the underlying minimum's date boundary."""
    start = datetime(2026, 6, 2, 23, 30, tzinfo=UTC)
    shift = activity().model_copy(
        update={"starts_at": start, "ends_at": start + timedelta(hours=1)},
    )
    current_period = period().model_copy(update={"history_through": start})
    with pytest.raises(ValueError, match="cannot span local calendar dates"):
        cost_minimum_with_tiered_overtime(
            release(),
            current_period,
            rules(),
            shift,
            "UTC",
        )
