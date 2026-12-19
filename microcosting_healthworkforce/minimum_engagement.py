# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""One explicitly eligible minimum engagement with declared pay components."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Literal, Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, model_validator

from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    cost_condition_activity,
    exact_hourly_components,
)
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.numeric import fraction_to_decimal
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)


class MinimumEngagementRule(BaseModel):
    """A reviewed and scoped minimum with explicit component inclusions."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    rule_id: str = Field(min_length=1)
    minimum_hours: Decimal = Field(gt=0, allow_inf_nan=False)
    included_components: tuple[str, ...] = Field(min_length=1)
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    effective_from: date
    effective_to: date
    reviewed: bool
    eligibility_confirmed: bool

    @model_validator(mode="after")
    def valid_rule(self) -> Self:
        """Require reviewed eligibility, unique components and bounded dates."""
        if not self.reviewed or not self.eligibility_confirmed:
            msg = "Minimum engagement review and eligibility must be confirmed"
            raise ValueError(msg)
        if not self.citation.strip() or self.effective_to <= self.effective_from:
            msg = "Minimum engagement needs a citation and effective dates"
            raise ValueError(msg)
        if len(set(self.included_components)) != len(self.included_components) or any(
            not item.strip() for item in self.included_components
        ):
            msg = "Minimum engagement components must be unique and nonempty"
            raise ValueError(msg)
        return self


class MinimumEngagementResult(BaseModel):
    """Worked and additional guaranteed pay, with explicit source provenance."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    release_id: str
    method_id: str = "minimum_engagement_components_v1"
    activity_id: str
    starts_at: datetime
    ends_at: datetime
    worked_hours: Decimal
    paid_minimum_hours: Decimal
    worked_cost: Decimal
    minimum_increment: Decimal
    total: Decimal
    exact_total_numerator: int
    exact_total_denominator: int = Field(gt=0)
    included_components: tuple[str, ...]
    condition_ids: tuple[str, ...]
    rule_id: str
    source_id: str
    source_sha256: str
    citation: str


def _engagement_hours(
    release: ConditionRelease | UnitQuoteRelease,
    rule: MinimumEngagementRule,
    activity: Activity,
    local_timezone: str,
) -> tuple[date, Fraction, Fraction]:
    """Check one engagement and return local date, elapsed and payable hours."""
    try:
        zone = ZoneInfo(local_timezone)
    except ZoneInfoNotFoundError as exc:
        msg = "Unknown engagement timezone"
        raise ValueError(msg) from exc
    cutoff = (
        release.as_known_on
        if isinstance(release, UnitQuoteRelease)
        else release.as_known_at
    )
    if activity.resources != Decimal(1):
        msg = "Minimum engagement requires exactly one resource"
        raise ValueError(msg)
    day = activity.starts_at.astimezone(UTC).astimezone(zone).date()
    final_day = (
        (activity.ends_at.astimezone(UTC) - timedelta(microseconds=1))
        .astimezone(zone)
        .date()
    )
    if final_day != day:
        msg = "Minimum engagement cannot span local calendar dates"
        raise ValueError(msg)
    if not rule.effective_from <= day < rule.effective_to:
        msg = "Minimum engagement rule does not cover activity date"
        raise ValueError(msg)
    source = release.sources.require_applicable(
        rule.source_id,
        day,
        release.jurisdiction,
        release.employer,
        release.classification,
    ).require_published_by(cutoff)
    source.require_retrieved_by(cutoff)
    if source.sha256 != rule.source_sha256:
        msg = "Minimum engagement rule source hash mismatch"
        raise ValueError(msg)
    elapsed = activity.ends_at.astimezone(UTC) - activity.starts_at.astimezone(UTC)
    micros = (elapsed.days * 86400 + elapsed.seconds) * 1000000 + elapsed.microseconds
    exact_hours = Fraction(micros, 3600000000)
    guaranteed_hours = max(exact_hours, Fraction(rule.minimum_hours))
    return day, exact_hours, guaranteed_hours


def cost_minimum_engagement(
    release: ConditionRelease,
    rule: MinimumEngagementRule,
    activity: Activity,
    local_timezone: str,
) -> MinimumEngagementResult:
    """Price one local-day engagement without assuming interaction with premiums.

    The caller confirms eligibility and the components included in the minimum.
    Additional guaranteed hours are priced at the activity's local-day rates;
    there is no inferred timing, overtime, premium stacking or rounding.
    """
    release = ConditionRelease.model_validate(release.model_dump())
    rule = MinimumEngagementRule.model_validate(rule.model_dump())
    activity = Activity.model_validate(activity.model_dump())
    day, exact_hours, guaranteed_hours = _engagement_hours(
        release,
        rule,
        activity,
        local_timezone,
    )
    rates = exact_hourly_components(release, day)
    if not set(rule.included_components).issubset(rates):
        msg = "Minimum engagement references an unknown component"
        raise ValueError(msg)
    result = cost_condition_activity(release, activity, local_timezone)
    extra_hours = guaranteed_hours - exact_hours
    increment = extra_hours * sum(
        (rates[name] for name in rule.included_components),
        Fraction(0),
    )
    exact_total = (
        Fraction(
            result.exact_total_numerator,
            result.exact_total_denominator,
        )
        + increment
    )
    return MinimumEngagementResult(
        release_id=release.release_id,
        activity_id=activity.activity_id,
        starts_at=activity.starts_at,
        ends_at=activity.ends_at,
        worked_hours=fraction_to_decimal(exact_hours),
        paid_minimum_hours=fraction_to_decimal(guaranteed_hours),
        worked_cost=result.total,
        minimum_increment=fraction_to_decimal(increment),
        total=fraction_to_decimal(exact_total),
        exact_total_numerator=exact_total.numerator,
        exact_total_denominator=exact_total.denominator,
        included_components=rule.included_components,
        condition_ids=result.segments[0].condition_ids,
        rule_id=rule.rule_id,
        source_id=rule.source_id,
        source_sha256=rule.source_sha256,
        citation=rule.citation,
    )


class HourlyMinimumRequest(QuoteModel):
    """One reviewed engagement at a directly quoted hourly rate."""

    mode: Literal["hourly_minimum"]
    timezone: str
    activity: Activity
    quote_id: str
    rule: MinimumEngagementRule
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    basis: str


def price_hourly_minimum(
    release: UnitQuoteRelease,
    request: HourlyMinimumRequest,
) -> UnitQuoteResult:
    """Price worked time and any guaranteed difference at the same hourly quote."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = HourlyMinimumRequest.model_validate(request.model_dump())
    day, worked, payable = _engagement_hours(
        release,
        request.rule,
        request.activity,
        request.timezone,
    )
    quantities = [
        QuoteQuantity(
            quantity_id="worked",
            quote_id=request.quote_id,
            unit="hour",
            quantity=worked,
            valued_on=day,
            quantity_kind=request.quantity_kind,
            basis=request.basis,
        ),
    ]
    if payable > worked:
        quantities.append(
            QuoteQuantity(
                quantity_id="minimum_increment",
                quote_id=request.quote_id,
                unit="hour",
                quantity=payable - worked,
                valued_on=day,
                quantity_kind="analyst_assumption",
                basis=request.rule.citation,
            ),
        )
    result = price_units(release, tuple(quantities))
    if request.rule.included_components != (result.rows[0].quote.component,):
        msg = "The minimum must cover only the selected hourly component"
        raise ValueError(msg)
    return result
