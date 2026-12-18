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
    NswNursingRestRequest,
    NswNursingShiftsRequest,
    NswOnCallPeriod,
    NswOrdinaryShift,
    NswRestWindow,
    price_nsw_nursing_on_call,
    price_nsw_nursing_recall,
    price_nsw_nursing_rest,
    price_nsw_nursing_shifts,
)
from microcosting_healthworkforce.pay_period_effective import PeriodCalendar
from microcosting_healthworkforce.roster_costing import HolidayCalendar, PartDayHoliday
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    NswNursingOnCallRun,
    NswNursingRecallRun,
    NswNursingRestRun,
    NswNursingShiftsRun,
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


def _rest(recall: NswNursingRecallRequest, **changes: object) -> NswNursingRestRequest:
    window = NswRestWindow.model_validate(
        {
            "starts_at": _START - timedelta(hours=1),
            "ends_at": _START + timedelta(hours=9, minutes=15),
            "scope": "between_shifts",
            "basis": "standard_roster",
            "review": "Synthetic ordinary shift boundaries and all actual duty",
            "history_complete": True,
            "other_duty": (),
        }
        | changes,
    )
    return NswNursingRestRequest(recall=recall, window=window)


def test_real_return_ends_the_interruption(tmp_path: Path) -> None:
    """A minimum extending into the next break never counts as work."""
    a = _return()
    b = _return(_START + timedelta(hours=1), 10, recall_id="two")
    case = _rest(_series(a, b), ends_at=b.ends_at + timedelta(hours=10))
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, _wages())
    assert_that(main(args) == 0)
    run = TypeAdapter(NswNursingRestRun).validate_json(output.read_bytes())
    result = price_nsw_nursing_rest(_wages(), case)
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    assert_that(run.result == result)
    assert_that(result.recall.prices.total == Fraction(560))
    assert_that(result.longest_hours == result.required_hours and result.sufficient)
    assert_that(result.rest_until is None and result.payment is None)


@pytest.mark.parametrize("exception", ["management_agreement", "shift_exchange"])
def test_eight_hour_reduction_requires_a_supported_reason(exception: str) -> None:
    """Keep the eight-hour boundary exact even for an exchange."""
    end = _return().ends_at + timedelta(hours=8)
    for delta in (-1, 0, 1):
        case = _rest(
            _series(_return()),
            ends_at=end + timedelta(microseconds=delta),
            exception=exception,
            exception_evidence="Reviewed synthetic roster change",
        )
        result = price_nsw_nursing_rest(_wages(), case)
        assert_that(result.sufficient == (delta >= 0))
        assert_that(
            result.longest_hours == Fraction(8) + Fraction(delta, 3_600_000_000),
        )
    normal = price_nsw_nursing_rest(_wages(), _rest(_series(_return()), ends_at=end))
    assert_that(not normal.sufficient and normal.payment is None)


def test_prior_day_checks_the_longest_gap_and_all_other_duty() -> None:
    """An earlier long gap can qualify, while other actual duty can remove it."""
    begin = _START - timedelta(hours=14, minutes=45)
    series = _series(_return())
    window = _rest(series, scope="rostered_day_off", starts_at=begin)
    first = price_nsw_nursing_rest(_wages(), window)
    assert_that(first.sufficient and first.longest_hours == Fraction(59, 4))
    duty = {
        "starts_at": _START - timedelta(hours=7),
        "ends_at": _START - timedelta(hours=6),
    }
    second = price_nsw_nursing_rest(
        _wages(),
        _rest(series, scope="rostered_day_off", starts_at=begin, other_duty=(duty,)),
    )
    assert_that(not second.sufficient and second.longest_hours == Fraction(9))
    assert_that(second.rest_until == _return().ends_at + timedelta(hours=10))
    holiday = _CALENDAR.model_copy(update={"holidays": (_START.date(),)})
    public = _rest(
        _series(_return(), calendar=holiday),
        scope="nonordinary_weekend_or_holiday",
        starts_at=begin,
    )
    assert_that(price_nsw_nursing_rest(_wages(), public).sufficient)


def test_rest_uses_elapsed_time_across_daylight_saving() -> None:
    """Ten elapsed hours span nine Sydney clock hours in autumn."""
    start = datetime(2026, 4, 5, tzinfo=_ZONE)
    end = start + timedelta(hours=9, minutes=15)
    with pytest.raises(ValueError, match="24 elapsed"):
        _rest(
            _series(_return(start)),
            scope="nonordinary_weekend_or_holiday",
            starts_at=end - timedelta(days=1),
            ends_at=end,
        )
    case = _rest(
        _series(_return(start)),
        scope="nonordinary_weekend_or_holiday",
        starts_at=start - timedelta(hours=13, minutes=45),
        ends_at=end,
        other_duty=(
            {
                "starts_at": start - timedelta(hours=7),
                "ends_at": start - timedelta(hours=6),
            },
        ),
    )
    result = price_nsw_nursing_rest(_wages(), case)
    assert_that(result.longest_hours == Fraction(10) and result.sufficient)


