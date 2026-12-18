# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price reviewed QAS daytime ordinary pay and separate night coverage."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import Field

from microcosting_healthworkforce.started_units import TimedExposure
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_ZONE = ZoneInfo("Australia/Brisbane")
_FORTNIGHT = timedelta(weeks=2)
_BASE_HOURS = 76
_MINIMUM = 2
_FIRST_SENIOR_STEP = 6
_SATURDAY = 5
_SUNDAY = 6
_WAGE_SHA = "ac20c39fbb9e8a9ee4316b18e1da940e6cdcc2362c457b0056257c587fe47395"
_AGREEMENT_SHA = "67506d2418caca2315b63cd9d0f1b535fe30d03667213208f1578a994808e21a"
_AWARD_SHA = "976b7f2dbfc295c5bcd1eccc84fd1016743db91b9d7c1c558a7b80836bce44b1"
# Updated Schedule 1, page 1, 1 September 2026 fortnight column only.
_RATES = {
    f"ACP Level 2 Band 2 Increment {i} (published reference only)": rate
    for i, rate in enumerate((3582, 3673, 3762, 3854, 3941, 4031, 4121), 1)
}

type Pattern = Literal["full_time_40", "requested_38", "part_time", "casual"]


# Queensland Government Gazette vol. 400 p.235 and vol. 401 pp.133, 237, 548.
# Only show days within the held wage window. A locality is a reviewed input.
type ShowDistrict = Literal[
    "no_show_in_window",
    "barcaldine_township",
    "jericho_township",
    "aramac_township",
    "isisford_or_yaraka",
    "noosa_shire",
    "quilpie_shire",
    "torres_shire",
    "torres_strait_island_excluding_cairns",
    "northern_peninsula_area",
    "collinsville_gazetted_district",
]
_SHOW_DAYS: dict[ShowDistrict, date | None] = {
    "no_show_in_window": None,
    "barcaldine_township": date(2026, 9, 9),
    "jericho_township": date(2026, 9, 9),
    "aramac_township": date(2026, 9, 9),
    "isisford_or_yaraka": date(2026, 9, 9),
    "noosa_shire": date(2026, 9, 11),
    "quilpie_shire": date(2026, 9, 11),
    "torres_shire": date(2026, 9, 18),
    "torres_strait_island_excluding_cairns": date(2026, 9, 18),
    "northern_peninsula_area": date(2026, 9, 25),
    "collinsville_gazetted_district": date(2026, 11, 3),
}
_SOVEREIGN_BIRTHDAY = date(2026, 10, 5)
_CALENDAR_HELD = date(2026, 12, 17)
_CALENDAR_SHA = "764749529eeca8fc485fd0d3aaea2c9686ad8dfe80f3586ff7ef0836bb2d16d4"


class QasCalendar(QuoteModel):
    """One reviewed location, show payment history and clause 49.3 leave status."""

    show_district: ShowDistrict
    show_day_already_paid: bool
    additional_leave_49_3: bool


class QasEngagement(TimedExposure):
    """Separate continuous attendance, with reviewed local holiday status."""

    public_holiday: bool
    written_additional: bool = False


class QasFortnight(QuoteModel):
    """One complete ordinary fortnight with no excluded absences or substitutions."""

    starts_on: date
    pattern: Pattern
    engagements: tuple[QasEngagement, ...] = Field(min_length=1)


class QasOrdinaryRequest(QuoteModel):
    """One analyst-reviewed hypothetical appointment and its ordered periods."""

    mode: Literal["qas_ordinary"]
    review: Literal["complete_day_rosters_no_aggregation"]
    basis: str
    quote_id: str
    periods: tuple[QasFortnight, ...] = Field(min_length=1)
    calendar: QasCalendar | None = Field(default=None, exclude_if=lambda v: v is None)


