# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Versioned, explicitly reviewed conditions and limited hourly costing rules."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo
lazy from collections.abc import Iterator
lazy from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    field_validator,
    model_validator,
)

from microcosting_healthworkforce.numeric import fraction_to_decimal
lazy from microcosting_healthworkforce.costing import Activity
lazy from microcosting_healthworkforce.pay_period_effective import (
    RetrospectiveAuthority,
)
lazy from microcosting_healthworkforce.source_registry import SourceRegistry
lazy from microcosting_healthworkforce.unit_quotes import NonnegativeQuantity

ConditionKind = Literal["salary", "paid_hours", "fixed_annual", "salary_fraction"]
ConditionUnit = Literal["AUD/year", "hours/year", "fraction"]
_FRACTION_ADAPTER = TypeAdapter(Fraction)


class EmploymentBasis(BaseModel):
    """Declared work pattern and ordinary-hours fraction for one appointment."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    kind: Literal["full_time", "part_time", "casual"]
    fte: Fraction | None = Field(default=None, gt=0, le=1)

    @field_validator("fte", mode="before")
    @classmethod
    def restore_fraction(cls, value: object) -> object:
        """Restore the exact fraction string when revalidating a serialized release."""
        if isinstance(value, str):
            return _FRACTION_ADAPTER.validate_python(value, strict=False)
        return value

    @model_validator(mode="after")
    def consistent_fraction(self) -> Self:
        """Require the declared fraction to agree with the work pattern."""
        if self.kind == "full_time" and self.fte != 1:
            msg = "Full-time employment basis requires an FTE of one"
            raise ValueError(msg)
        if self.kind == "part_time" and (self.fte is None or self.fte == 1):
            msg = "Part-time employment basis requires an FTE below one"
            raise ValueError(msg)
        return self


class WorkbookConditionOrigin(BaseModel):
    """Reviewed applicability of a workbook cell proposed as a condition."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    workbook_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    sheet: str = Field(min_length=1)
    coordinate: str = Field(pattern=r"^[A-Z]{1,3}[1-9][0-9]*$")
    applicability: Literal["verified", "unresolved", "conflicting"]
    review_evidence: str = Field(min_length=1)


def _is_none(value: object) -> bool:
    """Omit newly optional evidence from existing serialized releases."""
    return value is None


OptionalEmploymentBasis = Annotated[
    EmploymentBasis | None,
    Field(exclude_if=_is_none),
]


def _is_empty(value: tuple[object, ...]) -> bool:
    """Keep absent source lists out of historical serialized releases."""
    return not value


