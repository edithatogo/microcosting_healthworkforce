# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit, bounded cumulative overtime calculation for one worker and period."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from itertools import pairwise
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    exact_hourly_components,
    iter_validated_condition_segments,
)
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.numeric import fraction_to_decimal
from microcosting_healthworkforce.unit_quotes import NonnegativeQuantity, QuoteModel


class PayPeriod(BaseModel):
    """A supplied period and complete actual-work history to the first activity."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    starts_at: datetime
    ends_at: datetime
    prior_hours: NonnegativeQuantity
    history_through: datetime
    history_complete: bool

    @model_validator(mode="after")
    def valid_period(self) -> Self:
        """Require explicit aware instants and an affirmative history assertion."""
        if any(
            x.utcoffset() is None
            for x in (self.starts_at, self.ends_at, self.history_through)
        ):
            msg = "Pay-period and history instants must be timezone-aware"
            raise ValueError(msg)
        if not self.history_complete:
            msg = "Complete prior and in-period history must be explicitly supplied"
            raise ValueError(msg)
        if (
            not self.starts_at.astimezone(UTC)
            <= self.history_through.astimezone(UTC)
            < self.ends_at.astimezone(UTC)
        ):
            msg = "History boundary must be inside pay period"
            raise ValueError(msg)
        if self.prior_hours and (
            self.history_through.astimezone(UTC) == self.starts_at.astimezone(UTC)
        ):
            msg = "Prior hours must be zero at the start of the pay period"
            raise ValueError(msg)
        elapsed = self.history_through.astimezone(UTC) - self.starts_at.astimezone(UTC)
        if Fraction(self.prior_hours) > Fraction(
            elapsed // timedelta(microseconds=1),
            3600000000,
        ):
            msg = "Prior work history exceeds elapsed time before the history boundary"
            raise ValueError(msg)
        return self


class OvertimeRule(BaseModel):
    """A reviewed threshold and salary-only multiplier, never inferred from an award."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    rule_id: str = Field(min_length=1)
    threshold_hours: Decimal = Field(ge=0, allow_inf_nan=False)
    multiplier: Decimal = Field(ge=1, allow_inf_nan=False)
    source_id: str = Field(min_length=1)
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(min_length=1)
    effective_from: date
    effective_to: date
    reviewed: bool

    @model_validator(mode="after")
    def valid_rule(self) -> Self:
        """Require a bounded interval and explicit review declaration."""
        if (
            not self.reviewed
            or not self.citation.strip()
            or self.effective_to <= self.effective_from
        ):
            msg = "Rule requires review, citation and a nonempty effective period"
            raise ValueError(msg)
        return self


def _require_roster_source(
    release: ConditionRelease,
    source_id: str,
    source_sha256: str,
    days: tuple[date, date],
    label: str,
) -> None:
    for day in days:
        source = release.sources.require_applicable(
            source_id,
            day,
            release.jurisdiction,
            release.employer,
            release.classification,
        ).require_published_by(release.as_known_at)
        source.require_retrieved_by(release.as_known_at)
        if source.sha256 != source_sha256:
            msg = f"{label} source hash mismatch"
            raise ValueError(msg)


class PartDayHoliday(QuoteModel):
    """A half-open holiday interval with explicitly supplied aware instants."""

    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @field_validator("starts_at", "ends_at")
    @classmethod
    def utc_instant(cls, value: datetime) -> datetime:
        """Compare elapsed times correctly across local clock changes."""
        return value.astimezone(UTC)

    @model_validator(mode="after")
    def valid_interval(self) -> Self:
        """Require a positive holiday duration."""
        if self.ends_at <= self.starts_at:
            msg = "A part-day holiday requires a nonempty interval"
            raise ValueError(msg)
        return self


