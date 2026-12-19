# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Bind reviewed candidate conditions to an accepted costing release."""

import json
from calendar import JULY, SATURDAY
from datetime import time, timedelta
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
from typing import Annotated, Literal, NamedTuple, Self
from urllib.parse import quote as escape_identifier
from zoneinfo import ZoneInfo
lazy from collections.abc import Iterable
lazy from datetime import date
lazy from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from microcosting_healthworkforce.condition_history import ReleasePin, release_sha256
from microcosting_healthworkforce.conditions import (
    AnnualAllowanceExample,
    Condition,
    ConditionRelease,
    OptionalEmploymentBasis,
    PayrollDivisorEvidence,
    PayrollSalaryDivisor,
    WorkbookConditionOrigin,
)
from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    ResolvedPeriod,
    RetrospectiveAuthority,
    first_full_period,
)
from microcosting_healthworkforce.unit_quotes import UnitQuote
lazy from microcosting_healthworkforce.advancement_effective import CreditedHoursHistory
lazy from microcosting_healthworkforce.source_registry import SourceRegistry
lazy from microcosting_healthworkforce.superannuation import (
    GeneralSuperannuationSchedule,
)
lazy from microcosting_healthworkforce.tiered_overtime import OvertimeTiers

_PublishedDecimal = Annotated[str, Field(pattern=r"^[0-9]+(?:\.[0-9]+)?$")]
_WageUnit = Literal[
    "year",
    "fortnight",
    "week",
    "hour",
    "first_hour",
    "subsequent_half_hour",
]
_PublishedAmounts = dict[_WageUnit, _PublishedDecimal]
_AnnualShare = Annotated[Fraction, Field(gt=0, le=1)]


def _check_published_sources(
    references: Iterable[tuple[str, str]],
    sources: SourceRegistry,
) -> None:
    held = {
        record.source_id: record.sha256
        for record in sources.records
        if record.holding == "held" and record.authority == "primary"
    }
    if any(held.get(source_id) != digest for source_id, digest in references):
        msg = "Published candidate requires its held primary source"
        raise ValueError(msg)


class PublishedFundingCandidate(BaseModel):
    """A published funding allocation and balance ceiling, not a cash cost."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    status: Literal["candidate"] = "candidate"
    candidate_id: str = Field(pattern=r"\S")
    scope: str = Field(pattern=r"\S")
    starts_on: date
    ends_on: date
    annual_allocation_aud: _PublishedDecimal
    allocation_unit: Literal["AUD/year"]
    accumulation_ceiling_aud: _PublishedDecimal
    ceiling_unit: Literal["AUD"]
    source_id: str = Field(pattern=r"\S")
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(pattern=r"\S")
    policy_source_id: str = Field(pattern=r"\S")
    policy_source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    policy_citation: str = Field(pattern=r"\S")
    policy_basis: str = Field(pattern=r"\S")

    @model_validator(mode="after")
    def valid_period(self) -> Self:
        """Preserve a nonempty funding period without extrapolating it."""
        if self.ends_on <= self.starts_on:
            msg = "Published funding period must be nonempty"
            raise ValueError(msg)
        return self

    def check_sources(self, sources: SourceRegistry) -> None:
        """Require the held primary funding and policy editions."""
        _check_published_sources(
            (
                (self.source_id, self.source_sha256),
                (self.policy_source_id, self.policy_source_sha256),
            ),
            sources,
        )
        for source in sources.records:
            if source.source_id not in (self.source_id, self.policy_source_id):
                continue
            if (
                source.effective_from is not None
                and self.starts_on < source.effective_from
            ) or (
                source.effective_to is not None and self.ends_on > source.effective_to
            ):
                msg = "Published funding period exceeds its source interval"
                raise ValueError(msg)


class PublishedHourlyColumns(BaseModel):
    """Printed hourly totals for one employment basis, including any loading."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    citation: str = Field(pattern=r"\S")
    weekday: _PublishedDecimal
    weekend: _PublishedDecimal
    public_holiday: _PublishedDecimal
    weekday_shift: _PublishedDecimal


class PublishedOrdinaryRates(BaseModel):
    """Keep the two ordinary-time tables with their dated wage row."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    full_time_and_part_time: PublishedHourlyColumns
    casual: PublishedHourlyColumns


class OrdinaryHourSelection(BaseModel):
    """Select one complete hourly column for an already classified period."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    employment_type: Literal["full_time", "part_time", "casual"]
    day: Literal["weekday", "weekend", "public_holiday"]
    shiftwork: bool

    @property
    def column(self) -> str:
        """Weekend and holiday columns replace the weekday shift rate."""
        return "weekday_shift" if self.day == "weekday" and self.shiftwork else self.day


class PublishedWageCandidate(BaseModel):
    """One published salary row awaiting appointment and pay-period review."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    candidate_id: str = Field(pattern=r"\S")
    classification: str = Field(pattern=r"\S")
    source_id: str = Field(pattern=r"\S")
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(pattern=r"\S")
    trigger_on: date
    date_basis: Literal["first_full_pay_period", "first_pay_period", "calendar"]
    last_published_day: date | None = None
    amounts_aud: _PublishedAmounts = Field(min_length=1)
    ordinary_rates: PublishedOrdinaryRates | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )

    @model_validator(mode="after")
    def valid_published_dates(self) -> Self:
        """Check the published period and any linked ordinary hourly table."""
        if self.ordinary_rates is not None and (
            self.ordinary_rates.full_time_and_part_time.weekday
            != self.amounts_aud.get("hour")
        ):
            msg = "Ordinary weekday rate must match the published hourly wage"
            raise ValueError(msg)
        if (
            self.last_published_day is not None
            and self.last_published_day < self.trigger_on
        ):
            msg = "Published wage table ends before its trigger"
            raise ValueError(msg)
        return self

    def sha256(self) -> str:
        """Fingerprint the complete published row and its source identity."""
        content = json.dumps(
            self.model_dump(mode="json"),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return sha256(content.encode("utf-8")).hexdigest()


class _ReviewedStart(BaseModel):
    """Caller-reviewed interpretation of a printed pay-period trigger."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    candidate_id: str = Field(pattern=r"\S")
    candidate_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    effective_on: date
    reviewed_on: date
    evidence: str = Field(pattern=r"\S")
    reviewed: Literal[True]

    def check_boundary(
        self,
        candidate_id: str,
        candidate_sha256: str,
        trigger_on: date,
        starts_on: date,
        known_from: date,
    ) -> None:
        """Reject a reused review or an interval outside its decision."""
        if (
            self.candidate_id != candidate_id
            or self.candidate_sha256 != candidate_sha256
            or self.effective_on < trigger_on
            or starts_on < self.effective_on
            or known_from < self.reviewed_on
        ):
            msg = (
                "Reviewed pay-period boundary does not match the candidate or interval"
            )
            raise ValueError(msg)


class ReviewedWageStart(_ReviewedStart):
    """Payroll boundary for a single published wage row."""


class ReviewedAllowanceStart(_ReviewedStart):
    """Payroll boundary for one allowance ID and trigger in an exact grid."""

    trigger_on: date


