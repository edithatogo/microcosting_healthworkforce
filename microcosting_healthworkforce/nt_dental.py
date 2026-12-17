# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NTPS Schedule 3 dental assistant advancement within Technical 1."""

from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from typing import Literal

from pydantic import Field

from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_AGREEMENT = "nt-general-2025-2029-schedule-11"
_DIGEST = "893ac4e32e5078581d40dca32bfa438efcedf2ebfb943c3e9f4fa24ec55616ec"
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


class NTDentalCase(QuoteModel):
    """One dated assessment after reviewing ordinary increments separately."""

    quantity_id: str
    valued_on: date
    ordinary_minutes: int = Field(ge=0)
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    baseline_point: int = Field(ge=1, le=7)
    credential: Literal["none", "certificate", "recognised_equivalent"]
    recognised_years: int = Field(ge=0)
    post_qualification_years: int = Field(ge=0)
    evidence_id: str
    reviewed: bool
    known_on: date

    def pay_point(self) -> int:
        """Apply the higher applicable floor without undoing prior increments."""
        qualified = self.credential != "none"
        if self.post_qualification_years > self.recognised_years or (
            not qualified and self.post_qualification_years
        ):
            msg = "Inconsistent recognised post-qualification experience"
            raise ValueError(msg)
        if not qualified and self.baseline_point > _BARRIER:
            msg = "Advancement past point five requires a recognised qualification"
            raise ValueError(msg)
        # Schedule 3 cl 4 and cl 16.1 provide separate paths to point three.
        floor = 3 if qualified or self.recognised_years >= _EXPERIENCE_YEARS else 1
        if self.post_qualification_years >= _QUALIFIED_YEARS:
            floor = _BARRIER
        return max(self.baseline_point, floor)


class NTDentalRequest(QuoteModel):
    """One verified full-time day-worker appointment and its ordinary time."""

    mode: Literal["nt_dental"]
    appointment_evidence: str
    calendar_evidence: str
    cases: tuple[NTDentalCase, ...] = Field(min_length=1)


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
            or rate.source_id != _AGREEMENT
            or rate.source_sha256 != _DIGEST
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
                quantity=case.ordinary_minutes * _PER_MINUTE,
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
