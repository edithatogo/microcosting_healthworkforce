# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit minimum engagement and worked-hours overtime composition."""

from datetime import UTC, date
from decimal import Decimal
from fractions import Fraction
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, model_validator

from microcosting_healthworkforce.minimum_engagement import (
    MinimumEngagementResult,
    MinimumEngagementRule,
    cost_minimum_engagement,
)
from microcosting_healthworkforce.numeric import fraction_to_decimal
from microcosting_healthworkforce.roster_costing import (
    OvertimeRule,
    PayPeriod,
    RosterCostResult,
    cost_overtime_period,
)
from microcosting_healthworkforce.tiered_overtime import (
    TieredOvertimeRule,
    incremental_tier_rules,
)
lazy from microcosting_healthworkforce.conditions import ConditionRelease
lazy from microcosting_healthworkforce.costing import Activity


class InteractionResult(BaseModel):
    """Keep the two reviewed rule results and the exact combined amount."""

    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    method: Literal["worked_overtime_ordinary_minimum_v1"]
    minimum_result: MinimumEngagementResult
    overtime_result: RosterCostResult
    minimum_total: Decimal
    overtime_increment: Decimal
    total: Decimal
    exact_total_numerator: int
    exact_total_denominator: int = Field(gt=0)
    interaction_rule_id: str
    interaction_source_id: str
    interaction_source_sha256: str
    interaction_citation: str
    minimum_rule_id: str
    overtime_rule_id: str
    minimum_source_id: str
    minimum_source_sha256: str
    minimum_citation: str
    overtime_source_id: str
    overtime_source_sha256: str
    overtime_citation: str


def _validate_interaction_authority(
    *,
    reviewed: bool,
    citation: str,
    effective_from: date,
    effective_to: date,
) -> None:
    """Require independently reviewed, bounded interaction authority."""
    if not reviewed or not citation.strip() or effective_to <= effective_from:
        msg = "Interaction requires review, citation and effective dates"
        raise ValueError(msg)


class InteractionRules(BaseModel):
    """Require the caller to select a supported, reviewed interaction."""

    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    method: Literal["worked_overtime_ordinary_minimum_v1"]
    minimum: MinimumEngagementRule
    overtime: OvertimeRule
    rule_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    effective_from: date
    effective_to: date
    reviewed: bool

    @model_validator(mode="after")
    def validate_interaction(self) -> Self:
        """Require an independently reviewed, bounded interaction assertion."""
        _validate_interaction_authority(
            reviewed=self.reviewed,
            citation=self.citation,
            effective_from=self.effective_from,
            effective_to=self.effective_to,
        )
        return self


class TieredInteractionRules(BaseModel):
    """Explicitly select worked-time tier premiums and an ordinary minimum."""

    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    method: Literal["worked_tiered_overtime_ordinary_minimum_v1"]
    minimum: MinimumEngagementRule
    overtime: TieredOvertimeRule
    rule_id: str = Field(min_length=1)
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    effective_from: date
    effective_to: date
    reviewed: bool

    @model_validator(mode="after")
    def validate_interaction(self) -> Self:
        """Apply the same authority checks as the original interaction."""
        _validate_interaction_authority(
            reviewed=self.reviewed,
            citation=self.citation,
            effective_from=self.effective_from,
            effective_to=self.effective_to,
        )
        return self


class TieredInteractionTier(BaseModel):
    """One additive tier and its complete independently checked result."""

    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    threshold_hours: Decimal
    total_multiplier: Decimal
    incremental_multiplier: Decimal
    result: InteractionResult


class TieredInteractionResult(BaseModel):
    """Retain each tier's evidence and count the minimum only once."""

    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)
    method: Literal["worked_tiered_overtime_ordinary_minimum_v1"]
    minimum_result: MinimumEngagementResult
    tiers: tuple[TieredInteractionTier, ...]
    total: Decimal
    exact_total_numerator: int
    exact_total_denominator: int = Field(gt=0)


