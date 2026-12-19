# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NTPS Schedule 3 physical duties, salary differences and overtime."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, Field, StrictBool, model_validator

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
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    price_units,
)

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


class _Overtime(_Rate):
    """One cash extension of ordinary duty on the same Darwin date."""

    continuous_cash_verified: Verified
    rate_evidence: str
    unrelieved_exclusions_verified: Verified | None = None
    blocks: tuple[_Block, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def review_exclusions(self) -> Self:
        """Only the specific unrelieved rate requires the additional review."""
        if (self.rule == "unrelieved") != (self.unrelieved_exclusions_verified is True):
            msg = "Review the exclusions in 74.7(e)(ii) for an unrelieved shift only"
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
        if sum(b.minutes for b in blocks) > _DAY:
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
    if extra:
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