def test_release_protects_ordinary_pay_and_instructions_restart_rest() -> None:
    """Charge the paid shift once and apply double time only until release."""
    begin = _START + timedelta(hours=9, minutes=15)
    shift = {
        "starts_at": begin,
        "ends_at": begin + timedelta(hours=4),
        "action": "released",
        "evidence": "Fictional paid ordinary shift",
    }
    case = _rest(_series(_return()), next_shift=shift)
    result = price_nsw_nursing_rest(_wages(), case)
    paid = result.payment
    assert_that(paid is not None)
    if paid is not None:
        assert_that(paid.protected_hours == 1 and paid.directed_hours == 0)
        assert_that(paid.prices.total == Fraction(160))
        assert_that(paid.rest_until == result.rest_until)
    until = begin + timedelta(minutes=30)
    directed = _rest(
        _series(_return()),
        next_shift=shift | {"action": "directed", "directed_until": until},
    )
    response = price_nsw_nursing_rest(_wages(), directed).payment
    assert_that(response is not None)
    if response is not None:
        assert_that(response.protected_hours == Fraction(7, 2))
        assert_that(response.directed_hours == Fraction(1, 2))
        assert_that(response.rest_until == until + timedelta(hours=10))
        assert_that([r.cost for r in response.prices.rows] == [40, 140])


def test_incomplete_or_conflicting_rest_evidence_fails() -> None:
    """Fail closed on unmatched scopes, histories and response evidence."""
    case = _rest(_series(_return()))
    begin = case.window.ends_at
    shift = {
        "starts_at": begin,
        "ends_at": begin + timedelta(hours=2),
        "action": "directed",
        "evidence": "Fictional instruction",
    }
    for change in (
        {"history_complete": False},
        {"exception": "shift_exchange"},
        {"exception_evidence": "no reason"},
        {"scope": "rostered_day_off"},
        {
            "scope": "nonordinary_weekend_or_holiday",
            "starts_at": begin - timedelta(days=1),
        },
        {"other_duty": ({"starts_at": _START, "ends_at": begin},)},
        {"starts_at": _START + timedelta(minutes=2)},
        {"ends_at": _START},
        {"next_shift": shift},
        {"next_shift": shift | {"directed_until": begin}},
        {
            "next_shift": shift
            | {"action": "released", "starts_at": begin + timedelta(minutes=1)},
        },
        {
            "ends_at": begin + timedelta(hours=1),
            "next_shift": shift | {"action": "released"},
        },
    ):
        with pytest.raises(
            ValueError,
            match=r"history|exception|window|overlap|release|shift|direct",
        ):
            price_nsw_nursing_rest(_wages(), _rest(case.recall, **change))
    wrong = case.window.model_copy(update={"history_complete": False})
    with pytest.raises(ValueError, match="history"):
        price_nsw_nursing_rest(_wages(), case.model_copy(update={"window": wrong}))


def test_protected_pay_excludes_unpaid_meals_crossing_the_rest_deadline() -> None:
    """A meal spanning the return instant is absent from both paid portions."""
    begin = _START + timedelta(hours=9, minutes=15)
    meal = {
        "starts_at": begin + timedelta(minutes=165),
        "ends_at": begin + timedelta(minutes=195),
    }
    shift = {
        "starts_at": begin,
        "ends_at": begin + timedelta(hours=8),
        "action": "released",
        "evidence": "Synthetic release",
        "unpaid_meals": (meal,),
        "meal_review": "Fictional reviewed half hour",
    }
    case = _rest(_series(_return(_START + timedelta(hours=2))), next_shift=shift)
    result = price_nsw_nursing_rest(_wages(), case)
    paid = result.payment
    assert_that(paid is not None)
    if paid is not None:
        assert_that(paid.protected_hours == Fraction(11, 4))
        assert_that([r.cost for r in paid.prices.rows] == [110, 190])
    for change in (
        {"unpaid_meals": (meal, meal)},
        {"meal_review": None},
        {"action": "directed", "directed_until": begin + timedelta(hours=3)},
        {"unpaid_meals": (meal | {"starts_at": begin},)},
        {"ends_at": begin + timedelta(hours=12)},
    ):
        with pytest.raises(ValueError, match=r"meal|shift"):
            price_nsw_nursing_rest(
                _wages(),
                _rest(
                    _series(_return(_START + timedelta(hours=2))),
                    next_shift=shift | change,
                ),
            )


def test_missing_premium_rule_does_not_silently_use_day_pay() -> None:
    """The rest finding can stand separately from an unsupported price."""
    for start in (_START + timedelta(hours=1), _START - timedelta(days=1), _START):
        at = start + timedelta(hours=9, minutes=15)
        holiday = (_START.date(),) if start == _START else ()
        series = _series(
            _return(start),
            calendar=_CALENDAR.model_copy(update={"holidays": holiday}),
        )
        case = _rest(
            series,
            starts_at=start - timedelta(hours=1),
            ends_at=at,
            next_shift={
                "starts_at": at,
                "ends_at": at + timedelta(hours=1),
                "action": "released",
                "evidence": "Synthetic roster",
            },
        )
        with pytest.raises(ValueError, match=r"weekday|day shift"):
            price_nsw_nursing_rest(_wages(), case)


def test_rest_history_respects_knowledge_date_and_clips_prior_duty() -> None:
    """Clip an active duty on the left of the lookback and reject future claims."""
    begin = _START - timedelta(hours=14, minutes=45)
    case = _rest(
        _series(_return()),
        scope="rostered_day_off",
        starts_at=begin,
        other_duty=(
            {
                "starts_at": begin - timedelta(hours=1),
                "ends_at": begin + timedelta(hours=6),
            },
        ),
    )
    result = price_nsw_nursing_rest(_wages(), case)
    assert_that(result.longest_hours == Fraction(9))
    wages = _wages().model_copy(update={"as_known_on": _START.date()})
    with pytest.raises(ValueError, match="knowledge"):
        price_nsw_nursing_rest(
            wages,
            _rest(_series(_return()), ends_at=_START + timedelta(days=1, hours=1)),
        )


