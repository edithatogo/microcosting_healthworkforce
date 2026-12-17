# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Review one full-time SA medical award interval before pricing paid hours."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Literal, Self

from pydantic import Field, StrictBool, model_validator

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import Condition, ConditionRelease
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.derived_components import (
    DerivedComponentRule,
    DerivedCost,
    cost_derived_activity,
    cost_derived_snapshot,
)
from microcosting_healthworkforce.unit_quotes import QuoteModel


@dataclass(frozen=True)
class _Edition:
    digest: str
    year: int
    # Schedule 1 Parts I and III. Check individual progression separately.
    trainees: tuple[int, int, int, int]
    consultants: tuple[int, int, int, int]
    seniors: tuple[int, int, int, int, int]
    # Part VIII and Part IX (i)-(iv), in printed order.
    annual: tuple[int, int, int, int, int]


_EDITIONS = {
    "sa-medical-officers-award-may-2022": _Edition(
        "fbcf26e2c8c7b5483cba5fc704a8085960f78dba5b88f180c5506385ea440850",
        2021,
        (77191, 80968, 79744, 83518),
        (107288, 111042, 114794, 118544),
        (124169, 127926, 131670, 134580, 137297),
        (4008, 6399, 14996, 23597, 64684),
    ),
    "sa-medical-officers-award-swc-2022": _Edition(
        "2595f720e054a0322a4217f82fb4519b05d026ccb11baf7264c8547cd4cefc5c",
        2022,
        (81205, 85178, 83891, 87861),
        (112867, 116816, 120763, 124708),
        (130626, 134578, 138517, 141578, 144436),
        (4216, 6732, 15776, 24824, 68048),
    ),
    "sa-medical-officers-award-swc-2023": _Edition(
        "5700c31606d04ddcf3a38d52e47db97524cd870c2e562203450c5df3b26b9613",
        2023,
        (85874, 90076, 88715, 92913),
        (119357, 123533, 127707, 131879),
        (138137, 142316, 146482, 149719, 152741),
        (4458, 7119, 16683, 26251, 71961),
    ),
    "sa-medical-officers-award-swc-2024": _Edition(
        "29c0d0bbec07906ad4d158d648204db55e81ec3da3bf685301c23ac48275592f",
        2024,
        (89094, 93454, 92042, 96397),
        (123833, 128165, 132496, 136824),
        (143317, 147653, 151975, 155333, 158469),
        (4625, 7386, 17309, 27235, 74660),
    ),
    "sa-medical-officers-award-swc-2025": _Edition(
        "96002979d858727cc875975a7279ee9f240bcb280222a97d5e841429e8464b61",
        2025,
        (92212, 96725, 95263, 99771),
        (128167, 132651, 137133, 141613),
        (148333, 152821, 157294, 160770, 164015),
        (4787, 7645, 17915, 28188, 77273),
    ),
    "sa-medical-officers-award-2026-consolidation": _Edition(
        "098241eadee2fc62b660d2e3a2694348ccccc8870037c02ae9c289a5f199e667",
        2026,
        (96592, 101319, 99788, 104510),
        (134255, 138952, 143647, 148340),
        (155379, 160080, 164765, 168407, 171806),
        (5014, 8008, 18766, 29527, 80943),
    ),
}
_BANDS = ("qualification", "small-unit", "large-unit", "division", "clinical-director")
_TRAINEES = (
    "Resident Medical Officer year 6",
    "Resident Medical Officer year 7 and thereafter",
    "Registrar year 3",
    "Registrar year 4",
)
_CONSULTANTS = tuple(f"Consultant Level {n}" for n in range(1, 5))
_SENIORS = tuple(f"Senior Consultant Level {n}" for n in range(5, 10))
_GRADES = _TRAINEES + _CONSULTANTS + _SENIORS
_FORTNIGHT = timedelta(days=14)


def _anniversary(start: date, years: int) -> date:
    """Clamp 29 February to the last day of the target February."""
    year = start.year + years
    return date(year, start.month, min(start.day, monthrange(year, start.month)[1]))


