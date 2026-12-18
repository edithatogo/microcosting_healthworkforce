# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise fictional NSW nursing availability and telephone counselling."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from zoneinfo import ZoneInfo
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.nsw_nursing_on_call import (
    NswNursingOnCallRequest,
    NswOnCallPeriod,
    price_nsw_nursing_on_call,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import NswNursingOnCallRun, main
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote, release
from tests.test_unit_quotes_cli import inputs

_SOURCE = "nsw-public-nurses-midwives-award-2025"
_DIGEST = "d90be88ba1f122e61025d56552be62ba4572295ee9c3482108d68c6bf8aeefc4"
_ZONE = ZoneInfo("Australia/Sydney")
_START = datetime(2026, 2, 2, tzinfo=_ZONE)


def _prices(digest: str = _DIGEST) -> UnitQuoteRelease:
    quotes = tuple(
        quote(
            quote_id=key,
            component=f"nsw-nursing-{suffix}",
            unit=unit,
            amount=Decimal(amount),
            source_id=_SOURCE,
            source_sha256=digest,
            ends_on=date(2026, 7, 1),
        )
        for key, suffix, unit, amount in (
            ("standard", "on-call-ordinary", "hour", "2.01"),
            ("off", "on-call-rdo", "hour", "4.02"),
            ("break", "on-call-meal", "break", "7.50"),
            ("base", "ordinary-hour", "hour", "25.17"),
        )
    )
    held = source(
        source_id=_SOURCE,
        sha256=digest,
        jurisdiction="NSW",
        kind="synthetic",
    )
    return UnitQuoteRelease.model_validate(
        dict(
            release(),
            quotes=quotes,
            jurisdiction="NSW",
            as_known_on=date(2026, 6, 1),
            sources=SourceRegistry(records=(held,)),
        ),
    )


def _period(**changes: object) -> NswOnCallPeriod:
    return NswOnCallPeriod.model_validate(
        {
            "period_id": "test",
            "starts_at": _START,
            "ends_at": _START + timedelta(hours=1),
            "kind": "ordinary",
            "quote_id": "standard",
        }
        | changes,
    )


def _case(*periods: NswOnCallPeriod) -> NswNursingOnCallRequest:
    return NswNursingOnCallRequest(
        periods=periods,
        roster_review="Synthetic complete roster",
        eligibility_verified=True,
        history_complete=True,
        quantity_kind="observed_use",
    )


def test_directed_break_off_day_and_part_hour_cli(tmp_path: Path) -> None:
    """Keep breaks out of the minimum and round one microsecond up once."""
    standard = _period(ends_at=_START + timedelta(hours=8, microseconds=1))
    meal = _period(
        period_id="lunch",
        kind="meal_break",
        quote_id="break",
        starts_at=_START + timedelta(hours=9),
        ends_at=_START + timedelta(hours=9, minutes=30),
    )
    off = _period(
        period_id="off",
        kind="rostered_day_off",
        quote_id="off",
        starts_at=_START + timedelta(days=1),
        ends_at=_START + timedelta(days=1, hours=2),
        rdo_agreement="Fictional exception and reference reviewed",
    )
    case = _case(off, standard, meal)
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, _prices())
    assert_that(main(args) == 0)
    run = TypeAdapter(NswNursingOnCallRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    assert_that(run.result == price_nsw_nursing_on_call(_prices(), case))
    assert_that([row.quantity.quantity for row in run.result.prices.rows] == [9, 1, 8])
    assert_that(run.result.prices.total == Fraction(5775, 100))


@pytest.mark.parametrize(
    ("hours", "choice", "paid"),
    [
        (1, None, 1),
        (8, 1, 1),
        (8, 2, 2),
        (9, None, 2),
        (16, 2, 2),
        (16, 3, 3),
        (17, None, 3),
        (24, None, 3),
    ],
)
def test_counselling_once_per_period(hours: int, choice: int | None, paid: int) -> None:
    """Count elapsed availability, never calls or minimum paid hours, for bands."""
    period = _period(
        ends_at=_START + timedelta(hours=hours),
        counselling={
            "roster_evidence": "Synthetic approval",
            "calls": 4,
            "ordinary_hour_quote_id": "base",
            "boundary_hours": choice,
        },
    )
    result = price_nsw_nursing_on_call(_prices(), _case(period))
    assert_that(result.prices.total == Fraction(201 * max(8, hours) + 2517 * paid, 100))


def test_dst_and_zero_calls() -> None:
    """Sydney's autumn change adds an elapsed hour, without a counselling fee."""
    start = datetime(2026, 4, 5, tzinfo=_ZONE)
    period = _period(
        starts_at=start,
        ends_at=start + timedelta(hours=8),
        counselling={"roster_evidence": "Fictional roster", "calls": 0},
    )
    result = price_nsw_nursing_on_call(_prices(), _case(period))
    assert_that(result.prices.total == Fraction(1809, 100))


def test_reject_ambiguous_or_unearned_payments() -> None:
    """No implicit endpoint tie break, invalid ordinary rate or stacked meal."""
    facts = {
        "roster_evidence": "Synthetic approval",
        "calls": 1,
        "ordinary_hour_quote_id": "base",
    }
    for hours, change in (
        (8, {}),
        (16, {}),
        (8, {"boundary_hours": 3}),
        (25, {}),
        (9, {"boundary_hours": 2}),
        (2, {"ordinary_hour_quote_id": None}),
        (3, {"ordinary_hour_quote_id": "standard"}),
        (4, {"calls": 0}),
    ):
        with pytest.raises(ValueError, match=r"counselling|quote"):
            price_nsw_nursing_on_call(
                _prices(),
                _case(
                    _period(
                        ends_at=_START + timedelta(hours=hours),
                        counselling=facts | change,
                    ),
                ),
            )
    for invalid in (
        {"kind": "rostered_day_off", "quote_id": "off"},
        {"rdo_agreement": "Wrong rate"},
        {"quote_id": "break"},
        {"kind": "meal_break", "quote_id": "break", "counselling": facts},
    ):
        with pytest.raises(ValueError, match=r"agreement|quote|meal"):
            price_nsw_nursing_on_call(_prices(), _case(_period(**invalid)))


def test_validate_whole_period_history_and_edition() -> None:
    """Reject overlaps, missing review, stale quotes and post-cutoff observations."""
    case = _case(_period())
    for change in (
        {"history_complete": False},
        {"eligibility_verified": False},
        {"periods": (_period(), _period(period_id="second"))},
        {
            "periods": (
                _period(),
                _period(
                    period_id=" test ",
                    starts_at=_START + timedelta(hours=2),
                    ends_at=_START + timedelta(hours=3),
                ),
            ),
        },
    ):
        with pytest.raises(ValueError, match=r"review|overlap|unique"):
            price_nsw_nursing_on_call(_prices(), case.model_copy(update=change))
    with pytest.raises(ValueError, match=r"quote"):
        price_nsw_nursing_on_call(_prices("f" * 64), case)
    end = datetime(2026, 7, 1, tzinfo=_ZONE)
    period = _period(starts_at=end - timedelta(hours=2), ends_at=end)
    with pytest.raises(ValueError, match=r"knowledge"):
        price_nsw_nursing_on_call(_prices(), _case(period))
    planned = _case(period).model_copy(update={"quantity_kind": "analyst_assumption"})
    assert_that(
        price_nsw_nursing_on_call(_prices(), planned).prices.total
        == Fraction(1608, 100),
    )
    late = period.model_copy(update={"ends_at": end + timedelta(microseconds=1)})
    with pytest.raises(ValueError, match=r"rate"):
        price_nsw_nursing_on_call(
            _prices(),
            planned.model_copy(update={"periods": (late,)}),
        )
