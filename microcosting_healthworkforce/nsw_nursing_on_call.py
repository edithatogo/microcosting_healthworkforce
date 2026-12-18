# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NSW public nurses C10152 clauses 4, 12, 15, 25, 29 and 30."""

from calendar import SATURDAY, SUNDAY
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, model_validator

from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    first_full_period,
)
from microcosting_healthworkforce.recall_quantities import (
    RecallQuantityPolicy,
    quantify_recall,
)
from microcosting_healthworkforce.started_units import (
    TimedExposure,
    local_day_portions,
    started_unit_count,
)
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar

_SYDNEY = ZoneInfo("Australia/Sydney")
_AWARD = "nsw-public-nurses-midwives-award-2025"
_DIGEST = "d90be88ba1f122e61025d56552be62ba4572295ee9c3482108d68c6bf8aeefc4"
_HOUR = timedelta(hours=1)
_HOUR_US = _HOUR // timedelta.resolution
_FIRST_YEAR = 2025
_LAST_YEAR = 2027
_MINIMUM = 8
_JULY = 7
_BAND = timedelta(hours=8)
_COMPONENTS = {
    "ordinary": ("nsw-nursing-on-call-ordinary", "hour"),
    "rostered_day_off": ("nsw-nursing-on-call-rdo", "hour"),
    "meal_break": ("nsw-nursing-on-call-meal", "break"),
}


class EmergencyCounselling(QuoteModel):
    """Approved roster outside ordinary hours and completed qualifying calls."""

    roster_evidence: str
    calls: int = Field(ge=0)
    ordinary_hour_quote_id: str | None = None
    boundary_hours: int | None = None

    def additional_hours(self, duration: timedelta) -> int:
        """Require an explicit interpretation where the printed bands overlap."""
        if duration > 3 * _BAND or bool(self.calls) != (
            self.ordinary_hour_quote_id is not None
        ):
            msg = "Limit counselling to 24 hours and supply a base quote only for calls"
            raise ValueError(msg)
        bands, remainder = divmod(duration, _BAND)
        if self.calls and not remainder and bands in (1, 2):
            if self.boundary_hours is None or self.boundary_hours not in (
                bands,
                bands + 1,
            ):
                msg = "Choose the counselling band at 8 or 16 hours"
                raise ValueError(msg)
            return self.boundary_hours
        if self.boundary_hours is not None:
            msg = "Unexpected counselling boundary choice"
            raise ValueError(msg)
        return bands + bool(remainder) if self.calls else 0


class NswOnCallPeriod(TimedExposure):
    """One complete reviewed on-call period or one directed meal break."""

    period_id: str
    kind: Literal["ordinary", "rostered_day_off", "meal_break"]
    quote_id: str
    rdo_agreement: str | None = None
    counselling: EmergencyCounselling | None = None

    @model_validator(mode="after")
    def check_alternatives(self) -> Self:
        """Keep the exception review and alternative payment explicit."""
        if (self.kind == "rostered_day_off") != (self.rdo_agreement is not None):
            msg = "Require an exception agreement only for a rostered day off"
            raise ValueError(msg)
        if self.kind == "meal_break" and self.counselling is not None:
            msg = "A directed meal break cannot carry a counselling roster"
            raise ValueError(msg)
        return self


class NswNursingOnCallRequest(QuoteModel):
    """One worker's reviewed Sydney calendar, leave exclusions and grouping."""

    mode: Literal["nsw_nursing_on_call"] = "nsw_nursing_on_call"
    periods: tuple[NswOnCallPeriod, ...] = Field(min_length=1)
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    roster_review: str
    eligibility_verified: bool
    history_complete: bool

    @model_validator(mode="after")
    def check_history(self) -> Self:
        """Prevent overlapping charges and repeated evidence identities."""
        if not self.history_complete or not self.eligibility_verified:
            msg = "Require complete reviewed history and eligibility"
            raise ValueError(msg)
        ordered = sorted(self.periods, key=lambda p: p.starts_at)
        if len({p.period_id.strip() for p in ordered}) != len(ordered) or any(
            b.starts_at < a.ends_at for a, b in pairwise(ordered)
        ):
            msg = "Require unique on-call periods without overlap"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NswNursingOnCallResult:
    """Retain the complete reviewed inputs beside separate exact charges."""

    request: NswNursingOnCallRequest
    prices: UnitQuoteResult


def _rate_year(day: date) -> int:
    return day.year - (day.month < _JULY)


def _covers(q: UnitQuote, first: date, last: date) -> bool:
    return (
        q.source_id == _AWARD
        and q.source_sha256 == _DIGEST
        and q.starts_on <= first <= last < q.ends_on
        and _rate_year(q.starts_on) == _rate_year(q.ends_on - timedelta(days=1))
    )


def _charges(period: NswOnCallPeriod) -> list[tuple[str, str, str, int]]:
    duration = period.ends_at - period.starts_at
    component, unit = _COMPONENTS[period.kind]
    units = (
        1
        if unit == "break"
        else max(
            _MINIMUM,
            started_unit_count(
                duration // timedelta.resolution,
                _HOUR_US,
            ),
        )
    )
    charges = [(period.quote_id, component, unit, units)]
    if period.counselling is not None:
        hours = period.counselling.additional_hours(duration)
        base = period.counselling.ordinary_hour_quote_id
        if base is not None:
            charges.append((base, "nsw-nursing-ordinary-hour", "hour", hours))
    return charges


