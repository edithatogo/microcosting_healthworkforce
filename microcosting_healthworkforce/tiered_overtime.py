# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit nondecreasing cumulative overtime tiers for one supplied pay period."""

from decimal import MAX_EMAX, MIN_EMIN, Decimal, localcontext
from fractions import Fraction
from typing import Self
lazy from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator

from microcosting_healthworkforce.numeric import fraction_to_decimal
from microcosting_healthworkforce.roster_costing import (
    OvertimeRule,
    PayPeriod,
    RosterCostRow,
    cost_overtime_period,
)
lazy from microcosting_healthworkforce.conditions import ConditionRelease
lazy from microcosting_healthworkforce.costing import Activity


class OvertimeTier(BaseModel):
    """A threshold and its total salary multiplier, both explicitly supplied."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    threshold_hours: Decimal = Field(ge=0, allow_inf_nan=False)
    multiplier: Decimal = Field(ge=1, allow_inf_nan=False)


class TieredOvertimeRule(BaseModel):
    """A dated, reviewed and source-linked series of cumulative thresholds."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    rule_id: str = Field(min_length=1)
    tiers: tuple[OvertimeTier, ...] = Field(min_length=1)
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    effective_from: date
    effective_to: date
    reviewed: bool

    @model_validator(mode="after")
    def valid_tiers(self) -> Self:
        """Reject decreasing or duplicate thresholds and decreasing multipliers."""
        for previous, current in zip(self.tiers, self.tiers[1:], strict=False):
            if (
                current.threshold_hours <= previous.threshold_hours
                or current.multiplier < previous.multiplier
            ):
                msg = "Overtime tiers must increase without lowering rates"
                raise ValueError(msg)
        return self


class TierPremium(BaseModel):
    """An additive increment above one threshold, not an exclusive band."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    threshold_hours: Decimal
    total_multiplier: Decimal
    incremental_multiplier: Decimal
    hours_at_or_above: Decimal
    premium: Decimal
    rows: tuple[RosterCostRow, ...]


class TieredOvertimeResult(BaseModel):
    """Base components counted once, with incremental tier premiums and lineage."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    release_id: str
    rule_id: str
    method_id: str = "cumulative_salary_overtime_tiers_v1"
    base_cost: Decimal
    total: Decimal
    exact_total_numerator: int
    exact_total_denominator: int = Field(gt=0)
    tiers: tuple[TierPremium, ...]


def _exact_increment(current: Decimal, previous: Decimal) -> tuple[Decimal, Decimal]:
    """Retain exact finite input digits when forming a synthetic tier multiplier."""
    values = (current, previous)
    minimum_exponent = min(
        *(value.adjusted() - len(value.as_tuple().digits) + 1 for value in values),
        0,
    )
    precision = max(*(value.adjusted() for value in values), 0) - minimum_exponent + 2
    with localcontext() as context:
        context.prec = max(context.prec, precision)
        context.Emax = MAX_EMAX
        context.Emin = MIN_EMIN
        increment = current - previous
        return increment, Decimal(1) + increment


def incremental_tier_rules(
    rule: TieredOvertimeRule,
) -> tuple[tuple[OvertimeTier, Decimal, OvertimeRule], ...]:
    """Turn total multipliers into reviewed additive single-threshold rules."""
    rule = TieredOvertimeRule.model_validate(rule.model_dump())
    previous = Decimal(1)
    result: list[tuple[OvertimeTier, Decimal, OvertimeRule]] = []
    for tier in rule.tiers:
        incremental, applied_multiplier = _exact_increment(tier.multiplier, previous)
        single = OvertimeRule(
            rule_id=rule.rule_id,
            threshold_hours=tier.threshold_hours,
            multiplier=applied_multiplier,
            source_id=rule.source_id,
            source_sha256=rule.source_sha256,
            citation=rule.citation,
            effective_from=rule.effective_from,
            effective_to=rule.effective_to,
            reviewed=rule.reviewed,
        )
        result.append((tier, incremental, single))
        previous = tier.multiplier
    return tuple(result)


def cost_tiered_overtime(
    release: ConditionRelease,
    period: PayPeriod,
    rule: TieredOvertimeRule,
    activities: tuple[Activity, ...],
    local_timezone: str,
) -> TieredOvertimeResult:
    """Add salary premium increments above each nondecreasing tier threshold.

    Threshold hours are cumulative, so a later tier's hours are also included in
    earlier tier hours. Base salary and other base components are counted once.
    Eligibility, award interpretation, pay-period completeness and premium stacking
    remain explicit caller assertions as for the underlying overtime method.
    """
    rule = TieredOvertimeRule.model_validate(rule.model_dump())
    tiers: list[TierPremium] = []
    exact_base: Fraction | None = None
    exact_premiums = Fraction(0)
    method_id = "cumulative_salary_overtime_tiers_v1"
    for tier, incremental, single in incremental_tier_rules(rule):
        result = cost_overtime_period(
            release,
            period,
            single,
            activities,
            local_timezone,
        )
        if result.method_id == "cumulative_salary_overtime_v2":
            method_id = "cumulative_salary_overtime_tiers_v2"
        exact_premium = Fraction(
            result.exact_premium_numerator,
            result.exact_premium_denominator,
        )
        exact_premiums += exact_premium
        if exact_base is None:
            exact_base = (
                Fraction(result.exact_total_numerator, result.exact_total_denominator)
                - exact_premium
            )
        tiers.append(
            TierPremium(
                threshold_hours=tier.threshold_hours,
                total_multiplier=tier.multiplier,
                incremental_multiplier=incremental,
                hours_at_or_above=result.overtime_hours,
                premium=fraction_to_decimal(exact_premium),
                rows=result.rows,
            ),
        )
    if exact_base is None:
        msg = "At least one overtime tier is required"
        raise ValueError(msg)
    return TieredOvertimeResult(
        release_id=release.release_id,
        rule_id=rule.rule_id,
        method_id=method_id,
        base_cost=fraction_to_decimal(exact_base),
        total=fraction_to_decimal(exact_base + exact_premiums),
        exact_total_numerator=(exact_base + exact_premiums).numerator,
        exact_total_denominator=(exact_base + exact_premiums).denominator,
        tiers=tuple(tiers),
    )
