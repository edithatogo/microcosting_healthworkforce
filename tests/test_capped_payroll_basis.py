# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify capped overtime against an explicitly reviewed payroll basis."""

from decimal import Decimal
from fractions import Fraction
from hashlib import sha256

import pytest
from pydantic import TypeAdapter, ValidationError

from microcosting_healthworkforce.capped_overtime import (
    CappedOvertimeResult,
    DailyHistory,
    PayrollBasisReview,
    cost_capped_daily_overtime,
)
from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    PayrollSalaryDivisor,
)
from tests.checks import assert_that
from tests.test_capped_overtime import activity, rule
from tests.test_conditions import condition
from tests.test_roster_costing import release


def payroll_release(*, extras: bool = False) -> ConditionRelease:
    """Use an exact fictional salary divisor distinct from paid capacity."""
    original = release()
    salary, hours = original.conditions
    salary = salary.model_copy(
        update={
            "payroll_salary_divisor": PayrollSalaryDivisor(
                numerator=5947,
                denominator=3,
            ),
        },
    )
    extra = (
        (
            condition("allowance", "fixed_annual", "2000", "AUD/year"),
            condition("loading", "salary_fraction", "0.1", "fraction"),
        )
        if extras
        else ()
    )
    return ConditionRelease.model_validate(
        original.model_dump()
        | {
            "conditions": (salary, hours, *extra),
        },
    )


def test_legacy_rule_and_result_bytes_remain_unchanged() -> None:
    """Existing no-divisor inputs retain their original serialised form."""
    original = rule()
    result = cost_capped_daily_overtime(
        release(),
        original,
        activity(),
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    assert_that(
        sha256(original.model_dump_json().encode()).hexdigest()
        == "04f697d77176909523b1a6127c73371ad51a92e36a7d98c8e3d514470f67f013",
    )
    encoded = TypeAdapter(CappedOvertimeResult).dump_json(result)
    assert_that(
        sha256(encoded).hexdigest()
        == "7d6e5a97cfcb012c4b40353cb3a680f12dde33186b88397ab0ca54e7a7b94854",
    )


def test_reviewed_divisor_pricing_keeps_other_components_once() -> None:
    """The cap replaces only salary and the full rational basis is retained."""
    prices = payroll_release(extras=True)
    review = PayrollBasisReview(
        release_sha256=release_sha256(prices),
        evidence="Fictional cap and salary basis reviewed",
    )
    selected = rule().model_copy(update={"payroll_basis_review": review})
    result = cost_capped_daily_overtime(
        prices,
        selected,
        activity(),
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    assert_that(result.effective_salary_basis == Fraction(40))
    assert_that(result.total == Fraction(264) + Fraction(120000, 5947))
    assert_that(result.rule.payroll_basis_review == review)


def test_reviewed_uncapped_and_time_off_use_same_payroll_basis() -> None:
    """Cash and time-off selections count the original salary only once."""
    prices = payroll_release()
    review = PayrollBasisReview(
        release_sha256=release_sha256(prices),
        evidence="Fictional review",
    )
    reviewed = rule("100").model_copy(update={"payroll_basis_review": review})
    history = DailyHistory(prior_hours=Decimal(0), complete=True)
    normal = cost_capped_daily_overtime(prices, reviewed, activity(1), "UTC", history)
    assert_that(normal.effective_salary_basis == Fraction(300000, 5947))
    assert_that(normal.total == Fraction(450000, 5947))
    time_off = reviewed.model_copy(
        update={
            "time_off_cash_multiplier": Decimal(1),
            "salary_cap_hourly": Decimal(40),
        },
    )
    result = cost_capped_daily_overtime(prices, time_off, activity(1), "UTC", history)
    assert_that(result.total == Fraction(40))
    assert_that(
        result.time_off_hours == Fraction(1) and result.time_off_cash == Fraction(40),
    )


def test_payroll_basis_review_is_required_and_cannot_be_forged() -> None:
    """Missing, blank or incompatible review cannot select a salary basis."""
    history = DailyHistory(prior_hours=Decimal(0), complete=True)
    prices = payroll_release()
    with pytest.raises(ValueError, match="reviewed payroll"):
        cost_capped_daily_overtime(prices, rule(), activity(1), "UTC", history)
    valid = PayrollBasisReview(
        release_sha256=release_sha256(prices),
        evidence="Fictional review",
    )
    blank = rule().model_copy(
        update={"payroll_basis_review": valid.model_copy(update={"evidence": " "})},
    )
    with pytest.raises(ValidationError, match="review"):
        cost_capped_daily_overtime(prices, blank, activity(1), "UTC", history)
    reviewed = rule().model_copy(update={"payroll_basis_review": valid})
    with pytest.raises(ValueError, match="divisor"):
        cost_capped_daily_overtime(release(), reviewed, activity(1), "UTC", history)
    salary, hours = prices.conditions
    changed = prices.model_copy(
        update={
            "conditions": (salary.model_copy(update={"value": Decimal(120000)}), hours),
        },
    )
    with pytest.raises(ValueError, match="does not match"):
        cost_capped_daily_overtime(changed, reviewed, activity(1), "UTC", history)