def _quantities(
    request: NswNursingOnCallRequest,
    period: NswOnCallPeriod,
    quotes: dict[str, UnitQuote],
    known: date,
) -> list[QuoteQuantity]:
    first = period.starts_at.astimezone(_SYDNEY).date()
    last = (period.ends_at - timedelta.resolution).astimezone(_SYDNEY).date()
    if request.quantity_kind == "observed_use" and last > known:
        msg = "Observed availability exceeds the knowledge date"
        raise ValueError(msg)
    if (
        _rate_year(first) != _rate_year(last)
        or not _FIRST_YEAR <= _rate_year(first) <= _LAST_YEAR
    ):
        msg = "Require one C10152 rate year for the whole period"
        raise ValueError(msg)
    rows: list[QuoteQuantity] = []
    for quote_id, component, unit, units in _charges(period):
        q = quotes.get(quote_id)
        if (
            q is None
            or (q.component, q.unit) != (component, unit)
            or not _covers(q, first, last)
        ):
            msg = f"Require a single dated C10152 {component} quote per {unit}"
            raise ValueError(msg)
        rows.append(
            QuoteQuantity(
                quantity_id=f"{period.period_id}:{component}",
                quote_id=quote_id,
                unit=unit,
                quantity=Decimal(units),
                valued_on=first,
                quantity_kind=request.quantity_kind,
                basis=request.roster_review,
            ),
        )
    return rows


