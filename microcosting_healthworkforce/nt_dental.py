# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NTPS Schedule 3 dental assistant advancement within Technical 1."""

from dataclasses import dataclass
from datetime import date, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator

from microcosting_healthworkforce.nt_increments import (
    AGREEMENT,
    DIGEST,
    NTIncrementHistory,
)
from microcosting_healthworkforce.started_units import TimedExposure
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

# Schedule 11 Part A, PDF p. 238. Start the November 2025 column at
# agreement commencement for ordinary work. Back pay needs separate review.
_T1 = {
    date(2026, 2, 6): (62094, 63357, 64636, 65941, 67290, 68698, 69430),
    date(2026, 8, 13): (63957, 65258, 66575, 67919, 69309, 70759, 71513),
    date(2027, 8, 12): (66195, 67542, 68905, 70296, 71735, 73236, 74016),
    date(2028, 8, 10): (68512, 69906, 71317, 72756, 74246, 75799, 76607),
}
# Clause 35.5 gives 12/313 per fortnight. Schedule 3 cl 11.2(c)
# gives 36.75 ordinary hours per week, or 4,410 minutes per fortnight.
_PER_MINUTE = Fraction(12, 313 * 4410)
_EXPERIENCE_YEARS = 5
_QUALIFIED_YEARS = 2
_BARRIER = 5
_DARWIN = ZoneInfo("Australia/Darwin")
_SATURDAY = 5
_MIN_MEAL = timedelta(minutes=30)


class _DentalDuty(TimedExposure):
    """A complete Schedule 3 day, including paid tea and excluding a declared meal."""

    meal: TimedExposure | None = None
    ceo_determination: str | None = None
    saturday_review: str | None = None

    def minutes(self, day: date) -> int:
        """Check local spans and meal limits before using the ordinary day length."""
        start = self.starts_at.astimezone(_DARWIN)
        end = self.ends_at.astimezone(_DARWIN)
        if start.date() != day or end.date() != day or day.weekday() > _SATURDAY:
            msg = "Require one Monday to Saturday duty on the Darwin valuation date"
            raise ValueError(msg)
        saturday = day.weekday() == _SATURDAY
        if saturday != (self.saturday_review is not None):
            msg = "Record the separate Saturday pay review for Saturday duty only"
            raise ValueError(msg)
        if self.ceo_determination:
            valid = time(7, 30) <= start.time() and end.time() <= (
                time(13) if saturday else time(17, 30)
            )
        else:
            valid = start.time() == time(9) and end.time() == (
                time(12) if saturday else time(16, 45)
            )
        if not valid:
            msg = "Check ordinary duty times and any alternative CEO determination"
            raise ValueError(msg)
        duration = end - start
        longest = duration
        if meal := self.meal:
            length = meal.ends_at - meal.starts_at
            if not start < meal.starts_at < meal.ends_at < end or length < _MIN_MEAL:
                msg = "Require an unpaid meal of at least 30 minutes inside the duty"
                raise ValueError(msg)
            duration -= length
            longest = max(meal.starts_at - start, end - meal.ends_at)
        if longest > timedelta(hours=5):
            msg = "Check the unpaid meal and five-hour continuous duty limit"
            raise ValueError(msg)
        expected = 180 if saturday else 405
        if duration != timedelta(minutes=expected):
            msg = "Check the meal and complete ordinary duty length"
            raise ValueError(msg)
        return expected