class HigherQualification(QuoteModel):
    """Clause 4.3.1 requires both the exams and certified work."""

    kind: Literal["qualification"]
    passed_on: date
    certified_from: date
    recognition: Literal["granted", "pending_practical_time"]
    recognition_on: date

    def check(self, term: Condition) -> None:
        """Limit pending recognition to its stated final twelve months."""
        day = term.effective_from
        if self.recognition == "granted":
            valid = self.recognition_on <= day
        else:
            valid = term.effective_to <= self.recognition_on <= _anniversary(day, 1)
        if (
            not valid
            or self.passed_on > self.recognition_on
            or max(self.passed_on, self.certified_from) > day
        ):
            msg = "Review the examination, recognition and work certification dates"
            raise ValueError(msg)


class DirectorReview(QuoteModel):
    """Reviewed clause 4.3.2.5 criteria including the applicable indexed floor."""

    indexed_minimum_aud: Decimal = Field(ge=180_000_000, allow_inf_nan=False)
    operating_budget_aud: Decimal = Field(ge=180_000_000, allow_inf_nan=False)
    budgeted_fte: Decimal = Field(ge=1000, allow_inf_nan=False)
    strategy_and_reporting_evidence: str

    @model_validator(mode="after")
    def check_index(self) -> Self:
        """Check the applicable threshold even when above the printed minimum."""
        if self.operating_budget_aud < self.indexed_minimum_aud:
            msg = "Operating budget below indexed Director minimum"
            raise ValueError(msg)
        return self


class Management(QuoteModel):
    """One reviewed Senior Consultant appointment under clause 4.3.2."""

    kind: Literal["management"]
    band: Literal["small-unit", "large-unit", "division", "clinical-director"]
    appointed_on: date
    clinical_and_management_evidence: str
    director: DirectorReview | None = None

    @model_validator(mode="after")
    def check_director(self) -> Self:
        """Require the additional review only for the fourth band."""
        if (self.band == "clinical-director") != (self.director is not None):
            msg = "Director evidence must match the Clinical Services Director band"
            raise ValueError(msg)
        return self

    def check(self, term: Condition) -> None:
        """Require a new appointment after the five-year term."""
        end = _anniversary(self.appointed_on, 5)
        if self.appointed_on > term.effective_from or term.effective_to > end:
            msg = "Management condition lies outside one five-year appointment"
            raise ValueError(msg)


class ContinuousDuty(QuoteModel):
    """Explicitly reviewed regular essential patient care under clause 4.3.3."""

    basis: Literal["night_and_weekend", "exceptionally_long_hours", "both"]
    joint_decision_on: date
    service_and_review_evidence: str
    on_call_or_recall: StrictBool


class NominalHours(QuoteModel):
    """One dated quantity for comparison with a timed activity."""

    as_of: date
    hours: Decimal = Field(ge=0, allow_inf_nan=False)


class SAMedicalRequest(QuoteModel):
    """Select a single reviewed clinical appointment and salary period."""

    first_period: date
    period_evidence: str
    appointment_evidence: str
    allowance: HigherQualification | Management | None = Field(discriminator="kind")
    continuous_duty: ContinuousDuty | None
    work: NominalHours | Activity


@dataclass(frozen=True)
class SAMedicalCost:
    """Keep the full duty instalment separate from the priced exposure."""

    release_sha256: str
    request: SAMedicalRequest
    result: DerivedCost
    duty_fortnight: Fraction | None


def _check_group(
    release: ConditionRelease,
    request: SAMedicalRequest,
    salary: Condition,
    edition: _Edition,
) -> None:
    role = release.classification
    award = request.allowance
    if isinstance(award, HigherQualification):
        eligible = role in _TRAINEES and request.continuous_duty is None
    else:
        eligible = role in _SENIORS or (award is None and role in _CONSULTANTS)
    floors = edition.trainees + edition.consultants + edition.seniors
    if not eligible or salary.value < floors[_GRADES.index(role)]:
        msg = "Classification, salary threshold or duty conflicts with the appointment"
        raise ValueError(msg)
    if award is not None:
        award.check(salary)