def cost_minimum_with_overtime(
    release: ConditionRelease,
    period: PayPeriod,
    rules: InteractionRules,
    activity: Activity,
    local_timezone: str,
) -> InteractionResult:
    """Apply overtime to worked time and pay minimum top-up at ordinary rates.

    The caller must explicitly select and substantiate this interaction. It does
    not treat unworked guaranteed hours as overtime-eligible work.
    """
    rules = InteractionRules.model_validate(rules.model_dump())
    day = activity.starts_at.astimezone(UTC).astimezone(ZoneInfo(local_timezone)).date()
    if not rules.effective_from <= day < rules.effective_to:
        msg = "Interaction rule does not cover activity date"
        raise ValueError(msg)
    source = release.sources.require_applicable(
        rules.source_id,
        day,
        release.jurisdiction,
        release.employer,
        release.classification,
    ).require_published_by(release.as_known_at)
    source.require_retrieved_by(release.as_known_at)
    if source.sha256 != rules.source_sha256:
        msg = "Interaction source hash mismatch"
        raise ValueError(msg)
    minimum = rules.minimum
    overtime = rules.overtime
    guaranteed = cost_minimum_engagement(release, minimum, activity, local_timezone)
    worked = cost_overtime_period(
        release,
        period,
        overtime,
        (activity,),
        local_timezone,
    )
    premium = Fraction(worked.exact_premium_numerator, worked.exact_premium_denominator)
    exact = Fraction(
        guaranteed.exact_total_numerator,
        guaranteed.exact_total_denominator,
    )
    exact += premium
    return InteractionResult(
        method=rules.method,
        minimum_result=guaranteed,
        overtime_result=worked,
        minimum_total=guaranteed.total,
        overtime_increment=Decimal(premium.numerator) / premium.denominator,
        total=Decimal(exact.numerator) / exact.denominator,
        exact_total_numerator=exact.numerator,
        exact_total_denominator=exact.denominator,
        interaction_rule_id=rules.rule_id,
        interaction_source_id=rules.source_id,
        interaction_source_sha256=rules.source_sha256,
        interaction_citation=rules.citation,
        minimum_rule_id=minimum.rule_id,
        overtime_rule_id=overtime.rule_id,
        minimum_source_id=minimum.source_id,
        minimum_source_sha256=minimum.source_sha256,
        minimum_citation=minimum.citation,
        overtime_source_id=overtime.source_id,
        overtime_source_sha256=overtime.source_sha256,
        overtime_citation=overtime.citation,
    )


def cost_minimum_with_tiered_overtime(
    release: ConditionRelease,
    period: PayPeriod,
    rules: TieredInteractionRules,
    activity: Activity,
    local_timezone: str,
) -> TieredInteractionResult:
    """Apply reviewed tier premiums to worked time, counting the minimum once.

    The caller must substantiate this interaction, the eligible worked history
    and the selected minimum. Guaranteed unworked hours do not enter the tier
    history or earn overtime. No other interaction or rounding is inferred.
    """
    rules = TieredInteractionRules.model_validate(rules.model_dump())
    tiers: list[TieredInteractionTier] = []
    minimum: MinimumEngagementResult | None = None
    premiums = Fraction(0)
    for tier, incremental, overtime in incremental_tier_rules(rules.overtime):
        single = InteractionRules.model_validate(
            {
                **rules.model_dump(exclude={"method", "overtime"}),
                "method": "worked_overtime_ordinary_minimum_v1",
                "overtime": overtime,
            },
        )
        result = cost_minimum_with_overtime(
            release,
            period,
            single,
            activity,
            local_timezone,
        )
        if minimum is None:
            minimum = result.minimum_result
        premiums += Fraction(
            result.overtime_result.exact_premium_numerator,
            result.overtime_result.exact_premium_denominator,
        )
        tiers.append(
            TieredInteractionTier(
                threshold_hours=tier.threshold_hours,
                total_multiplier=tier.multiplier,
                incremental_multiplier=incremental,
                result=result,
            ),
        )
    if minimum is None:
        msg = "At least one overtime tier is required"
        raise ValueError(msg)
    exact = Fraction(minimum.exact_total_numerator, minimum.exact_total_denominator)
    exact += premiums
    return TieredInteractionResult(
        method=rules.method,
        minimum_result=minimum,
        tiers=tuple(tiers),
        total=fraction_to_decimal(exact),
        exact_total_numerator=exact.numerator,
        exact_total_denominator=exact.denominator,
    )
