# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Synthetic cumulative overtime tiers with explicit evidence and history."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction

import pytest

from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.roster_costing import PayPeriod
from microcosting_healthworkforce.tiered_overtime import (
    OvertimeTier,
    TieredOvertimeRule,
    cost_tiered_overtime,
)
from tests.checks import assert_that
from tests.test_roster_costing import period as prior_period
from tests.test_roster_costing import release


def test_two_cumulative_tiers_apply_only_incremental_premiums() -> None:
    """Eight $50 hours with tiers after 40 and 42 hours cost $650."""
    period = PayPeriod(
        starts_at=datetime(2026, 5, 31, tzinfo=UTC),
        ends_at=datetime(2026, 6, 8, tzinfo=UTC),
        prior_hours=Decimal(38),
        history_through=datetime(2026, 6, 2, 9, tzinfo=UTC),
        history_complete=True,
    )
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 17, tzinfo=UTC),
        resources=Decimal(1),
    )
    rule = TieredOvertimeRule(
        rule_id="example",
        tiers=(
            OvertimeTier(threshold_hours=Decimal(40), multiplier=Decimal("1.5")),
            OvertimeTier(threshold_hours=Decimal(42), multiplier=Decimal(2)),
        ),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
    )
    result = cost_tiered_overtime(release(), period, rule, (activity,), "UTC")
    assert_that(result.base_cost == Decimal(400))
    assert_that(result.total == Decimal(650))
    assert_that([x.premium for x in result.tiers] == [Decimal(150), Decimal(100)])
    assert_that([x.hours_at_or_above for x in result.tiers] == [Decimal(6), Decimal(4)])


def test_exact_tiered_total_does_not_depend_on_decimal_precision() -> None:
    """One hour each at 1.55 and 2.05 times $50 costs exactly $180."""
    start = datetime(2026, 6, 2, 9, tzinfo=UTC)
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=2),
        resources=Decimal(1),
    )
    selected = TieredOvertimeRule(
        rule_id="precision",
        tiers=(
            OvertimeTier(threshold_hours=Decimal(39), multiplier=Decimal("1.55")),
            OvertimeTier(threshold_hours=Decimal(40), multiplier=Decimal("2.05")),
        ),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
    )
    with localcontext() as context:
        context.prec = 2
        result = cost_tiered_overtime(
            release(),
            prior_period(),
            selected,
            (activity,),
            "UTC",
        )
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(180),
    )
    assert_that(result.base_cost == Decimal(100))
    assert_that([tier.premium for tier in result.tiers] == [Decimal(55), Decimal(25)])

    small_increment = selected.model_copy(
        update={
            "tiers": (
                OvertimeTier(
                    threshold_hours=Decimal(0),
                    multiplier=Decimal("1.000000001"),
                ),
            ),
        },
    )
    one_hour = activity.model_copy(update={"ends_at": start + timedelta(hours=1)})
    with localcontext() as context:
        context.prec = 2
        tiny = cost_tiered_overtime(
            release(),
            prior_period(),
            small_increment,
            (one_hour,),
            "UTC",
        )
    assert_that(
        Fraction(tiny.exact_total_numerator, tiny.exact_total_denominator)
        == Fraction(1000000001, 20000000),
    )


def test_tiered_premium_projection_is_invariant_to_segmentation() -> None:
    """Three 20-minute pieces retain the same $55 exact premium as one hour."""
    start = datetime(2026, 6, 2, 9, tzinfo=UTC)
    activity = Activity(
        activity_id="whole",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=1),
        resources=Decimal(1),
    )
    segments = tuple(
        activity.model_copy(
            update={
                "activity_id": str(minute),
                "starts_at": start + timedelta(minutes=minute),
                "ends_at": start + timedelta(minutes=minute + 20),
            },
        )
        for minute in (0, 20, 40)
    )
    selected = TieredOvertimeRule(
        rule_id="projection",
        tiers=(OvertimeTier(threshold_hours=Decimal(0), multiplier=Decimal("2.1")),),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
    )
    with localcontext() as context:
        context.prec = 2
        whole = cost_tiered_overtime(
            release(),
            prior_period(),
            selected,
            (activity,),
            "UTC",
        )
        split = cost_tiered_overtime(
            release(),
            prior_period(),
            selected,
            segments,
            "UTC",
        )
    assert_that(whole.base_cost == split.base_cost == Decimal(50))
    assert_that(whole.tiers[0].premium == split.tiers[0].premium == Decimal(55))
    assert_that(
        Fraction(split.exact_total_numerator, split.exact_total_denominator)
        == Fraction(105),
    )