def price_nsw_nursing_on_call(
    release: UnitQuoteRelease,
    request: NswNursingOnCallRequest,
) -> NswNursingOnCallResult:
    """Price availability and counselling once, excluding actual call-outs."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NswNursingOnCallRequest.model_validate(request.model_dump())
    if release.jurisdiction != "NSW" or release.currency != "AUD":
        msg = "Require NSW prices in AUD"
        raise ValueError(msg)
    quotes = {q.quote_id: q for q in release.quotes}
    quantities = tuple(
        row
        for p in sorted(request.periods, key=lambda p: p.starts_at)
        for row in _quantities(request, p, quotes, release.as_known_on)
    )
    return NswNursingOnCallResult(request, price_units(release, quantities))


_RECALL_POLICY = RecallQuantityPolicy(
    policy_id="C10152-25-iii-each-return",
    travel_cap_each_way=timedelta(0),
    rounding_quantum=timedelta.resolution,
    rounding_ties="half_up",
    minimum=timedelta(hours=4),
    method="cap_travel_sum_round_then_minimum_v1",
)
_TIER = 2
_WEEKLY_HOURS = 38


class NswNursingRecall(TimedExposure):
    """A separate authorised return after departure, with inclusive paid duty."""

    recall_id: str
    left_at: AwareDatetime
    meal_review: str | None = None
    minimum_at: AwareDatetime | None = None


class NswNursingRecallRequest(QuoteModel):
    """One worker, each recall a cash overtime shift on a reviewed salary basis."""

    mode: Literal["nsw_nursing_recall"] = "nsw_nursing_recall"
    basis: Literal["full_time_cash_38h_salary_only"]
    recalls: tuple[NswNursingRecall, ...] = Field(min_length=1)
    calendar: HolidayCalendar
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    roster_review: str
    eligibility_verified: bool
    history_complete: bool

    def checked_returns(self) -> list[NswNursingRecall]:
        """Require a new departure since the last duty, even inside a minimum."""
        ordered = sorted(self.recalls, key=lambda r: r.starts_at)
        if not self.eligibility_verified or not self.history_complete:
            msg = "Require reviewed eligibility and complete return history"
            raise ValueError(msg)
        if len({r.recall_id.strip() for r in ordered}) != len(ordered):
            msg = "Require unique recall IDs"
            raise ValueError(msg)
        previous = None
        for r in ordered:
            left = r.left_at.astimezone(UTC)
            if left >= r.starts_at or (previous is not None and left < previous):
                msg = "Require a new departure before each return"
                raise ValueError(msg)
            if r.ends_at - r.starts_at > _RECALL_POLICY.minimum and not r.meal_review:
                msg = "Require paid meal review for a return over four hours"
                raise ValueError(msg)
            previous = r.ends_at
        return ordered


@dataclass(frozen=True)
class NswRecallSegment:
    """Separate actual duty, guarantee increment and total rate-weighted hours."""

    recall_id: str
    starts_at: datetime
    ends_at: datetime
    worked_hours: Fraction
    minimum_increment_hours: Fraction
    weighted_hours: Fraction


@dataclass(frozen=True)
class NswNursingRecallResult:
    """The evidence and time breakdown in the order of the weekly price rows."""

    request: NswNursingRecallRequest
    segments: tuple[NswRecallSegment, ...]
    prices: UnitQuoteResult


def _check_calendar(release: UnitQuoteRelease, calendar: HolidayCalendar) -> None:
    if (
        release.jurisdiction,
        release.currency,
        calendar.jurisdiction,
        calendar.timezone,
    ) != ("NSW", "AUD", "NSW", _SYDNEY.key):
        msg = "Require NSW AUD and a Sydney holiday calendar"
        raise ValueError(msg)
    for day in (calendar.effective_from, calendar.effective_to - timedelta(days=1)):
        source = release.sources.require_applicable(
            calendar.source_id,
            day,
            release.jurisdiction,
            release.employer,
            release.classification,
        )
        source.require_published_by(release.as_known_on).require_retrieved_by(
            release.as_known_on,
        )
        if source.sha256 != calendar.source_sha256:
            msg = "Holiday calendar hash mismatch"
            raise ValueError(msg)


def _check_dates(r: TimedExposure, calendar: HolidayCalendar) -> None:
    first = r.starts_at.astimezone(_SYDNEY).date()
    last = (r.ends_at - timedelta.resolution).astimezone(_SYDNEY).date()
    if not calendar.effective_from <= first <= last < calendar.effective_to:
        msg = "Interval exceeds the reviewed calendar"
        raise ValueError(msg)
    if _rate_year(first) < _FIRST_YEAR or _rate_year(last) > _LAST_YEAR:
        msg = "Interval outside the C10152 rate years"
        raise ValueError(msg)


def _duty_cuts(r: TimedExposure, calendar: HolidayCalendar) -> list[datetime]:
    _check_dates(r, calendar)
    cuts = {r.starts_at}
    cursor = r.starts_at
    for part in local_day_portions(r, _SYDNEY):
        cursor += timedelta(microseconds=part.microseconds)
        cuts.add(cursor)
    cuts.update(
        boundary
        for holiday in calendar.part_day_holidays
        for boundary in (holiday.starts_at, holiday.ends_at)
        if r.starts_at < boundary < r.ends_at
    )
    return sorted(cuts)


def _holiday_at(when: datetime, calendar: HolidayCalendar) -> bool:
    return when.astimezone(_SYDNEY).date() in calendar.holidays or any(
        p.starts_at <= when < p.ends_at for p in calendar.part_day_holidays
    )


def _weighted(
    hours: Fraction,
    prior: Fraction,
    when: datetime,
    calendar: HolidayCalendar,
) -> Fraction:
    day = when.astimezone(_SYDNEY).date()
    if _holiday_at(when, calendar):
        return hours * Fraction(5, 2)
    if day.weekday() == SUNDAY:
        return hours * 2
    first = min(hours, max(Fraction(), _TIER - prior))
    return hours * 2 - first / 2


def _segments(r: NswNursingRecall, calendar: HolidayCalendar) -> list[NswRecallSegment]:
    cuts = _duty_cuts(r, calendar)
    quantity = quantify_recall(
        r.recall_id,
        r.ends_at - r.starts_at,
        timedelta(0),
        timedelta(0),
        _RECALL_POLICY,
    )
    worked = Fraction(quantity.worked_microseconds, _HOUR_US)
    extra = quantity.payable_hours - worked
    # Value the balance after actual duty, without fabricating a worked interval.
    mixed = cuts[1] != r.ends_at
    if (r.minimum_at is not None) != bool(extra and mixed):
        msg = "Specify minimum_at only for a split recall under four hours"
        raise ValueError(msg)
    at = r.starts_at if r.minimum_at is None else r.minimum_at.astimezone(UTC)
    if not r.starts_at <= at < r.ends_at:
        msg = "The minimum valuation instant must lie inside this recall"
        raise ValueError(msg)
    rows: list[NswRecallSegment] = []
    prior = Fraction()
    for start, end in pairwise(cuts):
        hours = _hours(end - start)
        increment = extra if start <= at < end else Fraction()
        weighted = _weighted(hours, prior, start, calendar) + _weighted(
            increment,
            worked,
            start,
            calendar,
        )
        rows.append(
            NswRecallSegment(r.recall_id, start, end, hours, increment, weighted),
        )
        prior += hours
    return rows


def _salary_quantity(
    release: UnitQuoteRelease,
    request: NswNursingRecallRequest | NswNursingShiftsRequest,
    label: str,
    start: datetime,
    weighted_hours: Fraction,
) -> QuoteQuantity:
    day = start.astimezone(_SYDNEY).date()
    if request.quantity_kind == "observed_use" and day > release.as_known_on:
        msg = "Observed duty exceeds the knowledge date"
        raise ValueError(msg)
    salary = next(
        (
            q
            for q in release.quotes
            if q.component == "salary"
            and q.unit == "week"
            and q.starts_on <= day < q.ends_on
        ),
        None,
    )
    if salary is None or not _covers(salary, day, day):
        msg = f"Require the dated C10152 weekly salary for {day}"
        raise ValueError(msg)
    return QuoteQuantity(
        quantity_id=f"{label}:{start.isoformat()}",
        quote_id=salary.quote_id,
        unit="week",
        quantity=weighted_hours / _WEEKLY_HOURS,
        valued_on=day,
        quantity_kind="analyst_assumption",
        basis=request.roster_review,
    )


def price_nsw_nursing_recall(
    release: UnitQuoteRelease,
    request: NswNursingRecallRequest,
) -> NswNursingRecallResult:
    """Price each full-time return independently of its on-call availability."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NswNursingRecallRequest.model_validate(request.model_dump())
    _check_calendar(release, request.calendar)
    segments = tuple(
        row for r in request.checked_returns() for row in _segments(r, request.calendar)
    )
    quantities = tuple(
        _salary_quantity(release, request, s.recall_id, s.starts_at, s.weighted_hours)
        for s in segments
    )
    return NswNursingRecallResult(request, segments, price_units(release, quantities))


_PRIOR_DAY = timedelta(hours=24)


