# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Synthetic exact arithmetic for capped daily overtime and base interaction."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction

import pytest

from microcosting_healthworkforce.capped_overtime import (
    CappedDailyRule,
    DailyHistory,
    DailyTier,
    TierCashHours,
    cost_capped_daily_overtime,
    quarter_hour_cash_duration,
)
from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.costing import Activity
from tests.checks import assert_that
from tests.test_conditions import condition
from tests.test_roster_costing import release


def rule(cap: str = "40") -> CappedDailyRule:
    """Create a fictional, source-linked daily tier schedule."""
    return CappedDailyRule(
        rule_id="daily",
        salary_cap_hourly=Decimal(cap),
        tiers=(
            DailyTier(starts_at_hours=Decimal(0), multiplier=Decimal("1.5")),
            DailyTier(starts_at_hours=Decimal(3), multiplier=Decimal(2)),
        ),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
    )


def activity(hours: int = 4) -> Activity:
    """Return one synthetic overtime activity."""
    start = datetime(2026, 6, 2, 9, tzinfo=UTC)
    return Activity(
        activity_id="a",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=hours),
        resources=Decimal(1),
    )


def test_capped_tiers_adjust_already_counted_salary_once() -> None:
    """Four hours at capped 40 give 3*60+80 = 260, versus 200 base."""
    result = cost_capped_daily_overtime(
        release(),
        rule(),
        activity(),
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    assert_that(result.total == Fraction(260))
    assert_that(result.time_off_cash is None)
    assert_that(
        sum((x.adjustment for x in result.adjustments), Fraction(0)) == Fraction(60),
    )
    assert_that([x.hours for x in result.adjustments] == [Fraction(3), Fraction(1)])
    assert_that(result.base.activity_id == "a")


def test_signed_adjustment_and_prior_history() -> None:
    """A low cap can reduce a pre-counted base; prior hours select the tier."""
    result = cost_capped_daily_overtime(
        release(),
        rule("20"),
        activity(1),
        "UTC",
        DailyHistory(prior_hours=Fraction(8, 3), complete=True),
    )
    assert_that(result.prior_overtime_hours == Fraction(8, 3))
    expected_hours = [Fraction(1, 3), Fraction(2, 3)]
    assert_that([row.hours for row in result.adjustments] == expected_hours)
    assert_that(result.total == Fraction(110, 3))
    uncapped = cost_capped_daily_overtime(
        release(),
        rule("100"),
        activity(1),
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    assert_that(uncapped.total == Fraction(75))


def test_rejects_unqualified_history_date_and_source() -> None:
    """Incomplete history, overnight activity and mismatched sources fail closed."""
    with pytest.raises(ValueError, match="history"):
        cost_capped_daily_overtime(
            release(),
            rule(),
            activity(),
            "UTC",
            DailyHistory(prior_hours=Decimal(0), complete=False),
        )
    with pytest.raises(ValueError, match="source hash"):
        cost_capped_daily_overtime(
            release(),
            rule().model_copy(update={"source_sha256": "b" * 64}),
            activity(),
            "UTC",
            DailyHistory(prior_hours=Decimal(0), complete=True),
        )
    overnight = activity().model_copy(
        update={"ends_at": datetime(2026, 6, 3, 1, tzinfo=UTC)},
    )
    with pytest.raises(ValueError, match="calendar dates"):
        cost_capped_daily_overtime(
            release(),
            rule(),
            overnight,
            "UTC",
            DailyHistory(prior_hours=Decimal(0), complete=True),
        )


def test_split_at_tier_boundary_matches_whole_activity() -> None:
    """Explicit carry-over preserves the exact result when an activity is split."""
    whole = activity()
    first = whole.model_copy(update={"ends_at": whole.starts_at + timedelta(hours=2)})
    second = whole.model_copy(update={"starts_at": first.ends_at, "activity_id": "b"})
    full = cost_capped_daily_overtime(
        release(),
        rule(),
        whole,
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    left = cost_capped_daily_overtime(
        release(),
        rule(),
        first,
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    right = cost_capped_daily_overtime(
        release(),
        rule(),
        second,
        "UTC",
        DailyHistory(prior_hours=Decimal(2), complete=True),
    )
    assert_that(full.total == left.total + right.total)


def test_base_allowances_and_fractions_are_not_repriced_by_cap() -> None:
    """Only salary changes; retained base components are counted exactly once."""
    original = release()
    enriched = ConditionRelease.model_validate(
        {
            **original.model_dump(),
            "conditions": (
                *original.conditions,
                condition("allowance", "fixed_annual", "2000", "AUD/year"),
                condition("loading", "salary_fraction", "0.1", "fraction"),
            ),
        },
    )
    result = cost_capped_daily_overtime(
        enriched,
        rule(),
        activity(),
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    assert_that(result.total == Fraction(284))
    assert_that(result.base.segments[0].components["allowance"] == Decimal(4))
    assert_that(result.base.segments[0].components["loading"] == Decimal(20))


def test_outside_rule_period_and_unreviewed_rule_fail_closed() -> None:
    """A dated rule or review assertion cannot be extrapolated."""
    history = DailyHistory(prior_hours=Decimal(0), complete=True)
    with pytest.raises(ValueError, match="cover activity"):
        cost_capped_daily_overtime(
            release(),
            rule().model_copy(update={"effective_to": date(2026, 6, 2)}),
            activity(),
            "UTC",
            history,
        )
    with pytest.raises(ValueError, match="review"):
        cost_capped_daily_overtime(
            release(),
            rule().model_copy(update={"reviewed": False}),
            activity(),
            "UTC",
            history,
        )


def test_capped_overtime_rejects_bundled_salary() -> None:
    """A cap cannot recover the ordinary base from composite pay."""
    original = release()
    salary, hours = original.conditions
    bundled = salary.model_copy(update={"included_components": ("shift",)})
    composite = original.model_copy(update={"conditions": (bundled, hours)})
    with pytest.raises(ValueError, match="salary without bundled components"):
        cost_capped_daily_overtime(
            composite,
            rule(),
            activity(),
            "UTC",
            DailyHistory(prior_hours=Decimal(0), complete=True),
        )


def test_daily_cap_changes_at_midnight_with_separate_history() -> None:
    """Price each local day with its own cap and daily overtime history."""
    midnight = datetime(2026, 6, 3, tzinfo=UTC)
    before = activity().model_copy(
        update={
            "starts_at": midnight - timedelta(hours=1),
            "ends_at": midnight,
        },
    )
    after = activity().model_copy(
        update={
            "starts_at": midnight,
            "ends_at": midnight + timedelta(hours=1),
        },
    )
    old_cap = rule().model_copy(update={"effective_to": midnight.date()})
    new_cap = rule("45").model_copy(update={"effective_from": midnight.date()})
    prices = release()
    first = cost_capped_daily_overtime(
        prices,
        old_cap,
        before,
        "UTC",
        DailyHistory(prior_hours=Decimal(3), complete=True),
    )
    second = cost_capped_daily_overtime(
        prices,
        new_cap,
        after,
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    assert_that(first.total == Fraction(80))
    assert_that(second.total == Fraction(135, 2))
    overnight = before.model_copy(update={"ends_at": after.ends_at})
    with pytest.raises(ValueError, match="cannot span local calendar dates"):
        cost_capped_daily_overtime(
            prices,
            old_cap,
            overnight,
            "UTC",
            DailyHistory(prior_hours=Decimal(3), complete=True),
        )


@pytest.mark.parametrize(("multiplier", "cash"), [("0", 0), ("1.5", 240)])
def test_agreed_time_off_separates_credit_and_cash(multiplier: str, cash: int) -> None:
    """Preserve four credited hours and replace salary with explicit cash."""
    reviewed = rule().model_copy(
        update={"time_off_cash_multiplier": Decimal(multiplier)},
    )
    result = cost_capped_daily_overtime(
        release(),
        reviewed,
        activity(),
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    assert_that(result.time_off_hours == Fraction(4))
    assert_that(result.time_off_cash == Fraction(cash))
    assert_that(result.total == Fraction(cash))
    assert_that(result.adjustments[0].adjustment == Fraction(cash - 200))


def test_flat_holiday_cash_replaces_precounted_salary() -> None:
    """Apply the supplied holiday tier to all four authorised hours."""
    holiday = rule().model_copy(
        update={
            "tiers": (
                DailyTier(starts_at_hours=Decimal("0.00"), multiplier=Decimal("2.5")),
            ),
        },
    )
    result = cost_capped_daily_overtime(
        release(),
        holiday,
        activity(),
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    assert_that(result.total == Fraction(400))
    assert_that(result.adjustments[0].adjustment == Fraction(200))
    assert_that(result.time_off_hours == 0)

    history = DailyHistory(
        prior_hours=Decimal(0),
        complete=True,
        flat_cash_payable_hours=Decimal("4.25"),
    )
    rounded = cost_capped_daily_overtime(release(), holiday, activity(), "UTC", history)
    assert_that(rounded.total == Fraction(425))
    assert_that(rounded.adjustments[0].adjustment == Fraction(225))
    assert_that(rounded.adjustments[0].tier_start.as_tuple() == Decimal(0).as_tuple())
    with pytest.raises(ValueError, match="require a single tier"):
        cost_capped_daily_overtime(release(), rule(), activity(), "UTC", history)


def test_reviewed_time_off_payable_hours_preserve_worked_credit() -> None:
    """Price reviewed cash hours without altering the worked interval."""
    worked = timedelta(hours=4, minutes=8)
    original = activity()
    shift = original.model_copy(update={"ends_at": original.starts_at + worked})
    payable = quarter_hour_cash_duration(worked)
    history = DailyHistory(
        prior_hours=Decimal(0),
        complete=True,
        time_off_payable_hours=Decimal(payable // timedelta(minutes=15)) / 4,
    )
    reviewed = rule().model_copy(update={"time_off_cash_multiplier": Decimal("1.5")})
    result = cost_capped_daily_overtime(release(), reviewed, shift, "UTC", history)
    assert_that(result.time_off_hours == Fraction(62, 15))
    assert_that(result.time_off_cash == Fraction(255))
    assert_that(result.adjustments[0].adjustment == Fraction(145, 3))
    with pytest.raises(ValueError, match="require a time-off rule"):
        cost_capped_daily_overtime(release(), rule(), shift, "UTC", history)


def test_reviewed_cash_hours_replace_salary_across_two_tiers() -> None:
    """Four hours and eight minutes stay in the base and allowance ledger."""
    original = activity()
    worked = timedelta(hours=4, minutes=8)
    shift = original.model_copy(update={"ends_at": original.starts_at + worked})
    prices = release()
    prices = prices.model_copy(
        update={
            "conditions": (
                *prices.conditions,
                condition("allowance", "fixed_annual", "2000", "AUD/year"),
            ),
        },
    )
    history = DailyHistory.model_validate_json(
        """
        {
          "prior_hours": "0",
          "complete": true,
          "tiered_cash_payable_hours": [
            {"starts_at_hours": "0", "payable_hours": "3"},
            {"starts_at_hours": "3", "payable_hours": "1.25"}
          ]
        }
        """,
    )
    result = cost_capped_daily_overtime(prices, rule(), shift, "UTC", history)
    assert_that(quarter_hour_cash_duration(worked) == timedelta(hours=4, minutes=15))
    assert_that(result.base.segments[0].ends_at == shift.ends_at)
    assert_that(
        Fraction(result.base.exact_total_numerator, result.base.exact_total_denominator)
        == Fraction(1054, 5),
    )
    assert_that(
        [row.hours for row in result.adjustments] == [Fraction(3), Fraction(5, 4)],
    )
    assert_that(
        [row.adjustment for row in result.adjustments]
        == [Fraction(30), Fraction(130, 3)],
    )
    assert_that(result.total == Fraction(280) + Fraction(62, 15))


def test_zero_payable_cash_keeps_original_work_and_prior_tier() -> None:
    """An explicit zero removes counted salary while retaining twenty worked minutes."""
    original = activity()
    shift = original.model_copy(
        update={"ends_at": original.starts_at + timedelta(minutes=20)},
    )
    history = DailyHistory(
        prior_hours=Decimal(3),
        complete=True,
        tiered_cash_payable_hours=(
            TierCashHours(starts_at_hours=Decimal(0), payable_hours=Decimal(0)),
            TierCashHours(starts_at_hours=Decimal(3), payable_hours=Decimal(0)),
        ),
    )
    result = cost_capped_daily_overtime(release(), rule(), shift, "UTC", history)
    assert_that(result.base.segments[0].ends_at == shift.ends_at)
    assert_that(result.prior_overtime_hours == Decimal(3))
    assert_that([row.adjustment for row in result.adjustments] == [0, Fraction(-50, 3)])
    assert_that(result.total == 0)


@pytest.mark.parametrize("thresholds", [(0,), (3, 0), (0, 0)])
def test_reviewed_cash_hours_match_all_tiers_in_order(
    thresholds: tuple[int, ...],
) -> None:
    """Omitted, reversed and duplicate tier identities cannot price the request."""
    history = DailyHistory(
        prior_hours=Decimal(0),
        complete=True,
        tiered_cash_payable_hours=tuple(
            TierCashHours(starts_at_hours=Decimal(start), payable_hours=Decimal(1))
            for start in thresholds
        ),
    )
    with pytest.raises(ValueError, match="match the daily tier thresholds"):
        cost_capped_daily_overtime(release(), rule(), activity(), "UTC", history)


def test_tiered_cash_hours_cannot_mix_with_flat_cash_or_time_off() -> None:
    """Independent cash elections cannot be combined in one calculation."""
    history = DailyHistory(
        prior_hours=Decimal(0),
        complete=True,
        tiered_cash_payable_hours=(
            TierCashHours(starts_at_hours=Decimal(0), payable_hours=Decimal(3)),
            TierCashHours(starts_at_hours=Decimal(3), payable_hours=Decimal(1)),
        ),
    )
    flat = history.model_copy(update={"flat_cash_payable_hours": Decimal(4)})
    with pytest.raises(ValueError, match="either flat or tiered"):
        cost_capped_daily_overtime(release(), rule(), activity(), "UTC", flat)
    time_off = rule().model_copy(update={"time_off_cash_multiplier": Decimal("1.5")})
    with pytest.raises(ValueError, match="cannot apply to a time-off rule"):
        cost_capped_daily_overtime(release(), time_off, activity(), "UTC", history)


@pytest.mark.parametrize(("worked", "payable"), [(29, 0), (30, 30), (37, 30), (38, 45)])
def test_cash_duration_checks_work_minimum_before_rounding(
    worked: int,
    payable: int,
) -> None:
    """A rounded-up duration cannot satisfy the actual-work minimum."""
    assert_that(
        quarter_hour_cash_duration(timedelta(minutes=worked))
        == timedelta(minutes=payable),
    )


def test_cash_duration_rejects_unresolved_midpoint() -> None:
    """Do not infer a tie direction."""
    with pytest.raises(ValueError, match="midpoint"):
        quarter_hour_cash_duration(timedelta(minutes=37, seconds=30))
