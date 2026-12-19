# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit daily capped-salary overtime adjustment to an existing base ledger."""

from dataclasses import dataclass
from datetime import UTC, date, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    ConditionCostResult,
    ConditionRelease,
    cost_condition_activity,
    exact_hourly_components,
)
from microcosting_healthworkforce.costing import Activity
lazy from microcosting_healthworkforce.conditions import Condition
lazy from microcosting_healthworkforce.unit_quotes import NonnegativeQuantity


class DailyTier(BaseModel):
    """Starting cumulative overtime hours and the total salary multiplier."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    starts_at_hours: Decimal = Field(ge=0, allow_inf_nan=False)
    multiplier: Decimal = Field(gt=0, allow_inf_nan=False)


class TierCashHours(BaseModel):
    """A caller-reviewed payable duration for a named cash tier."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    starts_at_hours: Decimal = Field(ge=0, allow_inf_nan=False)
    payable_hours: Decimal = Field(ge=0, allow_inf_nan=False)


class PayrollBasisReview(BaseModel):
    """Explicitly review the capped rule against one exact condition release."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    release_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    evidence: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_evidence(self) -> Self:
        """Require a substantive explanation of the reviewed salary basis."""
        if not self.evidence.strip():
            msg = "Payroll basis review evidence must not be blank"
            raise ValueError(msg)
        return self


class CappedDailyRule(BaseModel):
    """A specifically reviewed cash rule and hourly salary cap, with provenance."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    rule_id: str = Field(min_length=1)
    salary_cap_hourly: Decimal = Field(ge=0, allow_inf_nan=False)
    tiers: tuple[DailyTier, ...] = Field(min_length=1)
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    effective_from: date
    effective_to: date
    reviewed: bool
    time_off_cash_multiplier: Decimal | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )
    payroll_basis_review: PayrollBasisReview | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )

    @model_validator(mode="after")
    def validate_rule(self) -> Self:
        """Require a sourced contiguous schedule starting at zero."""
        if (
            not self.reviewed
            or not self.citation.strip()
            or self.effective_to <= self.effective_from
        ):
            msg = "Rule requires review, citation and a nonempty effective period"
            raise ValueError(msg)
        if self.tiers[0].starts_at_hours != 0 or any(
            b.starts_at_hours <= a.starts_at_hours
            for a, b in zip(self.tiers, self.tiers[1:], strict=False)
        ):
            msg = "Tier thresholds must start at zero and strictly increase"
            raise ValueError(msg)
        return self