class NswRestShift(TimedExposure):
    """One ordinary weekday day shift, with all unpaid breaks declared."""

    action: Literal["released", "directed"]
    evidence: str
    directed_until: AwareDatetime | None = None
    unpaid_meals: tuple[TimedExposure, ...] = ()
    meal_review: str | None = None

    def paid_cuts(
        self,
        calendar: HolidayCalendar,
        released: datetime,
        until: datetime,
    ) -> list[datetime]:
        """Refuse rates or roster patterns outside the reviewed ordinary case."""
        if not time(6) <= self.starts_at.astimezone(_SYDNEY).time() < time(
            10,
        ) or self.ends_at - self.starts_at > timedelta(hours=10):
            msg = "Require a standard day shift of at most ten hours"
            raise ValueError(msg)
        return sorted(
            {*_meal_cuts(self, calendar, released), released, min(self.ends_at, until)},
        )

    @model_validator(mode="after")
    def check_instruction(self) -> Self:
        """Require a real release time only for instructed early resumption."""
        if (self.action == "directed") != (self.directed_until is not None):
            msg = "Specify the release instant only for directed work"
            raise ValueError(msg)
        if (
            self.directed_until is not None
            and not self.starts_at < self.directed_until.astimezone(UTC) <= self.ends_at
        ):
            msg = "Directed work must end within the supplied shift"
            raise ValueError(msg)
        return self


def _meal_cuts(
    shift: NswRestShift | NswOrdinaryShift,
    calendar: HolidayCalendar,
    released: datetime,
) -> list[datetime]:
    if (
        shift.unpaid_meals or shift.ends_at - shift.starts_at > timedelta(hours=5)
    ) and not shift.meal_review:
        msg = "Require meal review and all unpaid intervals for this shift"
        raise ValueError(msg)
    cuts = set(_duty_cuts(shift, calendar))
    prior = released
    for meal in sorted(shift.unpaid_meals, key=lambda m: m.starts_at):
        if not (
            shift.starts_at < meal.starts_at
            and prior <= meal.starts_at
            and meal.ends_at < shift.ends_at
            and timedelta(minutes=30) <= meal.ends_at - meal.starts_at <= _HOUR
        ):
            msg = "Require disjoint unpaid meals inside the shift outside directed work"
            raise ValueError(msg)
        cuts.update((meal.starts_at, meal.ends_at))
        prior = meal.ends_at
    return sorted(cuts)


class NswRestWindow(TimedExposure):
    """Complete history ending at the scheduled start of the next ordinary shift."""

    basis: Literal["standard_roster"]
    scope: Literal[
        "between_shifts",
        "nonordinary_weekend_or_holiday",
        "rostered_day_off",
    ]
    review: str
    history_complete: bool
    other_duty: tuple[TimedExposure, ...]
    exception: Literal["management_agreement", "shift_exchange"] | None = None
    exception_evidence: str | None = None
    next_shift: NswRestShift | None = None

    @model_validator(mode="after")
    def check_history(self) -> Self:
        """Keep exceptions and window definitions distinct."""
        if not self.history_complete:
            msg = "Require complete actual duty history"
            raise ValueError(msg)
        if (
            self.scope != "between_shifts"
            and self.ends_at - self.starts_at != _PRIOR_DAY
        ):
            msg = "Require a window of exactly 24 elapsed hours"
            raise ValueError(msg)
        if (self.exception is None) != (self.exception_evidence is None):
            msg = "An eight-hour exception requires a reason and its evidence"
            raise ValueError(msg)
        if self.next_shift is not None and self.next_shift.starts_at != self.ends_at:
            msg = "The paid shift must start at the end of the rest window"
            raise ValueError(msg)
        return self


class NswNursingRestRequest(QuoteModel):
    """One reviewed recall series with the surrounding history of actual duty."""

    mode: Literal["nsw_nursing_rest"] = "nsw_nursing_rest"
    recall: NswNursingRecallRequest
    window: NswRestWindow


@dataclass(frozen=True)
class NswRestPayment:
    """Only the following ordinary block, including any directed double rate."""

    rest_until: datetime
    directed_hours: Fraction
    protected_hours: Fraction
    prices: UnitQuoteResult


@dataclass(frozen=True)
class NswNursingRestResult:
    """Preserve both the pre-shift finding and any subsequent instruction."""

    recall: NswNursingRecallResult
    window: NswRestWindow
    longest_hours: Fraction
    required_hours: int
    sufficient: bool
    rest_until: datetime | None
    payment: NswRestPayment | None


@dataclass(frozen=True)
class NswRestAssessment:
    """Break finding and any separately priced response on the next shift."""

    longest_hours: Fraction
    required_hours: int
    sufficient: bool
    rest_until: datetime | None
    payment: NswRestPayment | None


