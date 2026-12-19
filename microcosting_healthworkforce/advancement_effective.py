# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Resolve and price progression from reviewed service and scope inputs."""

from dataclasses import dataclass
from datetime import date, timedelta
from fractions import Fraction
from typing import Literal
lazy from decimal import Decimal

from pydantic import Field

from microcosting_healthworkforce.source_registry import SourceRecord, SourceRegistry
from microcosting_healthworkforce.unit_quotes import (
    NonnegativeQuantity,
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_EB12_EXPERIENCE_MONTHS = 24
_EB12_ORDINARY_HOURS = 2400
_EB12_TOP_POINT = 4


class AdvancementEvidence(QuoteModel):
    """Reviewed dates and opaque evidence for a qualified application."""

    service_completed_on: date
    application_received_on: date
    known_on: date
    evidence_id: str
    evidence_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    reviewed: bool


class AdvancementRule(QuoteModel):
    """Source and scope for the later-of commencement rule."""

    source_id: str
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str
    jurisdiction: str
    employer: str
    classification: str
    as_known_on: date
    reviewed: bool


@dataclass(frozen=True)
class AdvancementCommencement:
    """Retain the exact inputs and both candidate commencement dates."""

    rule: AdvancementRule
    evidence: AdvancementEvidence
    source: SourceRecord
    day_after_service: date
    effective_from: date


def resolve_advancement_commencement(
    rule: AdvancementRule,
    evidence: AdvancementEvidence,
    sources: SourceRegistry,
) -> AdvancementCommencement:
    """Use the later of application receipt and the day after service completion.

    The evidence supplies the reviewed service threshold date, including any
    continuity and calendar conventions. Qualification, appointment eligibility,
    payment processing and later progression remain separate decisions.
    """
    rule = AdvancementRule.model_validate(rule.model_dump())
    evidence = AdvancementEvidence.model_validate(evidence.model_dump())
    sources = SourceRegistry.model_validate(sources.model_dump())
    if not rule.reviewed or not evidence.reviewed:
        msg = "Advancement requires reviewed rule and eligibility evidence"
        raise ValueError(msg)
    if not (
        max(evidence.service_completed_on, evidence.application_received_on)
        <= evidence.known_on
        <= rule.as_known_on
    ):
        msg = "Advancement evidence dates exceed the knowledge horizon"
        raise ValueError(msg)
    if evidence.service_completed_on == date.max:
        msg = "Service completion must allow a following day"
        raise ValueError(msg)
    day_after_service = evidence.service_completed_on + timedelta(days=1)
    effective_from = max(day_after_service, evidence.application_received_on)
    source = sources.require_applicable(
        rule.source_id,
        effective_from,
        rule.jurisdiction,
        rule.employer,
        rule.classification,
    ).require_published_by(rule.as_known_on)
    if (
        source.sha256 != rule.source_sha256
        or source.retrieved_at is None
        or source.retrieved_at.date() > rule.as_known_on
    ):
        msg = "Advancement source must match the held and known edition"
        raise ValueError(msg)
    return AdvancementCommencement(
        rule,
        evidence,
        source,
        day_after_service,
        effective_from,
    )


class DailyServiceCredit(QuoteModel):
    """Reviewed hours credited to the current pay point on a payroll-local date."""

    day: date
    hours: Decimal = Field(gt=0, allow_inf_nan=False)


class CreditedHoursHistory(QuoteModel):
    """Complete eligible history for one appointment at one pay point."""

    pay_point: str = Field(min_length=1)
    employment_basis: str = Field(min_length=1)
    evidence_id: str = Field(min_length=1)
    evidence_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    known_on: date
    reviewed: bool
    complete: bool
    credits: tuple[DailyServiceCredit, ...]

    def threshold_day(
        self,
        threshold_hours: Decimal | int,
        *,
        as_known_on: date,
    ) -> date | None:
        """Find the first credited day without deciding a payroll commencement."""
        history = CreditedHoursHistory.model_validate(self.model_dump())
        if not (history.reviewed and history.complete):
            msg = "Credited hours require reviewed scope and complete history"
            raise ValueError(msg)
        if (
            type(threshold_hours) not in (int, Decimal)
            or (
                isinstance(threshold_hours, Decimal) and not threshold_hours.is_finite()
            )
            or threshold_hours <= 0
        ):
            msg = "Require a positive finite credit threshold"
            raise ValueError(msg)
        target = Fraction(threshold_hours)
        dates = {credit.day for credit in history.credits}
        if len(dates) != len(history.credits):
            msg = "Credited hours require one total per date"
            raise ValueError(msg)
        if history.known_on > as_known_on or any(
            day > history.known_on for day in dates
        ):
            msg = "Credited hours exceed the knowledge horizon"
            raise ValueError(msg)
        total = Fraction(0)
        for credit in sorted(history.credits, key=lambda item: item.day):
            total += Fraction(credit.hours)
            if total >= target:
                return credit.day
        return None


class CreditedHoursRule(AdvancementRule):
    """Reviewed scope and the hours needed for same-day progression."""

    threshold_hours: Decimal = Field(gt=0, allow_inf_nan=False)
    eligible_employment_bases: frozenset[str] = Field(min_length=1)


@dataclass(frozen=True)
class CreditedHoursCommencement:
    """Retain source and input history for a threshold crossing."""

    rule: CreditedHoursRule
    history: CreditedHoursHistory
    source: SourceRecord
    effective_from: date


def resolve_credited_hours_commencement(
    rule: CreditedHoursRule,
    history: CreditedHoursHistory,
    sources: SourceRegistry,
) -> CreditedHoursCommencement | None:
    """Find the first crossing date for reviewed credits at the current pay point."""
    rule = CreditedHoursRule.model_validate(rule.model_dump())
    sources = SourceRegistry.model_validate(sources.model_dump())
    if not rule.reviewed:
        msg = "Credited hours require reviewed scope and complete history"
        raise ValueError(msg)
    if history.employment_basis not in rule.eligible_employment_bases:
        msg = "Employment basis is outside the reviewed progression rule"
        raise ValueError(msg)
    day = history.threshold_day(rule.threshold_hours, as_known_on=rule.as_known_on)
    if day is None:
        return None
    source = _require_progression_source(rule, day, sources)
    return CreditedHoursCommencement(rule, history, source, day)


def _require_progression_source(
    rule: AdvancementRule,
    day: date,
    sources: SourceRegistry,
) -> SourceRecord:
    source = sources.require_applicable(
        rule.source_id,
        day,
        rule.jurisdiction,
        rule.employer,
        rule.classification,
    ).require_published_by(rule.as_known_on)
    if (
        source.sha256 != rule.source_sha256
        or source.retrieved_at is None
        or source.retrieved_at.date() > rule.as_known_on
    ):
        msg = "Progression source must match the held and known edition"
        raise ValueError(msg)
    return source


class Eb12ExperienceRule(AdvancementRule):
    """The EB12 clause 13.1 decision for one covered appointment basis."""

    work_pattern: Literal["full_time", "part_time", "casual"]


class Eb12CasualService(QuoteModel):
    """Reviewed same-employer service and ordinary hours in the classification."""

    continuous_months: int = Field(ge=0)
    ordinary_hours_in_classification: Decimal = Field(ge=0, allow_inf_nan=False)


class Eb12ExperienceCase(QuoteModel):
    """An explicit quantity with a complete service assessment at its value date."""

    quantity_id: str
    quantity: NonnegativeQuantity
    unit: str
    valued_on: date
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    current_pay_point: Literal[1, 2, 3, 4]
    salary_months_at_point: int = Field(ge=0)
    casual: Eb12CasualService | None = None
    known_on: date
    evidence_id: str
    evidence_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    reviewed: Literal[True]
    history_complete: Literal[True]


@dataclass(frozen=True)
class Eb12ExperienceSelection:
    """Retain the assessment, chosen point and agreement beside the wage ledger."""

    case: Eb12ExperienceCase
    pay_point: str
    source: SourceRecord


@dataclass(frozen=True)
class Eb12ExperienceResult:
    """Trace one selected base or experience-point rate for each date."""

    rule: Eb12ExperienceRule
    selections: tuple[Eb12ExperienceSelection, ...]
    prices: UnitQuoteResult


def price_eb12_experience(
    release: UnitQuoteRelease,
    rule: Eb12ExperienceRule,
    cases: tuple[Eb12ExperienceCase, ...],
) -> Eb12ExperienceResult:
    """Apply clause 13.1 to reviewed service and price each supplied quantity.

    Casual continuity uses reviewed post-break service under clause 13.1.2(b)(iii).
    Hours apply to the classification and salary months apply to the named point.
    Release components identify the pay points for the reviewed appointment basis.
    """
    rule = Eb12ExperienceRule.model_validate(rule.model_dump())
    release = UnitQuoteRelease.model_validate(release.model_dump())
    if (
        not rule.reviewed
        or rule.source_id != "qld-eb12"
        or rule.jurisdiction != "QLD"
        or rule.classification not in {"OO2", "OO3"}
        or (rule.jurisdiction, rule.employer, rule.classification, rule.as_known_on)
        != (
            release.jurisdiction,
            release.employer,
            release.classification,
            release.as_known_on,
        )
    ):
        msg = (
            "Experience increment requires reviewed and matching EB12 OO2 or OO3 scope"
        )
        raise ValueError(msg)
    if not cases:
        msg = "Experience increment requires an assessed quantity"
        raise ValueError(msg)
    selections: list[Eb12ExperienceSelection] = []
    quantities: list[QuoteQuantity] = []
    for original_case in cases:
        case = Eb12ExperienceCase.model_validate(original_case.model_dump())
        if not case.valued_on <= case.known_on <= rule.as_known_on:
            msg = "Experience assessment dates exceed the knowledge horizon"
            raise ValueError(msg)
        casual = case.casual
        if (rule.work_pattern == "casual") != (casual is not None):
            msg = (
                "Casual EB12 experience requires reviewed continuous service and hours"
            )
            raise ValueError(msg)
        source = _require_progression_source(rule, case.valued_on, release.sources)
        service_met = (
            case.current_pay_point == _EB12_TOP_POINT
            if casual is None
            else casual.continuous_months >= _EB12_EXPERIENCE_MONTHS
            and casual.ordinary_hours_in_classification >= _EB12_ORDINARY_HOURS
        )
        eligible = (
            case.salary_months_at_point >= _EB12_EXPERIENCE_MONTHS and service_met
        )
        point = f"{_EB12_TOP_POINT}E" if eligible else str(case.current_pay_point)
        pay_point = f"{rule.classification}.{point}"
        quote = next(
            (
                rate
                for rate in release.quotes
                if rate.component == pay_point
                and rate.unit == case.unit
                and rate.starts_on <= case.valued_on < rate.ends_on
            ),
            None,
        )
        if quote is None:
            msg = f"Missing applicable {case.unit} quote for {pay_point}"
            raise ValueError(msg)
        quantities.append(
            QuoteQuantity(
                quantity_id=case.quantity_id,
                quote_id=quote.quote_id,
                unit=case.unit,
                quantity=case.quantity,
                valued_on=case.valued_on,
                quantity_kind=case.quantity_kind,
                basis=case.evidence_id,
            ),
        )
        selections.append(Eb12ExperienceSelection(case, pay_point, source))
    return Eb12ExperienceResult(
        rule,
        tuple(selections),
        price_units(release, tuple(quantities)),
    )
