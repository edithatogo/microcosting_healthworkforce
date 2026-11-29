# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare the installed exact ledger with the dated workforce entry point."""

from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

import pytest

from microcosting_healthworkforce.costing import (
    CostRelease,
    RatePeriod,
    cost_dated_quantities,
)
from microcosting_healthworkforce.dapane_adapter import (
    DapaneDatedPolicy,
    evaluate_dated_dapane,
)
from microcosting_healthworkforce.roster_costing import cost_overtime_period
from tests.checks import assert_that
from tests.test_costing import release
from tests.test_dated_quantities import quantity
from tests.test_roster_costing import award_fortnight_example

POLICY = DapaneDatedPolicy("synthetic-dated-wages", date(2026, 8, 1), 2026)


def test_dated_costs_use_exact_native_lines_across_an_intraday_boundary() -> None:
    """One declared hour over three elapsed hours splits into thirds."""
    pytest.importorskip(
        "dapane",
        reason="Native Dapane is an optional installed consumer",
    )
    rates = release()
    exposure = quantity()
    exposure = exposure.model_copy(
        update={"ends_at": exposure.ends_at + timedelta(hours=1)},
    )
    native, report = evaluate_dated_dapane(rates, (exposure,), POLICY)
    legacy = cost_dated_quantities(rates, (exposure,))
    assert_that(native == legacy)
    total = native.ledger
    assert_that(
        Fraction(total.exact_total_numerator, total.exact_total_denominator)
        == Fraction(190, 3),
    )
    assert_that(
        [(row.exact_hours_numerator, row.exact_hours_denominator) for row in total.rows]
        == [(1, 3), (2, 3)],
    )
    totals = report["totals"]
    assert_that(isinstance(totals, dict))
    if isinstance(totals, dict):
        assert_that(totals["rounded"] == "63.33")


def test_dated_costs_preserve_uncovered_rate_error() -> None:
    """The provider rejects an uncovered segment before calling the kernel."""
    rates = release()
    gap = rates.model_copy(update={"rates": (rates.rates[0],)})
    with pytest.raises(ValueError, match="No rate coverage"):
        evaluate_dated_dapane(gap, (quantity(),), POLICY)


def test_dated_costs_match_the_source_backed_roster_threshold() -> None:
    """Compare the provider's threshold with an independently declared rate split."""
    pytest.importorskip(
        "dapane",
        reason="Native Dapane is an optional installed consumer",
    )
    conditions, period, rule, activity = award_fortnight_example()
    timezone = "Australia/Brisbane"
    roster = cost_overtime_period(conditions, period, rule, (activity,), timezone)

    wage = conditions.sources.records[0]
    boundary = activity.starts_at + timedelta(minutes=30)
    ordinary = RatePeriod(
        rate_id="ordinary",
        resource_id=activity.resource_id,
        jurisdiction=conditions.jurisdiction,
        employer=conditions.employer,
        classification=conditions.classification,
        starts_at=activity.starts_at,
        ends_at=boundary,
        local_timezone=timezone,
        components={"salary": Decimal("25.74")},
        source_id=wage.source_id,
        source_sha256=wage.sha256 or "",
        citation="PR786565 part A items 1 and 14",
        reviewed=True,
    )
    overtime = ordinary.model_copy(
        update={
            "rate_id": "first-overtime",
            "starts_at": boundary,
            "ends_at": activity.ends_at,
            "components": {
                "salary": Decimal("25.74"),
                "overtime_premium": Decimal("12.87"),
            },
        },
    )
    selected = CostRelease(
        release_id="ma000027-fortnight-example",
        method_id="flat_hourly_v1",
        currency="AUD",
        sources=conditions.sources,
        rates=(ordinary, overtime),
    )
    exposure = quantity().model_copy(
        update={
            "resource_id": activity.resource_id,
            "starts_at": activity.starts_at,
            "ends_at": activity.ends_at,
            "hours": Decimal("1.5"),
        },
    )
    policy = DapaneDatedPolicy("ma000027-fortnight-example", date(2026, 11, 29), 2025)
    native, _ = evaluate_dated_dapane(selected, (exposure,), policy)
    assert_that(
        [row.hours for row in native.ledger.rows] == [Decimal("0.5"), Decimal(1)],
    )
    assert_that(
        native.ledger.components
        == {"salary": Decimal("38.61"), "overtime_premium": Decimal("12.87")},
    )
    assert_that(native.ledger.total == roster.total == Decimal("51.48"))
