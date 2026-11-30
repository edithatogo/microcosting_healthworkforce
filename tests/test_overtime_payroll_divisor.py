# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Overtime composes the declared payroll salary basis with other components."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    PayrollSalaryDivisor,
)
from microcosting_healthworkforce.conditions_cli import RosterRequest, main
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.roster_costing import cost_overtime_period
from microcosting_healthworkforce.rule_interaction import (
    InteractionRules,
    cost_minimum_with_overtime,
)
from microcosting_healthworkforce.tiered_overtime import (
    OvertimeTier,
    TieredOvertimeRule,
    cost_tiered_overtime,
)
from tests.checks import assert_that
from tests.test_conditions import condition
from tests.test_minimum_engagement import rule as minimum_rule
from tests.test_roster_costing import period, release, rule


def payroll_release(divisor: PayrollSalaryDivisor) -> ConditionRelease:
    """Use independently declared payroll and paid-hour salary denominators."""
    base = release()
    salary, paid_hours = base.conditions
    return base.model_copy(
        update={
            "conditions": (
                salary.model_copy(update={"payroll_salary_divisor": divisor}),
                paid_hours,
                condition("allowance", "fixed_annual", "2000", "AUD/year"),
                condition("super", "salary_fraction", "0.1", "fraction"),
            ),
        },
    )


def shift(hours: int) -> Activity:
    """Make an ordinary synthetic shift in the declared overtime period."""
    start = datetime(2026, 6, 2, 9, tzinfo=UTC)
    return Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=hours),
        resources=Decimal(1),
    )


@pytest.mark.parametrize(
    ("numerator", "denominator"),
    [(2500, 1), (5947, 3)],
)
def test_cumulative_overtime_uses_declared_payroll_salary_rate(
    numerator: int,
    denominator: int,
) -> None:
    """One ordinary and one overtime hour share a salary base, not allowance."""
    divisor = PayrollSalaryDivisor(numerator=numerator, denominator=denominator)
    result = cost_overtime_period(
        payroll_release(divisor),
        period(),
        rule(),
        (shift(2),),
        "UTC",
    )
    salary_rate = Fraction(100000 * denominator, numerator)
    expected = 2 * (salary_rate + Fraction(1) + salary_rate / 10) + salary_rate / 2
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == expected,
    )
    assert_that(
        Fraction(result.exact_premium_numerator, result.exact_premium_denominator)
        == salary_rate / 2,
    )
    assert_that(result.ordinary_hours == result.overtime_hours == Decimal(1))
    assert_that(result.method_id == "cumulative_salary_overtime_v2")


def test_cumulative_without_payroll_divisor_keeps_original_method() -> None:
    """Previously supported annual-hour inputs keep their method and amount."""
    result = cost_overtime_period(release(), period(), rule(), (shift(2),), "UTC")
    assert_that(result.total == Decimal(125))
    assert_that(result.method_id == "cumulative_salary_overtime_v1")


def test_tiered_overtime_uses_same_payroll_basis_at_each_threshold() -> None:
    """At $40/hour, two cumulative tiers add $60 and $20 to $180 base."""
    current = TieredOvertimeRule(
        rule_id="synthetic-tiers",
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
    result = cost_tiered_overtime(
        payroll_release(PayrollSalaryDivisor(numerator=2500, denominator=1)),
        period(),
        current,
        (shift(4),),
        "UTC",
    )
    assert_that(result.base_cost == Decimal(180))
    assert_that([item.premium for item in result.tiers] == [Decimal(60), Decimal(20)])
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(260),
    )
    assert_that(result.method_id == "cumulative_salary_overtime_tiers_v2")
    original = cost_tiered_overtime(release(), period(), current, (shift(4),), "UTC")
    assert_that(original.total == Decimal(300))
    assert_that(original.method_id == "cumulative_salary_overtime_tiers_v1")


def test_overtime_uses_divisor_effective_at_local_day_boundary() -> None:
    """A changed divisor applies to the overtime half of an overnight shift."""
    current = payroll_release(PayrollSalaryDivisor(numerator=2500, denominator=1))
    salary, *other_conditions = current.conditions
    boundary = date(2026, 6, 3)
    later = salary.model_copy(
        update={
            "condition_id": "later-salary",
            "effective_from": boundary,
            "payroll_salary_divisor": PayrollSalaryDivisor(
                numerator=2000,
                denominator=1,
            ),
        },
    )
    current = current.model_copy(
        update={
            "conditions": (
                salary.model_copy(update={"effective_to": boundary}),
                later,
                *other_conditions,
            ),
        },
    )
    start = datetime(2026, 6, 2, 13, 30, tzinfo=UTC)
    activity = shift(1).model_copy(
        update={"starts_at": start, "ends_at": start + timedelta(hours=1)},
    )
    history = period().model_copy(
        update={"history_through": start, "prior_hours": Decimal("39.5")},
    )
    result = cost_overtime_period(
        current,
        history,
        rule(),
        (activity,),
        "Australia/Brisbane",
    )
    assert_that(
        [row.condition_ids for row in result.rows]
        == [
            ("salary", "hours", "allowance", "super"),
            ("later-salary", "hours", "allowance", "super"),
        ],
    )
    assert_that(result.overtime_hours == Decimal("0.5"))
    assert_that(result.rows[1].overtime_increment == Decimal("12.5"))
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(63),
    )


def test_minimum_and_overtime_use_same_declared_salary_rate() -> None:
    """Three guaranteed salary hours plus one worked premium total $145."""
    overtime = rule().model_copy(update={"threshold_hours": Decimal(0)})
    interaction = InteractionRules(
        method="worked_overtime_ordinary_minimum_v1",
        minimum=minimum_rule(),
        overtime=overtime,
        rule_id="synthetic-interaction",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic interaction clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
    )
    result = cost_minimum_with_overtime(
        payroll_release(PayrollSalaryDivisor(numerator=2500, denominator=1)),
        period(),
        interaction,
        shift(1),
        "UTC",
    )
    assert_that(result.minimum_total == Decimal(125))
    assert_that(result.overtime_increment == Decimal(20))
    assert_that(result.overtime_result.method_id == "cumulative_salary_overtime_v2")
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(145),
    )


def test_roster_cli_retains_rational_payroll_overtime(tmp_path: Path) -> None:
    """A serialized reviewed release carries the divisor into the public CLI."""
    current = payroll_release(PayrollSalaryDivisor(numerator=5947, denominator=3))
    roster = RosterRequest(
        period=period(),
        rule=rule(),
        activities=(shift(2),),
        timezone="UTC",
    )
    release_path = tmp_path / "release.json"
    roster_path = tmp_path / "roster.json"
    result_path = tmp_path / "result.json"
    release_path.write_text(current.model_dump_json(), encoding="utf-8")
    roster_path.write_text(roster.model_dump_json(), encoding="utf-8")
    assert_that(
        main(
            [
                "--release",
                str(release_path),
                "--roster",
                str(roster_path),
                "--output",
                str(result_path),
            ],
        )
        == 0,
    )
    result = json.loads(result_path.read_text(encoding="utf-8"))
    expected = Fraction(27, 10) * Fraction(300000, 5947) + 2
    assert_that(
        Fraction(result["exact_total_numerator"], result["exact_total_denominator"])
        == expected,
    )
    assert_that(result["rows"][0]["rule_id"] == "synthetic-overtime")
    assert_that(result["method_id"] == "cumulative_salary_overtime_v2")