def _hours(elapsed: timedelta) -> Fraction:
    return Fraction(elapsed // timedelta.resolution, _HOUR_US)


def _rest_gaps(
    request: NswNursingRecallRequest | NswNursingShiftsRequest,
    segments: tuple[NswRecallSegment | NswShiftSegment, ...],
    window: NswRestWindow,
) -> tuple[timedelta, datetime]:
    """Check holiday edges by segment and measure only actual duty."""
    if window.scope == "nonordinary_weekend_or_holiday" and not any(
        segment.ends_at > window.starts_at
        and (
            segment.starts_at.astimezone(_SYDNEY).weekday() >= SATURDAY
            or _holiday_at(segment.starts_at, request.calendar)
        )
        for segment in segments
    ):
        msg = "Require weekend or holiday overtime within the selected window"
        raise ValueError(msg)
    duty = request.recalls if isinstance(request, NswNursingRecallRequest) else segments
    intervals = sorted((r.starts_at, r.ends_at) for r in (*duty, *window.other_duty))
    cursor = window.starts_at
    longest = timedelta(0)
    for start, end in intervals:
        if (
            end > window.ends_at
            or end <= window.starts_at
            or (start < window.starts_at and window.scope == "between_shifts")
        ):
            msg = "Actual duty falls outside the selected rest window"
            raise ValueError(msg)
        effective_start = max(start, window.starts_at)
        if effective_start < cursor:
            msg = "Actual duty must not overlap"
            raise ValueError(msg)
        longest = max(longest, effective_start - cursor)
        cursor = end
    return max(longest, window.ends_at - cursor), cursor


def _rest_payment(
    release: UnitQuoteRelease,
    request: NswNursingRecallRequest | NswNursingShiftsRequest,
    shift: NswRestShift | None,
    until: datetime | None,
    required: timedelta,
) -> NswRestPayment | None:
    if shift is None:
        return None
    if until is None:
        msg = "No short-rest payment for a sufficient break before this shift"
        raise ValueError(msg)
    start = shift.starts_at
    resumed_until = start
    if shift.directed_until is not None:
        resumed_until = shift.directed_until.astimezone(UTC)
        until = resumed_until + required
    calendar = request.calendar
    cuts = shift.paid_cuts(calendar, resumed_until, until)
    rows: list[QuoteQuantity] = []
    protected = Fraction()
    for a, b in pairwise(cuts):
        if any(m.starts_at <= a < m.ends_at for m in shift.unpaid_meals):
            continue
        if a.astimezone(_SYDNEY).weekday() >= SATURDAY or _holiday_at(a, calendar):
            msg = "Use a reviewed ordinary weekday shift without other premiums"
            raise ValueError(msg)
        hours = _hours(b - a)
        if a < resumed_until:
            kind = "directed"
            hours *= 2
        elif a < until:
            kind = "protected"
            protected += hours
        else:
            kind = "ordinary"
        rows.append(_salary_quantity(release, request, kind, a, hours))
    return NswRestPayment(
        until,
        _hours(resumed_until - start),
        protected,
        price_units(release, tuple(rows)),
    )


def _assess_rest(
    release: UnitQuoteRelease,
    request: NswNursingRecallRequest | NswNursingShiftsRequest,
    window: NswRestWindow,
    segments: tuple[NswRecallSegment | NswShiftSegment, ...],
) -> NswRestAssessment:
    end = window.next_shift.ends_at if window.next_shift else window.ends_at
    if (
        request.quantity_kind == "observed_use"
        and (end - timedelta.resolution).astimezone(_SYDNEY).date()
        > release.as_known_on
    ):
        msg = "Observed rest history exceeds the knowledge date"
        raise ValueError(msg)
    _check_dates(window, request.calendar)
    longest, last_end = _rest_gaps(request, segments, window)
    hours = 8 if window.exception else 10
    required = timedelta(hours=hours)
    until = None if longest >= required else last_end + required
    return NswRestAssessment(
        _hours(longest),
        hours,
        until is None,
        until,
        _rest_payment(release, request, window.next_shift, until, required),
    )


def price_nsw_nursing_rest(
    release: UnitQuoteRelease,
    request: NswNursingRestRequest,
) -> NswNursingRestResult:
    """Assess C10152 clause 25(ix) separately from availability and cash minima."""
    request = NswNursingRestRequest.model_validate(request.model_dump())
    recall = price_nsw_nursing_recall(release, request.recall)
    window = request.window
    result = _assess_rest(release, request.recall, window, recall.segments)
    return NswNursingRestResult(
        recall,
        window,
        result.longest_hours,
        result.required_hours,
        result.sufficient,
        result.rest_until,
        result.payment,
    )


class NswStartMinimum(QuoteModel):
    """Reviewed rate for the unworked part of a short engagement."""

    rate: Literal["ordinary", "segment"]
    review: str
    at: AwareDatetime | None = None


class NswCancellation(QuoteModel):
    """An employer withdrawal of an earlier rostered commitment."""

    kind: Literal["additional_part_time", "casual_engagement", "rostered_overtime"]
    rostered_at: AwareDatetime
    notified_at: AwareDatetime
    review: str
    balance_at: AwareDatetime | None = None


class NswOrdinaryShift(TimedExposure):
    """One ordinary shift, worked overtime interval or cancelled commitment."""

    shift_id: str
    unpaid_meals: tuple[TimedExposure, ...] = ()
    meal_review: str | None = None
    holiday_election: Literal["cash", "leave"] | None = None
    minimum: NswStartMinimum | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    overtime: Literal["cash_before", "cash_after", "cash_day_off"] | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    cancellation: NswCancellation | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )


