# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reviewed NTPS ordinary service increments, clauses 35-36 and Schedule 11."""

from calendar import monthrange
from collections import deque
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from typing import Literal, Self

from pydantic import Field, model_validator

from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

AGREEMENT = "nt-general-2025-2029-schedule-11"
DIGEST = "893ac4e32e5078581d40dca32bfa438efcedf2ebfb943c3e9f4fa24ec55616ec"
_COMMENCEMENT = date(2026, 2, 6)
# Schedule 11 Part A, PDF pp. 236 and 238. No automatic move between grades.
_TOP = {
    "AO2": 5,
    "AO3": 4,
    "AO4": 6,
    "AO5": 3,
    "AO6": 4,
    "AO7": 3,
    "T1": 7,
    "T2": 6,
    "T3": 5,
    "T4": 4,
    "T5": 4,
    "T6": 3,
}
_YEAR = 12


def _months(start: date, count: int) -> date:
    """Use the reviewed anniversary convention, anchored to the original day."""
    years, month = divmod(start.month - 1 + count, _YEAR)
    year = start.year + years
    return date(year, month + 1, min(start.day, monthrange(year, month + 1)[1]))


class NTService(QuoteModel):
    """Credited service at this grade. The final spell is open."""

    starts_on: date
    ends_before: date | None = None


class NTDeferral(QuoteModel):
    """Reviewed written decision, including any early release or extension."""

    due_on: date
    until: date
    evidence: str
    extension_until: date | None = None
    extension_evidence: str | None = None

    @model_validator(mode="after")
    def dates(self) -> Self:
        """Enforce the two decision limits separately under clause 36.9."""
        limit = _months(self.due_on, 6)
        if not self.due_on < self.until <= limit:
            msg = "First deferral must last at most six months"
            raise ValueError(msg)
        if (self.extension_until is None) != (self.extension_evidence is None):
            msg = "Require a separate decision for a further deferral"
            raise ValueError(msg)
        if self.extension_until is not None and not (
            self.until == limit
            and limit
            < self.extension_until
            <= min(_months(limit, 6), _months(self.due_on, 12))
        ):
            msg = "Only a full six-month deferral can be extended by up to six months"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NTIncrement:
    """Service threshold and actual anniversary are separate dates."""

    due_on: date
    effective_on: date


class NTIncrementHistory(QuoteModel):
    """One reviewed grade. Coalesce continuous service regardless of weekly hours."""

    grade: str
    employment: Literal["full_time", "part_time"]
    opening_point: int = Field(ge=1)
    service: tuple[NTService, ...] = Field(min_length=1)
    deferrals: tuple[NTDeferral, ...]
    month_rule: Literal["clamp_last_day"]
    review: str
    reviewed: bool

    @model_validator(mode="after")
    def check_service(self) -> Self:
        """Require unambiguous whole-month credits for earlier broken service."""
        if not self.reviewed or self.opening_point > _TOP.get(self.grade, 0):
            msg = "Require reviewed ordinary NTPS grade and opening point"
            raise ValueError(msg)
        if self.service[-1].ends_before is not None:
            msg = "Supply an open final spell of service"
            raise ValueError(msg)
        for prior, current in zip(self.service[:-1], self.service[1:], strict=True):
            start, end = prior.starts_on, prior.ends_before
            if end is None or not start < end < current.starts_on:
                msg = "Require ordered, disjoint service with adjacent periods combined"
                raise ValueError(msg)
            months = (end.year - start.year) * _YEAR + end.month - start.month
            if _months(start, months) != end:
                msg = "Partial months of broken service require separate review"
                raise ValueError(msg)
        return self

    def _next_due(self, start: date, through: date) -> date | None:
        """Credit twelve completed months within the preceding 24 months."""
        month_starts: deque[date] = deque(maxlen=_YEAR)
        for spell in self.service:
            first = max(start, spell.starts_on)
            stop = min(spell.ends_before or through, through)
            cursor = first
            count = 0
            while cursor < stop:
                count += 1
                end = _months(first, count)
                if end > stop:
                    if stop == spell.ends_before:
                        msg = "Partial month of broken service after increment"
                        raise ValueError(msg)
                    break
                month_starts.append(cursor)
                if len(month_starts) == _YEAR and end <= _months(month_starts[0], 24):
                    return end
                cursor = end
        return None

    def require_active(self, day: date) -> None:
        """Reject out-of-edition dates and interruptions in service."""
        if day < _COMMENCEMENT or not any(
            s.starts_on <= day and (s.ends_before is None or day < s.ends_before)
            for s in self.service
        ):
            msg = "Require active service under this edition on the selected date"
            raise ValueError(msg)

    def increments(self, through: date) -> tuple[NTIncrement, ...]:
        """Restart the service clock on each effective anniversary."""
        NTIncrementHistory.model_validate(self.model_dump())
        self.require_active(through)
        decisions = {d.due_on: d for d in self.deferrals}
        if len(decisions) != len(self.deferrals):
            msg = "Duplicate deferral for the same anniversary"
            raise ValueError(msg)
        start = self.service[0].starts_on
        steps: list[NTIncrement] = []
        for _ in range(self.opening_point, _TOP[self.grade]):
            due = self._next_due(start, through)
            if due is None:
                break
            self.require_active(due)
            decision = decisions.pop(due, None)
            start = (
                due if decision is None else decision.extension_until or decision.until
            )
            self.require_active(start)
            if any(due < spell.starts_on <= start for spell in self.service):
                msg = "Review an interrupted deferral separately"
                raise ValueError(msg)
            steps.append(NTIncrement(due, start))
        if decisions:
            msg = "Deferral does not match a service anniversary in this assessment"
            raise ValueError(msg)
        return tuple(steps)

    def point_on(self, day: date) -> int:
        """Calculate the ordinary point before applying any special schedule."""
        return self.opening_point + sum(
            step.effective_on <= day for step in self.increments(day)
        )


