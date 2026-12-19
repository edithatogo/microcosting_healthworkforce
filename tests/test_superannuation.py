# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check general contributions on locally dated fictional payments."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

import pytest

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.period_contributions import (
    ContributionPayment,
    ContributionPeriod,
    cost_contribution_payments,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_costing import release
from tests.test_source_registry import source
lazy from microcosting_healthworkforce.costing import CostRelease

if TYPE_CHECKING:
    from microcosting_healthworkforce.superannuation import (
        EarningsBasis,
        GeneralSuperannuationSchedule,
    )

_ZONE = ZoneInfo("Australia/Brisbane")
_JULY = datetime(2026, 7, 1, tzinfo=_ZONE)
_APRIL = datetime(2026, 4, 1, tzinfo=_ZONE)
_BASES: dict[EarningsBasis, tuple[str, ...]] = {
    "ordinary_time_earnings": ("salary",),
    "qualifying_earnings": ("salary", "extra"),
}


def _schedule() -> GeneralSuperannuationSchedule:
    data = (
        Path(__file__).resolve().parents[1]
        / "conductor/reviews/workforce-national-award-source-rates.json"
    )
    terms = PublishedWageCandidates.model_validate_json(
        data.read_bytes(),
    ).superannuation
    if terms is None:
        pytest.fail("Missing general rates")
    return terms.commonwealth


def _prices(schedule: GeneralSuperannuationSchedule) -> CostRelease:
    held = schedule.rates_source
    scoped = source(
        source_id=held.source_id,
        sha256=held.sha256,
        verified_through=date(2027, 7, 1),
    )
    prices = release()
    return prices.model_copy(
        update={
            "sources": SourceRegistry(records=(source(), scoped)),
            "rates": tuple(
                rate.model_copy(update={"local_timezone": _ZONE.key})
                for rate in prices.rates
            ),
        },
    )


def _period() -> ContributionPeriod:
    return ContributionPeriod(
        period_id="fictional",
        resource_id="staff",
        allocation_id="role",
        starts_at=_APRIL - timedelta(hours=1),
        ends_at=datetime(2026, 10, 2, tzinfo=_ZONE),
        earnings_complete=True,
    )


def _pay(
    key: str,
    at: datetime,
    amount: int,
    component: str = "salary",
) -> ContributionPayment:
    return ContributionPayment(
        payment_id=key,
        resource_id="staff",
        allocation_id="role",
        paid_at=at.astimezone(UTC),
        amount=Decimal(amount),
        component=component,
        evidence="Synthetic payroll",
    )


def test_windows_use_local_payday_and_change_basis() -> None:
    """Reset in April and July, then keep October inside the annual cap."""
    schedule = _schedule()
    payments = (
        _pay("oct", datetime(2026, 10, 1, tzinfo=_ZONE), 200),
        _pay("july", _JULY, 270800, "extra").model_copy(
            update={"earned_from": date(2026, 6, 1), "earned_to": date(2026, 7, 1)},
        ),
        _pay("june", _JULY - timedelta(microseconds=1), 100, "extra"),
        _pay("apr", _APRIL, 63000),
        _pay("mar", _APRIL - timedelta(microseconds=1), 200),
    )
    parts = schedule.cost_payments(
        _prices(schedule),
        _period(),
        payments,
        components_by_basis=_BASES,
        prior_eligible_earnings=Decimal(62450),
    )
    assert_that([p.period.ends_at for p in parts] == [_APRIL, _JULY, _period().ends_at])
    assert_that([p.contribution for p in parts] == [6, 7500, Fraction(162498, 5)])
    assert_that(
        [r.eligible_base for p in parts for r in p.rows] == [50, 62500, 270800, 30],
    )
    assert_that(
        [p for part in parts for p in part.payments] == list(reversed(payments)),
    )


def test_no_postings_still_need_coverage() -> None:
    """Preserve empty windows and refuse a missing new basis."""
    schedule = _schedule()
    prices = _prices(schedule)
    parts = schedule.cost_payments(
        prices,
        _period(),
        (),
        components_by_basis=_BASES,
        prior_eligible_earnings=Decimal(0),
    )
    assert_that([p.contribution for p in parts] == [0, 0, 0])
    with pytest.raises(ValueError, match="qualifying_earnings"):
        schedule.cost_payments(
            prices,
            _period(),
            (),
            components_by_basis={"ordinary_time_earnings": ("salary",)},
            prior_eligible_earnings=Decimal(0),
        )


@pytest.mark.parametrize(
    ("payments", "error"),
    [
        ((_pay("same", _APRIL, 1), _pay(" same ", _JULY, 2)), "Duplicate"),
        ((_pay("early", _period().starts_at - timedelta(microseconds=1), 1),), "scope"),
        ((_pay("late", _period().ends_at, 1),), "scope"),
        ((_pay("padded", _APRIL, 1, " salary "),), "scope"),
        ((_pay("reposted", _APRIL, 1, "superannuation"),), "scope"),
    ],
)
def test_invalid_postings_fail_before_returning_any_ledger(
    payments: tuple[ContributionPayment, ...],
    error: str,
) -> None:
    """Validate the entire batch across all windows before using any results."""
    schedule = _schedule()
    with pytest.raises(ValueError, match=error):
        schedule.cost_payments(
            _prices(schedule),
            _period(),
            payments,
            components_by_basis=_BASES,
            prior_eligible_earnings=Decimal(0),
        )


def test_single_window_matches_explicit_period() -> None:
    """Keep remittance and evidence and reject a spurious opening balance."""
    schedule = _schedule()
    prices = _prices(schedule)
    period = _period().model_copy(
        update={
            "starts_at": _APRIL,
            "ends_at": _JULY,
            "planned_remittance_at": _JULY + timedelta(days=2),
        },
    )
    payments = (_pay("salary", _APRIL, 500),)
    rule = schedule.contribution_rule(
        period,
        earnings_basis="ordinary_time_earnings",
        bases=("salary",),
        prior_eligible_earnings=Decimal(0),
        local_timezone=_ZONE.key,
    )
    expected = cost_contribution_payments(prices, period, rule, payments)
    assert_that(
        schedule.cost_payments(
            prices,
            period,
            payments,
            components_by_basis=_BASES,
            prior_eligible_earnings=Decimal(0),
        )
        == (expected,),
    )
    with pytest.raises(ValueError, match="trimmed bases"):
        schedule.cost_payments(
            prices,
            period,
            payments,
            components_by_basis={"ordinary_time_earnings": (" salary",)},
            prior_eligible_earnings=Decimal(0),
        )
    with pytest.raises(ValueError, match="consistent prior"):
        schedule.cost_payments(
            prices,
            period,
            payments,
            components_by_basis=_BASES,
            prior_eligible_earnings=Decimal(1),
        )


def test_require_coverage_for_entire_period() -> None:
    """Reject ambiguous local time, missing releases and missing annual terms."""
    schedule = _schedule()
    prices = _prices(schedule)
    period = _period().model_copy(
        update={"starts_at": datetime(2026, 1, 1, tzinfo=UTC)},
    )
    mixed = prices.model_copy(update={"rates": (release().rates[0], prices.rates[1])})
    old = schedule.model_copy(
        update={
            "rates": tuple(
                rate
                for rate in schedule.rates
                if rate.financial_year_end <= _JULY.date()
            ),
        },
    )
    for terms, rates, error in (
        (schedule, mixed, "single local timezone"),
        (schedule, release(), "source"),
        (old, prices, "published dated"),
    ):
        with pytest.raises(ValueError, match=error):
            terms.cost_payments(
                rates,
                period,
                (),
                components_by_basis=_BASES,
                prior_eligible_earnings=Decimal(0),
            )
