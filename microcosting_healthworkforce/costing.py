# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit, evidence-scoped flat-hourly snapshot and activity costing.

This method applies supplied rates; it does not interpret industrial instruments.
Dates and source review assertions are supplied by the release author.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Literal, Self
from zoneinfo import ZoneInfo
lazy from collections.abc import Iterable

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    field_validator,
    model_validator,
)

from microcosting_healthworkforce.numeric import fraction_to_decimal
lazy from microcosting_healthworkforce.source_registry import SourceRegistry


class FrozenModel(BaseModel):
    """Reject undeclared data and implicit type conversions."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class RatePeriod(FrozenModel):
    """A precomputed hourly rate, effective in a half-open time interval."""

    rate_id: str = Field(min_length=1)
    resource_id: str = Field(min_length=1)
    jurisdiction: str = Field(min_length=1)
    employer: str = Field(min_length=1)
    classification: str = Field(min_length=1)
    starts_at: datetime
    ends_at: datetime | None = None
    local_timezone: str
    components: dict[str, Decimal]
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    reviewed: bool

    @field_validator("starts_at", "ends_at")
    @classmethod
    def aware(cls, value: datetime | None) -> datetime | None:
        """Normalize instants before comparisons, including DST transitions."""
        if value is not None and value.utcoffset() is None:
            msg = "Rate times must be timezone-aware"
            raise ValueError(msg)
        return value.astimezone(UTC) if value is not None else None

    @model_validator(mode="after")
    def valid_rate(self) -> Self:
        """Reject unreviewed, negative, ambiguous or empty rates."""
        ZoneInfo(self.local_timezone)
        if not self.reviewed or not self.citation.strip():
            msg = "Rate requires explicit review and citation"
            raise ValueError(msg)
        if self.ends_at is not None and self.ends_at <= self.starts_at:
            msg = "Rate interval must be nonempty"
            raise ValueError(msg)
        if not self.components or any(
            not k.strip() or not v.is_finite() or v < 0
            for k, v in self.components.items()
        ):
            msg = "Rate components must be finite nonnegative amounts"
            raise ValueError(msg)
        return self


class CostRelease(FrozenModel):
    """An explicitly versioned rate set and its declared source evidence."""

    release_id: str = Field(min_length=1)
    method_id: Literal["flat_hourly_v1"]
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    sources: SourceRegistry
    rates: tuple[RatePeriod, ...]
    required_capabilities: tuple[str, ...] = ()

    @model_validator(mode="after")
    def validate_rates(self) -> Self:
        """Reject overlapping rates, conflicting resource scopes and source hashes."""
        if self.required_capabilities:
            msg = f"Unsupported costing capabilities: {self.required_capabilities}"
            raise ValueError(msg)
        ids: set[str] = set()
        scopes: dict[str, tuple[str, str, str]] = {}
        for rate in self.rates:
            if rate.rate_id in ids:
                msg = "Duplicate rate identity"
                raise ValueError(msg)
            ids.add(rate.rate_id)
            scope = (rate.jurisdiction, rate.employer, rate.classification)
            if rate.resource_id in scopes and scopes[rate.resource_id] != scope:
                msg = "Resource identity has conflicting scopes"
                raise ValueError(msg)
            scopes[rate.resource_id] = scope
            source = self.sources.require_applicable(
                rate.source_id,
                rate.starts_at.astimezone(ZoneInfo(rate.local_timezone)).date(),
                *scope,
            )
            if source.sha256 != rate.source_sha256:
                msg = "Rate source hash does not match its source edition"
                raise ValueError(msg)
        for i, left in enumerate(self.rates):
            for right in self.rates[i + 1 :]:
                if left.resource_id == right.resource_id and (
                    (left.ends_at is None or right.starts_at < left.ends_at)
                    and (right.ends_at is None or left.starts_at < right.ends_at)
                ):
                    msg = "Overlapping rates for a resource"
                    raise ValueError(msg)
        return self


class ResourceUse(FrozenModel):
    """An explicit quantity of resource hours at a snapshot instant."""

    resource_id: str = Field(min_length=1)
    hours: Decimal = Field(ge=0, allow_inf_nan=False)


class Activity(FrozenModel):
    """An activity with elapsed-time resource quantity; no implicit roster rules."""

    activity_id: str = Field(min_length=1)
    resource_id: str = Field(min_length=1)
    starts_at: datetime
    ends_at: datetime
    resources: Decimal = Field(ge=0, allow_inf_nan=False)
    allocation_id: str | None = None

    @model_validator(mode="after")
    def valid_interval(self) -> Self:
        """Require an unambiguous, nonempty interval."""
        if self.starts_at.utcoffset() is None or self.ends_at.utcoffset() is None:
            msg = "Activity times must be timezone-aware"
            raise ValueError(msg)
        if self.ends_at.astimezone(UTC) <= self.starts_at.astimezone(UTC):
            msg = "Activity interval must be nonempty"
            raise ValueError(msg)
        if self.allocation_id is not None:
            if not self.allocation_id.strip():
                msg = "Allocation identity cannot be blank"
                raise ValueError(msg)
            if self.resources > 1:
                msg = "An individual allocation permits at most one resource"
                raise ValueError(msg)
        return self


class CostRow(FrozenModel):
    """An auditable cost segment linked to the declared source and rate."""

    activity_id: str
    resource_id: str
    allocation_id: str | None = None
    rate_id: str
    starts_at: datetime
    ends_at: datetime | None
    hours: Decimal
    exact_hours_numerator: int = Field(ge=0)
    exact_hours_denominator: int = Field(gt=0)
    components: dict[str, Decimal]
    source_id: str
    source_sha256: str
    citation: str


class CostResult(FrozenModel):
    """Cost breakdown with method, release and source lineage."""

    release_id: str
    method_id: str
    currency: str
    total: Decimal
    exact_total_numerator: int
    exact_total_denominator: int = Field(gt=0)
    components: dict[str, Decimal]
    rows: tuple[CostRow, ...]


def _utc_instant(at: object) -> datetime:
    """Require a real, timezone-aware instant even when no rate is selected."""
    if not isinstance(at, datetime) or at.utcoffset() is None:
        msg = "Costing time must be timezone-aware"
        raise ValueError(msg)
    return at.astimezone(UTC)


def _rate(release: CostRelease, resource: str, at: datetime) -> RatePeriod:
    instant = _utc_instant(at)
    for rate in release.rates:
        if (
            rate.resource_id == resource
            and rate.starts_at <= instant
            and (rate.ends_at is None or instant < rate.ends_at)
        ):
            release.sources.require_applicable(
                rate.source_id,
                instant.astimezone(ZoneInfo(rate.local_timezone)).date(),
                rate.jurisdiction,
                rate.employer,
                rate.classification,
            )
            return rate
    msg = f"No rate coverage for resource {resource} at {instant.isoformat()}"
    raise ValueError(msg)


@dataclass(frozen=True)
class CostSegment:
    """An exact exposure prepared against one reviewed rate period."""

    rate: RatePeriod
    activity: tuple[str, str | None]
    start: datetime
    end: datetime | None
    hours: Fraction

    def row(self, amounts: dict[str, Fraction]) -> CostRow:
        """Build a provider row from already-valued components."""
        return CostRow(
            activity_id=self.activity[0],
            resource_id=self.rate.resource_id,
            allocation_id=self.activity[1],
            rate_id=self.rate.rate_id,
            starts_at=self.start,
            ends_at=self.end,
            hours=fraction_to_decimal(self.hours),
            exact_hours_numerator=self.hours.numerator,
            exact_hours_denominator=self.hours.denominator,
            components={
                key: fraction_to_decimal(value) for key, value in amounts.items()
            },
            source_id=self.rate.source_id,
            source_sha256=self.rate.source_sha256,
            citation=self.rate.citation,
        )


def _result(
    release: CostRelease,
    segments: list[CostSegment],
    values: Iterable[dict[str, Fraction]] | None = None,
) -> CostResult:
    if values is None:
        values = (
            {
                key: Fraction(rate) * segment.hours
                for key, rate in segment.rate.components.items()
            }
            for segment in segments
        )
    rows: list[CostRow] = []
    component_totals: dict[str, Fraction] = {}
    for segment, amounts in zip(segments, values, strict=True):
        rows.append(segment.row(amounts))
        for key, amount in amounts.items():
            component_totals[key] = component_totals.get(key, Fraction(0)) + amount
    exact = sum(component_totals.values(), Fraction(0))
    return CostResult(
        release_id=release.release_id,
        method_id=release.method_id,
        currency=release.currency,
        total=fraction_to_decimal(exact),
        exact_total_numerator=exact.numerator,
        exact_total_denominator=exact.denominator,
        components={
            key: fraction_to_decimal(value) for key, value in component_totals.items()
        },
        rows=tuple(rows),
    )


def _validated(release: CostRelease) -> CostRelease:
    return CostRelease.model_validate(release.model_dump())


def cost_static(
    release: CostRelease,
    at: datetime,
    resources: tuple[ResourceUse, ...],
) -> CostResult:
    """Cost explicit resource hours at one effective instant."""
    release = _validated(release)
    _utc_instant(at)
    resources = tuple(ResourceUse.model_validate(r.model_dump()) for r in resources)
    if len({r.resource_id for r in resources}) != len(resources):
        msg = "Duplicate static resource identity"
        raise ValueError(msg)
    segments = [
        CostSegment(
            _rate(release, resource.resource_id, at),
            ("snapshot", None),
            at,
            None,
            Fraction(resource.hours),
        )
        for resource in resources
    ]
    return _result(release, segments)


def cost_dynamic(release: CostRelease, activities: tuple[Activity, ...]) -> CostResult:
    """Cost elapsed activities, rejecting overlaps for explicit allocation IDs.

    A resource ID is a shared rate category. A supplied allocation ID identifies
    one worker and must cover all their activities for overlap detection to be
    complete. Without it, parallel resource quantities remain caller-supplied.
    """
    release = _validated(release)
    activities = tuple(Activity.model_validate(a.model_dump()) for a in activities)
    if len({a.activity_id for a in activities}) != len(activities):
        msg = "Duplicate activity identity"
        raise ValueError(msg)
    allocations: dict[str, datetime] = {}
    for activity in sorted(activities, key=lambda a: a.starts_at.astimezone(UTC)):
        if activity.allocation_id is None:
            continue
        start = activity.starts_at.astimezone(UTC)
        if (
            activity.allocation_id in allocations
            and start < allocations[activity.allocation_id]
        ):
            msg = "Activities overlap for an explicit allocation identity"
            raise ValueError(msg)
        allocations[activity.allocation_id] = activity.ends_at.astimezone(UTC)
    segments: list[CostSegment] = []
    for activity in activities:
        cursor = activity.starts_at.astimezone(UTC)
        end = activity.ends_at.astimezone(UTC)
        while cursor < end:
            rate = _rate(release, activity.resource_id, cursor)
            stop = min(end, rate.ends_at) if rate.ends_at is not None else end
            _rate(release, activity.resource_id, stop - timedelta(microseconds=1))
            hours = Fraction(_duration_micros(stop - cursor), 3600000000) * Fraction(
                activity.resources,
            )
            segments.append(
                CostSegment(
                    rate,
                    (activity.activity_id, activity.allocation_id),
                    cursor,
                    stop,
                    hours,
                ),
            )
            cursor = stop
    return _result(release, segments)


class DatedResourceUse(FrozenModel):
    """An explicit resource-hour quantity with a selected temporal distribution."""

    quantity_id: str = Field(min_length=1)
    resource_id: str = Field(min_length=1)
    starts_at: datetime
    ends_at: datetime
    hours: Decimal = Field(ge=0, allow_inf_nan=False)
    unit: Literal["resource_hours"]
    distribution: Literal["uniform_elapsed_v1"]
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    quantity_basis: str = Field(min_length=1)
    allocation_id: str | None = None
    covers_absence_id: str | None = None

    @model_validator(mode="after")
    def valid_quantity(self) -> Self:
        """Reject missing units/conventions and impossible individual allocations."""
        if self.starts_at.utcoffset() is None or self.ends_at.utcoffset() is None:
            msg = "Quantity times must be timezone-aware"
            raise ValueError(msg)
        duration = self.ends_at.astimezone(UTC) - self.starts_at.astimezone(UTC)
        if duration <= timedelta(0) or any(
            not name.strip()
            for name in (self.quantity_id, self.resource_id, self.quantity_basis)
        ):
            msg = "Quantity requires a positive interval and nonblank identities"
            raise ValueError(msg)
        if self.allocation_id is not None and (
            not self.allocation_id.strip()
            or Fraction(self.hours) > Fraction(_duration_micros(duration), 3600000000)
        ):
            msg = (
                "An individual quantity needs a nonblank allocation and feasible hours"
            )
            raise ValueError(msg)
        if self.covers_absence_id is not None and not self.covers_absence_id.strip():
            msg = "Covered absence identity must be nonblank"
            raise ValueError(msg)
        return self


class DatedQuantityCost(FrozenModel):
    """Retain assumed quantities separately from their exact hourly price ledger."""

    quantity_method_id: Literal["uniform_elapsed_quantity_v1"]
    quantities: tuple[DatedResourceUse, ...]
    ledger: CostResult
    absence_hour_limits: dict[str, Decimal] | None = None
    remaining_absence_hours: dict[str, Fraction] | None = None


def _duration_micros(duration: timedelta) -> int:
    return (duration.days * 86400 + duration.seconds) * 1000000 + duration.microseconds


def _quantity_order(
    quantities: tuple[DatedResourceUse, ...],
) -> tuple[DatedResourceUse, ...]:
    ordered = tuple(
        sorted(quantities, key=lambda q: (q.starts_at.astimezone(UTC), q.quantity_id)),
    )
    if len({q.quantity_id for q in ordered}) != len(ordered):
        msg = "Duplicate dated quantity identity"
        raise ValueError(msg)
    allocations: dict[str, datetime] = {}
    for quantity in ordered:
        if quantity.allocation_id is None:
            continue
        if (
            quantity.allocation_id in allocations
            and quantity.starts_at.astimezone(
                UTC,
            )
            < allocations[quantity.allocation_id]
        ):
            msg = "Dated quantities overlap for an explicit allocation identity"
            raise ValueError(msg)
        allocations[quantity.allocation_id] = quantity.ends_at.astimezone(UTC)
    return ordered


def cost_dated_quantities(
    release: CostRelease,
    quantities: tuple[DatedResourceUse, ...],
    *,
    absence_hour_limits: dict[str, Decimal] | None = None,
) -> DatedQuantityCost:
    """Price declared resource hours spread uniformly over selected elapsed intervals.

    Each interval's total quantity is independent of its clock duration. Split
    amounts use exact elapsed fractions at rate boundaries. The caller explicitly
    selects this distribution; no roster, leave use or payroll allocation is inferred.
    """
    prepared = prepare_dated_quantities(
        release,
        quantities,
        absence_hour_limits=absence_hour_limits,
    )
    return prepared.result()


@dataclass(frozen=True)
class DatedCostPreparation:
    """Validated inputs and timestamp segments for a dated ledger."""

    release: CostRelease
    quantities: tuple[DatedResourceUse, ...]
    segments: list[CostSegment]
    absence_hour_limits: dict[str, Decimal] | None
    remaining_absence_hours: dict[str, Fraction] | None

    def result(
        self,
        values: list[dict[str, Fraction]] | None = None,
    ) -> DatedQuantityCost:
        """Assemble the provider ledger from optional pre-valued segments."""
        return DatedQuantityCost(
            quantity_method_id="uniform_elapsed_quantity_v1",
            quantities=self.quantities,
            ledger=_result(self.release, self.segments, values),
            absence_hour_limits=self.absence_hour_limits,
            remaining_absence_hours=self.remaining_absence_hours,
        )


def prepare_dated_quantities(
    release: CostRelease,
    quantities: tuple[DatedResourceUse, ...],
    *,
    absence_hour_limits: dict[str, Decimal] | None,
) -> DatedCostPreparation:
    """Select all dated rate segments without pricing their components."""
    release = _validated(release)
    quantities = _quantity_order(
        tuple(DatedResourceUse.model_validate(q.model_dump()) for q in quantities),
    )
    remaining: dict[str, Fraction] | None = None
    if absence_hour_limits is not None:
        absence_hour_limits = TypeAdapter(dict[str, Decimal]).validate_python(
            absence_hour_limits,
            strict=True,
        )
        remaining = {}
        for identity, limit in absence_hour_limits.items():
            if not identity.strip() or not limit.is_finite() or limit < 0:
                msg = "Absence hour limits require nonblank identities and finite hours"
                raise ValueError(msg)
            remaining[identity] = Fraction(limit)
        for quantity in quantities:
            identity = quantity.covers_absence_id
            if identity is None:
                continue
            if identity not in remaining:
                msg = "Dated cover references an absence without an hour limit"
                raise ValueError(msg)
            remaining[identity] -= Fraction(quantity.hours)
            if remaining[identity] < 0:
                msg = "Dated cover exceeds the declared absence hour limit"
                raise ValueError(msg)
    segments: list[CostSegment] = []
    for quantity in quantities:
        cursor = quantity.starts_at.astimezone(UTC)
        end = quantity.ends_at.astimezone(UTC)
        duration = _duration_micros(end - cursor)
        while cursor < end:
            rate = _rate(release, quantity.resource_id, cursor)
            stop = min(end, rate.ends_at) if rate.ends_at is not None else end
            _rate(release, quantity.resource_id, stop - timedelta(microseconds=1))
            hours = Fraction(quantity.hours) * Fraction(
                _duration_micros(stop - cursor),
                duration,
            )
            segments.append(
                CostSegment(
                    rate,
                    (quantity.quantity_id, quantity.allocation_id),
                    cursor,
                    stop,
                    hours,
                ),
            )
            cursor = stop
    return DatedCostPreparation(
        release,
        quantities,
        segments,
        absence_hour_limits,
        remaining,
    )
