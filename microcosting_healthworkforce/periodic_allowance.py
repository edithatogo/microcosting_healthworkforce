# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit periodic allocation of an accepted annual allowance."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Annotated, Self
lazy from datetime import date
lazy from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import Condition, ConditionRelease


class AllowancePortion(BaseModel):
    """Caller-classified hours and independent accrual and payment factors."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    label: str = Field(min_length=1)
    hours: Decimal = Field(ge=0, allow_inf_nan=False)
    accrual_factor: Decimal = Field(ge=0, le=1, allow_inf_nan=False)
    payment_factor: Decimal = Field(ge=0, le=1, allow_inf_nan=False)

    @model_validator(mode="after")
    def nonblank_label(self) -> Self:
        """Require explicit classification without prescribing its meaning."""
        if not self.label.strip():
            msg = "Allowance portion requires a label"
            raise ValueError(msg)
        return self


class AllowancePeriod(BaseModel):
    """Caller-supplied half-open payroll period and full-time assumptions."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    starts_on: date
    ends_on: date
    full_time_hours: Decimal = Field(gt=0, allow_inf_nan=False)
    periods_per_year: (
        Annotated[Decimal, Field(gt=0, allow_inf_nan=False)]
        | Annotated[Fraction, Field(gt=0)]
    )
    portions: tuple[AllowancePortion, ...] = Field(min_length=1)
    resource_id: str | None = None
    allocation_id: str | None = None

    @model_validator(mode="after")
    def valid_period(self) -> Self:
        """Reject invalid periods and excessive allocations."""
        binding = (self.resource_id, self.allocation_id)
        if binding != (None, None) and any(
            identity is None or not identity.strip() for identity in binding
        ):
            msg = "Allowance binding requires resource and allocation identities"
            raise ValueError(msg)
        if self.ends_on <= self.starts_on:
            msg = "Allowance period must be nonempty"
            raise ValueError(msg)
        if len({part.label for part in self.portions}) != len(self.portions):
            msg = "Allowance portion labels must be unique"
            raise ValueError(msg)
        if sum(
            (Fraction(part.hours) for part in self.portions),
            Fraction(0),
        ) > Fraction(self.full_time_hours):
            msg = "Allowance hours exceed specified full-time hours"
            raise ValueError(msg)
        return self

    def revalidated(self) -> AllowancePeriod:
        """Check nested portions while preserving the original exact divisor."""
        # Pydantic serializes Fraction fields to strings even in Python mode.
        data = self.model_dump(exclude={"periods_per_year"})
        data["periods_per_year"] = self.periods_per_year
        return AllowancePeriod.model_validate(data)


@dataclass(frozen=True)
class AllowancePortionCost:
    """Exact accrual and payment for an explicitly classified portion."""

    portion: AllowancePortion
    accrued: Fraction
    payable: Fraction


@dataclass(frozen=True)
class PeriodicAllowanceCost:
    """Separate exact accrual and payment; no implicit ledger combination."""

    release_id: str
    release_sha256: str
    condition: Condition
    period: AllowancePeriod
    portions: tuple[AllowancePortionCost, ...]
    accrued: Fraction
    payable: Fraction
    scope: tuple[str, str, str] | None = None


def cost_periodic_allowance(
    release: ConditionRelease,
    component: str,
    period: AllowancePeriod,
) -> PeriodicAllowanceCost:
    """Allocate a full-time annual amount using caller-reviewed period inputs.

    No award selection, eligibility, payroll calendar, rounding or leave policy
    is inferred. A change within the period requires explicit splitting. This
    result must not be added to an hourly ledger already containing the same
    fixed annual condition.
    """
    release = ConditionRelease.model_validate(release.model_dump())
    period = period.revalidated()
    if any(
        component in condition.included_components
        and condition.effective_from < period.ends_on
        and period.starts_on < condition.effective_to
        for condition in release.conditions
    ):
        msg = "Periodic allowance duplicates a salary inclusion"
        raise ValueError(msg)
    candidates = [
        c
        for c in release.conditions
        if c.kind == "fixed_annual"
        and c.component == component
        and c.effective_from <= period.starts_on
        and period.ends_on <= c.effective_to
    ]
    if len(candidates) != 1:
        msg = "Exactly one accepted annual allowance must cover the whole period"
        raise ValueError(msg)
    selected = candidates[0]
    unit = (
        Fraction(selected.value)
        / Fraction(period.periods_per_year)
        / Fraction(period.full_time_hours)
    )
    rows = tuple(
        AllowancePortionCost(
            portion=part,
            accrued=unit * Fraction(part.hours) * Fraction(part.accrual_factor),
            payable=unit * Fraction(part.hours) * Fraction(part.payment_factor),
        )
        for part in period.portions
    )
    return PeriodicAllowanceCost(
        release.release_id,
        release_sha256(release),
        selected,
        period,
        rows,
        sum((row.accrued for row in rows), Fraction(0)),
        sum((row.payable for row in rows), Fraction(0)),
        (release.jurisdiction, release.employer, release.classification),
    )