def _ordinary(
    start: datetime,
    minutes: int = 120,
    **changes: object,
) -> NswOrdinaryShift:
    return NswOrdinaryShift.model_validate(
        {
            "shift_id": "example",
            "starts_at": start,
            "ends_at": start + timedelta(minutes=minutes),
        }
        | changes,
    )


def _roster(*shifts: NswOrdinaryShift, **changes: object) -> NswNursingShiftsRequest:
    return NswNursingShiftsRequest.model_validate(
        {
            "shifts": shifts,
            "calendar": _CALENDAR,
            "basis": "full_time_seven_day",
            "pay_basis": "weekly_salary_only_38h",
            "quantity_kind": "observed_use",
            "roster_review": "Fictional eligibility, meal and calendar review",
            "eligibility_verified": True,
            "history_complete": True,
        }
        | changes,
    )


_NIGHT_PERIODS = PeriodCalendar(
    calendar_id="synthetic",
    complete=True,
    boundaries=tuple(
        datetime(2025, 6, 25, tzinfo=_ZONE) + timedelta(weeks=i) for i in (0, 2, 4)
    ),
)


def _shift_release() -> UnitQuoteRelease:
    prices = _wages()
    held = prices.sources.records[0].model_copy(
        update={"effective_from": date(2025, 7, 1)},
    )
    return prices.model_copy(
        update={"sources": SourceRegistry(records=(held, prices.sources.records[1]))},
    )


@pytest.mark.parametrize(
    ("hour", "expected"),
    [
        (0, 96),
        (3, 96),
        (4, 88),
        (5, 88),
        (6, 80),
        (9, 80),
        (10, 88),
        (12, 88),
        (13, 90),
        (15, 90),
        (16, 96),
        (22, 96),
    ],
)
def test_ordinary_shift_start_bands(hour: int, expected: int) -> None:
    """The start fixes the weekday band for the whole shift."""
    case = _roster(_ordinary(_START.replace(hour=hour)), night_periods=_NIGHT_PERIODS)
    assert_that(
        price_nsw_nursing_shifts(_shift_release(), case).prices.total == expected,
    )