class NswNursingShiftsRequest(QuoteModel):
    """Price ordinary work, full-time cash overtime and cancellations."""

    mode: Literal["nsw_nursing_shifts"] = "nsw_nursing_shifts"
    basis: Literal[
        "full_time_seven_day",
        "full_time_four_week",
        "permanent_part_time",
        "casual_under_38h",
    ]
    pay_basis: Literal["weekly_salary_only_38h"]
    shifts: tuple[NswOrdinaryShift, ...] = Field(min_length=1)
    calendar: HolidayCalendar
    night_periods: PeriodCalendar | None = None
    rest_window: NswRestWindow | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    roster_review: str
    eligibility_verified: bool
    history_complete: bool

    @property
    def short_week(self) -> bool:
        """Identify the two reviewed under-38-hour employment cases."""
        return self.basis in ("permanent_part_time", "casual_under_38h")

    @model_validator(mode="after")
    def reviewed_shifts(self) -> Self:
        """Require a single chronological roster with distinct starts."""
        if not self.eligibility_verified or not self.history_complete:
            msg = "Require reviewed eligibility and complete shift history"
            raise ValueError(msg)
        if len({s.shift_id.strip() for s in self.shifts}) != len(self.shifts) or any(
            a.ends_at > b.starts_at for a, b in pairwise(self.shifts)
        ):
            msg = "Require distinct shift IDs and ordered disjoint shifts"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NswShiftSegment:
    """Separate paid work, unworked guarantees and holiday premium balances."""

    shift_id: str
    starts_at: datetime
    ends_at: datetime
    rate: str
    multiplier: Fraction
    worked_hours: Fraction
    holiday_top_up_hours: Fraction
    guaranteed_hours: Annotated[Fraction, Field(exclude_if=lambda h: not h)] = (
        Fraction()
    )

    @property
    def weighted_hours(self) -> Fraction:
        """Add only the extra 1.5 holiday premium to an unworked balance."""
        paid = self.worked_hours + self.guaranteed_hours
        return paid * self.multiplier + self.holiday_top_up_hours * Fraction(3, 2)


@dataclass(frozen=True)
class NswNursingShiftsResult:
    """The calendar selection and one dated price per paid segment."""

    request: NswNursingShiftsRequest
    night_change: datetime | None
    segments: tuple[NswShiftSegment, ...]
    prices: UnitQuoteResult
    rest: Annotated[
        NswRestAssessment | None,
        Field(exclude_if=lambda value: value is None),
    ] = None


def _night_change(
    release: UnitQuoteRelease,
    periods: PeriodCalendar | None,
) -> datetime | None:
    if periods is None:
        return None
    local = [b.astimezone(_SYDNEY) for b in periods.boundaries]
    if not periods.calendar_id.strip() or any(
        a.time() != time.min or b != a + timedelta(weeks=2) for a, b in pairwise(local)
    ):
        msg = "Require complete Sydney fortnightly pay periods from midnight"
        raise ValueError(msg)
    rule = FirstFullPeriodRule(
        rule_id="nsw-nursing-night",
        jurisdiction=release.jurisdiction,
        employer=release.employer,
        classification=release.classification,
        timezone=_SYDNEY.key,
        trigger_at=datetime(_FIRST_YEAR, _JULY, 1, tzinfo=_SYDNEY),
        source_id=_AWARD,
        source_sha256=_DIGEST,
        citation="C10152 cl 15(i), p 30",
        reviewed=True,
    )
    return first_full_period(rule, periods, release.sources).starts_at


def _shift_premium(
    shift: NswOrdinaryShift,
    *,
    short_week: bool,
    change: datetime | None,
) -> Fraction:
    start = shift.starts_at.astimezone(_SYDNEY)
    finish = shift.ends_at.astimezone(_SYDNEY)
    if (
        short_week
        and start.time() >= time(6)
        and finish <= start.replace(hour=18, minute=0, second=0, microsecond=0)
    ):
        return Fraction()
    if time(6) <= start.time() < time(10):
        return Fraction()
    if time(4) <= start.time() < time(16):
        return Fraction(1, 8) if start.time() >= time(13) else Fraction(1, 10)
    if change is None:
        msg = "Night shifts starting from 16:00 to before 04:00 require the pay periods"
        raise ValueError(msg)
    return Fraction(1, 5) if shift.starts_at >= change else Fraction(3, 20)


def _shift_parts(
    shift: NswOrdinaryShift,
    calendar: HolidayCalendar,
) -> list[tuple[datetime, datetime]]:
    cuts = _meal_cuts(shift, calendar, shift.starts_at)
    paid = [
        (a, b)
        for a, b in pairwise(cuts)
        if not any(m.starts_at <= a < m.ends_at for m in shift.unpaid_meals)
    ]
    duration = sum((b - a for a, b in paid), timedelta())
    day = time(6) <= shift.starts_at.astimezone(_SYDNEY).time() < time(16)
    if shift.overtime is None and duration > timedelta(hours=10 if day else 11):
        msg = "Check standard shift hours"
        raise ValueError(msg)
    return paid


def _holiday_balance(
    request: NswNursingShiftsRequest,
    shift: NswOrdinaryShift,
    holidays: dict[datetime, Fraction],
    elected_dates: set[date],
) -> Fraction:
    """Check a single cash or leave choice for a worked holiday."""
    elects = request.basis in ("full_time_four_week", "permanent_part_time")
    if (shift.holiday_election is not None) != (elects and bool(holidays)):
        msg = "Require a holiday election only for eligible holiday work"
        raise ValueError(msg)
    if shift.holiday_election is None:
        return Fraction()
    days = {a.astimezone(_SYDNEY).date() for a in holidays}
    if len(days) != 1 or days & elected_dates:
        msg = "Review multiple holiday dates or shifts before applying an election"
        raise ValueError(msg)
    elected_dates.update(days)
    if shift.holiday_election == "leave":
        return Fraction()
    return max(Fraction(), 4 - sum(holidays.values(), Fraction()))


