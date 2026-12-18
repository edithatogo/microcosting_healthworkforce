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
    NswNursingRecall,
    NswNursingRecallRequest,
    NswOnCallPeriod,
    price_nsw_nursing_on_call,
    price_nsw_nursing_recall,
)
from microcosting_healthworkforce.roster_costing import HolidayCalendar, PartDayHoliday
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    NswNursingOnCallRun,
    NswNursingRecallRun,
    main,
)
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


_CALENDAR = HolidayCalendar(
    calendar_id="fictional-sydney",
    jurisdiction="NSW",
    locality="Sydney",
    timezone="Australia/Sydney",
    effective_from=date(2026, 1, 1),
    effective_to=date(2027, 1, 1),
    holidays=(),
    source_id="calendar",
    source_sha256="c" * 64,
    citation="Fictional calendar",
    complete=True,
)


def _wages(digest: str = _DIGEST) -> UnitQuoteRelease:
    prices = _prices(digest)
    records = (
        *prices.sources.records,
        source(
            source_id="calendar",
            sha256="c" * 64,
            jurisdiction="NSW",
            kind="synthetic",
        ),
    )
    wages = tuple(
        quote(
            quote_id=name,
            component="salary",
            unit="week",
            amount=Decimal(value),
            source_id=_SOURCE,
            source_sha256=digest,
            starts_on=start,
            ends_on=end,
        )
        for name, value, start, end in (
            ("first", "1520", date(2026, 1, 1), date(2026, 7, 1)),
            ("second", "1900", date(2026, 7, 1), date(2027, 1, 1)),
        )
    )
    return UnitQuoteRelease.model_validate(
        dict(
            prices,
            quotes=wages,
            sources=SourceRegistry(records=records),
            as_known_on=date(2026, 12, 1),
        ),
    )


def _return(
    start: datetime = _START,
    minutes: int = 15,
    **changes: object,
) -> NswNursingRecall:
    return NswNursingRecall.model_validate(
        {
            "recall_id": "one",
            "left_at": start - timedelta(minutes=10),
            "starts_at": start,
            "ends_at": start + timedelta(minutes=minutes),
        }
        | changes,
    )


def _series(
    *recalls: NswNursingRecall,
    calendar: HolidayCalendar = _CALENDAR,
) -> NswNursingRecallRequest:
    return NswNursingRecallRequest(
        recalls=recalls,
        calendar=calendar,
        quantity_kind="observed_use",
        basis="full_time_cash_38h_salary_only",
        roster_review="Synthetic reviewed eligibility and separate shifts",
        eligibility_verified=True,
        history_complete=True,
    )