class NTDentalCase(QuoteModel):
    """One dated assessment with an existing point or reviewed service history."""

    quantity_id: str
    valued_on: date
    ordinary_minutes: int | None = Field(
        default=None,
        ge=0,
        exclude_if=lambda v: v is None,
    )
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    baseline_point: Annotated[int, Field(ge=1, le=7)] | NTIncrementHistory
    credential: Literal["none", "certificate", "recognised_equivalent"]
    recognised_years: int = Field(ge=0)
    post_qualification_years: int = Field(ge=0)
    evidence_id: str
    reviewed: bool
    known_on: date
    duty: _DentalDuty | None = Field(default=None, exclude_if=lambda v: v is None)

    @model_validator(mode="after")
    def check_time(self) -> Self:
        """Validate each assessment even before collecting it into a request."""
        self.paid_minutes()
        return self

    def paid_minutes(self) -> int:
        """Use exactly one source of ordinary minutes."""
        if self.duty is not None and self.ordinary_minutes is None:
            return self.duty.minutes(self.valued_on)
        if self.ordinary_minutes is not None and self.duty is None:
            return self.ordinary_minutes
        msg = "Supply ordinary minutes or one full duty, exclusively"
        raise ValueError(msg)

    def pay_point(self) -> int:
        """Apply the higher applicable floor without undoing prior increments."""
        qualified = self.credential != "none"
        if self.post_qualification_years > self.recognised_years or (
            not qualified and self.post_qualification_years
        ):
            msg = "Inconsistent recognised post-qualification experience"
            raise ValueError(msg)
        baseline = self.baseline_point
        if isinstance(baseline, NTIncrementHistory):
            if baseline.grade != "T1" or baseline.employment != "full_time":
                msg = "Dental service requires a full-time T1 history"
                raise ValueError(msg)
            if not qualified and baseline.opening_point > _BARRIER:
                msg = "An opening point above five requires a qualification"
                raise ValueError(msg)
            baseline = baseline.point_on(self.valued_on)
            if not qualified:
                baseline = min(baseline, _BARRIER)
        if not qualified and baseline > _BARRIER:
            msg = "Advancement past point five requires a recognised qualification"
            raise ValueError(msg)
        # Schedule 3 cl 4 and cl 16.1 provide separate paths to point three.
        floor = 3 if qualified or self.recognised_years >= _EXPERIENCE_YEARS else 1
        if self.post_qualification_years >= _QUALIFIED_YEARS:
            floor = _BARRIER
        return max(baseline, floor)


class NTDentalRequest(QuoteModel):
    """One verified full-time day-worker appointment and its ordinary time."""

    mode: Literal["nt_dental"]
    appointment_evidence: str
    calendar_evidence: str
    cases: tuple[NTDentalCase, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def check_duties(self) -> Self:
        """Keep dated full duties separate from aggregate quantity requests."""
        timed = self.cases[0].duty is not None
        if any(timed != (case.duty is not None) for case in self.cases):
            msg = "Keep duty and aggregate minutes in separate requests"
            raise ValueError(msg)
        if timed and any(a.valued_on >= b.valued_on for a, b in pairwise(self.cases)):
            msg = "Use distinct, increasing duty dates"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NTDentalResult:
    """Retain all assessments beside the selected annual salary components."""

    request: NTDentalRequest
    prices: UnitQuoteResult


def _quantity(release: UnitQuoteRelease, case: NTDentalCase) -> QuoteQuantity:
    if not case.reviewed or not case.valued_on <= case.known_on <= release.as_known_on:
        msg = "Require a dated service review within the release knowledge horizon"
        raise ValueError(msg)
    point = case.pay_point()
    component = f"T1.{point}"
    for rate in release.quotes:
        if (
            rate.component != component
            or not rate.starts_on <= case.valued_on < rate.ends_on
        ):
            continue
        if (
            rate.unit != "year"
            or rate.source_id != AGREEMENT
            or rate.source_sha256 != DIGEST
        ):
            continue
        column = max((day for day in _T1 if day <= rate.starts_on), default=None)
        if column is None or any(column < day < rate.ends_on for day in _T1):
            continue
        if rate.amount == _T1[column][point - 1]:
            return QuoteQuantity(
                quantity_id=case.quantity_id,
                quote_id=rate.quote_id,
                unit="year",
                quantity=case.paid_minutes() * _PER_MINUTE,
                valued_on=case.valued_on,
                quantity_kind=case.quantity_kind,
                basis=case.evidence_id,
            )
    msg = f"Missing matching Schedule 11 salary for {component} within one column"
    raise ValueError(msg)


def price_nt_dental(
    release: UnitQuoteRelease,
    request: NTDentalRequest,
) -> NTDentalResult:
    """Price ordinary minutes on each side of a reviewed point or rate change."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTDentalRequest.model_validate(request.model_dump())
    if (
        release.jurisdiction != "NT"
        or release.currency != "AUD"
        or release.classification != "Dental Assistant T1"
    ):
        msg = "Expected an NT Dental Assistant T1 appointment in AUD"
        raise ValueError(msg)
    quantities = tuple(_quantity(release, case) for case in request.cases)
    return NTDentalResult(request, price_units(release, quantities))