@dataclass(frozen=True)
class QasPeriod:
    """Cash components in ordinary-rate hours, with separate noncash accrual."""

    starts_on: date
    ends_on: date
    pattern: Pattern
    worked_hours: Fraction
    additional_hours: Fraction
    paid_hours: Fraction
    accrued_hours: Fraction
    loading_equivalent_hours: Fraction
    penalty_equivalent_hours: Fraction


@dataclass(frozen=True)
class QasOrdinaryResult:
    """Condition editions and hours alongside the wage ledger, in period order."""

    rule_id: str
    agreement_sha256: str
    award_sha256: str
    classification: str
    periods: tuple[QasPeriod, ...]
    ledger: UnitQuoteResult
    calendar: Annotated[QasCalendar | None, Field(exclude_if=lambda v: v is None)] = (
        None
    )
    calendar_sha256: Annotated[str | None, Field(exclude_if=lambda v: v is None)] = None


def _reference(
    release: UnitQuoteRelease,
    quote_id: str,
    source_id: str = "qas-2026-cpi-updated-wage-schedule",
) -> UnitQuote:
    quote = next((q for q in release.quotes if q.quote_id == quote_id), None)
    if (
        release.currency != "AUD"
        or release.jurisdiction != "QLD"
        or release.employer != "Queensland Ambulance Service"
        or release.as_known_on < date(2026, 12, 1)
        or quote is None
        or quote.known_from < date(2026, 12, 1)
        or quote.component != "base_salary"
        or quote.unit != "fortnight"
        or quote.source_id != source_id
        or quote.source_sha256 != _WAGE_SHA
        or quote.amount != _RATES.get(release.classification)
        or quote.starts_on < date(2026, 9, 1)
        or quote.ends_on > date(2026, 12, 2)
    ):
        msg = "Expected a held September 2026 QAS qualified ACP fortnight reference"
        raise ValueError(msg)
    return quote


