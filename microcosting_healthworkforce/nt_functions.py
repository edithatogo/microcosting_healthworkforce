# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NTPS Schedule 3 physical duties, salary differences, shifts and overtime."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, AwareDatetime, Field, StrictBool, model_validator

from microcosting_healthworkforce.nt_health import (
    AGREEMENT,
    AGREEMENT_SHA256,
    AUGUST_CHANGE,
    NTHealthScope,
    Verified,
)
from microcosting_healthworkforce.nt_specialist_callback import (
    NTCallbackAttendance,
    NTCallbackInterval,
    NTContinuousPricing,
    NTOvertimeSeries,
    assess_nt_series,
)
from microcosting_healthworkforce.nt_standby import (
    NTStandbyRequest,
    NTStandbyResult,
    price_nt_standby,
)
from microcosting_healthworkforce.overtime_intervals import (
    check_calendar_source,
    duty_cuts,
    holiday_at,
)
from microcosting_healthworkforce.recall_windows import uncovered_intervals
from microcosting_healthworkforce.started_units import ExposureInterval, TimedExposure
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar

# Schedule 11 Part A, PDF p. 239. Reviewed rows are independent across grades.
_SALARIES = {
    "PH2": ((62_069, 63_931), (63_561, 65_468), (64_754, 66_697)),
    "PH3": ((65_966, 67_945), (67_210, 69_226), (68_776, 70_839)),
}
_SATURDAY = 5
_SUNDAY = 6
_DAY = 1440
_SHORT_WEEK = 2205
_STANDARD_WEEK = 2280
_WEEK_OPTIONS = (_SHORT_WEEK, 2250, _STANDARD_WEEK)


def _review_week(minutes: int) -> int:
    if minutes not in _WEEK_OPTIONS:
        msg = "Expected a reviewed weekly basis under 56.1"
        raise ValueError(msg)
    return minutes


type _Week = Annotated[int, AfterValidator(_review_week)]
type _Point = Annotated[int, Field(ge=1, le=3)]


class _Block(QuoteModel):
    """One continuous block of payable minutes with a single duty classification."""

    duty: Literal["usual", "training", "special", "higher_class"]
    minutes: int = Field(gt=0, le=_DAY)


class _Rate(QuoteModel):
    """Reviewed NTPS basis for cash overtime on one local date."""

    rule: Literal["general_day", "five_day", "shift", "unrelieved"]
    public_holiday: StrictBool
    approval: Literal["prior_direction", "subsequent_written"]

    def check_rule(self, day: date, week: int) -> None:
        """Require an unambiguous choice of general or schedule-specific terms."""
        if self.public_holiday and self.rule in {"unrelieved", "five_day"}:
            msg = "Review the holiday interaction before choosing a special rate"
            raise ValueError(msg)
        if self.rule == "five_day" and day.weekday() == _SUNDAY:
            msg = "The five-day exception only covers Monday through Saturday"
            raise ValueError(msg)
        if self.rule in {"shift", "unrelieved"} and week not in {
            _STANDARD_WEEK,
            _SHORT_WEEK,
        }:
            msg = "Unsupported shiftworker weekly minutes"
            raise ValueError(msg)

    def divisor(self, day: date, week: int) -> int:
        """Apply 59.5(c) for out-of-hours overtime."""
        if week == _SHORT_WEEK and (self.public_holiday or day.weekday() == _SUNDAY):
            return _SHORT_WEEK
        return _STANDARD_WEEK

    def first_tier_minutes(self, day: date) -> int:
        """Return the duration at time and a half, including any earlier blocks."""
        if self.public_holiday:
            return 0
        if self.rule == "unrelieved":
            return 480
        if self.rule == "five_day":
            return 180 if day.weekday() == _SATURDAY else _DAY
        if self.rule == "shift" or day.weekday() == _SUNDAY:
            return 0
        return 120

    def weighted(
        self,
        day: date,
        elapsed: int | Fraction,
        minutes: int | Fraction,
    ) -> Fraction:
        """Apply the approved tier without resetting at a change of duty."""
        if self.public_holiday:
            return Fraction(5 * minutes, 2)
        limit = self.first_tier_minutes(day)
        first = minutes if limit == _DAY else min(minutes, max(0, limit - elapsed))
        return 2 * minutes - Fraction(first, 2)


