# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NSW public nurses C10152 clauses 4, 12 and 25."""

from calendar import SUNDAY
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from itertools import pairwise
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, model_validator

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


def _split_recall(r: NswNursingRecall, calendar: HolidayCalendar) -> list[datetime]:
    first = r.starts_at.astimezone(_SYDNEY).date()
    last = (r.ends_at - timedelta.resolution).astimezone(_SYDNEY).date()
    if not calendar.effective_from <= first <= last < calendar.effective_to:
        msg = "Recall exceeds the reviewed calendar"
        raise ValueError(msg)
    if _rate_year(first) < _FIRST_YEAR or _rate_year(last) > _LAST_YEAR:
        msg = "Recall outside the C10152 rate years"
        raise ValueError(msg)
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


def _weighted(
    hours: Fraction,
    prior: Fraction,
    when: datetime,
    calendar: HolidayCalendar,
) -> Fraction:
    day = when.astimezone(_SYDNEY).date()
    if day in calendar.holidays or any(
        p.starts_at <= when < p.ends_at for p in calendar.part_day_holidays
    ):
        return hours * Fraction(5, 2)
    if day.weekday() == SUNDAY:
        return hours * 2
    first = min(hours, max(Fraction(), _TIER - prior))
    return hours * 2 - first / 2


def _segments(r: NswNursingRecall, calendar: HolidayCalendar) -> list[NswRecallSegment]:
    cuts = _split_recall(r, calendar)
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
        hours = Fraction((end - start) // timedelta.resolution, _HOUR_US)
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
    request: NswNursingRecallRequest,
    segment: NswRecallSegment,
) -> QuoteQuantity:
    day = segment.starts_at.astimezone(_SYDNEY).date()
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
        quantity_id=f"{segment.recall_id}:{segment.starts_at.isoformat()}",
        quote_id=salary.quote_id,
        unit="week",
        quantity=segment.weighted_hours / _WEEKLY_HOURS,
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
    quantities = tuple(_salary_quantity(release, request, s) for s in segments)
    return NswNursingRecallResult(request, segments, price_units(release, quantities))