class _ConditionEvidence(BaseModel):
    """An independently dated source supporting a condition."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    retrospective: RetrospectiveAuthority | None = Field(
        default=None,
        exclude_if=_is_none,
    )

    @model_validator(mode="after")
    def valid_citation(self) -> Self:
        """Require a specific, nonblank reference to the supporting authority."""
        if not self.source_id.strip() or not self.citation.strip():
            msg = "Evidence source and citation must not be blank"
            raise ValueError(msg)
        return self


class PayrollDivisorEvidence(_ConditionEvidence):
    """A separately reviewed source for an annual payroll salary divisor."""


class AnnualAllowanceExample(_ConditionEvidence):
    """One dated, exact part-time example stating an annual amount."""

    allowance_id: str = Field(pattern=r"\S")
    payment_basis: Literal["fortnightly"]
    trigger_on: date
    ordinary_hours: Decimal = Field(gt=0, allow_inf_nan=False)
    full_time_hours: Decimal = Field(gt=0, allow_inf_nan=False)
    part_time_annual_aud: Decimal = Field(gt=0, allow_inf_nan=False)

    def check_amount(self, amount: Decimal) -> None:
        """Check the published proportion without rounding or a payroll divisor."""
        if self.ordinary_hours >= self.full_time_hours or (
            Fraction(amount) * Fraction(self.ordinary_hours)
            != Fraction(self.part_time_annual_aud) * Fraction(self.full_time_hours)
        ):
            msg = "Amount does not match the annual example"
            raise ValueError(msg)


class PayrollSalaryDivisor(BaseModel):
    """Exact annual divisor with optional independent source citations.

    Existing releases without a separate source retain the enclosing salary
    condition's source and their original serialized representation.
    """

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    numerator: int = Field(gt=0)
    denominator: int = Field(gt=0)
    sources: tuple[PayrollDivisorEvidence, ...] = Field(
        default=(),
        exclude_if=_is_empty,
    )


class Condition(BaseModel):
    """A single versioned condition; acceptance is an explicit reviewer assertion."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    condition_id: str = Field(min_length=1)
    kind: ConditionKind
    component: str = Field(min_length=1)
    value: Decimal = Field(ge=0, allow_inf_nan=False)
    unit: ConditionUnit
    effective_from: date
    effective_to: date
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    status: Literal["candidate", "accepted", "rejected"]
    retrospective: RetrospectiveAuthority | None = None
    included_components: tuple[str, ...] = ()
    workbook_origin: WorkbookConditionOrigin | None = None
    payroll_salary_divisor: PayrollSalaryDivisor | None = None
    pay_period_reviewed_on: date | None = Field(default=None, exclude_if=_is_none)
    annual_example: AnnualAllowanceExample | None = Field(
        default=None,
        exclude_if=_is_none,
    )
    allowance_divisor: Literal["payroll_salary"] | None = Field(
        default=None,
        exclude_if=_is_none,
    )
    employment_basis: OptionalEmploymentBasis = None

    @model_validator(mode="after")
    def identifiable_condition(self) -> Self:
        """Require exact, nonblank keys for traceability and payment checks."""
        if any(
            not value or value != value.strip()
            for value in (
                self.condition_id,
                self.component,
                self.source_id,
            )
        ):
            msg = "Condition ID, component and source ID must be nonblank and unpadded"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def check_annual_example(self) -> Self:
        """Keep an illustration on its dated annual allowance."""
        if self.annual_example is not None:
            if (
                self.kind != "fixed_annual"
                or self.component != self.annual_example.allowance_id
                or self.effective_from < self.annual_example.trigger_on
            ):
                msg = "Expected a fixed annual allowance from the example date"
                raise ValueError(msg)
            self.annual_example.check_amount(self.value)
        return self

    @model_validator(mode="after")
    def valid_condition(self) -> Self:
        """Match rule kind to units and enforce bounded, nonempty periods."""
        units: dict[ConditionKind, ConditionUnit] = {
            "salary": "AUD/year",
            "paid_hours": "hours/year",
            "fixed_annual": "AUD/year",
            "salary_fraction": "fraction",
        }
        if self.payroll_salary_divisor is not None and self.kind != "salary":
            msg = "Payroll divisor requires a salary condition"
            raise ValueError(msg)
        if self.allowance_divisor is not None and self.kind != "fixed_annual":
            msg = "An allowance divisor requires a fixed annual condition"
            raise ValueError(msg)
        if self.unit != units[self.kind]:
            msg = "Condition unit does not match its rule kind"
            raise ValueError(msg)
        if self.effective_to <= self.effective_from:
            msg = "Condition period must be nonempty"
            raise ValueError(msg)
        if not self.citation.strip():
            msg = "Condition citation is required"
            raise ValueError(msg)
        if self.kind == "paid_hours" and self.value == 0:
            msg = "Paid hours must be positive"
            raise ValueError(msg)
        if (
            (self.included_components and self.kind != "salary")
            or any(
                not name or name != name.strip() or name == self.component
                for name in self.included_components
            )
            or len(set(self.included_components)) != len(self.included_components)
        ):
            msg = "Included components require distinct named salary inclusions"
            raise ValueError(msg)
        return self