def _first_wage_period(
    wage: PublishedWageCandidate,
    rule: FirstFullPeriodRule,
    calendar: PeriodCalendar,
    sources: SourceRegistry,
) -> ResolvedPeriod:
    zone = ZoneInfo(rule.timezone)
    trigger = rule.trigger_at.astimezone(zone)
    if (
        wage.date_basis != "first_full_pay_period"
        or wage.classification != rule.classification
        or wage.source_id != rule.source_id
        or wage.source_sha256 != rule.source_sha256
        or wage.trigger_on != trigger.date()
        or trigger.time() != time.min
    ):
        msg = "The full pay period rule must match the wage and local date"
        raise ValueError(msg)
    period = first_full_period(rule, calendar, sources)
    if period.starts_at.astimezone(zone).time() != time.min:
        msg = "A date-only wage requires a payroll-local midnight start"
        raise ValueError(msg)
    if wage.last_published_day and period.effective_date > wage.last_published_day:
        msg = "The first full pay period starts after the table ends"
        raise ValueError(msg)
    return period


def review_first_full_wage_start(
    wage: PublishedWageCandidate,
    *,
    rule: FirstFullPeriodRule,
    calendar: PeriodCalendar,
    sources: SourceRegistry,
    reviewed_on: date,
) -> ReviewedWageStart:
    """Resolve a date-only wage without inferring an employer's pay cycle."""
    wage = PublishedWageCandidate.model_validate(wage.model_dump())
    rule = FirstFullPeriodRule.model_validate(rule.model_dump())
    period = _first_wage_period(wage, rule, calendar, sources)
    if rule.retrospective and rule.retrospective.as_known_at > reviewed_on:
        msg = "Retrospective knowledge postdates the wage review"
        raise ValueError(msg)
    source = next(s for s in sources.records if s.source_id == wage.source_id)
    source.require_published_by(reviewed_on).require_retrieved_by(reviewed_on)
    digest = sha256(period.model_dump_json().encode()).hexdigest()
    return ReviewedWageStart(
        candidate_id=wage.candidate_id,
        candidate_sha256=wage.sha256(),
        effective_on=period.effective_date,
        reviewed_on=reviewed_on,
        evidence=(
            f"Rule {rule.rule_id}, calendar {calendar.calendar_id}, "
            f"resolved period SHA-256 {digest}"
        ),
        reviewed=True,
    )


def _ordinary_column(
    wage: PublishedWageCandidate,
    unit: _WageUnit,
    selection: OrdinaryHourSelection,
) -> tuple[str, str, tuple[str, str]]:
    if unit != "hour" or wage.ordinary_rates is None:
        msg = "Ordinary rate selection needs an hourly quote and a published table"
        raise ValueError(msg)
    selection = OrdinaryHourSelection.model_validate(selection.model_dump())
    rates = wage.ordinary_rates
    table = (
        rates.casual
        if selection.employment_type == "casual"
        else rates.full_time_and_part_time
    )
    identity = (selection.employment_type, selection.column)
    citation = f"{wage.citation} {table.citation} ({', '.join(identity)})"
    return table.model_dump()[selection.column], citation, identity


def published_wage_quote(  # noqa: PLR0913 - Preserve existing keyword callers.
    wage: PublishedWageCandidate,
    unit: _WageUnit,
    *,
    component: str,
    period: tuple[date, date],
    known_from: date,
    pay_period_review: ReviewedWageStart | None = None,
    ordinary_hour: OrdinaryHourSelection | None = None,
) -> UnitQuote:
    """Copy a published column to an unaccepted quote without conversion.

    The caller supplies reviewed dates and must retain the originating wage
    candidate and its pay-period evidence separately. An unspecific first-pay-
    period trigger requires a source-bound review of its boundary. A full
    period trigger can use one to enforce the selected payroll start.
    An ordinary-hour selection copies one inclusive rate for a reviewed band.
    """
    wage = PublishedWageCandidate.model_validate(wage.model_dump())
    starts_on, ends_on = period
    if unit not in wage.amounts_aud:
        msg = "Selected wage unit was not published"
        raise ValueError(msg)
    if wage.date_basis == "first_pay_period" and pay_period_review is None:
        msg = "A reviewed pay-period interpretation and boundary are required"
        raise ValueError(msg)
    if pay_period_review is not None:
        if wage.date_basis == "calendar":
            msg = "A pay-period review is only used with first-pay-period triggers"
            raise ValueError(msg)
        pay_period_review = ReviewedWageStart.model_validate(
            pay_period_review.model_dump(),
        )
        pay_period_review.check_boundary(
            wage.candidate_id,
            wage.sha256(),
            wage.trigger_on,
            starts_on,
            known_from,
        )
    if starts_on < wage.trigger_on:
        msg = (
            "Quote cannot start before the published pay-period trigger"
            if wage.date_basis in {"first_full_pay_period", "first_pay_period"}
            else "Quote cannot start before the published calendar trigger"
        )
        raise ValueError(msg)
    if (
        wage.last_published_day is not None
        and (ends_on - wage.last_published_day).days > 1
    ):
        msg = "Quote cannot extend beyond the table's last published day"
        raise ValueError(msg)
    amount, citation = wage.amounts_aud[unit], wage.citation
    suffix: tuple[str, ...] = ()
    if ordinary_hour is not None:
        amount, citation, suffix = _ordinary_column(wage, unit, ordinary_hour)
    identity = (wage.source_id, wage.candidate_id, component, unit, *suffix)
    return UnitQuote(
        quote_id=":".join(escape_identifier(part, safe="") for part in identity),
        component=component,
        unit=unit,
        amount=Decimal(amount),
        starts_on=starts_on,
        ends_on=ends_on,
        known_from=known_from,
        source_id=wage.source_id,
        source_sha256=wage.source_sha256,
        citation=citation,
        status="candidate",
    )


class _PublishedWageCondition(BaseModel):
    """Common source and scope for a condition shared by published wage rows."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    source_id: str = Field(pattern=r"\S")
    wage_candidate_ids: tuple[str, ...] = Field(min_length=1)
    citation: str = Field(pattern=r"\S")
    scope: str = Field(pattern=r"\S")


class PublishedOrdinaryHours(_PublishedWageCondition):
    """One published weekly-hours basis shared by scoped wage rows."""

    minutes_per_week: int = Field(gt=0)
    basis: Literal["full_time_ordinary", "nes_reference"]
    fortnightly_share: _AnnualShare | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )


class PublishedLeaveLoading(_PublishedWageCondition):
    """Keep a published loading basis, caps and comparison conditions distinct."""

    rate: Fraction = Field(ge=0)
    basis: Literal[
        "salary_for_leave_accrued",
        "ordinary_pay",
        "minimum_rate",
        "minimum_weekly_rate",
    ]
    day_worker_alternative: Literal["weekend_penalties"] | None = None
    shiftworker_alternative: (
        Literal[
            "shift_penalties",
            "shift_and_weekend_penalties",
        ]
        | None
    ) = None
    standard_weeks_cap: int | None = Field(default=None, gt=0)
    day_worker_hours_cap: int | None = Field(default=None, gt=0)
    earnings_cap_basis: (
        Literal[
            "abs_may_average_weekly_total_male_earnings",
            "abs_preceding_may_weekly_male_earnings",
        ]
        | None
    ) = None


class PublishedAwardSuperannuation(_PublishedWageCondition):
    """Keep separately stated award conditions beside the statutory minimum."""

    paid_leave_continuation: Literal[True] | None = None
    work_related_absence_weeks: int | None = Field(default=None, gt=0)
    legacy_tertiary_scheme_fraction: Decimal | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )


class PublishedSuperannuation(BaseModel):
    """Award clauses and one shared set of dated general Commonwealth terms."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    awards: tuple[PublishedAwardSuperannuation, ...] = Field(min_length=1)
    commonwealth: GeneralSuperannuationSchedule