class HolidayCalendar(QuoteModel):
    """A complete versioned list of full dates and timed holidays for one scope."""

    calendar_id: str
    jurisdiction: str
    locality: str
    timezone: str
    effective_from: date
    effective_to: date
    holidays: tuple[date, ...]
    source_id: str
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str
    complete: Literal[True]
    part_day_holidays: tuple[PartDayHoliday, ...] = Field(
        default=(),
        exclude_if=lambda value: not value,
    )

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        """Require a bounded edition with disjoint and in-scope holiday times."""
        if self.effective_to <= self.effective_from or any(
            not self.effective_from <= day < self.effective_to for day in self.holidays
        ):
            msg = "Holiday dates must lie within a nonempty calendar interval"
            raise ValueError(msg)
        if len(set(self.holidays)) != len(self.holidays):
            msg = "Holiday calendar dates must be unique"
            raise ValueError(msg)
        if self.part_day_holidays:
            self._check_part_day_holidays()
        return self

    def _check_part_day_holidays(self) -> None:
        zone = ZoneInfo(self.timezone)
        ordered = sorted(
            self.part_day_holidays,
            key=lambda interval: interval.starts_at,
        )
        if any(first.ends_at > second.starts_at for first, second in pairwise(ordered)):
            msg = "Part-day holiday intervals must not overlap"
            raise ValueError(msg)
        for interval in ordered:
            first_day = interval.starts_at.astimezone(zone).date()
            last_day = (
                (interval.ends_at - timedelta(microseconds=1)).astimezone(zone).date()
            )
            if first_day != last_day or not (
                self.effective_from <= first_day < self.effective_to
            ):
                msg = "A part-day holiday must lie within one covered local date"
                raise ValueError(msg)
            if first_day in self.holidays:
                msg = "Part-day holidays must not overlap full holiday dates"
                raise ValueError(msg)

    def check_scope(self, release: ConditionRelease, timezone: str) -> None:
        """Check the edition, scope and knowledge boundary before pricing."""
        if self.jurisdiction != release.jurisdiction or self.timezone != timezone:
            msg = "Holiday calendar jurisdiction and timezone must match the roster"
            raise ValueError(msg)
        _require_roster_source(
            release,
            self.source_id,
            self.source_sha256,
            (self.effective_from, self.effective_to - timedelta(days=1)),
            "Holiday calendar",
        )


type HolidayOccurrence = date | PartDayHoliday


class HolidaySubstitutionSource(QuoteModel):
    """A held authority or agreement reference for a substitution."""

    source_id: str
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str


def _holiday_date(occurrence: HolidayOccurrence, zone: ZoneInfo) -> date:
    if isinstance(occurrence, PartDayHoliday):
        return occurrence.starts_at.astimezone(zone).date()
    return occurrence


class HolidaySubstitution(QuoteModel):
    """A declared mutual agreement to move one holiday of the same kind."""

    original: HolidayOccurrence
    replacement: HolidayOccurrence
    resource_id: str
    agreed_on: date
    mutually_agreed: Literal[True]
    authority: HolidaySubstitutionSource
    agreement: HolidaySubstitutionSource

    @model_validator(mode="after")
    def validate_replacement(self) -> Self:
        """Require distinct occurrences of the same holiday kind."""
        if isinstance(self.original, date) != isinstance(self.replacement, date):
            msg = "Holiday substitution requires the same kind of occurrence"
            raise ValueError(msg)
        if self.original == self.replacement:
            msg = "Holiday substitution requires a different occurrence"
            raise ValueError(msg)
        return self

    def check_scope(
        self,
        release: ConditionRelease,
        resource_id: str,
        zone: ZoneInfo,
    ) -> None:
        """Match the declaration to this worker, knowledge date and held sources."""
        if self.resource_id != resource_id:
            msg = "Holiday substitution requires the agreed roster resource"
            raise ValueError(msg)
        if release.as_known_at is not None and self.agreed_on > release.as_known_at:
            msg = "Holiday substitution agreement is after the release knowledge date"
            raise ValueError(msg)
        days = (
            _holiday_date(self.original, zone),
            _holiday_date(self.replacement, zone),
        )
        for evidence, label in (
            (self.authority, "Holiday substitution authority"),
            (self.agreement, "Holiday substitution agreement"),
        ):
            _require_roster_source(
                release,
                evidence.source_id,
                evidence.source_sha256,
                days,
                label,
            )