class ConditionRelease(BaseModel):
    """A frozen scoped release of reviewed conditions and source declarations."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    release_id: str = Field(min_length=1)
    method_id: Literal["annual_salary_components_v1"] = "annual_salary_components_v1"
    jurisdiction: str = Field(min_length=1)
    employer: str = Field(min_length=1)
    classification: str = Field(min_length=1)
    as_known_at: date | None = None
    sources: SourceRegistry
    conditions: tuple[Condition, ...]
    employment_basis: OptionalEmploymentBasis = None

    @model_validator(mode="after")
    def identifiable_release(self) -> Self:
        """Require a stable release identity for pricing and replay."""
        if not self.release_id or self.release_id != self.release_id.strip():
            msg = "Release ID must be nonblank and unpadded"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def validate_release(self) -> Self:
        """Reject unaccepted, conflicting or inadequately scoped source assertions."""
        ids: set[str] = set()
        for item in self.conditions:
            if item.condition_id in ids:
                msg = "Duplicate condition identity"
                raise ValueError(msg)
            ids.add(item.condition_id)
            if item.status != "accepted":
                msg = "Costing releases require accepted conditions"
                raise ValueError(msg)
            origin = item.workbook_origin
            if origin is not None and (
                origin.applicability != "verified" or not origin.review_evidence.strip()
            ):
                msg = "Workbook conditions require verified cell applicability"
                raise ValueError(msg)
            self._validate_condition_evidence(item)
        self.require_publications_by(self.as_known_at)
        self.require_retrievals_by(self.as_known_at)
        for index, left in enumerate(self.conditions):
            for right in self.conditions[index + 1 :]:
                overlap = (
                    left.effective_from < right.effective_to
                    and right.effective_from < left.effective_to
                )
                if overlap and left.component == right.component:
                    msg = "Overlapping condition component periods"
                    raise ValueError(msg)
                if overlap and (
                    left.component in right.included_components
                    or right.component in left.included_components
                ):
                    msg = "Separate condition duplicates a salary inclusion"
                    raise ValueError(msg)
                if (
                    overlap
                    and left.kind == right.kind
                    and left.kind
                    in (
                        "salary",
                        "paid_hours",
                    )
                ):
                    conflict = (
                        "Overlapping condition periods"
                        if set(left.included_components).isdisjoint(
                            right.included_components,
                        )
                        else "Overlapping salaries duplicate an included component"
                    )
                    msg = f"{conflict} for {left.condition_id} and {right.condition_id}"
                    raise ValueError(msg)
        return self

    def require_publications_by(self, knowledge_date: date | None) -> None:
        """Check used source publication and approval at the knowledge cutoff."""
        used = self._used_source_ids()
        for source in self.sources.records:
            if source.source_id in used:
                source.require_published_by(knowledge_date)

    def require_retrievals_by(self, knowledge_date: date | None) -> None:
        """Reject used source captures after an explicit knowledge cutoff."""
        used = self._used_source_ids()
        for source in self.sources.records:
            if source.source_id in used:
                source.require_retrieved_by(knowledge_date)

    def _used_source_ids(self) -> set[str]:
        """Include independent divisor and allowance sources in knowledge checks."""
        used = {item.source_id for item in self.conditions}
        for item in self.conditions:
            if item.annual_example is not None:
                used.add(item.annual_example.source_id)
            divisor = item.payroll_salary_divisor
            if divisor is not None:
                used.update(source.source_id for source in divisor.sources)
        return used

    def _validate_condition_evidence(self, item: Condition) -> None:
        """Validate the condition's declared scope and each cited source."""
        if (
            item.employment_basis is not None
            and item.employment_basis != self.employment_basis
        ):
            msg = "Condition employment basis does not match the release"
            raise ValueError(msg)
        if item.pay_period_reviewed_on is not None and (
            self.as_known_at is None or self.as_known_at < item.pay_period_reviewed_on
        ):
            msg = "Release knowledge must include the pay-period review"
            raise ValueError(msg)
        self._validate_reference(item, item)
        if item.annual_example is not None:
            self._validate_reference(item, item.annual_example)
        divisor = item.payroll_salary_divisor
        if divisor is not None:
            divisor = PayrollSalaryDivisor.model_validate(divisor.model_dump())
            for evidence in divisor.sources:
                self._validate_reference(item, evidence)

    def _validate_reference(
        self,
        item: Condition,
        reference: Condition | _ConditionEvidence,
    ) -> None:
        """Check one source across its own entitlement and knowledge dates."""
        effective_from = item.effective_from
        effective_to = item.effective_to
        authority = reference.retrospective
        dates = (effective_from, effective_to - timedelta(days=1))
        if authority is not None:
            if self.as_known_at is None or authority.as_known_at != self.as_known_at:
                msg = "Retrospective conditions require the release knowledge date"
                raise ValueError(msg)
            if effective_from < authority.known_from and (
                effective_from < authority.entitlement_from
                or min(effective_to, authority.known_from) > authority.entitlement_to
            ):
                msg = "Date outside reviewed retrospective entitlement interval"
                raise ValueError(msg)
            dates += (authority.known_from,)
        for when in dates:
            if authority is not None and when < authority.known_from:
                if not authority.entitlement_from <= when < authority.entitlement_to:
                    msg = "Date outside reviewed retrospective entitlement interval"
                    raise ValueError(msg)
                continue
            source = self.sources.require_applicable(
                reference.source_id,
                when,
                self.jurisdiction,
                self.employer,
                self.classification,
            ).require_published_by(
                authority.known_from if authority is not None else self.as_known_at,
            )
            if source.sha256 != reference.source_sha256:
                label = "Condition"
                if isinstance(reference, PayrollDivisorEvidence):
                    label = "Payroll divisor"
                elif isinstance(reference, AnnualAllowanceExample):
                    label = "Allowance example"
                msg = f"{label} source hash mismatch"
                raise ValueError(msg)