def _paid_segments(
    request: NswNursingShiftsRequest,
    shift: NswOrdinaryShift,
    change: datetime | None,
    elected_dates: set[date],
) -> list[NswShiftSegment]:
    casual = request.basis == "casual_under_38h"
    rows: list[NswShiftSegment] = []
    paid = _shift_parts(shift, request.calendar)
    holidays = {a: _hours(b - a) for a, b in paid if _holiday_at(a, request.calendar)}
    extra_hours = _holiday_balance(request, shift, holidays, elected_dates)
    remaining = 2 * _HOUR
    for start, finish in paid:
        end = finish
        if shift.cancellation is not None:
            if not remaining:
                break
            end = min(end, start + remaining)
            remaining -= end - start
        day = start.astimezone(_SYDNEY).weekday()
        extra = Fraction()
        if start in holidays:
            cash = shift.holiday_election == "cash"
            kind = "holiday"
            factor = Fraction(5 if casual or cash else 3, 2)
            if start == next(reversed(holidays)):
                extra = extra_hours
        elif day == SUNDAY:
            kind, factor = "sunday", Fraction(7, 4)
        elif day == SATURDAY:
            kind, factor = "saturday", Fraction(3, 2)
        else:
            premium = _shift_premium(
                shift,
                short_week=request.short_week,
                change=change,
            )
            kind = "shift" if premium else "ordinary"
            factor = 1 + premium + Fraction(casual, 10)
        rows.append(
            NswShiftSegment(
                shift.shift_id,
                start,
                end,
                kind,
                factor,
                _hours(end - start),
                extra,
            ),
        )
    return rows


_START_MINIMUM = Fraction(2)


def _payment(
    shift: NswOrdinaryShift,
    instant: datetime,
    hours: Fraction,
    multiplier: Fraction,
    rate: str,
) -> NswShiftSegment:
    """Value a payment at one reviewed instant without extending attendance."""
    return NswShiftSegment(
        shift.shift_id,
        instant,
        instant,
        rate,
        multiplier,
        Fraction(),
        Fraction(),
        hours,
    )


def _balance_segment(
    parts: list[NswShiftSegment],
    at: datetime | None,
) -> NswShiftSegment:
    """Select a reviewed rate from a paid portion of a split start."""
    if (at is not None) != (len(parts) > 1):
        msg = "Specify a minimum valuation instant only for a split balance"
        raise ValueError(msg)
    if at is None:
        return parts[0]
    when = at.astimezone(UTC)
    for part in parts:
        if part.starts_at <= when < part.ends_at:
            return part
    msg = "The minimum valuation instant must fall inside a paid segment"
    raise ValueError(msg)


def _start_balance(
    shift: NswOrdinaryShift,
    parts: list[NswShiftSegment],
    request: NswNursingShiftsRequest,
) -> None:
    """Apply the two-hour minimum once, apart from worked holiday premiums."""
    worked = sum((part.worked_hours for part in parts), Fraction())
    minimum = shift.minimum
    if not request.short_week or worked >= _START_MINIMUM:
        if minimum is not None:
            msg = "No start minimum applies to this employment basis or duration"
            raise ValueError(msg)
        return
    if minimum is None:
        msg = "A short shift needs a reviewed minimum rate"
        raise ValueError(msg)
    part = _balance_segment(parts, minimum.at)
    if minimum.rate == "segment":
        if part.rate == "holiday":
            msg = "Do not extend a worked holiday premium to a start minimum"
            raise ValueError(msg)
        multiplier = part.multiplier
    else:
        weekday_loading = request.basis == "casual_under_38h" and part.rate in (
            "ordinary",
            "shift",
        )
        multiplier = Fraction(11 if weekday_loading else 10, 10)
    parts.append(
        _payment(
            shift,
            part.starts_at,
            _START_MINIMUM - worked,
            multiplier,
            "start_minimum",
        ),
    )


def _cancelled_casual(
    shift: NswOrdinaryShift,
    parts: list[NswShiftSegment],
    at: datetime | None,
) -> list[NswShiftSegment]:
    """Compare the first two scheduled paid hours, never a worked start."""
    scheduled = sum((part.worked_hours for part in parts), Fraction())
    balance = max(Fraction(), _START_MINIMUM - scheduled)
    if not balance and at is not None:
        msg = "No unallocated cancellation balance"
        raise ValueError(msg)
    chosen = _balance_segment(parts, at) if balance else None
    return [
        _payment(
            shift,
            part.starts_at,
            part.worked_hours + (balance if part is chosen else 0),
            part.multiplier,
            "cancelled_" + part.rate,
        )
        for part in parts
    ]


def _cancelled_payment(
    request: NswNursingShiftsRequest,
    shift: NswOrdinaryShift,
    notice: NswCancellation,
    change: datetime | None,
) -> list[NswShiftSegment]:
    """Separate the two employer notice thresholds and their salary bases."""
    _check_dates(shift, request.calendar)
    casual = request.basis == "casual_under_38h"
    if casual:
        expected = "casual_engagement"
    elif request.basis == "permanent_part_time":
        expected = "additional_part_time"
    else:
        expected = "rostered_overtime"
    if (
        notice.kind != expected
        or shift.minimum is not None
        or shift.holiday_election is not None
    ):
        msg = (
            "Require a matching cancellation without a worked minimum or holiday choice"
        )
        raise ValueError(msg)
    cancelled = notice.notified_at.astimezone(UTC)
    if not notice.rostered_at.astimezone(UTC) < cancelled < shift.starts_at:
        msg = "Require employer notice after rostering and before the scheduled start"
        raise ValueError(msg)
    late = shift.starts_at - cancelled < (2 * _HOUR if casual else _PRIOR_DAY)
    if casual and late:
        parts = _paid_segments(request, shift, change, set())
        return _cancelled_casual(shift, parts, notice.balance_at)
    if (
        notice.balance_at is not None
        or shift.unpaid_meals
        or shift.meal_review is not None
    ):
        msg = "No balance or meal allocation for base-only or timely cancellations"
        raise ValueError(msg)
    return [
        _payment(
            shift,
            shift.starts_at,
            Fraction(4 if late else 0),
            Fraction(1),
            "cancelled_base" if late else "timely_notice",
        ),
    ]


