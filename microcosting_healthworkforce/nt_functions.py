# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NTPS Schedule 3 physical duties, salary differences and continuous overtime."""

from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
from typing import Annotated, Literal, Self

from pydantic import Field, StrictBool, model_validator

from microcosting_healthworkforce.nt_health import (
    AGREEMENT,
    AGREEMENT_SHA256,
    AUGUST_CHANGE,
    NTHealthScope,
    Verified,
)
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    UnitQuote,
    UnitQuoteRelease,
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
type _Point = Annotated[int, Field(ge=1, le=3)]


class _Block(QuoteModel):
    """One continuous block of payable minutes with a single duty classification."""

    duty: Literal["usual", "training", "special", "higher_class"]
    minutes: int = Field(gt=0, le=_DAY)


class _Overtime(QuoteModel):
    """One cash extension of ordinary duty on the same Darwin date."""

    rule: Literal["general_day", "five_day", "shift", "unrelieved"]
    public_holiday: StrictBool
    approval: Literal["prior_direction", "subsequent_written"]
    continuous_cash_verified: Verified
    rate_evidence: str
    unrelieved_exclusions_verified: Verified | None = None
    blocks: tuple[_Block, ...] = Field(min_length=1)

    def check_rule(self, day: date, week: int) -> None:
        """Require an unambiguous choice of general or schedule-specific terms."""
        if (self.rule == "unrelieved") != (self.unrelieved_exclusions_verified is True):
            msg = "Review the exclusions in 74.7(e)(ii) for an unrelieved shift only"
            raise ValueError(msg)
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

    def weighted(self, day: date, elapsed: int, minutes: int) -> Fraction:
        """Apply the approved tier without resetting at a change of duty."""
        if self.public_holiday:
            return Fraction(5 * minutes, 2)
        if self.rule == "unrelieved":
            limit = 480
        elif self.rule == "five_day":
            limit = 180 if day.weekday() == _SATURDAY else _DAY
        elif self.rule == "shift" or day.weekday() == _SUNDAY:
            limit = 0
        else:
            limit = 120
        first = min(minutes, max(0, limit - elapsed))
        return 2 * minutes - Fraction(first, 2)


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
    weekly_minutes: int
    full_time_verified: Verified
    no_agency_override: Verified
    other_salary_inclusions_excluded: Verified
    quantity_kind: Literal["analyst_assumption", "observed_use"]
    days: tuple[NTFunctionsDay, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        """Keep one complete record per day and require a reviewed weekly basis."""
        if self.weekly_minutes not in _WEEK_OPTIONS:
            msg = "Expected a reviewed weekly basis under 56.1"
            raise ValueError(msg)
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


def price_nt_functions(
    release: UnitQuoteRelease,
    request: NTFunctionsRequest,
) -> NTFunctionsResult:
    """Apply clauses 5, 8.4 and 12.1 without adding a second salary."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTFunctionsRequest.model_validate(request.model_dump())
    request.check_scope(release)
    if release.classification != "PH2":
        msg = "Require a PH2 appointment for the special functions comparison"
        raise ValueError(msg)
    rows = tuple(_row(release, item, request.weekly_minutes) for item in request.days)
    return NTFunctionsResult(
        request,
        release.release_id,
        sha256(release.model_dump_json().encode()).hexdigest(),
        rows,
        sum((row.adjustment for row in rows), Fraction(0)),
        sum((row.total for row in rows), Fraction(0)),
    )
