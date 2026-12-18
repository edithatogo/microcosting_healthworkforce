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

from microcosting_healthworkforce.health_overtime import (
    HealthAgreement,
    HealthDuty,
    HealthOvertimeRequest,
    HealthPaidInterval,
    HealthRestRequest,
    HealthRestRoster,
    HealthTimeOffRequest,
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
    HealthOvertimeRun,
    HealthRestRun,
    HealthTimeOffRun,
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
