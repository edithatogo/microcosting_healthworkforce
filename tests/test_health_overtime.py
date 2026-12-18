# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check reviewed MA000027 overtime against fictional events and hours."""

from datetime import date, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
from typing import Literal
from zoneinfo import ZoneInfo
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.health_allowances import (
    HealthActivityRequest,
    HealthAllowanceShift,
    HealthAllowanceWeek,
    HealthExpenseWeek,
    HealthHeatGroup,
    HealthMealShift,
    HealthTrip,
    HealthUniformLeave,
    HealthWeeklyRequest,
    price_health_activity,
    price_health_weekly,
)
from microcosting_healthworkforce.health_overtime import (
    HealthAgreement,
    HealthDuty,
    HealthLeaveRequest,
    HealthOnCallPeriod,
    HealthOnCallRequest,
    HealthOvertimeRequest,
    HealthPaidInterval,
    HealthRestRequest,
    HealthRestRoster,
    HealthTimeOffRequest,
    price_health_leave,
    price_health_on_call,
    price_health_overtime,
    price_health_rest,
    price_health_time_off,
)
from microcosting_healthworkforce.pay_period_effective import PeriodCalendar
from microcosting_healthworkforce.roster_costing import HolidayCalendar, PartDayHoliday
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.started_units import TimedExposure
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    HealthActivityRun,
    HealthLeaveRun,
    HealthOnCallRun,
    HealthOvertimeRun,
    HealthRestRun,
    HealthTimeOffRun,
    HealthWeeklyRun,
    main,
)
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote
from tests.test_unit_quotes_cli import inputs

_SOURCE = "ma000027-official-award-source-20261201"
_DIGEST = "0a35755a0bd01020ff71218b29a7c10e6240a4b4cccfd53d0ae3c6967b5dff74"
_ZONE = ZoneInfo("Australia/Brisbane")
_START = datetime(2026, 12, 1, 15, tzinfo=_ZONE)
_BOUNDARY = date(2026, 12, 5)
_CALENDAR = HolidayCalendar(
    calendar_id="fictional-calendar",
    jurisdiction="QLD",
    locality="Brisbane",
    timezone=_ZONE.key,
    effective_from=date(2026, 7, 1),
    effective_to=date(2027, 1, 1),
    holidays=(),
    source_id="calendar",
    source_sha256="c" * 64,
    citation="Fictional example",
    complete=True,
)


def _release(digest: str = _DIGEST) -> UnitQuoteRelease:
    return UnitQuoteRelease(
        release_id="fictional-hourly-rates",
        currency="AUD",
        as_known_on=date(2026, 12, 12),
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(
            records=(
                source(source_id=_SOURCE, sha256=digest, kind="synthetic"),
                source(source_id="calendar", sha256="c" * 64, kind="synthetic"),
            ),
        ),
        quotes=tuple(
            quote(
                quote_id=key,
                component="ma000027-minimum-hourly",
                unit="hour",
                amount=Decimal(value),
                source_id=_SOURCE,
                source_sha256=digest,
                starts_on=first,
                ends_on=end,
            )
            for key, value, first, end in (
                ("early", "40", _CALENDAR.effective_from, _BOUNDARY),
                ("late", "48", _BOUNDARY, _CALENDAR.effective_to),
            )
        ),
    )


def _duty(start: datetime = _START, minutes: int = 30, **changes: object) -> HealthDuty:
    return HealthDuty.model_validate(
        {
            "duty_id": "one",
            "kind": "recall_after_leaving",
            "left_at": start - timedelta(minutes=5),
            "starts_at": start,
            "ends_at": start + timedelta(minutes=minutes),
        }
        | changes,
    )


def _series(
    *duties: HealthDuty,
    employment: Literal["full_time", "part_time", "casual"] = "full_time",
    calendar: HolidayCalendar = _CALENDAR,
) -> HealthOvertimeRequest:
    return HealthOvertimeRequest(
        employment_type=employment,
        duties=duties,
        calendar=calendar,
        quantity_kind="observed_use",
        roster_review="Fictional cash overtime after separate eligibility review",
        grouping="separate_duties",
        rate_basis="exact_multipliers",
        eligibility_verified=True,
        history_complete=True,
    )