def hourly_components(release: ConditionRelease, when: date) -> dict[str, Decimal]:
    """Apply salary-only fractions and explicit annual amounts per paid hour.

    No other component is included in the fraction base, and this rule does not
    determine whether a condition applies to a particular worker or shift.
    """
    return {
        name: fraction_to_decimal(value)
        for name, value in exact_hourly_components(release, when).items()
    }


class ConditionCostSegment(BaseModel):
    """One local-day activity segment with all input condition identities."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    starts_at: datetime
    ends_at: datetime
    hours: Decimal
    condition_ids: tuple[str, ...]
    components: dict[str, Decimal]


class ConditionCostResult(BaseModel):
    """A dated condition-cost result; source citations remain in its release."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    release_id: str
    method_id: str
    activity_id: str
    resource_id: str
    timezone: str
    total: Decimal
    exact_total_numerator: int
    exact_total_denominator: int = Field(gt=0)
    segments: tuple[ConditionCostSegment, ...]
    employment_basis: OptionalEmploymentBasis = None


def exact_hourly_components(
    release: ConditionRelease,
    when: date,
    *,
    use_payroll_basis: bool = True,
) -> dict[str, Fraction]:
    """Keep annual condition ratios exact until the caller chooses rounding."""
    release = ConditionRelease.model_validate(release.model_dump())
    return _condition_rates_at(release, when, use_payroll_basis=use_payroll_basis)[1]


def _condition_rates_at(
    release: ConditionRelease,
    when: date,
    *,
    use_payroll_basis: bool = True,
) -> tuple[tuple[Condition, ...], dict[str, Fraction]]:
    current = tuple(
        c for c in release.conditions if c.effective_from <= when < c.effective_to
    )
    salaries = [c for c in current if c.kind == "salary"]
    hours = [c for c in current if c.kind == "paid_hours"]
    if len(salaries) != 1 or len(hours) != 1:
        msg = "Exactly one salary and paid-hours condition must cover the date"
        raise ValueError(msg)
    salary = Fraction(salaries[0].value)
    annual_hours = Fraction(hours[0].value)
    divisor = salaries[0].payroll_salary_divisor
    salary_hours = (
        Fraction(divisor.numerator, divisor.denominator)
        if use_payroll_basis and divisor is not None
        else annual_hours
    )
    components = {salaries[0].component: salary / salary_hours}
    for item in current:
        if item.kind == "fixed_annual":
            basis = annual_hours
            if use_payroll_basis and item.allowance_divisor == "payroll_salary":
                if divisor is None:
                    msg = "The fixed annual allowance requires a payroll salary divisor"
                    raise ValueError(msg)
                basis = salary_hours
            components[item.component] = Fraction(item.value) / basis
        elif item.kind == "salary_fraction":
            components[item.component] = salary * Fraction(item.value) / salary_hours
    return current, components


def price_validated_condition_hours(
    release: ConditionRelease,
    when: date,
    hours: Fraction,
) -> tuple[tuple[Condition, ...], dict[str, Fraction]]:
    """Price supplied hours in a validated release before Decimal projection."""
    conditions, rates = _condition_rates_at(release, when)
    return conditions, {name: rate * hours for name, rate in rates.items()}


class SnapshotQuantity(BaseModel):
    """Explicit nonnegative resource hours for a dated static calculation."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    hours: NonnegativeQuantity


class ConditionSnapshotResult(BaseModel):
    """Static component ledger and the accepted inputs used to calculate it."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    release_id: str
    method_id: str
    jurisdiction: str
    employer: str
    classification: str
    currency: Literal["AUD"] = "AUD"
    as_of: date
    hours: NonnegativeQuantity
    components: dict[str, Decimal]
    total: Decimal
    exact_total_numerator: int
    exact_total_denominator: int = Field(gt=0)
    conditions: tuple[Condition, ...]
    employment_basis: OptionalEmploymentBasis = None