def _check_period(salary: Condition, edition: _Edition, first: date) -> None:
    trigger = date(edition.year, 7, 1)
    following = trigger.replace(year=trigger.year + 1)
    # Continue the reviewed fortnightly calendar to the next July boundary.
    next_first = following + (first - following) % _FORTNIGHT
    if not (
        trigger <= first < trigger + _FORTNIGHT
        and first <= salary.effective_from < salary.effective_to <= next_first
    ):
        msg = (
            "Expected the reviewed first pay period on or after 1 July and one edition"
        )
        raise ValueError(msg)


def _terms(
    release: ConditionRelease,
    request: SAMedicalRequest,
) -> tuple[Condition, Condition]:
    if (
        release.jurisdiction != "SA"
        or release.as_known_at is None
        or release.employment_basis is None
        or release.employment_basis.kind != "full_time"
    ):
        msg = "Expected a dated full-time SA release"
        raise ValueError(msg)
    release.require_retrievals_by(release.as_known_at)
    award = request.allowance
    kinds = {"salary": "salary", "hours": "paid_hours"}
    if award is not None:
        kinds[award.kind] = "fixed_annual"
    terms = {c.component: c for c in release.conditions}
    if (
        len(terms) != len(release.conditions)
        or {k: c.kind for k, c in terms.items()} != kinds
    ):
        msg = "Expected salary, hours and only the selected annual component"
        raise ValueError(msg)
    salary = terms["salary"]
    edition = _EDITIONS.get(salary.source_id)
    if edition is None or salary.source_sha256 != edition.digest:
        msg = "Unrecognised SA medical award edition"
        raise ValueError(msg)
    for term in terms.values():
        if (
            term.source_id != salary.source_id
            or term.effective_from != salary.effective_from
            or term.effective_to != salary.effective_to
            or term.included_components
            or term.payroll_salary_divisor
            or term.allowance_divisor
            or term.retrospective
        ):
            msg = "Require one unbundled interval, edition and paid-hours basis"
            raise ValueError(msg)
    _check_period(salary, edition, request.first_period)
    _check_group(release, request, salary, edition)
    if award is not None:
        label = award.band if isinstance(award, Management) else award.kind
        if terms[award.kind].value != edition.annual[_BANDS.index(label)]:
            msg = "Annual price does not match the selected Schedule 1 band"
            raise ValueError(msg)
    return salary, terms["hours"]


def _rules(
    request: SAMedicalRequest,
    salary: Condition,
) -> tuple[DerivedComponentRule, ...]:
    duty = request.continuous_duty
    if duty is None:
        if request.allowance is None:
            msg = "Select an allowance or continuous duty"
            raise ValueError(msg)
        return ()
    if duty.on_call_or_recall or duty.joint_decision_on >= salary.effective_from:
        msg = "Require advance approval and exclude on-call and recall"
        raise ValueError(msg)
    bases = ("salary", "management") if request.allowance else ("salary",)
    return (
        DerivedComponentRule(
            rule_id="sa-medical-4.3.3",
            component="continuous-duty",
            bases=bases,
            fraction=Decimal("0.05"),
            effective_from=salary.effective_from,
            effective_to=salary.effective_to,
            source_id=salary.source_id,
            source_sha256=salary.source_sha256,
            citation="SA Medical Officers Award 4.3.3.1-6",
            reviewed=True,
        ),
    )


def cost_sa_medical(
    release: ConditionRelease,
    request: SAMedicalRequest,
) -> SAMedicalCost:
    """Price one static or Adelaide-local exposure with the same checked rules."""
    release = ConditionRelease.model_validate(release.model_dump())
    request = SAMedicalRequest.model_validate(request.model_dump())
    salary, hours = _terms(release, request)
    rules = _rules(request, salary)
    work = request.work
    if isinstance(work, Activity):
        if work.resources > 1:
            msg = "Price one medical appointment at a time"
            raise ValueError(msg)
        result = cost_derived_activity(release, work, "Australia/Adelaide", rules)
    else:
        result = cost_derived_snapshot(release, work.as_of, work.hours, rules)
    # One release interval and a common divisor allow the exact annual duty
    # amount to be recovered even for an overnight or zero-hour comparison.
    due = (
        result.rows[0].hourly_amount * Fraction(hours.value) * 12 / 313
        if rules
        else None
    )
    return SAMedicalCost(release_sha256(release), request, result, due)