def _check_overtime(request: NswNursingShiftsRequest, index: int) -> None:
    """Keep each overtime interval whole and attached only to its normal shift."""
    shifts = request.shifts
    shift = shifts[index]
    if (
        request.short_week
        or shift.minimum
        or shift.cancellation
        or shift.holiday_election
    ):
        msg = "Require full-time cash overtime without other shift payments"
        raise ValueError(msg)
    before = shift.overtime == "cash_before"
    after = shift.overtime == "cash_after"
    left = shifts[index - 1] if index else None
    right = shifts[index + 1] if index + 1 < len(shifts) else None
    for other, touches, required in (
        (left, left is not None and left.ends_at == shift.starts_at, after),
        (right, right is not None and right.starts_at == shift.ends_at, before),
    ):
        if touches != required or (
            required and other and (other.overtime or other.cancellation)
        ):
            msg = "Require overtime contiguous only with its worked normal shift"
            raise ValueError(msg)
    if (before or after) and shift.unpaid_meals:
        msg = "Do not deduct unpaid meals from continuous overtime"
        raise ValueError(msg)
    if (
        after
        and shift.ends_at - shift.starts_at > _TIER * _HOUR
        and not shift.meal_review
    ):
        msg = "Require paid meal review for overtime over two hours after duty"
        raise ValueError(msg)


def _overtime_segments(
    shift: NswOrdinaryShift,
    calendar: HolidayCalendar,
) -> list[NswShiftSegment]:
    """Use the same tier clock as recall, without any return guarantee."""
    rows: list[NswShiftSegment] = []
    paid = timedelta()
    for start, end in _shift_parts(shift, calendar):
        boundary = start + (_TIER * _HOUR - paid)
        cuts = (start, boundary, end) if start < boundary < end else (start, end)
        for a, b in pairwise(cuts):
            hours = _hours(b - a)
            weighted = _weighted(hours, _hours(paid), a, calendar)
            rows.append(
                NswShiftSegment(
                    shift.shift_id,
                    a,
                    b,
                    "overtime",
                    weighted / hours,
                    hours,
                    Fraction(),
                ),
            )
            paid += b - a
    return rows


def _roster_segments(
    request: NswNursingShiftsRequest,
    change: datetime | None,
) -> list[NswShiftSegment]:
    elected_dates: set[date] = set()
    rows: list[NswShiftSegment] = []
    for index, shift in enumerate(request.shifts):
        if shift.overtime is not None:
            _check_overtime(request, index)
            rows.extend(_overtime_segments(shift, request.calendar))
        elif shift.cancellation is not None:
            rows.extend(_cancelled_payment(request, shift, shift.cancellation, change))
        else:
            parts = _paid_segments(request, shift, change, elected_dates)
            _start_balance(shift, parts, request)
            rows.extend(parts)
    return rows


def _roster_rest(
    release: UnitQuoteRelease,
    request: NswNursingShiftsRequest,
    segments: tuple[NswShiftSegment, ...],
) -> NswRestAssessment | None:
    """Bind the break to a worked extension or the preceding day off."""
    window = request.rest_window
    if window is None:
        return None
    for shift in request.shifts:
        if shift.cancellation or shift.ends_at <= window.starts_at:
            continue
        if window.scope == "between_shifts":
            valid = (
                shift.overtime == "cash_after" and shift.starts_at == window.starts_at
            )
        else:
            valid = shift.overtime == "cash_day_off"
        if not valid or shift.ends_at > window.ends_at:
            msg = "Require only matching overtime within the rest window"
            raise ValueError(msg)
    duty = tuple(
        s for s in segments if s.rate == "overtime" and s.ends_at > window.starts_at
    )
    if not duty:
        msg = "Require worked overtime within the rest window"
        raise ValueError(msg)
    return _assess_rest(release, request, window, duty)


def price_nsw_nursing_shifts(
    release: UnitQuoteRelease,
    request: NswNursingShiftsRequest,
) -> NswNursingShiftsResult:
    """Apply C10152 roster rates without stacking overtime and shift premiums."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NswNursingShiftsRequest.model_validate(request.model_dump())
    _check_calendar(release, request.calendar)
    change = _night_change(release, request.night_periods)
    segments = tuple(_roster_segments(request, change))
    quantities = tuple(
        _salary_quantity(
            release,
            request,
            s.shift_id if s.worked_hours else f"payment:{s.shift_id}",
            s.starts_at,
            s.weighted_hours,
        )
        for s in segments
    )
    return NswNursingShiftsResult(
        request,
        change,
        segments,
        price_units(release, quantities),
        _roster_rest(release, request, segments),
    )