@dataclass(frozen=True)
class PeriodicAllowanceSchedule:
    """A complete payroll-period allocation with every priced segment retained."""

    period: AllowancePeriod
    segments: tuple[PeriodicAllowanceCost, ...]
    accrued: Fraction
    payable: Fraction


def _classified_hours(
    periods: tuple[AllowancePeriod, ...],
) -> dict[tuple[str, Decimal, Decimal], Fraction]:
    """Aggregate hours without losing classification or independent factors."""
    totals: dict[tuple[str, Decimal, Decimal], Fraction] = {}
    for period in periods:
        for part in period.portions:
            key = (part.label, part.accrual_factor, part.payment_factor)
            totals[key] = totals.get(key, Fraction(0)) + Fraction(part.hours)
    return totals


def cost_periodic_allowance_schedule(
    release: ConditionRelease,
    component: str,
    period: AllowancePeriod,
    segments: tuple[AllowancePeriod, ...],
) -> PeriodicAllowanceSchedule:
    """Price explicit contiguous splits while conserving the parent allocation."""
    return cost_periodic_allowance_across_releases(
        component,
        period,
        tuple((release, segment) for segment in segments),
    )


def cost_periodic_allowance_across_releases(
    component: str,
    period: AllowancePeriod,
    allocations: tuple[tuple[ConditionRelease, AllowancePeriod], ...],
) -> PeriodicAllowanceSchedule:
    """Price each reviewed segment with its own source release."""
    return cost_periodic_allowance_allocations(
        period,
        tuple((release, component, segment) for release, segment in allocations),
    )


def cost_periodic_allowance_allocations(
    period: AllowancePeriod,
    allocations: tuple[tuple[ConditionRelease, str, AllowancePeriod], ...],
) -> PeriodicAllowanceSchedule:
    """Price reviewed component changes while conserving the parent allocation."""
    period = period.revalidated()
    segments = tuple(segment.revalidated() for _, _, segment in allocations)
    if not segments:
        msg = "Allowance schedule requires at least one segment"
        raise ValueError(msg)
    expected_start = period.starts_on
    for segment in segments:
        if (segment.resource_id, segment.allocation_id) != (
            period.resource_id,
            period.allocation_id,
        ):
            msg = "Allowance segments must retain the parent assignment"
            raise ValueError(msg)
        if segment.starts_on != expected_start or segment.ends_on > period.ends_on:
            msg = "Allowance segments must cover the parent period contiguously"
            raise ValueError(msg)
        if (
            segment.full_time_hours != period.full_time_hours
            or segment.periods_per_year != period.periods_per_year
        ):
            msg = "Allowance segments must retain the parent denominators"
            raise ValueError(msg)
        expected_start = segment.ends_on
    if expected_start != period.ends_on:
        msg = "Allowance segments must cover the parent period contiguously"
        raise ValueError(msg)
    if _classified_hours(segments) != _classified_hours((period,)):
        msg = "Allowance segments must conserve classified hours and factors"
        raise ValueError(msg)
    costs = tuple(
        cost_periodic_allowance(release, component, segment)
        for (release, component, _), segment in zip(allocations, segments, strict=True)
    )
    return PeriodicAllowanceSchedule(
        period,
        costs,
        sum((cost.accrued for cost in costs), Fraction(0)),
        sum((cost.payable for cost in costs), Fraction(0)),
    )