class _BreakReview(QuoteModel):
    """Standard continuous extension after ordinary duty under Schedule 3, 12.6."""

    worked_minutes: int = Field(gt=0, le=_DAY)
    standard_verified: Verified
    evidence: str

    @property
    def crib_minutes(self) -> int:
        """Only a four-hour boundary followed by further work earns a crib."""
        return 20 * ((self.worked_minutes - 1) // 240)

    @property
    def meal_minutes(self) -> int:
        """The meal precedes the extension and receives ordinary pay."""
        return 20 if self.worked_minutes >= 2 * 60 else 0


class _Overtime(_Rate):
    """One cash extension of ordinary duty on the same Darwin date."""

    break_review: _BreakReview | None = Field(
        default=None,
        exclude_if=lambda v: v is None,
    )
    continuous_cash_verified: Verified
    rate_evidence: str
    unrelieved_exclusions_verified: Verified | None = None
    blocks: tuple[_Block, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def review_exclusions(self) -> Self:
        """Check exclusions and reconcile reviewed cribs with paid time."""
        if (self.rule == "unrelieved") != (self.unrelieved_exclusions_verified is True):
            msg = "Review the exclusions in 74.7(e)(ii) for an unrelieved shift only"
            raise ValueError(msg)
        review = self.break_review
        if (
            review
            and sum(b.minutes for b in self.blocks)
            != review.worked_minutes + review.crib_minutes
        ):
            msg = "Overtime blocks must include worked minutes and each paid crib once"
            raise ValueError(msg)
        return self


class NTFunctionsDay(QuoteModel):
    """Complete paid blocks for one PH2 day with independently reviewed points."""

    day: date = Field(ge=date(2026, 2, 6), lt=date(2027, 1, 1))
    base_point: _Point
    target_point: _Point | None
    placement_evidence: str
    ceo_assessment: str | None
    mixed_duty_evidence: str | None
    ordinary: tuple[_Block, ...] = Field(min_length=1)
    overtime: _Overtime | None

    @model_validator(mode="after")
    def review(self) -> Self:
        """Keep higher-class work distinct from training and directed functions."""
        blocks = self.ordinary + (self.overtime.blocks if self.overtime else ())
        review = self.overtime.break_review if self.overtime else None
        if (
            sum(b.minutes for b in blocks) + (review.meal_minutes if review else 0)
            > _DAY
        ):
            msg = "Duty blocks must fit one Darwin date"
            raise ValueError(msg)
        duties = {b.duty for b in blocks}
        if ("special" in duties) != (self.ceo_assessment is not None):
            msg = "Require CEO assessment and direction for special functions only"
            raise ValueError(msg)
        if ("higher_class" in duties) != (self.mixed_duty_evidence is not None):
            msg = "Require a separate competent higher-class assignment for clause 5"
            raise ValueError(msg)
        if bool(duties & {"special", "higher_class"}) != (
            self.target_point is not None
        ):
            msg = "Require a PH3 point only for qualifying duties"
            raise ValueError(msg)
        return self

    def elevated(self, block: _Block) -> bool:
        """Pay a mixed day at its higher rate once, otherwise only actual functions."""
        return self.mixed_duty_evidence is not None or block.duty == "special"


class NTFunctionsRequest(NTHealthScope):
    """One reviewed PH2 role without separate attendance or other salary additions."""

    mode: Literal["nt_special_functions"]
    role: Literal["orderly", "theatre_orderly", "hospital_assistant"]
    area: Literal["theatre", "intensive_care", "ecg", "plaster"]
    weekly_minutes: _Week
    full_time_verified: Verified
    no_agency_override: Verified
    other_salary_inclusions_excluded: Verified
    quantity_kind: Literal["analyst_assumption", "observed_use"]
    days: tuple[NTFunctionsDay, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        """Keep one complete record per day and require a reviewed weekly basis."""
        if any(a.day >= b.day for a, b in pairwise(self.days)):
            msg = "Provide each local day once in chronological order"
            raise ValueError(msg)
        for item in self.days:
            if item.overtime:
                item.overtime.check_rule(item.day, self.weekly_minutes)
        return self


@dataclass(frozen=True)
class NTBreakCost:
    """The meal cost is included in ordinary pay and cribs in the paid blocks."""

    meal_minutes: int
    crib_minutes: int
    meal_cost: Fraction


@dataclass(frozen=True)
class NTFunctionsRow:
    """Keep baseline cost and each incremental cost separate from the total."""

    day: date
    base: UnitQuote
    target: UnitQuote | None
    base_cost: Fraction
    ordinary_adjustment: Fraction
    overtime_adjustment: Fraction
    adjustment: Fraction
    total: Fraction
    breaks: Annotated[NTBreakCost | None, Field(exclude_if=lambda v: v is None)] = None


@dataclass(frozen=True)
class NTFunctionsResult:
    """Exact PH2 comparison with reviewed PH3 replacement minutes."""

    request: NTFunctionsRequest
    release_id: str
    release_sha256: str
    rows: tuple[NTFunctionsRow, ...]
    adjustment: Fraction
    total: Fraction


def _salary(release: UnitQuoteRelease, grade: str, point: int, day: date) -> UnitQuote:
    record = release.sources.require_applicable(
        AGREEMENT,
        day,
        "NT",
        release.employer,
        grade,
    )
    expected = _SALARIES[grade][point - 1][int(day >= AUGUST_CHANGE)]
    for q in release.quotes:
        if (
            q.component == f"{grade}.{point}"
            and q.unit == "year"
            and q.amount == expected
            and q.starts_on <= day < q.ends_on
            and not q.starts_on < AUGUST_CHANGE < q.ends_on
            and q.source_id == AGREEMENT
            and q.source_sha256 == record.sha256 == AGREEMENT_SHA256
        ):
            return q
    msg = f"Require a verified split annual salary quote for {grade}.{point}"
    raise ValueError(msg)


def _row(release: UnitQuoteRelease, item: NTFunctionsDay, week: int) -> NTFunctionsRow:
    base = _salary(release, "PH2", item.base_point, item.day)
    target = (
        _salary(release, "PH3", item.target_point, item.day)
        if item.target_point
        else None
    )
    difference = (
        Fraction(target.amount) - Fraction(base.amount) if target else Fraction(0)
    )
    # Clause 35.5 gives 12/313 per fortnight. Keep the overtime divisor separate.
    ordinary_factor = Fraction(6, 313 * week)
    share = sum(block.minutes for block in item.ordinary) * ordinary_factor
    ordinary_delta = (
        sum(block.minutes for block in item.ordinary if item.elevated(block))
        * ordinary_factor
        * difference
    )
    extra_delta = Fraction(0)
    extra = item.overtime
    breaks = None
    if extra:
        if review := extra.break_review:
            meal = review.meal_minutes * ordinary_factor
            share += meal
            premium = difference if item.mixed_duty_evidence else Fraction(0)
            ordinary_delta += meal * premium
            breaks = NTBreakCost(
                review.meal_minutes,
                review.crib_minutes,
                meal * (Fraction(base.amount) + premium),
            )
        elapsed = 0
        factor = Fraction(6, 313 * extra.divisor(item.day, week))
        for block in extra.blocks:
            paid = extra.weighted(item.day, elapsed, block.minutes) * factor
            share += paid
            if item.elevated(block):
                extra_delta += paid * difference
            elapsed += block.minutes
    baseline = share * Fraction(base.amount)
    adjustment = ordinary_delta + extra_delta
    return NTFunctionsRow(
        item.day,
        base,
        target,
        baseline,
        ordinary_delta,
        extra_delta,
        adjustment,
        baseline + adjustment,
        breaks,
    )


def _check_ph2(release: UnitQuoteRelease, request: NTHealthScope) -> None:
    request.check_scope(release)
    if release.classification != "PH2":
        msg = "Require a PH2 appointment for this comparison"
        raise ValueError(msg)


def price_nt_functions(
    release: UnitQuoteRelease,
    request: NTFunctionsRequest,
) -> NTFunctionsResult:
    """Apply clauses 5, 8.4 and 12.1 without adding a second salary."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTFunctionsRequest.model_validate(request.model_dump())
    _check_ph2(release, request)
    rows = tuple(_row(release, item, request.weekly_minutes) for item in request.days)
    return NTFunctionsResult(
        request,
        release.release_id,
        sha256(release.model_dump_json().encode()).hexdigest(),
        rows,
        sum((row.adjustment for row in rows), Fraction(0)),
        sum((row.total for row in rows), Fraction(0)),
    )


_DARWIN = ZoneInfo("Australia/Darwin")
_MINIMUM = {"separate": 4, "restricted_workplace": 3, "restricted_remote": 1}


class _SeparateRate(_Rate):
    """The applicable overtime schedule for one local date."""

    rate_evidence: str


class _Visit(NTCallbackAttendance):
    """A return after leaving duty or a distinct restricted remote assignment."""

    duty: Literal["separate", "restricted_workplace", "restricted_remote"]


class NTSeparateRequest(NTHealthScope):
    """A complete PH2 series under 59.6, 59.8 and 62.5."""

    mode: Literal["nt_separate_overtime"]
    day: date = Field(ge=date(2026, 2, 6), lt=date(2027, 1, 1))
    base_point: _Point
    placement_evidence: str
    weekly_minutes: _Week
    full_time_verified: Verified
    no_agency_override: Verified
    other_salary_inclusions_excluded: Verified
    separate_series_verified: Verified
    eligibility_evidence: str
    rate: _SeparateRate
    following_rate: _SeparateRate | None = Field(
        default=None,
        exclude_if=lambda v: v is None,
    )
    tier_basis: Literal["per_attendance"] | None = Field(
        default=None,
        exclude_if=lambda v: v is None,
    )
    restrictive_evidence: str | None
    continuous_comparator: Literal["actual_time", "one_minimum"]
    comparator_evidence: str
    quantity_kind: Literal["analyst_assumption", "observed_use"]
    attendances: tuple[_Visit, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def check_series(self) -> Self:
        """Do not create separate minima at midnight or within a single visit."""
        start = datetime.combine(self.day, time.min, _DARWIN)
        midnight = start + timedelta(days=1)
        end = midnight if self.following_rate is None else midnight + timedelta(days=1)
        crosses = self.attendances[-1].ends_at.astimezone(UTC) > midnight
        if (
            self.attendances[0].starts_at.astimezone(UTC) >= midnight
            or crosses != (self.following_rate is not None)
            or end.date() > date(2027, 1, 1)
        ):
            msg = "Match each worked Darwin date to its 2026 overtime schedule"
            raise ValueError(msg)
        for day, rate in self.schedules():
            rate.check_rule(day, self.weekly_minutes)
            if rate.rule == "unrelieved":
                msg = "Unrelieved shift extensions are not separate returns"
                raise ValueError(msg)
            if (
                rate.first_tier_minutes(day) not in {0, _DAY}
                and self.tier_basis is None
            ):
                msg = "Tiered overtime requires a reviewed per-attendance basis"
                raise ValueError(msg)
        # Gap quantities share the ledger with payable work.
        ids = {f"gap-{index}" for index in range(len(self.attendances) - 1)}
        last = None
        for item in self.attendances:
            left, right = item.starts_at.astimezone(UTC), item.ends_at.astimezone(UTC)
            if not start <= left < right <= end or (last is not None and left <= last):
                msg = "Require positive, separate, ordered visits in the reviewed dates"
                raise ValueError(msg)
            if item.attendance_id in ids:
                msg = "Require distinct identities outside the gap series"
                raise ValueError(msg)
            if (item.duty == "separate") != (self.restrictive_evidence is None):
                msg = "Use one restriction basis with evidence for restricted work only"
                raise ValueError(msg)
            ids.add(item.attendance_id)
            last = right
        return self

    def schedules(self) -> tuple[tuple[date, _SeparateRate], ...]:
        """Keep the next day explicit even if the nominal rule did not change."""
        first = ((self.day, self.rate),)
        if self.following_rate is None:
            return first
        return (*first, (self.day + timedelta(days=1), self.following_rate))


@dataclass(frozen=True)
class _Portion:
    day: date
    quote: UnitQuote
    quantity: Fraction
    highest_hourly: Fraction
    minimum: Fraction


@dataclass(frozen=True)
class NTSeparateResult(NTOvertimeSeries[NTSeparateRequest]):
    """Keep actual minutes and hypothetical paid gaps distinct."""

    request: NTSeparateRequest


def price_nt_separate(
    release: UnitQuoteRelease,
    request: NTSeparateRequest,
) -> NTSeparateResult:
    """Price separate PH2 overtime with every contiguous attendance cap."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTSeparateRequest.model_validate(request.model_dump())
    _check_ph2(release, request)
    days = [
        (day, rate, _salary(release, "PH2", request.base_point, day))
        for day, rate in request.schedules()
    ]

    def portions(start: datetime, end: datetime, minimum: int) -> list[_Portion]:
        elapsed = Fraction(0)
        initial = Fraction(0)
        rows: list[_Portion] = []
        for day, rate, quote in days:
            midnight = datetime.combine(day, time.min, _DARWIN)
            left = max(start.astimezone(UTC), midnight)
            right = min(end.astimezone(UTC), midnight + timedelta(days=1))
            if left >= right:
                continue
            minutes = Fraction((right - left) // timedelta(microseconds=1), 60_000_000)
            factor = Fraction(6, 313 * rate.divisor(day, request.weekly_minutes))
            base = factor * Fraction(quote.amount)
            # Clause 59.6 carries the higher opening multiplier and elapsed time.
            # Keep each day's salary and weekly divisor with its own worked minutes.
            opening = rate.weighted(day, 0, 1)
            if not elapsed:
                initial = opening
            paid = max(initial * minutes, rate.weighted(day, elapsed, minutes))
            elapsed += minutes
            peak = max(initial, opening)
            limit = rate.first_tier_minutes(day)
            if 0 < limit < elapsed and limit != _DAY:
                peak = max(peak, Fraction(2))
            rows.append(
                _Portion(
                    day,
                    quote,
                    factor * paid,
                    60 * base * peak,
                    base * rate.weighted(day, 0, 60 * minimum),
                ),
            )
        return rows

    def interval(start: datetime, end: datetime, identity: str) -> NTCallbackInterval:
        rows = portions(start, end, 0)
        quantities = tuple(
            QuoteQuantity(
                quantity_id=f"{identity}-{r.day}",
                quote_id=r.quote.quote_id,
                unit=r.quote.unit,
                quantity=r.quantity,
                valued_on=r.day,
                quantity_kind=request.quantity_kind,
                basis=request.eligibility_evidence,
            )
            for r in rows
        )
        return NTCallbackInterval(
            price_units(release, quantities),
            max(r.highest_hourly for r in rows),
        )

    def span(first: int, last: int, minimum: int) -> tuple[Fraction, Fraction]:
        rows = portions(
            request.attendances[first].starts_at,
            request.attendances[last].ends_at,
            minimum,
        )
        cost = sum((r.quantity * Fraction(r.quote.amount) for r in rows), Fraction(0))
        return cost, max(r.minimum for r in rows)

    pricing = (
        NTContinuousPricing(interval, span)
        if request.following_rate or request.tier_basis
        else interval
    )
    return NTSeparateResult(
        request,
        *assess_nt_series(
            release,
            request.attendances,
            pricing,
            request.continuous_comparator,
            tuple(_MINIMUM[item.duty] for item in request.attendances),
        ),
    )


class NTRestRoster(QuoteModel):
    """One following Darwin roster, with unpaid breaks omitted."""

    previous_end: AwareDatetime
    intervals: tuple[TimedExposure, ...] = Field(min_length=1)
    rule: Literal[
        "standard",
        "rotating_change",
        "rotating_absence",
        "employee_arrangement",
    ]
    action: Literal["normal", "released", "directed"]
    directed_until: AwareDatetime | None = None
    review: str
    history_complete: Verified
    plain_ordinary_rate_verified: Verified

    @model_validator(mode="after")
    def check_roster(self) -> Self:
        """Limit the comparison to successive days and an explicit release instant."""
        if self.previous_end.year not in {AUGUST_CHANGE.year - 1, AUGUST_CHANGE.year}:
            msg = "Require a previous ordinary duty ending before the 2026 roster"
            raise ValueError(msg)
        previous = (
            (self.previous_end.astimezone(UTC) - timedelta.resolution)
            .astimezone(_DARWIN)
            .date()
        )
        start = self.intervals[0].starts_at.astimezone(_DARWIN).date()
        last = (
            (self.intervals[-1].ends_at - timedelta.resolution)
            .astimezone(_DARWIN)
            .date()
        )
        if (
            start - previous != timedelta(days=1)
            or last != start
            or start.year != AUGUST_CHANGE.year
            or any(a.ends_at > b.starts_at for a, b in pairwise(self.intervals))
        ):
            msg = "Require ordered paid intervals on the following Darwin day in 2026"
            raise ValueError(msg)
        stop = self.directed_until
        if (self.action == "directed") != (stop is not None) or (
            stop and not any(p.starts_at < stop <= p.ends_at for p in self.intervals)
        ):
            msg = "Give a release within paid duty only for a directed resumption"
            raise ValueError(msg)
        return self


class NTRosterRequest(QuoteModel):
    """Apply Schedule 3 rest or standby to one complete separate series."""

    mode: Literal["nt_health_roster"]
    overtime: NTSeparateRequest
    standby: NTStandbyRequest | None = None
    rest: NTRestRoster | None = None

    @model_validator(mode="after")
    def check_window(self) -> Self:
        """Match both assessments to one appointment, review basis and chronology."""
        ot = self.overtime
        left = ot.attendances[0].starts_at.astimezone(UTC)
        right = ot.attendances[-1].ends_at.astimezone(UTC)
        if standby := self.standby:
            if (
                not ot.restrictive_evidence
                or standby.source_id != "nt-general-2025-2029-schedule-3-health"
                or standby.quantity_kind != ot.quantity_kind
                or standby.full_time_minutes_per_week not in {None, ot.weekly_minutes}
                or (standby.standby.ends_at - timedelta.resolution)
                .astimezone(_DARWIN)
                .year
                != AUGUST_CHANGE.year
                or left < standby.standby.starts_at
                or right > standby.standby.ends_at
            ):
                msg = "Match restricted returns to one Schedule 3 standby basis"
                raise ValueError(msg)
        elif self.rest is None:
            msg = "Provide a standby or following roster assessment"
            raise ValueError(msg)
        if rest := self.rest:
            start = rest.previous_end.astimezone(UTC)
            end = rest.intervals[0].starts_at
            if (
                left <= start
                or right >= end
                or (
                    standby
                    and (
                        standby.standby.starts_at < start
                        or standby.standby.ends_at > end
                    )
                )
            ):
                msg = "Keep separate returns and standby between ordinary duties"
                raise ValueError(msg)
            if rest.rule.startswith("rotating_") and any(
                rate.rule != "shift" for _, rate in ot.schedules()
            ):
                msg = "Eight hours requires a reviewed rotating shift schedule"
                raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NTRestResult:
    """Full following roster pay, with protected and double-rate time identified."""

    request: NTRestRoster
    longest_gap_hours: Fraction
    protected_until: datetime | None
    protected_hours: Fraction
    double_hours: Fraction
    prices: UnitQuoteResult


@dataclass(frozen=True)
class NTRosterResult:
    """Count each component once, including the following roster when supplied."""

    overtime: NTSeparateResult
    standby: NTStandbyResult | None
    rest: NTRestResult | None
    total: Fraction


def _hours(duration: timedelta) -> Fraction:
    return Fraction(duration // timedelta.resolution, 3_600_000_000)


def _rest_pay(
    release: UnitQuoteRelease,
    ot: NTSeparateRequest,
    rest: NTRestRoster,
    visits: tuple[ExposureInterval, ...],
) -> NTRestResult:
    start = rest.intervals[0].starts_at
    gaps = uncovered_intervals(
        rest.previous_end.astimezone(UTC),
        start,
        ((v.starts_at, v.ends_at) for v in visits),
    )
    longest = max(b - a for a, b in gaps)
    required = timedelta(hours=8 if rest.rule.startswith("rotating_") else 10)
    applies = rest.rule != "employee_arrangement" and any(
        v.ends_at - v.starts_at >= timedelta(hours=3) for v in visits
    )
    short = applies and longest < required
    if short != (rest.action != "normal"):
        msg = "Match the roster action to actual recall durations and consecutive rest"
        raise ValueError(msg)
    stop = (
        rest.directed_until.astimezone(UTC)
        if rest.directed_until
        else visits[-1].ends_at
    )
    until = stop + required if short else None
    day = start.astimezone(_DARWIN).date()
    quote = _salary(release, "PH2", ot.base_point, day)
    hours = {"double": Fraction(0), "protected": Fraction(0), "normal": Fraction(0)}
    for p in rest.intervals:
        left, right = p.starts_at, p.ends_at
        cuts = [t for t in (stop, until) if t and left < t < right]
        for a, b in pairwise((left, *cuts, right)):
            kind = (
                "double"
                if a < stop
                else "protected"
                if until and a < until
                else "normal"
            )
            hours[kind] += _hours(b - a)
    quantities = tuple(
        QuoteQuantity(
            quantity_id=kind,
            quote_id=quote.quote_id,
            unit=quote.unit,
            quantity=h
            * Fraction(360, 313 * ot.weekly_minutes)
            * (2 if kind == "double" else 1),
            valued_on=day,
            quantity_kind=ot.quantity_kind,
            basis=rest.review,
        )
        for kind, h in hours.items()
        if h
    )
    return NTRestResult(
        rest,
        _hours(longest),
        until,
        hours["protected"],
        hours["double"],
        price_units(release, quantities),
    )


def price_nt_roster(
    release: UnitQuoteRelease,
    request: NTRosterRequest,
) -> NTRosterResult:
    """Reuse the capped series, subtract actual returns and price the next roster."""
    request = NTRosterRequest.model_validate(request.model_dump())
    release = UnitQuoteRelease.model_validate(release.model_dump())
    ot = request.overtime
    overtime = price_nt_separate(release, ot)
    visits = tuple(
        ExposureInterval(
            interval_id=f"return-{i}",
            starts_at=v.starts_at,
            ends_at=v.ends_at,
        )
        for i, v in enumerate(ot.attendances)
    )
    total = overtime.payable
    standby = None
    if duty := request.standby:
        covered = (*duty.other_paid_periods, *visits)
        standby = price_nt_standby(
            release,
            duty.model_copy(update={"other_paid_periods": covered}),
        )
        total += standby.prices.total
    rest = None
    if request.rest:
        rest = _rest_pay(release, ot, request.rest, visits)
        total += rest.prices.total
    return NTRosterResult(overtime, standby, rest, total)


# Only the extra payment under clause 72 and Schedule 3 clauses 9 and 13.
_MAX_SPECIAL_SHIFTS = 2
_PREMIUM = {
    "day": Fraction(),
    "afternoon": Fraction(3, 20),
    "night": Fraction(1, 4),
    "continuous_night": Fraction(3, 10),
    "saturday": Fraction(1, 2),
    "sunday": Fraction(1),
    "holiday": Fraction(3, 2),
}


class _RosteredShift(TimedExposure):
    """A single ordinary attendance including its paid meal."""

    shift_id: str
    unpaid_breaks: tuple[TimedExposure, ...] = ()
    variation_evidence: str | None = None
    night_basis: Literal["ordinary", "over_four_weeks"] | None = None

    @model_validator(mode="after")
    def review_hours(self) -> Self:
        """Keep the normal paid break and require agreement for variations."""
        duration = self.ends_at - self.starts_at
        if duration >= timedelta(days=1):
            msg = "Supply an ordinary shift shorter than one day"
            raise ValueError(msg)
        if (
            duration != timedelta(hours=8) or self.unpaid_breaks
        ) and not self.variation_evidence:
            msg = "Review any change from eight paid hours including the paid meal"
            raise ValueError(msg)
        cursor = self.starts_at
        for p in self.unpaid_breaks:
            if p.starts_at <= cursor or p.ends_at >= self.ends_at:
                msg = "Separate unpaid breaks with work inside the shift"
                raise ValueError(msg)
            cursor = p.ends_at
        return self


type _ChangeOutcome = Literal["substitution", "sufficient_notice", "unexpected_absence"]
_NOTICE = timedelta(days=7)


class _RosterChange(QuoteModel):
    """One essential change with separate agency and employee notice evidence."""

    original: _RosteredShift
    notified_at: AwareDatetime
    reason: Literal["essential", "absence"]
    approval: Literal["prior_direction", "subsequent_written"]
    absence_known_at: AwareDatetime | None = None
    usual_band: Literal["original", "worked"]
    holiday_floor: Literal["retained_only", "all_credited"] | None = None
    review: str

    @model_validator(mode="after")
    def check_absence(self) -> Self:
        """Check the agency's own notice before applying the exception."""
        known = self.absence_known_at
        if (self.reason == "absence") != (known is not None) or (
            known and known.astimezone(UTC) > self.notified_at.astimezone(UTC)
        ):
            msg = "Require prior agency knowledge only for a sickness or absence change"
            raise ValueError(msg)
        return self

    def assess(self, shift: _RosteredShift) -> tuple[timedelta, _ChangeOutcome]:
        """Use the earlier start as the reviewed elapsed notice boundary."""
        start = min(self.original.starts_at, shift.starts_at)
        notice = start - self.notified_at.astimezone(UTC)
        if notice >= _NOTICE:
            return notice, "sufficient_notice"
        if (
            self.absence_known_at
            and start - self.absence_known_at.astimezone(UTC) < _NOTICE
        ):
            return notice, "unexpected_absence"
        return notice, "substitution"


class _OrdinaryShift(_RosteredShift):
    """The shift worked and any independently reviewed original roster."""

    change: _RosterChange | None = Field(default=None, exclude_if=lambda v: v is None)

    @property
    def original(self) -> _RosteredShift:
        """Recover the original sequence, including unchanged shifts."""
        return self.change.original if self.change else self

    @model_validator(mode="after")
    def check_change(self) -> Self:
        """Bind the original shift and reject a late or fictitious notice."""
        if self.change:
            old = self.original
            if old.shift_id != self.shift_id or (old.starts_at, old.ends_at) == (
                self.starts_at,
                self.ends_at,
            ):
                msg = "Require the same shift ID with a changed start or finish"
                raise ValueError(msg)
            if self.change.notified_at.astimezone(UTC) > min(
                old.starts_at,
                self.starts_at,
            ):
                msg = "Record notice no later than either shift start"
                raise ValueError(msg)
        return self


class NTHealthShiftsRequest(NTHealthScope):
    """A reviewed PH2 roster with a separate, source-bound holiday calendar."""

    mode: Literal["nt_health_shifts"]
    base_point: _Point
    weekly_minutes: Literal[2205, 2280]
    full_time_verified: Verified
    no_agency_override: Verified
    other_salary_inclusions_excluded: Verified
    quantity_kind: Literal["analyst_assumption", "observed_use"]
    history_complete: Verified
    roster_review: str
    premium_basis: Literal["substitution_holiday_first"]
    holidays: HolidayCalendar
    shifts: tuple[_OrdinaryShift, ...] = Field(min_length=1)
    whole_shift_ids: tuple[str, ...] = ()

    @model_validator(mode="after")
    def check_shifts(self) -> Self:
        """Apply a complete Darwin calendar to distinct ordered attendances."""
        if self.holidays.timezone != _DARWIN.key:
            msg = "Use an Australia/Darwin holiday calendar"
            raise ValueError(msg)
        if (
            len({s.shift_id.strip() for s in self.shifts}) != len(self.shifts)
            or len(set(self.whole_shift_ids)) != len(self.whole_shift_ids)
            or any(a.ends_at >= b.starts_at for a, b in pairwise(self.shifts))
        ):
            msg = "Use distinct IDs and separate ordered shifts"
            raise ValueError(msg)
        if any(
            a.original.ends_at >= b.original.starts_at for a, b in pairwise(self.shifts)
        ):
            msg = "Provide an ordered original roster without overlapping shifts"
            raise ValueError(msg)
        if min(self.shifts[0].starts_at, self.shifts[0].original.starts_at) < datetime(
            2026,
            2,
            6,
            tzinfo=_DARWIN,
        ) or max(self.shifts[-1].ends_at, self.shifts[-1].original.ends_at) > datetime(
            2027,
            1,
            1,
            tzinfo=_DARWIN,
        ):
            msg = "Require 2026 health shifts within the PH2 comparison window"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NTShiftSegment:
    """One dated ordinary portion with at most one additional rate."""

    shift_id: str
    starts_at: datetime
    ends_at: datetime
    premium: str
    extra_rate: Fraction
    paid_hours: Fraction
    top_up_hours: Fraction
    whole_shift_day: date | None


@dataclass(frozen=True)
class NTShiftDecision:
    """Notice and actual substituted hours for one changed attendance."""

    shift_id: str
    notice_hours: Fraction
    outcome: _ChangeOutcome
    substituted_hours: Fraction


@dataclass(frozen=True)
class NTHealthShiftsResult:
    """Additional pay alone, with the dated quote for every portion."""

    request: NTHealthShiftsRequest
    segments: tuple[NTShiftSegment, ...]
    prices: UnitQuoteResult
    changes: Annotated[
        tuple[NTShiftDecision, ...],
        Field(exclude_if=lambda items: not items),
    ] = ()


@dataclass(frozen=True)
class _PaidPart:
    start: datetime
    end: datetime
    day: date
    kind: str

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


def _paid_parts(shift: _RosteredShift, calendar: HolidayCalendar) -> list[_PaidPart]:
    cuts = duty_cuts(shift, calendar)
    if (
        isinstance(shift, _OrdinaryShift)
        and shift.change
        and shift.change.assess(shift)[1] == "substitution"
    ):
        limits = (shift.original.starts_at, shift.original.ends_at)
        cuts = sorted(
            set(cuts).union(t for t in limits if shift.starts_at < t < shift.ends_at),
        )
    breaks = [(p.starts_at, p.ends_at) for p in shift.unpaid_breaks]
    parts: list[_PaidPart] = []
    for a, b in pairwise(cuts):
        for start, end in uncovered_intervals(a, b, breaks):
            day = start.astimezone(_DARWIN).date()
            if holiday_at(start, calendar):
                kind = "holiday"
            elif day.weekday() == _SUNDAY:
                kind = "sunday"
            elif day.weekday() == _SATURDAY:
                kind = "saturday"
            else:
                kind = "weekday"
            parts.append(_PaidPart(start, end, day, kind))
    return parts


def _weekday_band(shift: _RosteredShift, parts: list[_PaidPart]) -> str:
    night = timedelta()
    for p in parts:
        morning = datetime.combine(p.day, time(6), _DARWIN)
        evening = datetime.combine(p.day, time(18), _DARWIN)
        night += max(timedelta(), min(p.end, morning) - p.start)
        night += max(timedelta(), p.end - max(p.start, evening))
    majority = 2 * night > sum((p.duration for p in parts), timedelta())
    if majority != (shift.night_basis is not None):
        msg = "Supply reviewed night history only for a strict night majority"
        raise ValueError(msg)
    if majority:
        return "continuous_night" if shift.night_basis == "over_four_weeks" else "night"
    start = shift.starts_at.astimezone(_DARWIN).time()
    if time(6) <= start < time(10):
        return "day"
    if time(10) <= start < time(18):
        return "afternoon"
    msg = "Shift start and hours do not establish a Schedule 3 band"
    raise ValueError(msg)


def _whole_shifts(
    request: NTHealthShiftsRequest,
    roster: dict[str, list[_PaidPart]],
) -> dict[str, tuple[date, str]]:
    """Apply the inclusive half-shift rule once per Sunday or holiday."""
    choices = set(request.whole_shift_ids)
    candidates: dict[date, dict[str, str]] = {}
    seen: dict[date, int] = {}
    for identity, parts in roster.items():
        special = [p for p in parts if p.kind in {"holiday", "sunday"}]
        if not special:
            continue
        dates = {(p.day, p.kind) for p in special}
        if len(dates) != 1:
            msg = "Review competing Sunday or holiday periods separately"
            raise ValueError(msg)
        day, kind = dates.pop()
        seen[day] = seen.get(day, 0) + 1
        if seen[day] > _MAX_SPECIAL_SHIFTS:
            msg = "Review more than two shifts on one Sunday or holiday separately"
            raise ValueError(msg)
        if 2 * sum((p.duration for p in special), timedelta()) >= sum(
            (p.duration for p in parts),
            timedelta(),
        ):
            candidates.setdefault(day, {})[identity] = kind
    eligible: dict[str, tuple[date, str]] = {}
    for day, options in candidates.items():
        if len(options) == 1:
            selected = next(iter(options))
        else:
            picked = choices.intersection(options)
            if len(picked) != 1:
                msg = "Select one whole shift for competing qualifying attendances"
                raise ValueError(msg)
            selected = picked.pop()
            choices.remove(selected)
        eligible[selected] = (day, options[selected])
    if choices:
        msg = "Provide whole shift IDs only to resolve competing qualifying shifts"
        raise ValueError(msg)
    return eligible


_HOLIDAY_HOURS = 4


def _change_rates(
    request: NTHealthShiftsRequest,
    shift: _OrdinaryShift,
    parts: list[_PaidPart],
    decisions: list[NTShiftDecision],
) -> tuple[str, dict[datetime, Fraction]]:
    """Replace only outside portions and credit the base already paid there."""
    change = shift.change
    if not change:
        return _weekday_band(shift, parts), {}
    notice, outcome = change.assess(shift)
    old = change.original
    original_parts = _paid_parts(old, request.holidays)

    rates: dict[datetime, Fraction] = {}
    worked = Fraction()
    if outcome == "substitution":
        # A break alone does not interrupt an outside portion. The original
        # roster separates the early and late stretches into different runs.
        openings: dict[bool, Fraction] = {}
        for p in parts:
            before = p.end <= old.starts_at
            if not before and p.start < old.ends_at:
                continue
            rate = _Rate(
                rule="shift",
                public_holiday=p.kind == "holiday",
                approval=change.approval,
            )
            factor = rate.weighted(p.day, 0, 1)
            opening = openings.setdefault(before, factor)
            week = request.weekly_minutes
            rates[p.start] = max(opening, factor) * week / rate.divisor(p.day, week) - 1
            worked += _hours(p.duration)
    decisions.append(NTShiftDecision(shift.shift_id, _hours(notice), outcome, worked))
    if outcome == "substitution" and change.usual_band == "original":
        if shift.night_basis:
            _weekday_band(shift, parts)
        return _weekday_band(old, original_parts), rates
    if old.night_basis:
        _weekday_band(old, original_parts)
    return _weekday_band(shift, parts), rates


def _holiday_balance(
    shift: _OrdinaryShift,
    parts: list[_PaidPart],
    special: tuple[date, str] | None,
    replacements: dict[datetime, Fraction],
) -> dict[datetime, Fraction]:
    """Prefer retained actual holiday duty when dating the one premium balance."""
    holiday = [p for p in parts if (special[1] if special else p.kind) == "holiday"]
    retained = [p for p in holiday if p.start not in replacements]
    total = sum((_hours(p.duration) for p in holiday), Fraction())
    kept = sum((_hours(p.duration) for p in retained), Fraction())
    basis = shift.change.holiday_floor if shift.change else None
    differs = 0 < kept < total and kept < _HOLIDAY_HOURS
    if differs != (basis is not None):
        msg = "Choose a holiday floor basis only when substitution changes the minimum"
        raise ValueError(msg)
    credited = kept if basis == "retained_only" else total
    if not retained or credited >= _HOLIDAY_HOURS:
        return {}
    first = next((p for p in retained if p.kind == "holiday"), retained[0])
    return {first.start: _HOLIDAY_HOURS - credited}


def price_nt_health_shifts(
    release: UnitQuoteRelease,
    request: NTHealthShiftsRequest,
) -> NTHealthShiftsResult:
    """Price one PH2 premium per paid interval plus any holiday premium balance."""
    request = NTHealthShiftsRequest.model_validate(request.model_dump())
    release = UnitQuoteRelease.model_validate(release.model_dump())
    _check_ph2(release, request)
    check_calendar_source(release, request.holidays)
    roster = {s.shift_id: _paid_parts(s, request.holidays) for s in request.shifts}
    whole = _whole_shifts(request, roster)
    segments: list[NTShiftSegment] = []
    quantities: list[QuoteQuantity] = []
    unit_per_hour = Fraction(360, 313 * request.weekly_minutes)
    decisions: list[NTShiftDecision] = []
    for shift in request.shifts:
        parts = roster[shift.shift_id]
        band, rates = _change_rates(request, shift, parts, decisions)
        special = whole.get(shift.shift_id)
        balance = _holiday_balance(shift, parts, special, rates)
        for p in parts:
            kind = special[1] if special else p.kind
            if kind == "weekday":
                kind = band
            top_up = balance.get(p.start, Fraction())
            credited = special[0] if special else None
            if p.start in rates:
                kind = "roster_change"
                rate = rates[p.start]
                credited = None
            else:
                rate = _PREMIUM[kind]
            hours = _hours(p.duration)
            quote = _salary(release, "PH2", request.base_point, p.day)
            segments.append(
                NTShiftSegment(
                    shift.shift_id,
                    p.start,
                    p.end,
                    kind,
                    rate,
                    hours,
                    top_up,
                    credited,
                ),
            )
            quantities.append(
                QuoteQuantity(
                    quantity_id=f"shift-{len(segments)}",
                    quote_id=quote.quote_id,
                    unit=quote.unit,
                    quantity=(hours + top_up) * rate * unit_per_hour,
                    valued_on=p.day,
                    quantity_kind=request.quantity_kind,
                    basis=request.roster_review,
                ),
            )
    return NTHealthShiftsResult(
        request,
        tuple(segments),
        price_units(release, tuple(quantities)),
        tuple(decisions),
    )