def test_separate_returns_inside_a_guarantee(tmp_path: Path) -> None:
    """Price each eligible return while preserving 25 minutes of real work."""
    second = _return(_START + timedelta(hours=1), 10, recall_id="two")
    case = _series(second, _return())
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, _wages())
    assert_that(main(args) == 0)
    run = TypeAdapter(NswNursingRecallRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    result = price_nsw_nursing_recall(_wages(), case)
    assert_that(run.result == result)
    assert_that([p.recall_id for p in result.segments] == ["one", "two"])
    assert_that(sum(p.worked_hours for p in result.segments) == Fraction(25, 60))
    assert_that(
        sum(p.minimum_increment_hours for p in result.segments) == 8 - Fraction(25, 60),
    )
    assert_that([r.cost for r in result.prices.rows] == [280, 280])
    assert_that(
        all(
            r.quantity.quantity_kind == "analyst_assumption" for r in result.prices.rows
        ),
    )


def test_holiday_and_sunday_guarantees() -> None:
    """A reviewed holiday overrides Sunday, without applying both premiums."""
    sunday = _START - timedelta(days=1)
    for day, holidays, expected in (
        (sunday, (), 320),
        (sunday, (sunday.date(),), 400),
        (_START, (), 280),
    ):
        case = _series(
            _return(day, 240),
            calendar=_CALENDAR.model_copy(update={"holidays": holidays}),
        )
        result = price_nsw_nursing_recall(_wages(), case)
        assert_that(result.prices.total == expected)
        assert_that(result.segments[0].minimum_increment_hours == 0)


def test_midnight_change_keeps_one_tier_clock_and_one_minimum() -> None:
    """Use actual hours before allocating a guarantee across calendar rates."""
    start = datetime(2026, 6, 30, 23, tzinfo=_ZONE)
    with pytest.raises(ValueError, match="minimum"):
        price_nsw_nursing_recall(_wages(), _series(_return(start, 120)))
    case = _series(_return(start, 120, minimum_at=start + timedelta(hours=1)))
    result = price_nsw_nursing_recall(_wages(), case)
    assert_that([r.cost for r in result.prices.rows] == [60, 275])
    assert_that([p.minimum_increment_hours for p in result.segments] == [0, 2])
    long = _return(start, 300, meal_review="Paid meal included")
    paid = price_nsw_nursing_recall(_wages(), _series(long))
    assert_that([r.cost for r in paid.prices.rows] == [60, 375])
    assert_that(all(p.minimum_increment_hours == 0 for p in paid.segments))


def test_recall_part_day_and_dst() -> None:
    """Split at both holiday edges and measure elapsed work across repeated time."""
    holiday = PartDayHoliday(
        starts_at=_START + timedelta(hours=1),
        ends_at=_START + timedelta(hours=3),
    )
    case = _series(
        _return(_START, 240),
        calendar=_CALENDAR.model_copy(update={"part_day_holidays": (holiday,)}),
    )
    result = price_nsw_nursing_recall(_wages(), case)
    assert_that([r.cost for r in result.prices.rows] == [60, 200, 80])
    fall = datetime(2026, 4, 5, tzinfo=_ZONE)
    shift = _return(fall, 240, meal_review="Paid meal included")
    assert_that(
        price_nsw_nursing_recall(_wages(), _series(shift)).prices.total
        == Fraction(400),
    )


def test_reject_unqualified_recall_history() -> None:
    """No new minimum without a fresh departure and complete eligible history."""
    case = _series(_return())
    later = _START + timedelta(hours=1)
    for change in (
        {"history_complete": False},
        {"eligibility_verified": False},
        {"recalls": (_return(), _return(later, recall_id=" one "))},
        {"recalls": (_return(), _return(later, recall_id="two", left_at=_START))},
        {"recalls": (_return(left_at=_START),)},
        {"recalls": (_return(minutes=241),)},
        {"recalls": (_return(minimum_at=later),)},
        {"recalls": (_return(datetime(2026, 12, 2, tzinfo=_ZONE)),)},
    ):
        with pytest.raises(
            ValueError,
            match=r"review|departure|minimum|knowledge|unique",
        ):
            price_nsw_nursing_recall(_wages(), case.model_copy(update=change))


def test_recall_requires_scoped_calendar_and_weekly_salary() -> None:
    """Reject stale calendars, substituted salary sources and gaps."""
    for change in (
        {"jurisdiction": "ACT"},
        {"timezone": "UTC"},
        {"effective_from": date(2026, 3, 1)},
        {"source_sha256": "b" * 64},
    ):
        bad = _CALENDAR.model_copy(update=change)
        with pytest.raises(ValueError, match="calendar"):
            price_nsw_nursing_recall(_wages(), _series(_return(), calendar=bad))
    for wrong in (
        _wages("f" * 64),
        _wages().model_copy(update={"quotes": _wages().quotes[1:]}),
    ):
        with pytest.raises(ValueError, match="salary"):
            price_nsw_nursing_recall(wrong, _series(_return()))


def test_minimum_uses_only_an_earned_rate_and_no_invented_work() -> None:
    """Value a short holiday crossover on either reviewed side of its boundary."""
    edge = _START + timedelta(minutes=30)
    holiday = PartDayHoliday(starts_at=edge, ends_at=edge + timedelta(hours=1))
    calendar = _CALENDAR.model_copy(update={"part_day_holidays": (holiday,)})
    for at, expected in ((_START, 300), (edge, 380)):
        case = _series(_return(_START, 60, minimum_at=at), calendar=calendar)
        priced = price_nsw_nursing_recall(_wages(), case)
        assert_that(priced.prices.total == expected)
        assert_that(sum(s.worked_hours for s in priced.segments) == 1)
    with pytest.raises(ValueError, match="minimum"):
        price_nsw_nursing_recall(
            _wages(),
            _series(
                _return(_START, 60, minimum_at=_START + timedelta(hours=1)),
                calendar=calendar,
            ),
        )