def test_unordered_or_decreasing_tiers_are_rejected() -> None:
    """The additive method cannot silently represent decreasing multipliers."""
    with pytest.raises(ValueError, match="tier"):
        TieredOvertimeRule(
            rule_id="bad",
            tiers=(
                OvertimeTier(threshold_hours=Decimal(40), multiplier=Decimal(2)),
                OvertimeTier(threshold_hours=Decimal(42), multiplier=Decimal("1.5")),
            ),
            source_id="synthetic-award-1",
            source_sha256="a" * 64,
            citation="synthetic clause",
            effective_from=date(2026, 1, 1),
            effective_to=date(2027, 1, 1),
            reviewed=True,
        )


def test_duplicate_thresholds_and_unreviewed_rule_are_rejected() -> None:
    """Tier identities cannot overlap, and source review is still required."""
    same = (
        OvertimeTier(threshold_hours=Decimal(40), multiplier=Decimal("1.5")),
        OvertimeTier(threshold_hours=Decimal(40), multiplier=Decimal(2)),
    )
    common = {
        "rule_id": "synthetic",
        "source_id": "synthetic-award-1",
        "source_sha256": "a" * 64,
        "citation": "clause",
        "effective_from": date(2026, 1, 1),
        "effective_to": date(2027, 1, 1),
        "reviewed": True,
    }
    with pytest.raises(ValueError, match="tier"):
        TieredOvertimeRule.model_validate({**common, "tiers": same})
    good = TieredOvertimeRule.model_validate({**common, "tiers": (same[0],)})
    period = PayPeriod(
        starts_at=datetime(2026, 5, 31, tzinfo=UTC),
        ends_at=datetime(2026, 6, 8, tzinfo=UTC),
        prior_hours=Decimal(40),
        history_through=datetime(2026, 6, 2, 9, tzinfo=UTC),
        history_complete=True,
    )
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 10, tzinfo=UTC),
        resources=Decimal(1),
    )
    with pytest.raises(ValueError, match="review"):
        cost_tiered_overtime(
            release(),
            period,
            good.model_copy(update={"reviewed": False}),
            (activity,),
            "UTC",
        )


def test_tiered_exact_total_retains_fractional_hour_segmentation() -> None:
    """Tiered overtime exact totals do not depend on 20-minute segmentation."""
    period = PayPeriod(
        starts_at=datetime(2026, 5, 31, tzinfo=UTC),
        ends_at=datetime(2026, 6, 8, tzinfo=UTC),
        prior_hours=Decimal(39),
        history_through=datetime(2026, 6, 2, 9, tzinfo=UTC),
        history_complete=True,
    )
    current = TieredOvertimeRule(
        rule_id="tiers",
        tiers=(
            OvertimeTier(threshold_hours=Decimal("39.25"), multiplier=Decimal("1.5")),
            OvertimeTier(threshold_hours=Decimal("39.75"), multiplier=Decimal(2)),
        ),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
    )
    start = datetime(2026, 6, 2, 9, tzinfo=UTC)
    whole = Activity(
        activity_id="all",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=1),
        resources=Decimal(1),
    )
    parts = tuple(
        Activity(
            activity_id=str(i),
            resource_id="worker",
            starts_at=start + timedelta(minutes=i),
            ends_at=start + timedelta(minutes=i + 20),
            resources=Decimal(1),
        )
        for i in (0, 20, 40)
    )
    a = cost_tiered_overtime(release(), period, current, (whole,), "UTC")
    b = cost_tiered_overtime(release(), period, current, parts, "UTC")
    assert_that(
        Fraction(a.exact_total_numerator, a.exact_total_denominator) == Fraction(75),
    )
    assert_that(
        Fraction(a.exact_total_numerator, a.exact_total_denominator)
        == Fraction(b.exact_total_numerator, b.exact_total_denominator),
    )