class DailyHistory(BaseModel):
    """Caller-supplied complete daily eligible overtime history."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    prior_hours: NonnegativeQuantity
    complete: bool
    flat_cash_payable_hours: Decimal | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )
    time_off_payable_hours: Decimal | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )
    tiered_cash_payable_hours: tuple[TierCashHours, ...] | None = Field(
        default=None,
        min_length=1,
        exclude_if=lambda value: value is None,
    )


@dataclass(frozen=True)
class DailyTierAdjustment:
    """An exact payable duration and signed adjustment for a single tier."""

    tier_start: Decimal
    multiplier: Decimal
    hours: Fraction
    adjustment: Fraction


@dataclass(frozen=True)
class CappedOvertimeResult:
    """Retain the original base ledger and the independently auditable adjustment."""

    base: ConditionCostResult
    rule: CappedDailyRule
    prior_overtime_hours: NonnegativeQuantity
    effective_salary_basis: Fraction
    adjustments: tuple[DailyTierAdjustment, ...]
    total: Fraction
    time_off_hours: Fraction = Fraction(0)
    time_off_cash: Fraction | None = None


def check_capped_salary_basis(
    release: ConditionRelease,
    salary: Condition,
    review: PayrollBasisReview | None,
) -> None:
    """Check salary inclusions and payroll authority before computing either rate."""
    if salary.included_components:
        msg = "Capped overtime requires salary without bundled components"
        raise ValueError(msg)
    if salary.payroll_salary_divisor is not None and review is None:
        msg = "Capped overtime requires a reviewed payroll salary basis"
        raise ValueError(msg)
    if salary.payroll_salary_divisor is None and review is not None:
        msg = "A payroll basis review requires a declared salary divisor"
        raise ValueError(msg)
    if review is not None and (review.release_sha256 != release_sha256(release)):
        msg = "Payroll basis review does not match the condition release"
        raise ValueError(msg)


def _uncapped_salary_rate(
    release: ConditionRelease,
    day: date,
    rule: CappedDailyRule,
) -> Fraction:
    current = [
        c for c in release.conditions if c.effective_from <= day < c.effective_to
    ]
    salary = next(c for c in current if c.kind == "salary")
    check_capped_salary_basis(release, salary, rule.payroll_basis_review)
    return exact_hourly_components(release, day)[salary.component]


def cost_capped_daily_overtime(
    release: ConditionRelease,
    rule: CappedDailyRule,
    activity: Activity,
    local_timezone: str,
    history: DailyHistory,
) -> CappedOvertimeResult:
    """Replace counted salary for explicit overtime; retain other base components.

    The caller establishes eligibility, the applicable day/rate schedule and cash
    choice. An explicit time-off multiplier replaces cash tiers and grants one
    hour of leave credit per worked hour. Holiday precedence, recall grouping
    and rounding require separate review. Cash tier overrides retain the original
    worked time when subtracting salary already counted in the base ledger.
    The supplied cap and source must apply to the identified worker and day.
    """
    release = ConditionRelease.model_validate(release.model_dump())
    rule = CappedDailyRule.model_validate(rule.model_dump())
    activity = Activity.model_validate(activity.model_dump())
    history = DailyHistory.model_validate(
        history.model_dump(exclude={"prior_hours"})
        | {"prior_hours": history.prior_hours},
    )
    if not history.complete:
        msg = "Complete nonnegative daily overtime history is required"
        raise ValueError(msg)
    if activity.resources != Decimal(1):
        msg = "Capped overtime requires one resource"
        raise ValueError(msg)
    zone = ZoneInfo(local_timezone)
    start = activity.starts_at.astimezone(UTC)
    end = activity.ends_at.astimezone(UTC)
    day = start.astimezone(zone).date()
    if (end - timedelta(microseconds=1)).astimezone(zone).date() != day:
        msg = "Capped overtime cannot span local calendar dates"
        raise ValueError(msg)
    if not rule.effective_from <= day < rule.effective_to:
        msg = "Capped overtime rule does not cover activity date"
        raise ValueError(msg)
    source = release.sources.require_applicable(
        rule.source_id,
        day,
        release.jurisdiction,
        release.employer,
        release.classification,
    ).require_published_by(release.as_known_at)
    source.require_retrieved_by(release.as_known_at)
    if source.sha256 != rule.source_sha256:
        msg = "Capped overtime source hash mismatch"
        raise ValueError(msg)
    base = cost_condition_activity(release, activity, local_timezone)
    salary_rate = _uncapped_salary_rate(release, day, rule)
    basis = min(salary_rate, Fraction(rule.salary_cap_hourly))
    elapsed = end - start
    micros = (elapsed.days * 86400 + elapsed.seconds) * 1000000 + elapsed.microseconds
    remaining = Fraction(micros, 3600000000)
    exact_base = Fraction(base.exact_total_numerator, base.exact_total_denominator)
    payable_hours = history.time_off_payable_hours
    if (multiplier := rule.time_off_cash_multiplier) is not None:
        if history.flat_cash_payable_hours is not None:
            msg = "Flat cash payable hours cannot apply to a time-off rule"
            raise ValueError(msg)
        if history.tiered_cash_payable_hours is not None:
            msg = "Tiered cash payable hours cannot apply to a time-off rule"
            raise ValueError(msg)
        cash_hours = remaining if payable_hours is None else Fraction(payable_hours)
        cash = cash_hours * basis * Fraction(multiplier)
        adjustment = cash - remaining * salary_rate
        return CappedOvertimeResult(
            base,
            rule,
            history.prior_hours,
            basis,
            (DailyTierAdjustment(Decimal(0), multiplier, cash_hours, adjustment),),
            exact_base + adjustment,
            time_off_hours=remaining,
            time_off_cash=cash,
        )
    if payable_hours is not None:
        msg = "Explicit time-off payable hours require a time-off rule"
        raise ValueError(msg)
    adjustments = _reviewed_cash_adjustments(
        rule,
        history,
        remaining,
        basis,
        salary_rate,
    )
    return CappedOvertimeResult(
        base,
        rule,
        history.prior_hours,
        basis,
        adjustments,
        exact_base + sum((x.adjustment for x in adjustments), Fraction(0)),
    )


def _reviewed_cash_adjustments(
    rule: CappedDailyRule,
    history: DailyHistory,
    worked: Fraction,
    basis: Fraction,
    salary_rate: Fraction,
) -> tuple[DailyTierAdjustment, ...]:
    prior = Fraction(history.prior_hours)
    worked_by_tier = _worked_hours_by_tier(rule.tiers, worked, prior)
    payable_by_tier = worked_by_tier
    tiered = history.tiered_cash_payable_hours
    if (flat := history.flat_cash_payable_hours) is not None:
        if tiered is not None:
            msg = "Choose either flat or tiered cash payable hours"
            raise ValueError(msg)
        if len(rule.tiers) != 1:
            msg = "Explicit flat cash payable hours require a single tier"
            raise ValueError(msg)
        payable_by_tier = {rule.tiers[0].starts_at_hours: Fraction(flat)}
    elif tiered is not None:
        if tuple(row.starts_at_hours for row in tiered) != tuple(
            tier.starts_at_hours for tier in rule.tiers
        ):
            msg = "Payable hours must match the daily tier thresholds in order"
            raise ValueError(msg)
        payable_by_tier = {
            row.starts_at_hours: Fraction(row.payable_hours) for row in tiered
        }

    adjustments: list[DailyTierAdjustment] = []
    for tier in rule.tiers:
        if tier.starts_at_hours not in payable_by_tier:
            continue
        payable_hours = payable_by_tier[tier.starts_at_hours]
        counted_salary = (
            worked_by_tier.get(tier.starts_at_hours, Fraction(0)) * salary_rate
        )
        cash = payable_hours * basis * Fraction(tier.multiplier)
        adjustments.append(
            DailyTierAdjustment(
                Decimal(0) if flat is not None else tier.starts_at_hours,
                tier.multiplier,
                payable_hours,
                cash - counted_salary,
            ),
        )
    return tuple(adjustments)


def _worked_hours_by_tier(
    tiers: tuple[DailyTier, ...],
    worked: Fraction,
    prior: Fraction,
) -> dict[Decimal, Fraction]:
    end = prior + worked
    hours_by_tier: dict[Decimal, Fraction] = {}
    for index, tier in enumerate(tiers):
        lower = max(prior, Fraction(tier.starts_at_hours))
        upper = end
        if index + 1 < len(tiers):
            upper = min(end, Fraction(tiers[index + 1].starts_at_hours))
        if upper > lower:
            hours_by_tier[tier.starts_at_hours] = upper - lower
    return hours_by_tier


def quarter_hour_cash_duration(worked: timedelta) -> timedelta:
    """Apply the actual-work minimum, then round to the nearest quarter hour."""
    minimum = timedelta(minutes=30)
    increment = timedelta(minutes=15)
    if worked < timedelta(0):
        msg = "Worked duration must be nonnegative"
        raise ValueError(msg)
    if worked < minimum:
        return timedelta(0)
    quarters, remainder = divmod(worked, increment)
    twice_remainder = remainder * 2
    if twice_remainder == increment:
        msg = "A midpoint requires a reviewed rounding decision"
        raise ValueError(msg)
    return increment * (quarters + (twice_remainder > increment))