class RosterHolidayPolicy(QuoteModel):
    """A reviewed holiday multiplier that replaces the overtime premium."""

    calendar: HolidayCalendar
    overtime: OvertimeRule | tuple[OvertimeRule, ...]
    holiday: OvertimeRule
    precedence: Literal["holiday_replaces_overtime"]
    substitutions: tuple[HolidaySubstitution, ...] = Field(
        default=(),
        exclude_if=lambda value: not value,
    )

    @model_validator(mode="after")
    def validate_holiday_rule(self) -> Self:
        """Apply the supplied holiday rate to all worked hours inside the holiday."""
        if self.holiday.threshold_hours != 0:
            msg = "A holiday rule requires a zero threshold"
            raise ValueError(msg)
        return self

    def calendar_for_worker(
        self,
        release: ConditionRelease,
        resource_id: str,
        timezone: str,
    ) -> HolidayCalendar:
        """Apply all reviewed substitutions once to the original calendar."""
        calendar = self.calendar
        calendar.check_scope(release, timezone)
        if not self.substitutions:
            return calendar
        originals = tuple(item.original for item in self.substitutions)
        declared: tuple[HolidayOccurrence, ...] = (
            *calendar.holidays,
            *calendar.part_day_holidays,
        )
        if any(
            item not in declared or originals.count(item) != 1 for item in originals
        ):
            msg = "Substitutions must name distinct original calendar occurrences"
            raise ValueError(msg)
        adjusted = tuple(item for item in declared if item not in originals) + tuple(
            item.replacement for item in self.substitutions
        )
        effective = HolidayCalendar.model_validate(
            calendar.model_dump()
            | {
                "holidays": tuple(
                    sorted(item for item in adjusted if isinstance(item, date)),
                ),
                "part_day_holidays": tuple(
                    sorted(
                        (item for item in adjusted if isinstance(item, PartDayHoliday)),
                        key=lambda item: item.starts_at,
                    ),
                ),
            },
        )
        zone = ZoneInfo(timezone)
        for item in self.substitutions:
            item.check_scope(release, resource_id, zone)
        return effective


class RosterCostRow(BaseModel):
    """Auditable activity segment, ordinary and threshold overtime hours."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    activity_id: str
    starts_at: datetime
    ends_at: datetime
    ordinary_hours: Decimal
    overtime_hours: Decimal
    components: dict[str, Decimal]
    overtime_increment: Decimal
    condition_ids: tuple[str, ...]
    rule_id: str
    source_id: str
    source_sha256: str
    citation: str
    threshold_hours: Decimal | None = None
    multiplier: Decimal | None = None
    holiday_increment: Fraction | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )


class RosterCostResult(BaseModel):
    """Result of one complete asserted period with no hidden pay-period defaults."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    release_id: str
    method_id: str = "cumulative_salary_overtime_v1"
    total: Decimal
    ordinary_hours: Decimal
    overtime_hours: Decimal
    prior_hours: NonnegativeQuantity
    exact_total_numerator: int
    exact_total_denominator: int = Field(gt=0)
    exact_premium_numerator: int
    exact_premium_denominator: int = Field(gt=0)
    rows: tuple[RosterCostRow, ...]
    resource_id: str | None = None
    allocation_id: str | None = None
    period: PayPeriod | None = None
    timezone: str | None = None
    release_sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    holiday_policy: RosterHolidayPolicy | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )


def require_overtime_rule_source(
    release: ConditionRelease,
    rule: OvertimeRule,
    day: date,
    final_day: date,
) -> None:
    """Check the reviewed overtime source against a release and date range."""
    _require_roster_source(
        release,
        rule.source_id,
        rule.source_sha256,
        (day, final_day),
        "Overtime rule",
    )


def _ordinary_hours(
    hours: Fraction,
    threshold_hours: Decimal,
    cumulative: Fraction,
) -> Fraction:
    return min(hours, max(Fraction(0), Fraction(threshold_hours) - cumulative))


def _salary_premium(
    release: ConditionRelease,
    day: date,
    hours: Fraction,
    multiplier: Decimal,
) -> Fraction:
    salary = next(
        c
        for c in release.conditions
        if c.kind == "salary" and c.effective_from <= day < c.effective_to
    )
    premium = (
        exact_hourly_components(release, day)[salary.component]
        * (Fraction(multiplier) - 1)
        * hours
    )
    if premium and salary.included_components:
        msg = "Overtime premium requires salary without bundled components"
        raise ValueError(msg)
    return premium


