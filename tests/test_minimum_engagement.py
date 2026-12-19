# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Minimum engagement scenarios require explicit component selection."""

from datetime import UTC, date, datetime
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce import minimum_engagement as minimum
from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.minimum_engagement import (
    MinimumEngagementRule,
    cost_minimum_engagement,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes_cli import HourlyMinimumRun, main
from tests.checks import assert_that
from tests.test_conditions import condition
from tests.test_source_registry import source
from tests.test_unit_quotes import quote, release


def example_release() -> ConditionRelease:
    """Build a synthetic salary and allowance release."""
    return ConditionRelease(
        release_id="example",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", "100000", "AUD/year"),
            condition("hours", "paid_hours", "2000", "hours/year"),
            condition("allowance", "fixed_annual", "2000", "AUD/year"),
        ),
    )


def rule() -> MinimumEngagementRule:
    """Use a synthetic three-hour minimum applying to salary only."""
    return MinimumEngagementRule(
        rule_id="minimum",
        minimum_hours=Decimal(3),
        included_components=("salary",),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
        eligibility_confirmed=True,
    )


def test_only_selected_components_are_paid_for_guaranteed_extra_time() -> None:
    """Two hours salary plus allowance, with one extra salary hour, total $152."""
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 11, tzinfo=UTC),
        resources=Decimal(1),
    )
    result = cost_minimum_engagement(example_release(), rule(), activity, "UTC")
    assert_that(result.worked_cost == Decimal(102))
    assert_that(result.minimum_increment == Decimal(50))
    assert_that(result.total == Decimal(152))


def test_unknown_components_and_unconfirmed_eligibility_fail() -> None:
    """Unsupported scope is rejected instead of applying a default."""
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 11, tzinfo=UTC),
        resources=Decimal(1),
    )
    with pytest.raises(ValueError, match="component"):
        cost_minimum_engagement(
            example_release(),
            rule().model_copy(update={"included_components": ("unknown",)}),
            activity,
            "UTC",
        )
    with pytest.raises(ValueError, match="eligibility"):
        cost_minimum_engagement(
            example_release(),
            rule().model_copy(update={"eligibility_confirmed": False}),
            activity,
            "UTC",
        )


def test_longer_activity_is_not_topped_up_and_cross_day_is_rejected() -> None:
    """No minimum applies beyond worked time, and date boundaries are explicit."""
    activity = Activity(
        activity_id="long",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 13, tzinfo=UTC),
        resources=Decimal(1),
    )
    result = cost_minimum_engagement(example_release(), rule(), activity, "UTC")
    assert_that(result.minimum_increment == Decimal(0))
    assert_that(result.total == Decimal(204))
    overnight = activity.model_copy(
        update={
            "starts_at": datetime(2026, 6, 2, 23, tzinfo=UTC),
            "ends_at": datetime(2026, 6, 3, 1, tzinfo=UTC),
        },
    )
    with pytest.raises(ValueError, match="calendar dates"):
        cost_minimum_engagement(example_release(), rule(), overnight, "UTC")


def test_minimum_engagement_retains_exact_fractional_worked_hours() -> None:
    """A one-hour salary-only minimum is exact after twenty minutes of work."""
    activity = Activity(
        activity_id="short",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 9, 20, tzinfo=UTC),
        resources=Decimal(1),
    )
    chosen = rule().model_copy(update={"minimum_hours": Decimal(1)})
    result = cost_minimum_engagement(example_release(), chosen, activity, "UTC")
    # Salary is paid for one hour and the hourly allowance for twenty minutes.
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(151, 3),
    )