class PublishedAwardOvertime(_PublishedWageCondition):
    """The published hourly basis and rates for reviewed full-time overtime."""

    basis: Literal["minimum_hourly_rate", "ordinary_hourly_rate"]
    day_profiles: dict[
        Literal["weekday", "saturday", "sunday", "public_holiday"],
        str,
    ] = Field(min_length=1)


class PublishedOvertimeSchedule(BaseModel):
    """Share rate tiers while retaining each award's coverage and citation."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    profiles: dict[Annotated[str, Field(pattern=r"\S")], OvertimeTiers] = Field(
        min_length=1,
    )
    awards: tuple[PublishedAwardOvertime, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def check_profiles(self) -> Self:
        """Require every linked profile to cover already eligible overtime."""
        used = {
            profile for award in self.awards for profile in award.day_profiles.values()
        }
        if used != self.profiles.keys():
            msg = "Every defined overtime profile must match the published award links"
            raise ValueError(msg)
        if any(tiers[0].threshold_hours != 0 for tiers in self.profiles.values()):
            msg = "Published overtime profiles must start at zero eligible hours"
            raise ValueError(msg)
        return self


class PublishedOnCallRate(BaseModel):
    """A printed cash amount per payable unit or a fraction of an explicit base."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    value: _PublishedDecimal
    basis: Literal[
        "AUD_per_hour_or_part",
        "AUD_per_24_hours_or_part",
        "fraction_of_daily_rate",
        "fraction_of_annual_base_salary",
    ]
    citation: str = Field(pattern=r"\S")


class PublishedOnCallAllowance(_PublishedWageCondition):
    """Pin a scoped allowance, including clauses without a linked wage row."""

    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    wage_candidate_ids: tuple[str, ...] = ()
    rates: dict[Annotated[str, Field(pattern=r"\S")], PublishedOnCallRate] = Field(
        min_length=1,
    )
    first_full_pay_period_on_or_after: date | None = None
    salary_for_all_purposes: Literal[True] | None = None


class PublishedProgression(_PublishedWageCondition):
    """A source-linked next point and its stated service or experience basis."""

    next_pay_point: str = Field(pattern=r"\S")
    next_amounts_aud: _PublishedAmounts = Field(min_length=1)
    next_wage_citation: str = Field(pattern=r"\S")
    part_time_or_casual_hours: int | None = Field(default=None, gt=0)
    minimum_continuous_months: int | None = Field(default=None, gt=0)


class EngagementShortfall(NamedTuple):
    """Minutes below each stated minimum. None means no comparison."""

    duration: int | None
    payment: int | None


class PublishedEngagementCase(BaseModel):
    """One reviewed context, with no assumed payment for a short roster."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    employment_type: Literal["casual", "part_time", "full_time"]
    citation: str = Field(pattern=r"\S")
    duration_basis: Literal["engagement", "roster", "shift"] | None = None
    duration_hours: int | None = Field(default=None, gt=0)
    payment_hours: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def check_minima(self) -> Self:
        """Require at least one minimum and identify any length being checked."""
        if (self.duration_basis is None) != (self.duration_hours is None):
            msg = "Specify the duration basis and hours together"
            raise ValueError(msg)
        if self.duration_hours is None and self.payment_hours is None:
            msg = "Specify at least one minimum"
            raise ValueError(msg)
        return self

    def shortfall_minutes(
        self,
        *,
        duration: int | None = None,
        paid: int | None = None,
    ) -> EngagementShortfall:
        """Compare one occasion, requiring only the measurements in its clause."""

        def missing(
            hours: int | None,
            minutes: int | None,
            *,
            allow_zero: bool,
        ) -> int | None:
            if minutes is not None and (
                type(minutes) is not int
                or minutes < 0
                or (not allow_zero and not minutes)
            ):
                msg = "Use whole minutes, positive for duration and nonnegative for pay"
                raise ValueError(msg)
            if hours is None:
                return None
            if minutes is None:
                msg = "Supply minutes for each stated minimum"
                raise ValueError(msg)
            return max(0, hours * 60 - minutes)

        return EngagementShortfall(
            missing(self.duration_hours, duration, allow_zero=False),
            missing(self.payment_hours, paid, allow_zero=True),
        )


class PublishedEngagementTerms(_PublishedWageCondition):
    """Named minimum cases and the non-penalty weekday casual rate basis."""

    casual_weekday_loading: Decimal = Field(gt=0, allow_inf_nan=False)
    loading_basis: Literal[
        "minimum_hourly_rate",
        "ordinary_hourly_rate",
        "included_in_casual_table",
    ]
    cases: dict[
        Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")],
        PublishedEngagementCase,
    ] = Field(min_length=1)


class PublishedWageCandidates(BaseModel):
    """Exact published amounts, pay-period triggers and related conditions."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    status: Literal["candidate"] = "candidate"
    records: tuple[PublishedWageCandidate, ...] = Field(min_length=1)
    ordinary_hours: tuple[PublishedOrdinaryHours, ...] = Field(
        default=(),
        exclude_if=lambda hours: not hours,
    )
    leave_loading: tuple[PublishedLeaveLoading, ...] = Field(
        default=(),
        exclude_if=lambda rules: not rules,
    )
    superannuation: PublishedSuperannuation | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    overtime: PublishedOvertimeSchedule | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    on_call: tuple[PublishedOnCallAllowance, ...] = Field(
        default=(),
        exclude_if=lambda values: not values,
    )
    engagements: tuple[PublishedEngagementTerms, ...] = Field(
        default=(),
        exclude_if=lambda values: not values,
    )
    progression: tuple[PublishedProgression, ...] = Field(
        default=(),
        exclude_if=lambda values: not values,
    )

    @model_validator(mode="after")
    def check_condition_links(self) -> Self:
        """Keep each condition tied to distinct wage rows from the same edition."""
        row_sources = {item.candidate_id: item.source_id for item in self.records}
        super_awards = () if self.superannuation is None else self.superannuation.awards
        overtime_awards = () if self.overtime is None else self.overtime.awards
        for rules in (
            self.ordinary_hours,
            self.leave_loading,
            super_awards,
            overtime_awards,
            self.on_call,
            self.engagements,
            self.progression,
        ):
            links = [
                (wage_id, rule.source_id)
                for rule in rules
                for wage_id in rule.wage_candidate_ids
            ]
            if len({wage_id for wage_id, _ in links}) != len(links) or any(
                row_sources.get(wage_id) != source_id for wage_id, source_id in links
            ):
                msg = "Expected a distinct wage row with its own source"
                raise ValueError(msg)
        annual = {
            item.candidate_id for item in self.records if "year" in item.amounts_aud
        }
        for row in self.ordinary_hours:
            if row.fortnightly_share is not None and (
                row.basis != "full_time_ordinary"
                or not annual.issuperset(row.wage_candidate_ids)
            ):
                msg = "A fortnightly share needs annual salaries and full-time hours"
                raise ValueError(msg)
        return self

    def check_sources(self, sources: SourceRegistry) -> None:
        """Verify distinct row identities and each held primary edition."""
        identities = {item.candidate_id.casefold() for item in self.records}
        if len(identities) != len(self.records):
            msg = "Published wage candidate identities must be unique"
            raise ValueError(msg)
        _check_published_sources(
            (
                (item.source_id, item.source_sha256)
                for item in (*self.records, *self.on_call)
            ),
            sources,
        )