def _hours(elapsed: timedelta) -> Fraction:
    return Fraction(elapsed // timedelta(microseconds=1), 3_600_000_000)


def _day_hours(period: QasFortnight, shift: QasEngagement) -> Fraction:
    start = shift.starts_at.astimezone(_ZONE)
    end = shift.ends_at.astimezone(_ZONE)
    if (
        not period.starts_on <= start.date() < period.starts_on + _FORTNIGHT
        or start.date() != end.date()
        or start.time() < time(8)
        or end.time() > time(18)
    ):
        msg = "Expected a Brisbane daytime engagement within the fortnight"
        raise ValueError(msg)
    if shift.written_additional and period.pattern != "part_time":
        msg = "Only part-time ordinary hours permit a written additional election"
        raise ValueError(msg)
    return _hours(end - start)


def _accrual(pattern: Pattern, worked: Fraction, additional: Fraction) -> Fraction:
    # QASCA 27.4-5, 28.1, 41.3-8. No averaged cycles or overlapping appointments.
    if pattern in {"full_time_40", "requested_38"}:
        expected = 80 if pattern == "full_time_40" else _BASE_HOURS
        if worked != expected:
            msg = "Complete full-time roster does not match the reviewed average"
            raise ValueError(msg)
        return worked - _BASE_HOURS
    if worked > _BASE_HOURS or (
        pattern == "part_time" and not 0 < worked - additional < _BASE_HOURS
    ):
        msg = "Check regular and additional ordinary hours against full-time limits"
        raise ValueError(msg)
    return Fraction(0)


def _check_holiday(
    day: date,
    shift: QasEngagement,
    calendar: QasCalendar | None,
) -> None:
    birthday = day == _SOVEREIGN_BIRTHDAY
    if calendar is None:
        if shift.public_holiday or birthday:
            msg = "Public holiday work requires a reviewed QAS calendar"
            raise ValueError(msg)
        return
    show = day == _SHOW_DAYS[calendar.show_district]
    if shift.public_holiday != (birthday or show):
        msg = "Public holiday flag disagrees with the reviewed date and district"
        raise ValueError(msg)
    if show and calendar.show_day_already_paid:
        msg = "A prior show day payment requires separate review under clause 51.7"
        raise ValueError(msg)


def _payment_hours(
    pattern: Pattern,
    shift: QasEngagement,
    day: date,
    hours: Fraction,
    calendar: QasCalendar | None,
) -> tuple[Fraction, Fraction, Fraction]:
    """Separate the minimum base, casual loading and incremental penalty."""
    casual = pattern == "casual"
    _check_holiday(day, shift, calendar)
    if calendar and shift.public_holiday:
        if casual:
            msg = "Public holiday work for casuals requires review of clauses 42 and 51"
            raise ValueError(msg)
        # Clauses 51.3 and 51.4 include base pay. Do not add it twice.
        paid = max(Fraction(4), hours)
        premium = Fraction(1, 2) if calendar.additional_leave_49_3 else Fraction(3, 2)
        return paid, Fraction(0), paid * premium

    if not casual and (
        hours < _MINIMUM or (not calendar and day.weekday() >= _SATURDAY)
    ):
        msg = "Use ordinary weekdays of at least two hours or review weekend terms"
        raise ValueError(msg)
    # Clauses 26.10 and 42.3. Saturday multiplies the loaded casual rate.
    paid = max(Fraction(_MINIMUM), hours)
    if day.weekday() == _SUNDAY:
        return paid, Fraction(0), paid
    loading = paid / 4 if casual else Fraction(0)
    penalty = (paid + loading) / 2 if day.weekday() == _SATURDAY else Fraction(0)
    return paid, loading, penalty


def _period(
    period: QasFortnight,
    quote: UnitQuote,
    calendar: QasCalendar | None,
) -> QasPeriod:
    if not quote.starts_on <= period.starts_on <= quote.ends_on - _FORTNIGHT:
        msg = "Whole fortnight must fall inside the selected reference"
        raise ValueError(msg)
    worked = additional = paid = loading = penalty = Fraction(0)
    previous = previous_day = None
    for shift in period.engagements:
        hours = _day_hours(period, shift)
        day = shift.starts_at.astimezone(_ZONE).date()
        if previous is not None and shift.starts_at <= previous:
            msg = "Separate engagements must be ordered with a positive gap"
            raise ValueError(msg)
        previous = shift.ends_at
        if shift.public_holiday and previous_day == day:
            msg = "Split holiday duties need separate review of the four-hour minimum"
            raise ValueError(msg)
        previous_day = day
        worked += hours
        if shift.written_additional:
            additional += hours
        base, load, premium = _payment_hours(
            period.pattern,
            shift,
            day,
            hours,
            calendar,
        )
        paid += base
        loading += load
        penalty += premium
    accrued = _accrual(period.pattern, worked, additional)
    return QasPeriod(
        period.starts_on,
        period.starts_on + _FORTNIGHT,
        period.pattern,
        worked,
        additional,
        paid - accrued,
        accrued,
        loading,
        penalty,
    )


def price_qas_ordinary(
    release: UnitQuoteRelease,
    request: QasOrdinaryRequest,
) -> QasOrdinaryResult:
    """Price only dated ordinary pay, without inferring entitlement or progression."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = QasOrdinaryRequest.model_validate(request.model_dump())
    quote = _reference(release, request.quote_id)
    calendar = request.calendar
    if calendar and release.as_known_on < _CALENDAR_HELD:
        msg = "Release knowledge predates the held holiday calendar"
        raise ValueError(msg)
    if (
        calendar
        and calendar.additional_leave_49_3
        and any(p.pattern == "casual" for p in request.periods)
    ):
        msg = "Casuals cannot receive the additional clause 49.3 leave"
        raise ValueError(msg)
    periods = tuple(_period(p, quote, calendar) for p in request.periods)
    for earlier, later in pairwise(periods):
        if earlier.ends_on > later.starts_on:
            msg = "Fortnights must be ordered and disjoint"
            raise ValueError(msg)
        if earlier.pattern != later.pattern and {earlier.pattern, later.pattern} != {
            "full_time_40",
            "requested_38",
        }:
            msg = "Use separate requests for different employment bases"
            raise ValueError(msg)
    quantities = tuple(
        QuoteQuantity(
            quantity_id=f"qas-ordinary-{p.starts_on}",
            quote_id=quote.quote_id,
            unit=quote.unit,
            quantity=(
                p.paid_hours + p.loading_equivalent_hours + p.penalty_equivalent_hours
            )
            / _BASE_HOURS,
            valued_on=p.starts_on,
            quantity_kind="analyst_assumption",
            basis=request.basis,
        )
        for p in periods
    )
    return QasOrdinaryResult(
        "qas_acp_calendar_20261217_v1" if calendar else "qas_acp_ordinary_20260901_v1",
        _AGREEMENT_SHA,
        _AWARD_SHA,
        release.classification,
        periods,
        price_units(release, quantities),
        calendar,
        _CALENDAR_SHA if calendar else None,
    )


class QasIncrementRequest(QuoteModel):
    """One reviewed change at the start of a full-time ordinary fortnight."""

    mode: Literal["qas_increment"]
    roster: QasOrdinaryRequest
    current_since: date
    effective_on: date
    review: Literal["manager_certified_continuous_full_time"]
    requirements: Literal["qualified_acp", "senior_acp"]
    next_release: UnitQuoteRelease
    next_quote_id: str


@dataclass(frozen=True)
class QasIncrementResult:
    """One total with separate scoped ledgers on either side of the change."""

    rule_id: str
    current_since: date
    effective_on: date
    requirements: str
    before: QasOrdinaryResult
    after: QasOrdinaryResult
    total: Fraction


def _increment_boundary(request: QasIncrementRequest) -> int:
    periods = request.roster.periods
    if any(p.pattern not in {"full_time_40", "requested_38"} for p in periods) or any(
        b.starts_on - a.starts_on != _FORTNIGHT for a, b in pairwise(periods)
    ):
        msg = "An increment requires consecutive full-time fortnights"
        raise ValueError(msg)
    for index, period in enumerate(periods[1:], 1):
        if period.starts_on == request.effective_on:
            return index
    msg = "Increment date must be a boundary between supplied fortnights"
    raise ValueError(msg)


def price_qas_increment(
    release: UnitQuoteRelease,
    request: QasIncrementRequest,
) -> QasIncrementResult:
    """Cost one certified step under QASCA clause 21 and Schedule 3."""
    request = QasIncrementRequest.model_validate(request.model_dump())
    split = _increment_boundary(request)
    roster = request.roster
    before = price_qas_ordinary(
        release,
        roster.model_copy(update={"periods": roster.periods[:split]}),
    )
    after = price_qas_ordinary(
        request.next_release,
        roster.model_copy(
            update={
                "periods": roster.periods[split:],
                "quote_id": request.next_quote_id,
            },
        ),
    )
    if (
        before.ledger.as_known_on != after.ledger.as_known_on
        or before.ledger.release_id == after.ledger.release_id
        or roster.quote_id == request.next_quote_id
    ):
        msg = "Use distinct releases and quotes with the same knowledge date"
        raise ValueError(msg)
    # Both references have passed the held September-December window.
    when = request.effective_on
    if request.current_since > when.replace(year=when.year - 1):
        msg = "At least 12 months at the current increment are required"
        raise ValueError(msg)
    steps = tuple(_RATES)
    current = steps.index(before.classification) + 1
    target = steps.index(after.classification) + 1
    if target != current + 1:
        msg = "Only the next increment in Level 2 Band 2 is supported"
        raise ValueError(msg)
    if (target >= _FIRST_SENIOR_STEP) != (request.requirements == "senior_acp"):
        msg = "Confirm Schedule 3 requirements for the destination increment"
        raise ValueError(msg)
    return QasIncrementResult(
        "qas_acp_increment_20260901_v1",
        request.current_since,
        when,
        request.requirements,
        before,
        after,
        before.ledger.total + after.ledger.total,
    )


class QasNightShift(TimedExposure):
    """One roster and the ordinary work actually completed inside it."""

    ordinary_worked: tuple[TimedExposure, ...]


class QasNightRequest(QuoteModel):
    """Standalone clause 26.2 comparison for one reviewed appointment."""

    mode: Literal["qas_night_coverage"]
    review: Literal["complete_rosters_and_ordinary_work"]
    pattern: Pattern
    basis: str
    quote_id: str
    shifts: tuple[QasNightShift, ...] = Field(min_length=1)


@dataclass(frozen=True)
class QasNightHours:
    """Keep roster classification separate from attendance and whole paid units."""

    starts_at: datetime
    ends_at: datetime
    night: bool
    worked_hours: Fraction
    paid_hours: int


@dataclass(frozen=True)
class QasNightResult:
    """Allowance only, using the specified benchmark regardless of employee rate."""

    rule_id: str
    agreement_sha256: str
    award_sha256: str
    pattern: Pattern
    shifts: tuple[QasNightHours, ...]
    ledger: UnitQuoteResult


def _night_hours(shift: QasNightShift, quote: UnitQuote) -> QasNightHours:
    start = shift.starts_at.astimezone(_ZONE)
    end = shift.ends_at.astimezone(_ZONE)
    if (
        start.date() < quote.starts_on
        or end > datetime.combine(quote.ends_on, time.min, _ZONE)
        or end - start >= timedelta(days=1)
    ):
        msg = "Use a single roster under 24 hours within the QAS reference window"
        raise ValueError(msg)

    # Clauses 26.1.3(b) and 26.2.3 use the rostered finish in Brisbane.
    night = end.date() > start.date() and time.min < end.time() <= time(8)
    previous = shift.starts_at
    worked = timedelta()
    for interval in shift.ordinary_worked:
        if interval.starts_at < previous or interval.ends_at > shift.ends_at:
            msg = "Use ordered, disjoint ordinary work within the roster"
            raise ValueError(msg)
        worked += interval.ends_at - interval.starts_at
        previous = interval.ends_at

    # Clauses 26.2.2 and 26.2.4 count full hours once per qualifying shift.
    hours = _hours(worked)
    paid = int(hours) if night and worked >= timedelta(hours=4) else 0
    return QasNightHours(start, end, night, hours, paid)


def price_qas_night_coverage(
    release: UnitQuoteRelease,
    request: QasNightRequest,
) -> QasNightResult:
    """Price only the standalone 5% allowance using the fixed Increment 5 quote."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = QasNightRequest.model_validate(request.model_dump())
    if (
        release.classification
        != "ACP Level 2 Band 2 Increment 5 (published reference only)"
    ):
        msg = "QAS night coverage requires the Increment 5 benchmark"
        raise ValueError(msg)
    quote = _reference(
        release,
        request.quote_id,
        "qas-2026-cpi-night-reference-increment5",
    )
    if any(a.ends_at > b.starts_at for a, b in pairwise(request.shifts)):
        msg = "QAS night rosters must be ordered and disjoint"
        raise ValueError(msg)

    shifts = tuple(_night_hours(shift, quote) for shift in request.shifts)
    quantities = tuple(
        QuoteQuantity(
            quantity_id=f"qas-night-{index}",
            quote_id=quote.quote_id,
            unit=quote.unit,
            quantity=Fraction(shift.paid_hours, 20 * _BASE_HOURS),
            valued_on=shift.starts_at.date(),
            quantity_kind="analyst_assumption",
            basis=request.basis,
        )
        for index, shift in enumerate(shifts, 1)
    )
    return QasNightResult(
        "qas_night_coverage_20260901_v1",
        _AGREEMENT_SHA,
        _AWARD_SHA,
        request.pattern,
        shifts,
        price_units(release, quantities),
    )