def exact_overtime_segment(
    release: ConditionRelease,
    rule: OvertimeRule,
    interval: tuple[datetime, datetime],
    day: date,
    cumulative: Fraction,
) -> tuple[Fraction, Fraction, Fraction]:
    """Calculate a validated segment's exact work, ordinary hours and premium."""
    elapsed = interval[1] - interval[0]
    hours = Fraction(elapsed // timedelta(microseconds=1), 3_600_000_000)
    ordinary = _ordinary_hours(hours, rule.threshold_hours, cumulative)
    return (
        hours,
        ordinary,
        _salary_premium(release, day, hours - ordinary, rule.multiplier),
    )


def require_single_overtime_worker(ordered: list[Activity]) -> None:
    """Require unique work events for one worker and allocation."""
    if (
        len({a.activity_id for a in ordered}) != len(ordered)
        or len({a.resource_id for a in ordered}) != 1
    ):
        msg = "Activities require unique identities and one resource"
        raise ValueError(msg)
    if len({a.allocation_id for a in ordered}) > 1:
        msg = "One overtime period requires one consistent allocation identity"
        raise ValueError(msg)


def review_overtime_rules(
    rule: OvertimeRule | tuple[OvertimeRule, ...],
) -> tuple[OvertimeRule, ...]:
    """Revalidate, sort and reject overlapping explicit rule periods."""
    supplied = (rule,) if isinstance(rule, OvertimeRule) else rule
    ordered = tuple(
        sorted(
            (OvertimeRule.model_validate(item.model_dump()) for item in supplied),
            key=lambda item: item.effective_from,
        ),
    )
    if any(
        first.effective_to > second.effective_from
        for first, second in pairwise(ordered)
    ):
        msg = "Overtime rules have overlapping effective dates"
        raise ValueError(msg)
    return ordered


def select_overtime_rule(
    rules: tuple[OvertimeRule, ...],
    day: date,
    final_day: date,
) -> OvertimeRule:
    """Select a rule only when it covers the complete local-date segment."""
    for rule in rules:
        if rule.effective_from <= day and final_day < rule.effective_to:
            return rule
    msg = "Overtime rule does not cover activity date"
    raise ValueError(msg)


def _holiday_rule_at(
    release: ConditionRelease,
    policy: RosterHolidayPolicy | None,
    starts_at: datetime,
    day: date,
    final_day: date,
) -> OvertimeRule | None:
    if policy is None:
        return None
    calendar = policy.calendar
    if not calendar.effective_from <= day <= final_day < calendar.effective_to:
        msg = "Holiday calendar does not cover activity date"
        raise ValueError(msg)
    if day not in calendar.holidays and not any(
        interval.starts_at <= starts_at < interval.ends_at
        for interval in calendar.part_day_holidays
    ):
        return None
    holiday = select_overtime_rule((policy.holiday,), day, final_day)
    require_overtime_rule_source(release, holiday, day, final_day)
    return holiday


def _validate_roster_work(
    period: PayPeriod,
    activities: tuple[Activity, ...],
) -> list[Activity]:
    ordered = sorted(
        (Activity.model_validate(a.model_dump()) for a in activities),
        key=lambda a: a.starts_at.astimezone(UTC),
    )
    if not ordered:
        msg = "At least one activity and its complete history are required"
        raise ValueError(msg)
    require_single_overtime_worker(ordered)
    if ordered[0].starts_at.astimezone(UTC) != period.history_through.astimezone(UTC):
        msg = "History must be stated through the first activity start"
        raise ValueError(msg)
    period_start = period.starts_at.astimezone(UTC)
    period_end = period.ends_at.astimezone(UTC)
    previous_end = period_start
    for activity in ordered:
        start = activity.starts_at.astimezone(UTC)
        end = activity.ends_at.astimezone(UTC)
        if start < previous_end:
            msg = "Activities overlap within one resource"
            raise ValueError(msg)
        if start < period_start or end > period_end:
            msg = "Activity falls outside the explicit pay period"
            raise ValueError(msg)
        if activity.resources != Decimal(1):
            msg = "Overtime requires exactly one resource"
            raise ValueError(msg)
        previous_end = end
    return ordered


def cost_overtime_period(
    release: ConditionRelease,
    period: PayPeriod,
    rule: OvertimeRule | tuple[OvertimeRule, ...] | RosterHolidayPolicy,
    activities: tuple[Activity, ...],
    local_timezone: str,
) -> RosterCostResult:
    """Cost one worker's complete period; multiply salary only above threshold.

    Successive rules use the same cumulative eligible hours within the period.
    An explicit holiday policy can replace the premium inside declared holiday times.
    Other hourly components remain unchanged. The caller must supply all eligible
    actual-work hours and an applicable reviewed rule; no eligibility, exclusions,
    credited or guaranteed hours, rounding, premium stacking or pay-period
    boundaries are inferred.
    """
    release = ConditionRelease.model_validate(release.model_dump())
    period = PayPeriod.model_validate(dict(period))
    zone = ZoneInfo(local_timezone)
    ordered = _validate_roster_work(period, activities)
    holiday_policy = None
    pricing_policy = None
    boundaries: tuple[datetime, ...] = ()
    if isinstance(rule, RosterHolidayPolicy):
        holiday_policy = RosterHolidayPolicy.model_validate(rule.model_dump())
        calendar = holiday_policy.calendar_for_worker(
            release,
            ordered[0].resource_id,
            local_timezone,
        )
        pricing_policy = holiday_policy.model_copy(update={"calendar": calendar})
        boundaries = tuple(
            sorted(
                {
                    point
                    for interval in calendar.part_day_holidays
                    for point in (interval.starts_at, interval.ends_at)
                },
            ),
        )
        rule = holiday_policy.overtime
    rules = review_overtime_rules(rule)
    exact_cumulative = Fraction(period.prior_hours)
    exact_ordinary_total = Fraction(0)
    exact_overtime_total = Fraction(0)
    exact_base = Fraction(0)
    exact_premium = Fraction(0)
    rows: list[RosterCostRow] = []
    for activity in ordered:
        for segment in iter_validated_condition_segments(
            release,
            activity,
            zone,
            split_points=boundaries,
        ):
            day = segment.starts_at.astimezone(zone).date()
            final_day = (
                (segment.ends_at - timedelta(microseconds=1)).astimezone(zone).date()
            )
            rule = select_overtime_rule(rules, day, final_day)
            require_overtime_rule_source(release, rule, day, final_day)
            holiday_rule = _holiday_rule_at(
                release,
                pricing_policy,
                segment.starts_at,
                day,
                final_day,
            )
            ordinary = _ordinary_hours(
                segment.hours,
                rule.threshold_hours,
                exact_cumulative,
            )
            overtime = segment.hours - ordinary
            premium = _salary_premium(
                release,
                day,
                segment.hours if holiday_rule is not None else overtime,
                (holiday_rule or rule).multiplier,
            )
            exact_cumulative += segment.hours
            exact_ordinary_total += ordinary
            exact_overtime_total += overtime
            exact_base += sum(segment.components.values(), Fraction(0))
            exact_premium += premium
            rows.append(
                RosterCostRow(
                    activity_id=activity.activity_id,
                    starts_at=segment.starts_at,
                    ends_at=segment.ends_at,
                    ordinary_hours=fraction_to_decimal(ordinary),
                    overtime_hours=fraction_to_decimal(overtime),
                    components={
                        name: fraction_to_decimal(value)
                        for name, value in segment.components.items()
                    },
                    overtime_increment=(
                        fraction_to_decimal(premium)
                        if holiday_rule is None
                        else Decimal(0)
                    ),
                    condition_ids=segment.condition_ids,
                    rule_id=rule.rule_id,
                    source_id=rule.source_id,
                    source_sha256=rule.source_sha256,
                    citation=rule.citation,
                    threshold_hours=rule.threshold_hours,
                    multiplier=rule.multiplier,
                    holiday_increment=premium if holiday_rule is not None else None,
                ),
            )
    exact_total = exact_base + exact_premium
    method = (
        "cumulative_salary_overtime_v2"
        if any(c.payroll_salary_divisor is not None for c in release.conditions)
        else "cumulative_salary_overtime_v1"
    )
    if holiday_policy is not None and holiday_policy.substitutions:
        method = "cumulative_salary_overtime_with_holiday_v3"
    elif holiday_policy is not None:
        method = (
            "cumulative_salary_overtime_with_holiday_v2"
            if holiday_policy.calendar.part_day_holidays
            else "cumulative_salary_overtime_with_holiday_v1"
        )
    return RosterCostResult(
        release_id=release.release_id,
        method_id=method,
        holiday_policy=holiday_policy,
        release_sha256=release_sha256(release),
        resource_id=ordered[0].resource_id,
        allocation_id=ordered[0].allocation_id,
        period=period,
        timezone=local_timezone,
        total=Decimal(exact_total.numerator) / exact_total.denominator,
        ordinary_hours=(
            Decimal(exact_ordinary_total.numerator) / exact_ordinary_total.denominator
        ),
        overtime_hours=(
            Decimal(exact_overtime_total.numerator) / exact_overtime_total.denominator
        ),
        prior_hours=period.prior_hours,
        exact_total_numerator=exact_total.numerator,
        exact_total_denominator=exact_total.denominator,
        exact_premium_numerator=exact_premium.numerator,
        exact_premium_denominator=exact_premium.denominator,
        rows=tuple(rows),
    )