class PublishedProgressionCheck(NamedTuple):
    """An hours threshold check, independent of an actual pay change."""

    wage: PublishedWageCandidate
    term: PublishedProgression
    history: CreditedHoursHistory
    as_known_on: date
    reached_on: date | None


def check_credited_progression(
    batch: PublishedWageCandidates,
    sources: SourceRegistry,
    history: CreditedHoursHistory,
    *,
    wage_candidate_id: str,
    as_known_on: date,
) -> PublishedProgressionCheck:
    """Use the selected wage's published part-time or casual hours threshold.

    The caller reviews similar experience, skills, eligibility and the actual
    payroll date separately. A missing date means the supplied credits fell short.
    """
    batch = PublishedWageCandidates.model_validate_json(batch.model_dump_json())
    sources = SourceRegistry.model_validate(sources.model_dump())
    batch.check_sources(sources)
    if history.pay_point != wage_candidate_id:
        msg = "The credit history must identify the current pay point"
        raise ValueError(msg)
    if history.employment_basis not in {"part_time", "casual"}:
        msg = "Employment basis requires part-time or casual service"
        raise ValueError(msg)
    term = next(
        (t for t in batch.progression if wage_candidate_id in t.wage_candidate_ids),
        None,
    )
    if term is None or term.part_time_or_casual_hours is None:
        msg = "The selected wage has no published hours threshold"
        raise ValueError(msg)
    wage = next(w for w in batch.records if w.candidate_id == wage_candidate_id)
    source = next(s for s in sources.records if s.source_id == wage.source_id)
    source.require_published_by(as_known_on).require_retrieved_by(as_known_on)
    day = history.threshold_day(
        term.part_time_or_casual_hours,
        as_known_on=as_known_on,
    )
    return PublishedProgressionCheck(wage, term, history, as_known_on, day)


def _wage_starts(
    rows: list[PublishedWageCandidate],
    reviews: dict[str, ReviewedWageStart],
    known_from: date,
) -> list[date]:
    """Validate even a boundary that defers a pending increase past the request."""
    if len({row.trigger_on for row in rows}) != len(rows):
        msg = "Wage columns for one classification require distinct triggers"
        raise ValueError(msg)
    required = {r.candidate_id for r in rows if r.date_basis != "calendar"}
    if reviews.keys() != required:
        msg = (
            "Supply exactly one review per payroll trigger and none for calendar dates"
        )
        raise ValueError(msg)
    starts: list[date] = []
    for row in rows:
        review = reviews.get(row.candidate_id)
        if review is None:
            starts.append(row.trigger_on)
        else:
            review.check_boundary(
                row.candidate_id,
                row.sha256(),
                row.trigger_on,
                review.effective_on,
                known_from,
            )
            starts.append(review.effective_on)
    if any(a >= b for a, b in pairwise(starts)):
        msg = "Reviewed wage starts must be strictly increasing in table order"
        raise ValueError(msg)
    return starts


def published_wage_quotes(  # noqa: PLR0913 - Name the edition, grade and interval explicitly.
    batch: PublishedWageCandidates,
    unit: _WageUnit,
    *,
    source_id: str,
    classification: str,
    sources: SourceRegistry,
    component: str,
    period: tuple[date, date],
    known_from: date,
    pay_period_reviews: tuple[ReviewedWageStart, ...] = (),
    ordinary_hour: OrdinaryHourSelection | None = None,
) -> tuple[UnitQuote, ...]:
    """Split one candidate price at successive columns of the same pay point.

    Supply the complete table and a review for each payroll trigger before
    the exclusive end, including any increase deferred beyond it. Retain the
    input table and reviews with the quotes. No progression or unit conversion
    is implied. An ordinary-hour selection applies to each returned price
    interval. The caller assigns matching hours separately.
    """
    # A Python dump serialises nested leave-loading fractions as strings.
    batch = PublishedWageCandidates.model_validate_json(batch.model_dump_json())
    batch.check_sources(sources)
    start, end = period
    rows = sorted(
        (
            row
            for row in batch.records
            if row.source_id == source_id
            and row.classification == classification
            and row.trigger_on < end
        ),
        key=lambda row: row.trigger_on,
    )
    reviews = {
        r.candidate_id: ReviewedWageStart.model_validate(dict(r))
        for r in pay_period_reviews
    }
    if len(reviews) != len(pay_period_reviews):
        msg = "Only one review per payroll trigger is allowed"
        raise ValueError(msg)
    starts = _wage_starts(rows, reviews, known_from)
    if start >= end or not starts or starts[0] > start:
        msg = "A nonempty period needs a wage to cover the start"
        raise ValueError(msg)
    source = next(s for s in sources.records if s.source_id == source_id)
    source.require_published_by(known_from).require_retrieved_by(known_from)
    return tuple(
        published_wage_quote(
            row,
            unit,
            component=component,
            period=(max(start, left), min(end, right)),
            known_from=known_from,
            pay_period_review=reviews.get(row.candidate_id),
            ordinary_hour=ordinary_hour,
        )
        for row, left, right in zip(rows, starts, [*starts[1:], end], strict=True)
        if left < end and right > start
    )


class CandidateGap(BaseModel):
    """Retain a condition that still lacks a scoped and typed value."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    condition_id: str = Field(pattern=r"\S")
    component: str = Field(pattern=r"\S")
    evidence: str = Field(pattern=r"\S")
    reason: str = Field(pattern=r"\S")
    workbook_origin: WorkbookConditionOrigin | None = None


class PublishedAllowanceDate(BaseModel):
    """One shared printed effective-date column."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    trigger_on: date
    date_basis: Literal["calendar", "first_full_pay_period", "first_pay_period"]
    comparison_only: bool = False