def test_cli_paid_minimum_does_not_become_work(tmp_path: Path) -> None:
    """Review two distinct departures inside two hours, with one tier per return."""
    later = _duty(_START + timedelta(hours=1), 15, duty_id="two")
    case = _series(later, _duty(), employment="casual")
    rates = _release()
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, rates)
    assert_that(main(args) == 0)
    run = TypeAdapter(HealthOvertimeRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    assert_that(run.result == price_health_overtime(rates, case))
    segments = run.result.segments
    assert_that([s.duty_id for s in segments] == ["one", "two"])
    assert_that(sum(s.worked_hours for s in segments) == Fraction(3, 4))
    assert_that(sum(s.minimum_increment_hours for s in segments) == Fraction(13, 4))
    assert_that([r.cost for r in run.result.prices.rows] == [150, 150])
    assert_that(
        all(
            r.quantity.quantity_kind == "analyst_assumption"
            for r in run.result.prices.rows
        ),
    )


def test_continuation_and_recall_use_one_clock_per_duty() -> None:
    """Never stack the casual loading or apply a recall floor to ordinary overtime."""
    for kind, departure, amounts in (
        ("overtime", None, (30, 120, 160, 200)),
        ("recall_after_leaving", _START - timedelta(minutes=1), (120, 120, 160, 200)),
    ):
        for minutes, price in zip((30, 120, 150, 180), amounts, strict=True):
            duty = _duty(minutes=minutes, kind=kind, left_at=departure)
            for employment in ("full_time", "part_time", "casual"):
                case = _series(duty, employment=employment)
                with localcontext() as context:
                    context.prec = 2
                    result = price_health_overtime(_release(), case)
                factor = Fraction(5, 4) if employment == "casual" else 1
                assert_that(result.prices.total == price * factor)


def test_midnight_price_split_and_reviewed_minimum_placement() -> None:
    """Carry the first two hours through midnight, valuing the balance separately."""
    start = datetime(2026, 12, 4, 23, 30, tzinfo=_ZONE)
    cost = price_health_overtime(_release(), _series(_duty(start, 180)))
    assert_that([r.cost for r in cost.prices.rows] == [30, 204])
    short = _duty(start, 60)
    with pytest.raises(ValueError, match="minimum"):
        price_health_overtime(_release(), _series(short))
    for at, total in ((start, 126), (start + timedelta(minutes=30), 138)):
        selected = _duty(start, 60, minimum_at=at)
        result = price_health_overtime(_release(), _series(selected))
        assert_that(result.prices.total == total)
        assert_that(sum(s.worked_hours for s in result.segments) == 1)


def test_holiday_replaces_sunday_and_consumes_elapsed_time() -> None:
    """Split at both holiday edges without restarting the first two hours."""
    start = _START + timedelta(days=5)
    day = _CALENDAR.model_copy(update={"holidays": (start.date(),)})
    for calendar, price in ((_CALENDAR, 240), (day, 300)):
        case = _series(_duty(start), employment="casual", calendar=calendar)
        assert_that(price_health_overtime(_release(), case).prices.total == price)
    part = PartDayHoliday(
        starts_at=_START + timedelta(hours=1),
        ends_at=_START + timedelta(hours=2),
    )
    case = _series(
        _duty(minutes=180),
        calendar=_CALENDAR.model_copy(update={"part_day_holidays": (part,)}),
    )
    result = price_health_overtime(_release(), case)
    assert_that([r.cost for r in result.prices.rows] == [60, 100, 80])


def test_reject_incomplete_or_ambiguous_duties() -> None:
    """Guard tier resets, departures, paid breaks and evidence."""
    case = _series(_duty())
    later = _START + timedelta(hours=1)
    adjacent = _duty(
        _START + timedelta(minutes=30),
        duty_id="two",
        kind="overtime",
        left_at=None,
    )
    for message, changes in (
        ("history", {"history_complete": False}),
        ("eligibility", {"eligibility_verified": False}),
        ("unique", {"duties": (_duty(), _duty(later, duty_id=" one "))}),
        (
            "departure",
            {"duties": (_duty(), _duty(later, duty_id="two", left_at=_START))},
        ),
        ("contiguous", {"duties": (_duty(), adjacent)}),
        ("departure", {"duties": (_duty(left_at=None),)}),
        ("departure", {"duties": (_duty(kind="overtime"),)}),
        ("paid breaks", {"duties": (_duty(minutes=241),)}),
        ("minimum", {"duties": (_duty(minimum_at=later),)}),
        ("knowledge", {"duties": (_duty(_START + timedelta(days=13)),)}),
    ):
        with pytest.raises(ValueError, match=message):
            price_health_overtime(_release(), case.model_copy(update=changes))


def test_source_calendar_and_quote_guards() -> None:
    """Reject inapplicable clocks, rates, units and source substitutions."""
    case = _series(_duty())
    for changes in (
        {"jurisdiction": "VIC"},
        {"timezone": "UTC"},
        {"timezone": "Australia/Invalid"},
        {"effective_to": date(2026, 12, 1)},
        {"source_sha256": "f" * 64},
    ):
        with pytest.raises(ValueError, match="calendar"):
            price_health_overtime(
                _release(),
                _series(_duty(), calendar=_CALENDAR.model_copy(update=changes)),
            )
    rates = _release()
    for invalid in (
        _release("e" * 64),
        rates.model_copy(update={"quotes": rates.quotes[1:]}),
        rates.model_copy(update={"currency": "USD"}),
    ):
        with pytest.raises(ValueError, match=r"minimum|AUD"):
            price_health_overtime(invalid, case)


def test_explicit_printed_rate_basis_preserves_half_cent_difference() -> None:
    """A two-hour floor at 43.67 differs by a cent from doubling 43.665."""
    rates = _release()
    wage = rates.quotes[0].model_copy(update={"amount": Decimal("29.11")})
    first = wage.model_copy(
        update={
            "component": "ma000027-overtime-150",
            "quote_id": "first",
            "amount": Decimal("43.67"),
        },
    )
    second = wage.model_copy(
        update={
            "component": "ma000027-overtime-200",
            "quote_id": "second",
            "amount": Decimal("58.22"),
        },
    )
    reviewed = rates.model_copy(update={"quotes": (wage, first, second)})
    exact = _series(_duty())
    printed = exact.model_copy(update={"rate_basis": "published_hourly"})
    assert_that(
        price_health_overtime(reviewed, exact).prices.total == Fraction("87.33"),
    )
    assert_that(
        price_health_overtime(reviewed, printed).prices.total == Fraction("87.34"),
    )
    extended = printed.model_copy(update={"duties": (_duty(minutes=150),)})
    rows = price_health_overtime(reviewed, extended).prices.rows
    assert_that([r.quote.quote_id for r in rows] == ["first", "second"])
    assert_that([r.quantity.quantity for r in rows] == [2, Fraction(1, 2)])
    for wrong in ((), (first.model_copy(update={"amount": Decimal("43.66")}),)):
        with pytest.raises(ValueError, match="published"):
            price_health_overtime(
                rates.model_copy(update={"quotes": (wage, *wrong)}),
                printed,
            )
    with pytest.raises(ValueError, match="casual"):
        price_health_overtime(
            reviewed,
            printed.model_copy(update={"employment_type": "casual"}),
        )


def test_crossing_requires_exact_placement_and_covers_both_dates() -> None:
    """Reject the exclusive end as a top-up instant and any missing second rate."""
    start = datetime(2026, 12, 4, 23, 30, tzinfo=_ZONE)
    with pytest.raises(ValueError, match="inside"):
        price_health_overtime(
            _release(),
            _series(_duty(start, 60, minimum_at=start + timedelta(hours=1))),
        )
    rates = _release()
    with pytest.raises(ValueError, match="minimum"):
        price_health_overtime(
            rates.model_copy(update={"quotes": rates.quotes[:1]}),
            _series(_duty(start, 120)),
        )


_MIDNIGHT = _START + timedelta(hours=9)


def _interval(start: int, end: int) -> HealthPaidInterval:
    return HealthPaidInterval(
        starts_at=_MIDNIGHT + timedelta(hours=start),
        ends_at=_MIDNIGHT + timedelta(hours=end),
        shiftwork=False,
    )


def _rest(**changes: object) -> HealthRestRequest:
    roster = HealthRestRoster.model_validate(
        {
            "previous_workday": _START.date(),
            "action": "released",
            "ordinary_basis": "rostered_schedule_c",
            "review": "Fictional next roster, direction and breaks checked",
            "history_complete": True,
            "intervals": (_interval(13, 17), _interval(8, 12)),
        }
        | changes,
    )
    return HealthRestRequest(
        overtime=_series(_duty(_MIDNIGHT - timedelta(minutes=30))),
        roster=roster,
    )


def test_rest_cli_resets_clock_at_release(tmp_path: Path) -> None:
    """Two directed hours replace ordinary pay and restart a full ten hours."""
    case = _rest(action="directed", directed_until=_MIDNIGHT + timedelta(hours=10))
    rates = _release()
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, rates)
    assert_that(main(args) == Fraction(0))
    run = TypeAdapter(HealthRestRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    result = run.result
    assert_that(result == price_health_rest(rates, case))
    assert_that(result.off_duty_hours == Fraction(8) and not result.sufficient)
    assert_that(result.rest_until == _MIDNIGHT + timedelta(hours=20))
    assert_that(
        [s.kind for s in result.segments] == ["directed", "protected", "protected"],
    )
    assert_that([r.cost for r in result.prices.rows] == [160, 80, 160])
    assert_that(
        result.overtime.prices.total == Fraction(120) and result.total == Fraction(520),
    )


def test_rest_uses_last_actual_end_and_exact_threshold() -> None:
    """Two recalls do not extend elapsed work, and unpaid meals cost nothing."""
    case = _rest()
    history = _series(*case.overtime.duties, _duty(duty_id="earlier"))
    result = price_health_rest(
        _release(),
        case.model_copy(update={"overtime": history}),
    )
    assert_that(
        result.off_duty_hours == Fraction(8)
        and result.rest_until == _MIDNIGHT + timedelta(hours=10),
    )
    assert_that(
        [(s.kind, s.hours) for s in result.segments]
        == [("protected", 2), ("ordinary", 2), ("ordinary", 4)],
    )
    assert_that(result.total == Fraction(560))
    at_limit = _interval(10, 12)
    normal = price_health_rest(
        _release(),
        _rest(intervals=(at_limit,), action="normal"),
    )
    assert_that(
        normal.sufficient
        and normal.off_duty_hours == Fraction(10)
        and normal.total == Fraction(200),
    )
    early = at_limit.model_copy(
        update={"starts_at": at_limit.starts_at - timedelta.resolution},
    )
    short = price_health_rest(_release(), _rest(intervals=(early,)))
    assert_that(short.segments[0].hours == Fraction(1, 3600000000))
    assert_that(short.segments[1].hours == Fraction(2))


def _columns(**amounts: str) -> UnitQuoteRelease:
    rates = _release()
    columns = tuple(
        rates.quotes[0].model_copy(
            update={
                "quote_id": name,
                "component": f"ma000027-ordinary-{name}",
                "amount": Decimal(value),
                "ends_on": _CALENDAR.effective_to,
            },
        )
        for name, value in amounts.items()
    )
    return rates.model_copy(update={"quotes": (*rates.quotes, *columns)})


def test_casual_direction_and_paid_absence_cross_holiday() -> None:
    """Do not stack casual, shift and holiday premiums, or pay an unpaid gap."""
    part = PartDayHoliday(
        starts_at=_MIDNIGHT + timedelta(hours=9),
        ends_at=_MIDNIGHT + timedelta(hours=11),
    )
    shift = _interval(8, 12).model_copy(update={"shiftwork": True})
    case = _rest(
        intervals=(shift,),
        action="directed",
        directed_until=_MIDNIGHT + timedelta(hours=10),
    )
    ot = _series(
        *case.overtime.duties,
        employment="casual",
        calendar=_CALENDAR.model_copy(update={"part_day_holidays": (part,)}),
    )
    updated = case.model_copy(update={"overtime": ot})
    for rates in (_release(), _columns(public_holiday="109.99", weekday_shift="56")):
        with pytest.raises(ValueError, match="published"):
            price_health_rest(rates, updated)
    result = price_health_rest(
        _columns(public_holiday="110", weekday_shift="56"),
        updated,
    )
    assert_that([r.cost for r in result.prices.rows] == [100, 100, 110, 56])
    assert_that(result.total == Fraction(516))


def test_clock_change_and_weekend_price() -> None:
    """Sydney spring change removes one elapsed hour from the ten shown."""
    zone = ZoneInfo("Australia/Sydney")
    end = datetime(2026, 10, 4, 0, tzinfo=zone)
    paid = HealthPaidInterval(
        starts_at=end + timedelta(hours=10),
        ends_at=end + timedelta(hours=12),
        shiftwork=True,
    )
    case = _rest(previous_workday=date(2026, 10, 3), intervals=(paid,))
    ot = _series(
        _duty(end - timedelta(minutes=30)),
        calendar=_CALENDAR.model_copy(update={"timezone": zone.key}),
    )
    result = price_health_rest(
        _columns(weekend="60"),
        case.model_copy(update={"overtime": ot}),
    )
    assert_that(result.off_duty_hours == Fraction(9))
    assert_that([s.kind for s in result.segments] == ["protected", "ordinary"])
    assert_that([r.cost for r in result.prices.rows] == [60, 60])


def test_reviewed_rest_refuses_inconsistent_rosters() -> None:
    """Require complete, adjacent paid time and consistent direction evidence."""
    for changes in (
        {"history_complete": False},
        {"review": " "},
        {"previous_workday": _MIDNIGHT.date()},
        {"action": "normal"},
        {"intervals": (_interval(10, 12),)},
        {"intervals": (_interval(-1, 4),)},
        {"intervals": (_interval(8, 12), _interval(11, 14))},
        {"intervals": (_interval(8, 19),)},
        {"action": "directed"},
        {"directed_until": _MIDNIGHT + timedelta(hours=9)},
        *(
            {"action": "directed", "directed_until": _MIDNIGHT + timedelta(minutes=n)}
            for n in (480, 750, 1080)
        ),
    ):
        with pytest.raises(ValueError, match=r"roster|direct|rest|blank"):
            price_health_rest(_release(), _rest(**changes))
    with pytest.raises(ValueError, match="knowledge"):
        price_health_rest(
            _release().model_copy(update={"as_known_on": _START.date()}),
            _rest(),
        )


def _span(start: datetime, minutes: int) -> TimedExposure:
    return TimedExposure(starts_at=start, ends_at=start + timedelta(minutes=minutes))


def _agreement(**changes: object) -> HealthAgreement:
    return HealthAgreement.model_validate(
        {
            "agreement_id": "fictional-record",
            "terms_verified": True,
            "record_retained": True,
            "history_complete": True,
            "review": "Fictional written terms and allocation verified",
            "periods": PeriodCalendar(
                calendar_id="fictional",
                complete=True,
                boundaries=tuple(
                    _MIDNIGHT + timedelta(days=7 * i) for i in range(-1, 30)
                ),
            ),
            "covered": (_span(_START, 30),),
            "agreed_at": _START + timedelta(hours=4),
            "as_at": _MIDNIGHT + timedelta(days=9),
            "allocation": "oldest_worked_first",
            "expiry_basis": "six_month_anniversary_midnight",
            "taken": (),
        }
        | changes,
    )


def _time_off(**changes: object) -> HealthTimeOffRequest:
    return HealthTimeOffRequest(
        overtime=_series(_duty()),
        agreement=_agreement(**changes),
    )


def test_time_off_recall_cli(tmp_path: Path) -> None:
    """Bank only actual worked hours, then cash out a partly used return."""
    case = _time_off(
        taken=(_span(_MIDNIGHT + timedelta(hours=10), 15),),
        requested_at=_MIDNIGHT + timedelta(days=7),
    )
    rates = _release()
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, rates)
    assert_that(main(args) == 0)
    run = TypeAdapter(HealthTimeOffRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    result = run.result
    assert_that(result == price_health_time_off(rates, case))
    assert_that(
        (result.cash_outside_agreement, result.cash_triggered, result.cash_total)
        == (90, 15, 105),
    )
    (piece,) = result.portions
    assert_that(
        (piece.hours, piece.used, piece.remaining)
        == (Fraction(1, 2), Fraction(1, 4), Fraction(1, 4)),
    )
    assert_that(piece.status == "requested")
    assert_that(
        piece.pay_period
        == TimedExposure(
            starts_at=_MIDNIGHT + timedelta(days=14),
            ends_at=_MIDNIGHT + timedelta(days=21),
        ),
    )


def test_partial_credits_use_original_tiers_and_no_later_pay_rise() -> None:
    """Apply the oldest half hour at 150% and the balance at 200%."""
    case = HealthTimeOffRequest(
        overtime=_series(_duty(minutes=180, kind="overtime", left_at=None)),
        agreement=_agreement(
            covered=(_span(_START + timedelta(minutes=90), 90),),
            taken=(_span(_MIDNIGHT + timedelta(days=5), 45),),
        ),
    )
    pending = price_health_time_off(_release(), case)
    assert_that([p.status for p in pending.portions] == ["used", "banked"])
    assert_that([p.used for p in pending.portions] == [Fraction(1, 2), Fraction(1, 4)])
    assert_that((pending.cash_total, pending.banked_value) == (90, 60))
    end = case.agreement.model_copy(update={"terminated_at": case.agreement.as_at})
    final = price_health_time_off(
        _release(),
        case.model_copy(update={"agreement": end}),
    )
    assert_that((final.cash_total, final.banked_value) == (150, 0))
    assert_that(
        final.portions[1].status == "terminated"
        and final.portions[1].pay_period is None,
    )


def test_expiry_and_exact_period_boundary() -> None:
    """Expiry at a period boundary uses that immediately following period."""
    expiry = datetime(2027, 6, 1, tzinfo=_ZONE)
    periods = PeriodCalendar(
        calendar_id="test",
        boundaries=tuple(expiry + timedelta(days=i * 7) for i in range(-27, 3)),
        complete=True,
    )
    for at, status, amount in (
        (expiry - timedelta.resolution, "banked", 90),
        (expiry, "expired", 120),
    ):
        case = _time_off(as_at=at, periods=periods)
        scenario = case.overtime.model_copy(
            update={"quantity_kind": "analyst_assumption"},
        )
        result = price_health_time_off(
            _release(),
            case.model_copy(update={"overtime": scenario}),
        )
        (row,) = result.portions
        assert_that(row.expires_at == expiry and row.status == status)
        assert_that(result.cash_total == amount)
        if status == "expired":
            assert_that(row.pay_period == _span(expiry, 7 * 24 * 60))
    with pytest.raises(ValueError, match="knowledge"):
        price_health_time_off(_release(), _time_off(as_at=expiry))


def test_credit_calendar_month_end_and_minimum_valuation() -> None:
    """A 31 August casual recall reaches the last day in February."""
    start = datetime(2026, 8, 31, 20, tzinfo=_ZONE)
    periods = PeriodCalendar(
        calendar_id="weekly",
        complete=True,
        boundaries=tuple(start + timedelta(days=7 * i) for i in range(30)),
    )
    case = HealthTimeOffRequest(
        overtime=_series(_duty(start), employment="casual"),
        agreement=_agreement(
            covered=(_span(start, 30),),
            periods=periods,
            agreed_at=start + timedelta(hours=2),
        ),
    )
    result = price_health_time_off(_release(), case)
    assert_that(result.portions[0].expires_at == datetime(2027, 2, 28, tzinfo=_ZONE))
    assert_that(
        (result.cash_total, result.banked_value)
        == (Fraction("112.50"), Fraction("37.50")),
    )


def test_agreement_rejects_gaps_and_duplicate_or_late_use() -> None:
    """Reject unverified terms, reused minutes and unqualified pay periods."""
    use = _span(_MIDNIGHT + timedelta(hours=8), 30)
    short = PeriodCalendar(
        calendar_id="short",
        complete=True,
        boundaries=(_MIDNIGHT - timedelta(days=7), _MIDNIGHT),
    )
    for changes in (
        {"terms_verified": False},
        {"history_complete": False},
        {"record_retained": False},
        {"agreed_at": _START},
        {"as_at": _START},
        {"covered": (_span(_START, 31),)},
        {"covered": (_span(_START, 30), _span(_START, 5))},
        {"taken": (use, use)},
        {"taken": (_span(_START, 1),)},
        {"taken": (_span(_MIDNIGHT, 31),)},
        {"taken": (use,), "requested_at": _MIDNIGHT},
        {"taken": (use,), "terminated_at": _MIDNIGHT},
        {"requested_at": _MIDNIGHT, "periods": short},
        {"requested_at": _MIDNIGHT + timedelta(days=21)},
        {"terminated_at": _MIDNIGHT, "requested_at": _MIDNIGHT + timedelta(hours=1)},
    ):
        with pytest.raises(ValueError, match=r"agreement|period|time off|history"):
            price_health_time_off(_release(), _time_off(**changes))
    later = _duty(_MIDNIGHT + timedelta(hours=2), duty_id="later")
    case = HealthTimeOffRequest(
        overtime=_series(_duty(), later),
        agreement=_agreement(agreed_at=_MIDNIGHT + timedelta(hours=4)),
    )
    with pytest.raises(ValueError, match="period"):
        price_health_time_off(_release(), case)


def test_use_spanning_first_expiry_and_late_agreement() -> None:
    """Allocate the final 15 minutes before expiry and use the next day afterwards."""
    first = datetime(2026, 12, 1, 23, 30, tzinfo=_ZONE)
    expiry = datetime(2027, 6, 1, tzinfo=_ZONE)
    later = _MIDNIGHT + timedelta(hours=1)
    history = _series(_duty(first), _duty(later, duty_id="second"))
    periods = PeriodCalendar(
        calendar_id="weekly",
        complete=True,
        boundaries=tuple(_START + timedelta(days=i * 7) for i in range(30)),
    )
    agreement = _agreement(
        periods=periods,
        agreed_at=later + timedelta(hours=1),
        covered=(_span(later, 30), _span(first, 30)),
        taken=(_span(expiry - timedelta(minutes=15), 45),),
        as_at=expiry + timedelta(hours=1),
    )
    case = HealthTimeOffRequest(
        overtime=history.model_copy(update={"quantity_kind": "analyst_assumption"}),
        agreement=agreement,
    )
    result = price_health_time_off(_release(), case)
    assert_that([p.used for p in result.portions] == [Fraction(1, 4), Fraction(1, 2)])
    assert_that([p.status for p in result.portions] == ["expired", "used"])
    assert_that((result.cash_total, result.cash_triggered) == (195, 15))
    for changes in (
        {"agreed_at": expiry, "taken": ()},
        {"taken": (_span(expiry, 31),)},
    ):
        late = agreement.model_copy(update=changes)
        with pytest.raises(ValueError, match=r"expiry|unexpired"):
            price_health_time_off(
                _release(),
                case.model_copy(update={"agreement": late}),
            )


def _on_call_rates() -> UnitQuoteRelease:
    release = _release()
    prices = tuple(
        release.quotes[0].model_copy(
            update={
                "quote_id": key,
                "component": f"ma000027-on-call-{key}",
                "amount": Decimal(value),
                "unit": "24_hours_or_part",
                "ends_on": _CALENDAR.effective_to,
            },
        )
        for key, value in (
            ("monday_to_saturday", "26.34"),
            ("sunday_or_public_holiday", "52.56"),
        )
    )
    return release.model_copy(update={"quotes": (*release.quotes, *prices)})


def _call(
    start: datetime,
    duration: timedelta,
    *choices: datetime,
    name: str = "one",
) -> HealthOnCallPeriod:
    return HealthOnCallPeriod(
        period_id=name,
        starts_at=start,
        ends_at=start + duration,
        mixed_at=choices,
    )


def _weekly_payroll() -> PeriodCalendar:
    payroll = datetime(2026, 6, 29, tzinfo=_ZONE)
    return PeriodCalendar(
        calendar_id="weekly",
        complete=True,
        boundaries=tuple(payroll + timedelta(weeks=i) for i in range(3)),
    )


def _on_call(*periods: HealthOnCallPeriod, **changes: object) -> HealthOnCallRequest:
    return HealthOnCallRequest.model_validate(
        {
            "calendar": _CALENDAR,
            "pay_periods": _weekly_payroll(),
            "periods": periods,
            "quantity_kind": "observed_use",
            "eligibility_verified": True,
            "history_complete": True,
            "grouping": "elapsed_24h_per_period",
            "recall_interaction": "no_returns",
            "roster_review": "Fictional direction, allocation and recall review",
        }
        | changes,
    )


def test_on_call_cli_with_repeat_returns(tmp_path: Path) -> None:
    """Keep the full allowance and two separate qualifying recall guarantees."""
    request = _on_call(
        _call(_START, timedelta(hours=2)),
        recall_interaction="allowance_plus_recalls",
        recalls=_series(_duty(), _duty(_START + timedelta(hours=1), 15, duty_id="two")),
    )
    rates = _on_call_rates()
    payload = request.model_dump_json()
    args, output = inputs(tmp_path, payload, rates)
    assert_that(main(args) == 0)
    run = TypeAdapter(HealthOnCallRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    result = run.result
    assert_that(result == price_health_on_call(rates, request))
    assert_that(
        result.recalls is not None and result.recalls.prices.total == Fraction(240),
    )
    assert_that(
        result.prices.total == Fraction("26.34") and result.total == Fraction("266.34"),
    )
    assert_that(result.blocks[0].recall_ids == ("one", "two"))


def test_on_call_24_hours_and_part_day_choice() -> None:
    """Preserve the elapsed clock and require the reviewed side of a mixed period."""
    start = _START + timedelta(days=4)
    midnight = start + timedelta(hours=9)
    day = timedelta(days=1)
    rates = _on_call_rates()
    for choice, total in ((start, "26.34"), (midnight, "52.56")):
        result = price_health_on_call(rates, _on_call(_call(start, day, choice)))
        (block,) = result.blocks
        assert_that((block.standard_hours, block.premium_hours) == (9, 15))
        assert_that(result.total == Fraction(total))
    longer = price_health_on_call(
        rates,
        _on_call(_call(start, day + timedelta.resolution, start)),
    )
    assert_that(
        [r.cost for r in longer.prices.rows] == [Fraction("26.34"), Fraction("52.56")],
    )
    part = PartDayHoliday(
        starts_at=_START + timedelta(hours=1),
        ends_at=_START + timedelta(hours=2),
    )
    calendar = _CALENDAR.model_copy(update={"part_day_holidays": (part,)})
    for at, amount in ((part.starts_at, "52.56"), (part.ends_at, "26.34")):
        case = _on_call(_call(_START, timedelta(hours=3), at), calendar=calendar)
        result = price_health_on_call(rates, case)
        assert_that(result.total == Fraction(amount))
        assert_that(result.blocks[0].premium_hours == 1)


def test_on_call_separate_periods_and_multiple_choices() -> None:
    """Price two mixed windows in one stretch and order separate duties by time."""
    start = _START + timedelta(days=4)
    day = timedelta(days=1)
    first = _call(start, 2 * day, start, start + day)
    last = _call(start + 3 * day, timedelta(minutes=1), name="last")
    result = price_health_on_call(_on_call_rates(), _on_call(last, first))
    assert_that(
        [row.quote.quote_id for row in result.prices.rows]
        == ["monday_to_saturday", "sunday_or_public_holiday", "monday_to_saturday"],
    )
    assert_that(
        [(b.standard_hours, b.premium_hours) for b in result.blocks]
        == [(9, 15), (15, 9), (Fraction(1, 60), 0)],
    )
    for choices in (
        (),
        (start,),
        (start, start),
        (start + day, start),
        (start, start + 2 * day),
        (start, start + day, start + day),
    ):
        with pytest.raises(ValueError, match="mixed"):
            price_health_on_call(
                _on_call_rates(),
                _on_call(_call(start, 2 * day, *choices)),
            )


def test_on_call_effective_date_and_spring_clock() -> None:
    """Exclude a straddling pay period and price a 23-hour local Sunday."""
    first = datetime(2026, 7, 6, tzinfo=_ZONE)
    duration = timedelta(minutes=1)
    rates = _on_call_rates()
    with pytest.raises(ValueError, match="first full"):
        price_health_on_call(
            rates,
            _on_call(_call(first - timedelta.resolution, duration)),
        )
    result = price_health_on_call(rates, _on_call(_call(first, duration)))
    assert_that(result.effective_at == first)
    zone = ZoneInfo("Australia/Sydney")
    start = datetime(2026, 10, 4, tzinfo=zone)
    period = HealthOnCallPeriod(
        period_id="spring",
        starts_at=start,
        ends_at=start + timedelta(days=1),
    )
    calendar = _CALENDAR.model_copy(update={"timezone": zone.key})
    result = price_health_on_call(rates, _on_call(period, calendar=calendar))
    assert_that([b.premium_hours for b in result.blocks] == [23])


def test_on_call_rejects_unsupported_prices_and_rosters() -> None:
    """Reject unmatched rates, incomplete evidence and decisions outside the roster."""
    duty = _call(_START, timedelta(hours=1))
    case = _on_call(duty)
    rates = _on_call_rates()
    for changes in (
        {"amount": Decimal("26.35")},
        {"unit": "hour"},
        {"source_id": "calendar", "source_sha256": "c" * 64},
    ):
        altered = rates.quotes[2].model_copy(update=changes)
        with pytest.raises(ValueError, match="published"):
            price_health_on_call(
                rates.model_copy(update={"quotes": (*rates.quotes[:2], altered)}),
                case,
            )
    for changes in (
        {"currency": "USD"},
        {"as_known_on": date(2026, 12, 1)},
    ):
        with pytest.raises(ValueError, match=r"AUD|knowledge"):
            price_health_on_call(
                rates.model_copy(update=changes),
                _on_call(_call(_START, timedelta(hours=10))),
            )
    for changes in (
        {"history_complete": False},
        {"eligibility_verified": False},
        {"periods": (duty, duty)},
        {"periods": (duty, _call(duty.ends_at, timedelta(hours=1), name="two"))},
        {"periods": (_call(_START, timedelta(hours=1), _START),)},
        {"recall_interaction": "allowance_plus_recalls"},
        {"recalls": _series(_duty())},
    ):
        with pytest.raises(ValueError, match=r"period|mixed|recall|eligibility"):
            price_health_on_call(rates, _on_call(duty, **changes))
    for recalls in (
        _series(_duty(duty.ends_at)),
        _series(_duty(kind="overtime", left_at=None)),
        _series(
            _duty(),
            calendar=_CALENDAR.model_copy(update={"holidays": (_START.date(),)}),
        ),
        _series(_duty()).model_copy(update={"quantity_kind": "analyst_assumption"}),
    ):
        with pytest.raises(ValueError, match="recall"):
            price_health_on_call(
                rates,
                _on_call(
                    duty,
                    recalls=recalls,
                    recall_interaction="allowance_plus_recalls",
                ),
            )


def test_on_call_requires_complete_price_and_payroll_evidence() -> None:
    """Check even the unselected day and reject inconsistent pay cycles."""
    rates = _on_call_rates()
    saturday = _START + timedelta(days=4)
    mixed = _call(saturday, timedelta(hours=12), saturday)
    with pytest.raises(ValueError, match="published"):
        price_health_on_call(
            rates.model_copy(update={"quotes": rates.quotes[:-1]}),
            _on_call(mixed),
        )
    june = datetime(2026, 6, 1, tzinfo=_ZONE)
    july = june.replace(month=7)
    august = june.replace(month=8)
    periods = PeriodCalendar(
        calendar_id="agreed monthly",
        boundaries=(june, july, august),
        complete=True,
    )
    monthly = price_health_on_call(rates, _on_call(mixed, pay_periods=periods))
    assert_that(monthly.effective_at == july)
    wrong = periods.model_copy(
        update={"boundaries": (june, july, august + timedelta(hours=1))},
    )
    with pytest.raises(ValueError, match="pay periods"):
        price_health_on_call(rates, _on_call(mixed, pay_periods=wrong))


def _weekly_prices() -> UnitQuoteRelease:
    rates = _release()
    terms = (
        ("nauseous", "hour_or_part", "0.61", "3.29"),
        ("interpreting", "occasion", "1.34", "15.49"),
        ("uniform", "shift", "1.26", "6.41"),
        ("laundry", "shift", "0.33", "1.53"),
    )
    prices = tuple(
        rates.quotes[0].model_copy(
            update={
                "quote_id": f"{key}-{unit}",
                "component": f"ma000027-{key}",
                "unit": unit,
                "amount": Decimal(value),
                "ends_on": _CALENDAR.effective_to,
            },
        )
        for key, denominator, amount, limit in terms
        for unit, value in ((denominator, amount), ("week", limit))
    )
    return rates.model_copy(update={"quotes": prices})


def _week(**changes: object) -> HealthAllowanceWeek:
    return HealthAllowanceWeek.model_validate(
        {
            "starts_on": _START.date(),
            "shifts": (),
            "nauseous": (),
            "interpreting": (),
        }
        | changes,
    )


def _weekly(*weeks: HealthAllowanceWeek, **changes: object) -> HealthWeeklyRequest:
    return HealthWeeklyRequest.model_validate(
        {
            "weeks": weeks,
            "calendar": _CALENDAR,
            "pay_periods": _weekly_payroll(),
            "quantity_kind": "analyst_assumption",
            "history_complete": True,
            "eligibility_verified": True,
            "nauseous_grouping": "weekly_elapsed",
            "review": "Fictional eligible work, agreed uniform and separate laundry",
        }
        | changes,
    )


def _shifts(count: int) -> tuple[HealthAllowanceShift, ...]:
    return tuple(
        HealthAllowanceShift(
            shift_id=f"s{i}",
            starts_at=_START + timedelta(days=i),
            ends_at=_START + timedelta(days=i, hours=6),
            uniform=True,
            laundry=True,
        )
        for i in range(count)
    )


def test_weekly_limits_cli_and_reset(tmp_path: Path) -> None:
    """Compare all four amounts and show the adjustment once per week."""
    active = _week(
        shifts=_shifts(6),
        nauseous=(_span(_START, 1),),
        interpreting=tuple(_START + timedelta(minutes=i) for i in range(12)),
    )
    case = _weekly(_week(starts_on=date(2026, 12, 8)), active)
    rates = _weekly_prices()
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, rates)
    assert_that(main(args) == 0)
    run = TypeAdapter(HealthWeeklyRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    result = run.result
    assert_that(result == price_health_weekly(rates, case))
    assert_that(
        [row.paid for row in result.rows]
        == [Fraction(x) for x in ("3.29", "15.49", "6.41", "1.53", "0", "0", "0", "0")],
    )
    assert_that(result.total == Fraction("26.72"))
    assert_that(
        result.raw.total + sum(row.adjustment for row in result.rows) == result.total,
    )


def test_weekly_rounding_and_unlimited_amounts() -> None:
    """One extra minute changes a single started hour, before any weekly floor."""
    work = (_span(_START, 301), _span(_START + timedelta(days=1), 1))
    week = _week(shifts=_shifts(4), nauseous=work, interpreting=(_START,))
    for grouping, amount in (("weekly_elapsed", "3.66"), ("per_period", "4.27")):
        result = price_health_weekly(
            _weekly_prices(),
            _weekly(week, nauseous_grouping=grouping),
        )
        assert_that(
            [r.paid for r in result.rows]
            == [Fraction(x) for x in (amount, "1.34", "5.04", "1.32")],
        )
        assert_that(result.total == result.raw.total)


def _leave(**changes: object) -> HealthUniformLeave:
    return HealthUniformLeave.model_validate(
        {
            "kind": "personal_carer",
            "starts_on": _START.date(),
            "ends_before": date(2026, 12, 22),
            "share": Decimal(1),
            "basis": "prior_four",
            "prior_payments": tuple(
                Decimal(v) for v in ("1.26", "2.52", "3.78", "5.04")
            ),
        }
        | changes,
    )


def test_weekly_leave_exclusions_history_and_laundry() -> None:
    """At 21 days preserve the prior mean. At 22 exclude the full spell."""
    for leave, amount in (
        (_leave(), "3.15"),
        (_leave(basis="weekly", prior_payments=()), "6.41"),
        (_leave(kind="long_service", basis="excluded", prior_payments=()), "0"),
        (
            _leave(ends_before=date(2026, 12, 23), basis="excluded", prior_payments=()),
            "0",
        ),
    ):
        result = price_health_weekly(_weekly_prices(), _weekly(_week(leave=leave)))
        assert_that(result.total == Fraction(amount) and result.rows[3].paid == 0)
        assert_that(result.rows[2].leave == Fraction(amount))
    partial = _leave(starts_on=date(2026, 12, 5), share=Decimal("0.5"))
    result = price_health_weekly(
        _weekly_prices(),
        _weekly(_week(shifts=_shifts(4), leave=partial)),
    )
    assert_that(result.total == Fraction("7.73"))
    assert_that(result.rows[2].leave == Fraction("1.575"))


def test_weekly_rejects_incomplete_or_duplicate_activity() -> None:
    """Enforce local weeks, complete exposure, leave history and source support."""
    rates = _weekly_prices()
    for week in (
        _week(shifts=(_shifts(1)[0],) * 2),
        _week(nauseous=(_span(_START, 30),) * 2),
        _week(interpreting=(_START, _START)),
        _week(interpreting=(_START + timedelta(weeks=1),)),
        _week(nauseous=(_span(_START + timedelta(days=6), 600),)),
        _week(leave=_leave(), shifts=_shifts(1)),
        _week(leave=_leave(prior_payments=(Decimal(1),))),
        _week(leave=_leave(kind="long_service")),
        _week(leave=_leave(share=Decimal("0.5"))),
        _week(leave=_leave(starts_on=date(2026, 12, 11))),
    ):
        with pytest.raises(ValueError, match=r"week|leave|history|overlap|shift"):
            price_health_weekly(rates, _weekly(week))
    for case in (
        _weekly(_week(), _week()),
        _weekly(_week(), _week(starts_on=date(2026, 12, 6))),
        _weekly(_week(), history_complete=False),
        _weekly(_week(), eligibility_verified=False),
        _weekly(_week(starts_on=date(2026, 12, 7)), quantity_kind="observed_use"),
        _weekly(_week(starts_on=date(2026, 7, 1))),
        _weekly(_week(starts_on=date(2026, 12, 27))),
    ):
        with pytest.raises(
            ValueError,
            match=r"week|history|eligibility|knowledge|period|calendar",
        ):
            price_health_weekly(rates, case)
    for changes in ({"amount": Decimal("0.62")}, {"ends_on": _BOUNDARY}):
        mutated = rates.quotes[0].model_copy(update=changes)
        with pytest.raises(ValueError, match=r"published|week"):
            price_health_weekly(
                rates.model_copy(update={"quotes": (mutated, *rates.quotes[1:])}),
                _weekly(_week()),
            )


def test_weekly_history_is_consistent_across_weeks() -> None:
    """Prevent resetting prior payments or splitting continuous exposures."""
    rates = _weekly_prices()
    first = _week(leave=_leave())
    second = _week(starts_on=date(2026, 12, 8), leave=_leave())
    assert_that(
        price_health_weekly(rates, _weekly(first, second)).total == Fraction("6.30"),
    )
    for case in (
        _weekly(first, second.model_copy(update={"leave": None})),
        _weekly(
            first,
            second.model_copy(
                update={"leave": _leave(basis="weekly", prior_payments=())},
            ),
        ),
        _weekly(first, quantity_kind="observed_use"),
        _weekly(
            _week(nauseous=(_span(_START, 1), _span(_START + timedelta(minutes=1), 1))),
            nauseous_grouping="per_period",
        ),
    ):
        with pytest.raises(ValueError, match=r"leave|knowledge|exposure"):
            price_health_weekly(rates, case)


def _activity_prices() -> UnitQuoteRelease:
    base = _release()
    terms = (
        ("heat-40-to-46", "hour_or_part", "0.61"),
        ("heat-over-46", "hour_or_part", "0.73"),
        ("meal", "occasion", "17.30"),
        ("further-meal", "occasion", "15.60"),
        ("tools", "week", "13.41"),
        ("vehicle", "km", "1.01"),
    )
    prices = tuple(
        base.quotes[0].model_copy(
            update={
                "quote_id": key,
                "component": f"ma000027-{key}",
                "unit": unit,
                "amount": Decimal(amount),
                "ends_on": _CALENDAR.effective_to,
            },
        )
        for key, unit, amount in terms
    )
    return base.model_copy(update={"quotes": prices})


def _activity(**changes: object) -> HealthActivityRequest:
    return HealthActivityRequest.model_validate(
        {
            "calendar": _CALENDAR,
            "pay_periods": _weekly_payroll(),
            "quantity_kind": "analyst_assumption",
            "history_complete": True,
            "eligibility_verified": True,
            "review": "Fictional appointment and separate work groups",
            "heat": (),
            "meals": (),
            "weeks": (),
            "trips": (),
        }
        | changes,
    )


def _heat(minutes: int, **changes: object) -> HealthHeatGroup:
    return HealthHeatGroup.model_validate(
        {
            "entry_id": "exposure",
            "work": (_span(_START, minutes),),
            "site_since": date(1991, 8, 7),
            "artificial": True,
            "shade": True,
            "employer_measured": True,
            "celsius": Decimal("46.01"),
            "rounding": "all_started_hours",
            "rest_basis": "continuing_work",
        }
        | changes,
    )


def _meal(minutes: int, **changes: object) -> HealthMealShift:
    return HealthMealShift.model_validate(
        {
            "entry_id": "overtime",
            "work": (_span(_START, minutes),),
            "shiftworker": False,
            "usual_finish": _START,
            "required": True,
            "provision": "cash",
            "same_day_requested": True,
        }
        | changes,
    )


def _expenses(**changes: object) -> HealthExpenseWeek:
    return HealthExpenseWeek.model_validate(
        {
            "starts_on": _START.date(),
            "tools": "chef_or_cook_missing_tools",
            "board": "adult",
            "cafeteria": True,
        }
        | changes,
    )


def _trip(**changes: object) -> HealthTrip:
    return HealthTrip.model_validate(
        {
            "entry_id": "visit",
            "day": _START.date(),
            "km": Decimal("12.5"),
            "own_vehicle": True,
            "required": True,
            "authorised": True,
            "on_duty": True,
        }
        | changes,
    )


def test_activity_cli_reconciles_cost_cash_and_reductions(tmp_path: Path) -> None:
    """Combine the five kinds of activity once and retain separate signs."""
    case = _activity(
        heat=(_heat(121),),
        meals=(_meal(241),),
        weeks=(_expenses(),),
        trips=(_trip(),),
    )
    rates = _activity_prices()
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, rates)
    assert_that(main(args) == 0)
    run = TypeAdapter(HealthActivityRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    result = run.result
    assert_that(result == price_health_activity(rates, case))
    assert_that(result.rest_minutes == {"exposure": 20})
    assert_that(result.prices.total == Fraction("61.125"))
    (reduction,) = result.reductions
    assert_that(reduction.board == -Fraction("36.83"))
    assert_that(reduction.cafeteria == -Fraction("22.93"))
    assert_that(result.total == Fraction("1.365"))


def test_heat_exposure_separates_paid_rest_from_started_hours() -> None:
    """Heat rest depends on actual work and temperature independently of cash."""
    rates = _activity_prices()
    for exposure, cash, minutes in (
        (_heat(60), "0", 0),
        (_heat(61, celsius=Decimal(40)), "0", 0),
        (_heat(121, celsius=Decimal(46)), "1.83", 0),
        (_heat(120), "1.46", 0),
        (_heat(121, shade=False), "0", 20),
        (_heat(121, artificial=False), "0", 20),
        (_heat(121, site_since=date(1991, 8, 8)), "0", 20),
        (_heat(240), "2.92", 20),
        (_heat(240, rest_basis="completed_pairs"), "2.92", 40),
        (_heat(241), "3.65", 40),
    ):
        result = price_health_activity(rates, _activity(heat=(exposure,)))
        assert_that(result.total == Fraction(cash))
        assert_that(result.rest_minutes == {"exposure": minutes})


def test_meal_charges_worked_time_once_per_shift() -> None:
    """A gap, paid guarantee or earlier work must not create another meal."""
    rates = _activity_prices()
    split = (_span(_START, 60), _span(_START + timedelta(hours=4), 1))
    for shift, cash in (
        (_meal(60), "0"),
        (_meal(61, usual_finish=_START + timedelta(minutes=1)), "0"),
        (_meal(61, work=split), "17.30"),
        (_meal(240), "17.30"),
        (_meal(241, shiftworker=True, usual_finish=None), "32.90"),
        (_meal(241, provision="return_home"), "0"),
        (_meal(241, required=False), "0"),
        (_meal(240, provision="supplied"), "0"),
        (_meal(241, provision="supplied", further_after_supply=True), "15.60"),
        (_meal(241, provision="supplied", further_after_supply=False), "0"),
    ):
        assert_that(
            price_health_activity(rates, _activity(meals=(shift,))).total
            == Fraction(cash),
        )


def test_weekly_expenses_and_travel_have_independent_conditions() -> None:
    """Only one board category per week and only the authorised duty distance."""
    rates = _activity_prices()
    trainee = _expenses(board="trainee", tools="tools_provided", cafeteria=False)
    later = _expenses(
        starts_on=_START.date() + timedelta(weeks=1),
        board="none",
        tools="other_role",
        cafeteria=False,
    )
    case = _activity(weeks=(later, trainee))
    result = price_health_activity(rates, case)
    assert_that(result.total == -Fraction("16.64"))
    assert_that(result.prices.total == 0)
    for flag in ("own_vehicle", "required", "authorised", "on_duty"):
        trip = _trip(**{flag: False})
        assert_that(price_health_activity(rates, _activity(trips=(trip,))).total == 0)


def test_activity_refuses_unreviewed_or_duplicated_work() -> None:
    """Require bounded dates, complete decisions, and distinct weekly groups."""
    rates = _activity_prices()
    overnight = (_span(_START.replace(hour=23), 121),)
    with pytest.raises(ValueError, match="overlapping work"):
        _heat(61, work=(_span(_START, 1), _span(_START, 2)))
    for error, case in (
        ("unique entry", _activity()),
        (
            "reviewed eligibility",
            _activity(weeks=(_expenses(),), history_complete=False),
        ),
        (
            "reviewed eligibility",
            _activity(weeks=(_expenses(),), eligibility_verified=False),
        ),
        (
            "expense weeks",
            _activity(weeks=(_expenses(), _expenses(starts_on=date(2026, 12, 4)))),
        ),
        ("cafeteria", _activity(weeks=(_expenses(board="none"),))),
        (
            "covered activity",
            _activity(weeks=(_expenses(starts_on=date(2026, 12, 28)),)),
        ),
        ("unique entry", _activity(trips=(_trip(), _trip()))),
        ("first full pay", _activity(trips=(_trip(day=date(2026, 7, 1)),))),
        (
            "knowledge date",
            _activity(
                trips=(_trip(day=date(2026, 12, 13)),),
                quantity_kind="observed_use",
            ),
        ),
        ("measurement", _activity(heat=(_heat(61, employer_measured=False),))),
        ("service at", _activity(heat=(_heat(61, site_since=date(2027, 1, 1)),))),
        (
            "overlapping groups",
            _activity(heat=(_heat(61), _heat(62, entry_id="other"))),
        ),
        ("usual finish", _activity(meals=(_meal(61, shiftworker=True),))),
        ("usual finish", _activity(meals=(_meal(61, usual_finish=None),))),
        ("further payment", _activity(meals=(_meal(241, provision="supplied"),))),
        ("further payment", _activity(meals=(_meal(61, further_after_supply=True),))),
    ):
        with pytest.raises(ValueError, match=error):
            price_health_activity(rates, case)
    early = rates.quotes[1].model_copy(update={"ends_on": date(2026, 12, 2)})
    clipped = rates.model_copy(update={"quotes": (early,)})
    with pytest.raises(ValueError, match="published"):
        price_health_activity(clipped, _activity(heat=(_heat(121, work=overnight),)))
    wrong = rates.quotes[-1].model_copy(update={"amount": Decimal("1.00")})
    with pytest.raises(ValueError, match="published"):
        price_health_activity(
            rates.model_copy(update={"quotes": (wrong,)}),
            _activity(trips=(_trip(),)),
        )


def test_activity_uses_elapsed_time_and_groups_before_rounding() -> None:
    """The skipped hour and a real break do not inflate either cash trigger."""
    zone = ZoneInfo("Australia/Sydney")
    start = datetime(2026, 10, 4, 1, tzinfo=zone)
    hour = TimedExposure(starts_at=start, ends_at=start + timedelta(hours=2))
    calendar = _CALENDAR.model_copy(update={"timezone": zone.key})
    rates = _activity_prices()
    for work, cost in (
        ((hour,), "0"),
        ((_span(start + timedelta(hours=3), 1), hour), "18.76"),
    ):
        case = _activity(
            heat=(_heat(1, work=work),),
            meals=(_meal(1, work=work, usual_finish=start),),
            calendar=calendar,
        )
        result = price_health_activity(rates, case)
        assert_that(result.total == Fraction(cost))
        assert_that(result.rest_minutes == {"exposure": 0})


def test_adjacent_heat_bands_preserve_each_rate_and_rest() -> None:
    """Rate-band changes permit a shared boundary but never overlapping charges."""
    rates = _activity_prices()
    warm = _heat(120, celsius=Decimal(45))
    start = _START + timedelta(hours=2)
    hot = _heat(120, entry_id="second", work=(_span(start, 120),))
    result = price_health_activity(rates, _activity(heat=(warm, hot)))
    assert_that(
        [r.cost for r in result.prices.rows] == [Fraction("1.22"), Fraction("1.46")],
    )
    assert_that(result.rest_minutes == {"exposure": 0, "second": 0})
    cool = _heat(
        1,
        entry_id="cool",
        celsius=Decimal(40),
        work=(_span(_START - timedelta(minutes=1), 1),),
    )
    extended = _heat(121, entry_id="second", work=(_span(start, 121),))
    reverse = price_health_activity(rates, _activity(heat=(extended, warm, cool)))
    assert_that(reverse.total == Fraction("3.41"))
    assert_that(reverse.rest_minutes == {"cool": 0, "exposure": 0, "second": 20})
    for first in (_heat(120, celsius=Decimal(48)), _heat(121, celsius=Decimal(45))):
        with pytest.raises(ValueError, match="overlapping groups"):
            price_health_activity(rates, _activity(heat=(first, hot)))
    with pytest.raises(ValueError, match="overlapping groups"):
        price_health_activity(
            rates,
            _activity(meals=(_meal(120), _meal(120, entry_id="again", work=hot.work))),
        )


def _annual_leave(
    *intervals: HealthPaidInterval,
    **updates: object,
) -> HealthLeaveRequest:
    case = HealthLeaveRequest(
        intervals=intervals,
        calendar=_CALENDAR,
        employment_type="full_time",
        shiftworker=True,
        ordinary_basis="minimum",
        rate_basis="exact_multipliers",
        quantity_kind="analyst_assumption",
        eligibility_verified=True,
        history_complete=True,
        review="Fictional paid annual leave and complete counterfactual roster",
    )
    return case.model_copy(update=updates)


def _above_minimum(amount: str = "50") -> UnitQuoteRelease:
    rates = _columns(weekday_shift="46", weekend="72")
    base = rates.quotes[0].model_copy(
        update={
            "quote_id": "employee-base",
            "component": "ma000027-base-hourly",
            "source_id": "fictional-contract",
            "source_sha256": "d" * 64,
            "amount": Decimal(amount),
            "ends_on": _CALENDAR.effective_to,
        },
    )
    contract = source(
        source_id=base.source_id,
        sha256=base.source_sha256,
        kind="synthetic",
    )
    return rates.model_copy(
        update={
            "quotes": (*rates.quotes, base),
            "sources": SourceRegistry(records=(*rates.sources.records, contract)),
        },
    )


def test_health_leave_cli_compares_once_across_a_pay_change(tmp_path: Path) -> None:
    """Friday shift and Saturday weekend premiums replace one percentage loading."""
    paid = _interval(70, 74).model_copy(update={"shiftwork": True})
    case = _annual_leave(
        paid,
        ordinary_basis="quoted_base",
        rate_basis="published_hourly",
    )
    rates = _above_minimum()
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, rates)
    assert_that(main(args) == 0)
    run = TypeAdapter(HealthLeaveRun).validate_json(output.read_bytes())
    result = run.result
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    assert_that(result == price_health_leave(rates, case))
    assert_that([r.cost for r in result.ordinary.rows] == [100, 100])
    assert_that([r.forgone for r in result.segments] == [12, 48])
    assert_that(result.minimum_pay == Fraction(176))
    assert_that(result.standard_loading == Fraction("30.8"))
    assert_that(result.loading == result.forgone_penalties == Fraction(60))
    assert_that(result.total == Fraction(260))


def test_health_leave_uses_minimum_and_one_period_maximum() -> None:
    """The 50% weekend hour does not displace 17.5% on the entire period."""
    weekday = _interval(8, 16)
    weekend = _interval(72, 73)
    result = price_health_leave(_release(), _annual_leave(weekend, weekday))
    assert_that(result.forgone_penalties == Fraction(24))
    assert_that(result.loading == Fraction("64.4"))
    assert_that(result.total == Fraction("432.4"))
    day = _annual_leave(weekend, shiftworker=False, employment_type="part_time")
    result = price_health_leave(_release(), day)
    assert_that(result.forgone_penalties == 0 and result.total == Fraction("56.4"))
    shift = _annual_leave(weekend, ordinary_basis="quoted_base")
    assert_that(price_health_leave(_above_minimum(), shift).total == Fraction(74))


def test_health_leave_separates_holidays_and_printed_cents() -> None:
    """Exclude holiday hours before comparison, retaining an exact rate choice."""
    time = _interval(72, 76)
    part = PartDayHoliday(
        starts_at=time.starts_at + timedelta(hours=1),
        ends_at=time.ends_at - timedelta(hours=1),
    )
    case = _annual_leave(
        time,
        calendar=_CALENDAR.model_copy(update={"part_day_holidays": (part,)}),
    )
    rates = _columns(weekend="43.67")
    minimum = rates.quotes[1].model_copy(update={"amount": Decimal("29.11")})
    rates = rates.model_copy(update={"quotes": (minimum, rates.quotes[-1])})
    with localcontext() as ctx:
        ctx.prec = 2
        exact = price_health_leave(rates, case)
        printed = price_health_leave(
            rates,
            case.model_copy(update={"rate_basis": "published_hourly"}),
        )
    assert_that(exact.excluded_holiday_hours == Fraction(2))
    assert_that(exact.total == Fraction("87.33"))
    assert_that(printed.total == Fraction("87.34"))
    assert_that([s.printed for s in printed.segments] == [rates.quotes[-1]] * 2)


def test_health_leave_rejects_incomplete_or_inconsistent_rosters() -> None:
    """Require positive eligible leave and full evidence over the priced window."""
    paid = _interval(70, 74)
    case = _annual_leave(paid)
    holidays = _CALENDAR.model_copy(update={"holidays": (date(2026, 12, 4), _BOUNDARY)})
    for update, match in (
        ({"history_complete": False}, "complete"),
        ({"eligibility_verified": False}, "eligibility"),
        ({"employment_type": "casual"}, "employment_type"),
        ({"intervals": (paid, paid)}, "Overlapping"),
        ({"calendar": holidays}, "non-holiday"),
        (
            {
                "shiftworker": False,
                "intervals": (paid.model_copy(update={"shiftwork": True}),),
            },
            "shiftworker",
        ),
        (
            {"intervals": (_interval(300, 302),), "quantity_kind": "observed_use"},
            "knowledge",
        ),
        ({"rate_basis": "published_hourly"}, "published"),
        ({"ordinary_basis": "quoted_base"}, "base"),
    ):
        with pytest.raises(ValueError, match=match):
            price_health_leave(_release(), case.model_copy(update=update))
    with pytest.raises(ValueError, match="base"):
        price_health_leave(_above_minimum(), case)
    with pytest.raises(ValueError, match="base"):
        price_health_leave(
            _above_minimum("47.99"),
            case.model_copy(update={"ordinary_basis": "quoted_base"}),
        )
    rates = _above_minimum()
    fake = rates.quotes[-1].model_copy(
        update={"source_id": _SOURCE, "source_sha256": _DIGEST},
    )
    with pytest.raises(ValueError, match="base"):
        price_health_leave(
            rates.model_copy(update={"quotes": (*rates.quotes[:-1], fake)}),
            case.model_copy(update={"ordinary_basis": "quoted_base"}),
        )