def cost_condition_snapshot(
    release: ConditionRelease,
    when: date,
    hours: Decimal | Fraction,
) -> ConditionSnapshotResult:
    """Price supplied paid hours at one date, without inferring eligibility.

    This is a nominal-hour scenario: it does not add leave, overtime or cover.
    Source and reviewer assertions in the release must be independently qualified.
    """
    release = ConditionRelease.model_validate(release.model_dump())
    quantity = SnapshotQuantity(hours=hours)
    conditions, exact_components = price_validated_condition_hours(
        release,
        when,
        Fraction(quantity.hours),
    )
    components = {
        name: fraction_to_decimal(amount) for name, amount in exact_components.items()
    }
    exact = sum(exact_components.values(), Fraction(0))
    return ConditionSnapshotResult(
        release_id=release.release_id,
        method_id=release.method_id,
        jurisdiction=release.jurisdiction,
        employer=release.employer,
        classification=release.classification,
        as_of=when,
        hours=quantity.hours,
        components=components,
        total=fraction_to_decimal(exact),
        exact_total_numerator=exact.numerator,
        exact_total_denominator=exact.denominator,
        conditions=conditions,
        employment_basis=release.employment_basis,
    )


@dataclass(frozen=True)
class _PricedConditionSegment:
    starts_at: datetime
    ends_at: datetime
    hours: Fraction
    condition_ids: tuple[str, ...]
    components: dict[str, Fraction]


def iter_validated_condition_segments(
    release: ConditionRelease,
    activity: Activity,
    zone: ZoneInfo,
    *,
    split_points: tuple[datetime, ...] = (),
) -> Iterator[_PricedConditionSegment]:
    """Price local days and any supplied sorted, unique UTC split points."""
    cursor = activity.starts_at.astimezone(UTC)
    end = activity.ends_at.astimezone(UTC)
    points = (point for point in split_points if cursor < point < end)
    boundary = next(points, end)
    while cursor < end:
        day = cursor.astimezone(zone).date()
        next_day = datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(
            UTC,
        )
        if next_day <= cursor:
            msg = "Timezone produces an unsupported calendar transition"
            raise ValueError(msg)
        stop = min(boundary, next_day)
        microseconds = (stop - cursor) // timedelta(microseconds=1)
        hours = Fraction(microseconds, 3_600_000_000) * Fraction(activity.resources)
        conditions, components = price_validated_condition_hours(release, day, hours)
        yield _PricedConditionSegment(
            cursor,
            stop,
            hours,
            tuple(c.condition_id for c in conditions),
            components,
        )
        if stop == boundary:
            boundary = next(points, end)
        cursor = stop


def cost_condition_activity(
    release: ConditionRelease,
    activity: Activity,
    local_timezone: str,
) -> ConditionCostResult:
    """Cost an activity by local calendar day using its dated conditions.

    Conditions must represent actual effective dates, including any first-full-pay-
    period qualification. This method does not infer pay cycles or overtime.
    """
    release = ConditionRelease.model_validate(release.model_dump())
    activity = Activity.model_validate(activity.model_dump())
    zone = ZoneInfo(local_timezone)
    segments: list[ConditionCostSegment] = []
    exact_total = Fraction(0)
    for segment in iter_validated_condition_segments(release, activity, zone):
        exact_total += sum(segment.components.values(), Fraction(0))
        segments.append(
            ConditionCostSegment(
                starts_at=segment.starts_at,
                ends_at=segment.ends_at,
                hours=fraction_to_decimal(segment.hours),
                condition_ids=segment.condition_ids,
                components={
                    name: fraction_to_decimal(value)
                    for name, value in segment.components.items()
                },
            ),
        )
    return ConditionCostResult(
        release_id=release.release_id,
        method_id=release.method_id,
        activity_id=activity.activity_id,
        resource_id=activity.resource_id,
        timezone=local_timezone,
        total=fraction_to_decimal(exact_total),
        exact_total_numerator=exact_total.numerator,
        exact_total_denominator=exact_total.denominator,
        segments=tuple(segments),
        employment_basis=release.employment_basis,
    )