class PublishedAllowanceRate(BaseModel):
    """Preserve the printed unit and distinguish weekly rules from payable rates."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    allowance_id: str = Field(pattern=r"\S")
    label: str = Field(pattern=r"\S")
    scope: str = Field(pattern=r"\S")
    citation: str = Field(pattern=r"\S")
    unit: Literal[
        "unresolved",
        "year",
        "night",
        "night_or_part_day",
        "day_or_night",
        "day_and_night",
        "break",
        "hour",
        "hour_or_part",
        "24_hours_or_part",
        "occasion",
        "accommodation_night",
        "meal",
        "day",
        "week",
        "fortnight",
        "km",
        "shift",
        "body",
        "post_mortem",
    ]
    payment_basis: Literal[
        "fortnightly",
        "lump_sum",
        "per_duty",
        "per_unit",
        "minimum",
        "maximum",
        "deduction",
        "review_required",
    ]
    amounts_aud: tuple[_PublishedDecimal, ...] = Field(min_length=1)
    annual_example: AnnualAllowanceExample | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )

    @model_validator(mode="after")
    def check_payment_basis(self) -> Self:
        """Keep annual, restrictive-duty and measured rates distinct."""
        if self.unit == "unresolved":
            allowed = ("review_required",)
        elif self.unit == "year":
            allowed = ("fortnightly", "lump_sum", "review_required")
        elif self.unit == "week":
            allowed = ("per_unit", "minimum", "maximum", "deduction")
        elif self.unit in {
            "night",
            "night_or_part_day",
            "day_or_night",
            "day_and_night",
        }:
            allowed = ("per_duty",)
        else:
            allowed = ("per_unit",)
        if self.payment_basis not in allowed:
            msg = "Published allowance payment basis must match its quoted unit"
            raise ValueError(msg)
        return self


class PublishedAllowanceSchedule(BaseModel):
    """A printed grid with one shared date axis."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schedule_id: str = Field(pattern=r"\S")
    columns: tuple[PublishedAllowanceDate, ...] = Field(min_length=1)
    rates: tuple[PublishedAllowanceRate, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def check_grid(self) -> Self:
        """Keep one amount per ordered effective-date column."""
        dates = [column.trigger_on for column in self.columns]
        if dates != sorted(set(dates)):
            msg = "Published allowance dates must be distinct and increasing"
            raise ValueError(msg)
        if any(len(row.amounts_aud) != len(dates) for row in self.rates):
            msg = "Published allowance rates must match the date columns"
            raise ValueError(msg)
        for row in self.rates:
            example = row.annual_example
            if example is None:
                continue
            if (
                row.unit != "unresolved"
                or example.allowance_id != row.allowance_id
                or example.trigger_on not in dates
            ):
                msg = "Expected an annual example for an unresolved column"
                raise ValueError(msg)
            index = dates.index(example.trigger_on)
            column = self.columns[index]
            if column.comparison_only or column.date_basis != "calendar":
                msg = "An annual example needs a usable calendar column"
                raise ValueError(msg)
            example.check_amount(Decimal(row.amounts_aud[index]))
        return self


class PublishedAllowanceCandidates(BaseModel):
    """Exact printed schedules and unresolved cross-references for one edition."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    status: Literal["candidate"] = "candidate"
    source_id: str = Field(pattern=r"\S")
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    schedules: tuple[PublishedAllowanceSchedule, ...] = Field(min_length=1)
    gaps: tuple[CandidateGap, ...] = ()

    @model_validator(mode="after")
    def check_identities(self) -> Self:
        """Reject ambiguous schedule, rate and unresolved references."""
        schedules = [table.schedule_id.casefold() for table in self.schedules]
        allowances = [
            row.allowance_id.casefold()
            for table in self.schedules
            for row in table.rates
        ]
        allowances.extend(gap.condition_id.casefold() for gap in self.gaps)
        unique_schedules = len(set(schedules)) == len(schedules)
        if not unique_schedules or len(set(allowances)) != len(allowances):
            msg = "Published allowance schedule and rate identities must be unique"
            raise ValueError(msg)
        return self

    def sha256(self) -> str:
        """Fingerprint the edition, schedules, amounts and gaps together."""
        return sha256(self.model_dump_json().encode()).hexdigest()

    def check_sources(self, sources: SourceRegistry) -> None:
        """Bind the allowance schedule to its exact held primary edition."""
        examples = (
            (rate.annual_example.source_id, rate.annual_example.source_sha256)
            for table in self.schedules
            for rate in table.rates
            if rate.annual_example is not None
        )
        _check_published_sources(
            ((self.source_id, self.source_sha256), *examples),
            sources,
        )


def _allowance_start_evidence(  # noqa: PLR0913 - Check the selected cell against the supplied review.
    grid: PublishedAllowanceCandidates,
    allowance_id: str,
    column: PublishedAllowanceDate,
    *,
    period: tuple[date, date],
    known_from: date,
    sources: SourceRegistry,
    pay_period_review: ReviewedAllowanceStart | None,
    first_full: tuple[FirstFullPeriodRule, PeriodCalendar] | None,
) -> str:
    start, end = period
    if first_full is not None:
        rule, calendar = first_full
        rule = FirstFullPeriodRule.model_validate(rule.model_dump())
        zone = ZoneInfo(rule.timezone)
        trigger = rule.trigger_at.astimezone(zone)
        if (
            pay_period_review is not None
            or column.date_basis != "first_full_pay_period"
            or rule.rule_id != allowance_id
            or rule.source_id != grid.source_id
            or rule.source_sha256 != grid.source_sha256
            or trigger.date() != column.trigger_on
            or trigger.time() != time.min
        ):
            msg = "The full pay period rule must match the allowance and local date"
            raise ValueError(msg)
        resolved = first_full_period(rule, calendar, sources)
        until = resolved.ends_at.astimezone(zone)
        if (
            resolved.starts_at.astimezone(zone).time() != time.min
            or until.time() != time.min
        ):
            msg = "Date-only allowances require payroll-local midnight boundaries"
            raise ValueError(msg)
        if start < resolved.effective_date or end > until.date():
            msg = "The quote must fit the first complete period"
            raise ValueError(msg)
        if rule.retrospective and rule.retrospective.as_known_at > known_from:
            msg = "Retrospective knowledge postdates the allowance quote"
            raise ValueError(msg)
        source = next(s for s in sources.records if s.source_id == grid.source_id)
        source.require_published_by(known_from).require_retrieved_by(known_from)
        digest = sha256(resolved.model_dump_json().encode()).hexdigest()
        return (
            f". {rule.citation}. Period SHA-256 {digest}, grid SHA-256 {grid.sha256()}"
        )
    if column.date_basis == "first_pay_period" and pay_period_review is not None:
        review = ReviewedAllowanceStart.model_validate(pay_period_review.model_dump())
        if review.trigger_on != column.trigger_on:
            msg = "The reviewed trigger does not match the allowance column"
            raise ValueError(msg)
        review.check_boundary(
            allowance_id,
            grid.sha256(),
            column.trigger_on,
            start,
            known_from=known_from,
        )
        digest = sha256(review.model_dump_json().encode()).hexdigest()
        return f". Reviewed start {review.effective_on}, review SHA-256 {digest}"
    if column.date_basis != "calendar" or pay_period_review is not None:
        msg = "Expected a calendar date or a reviewed first-pay-period allowance"
        raise ValueError(msg)
    return ""


def _allowance_cell(
    grid: PublishedAllowanceCandidates,
    allowance_id: str,
    period: tuple[date, date],
    payment_bases: tuple[str, ...],
) -> tuple[PublishedAllowanceSchedule, PublishedAllowanceRate, int]:
    """Select a single non-comparison column for the entire half-open period."""
    start, end = period
    # Row IDs are unique across the edition and columns are strictly ordered.
    selected = next(
        (
            (table, rate, i)
            for table in grid.schedules
            for rate in table.rates
            if rate.allowance_id == allowance_id and rate.payment_basis in payment_bases
            for i, column in enumerate(table.columns)
            if not column.comparison_only
            and column.trigger_on <= start < end
            and (i + 1 == len(table.columns) or end <= table.columns[i + 1].trigger_on)
        ),
        None,
    )
    if selected is None:
        msg = "Expected one calendar or reviewed column covering the allowance"
        raise ValueError(msg)
    return selected


def published_allowance_quote(  # noqa: PLR0913 - Preserve existing keyword callers.
    grid: PublishedAllowanceCandidates,
    allowance_id: str,
    *,
    period: tuple[date, date],
    known_from: date,
    sources: SourceRegistry,
    pay_period_review: ReviewedAllowanceStart | None = None,
    first_full: tuple[FirstFullPeriodRule, PeriodCalendar] | None = None,
) -> UnitQuote:
    """Quote one calendar rate or a rate bound to its payroll evidence.

    Never carry a price into another column, infer a payroll boundary or
    convert annual payments to units. Retain the source grid for review.
    """
    grid = PublishedAllowanceCandidates.model_validate(grid.model_dump())
    grid.check_sources(sources)
    start, end = period
    table, rate, index = _allowance_cell(
        grid,
        allowance_id,
        period,
        ("per_unit", "per_duty"),
    )
    column = table.columns[index]
    evidence = _allowance_start_evidence(
        grid,
        allowance_id,
        column,
        period=period,
        known_from=known_from,
        sources=sources,
        pay_period_review=pay_period_review,
        first_full=first_full,
    )
    identity = ("allowance", grid.source_id, allowance_id, rate.unit, start.isoformat())
    return UnitQuote(
        quote_id=":".join(escape_identifier(part, safe="") for part in identity),
        component=allowance_id,
        unit=rate.unit,
        amount=Decimal(rate.amounts_aud[index]),
        starts_on=start,
        ends_on=end,
        known_from=known_from,
        source_id=grid.source_id,
        source_sha256=grid.source_sha256,
        citation=(
            f"{rate.label} ({rate.scope}), {rate.citation}. "
            f"{table.schedule_id}, {column.trigger_on}, "
            f"{rate.payment_basis}{evidence}"
        ),
        status="candidate",
    )


class ConditionCandidateSet(BaseModel):
    """One versioned intake with source-linked values and unresolved gaps."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    candidate_id: str = Field(pattern=r"\S")
    method_id: Literal["annual_salary_components_v1"] = "annual_salary_components_v1"
    jurisdiction: str = Field(pattern=r"\S")
    employer: str | None = Field(default=None, pattern=r"\S")
    classification: str | None = Field(default=None, pattern=r"\S")
    sources: SourceRegistry
    conditions: tuple[Condition, ...]
    gaps: tuple[CandidateGap, ...] = ()
    employment_basis: OptionalEmploymentBasis = None

    @model_validator(mode="after")
    def validate_intake(self) -> Self:
        """Keep source identity and unresolved gaps explicit in the draft."""
        identities = [item.condition_id for item in (*self.conditions, *self.gaps)]
        if len(set(identities)) != len(identities):
            msg = "Candidate condition identities must be unique"
            raise ValueError(msg)
        hashes = {record.source_id: record.sha256 for record in self.sources.records}
        for item in self.conditions:
            if item.status != "candidate":
                msg = "Condition intake requires candidate status"
                raise ValueError(msg)
            example = item.annual_example
            if (
                example is not None
                and hashes.get(example.source_id) != example.source_sha256
            ):
                msg = "Annual example requires its declared held source hash"
                raise ValueError(msg)
            if hashes.get(item.source_id) != item.source_sha256:
                msg = "Candidate value requires its declared held source hash"
                raise ValueError(msg)
        return self

    def sha256(self) -> str:
        """Fingerprint values, gaps and intake metadata together."""
        content = json.dumps(
            self.model_dump(mode="json"),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return sha256(content.encode("utf-8")).hexdigest()


def _local_fortnights(
    period: ResolvedPeriod,
    *,
    through_calendar: bool = False,
) -> tuple[date, date]:
    boundaries = (period.starts_at, period.ends_at)
    if through_calendar:
        supplied = period.calendar.boundaries
        first = supplied.index(period.starts_at)
        # A missing boundary around the trigger would delay the increase.
        if period.rule.trigger_at < period.starts_at:
            first -= 1
        boundaries = supplied[first:]
    zone = ZoneInfo(period.rule.timezone)
    for start, end in pairwise(stop.astimezone(zone) for stop in boundaries):
        if start.time() != time.min or end != start + timedelta(weeks=2):
            msg = "Expected a complete payroll-local fortnight starting at midnight"
            raise ValueError(msg)
    return period.effective_date, boundaries[-1].astimezone(zone).date()


class FortnightlySalaryBasis(BaseModel):
    """Reviewed full-time week and share of annual pay for a complete fortnight."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    full_time_minutes_per_week: int = Field(gt=0, le=7 * 24 * 60)
    annual_share: _AnnualShare | Literal["ten_weekdays"]
    sources: tuple[PayrollDivisorEvidence, ...] = Field(
        default=(),
        exclude_if=lambda refs: not refs,
    )
    citation: str = Field(pattern=r"\S")


def _salary_shares(
    basis: FortnightlySalaryBasis,
    start: date,
    end: date,
) -> Iterable[tuple[date, date, Fraction, str]]:
    """Split only on reviewed fortnight boundaries when the July year changes."""
    if isinstance(basis.annual_share, Fraction):
        yield start, end, basis.annual_share, str(basis.annual_share)
        return
    if not basis.sources:
        msg = "The ten-weekday calculation requires a divisor source"
        raise ValueError(msg)
    while start < end:
        july = date(start.year - int(start.month < JULY), JULY, 1)
        following = july.replace(year=july.year + 1)
        stop = min(end, following)
        if (stop - start).days % 14:
            msg = "Review a fortnight crossing the financial year separately"
            raise ValueError(msg)
        weekdays = sum(
            (july.weekday() + offset) % 7 < SATURDAY
            for offset in range((following - july).days)
        )
        yield start, stop, Fraction(10, weekdays), f"10/{weekdays} weekdays"
        start = stop


def _salary_basis_citation(
    batch: PublishedWageCandidates,
    wage_id: str,
    basis: FortnightlySalaryBasis,
) -> str:
    """Check the reviewed conversion against this row's published terms."""
    for row in batch.ordinary_hours:
        if row.basis != "full_time_ordinary" or wage_id not in row.wage_candidate_ids:
            continue
        if row.minutes_per_week != basis.full_time_minutes_per_week:
            msg = "The reviewed week conflicts with published full-time hours"
            raise ValueError(msg)
        if row.fortnightly_share is not None:
            if row.fortnightly_share != basis.annual_share:
                msg = "Conversion conflicts with the published fortnightly share"
                raise ValueError(msg)
            return f"{row.citation} {basis.citation}"
    return basis.citation


class CalendarSalaryRule(BaseModel):
    """A salary interval with a fixed or explicitly reviewed start."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    rule_id: str = Field(pattern=r"\S")
    wage_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    jurisdiction: str = Field(pattern=r"\S")
    employer: str = Field(pattern=r"\S")
    starts_on: date
    ends_on: date
    citation: str = Field(pattern=r"\S")
    reviewed: Literal[True]
    retrospective: RetrospectiveAuthority | None = None
    next_rule: FirstFullPeriodRule | None = None
    pay_period_review: ReviewedWageStart | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )


def _check_salary_start(
    wage: PublishedWageCandidate,
    rule: CalendarSalaryRule,
    sources: SourceRegistry,
) -> None:
    """Require a row-bound decision only for ambiguous first-period wording."""
    review = rule.pay_period_review
    if wage.date_basis != "first_pay_period":
        if wage.date_basis != "calendar" or review is not None:
            msg = "Expected a calendar salary without a pay-period review"
            raise ValueError(msg)
        return
    if review is None:
        msg = "A first pay period salary requires a pay-period review"
        raise ValueError(msg)
    review.check_boundary(
        wage.candidate_id,
        wage.sha256(),
        wage.trigger_on,
        rule.starts_on,
        rule.retrospective.as_known_at if rule.retrospective else review.reviewed_on,
    )
    source = next(r for r in sources.records if r.source_id == wage.source_id)
    source.require_published_by(review.reviewed_on).require_retrieved_by(
        review.reviewed_on,
    )


def _calendar_salary_scope(
    wage: PublishedWageCandidate,
    rule: CalendarSalaryRule,
    sources: SourceRegistry,
) -> None:
    """Check the printed row and any earlier service before pricing it."""
    start, end = rule.starts_on, rule.ends_on
    _check_salary_start(wage, rule, sources)
    if rule.wage_sha256 != wage.sha256() or not wage.trigger_on <= start < end:
        msg = "Expected the matching calendar salary and a valid interval"
        raise ValueError(msg)
    authority = rule.retrospective
    days = {start, end - timedelta(days=1)}
    if authority is not None:
        known = authority.known_from
        if start < known and (
            start < authority.entitlement_from
            or min(end, known) > authority.entitlement_to
        ):
            msg = "Date outside reviewed retrospective entitlement interval"
            raise ValueError(msg)
        days = {known, *(day for day in days if day >= known)}
    for day in days:
        record = sources.require_applicable(
            wage.source_id,
            day,
            rule.jurisdiction,
            rule.employer,
            wage.classification,
        )
        if authority is not None:
            record.require_published_by(authority.known_from)
            record.require_retrieved_by(authority.as_known_at)


def _calendar_salary_digest(
    rule: CalendarSalaryRule,
    calendar: PeriodCalendar | None,
    competing: list[PublishedWageCandidate],
    sources: SourceRegistry,
) -> str:
    """Require a resolved increase if an interval extends past its trigger."""
    digest = sha256(rule.model_dump_json().encode())
    increase = rule.next_rule
    if not competing and increase is None and calendar is None:
        return digest.hexdigest()
    if len(competing) != 1 or competing[0].date_basis != "first_full_pay_period":
        msg = "Unexpected calendar evidence or competing salary rows"
        raise ValueError(msg)
    if (
        calendar is None
        or increase is None
        or increase.rule_id != competing[0].candidate_id
        or increase.jurisdiction != rule.jurisdiction
        or increase.employer != rule.employer
        or "year" not in competing[0].amounts_aud
    ):
        msg = "Supply a matching next increase and payroll calendar"
        raise ValueError(msg)
    if increase.retrospective and (
        not rule.retrospective
        or increase.retrospective.as_known_at != rule.retrospective.as_known_at
    ):
        msg = "The next increase requires the same retrospective knowledge date"
        raise ValueError(msg)
    period = _first_wage_period(competing[0], increase, calendar, sources)
    change, _ = _local_fortnights(period, through_calendar=True)
    if rule.ends_on > change:
        msg = "The calendar salary extends beyond the next increase"
        raise ValueError(msg)
    digest.update(period.model_dump_json().encode())
    return digest.hexdigest()


def _other_salary_rows(
    batch: PublishedWageCandidates,
    wage: PublishedWageCandidate,
    end: date,
) -> list[PublishedWageCandidate]:
    """Check the table limit and find subsequent or conflicting triggers."""
    if wage.last_published_day and wage.last_published_day < end - timedelta(days=1):
        msg = "The salary table ends before the last supplied boundary"
        raise ValueError(msg)
    return [
        r
        for r in batch.records
        if r.candidate_id != wage.candidate_id
        and r.source_id == wage.source_id
        and r.classification == wage.classification
        and wage.trigger_on <= r.trigger_on < end
    ]


def _salary_interval(
    batch: PublishedWageCandidates,
    wage: PublishedWageCandidate,
    rule: FirstFullPeriodRule | CalendarSalaryRule,
    calendar: PeriodCalendar | None,
    sources: SourceRegistry,
) -> tuple[date, date, str]:
    if isinstance(rule, CalendarSalaryRule):
        _calendar_salary_scope(wage, rule, sources)
        rows = _other_salary_rows(batch, wage, rule.ends_on)
        if any(row.trigger_on == wage.trigger_on for row in rows):
            msg = "A competing salary row has the same start date"
            raise ValueError(msg)
        digest = _calendar_salary_digest(rule, calendar, rows, sources)
        return rule.starts_on, rule.ends_on, digest
    if calendar is None:
        msg = "A first full pay period requires a calendar"
        raise ValueError(msg)
    period = _first_wage_period(wage, rule, calendar, sources)
    start, end = _local_fortnights(period, through_calendar=True)
    last_start = end - timedelta(weeks=2)
    if any(
        r.date_basis != "first_full_pay_period" or r.trigger_on <= last_start
        for r in _other_salary_rows(batch, wage, end)
    ):
        msg = "A competing salary row may apply within this calendar"
        raise ValueError(msg)
    return start, end, sha256(period.model_dump_json().encode()).hexdigest()


def fortnightly_salary_candidate(
    batch: PublishedWageCandidates,
    *,
    rule: FirstFullPeriodRule | CalendarSalaryRule,
    calendar: PeriodCalendar | None = None,
    sources: SourceRegistry,
    basis: FortnightlySalaryBasis,
) -> ConditionCandidateSet:
    """Apply a reviewed fortnightly conversion over the salary's dated interval."""
    # Nested allowance fractions have a JSON string representation.
    raw = batch.model_dump_json().encode()
    batch = PublishedWageCandidates.model_validate_json(raw)
    batch.check_sources(sources)
    if isinstance(rule, CalendarSalaryRule):
        rule = CalendarSalaryRule.model_validate(rule.model_dump())
        sources = SourceRegistry.model_validate(sources.model_dump())
    else:
        rule = FirstFullPeriodRule.model_validate(rule.model_dump())
    basis = FortnightlySalaryBasis.model_validate(dict(basis))
    wage = next((r for r in batch.records if r.candidate_id == rule.rule_id), None)
    if wage is None or "year" not in wage.amounts_aud:
        msg = "Expected a published annual salary matching the rule ID"
        raise ValueError(msg)
    if isinstance(rule, CalendarSalaryRule) and basis.annual_share == "ten_weekdays":
        msg = "A calendar salary requires a fixed fortnightly share"
        raise ValueError(msg)
    start, end, digest = _salary_interval(batch, wage, rule, calendar, sources)
    minutes = basis.full_time_minutes_per_week
    citation = _salary_basis_citation(batch, wage.candidate_id, basis)
    review = rule.pay_period_review if isinstance(rule, CalendarSalaryRule) else None
    if review:
        citation = (
            f"First pay period {review.effective_on}, reviewed {review.reviewed_on}. "
            f"{review.evidence} {citation}"
        )
    _check_published_sources(
        ((ref.source_id, ref.source_sha256) for ref in basis.sources),
        sources,
    )
    conditions: list[Condition] = []
    for left, right, share, factor in _salary_shares(basis, start, end):
        divisor = Fraction(2 * minutes, 60) / share
        conditions.append(
            Condition(
                condition_id=wage.candidate_id
                if left == start
                else f"{wage.candidate_id}:{left}",
                component="salary",
                kind="salary",
                unit="AUD/year",
                value=Decimal(wage.amounts_aud["year"]),
                effective_from=left,
                effective_to=right,
                source_id=wage.source_id,
                source_sha256=wage.source_sha256,
                citation=(
                    f"{wage.citation} Trigger {wage.trigger_on}, {rule.citation}. "
                    f"{citation} {minutes} minutes/week, {factor} "
                    f"of annual pay per fortnight. Period SHA-256 {digest}"
                ),
                pay_period_reviewed_on=review.reviewed_on if review else None,
                payroll_salary_divisor=PayrollSalaryDivisor(
                    numerator=divisor.numerator,
                    denominator=divisor.denominator,
                    sources=basis.sources,
                ),
                retrospective=rule.retrospective,
                status="candidate",
            ),
        )
    return ConditionCandidateSet(
        candidate_id=sha256(raw).hexdigest(),
        jurisdiction=rule.jurisdiction,
        employer=rule.employer,
        classification=wage.classification,
        sources=sources,
        conditions=tuple(conditions),
    )


def calendar_allowance_candidate(
    grid: PublishedAllowanceCandidates,
    allowance_id: str,
    *,
    period: tuple[date, date],
    scope: tuple[str, str, str],
    sources: SourceRegistry,
) -> ConditionCandidateSet:
    """Keep the annual amount for a calendar-dated payment or split segment.

    Supply jurisdiction, employer and classification in that order. The row ID
    is the component. Accrual, payment and any allocation require separate review.
    """
    grid = PublishedAllowanceCandidates.model_validate(grid.model_dump())
    grid.check_sources(sources)
    table, rate, index = _allowance_cell(
        grid,
        allowance_id,
        period,
        ("fortnightly", "review_required"),
    )
    column = table.columns[index]
    example = rate.annual_example
    if rate.payment_basis == "review_required" and (
        example is None or example.trigger_on != column.trigger_on
    ):
        msg = "No annual evidence for the selected column"
        raise ValueError(msg)
    if column.date_basis != "calendar":
        msg = "Expected a calendar allowance column"
        raise ValueError(msg)
    start, end = period
    jurisdiction, employer, classification = scope
    evidence = ""
    source_ids = [grid.source_id]
    if example is not None:
        source_ids.append(example.source_id)
        evidence = (
            f". Annual example from {example.source_id}, "
            f"{example.citation} ({example.payment_basis})"
        )
    for source_id in source_ids:
        for when in (start, end - timedelta(days=1)):
            sources.require_applicable(
                source_id,
                when,
                jurisdiction,
                employer,
                classification,
            )
    condition = Condition(
        condition_id=allowance_id,
        component=allowance_id,
        kind="fixed_annual",
        unit="AUD/year",
        value=Decimal(rate.amounts_aud[index]),
        effective_from=start,
        effective_to=end,
        source_id=grid.source_id,
        source_sha256=grid.source_sha256,
        citation=(
            f"{rate.label} ({rate.scope}), {rate.citation}. "
            f"{table.schedule_id}, {column.trigger_on}, {rate.payment_basis}{evidence}"
        ),
        annual_example=example,
        status="candidate",
    )
    return ConditionCandidateSet(
        candidate_id=grid.sha256(),
        jurisdiction=jurisdiction,
        employer=employer,
        classification=classification,
        sources=sources,
        conditions=(condition,),
        gaps=grid.gaps,
    )


def first_full_allowance_candidate(
    grid: PublishedAllowanceCandidates,
    *,
    component: str,
    rule: FirstFullPeriodRule,
    calendar: PeriodCalendar,
    sources: SourceRegistry,
) -> ConditionCandidateSet:
    """Carry one reviewed grid cell into the first complete fortnight.

    The reviewer names the allowance row in rule_id and supplies the scope,
    calendar and evidence. No pro-rating or eligibility inference occurs here.
    """
    grid = PublishedAllowanceCandidates.model_validate(grid.model_dump())
    grid.check_sources(sources)
    rule = FirstFullPeriodRule.model_validate(rule.model_dump())
    zone = ZoneInfo(rule.timezone)
    trigger = rule.trigger_at.astimezone(zone)
    if (
        rule.source_id != grid.source_id
        or rule.source_sha256 != grid.source_sha256
        or trigger.time() != time.min
    ):
        msg = "The allowance rule must match the source and local midnight"
        raise ValueError(msg)
    # Row IDs are unique across the edition. Dates are unique within a grid.
    selected = next(
        (
            (table, rate, amount)
            for table in grid.schedules
            for rate in table.rates
            if rate.allowance_id == rule.rule_id and rate.payment_basis == "fortnightly"
            for column, amount in zip(table.columns, rate.amounts_aud, strict=True)
            if column.trigger_on == trigger.date()
            and column.date_basis == "first_full_pay_period"
            and not column.comparison_only
        ),
        None,
    )
    if selected is None:
        msg = "No eligible annual allowance row and first-full-period column"
        raise ValueError(msg)
    table, rate, amount = selected
    period = first_full_period(rule, calendar, sources)
    start, end = _local_fortnights(period)
    # A later full-period trigger starts no earlier than the next boundary,
    # unless it falls on or before this start. Other triggers need review.
    if any(
        not col.comparison_only
        and trigger.date() < col.trigger_on < end
        and (col.date_basis != "first_full_pay_period" or col.trigger_on <= start)
        for col in table.columns
    ):
        msg = "A later column also applies in the selected fortnight"
        raise ValueError(msg)
    digest = sha256(period.model_dump_json().encode()).hexdigest()
    condition = Condition(
        condition_id=rate.allowance_id,
        component=component,
        kind="fixed_annual",
        unit="AUD/year",
        value=Decimal(amount),
        effective_from=start,
        effective_to=end,
        source_id=grid.source_id,
        source_sha256=grid.source_sha256,
        citation=(
            f"{rate.label} ({rate.scope}), {rate.citation}. "
            f"Trigger {trigger.date()}, {rule.citation}. Period SHA-256 {digest}"
        ),
        retrospective=rule.retrospective,
        status="candidate",
    )
    return ConditionCandidateSet(
        candidate_id=grid.sha256(),
        jurisdiction=rule.jurisdiction,
        employer=rule.employer,
        classification=rule.classification,
        sources=sources,
        conditions=(condition,),
        gaps=grid.gaps,
    )


class CandidateDecision(BaseModel):
    """An explicit disposition and its review evidence."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    condition_id: str = Field(pattern=r"\S")
    accepted: bool
    evidence: str = Field(pattern=r"\S")


class CandidateReview(BaseModel):
    """Bind all review decisions to a candidate fingerprint and release identity."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    candidate_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    release_id: str = Field(pattern=r"\S")
    knowledge_date: date
    decisions: tuple[CandidateDecision, ...]


def build_condition_subset(
    candidates: ConditionCandidateSet,
    review: CandidateReview,
) -> tuple[ConditionRelease, ReleasePin]:
    """Build a replayable release using the existing source and overlap checks."""
    candidates = ConditionCandidateSet.model_validate(candidates.model_dump())
    review = CandidateReview.model_validate(review.model_dump())
    if review.candidate_sha256 != candidates.sha256():
        msg = "Review candidate hash does not match the intake"
        raise ValueError(msg)
    by_id = {decision.condition_id: decision for decision in review.decisions}
    expected = {
        item.condition_id for item in (*candidates.conditions, *candidates.gaps)
    }
    if by_id.keys() != expected or len(by_id) != len(review.decisions):
        msg = "Each candidate and gap requires exactly one review decision"
        raise ValueError(msg)
    if any(by_id[gap.condition_id].accepted for gap in candidates.gaps):
        msg = "Cannot accept an unresolved condition gap"
        raise ValueError(msg)
    if candidates.employer is None or candidates.classification is None:
        msg = "An accepted release requires an explicit employer and classification"
        raise ValueError(msg)
    conditions = tuple(
        Condition.model_validate(item.model_dump() | {"status": "accepted"})
        for item in candidates.conditions
        if by_id[item.condition_id].accepted
    )
    if not conditions:
        msg = "A condition release requires at least one accepted record"
        raise ValueError(msg)
    release = ConditionRelease(
        release_id=review.release_id,
        method_id=candidates.method_id,
        jurisdiction=candidates.jurisdiction,
        employer=candidates.employer,
        classification=candidates.classification,
        as_known_at=review.knowledge_date,
        sources=candidates.sources,
        conditions=conditions,
        employment_basis=candidates.employment_basis,
    )
    return release, ReleasePin(
        release_id=release.release_id,
        release_sha256=release_sha256(release),
        knowledge_date=review.knowledge_date,
    )