def test_weekend_replaces_shift_and_casual_additions(tmp_path: Path) -> None:
    """Friday night crosses midnight without duplicating rates or meal time."""
    begin = _START.replace(day=6, hour=21)
    case = _roster(
        _ordinary(
            begin,
            360,
            meal_review="Half hour unpaid",
            unpaid_meals=(
                {
                    "starts_at": begin + timedelta(hours=2, minutes=45),
                    "ends_at": begin + timedelta(hours=3, minutes=15),
                },
            ),
        ),
        _ordinary(begin + timedelta(days=1, hours=2), shift_id="next"),
        basis="casual_under_38h",
        night_periods=_NIGHT_PERIODS,
    )
    result = price_nsw_nursing_shifts(_shift_release(), case)
    assert_that([r.cost for r in result.prices.rows] == [143, 165, 60, 70])
    assert_that(
        [s.rate for s in result.segments]
        == ["shift", "saturday", "saturday", "sunday"],
    )
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, _shift_release())
    assert_that(main(args) == 0)
    run = TypeAdapter(NswNursingShiftsRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    assert_that(run.result == result)


@pytest.mark.parametrize(
    ("basis", "at_six", "later"),
    [
        ("permanent_part_time", 80, 90),
        ("casual_under_38h", 88, 98),
        ("full_time_four_week", 90, 90),
    ],
)
def test_short_week_evening_cutoff(basis: str, at_six: int, later: int) -> None:
    """Exactly 18:00 differs from a later finish for short weeks."""
    for minute, total in [(0, at_six), (1, later)]:
        # Start before 16:00 on both sides of the threshold.
        case = _roster(
            _ordinary(_START.replace(hour=15, minute=59), 121 + minute),
            basis=basis,
        )
        assert_that(
            price_nsw_nursing_shifts(_wages(), case).prices.total
            == Fraction(total * (121 + minute), 120),
        )


@pytest.mark.parametrize(
    ("basis", "choice", "expected"),
    [
        ("full_time_seven_day", None, 120),
        ("permanent_part_time", "leave", 120),
        ("full_time_four_week", "cash", 320),
        ("casual_under_38h", None, 200),
    ],
)
def test_ordinary_holiday_replaces_sunday(
    basis: str,
    choice: str | None,
    expected: int,
) -> None:
    """Cash minimum adds premium hours without inventing duty."""
    start = _START.replace(day=8, hour=8)
    case = _roster(
        _ordinary(start, 240, holiday_election=choice),
        basis=basis,
        calendar=_CALENDAR.model_copy(
            update={
                "part_day_holidays": (
                    PartDayHoliday(
                        starts_at=start + timedelta(hours=1),
                        ends_at=start + timedelta(hours=3),
                    ),
                ),
            },
        ),
    )
    result = price_nsw_nursing_shifts(_wages(), case)
    assert_that([r.cost for r in result.prices.rows] == [70, expected, 70])
    assert_that([s.worked_hours for s in result.segments] == [1, 2, 1])
    assert_that(
        result.segments[1].holiday_top_up_hours == (2 if choice == "cash" else 0),
    )


def test_shift_date_and_clock_changes() -> None:
    """Split weekly prices at July and use real elapsed hours in Sydney."""
    for begin, minutes, costs in [
        (datetime(2026, 6, 30, 22, tzinfo=_ZONE), 240, [96, 120]),
        (datetime(2026, 4, 5, 1, tzinfo=_ZONE), 120, [210]),
        (datetime(2026, 10, 4, 1, tzinfo=_ZONE), 180, [175]),
    ]:
        case = _roster(_ordinary(begin, minutes), night_periods=_NIGHT_PERIODS)
        assert_that(
            [
                r.cost
                for r in price_nsw_nursing_shifts(_shift_release(), case).prices.rows
            ]
            == costs,
        )


def test_reject_incomplete_ordinary_review() -> None:
    """Require source, pay period, election, paid time and disjoint shifts."""
    shift = _ordinary(_START.replace(hour=8))
    night = _ordinary(_START)
    reviewed = _roster(shift)
    for case in (
        reviewed.model_copy(update={"eligibility_verified": False}),
        reviewed.model_copy(update={"history_complete": False}),
        reviewed.model_copy(update={"shifts": (shift, shift)}),
        reviewed.model_copy(
            update={"shifts": (shift, shift.model_copy(update={"shift_id": "other"}))},
        ),
        _roster(night),
        _roster(
            night,
            night_periods=_NIGHT_PERIODS.model_copy(
                update={"boundaries": _NIGHT_PERIODS.boundaries[::2]},
            ),
        ),
        _roster(_ordinary(_START.replace(hour=8), 119), basis="permanent_part_time"),
        _roster(_ordinary(_START.replace(hour=8), 601, meal_review="Reviewed")),
        _roster(_ordinary(_START.replace(hour=8), 360)),
        _roster(shift.model_copy(update={"holiday_election": "cash"})),
        _roster(
            shift,
            basis="full_time_four_week",
            calendar=_CALENDAR.model_copy(update={"holidays": (_START.date(),)}),
        ),
    ):
        with pytest.raises(
            ValueError,
            match=r"review|shift|period|hours|meal|election",
        ):
            price_nsw_nursing_shifts(_shift_release(), case)
    with pytest.raises(ValueError, match="salary"):
        price_nsw_nursing_shifts(_wages("f" * 64), _roster(shift))


def test_first_complete_night_period_uses_shift_start() -> None:
    """A new weekly salary does not switch the night percentage early."""
    wages = _shift_release()
    begin = date(2025, 7, 1)
    calendar = _CALENDAR.model_copy(update={"effective_from": begin})
    source_calendar = wages.sources.records[1].model_copy(
        update={"effective_from": begin},
    )
    release_2025 = wages.model_copy(
        update={
            "quotes": (wages.quotes[0].model_copy(update={"starts_on": begin}),),
            "sources": SourceRegistry(
                records=(wages.sources.records[0], source_calendar),
            ),
        },
    )
    start = datetime(2025, 7, 8, 23, tzinfo=_ZONE)
    case = _roster(
        _ordinary(start),
        _ordinary(start + timedelta(days=1), shift_id="next"),
        night_periods=_NIGHT_PERIODS,
        calendar=calendar,
    )
    priced = price_nsw_nursing_shifts(release_2025, case)
    assert_that(priced.night_change == datetime(2025, 7, 9, tzinfo=_ZONE))
    assert_that([row.cost for row in priced.prices.rows] == [46, 46, 48, 48])


def test_cash_minimum_follows_meals_once_per_holiday() -> None:
    """A second attendance cannot generate another minimum for the same date."""
    start = _START.replace(hour=8)
    meal = {
        "starts_at": start + timedelta(hours=2),
        "ends_at": start + timedelta(hours=3),
    }
    shift = _ordinary(
        start,
        300,
        holiday_election="cash",
        unpaid_meals=(meal,),
        meal_review="Reviewed",
    )
    request = _roster(
        shift,
        basis="permanent_part_time",
        calendar=_CALENDAR.model_copy(update={"holidays": (start.date(),)}),
    )
    priced = price_nsw_nursing_shifts(_wages(), request)
    assert_that([row.cost for row in priced.prices.rows] == [200, 200])
    later = _ordinary(
        start + timedelta(hours=14),
        shift_id="later",
        holiday_election="cash",
    )
    with pytest.raises(ValueError, match="multiple holiday"):
        price_nsw_nursing_shifts(
            _wages(),
            request.model_copy(update={"shifts": (shift, later)}),
        )


def test_overnight_weekend_needs_no_weekday_premium() -> None:
    """Pay the Saturday and Sunday hours without guessing a night date."""
    saturday = _START.replace(day=7, hour=23)
    case = _roster(_ordinary(saturday), basis="casual_under_38h")
    assert_that(
        [r.cost for r in price_nsw_nursing_shifts(_wages(), case).prices.rows]
        == [60, 70],
    )


def _minimum(rate: str = "ordinary", at: datetime | None = None) -> dict[str, object]:
    return {"rate": rate, "at": at, "review": "Fictional minimum allocation"}


def _cancel(
    start: datetime,
    kind: str,
    minutes: int,
    **changes: object,
) -> dict[str, object]:
    return {
        "kind": kind,
        "rostered_at": start - timedelta(days=3),
        "notified_at": start - timedelta(minutes=minutes),
        "review": "Synthetic employer cancellation and payroll review",
    } | changes


def test_two_starts_preserve_duty_and_meal_time(tmp_path: Path) -> None:
    """Pay the balance once per start without manufacturing paid duty."""
    start = _START.replace(hour=8)
    case = _roster(
        _ordinary(start, 90, minimum=_minimum()),
        _ordinary(
            start + timedelta(days=1),
            120,
            shift_id="B",
            meal_review="Half hour unpaid",
            unpaid_meals=(
                {
                    "starts_at": start + timedelta(days=1, minutes=45),
                    "ends_at": start + timedelta(days=1, minutes=75),
                },
            ),
            minimum=_minimum(at=start + timedelta(days=1, minutes=75)),
        ),
        basis="casual_under_38h",
    )
    result = price_nsw_nursing_shifts(_wages(), case)
    assert_that([r.cost for r in result.prices.rows] == [66, 22, 33, 33, 22])
    assert_that(
        [s.guaranteed_hours for s in result.segments]
        == [0, Fraction(1, 2), 0, 0, Fraction(1, 2)],
    )
    assert_that(sum(s.worked_hours for s in result.segments) == Fraction(3))
    assert_that(
        all(s.starts_at == s.ends_at for s in result.segments if s.guaranteed_hours),
    )
    args, output = inputs(tmp_path, case.model_dump_json(), _wages())
    assert_that(main(args) == 0)
    assert_that(
        TypeAdapter(NswNursingShiftsRun).validate_json(output.read_bytes()).result
        == result,
    )


def test_short_start_split_uses_reviewed_paid_instant() -> None:
    """Select a covered price without moving the end of the attendance."""
    start = datetime(2026, 6, 30, 23, 30, tzinfo=_ZONE)
    for offset, extra in [(0, 24), (30, 30)]:
        shift = _ordinary(
            start,
            90,
            minimum=_minimum("segment", start + timedelta(minutes=offset)),
        )
        case = _roster(shift, basis="permanent_part_time", night_periods=_NIGHT_PERIODS)
        result = price_nsw_nursing_shifts(_shift_release(), case)
        assert_that([row.cost for row in result.prices.rows] == [24, 60, extra])
    start = _START.replace(day=7, hour=8)
    for mode, extra in [("ordinary", 40), ("segment", 60)]:
        case = _roster(
            _ordinary(start, 60, minimum=_minimum(mode)),
            basis="casual_under_38h",
        )
        assert_that(
            [r.cost for r in price_nsw_nursing_shifts(_wages(), case).prices.rows]
            == [60, extra],
        )


def test_holiday_and_start_guarantees_do_not_compound() -> None:
    """Keep the four-hour premium separate from the two-hour base."""
    start = _START.replace(hour=8)
    holiday = _CALENDAR.model_copy(update={"holidays": (start.date(),)})
    for basis, election, total in [
        ("permanent_part_time", "cash", 320),
        ("permanent_part_time", "leave", 100),
        ("casual_under_38h", None, 140),
    ]:
        shift = _ordinary(start, 60, minimum=_minimum(), holiday_election=election)
        result = price_nsw_nursing_shifts(
            _wages(),
            _roster(shift, basis=basis, calendar=holiday),
        )
        assert_that(result.prices.total == total)
        assert_that(sum(s.worked_hours for s in result.segments) == Fraction(1))
        assert_that(
            [s.holiday_top_up_hours for s in result.segments]
            == [3 if election == "cash" else 0, 0],
        )


@pytest.mark.parametrize(
    ("kind", "basis", "minutes", "paid"),
    [
        ("additional_part_time", "permanent_part_time", 1440, 160),
        ("rostered_overtime", "full_time_four_week", 1440, 160),
        ("casual_engagement", "casual_under_38h", 120, 140),
    ],
)
def test_cancelled_shift_thresholds(
    kind: str,
    basis: str,
    minutes: int,
    paid: int,
) -> None:
    """No weekend premium for the base-only cancellation paths."""
    start = _START.replace(day=8, hour=8)
    for delta, want in [(-1, paid), (0, 0), (1, 0)]:
        shift = _ordinary(
            start,
            180,
            cancellation=_cancel(start, kind, minutes + delta),
        )
        result = price_nsw_nursing_shifts(_wages(), _roster(shift, basis=basis))
        assert_that(result.prices.total == want)
        assert_that(all(s.worked_hours == 0 for s in result.segments))


def test_cancelled_casual_uses_scheduled_rates_only() -> None:
    """Allocate the first two paid hours on the cancelled roster."""
    start = _START.replace(day=7, hour=23)
    note = _cancel(start, "casual_engagement", 30)
    for length, balance, amounts in [
        (180, None, [60, 70]),
        (90, start, [90, 35]),
        (30, None, [120]),
    ]:
        shift = _ordinary(start, length, cancellation=note | {"balance_at": balance})
        result = price_nsw_nursing_shifts(
            _wages(),
            _roster(shift, basis="casual_under_38h"),
        )
        assert_that([r.cost for r in result.prices.rows] == amounts)
        assert_that(sum(s.guaranteed_hours for s in result.segments) == Fraction(2))
    holiday = _CALENDAR.model_copy(update={"holidays": (start.date(),)})
    shift = _ordinary(start, 60, cancellation=note)
    paid = price_nsw_nursing_shifts(
        _wages(),
        _roster(shift, basis="casual_under_38h", calendar=holiday),
    )
    assert_that(paid.prices.total == Fraction(200))


def test_refuse_unsupported_or_duplicated_guarantees() -> None:
    """Do not let the caller combine unrelated or out-of-scope payments."""
    start = _START.replace(day=7, hour=23)
    end = start + timedelta(minutes=90)
    casual = _cancel(start, "casual_engagement", 90)
    for change in (
        {"minimum": _minimum()},
        {"minimum": _minimum(at=end)},
        {"minimum": _minimum(at=start), "cancellation": casual},
        {"cancellation": casual},
        {"cancellation": casual | {"balance_at": end}},
        {"cancellation": casual | {"kind": "rostered_overtime"}},
        {"cancellation": casual | {"notified_at": start}},
        {"cancellation": casual | {"rostered_at": start}},
        {
            "cancellation": casual
            | {"notified_at": start - timedelta(hours=2), "balance_at": start},
        },
        {"cancellation": casual, "holiday_election": "cash"},
    ):
        with pytest.raises(
            ValueError,
            match=r"minimum|cancell|valuation|notice|balance",
        ):
            price_nsw_nursing_shifts(
                _wages(),
                _roster(_ordinary(start, 90, **change), basis="casual_under_38h"),
            )
    holiday = _CALENDAR.model_copy(update={"holidays": (start.date(),)})
    for case in (
        _roster(_ordinary(start, 120, minimum=_minimum()), basis="permanent_part_time"),
        _roster(_ordinary(start, 60, minimum=_minimum())),
        _roster(
            _ordinary(start, 60, minimum=_minimum("segment")),
            calendar=holiday,
            basis="casual_under_38h",
        ),
    ):
        with pytest.raises(ValueError, match=r"minimum|holiday"):
            price_nsw_nursing_shifts(_wages(), case)


def test_cancellation_uses_elapsed_notice_and_only_the_payable_window() -> None:
    """A clock change affects notice. A later night band need not be priced."""
    for start, expected in [
        (datetime(2026, 4, 5, 3, 30, tzinfo=_ZONE), 0),
        (datetime(2026, 10, 4, 3, 30, tzinfo=_ZONE), 175),
    ]:
        note = _cancel(start, "casual_engagement", 120)
        case = _roster(
            _ordinary(start, 180, cancellation=note),
            basis="casual_under_38h",
        )
        assert_that(price_nsw_nursing_shifts(_wages(), case).prices.total == expected)
    start = _START.replace(day=8, hour=21)
    note = _cancel(start, "casual_engagement", 90)
    case = _roster(_ordinary(start, 240, cancellation=note), basis="casual_under_38h")
    assert_that(price_nsw_nursing_shifts(_wages(), case).prices.total == Fraction(140))
    with pytest.raises(ValueError, match="balance"):
        price_nsw_nursing_shifts(
            _wages(),
            _roster(
                _ordinary(start, 240, cancellation=note | {"balance_at": start}),
                basis="casual_under_38h",
            ),
        )


def test_no_minimum_valuation_during_unpaid_meal() -> None:
    """A review cannot select time outside the paid segments."""
    start = _START.replace(hour=8)
    lunch = start + timedelta(minutes=30)
    shift = _ordinary(
        start,
        90,
        minimum=_minimum(at=lunch),
        meal_review="Reviewed",
        unpaid_meals=({"starts_at": lunch, "ends_at": lunch + timedelta(minutes=30)},),
    )
    with pytest.raises(ValueError, match="valuation"):
        price_nsw_nursing_shifts(_wages(), _roster(shift, basis="permanent_part_time"))


def test_worked_overtime_keeps_normal_shift_and_no_recall_floor(tmp_path: Path) -> None:
    """Price the two extensions independently without changing the ordinary band."""
    start = _START.replace(hour=8)
    case = _roster(
        _ordinary(
            start - timedelta(hours=1),
            60,
            shift_id="early",
            overtime="cash_before",
        ),
        _ordinary(start, 480, meal_review="Reviewed paid hours"),
        _ordinary(
            start + timedelta(hours=8),
            180,
            shift_id="late",
            overtime="cash_after",
            meal_review="Paid twenty minutes included",
        ),
    )
    x = price_nsw_nursing_shifts(_wages(), case)
    assert_that([r.cost for r in x.prices.rows] == [60, 320, 120, 80])
    assert_that([s.worked_hours for s in x.segments] == [1, 8, 2, 1])
    assert_that(all(not s.guaranteed_hours for s in x.segments))
    assert_that(
        [s.rate for s in x.segments]
        == ["overtime", "ordinary", "overtime", "overtime"],
    )
    args, output = inputs(tmp_path, case.model_dump_json(), _wages())
    assert_that(main(args) == 0)
    assert_that(
        TypeAdapter(NswNursingShiftsRun).validate_json(output.read_bytes()).result == x,
    )


def test_overtime_rate_year_change_keeps_elapsed_tier() -> None:
    """A pay change during an extension changes salary but not the tier."""
    start = datetime(2026, 6, 30, 23, tzinfo=_ZONE)
    case = _roster(
        _ordinary(start - timedelta(hours=2)),
        _ordinary(
            start,
            180,
            shift_id="late",
            overtime="cash_after",
            meal_review="Included",
        ),
        night_periods=_NIGHT_PERIODS,
    )
    x = price_nsw_nursing_shifts(_shift_release(), case)
    assert_that([r.cost for r in x.prices.rows] == [96, 60, 75, 100])


def test_overtime_on_day_off_excludes_meal_and_carries_holiday_time() -> None:
    """Unpaid breaks pause accumulation and a holiday during the shift does not."""
    start = _START.replace(day=7, hour=12)
    holiday = PartDayHoliday(
        starts_at=start + timedelta(hours=1),
        ends_at=start + timedelta(hours=2),
    )
    case = _roster(
        _ordinary(
            start,
            240,
            overtime="cash_day_off",
            unpaid_meals=(
                {
                    "starts_at": start + timedelta(minutes=45),
                    "ends_at": start + timedelta(minutes=75),
                },
            ),
            meal_review="Unpaid lunch",
        ),
        calendar=_CALENDAR.model_copy(update={"part_day_holidays": (holiday,)}),
        basis="full_time_four_week",
    )
    x = price_nsw_nursing_shifts(_wages(), case)
    assert_that([r.cost for r in x.prices.rows] == [45, 75, 30, 120])
    assert_that(sum(s.worked_hours for s in x.segments) == Fraction(7, 2))
    assert_that(all(not s.holiday_top_up_hours for s in x.segments))


def test_overtime_sunday_into_monday_and_clock_changes() -> None:
    """Sunday and elapsed hours take priority over clock labels and shift bands."""
    start = _START.replace(day=8, hour=23)
    case = _roster(_ordinary(start, 180, overtime="cash_day_off"))
    x = price_nsw_nursing_shifts(_wages(), case)
    assert_that([r.cost for r in x.prices.rows] == [80, 60, 80])
    for month, day, hours, total in [(4, 5, 5, 400), (10, 4, 3, 300)]:
        work = _ordinary(
            datetime(2026, month, day, tzinfo=_ZONE),
            240,
            overtime="cash_day_off",
        )
        x = price_nsw_nursing_shifts(_wages(), _roster(work))
        assert_that(sum(s.worked_hours for s in x.segments) == hours)
        assert_that(x.prices.total == total)


def test_overtime_cannot_reset_a_tier_or_attach_to_cancelled_duty() -> None:
    """Require a contiguous worked anchor or a distinct day-off attendance."""
    start = _START.replace(hour=8)
    base = _ordinary(start)
    late = _ordinary(start + timedelta(hours=2), shift_id="late", overtime="cash_after")
    early = _ordinary(
        start - timedelta(hours=2),
        shift_id="early",
        overtime="cash_before",
    )
    cancelled = _ordinary(start, cancellation=_cancel(start, "rostered_overtime", 10))
    for shifts in (
        (early,),
        (late,),
        (cancelled, late),
        (early, cancelled),
        (
            base,
            _ordinary(
                start + timedelta(hours=3),
                shift_id="gap",
                overtime="cash_after",
            ),
        ),
        (
            base,
            late,
            _ordinary(
                start + timedelta(hours=4),
                shift_id="tail",
                overtime="cash_after",
            ),
        ),
        (early.model_copy(update={"overtime": "cash_day_off"}), base),
        (early, _ordinary(start, shift_id="next", overtime="cash_after")),
    ):
        with pytest.raises(ValueError, match="overtime"):
            price_nsw_nursing_shifts(_wages(), _roster(*shifts))


def test_overtime_requires_cash_scope_and_paid_meal_review() -> None:
    """Exclude unreviewed, short-week, minimum, leave and overlapping cases."""
    start = _START.replace(hour=8)
    base = _ordinary(start)
    after = start + timedelta(hours=2)
    late = _ordinary(after, shift_id="late", overtime="cash_after")
    for basis in ("permanent_part_time", "casual_under_38h"):
        with pytest.raises(ValueError, match="overtime"):
            price_nsw_nursing_shifts(_wages(), _roster(base, late, basis=basis))
    for changes in (
        {"minimum": _minimum()},
        {"holiday_election": "cash"},
        {"cancellation": _cancel(after, "rostered_overtime", 10)},
        {
            "unpaid_meals": (
                {
                    "starts_at": after + timedelta(minutes=30),
                    "ends_at": after + timedelta(hours=1),
                },
            ),
            "meal_review": "Unpaid",
        },
    ):
        with pytest.raises(ValueError, match="overtime"):
            price_nsw_nursing_shifts(
                _wages(),
                _roster(
                    base,
                    _ordinary(
                        after,
                        120,
                        shift_id="late",
                        overtime="cash_after",
                        **changes,
                    ),
                ),
            )
    with pytest.raises(ValueError, match="meal"):
        price_nsw_nursing_shifts(
            _wages(),
            _roster(
                base,
                _ordinary(after, 121, shift_id="late", overtime="cash_after"),
            ),
        )
    assert_that(
        price_nsw_nursing_shifts(_wages(), _roster(base, late)).prices.total
        == Fraction(200),
    )


def _overtime_window(
    start: datetime,
    end: datetime,
    **changes: object,
) -> NswRestWindow:
    return NswRestWindow.model_validate(
        {
            "basis": "standard_roster",
            "scope": "between_shifts",
            "starts_at": start,
            "ends_at": end,
            "history_complete": True,
            "review": "Reviewed synthetic gap between ordinary shifts",
            "other_duty": (),
        }
        | changes,
    )


def test_rest_after_extension_prices_the_following_shift_once(tmp_path: Path) -> None:
    """One hour of directed work restarts the full break at release."""
    end = _START.replace(hour=20)
    start = end + timedelta(hours=12)
    case = _roster(
        _ordinary(end - timedelta(hours=4), 240),
        _ordinary(
            end,
            180,
            shift_id="extra",
            overtime="cash_after",
            meal_review="Paid",
        ),
        night_periods=_NIGHT_PERIODS,
        rest_window=_overtime_window(
            end,
            start,
            next_shift={
                "starts_at": start,
                "ends_at": start + timedelta(hours=4),
                "action": "directed",
                "directed_until": start + timedelta(hours=1),
                "evidence": "Fictional direction to work the first hour",
            },
        ),
    )
    result = price_nsw_nursing_shifts(_shift_release(), case)
    args, output = inputs(tmp_path, case.model_dump_json(), _shift_release())
    assert_that(main(args) == 0)
    run = TypeAdapter(NswNursingShiftsRun).validate_json(output.read_bytes())
    assert_that(run.result == result)
    assert_that(result.prices.total == Fraction(392))
    rest = result.rest
    assert_that(rest is not None)
    if rest is not None:
        assert_that(not rest.sufficient and rest.longest_hours == Fraction(9))
        assert_that(rest.rest_until == start + timedelta(hours=1))
        payment = rest.payment
        assert_that(payment is not None)
        if payment is not None:
            assert_that(
                payment.protected_hours == Fraction(3) and payment.directed_hours == 1,
            )
            assert_that(payment.rest_until == start + timedelta(hours=11))
            assert_that(payment.prices.total == Fraction(200))


def test_rest_after_day_off_clips_work_and_ignores_cancellation() -> None:
    """Only the portion inside the lookback counts, even across Sunday midnight."""
    end = _START.replace(hour=8)
    start = end - timedelta(days=1)
    prior = _ordinary(start - timedelta(hours=1), 300, overtime="cash_day_off")
    cancelled = start + timedelta(hours=9)
    last = start + timedelta(hours=14)
    duties = (
        prior,
        _ordinary(
            cancelled,
            shift_id="withdrawn",
            cancellation=_cancel(cancelled, "rostered_overtime", 10),
        ),
        _ordinary(last, 60, shift_id="late", overtime="cash_day_off"),
    )
    window = _overtime_window(start, end, scope="nonordinary_weekend_or_holiday")
    result = price_nsw_nursing_shifts(
        _shift_release(),
        _roster(*duties, rest_window=window),
    )
    assert_that(result.rest is not None and result.rest.sufficient)
    assert_that(result.rest is not None and result.rest.longest_hours == Fraction(10))
    split = {"starts_at": cancelled, "ends_at": cancelled + timedelta(hours=1)}
    window = _overtime_window(start, end, scope="rostered_day_off", other_duty=(split,))
    response = price_nsw_nursing_shifts(
        _shift_release(),
        _roster(*duties, rest_window=window),
    )
    assert_that(
        response.rest is not None and response.rest.longest_hours == Fraction(9),
    )
    assert_that(response.rest is not None and not response.rest.sufficient)


def test_rest_after_day_off_uses_paid_segments_and_reviewed_exception() -> None:
    """An unpaid break at the edge of the window does not interrupt rest."""
    start = _START.replace(hour=8)
    end = start + timedelta(days=1)
    meal = {
        "starts_at": start - timedelta(minutes=15),
        "ends_at": start + timedelta(minutes=45),
    }
    first = _ordinary(
        start - timedelta(hours=1),
        180,
        overtime="cash_day_off",
        unpaid_meals=(meal,),
        meal_review="Reviewed unpaid meal",
    )
    last = _ordinary(
        start + timedelta(hours=10),
        360,
        shift_id="late",
        overtime="cash_day_off",
        meal_review="Paid intervals",
    )
    window = _overtime_window(
        start,
        end,
        scope="rostered_day_off",
        exception="shift_exchange",
        exception_evidence="Reviewed exchange",
    )
    result = price_nsw_nursing_shifts(
        _shift_release(),
        _roster(first, last, rest_window=window),
    )
    assert_that(result.rest is not None and result.rest.sufficient)
    assert_that(result.rest is not None and result.rest.required_hours == Fraction(8))
    with pytest.raises(ValueError, match="weekend or holiday"):
        price_nsw_nursing_shifts(
            _shift_release(),
            _roster(
                first,
                last,
                rest_window=window.model_copy(
                    update={"scope": "nonordinary_weekend_or_holiday"},
                ),
            ),
        )


def test_rest_after_overtime_requires_the_right_work_and_window() -> None:
    """An ordinary block or another payment must never count as overtime."""
    start = _START.replace(hour=20)
    end = start + timedelta(hours=12)
    normal = _ordinary(start - timedelta(hours=2))
    extra = _ordinary(start, 120, shift_id="extra", overtime="cash_after")
    day = _ordinary(start, 120, overtime="cash_day_off")
    window = _overtime_window(start, end)
    for case in (
        _roster(normal, rest_window=window),
        _roster(day, rest_window=window),
        _roster(
            normal,
            extra,
            rest_window=_overtime_window(start + timedelta(hours=1), end),
        ),
        _roster(
            normal,
            extra,
            rest_window=_overtime_window(start, start + timedelta(hours=1)),
        ),
        _roster(
            normal,
            extra,
            _ordinary(end, shift_id="duplicate"),
            rest_window=window,
        ),
        _roster(
            normal,
            extra,
            rest_window=_overtime_window(
                start,
                end,
                other_duty=(
                    {"starts_at": start, "ends_at": start + timedelta(hours=1)},
                ),
            ),
        ),
        _roster(
            normal,
            extra,
            rest_window=_overtime_window(
                end - timedelta(hours=24),
                end,
                scope="rostered_day_off",
            ),
        ),
    ):
        with pytest.raises(ValueError, match=r"window|overlap"):
            price_nsw_nursing_shifts(
                _shift_release(),
                case.model_copy(update={"night_periods": _NIGHT_PERIODS}),
            )