class NTIncrementEvent(QuoteModel):
    """Reviewed fraction of one full-time fortnight at a single point and price."""

    quantity_id: str
    valued_on: date
    fortnight_share: Fraction = Field(ge=0, le=1)
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    basis: str


class NTIncrementRequest(QuoteModel):
    """A single appointment with no special advancement or barrier."""

    mode: Literal["nt_increments"]
    history: NTIncrementHistory
    events: tuple[NTIncrementEvent, ...] = Field(min_length=1)


@dataclass(frozen=True)
class NTIncrementResult:
    """Retain the source decisions and exact ordinary salary quantities."""

    request: NTIncrementRequest
    increments: tuple[NTIncrement, ...]
    prices: UnitQuoteResult


def price_nt_increments(
    release: UnitQuoteRelease,
    request: NTIncrementRequest,
) -> NTIncrementResult:
    """Apply the reviewed salary component and clause 35.5 fortnightly fraction."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTIncrementRequest.model_validate_json(request.model_dump_json())
    history = request.history
    through = max(e.valued_on for e in request.events)
    if (
        release.jurisdiction != "NT"
        or release.currency != "AUD"
        or release.classification != history.grade
        or through > release.as_known_on
    ):
        msg = "Require matching NT grade, AUD and dated review within the release"
        raise ValueError(msg)
    steps = history.increments(through)
    quantities: list[QuoteQuantity] = []
    for event in request.events:
        day = event.valued_on
        history.require_active(day)
        point = history.opening_point + sum(s.effective_on <= day for s in steps)
        component = f"{history.grade}.{point}"
        rate = next(
            (
                q
                for q in release.quotes
                if q.component == component
                and q.unit == "year"
                and q.source_id == AGREEMENT
                and q.source_sha256 == DIGEST
                and q.starts_on <= day < q.ends_on
            ),
            None,
        )
        if rate is None:
            msg = f"Missing reviewed Schedule 11 annual quote for {component}"
            raise ValueError(msg)
        quantities.append(
            QuoteQuantity(
                quantity_id=event.quantity_id,
                quote_id=rate.quote_id,
                unit="year",
                quantity=event.fortnight_share * Fraction(12, 313),
                valued_on=day,
                quantity_kind=event.quantity_kind,
                basis=event.basis,
            ),
        )
    return NTIncrementResult(request, steps, price_units(release, tuple(quantities)))


_FULL_MINUTES = 38 * 60 * 2
_FORTNIGHT_DAYS = 14


class NTShiftRoster(QuoteModel):
    """One reviewed 38-hour role under clauses 35.6-7, 69 and 70."""

    starts_on: date
    weekly_role_minutes: Literal[2280]
    contracted_minutes: int = Field(gt=0, le=_FULL_MINUTES)
    shiftworker: bool
    salary_basis: Literal["schedule_11_only"]
    evidence: str


class NTShiftSalaryRequest(QuoteModel):
    """Ordinary shares already include the part-time fraction."""

    mode: Literal["nt_shift_salary"]
    roster: NTShiftRoster
    ordinary: NTIncrementRequest

    @model_validator(mode="after")
    def allocation(self) -> Self:
        """Reject mismatched appointments and excess or out-of-period shares."""
        roster = self.roster
        full = self.ordinary.history.employment == "full_time"
        if not roster.shiftworker or full != (
            roster.contracted_minutes == _FULL_MINUTES
        ):
            msg = "Require a shiftworker roster matching the employment basis"
            raise ValueError(msg)
        allocated = Fraction()
        for event in self.ordinary.events:
            if not 0 <= (event.valued_on - roster.starts_on).days < _FORTNIGHT_DAYS:
                msg = "Ordinary salary must fall within the reviewed fortnight"
                raise ValueError(msg)
            allocated += event.fortnight_share
        if allocated * _FULL_MINUTES > roster.contracted_minutes:
            msg = "Allocated salary exceeds contracted minutes for this fortnight"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NTShiftSalaryResult:
    """Keep the salary ledger and shift allowance separate from penalties."""

    roster: NTShiftRoster
    ordinary: NTIncrementResult
    allowance: Fraction
    total: Fraction


def price_nt_shift_salary(
    release: UnitQuoteRelease,
    request: NTShiftSalaryRequest,
) -> NTShiftSalaryResult:
    """Calculate 3.4% once on the allocated salary, including any point changes."""
    request = NTShiftSalaryRequest.model_validate_json(request.model_dump_json())
    ordinary = price_nt_increments(release, request.ordinary)
    allowance = ordinary.prices.total * Fraction(17, 500)
    return NTShiftSalaryResult(
        request.roster,
        ordinary,
        allowance,
        ordinary.prices.total + allowance,
    )