def test_minimum_projects_the_exact_top_up_and_total() -> None:
    """A three-hour minimum at 100/3 per hour costs exactly 100."""
    release = example_release().model_copy(
        update={
            "conditions": (
                condition("salary", "salary", "100", "AUD/year"),
                condition("hours", "paid_hours", "3", "hours/year"),
            ),
        },
    )
    activity = Activity(
        activity_id="one-hour",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 10, tzinfo=UTC),
        resources=Decimal(1),
    )
    with localcontext() as context:
        context.prec = 6
        result = cost_minimum_engagement(release, rule(), activity, "UTC")
    assert_that(result.worked_cost == Decimal("33.3333"))
    assert_that(result.minimum_increment == Decimal("66.6667"))
    assert_that(result.total == Decimal(100))
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(100),
    )


def hourly_request(hours: str = "3") -> minimum.HourlyMinimumRequest:
    """One short engagement at an already loaded hourly cash rate."""
    return minimum.HourlyMinimumRequest(
        mode="hourly_minimum",
        timezone="Australia/Sydney",
        activity=Activity(
            activity_id="teaching",
            resource_id="casual",
            starts_at=datetime(2026, 6, 1, 23, tzinfo=UTC),
            ends_at=datetime(2026, 6, 2, 1, 30, tzinfo=UTC),
            resources=Decimal(1),
        ),
        quote_id="period-1",
        rule=rule().model_copy(update={"minimum_hours": Decimal(hours)}),
        quantity_kind="observed_use",
        basis="Fictional attendance",
    )


def test_hourly_quote_minimum_preserves_work_and_loaded_cash() -> None:
    """The rate includes loading and any guarantee is separate from use."""
    rates = release(quote(unit="hour", component="salary", amount=Decimal("75.68")))
    result = minimum.price_hourly_minimum(rates, hourly_request())
    worked, extra = result.rows
    assert_that(worked.quantity.valued_on == date(2026, 6, 2))
    assert_that(worked.quantity.quantity == Fraction(5, 2))
    assert_that(worked.quantity.quantity_kind == "observed_use")
    assert_that(extra.quantity.quantity == Fraction(1, 2))
    assert_that(extra.quantity.quantity_kind == "analyst_assumption")
    assert_that(result.total == Fraction("227.04"))
    shorter = minimum.price_hourly_minimum(rates, hourly_request("1"))
    assert_that(shorter.rows == (worked,))
    assert_that(shorter.total == Fraction("189.20"))


def test_hourly_quote_minimum_requires_hourly_rate_and_covered_component() -> None:
    """Require exactly one hourly component explicitly selected for the minimum."""
    case = hourly_request()
    with pytest.raises(ValueError, match="unit"):
        minimum.price_hourly_minimum(release(), case)
    with pytest.raises(ValueError, match="component"):
        minimum.price_hourly_minimum(release(quote(unit="hour")), case)


def test_hourly_engagement_cli_keeps_rule_and_rejects_unconfirmed_input(
    tmp_path: Path,
) -> None:
    """A quote alone cannot establish a minimum and failures create no output."""
    rates = release(quote(unit="hour", component="salary", amount=Decimal("75.68")))
    release_path = tmp_path / "rates.json"
    request_path = tmp_path / "request.json"
    output = tmp_path / "cost.json"
    release_path.write_text(rates.model_dump_json())
    args = [
        "--release",
        str(release_path),
        "--request",
        str(request_path),
        "--output",
        str(output),
    ]
    case = hourly_request()
    for update in (
        {"timezone": "Unknown/Zone"},
        {"rule": case.rule.model_copy(update={"eligibility_confirmed": False})},
        {"rule": case.rule.model_copy(update={"source_sha256": "d" * 64})},
        {"activity": case.activity.model_copy(update={"resources": Decimal(2)})},
    ):
        request_path.write_text(case.model_copy(update=update).model_dump_json())
        with pytest.raises(SystemExit, match="2"):
            main(args)
        assert_that(not output.exists())
    request_path.write_text(case.model_dump_json())
    assert_that(main(args) == 0)
    run = TypeAdapter(HourlyMinimumRun).validate_json(output.read_bytes())
    assert_that(run.request == case)
    assert_that(run.request_sha256 == sha256(request_path.read_bytes()).hexdigest())
    assert_that(run.result.total == Fraction("227.04"))
