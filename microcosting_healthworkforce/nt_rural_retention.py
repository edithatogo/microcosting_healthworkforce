# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price reviewed NT medical rural and correctional allowance allocations."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, model_validator

from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_SOURCE_ID = "nt-medical-2026-schedule-1-2"
_DARWIN = ZoneInfo("Australia/Darwin")
_FORTNIGHT_DAYS = 14
_FORTNIGHT_OF_YEAR = Fraction(12, 313)

type RuralLevel = Literal[1, 2, 3]
type PayShare = Annotated[Fraction, Field(ge=0, le=1)]


class NTRuralServiceSpan(QuoteModel):
    """An interval of reviewed continuous service credited toward the milestone."""

    starts_on: date
    ends_on: date
    category: Literal["regional", "correctional", "other_credited"]

    @model_validator(mode="after")
    def nonempty(self) -> Self:
        """Require a nonempty half-open interval."""
        if self.ends_on <= self.starts_on:
            msg = "Credited service spans must be nonempty"
            raise ValueError(msg)
        return self


class NTRuralPortion(QuoteModel):
    """A distinct interval with a reviewed share of a full-time fortnight."""

    portion_id: str
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    full_time_share: PayShare
    activity: Literal[
        "regional",
        "darwin_corrections",
        "alice_springs_corrections",
        "other_corrections",
        "study_or_sabbatical_away",
        "other",
    ]
    level: RuralLevel | None = None

    @property
    def first_day(self) -> date:
        """Return the first Darwin payroll date affected."""
        return self.starts_at.astimezone(_DARWIN).date()

    @property
    def last_day(self) -> date:
        """Return the last included Darwin payroll date."""
        return (self.ends_at.astimezone(_DARWIN) - timedelta(microseconds=1)).date()

    @model_validator(mode="after")
    def allocation(self) -> Self:
        """Require dates and a level for reviewed regional eligibility."""
        if self.ends_at.astimezone(UTC) <= self.starts_at.astimezone(UTC):
            msg = "Allowance portions must be nonempty"
            raise ValueError(msg)
        if (self.activity == "regional") != (self.level is not None):
            msg = "Exactly the regional portions require an assessed rural level"
            raise ValueError(msg)
        return self


class NTRuralLumpSum(QuoteModel):
    """Reviewed payout share, including contracted hours and eligible service."""

    level: RuralLevel
    reviewed_share: PayShare
    correctional_exclusion: PayShare
    basis: str

    @property
    def payable_share(self) -> Fraction:
        """Apply the reviewed correctional exclusion to the nominal payout share."""
        return self.reviewed_share - self.correctional_exclusion

    @model_validator(mode="after")
    def valid_exclusion(self) -> Self:
        """Reject exclusions that exceed the reviewed payout basis."""
        if self.correctional_exclusion > self.reviewed_share:
            msg = "Correctional exclusion exceeds the reviewed lump-sum share"
            raise ValueError(msg)
        return self


class NTRuralRetentionRequest(QuoteModel):
    """One declared fortnight and the credited service and payment assessment."""

    mode: Literal["nt_rural_retention"]
    fortnight_starts_on: date
    retention_due_on: date
    protected_transition: bool
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    service: tuple[NTRuralServiceSpan, ...] = Field(min_length=1)
    portions: tuple[NTRuralPortion, ...] = Field(min_length=1)
    retention: NTRuralLumpSum | None = None
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    basis: str

    @model_validator(mode="after")
    def check_service(self) -> Self:
        """Require ordered continuous credit and a supported completion date."""
        if any(
            left.ends_on != right.starts_on for left, right in pairwise(self.service)
        ):
            msg = "Credited service requires ordered contiguous spans"
            raise ValueError(msg)
        first = self.service[0].starts_on
        if self.retention_due_on <= first:
            msg = "Retention due date must follow the start of qualifying service"
            raise ValueError(msg)
        if not self.protected_transition:
            last = monthrange(first.year + 1, first.month)[1]
            anniversary = first.replace(year=first.year + 1, day=min(first.day, last))
            latest = anniversary + timedelta(days=int(first.day > last))
            if not anniversary <= self.retention_due_on <= latest:
                msg = (
                    "Ordinary retention requires the reviewed twelve-month anniversary"
                )
                raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def check_fortnight(self) -> Self:
        """Conserve the reviewed period and require a decision for its lump sum."""
        end_day = self.fortnight_starts_on + timedelta(days=_FORTNIGHT_DAYS)
        start = datetime.combine(
            self.fortnight_starts_on,
            time.min,
            _DARWIN,
        ).astimezone(UTC)
        end = datetime.combine(end_day, time.min, _DARWIN).astimezone(UTC)
        windows = sorted(self.portions, key=lambda item: item.starts_at.astimezone(UTC))
        if windows[0].starts_at.astimezone(UTC) < start or any(
            part.ends_at.astimezone(UTC) > end for part in windows
        ):
            msg = "Allowance portions must be within the declared fortnight"
            raise ValueError(msg)
        if any(
            left.ends_at.astimezone(UTC) > right.starts_at.astimezone(UTC)
            for left, right in pairwise(windows)
        ):
            msg = "Allowance portions must not overlap"
            raise ValueError(msg)
        if (
            len({part.portion_id for part in windows}) != len(windows)
            or sum(part.full_time_share for part in windows) > 1
        ):
            msg = "Use distinct portions within one full-time fortnight's allocation"
            raise ValueError(msg)
        due_in_period = self.fortnight_starts_on <= self.retention_due_on < end_day
        if (self.retention is not None) != due_in_period:
            msg = "The due fortnight requires one reviewed lump-sum decision"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NTRuralPortionSelection:
    """Retained selection for every reviewed portion, including exclusions."""

    portion_id: str
    component: str | None


@dataclass(frozen=True)
class NTRuralRetentionResult:
    """Credited service and exact payable components with their input evidence."""

    request: NTRuralRetentionRequest
    service_days: int
    correctional_service_days: int
    selections: tuple[NTRuralPortionSelection, ...]
    prices: UnitQuoteResult


def _component(part: NTRuralPortion, due: date) -> str | None:
    if part.activity == "regional":
        if part.first_day < due <= part.last_day:
            msg = "Split regional allowance portions at the retention due date"
            raise ValueError(msg)
        stage = "attraction" if part.first_day < due else "combined"
        return f"rural-{stage}-level-{part.level}"
    return {
        "darwin_corrections": "correctional-darwin",
        "alice_springs_corrections": "correctional-alice-springs",
    }.get(part.activity)


def _quote_id(
    release: UnitQuoteRelease,
    component: str,
    unit: str,
    first: date,
    last: date,
) -> str:
    quote = next(
        (
            rate
            for rate in release.quotes
            if rate.component == component
            and rate.unit == unit
            and rate.source_id == _SOURCE_ID
            and rate.starts_on <= first <= last < rate.ends_on
        ),
        None,
    )
    if quote is None:
        msg = f"No Schedule 1.2 {unit} quote covers the whole portion for {component}"
        raise ValueError(msg)
    return quote.quote_id


def _require_authority(
    release: UnitQuoteRelease,
    request: NTRuralRetentionRequest,
    days: tuple[date, ...],
) -> date:
    if release.jurisdiction != "NT" or release.currency != "AUD":
        msg = "NT rural retention requires a scoped AUD release in NT"
        raise ValueError(msg)
    scope = ("NT", release.employer, release.classification)
    source = release.sources.require_applicable(_SOURCE_ID, min(days), *scope)
    release.sources.require_applicable(_SOURCE_ID, max(days), *scope)
    source.require_published_by(release.as_known_on).require_retrieved_by(
        release.as_known_on,
    )
    if source.effective_from is None or source.sha256 != request.source_sha256:
        msg = "NT rural retention requires its reviewed agreement edition"
        raise ValueError(msg)
    return source.effective_from


def _correctional_days(
    service: tuple[NTRuralServiceSpan, ...],
    start: date,
    end: date,
) -> int:
    return sum(
        max(0, (min(span.ends_on, end) - max(span.starts_on, start)).days)
        for span in service
        if span.category == "correctional"
    )


def _service_credit(
    request: NTRuralRetentionRequest,
    agreement_starts: date,
) -> tuple[int, int]:
    start = request.service[0].starts_on
    due = request.retention_due_on
    if request.protected_transition and not start < agreement_starts <= due:
        msg = (
            "Protected retention requires qualifying service at agreement commencement"
        )
        raise ValueError(msg)
    latest = max(part.last_day + timedelta(days=1) for part in request.portions)
    required_through = due if request.retention is not None else min(due, latest)
    if (
        min(part.first_day for part in request.portions) < start
        or request.service[-1].ends_on < required_through
    ):
        msg = "Credited service must cover the assessed interval up to the due date"
        raise ValueError(msg)
    credited_through = min(due, request.service[-1].ends_on)
    regional = any(
        span.category == "regional" and span.starts_on < credited_through
        for span in request.service
    )
    if required_through == due and not regional:
        msg = "Retention completion requires reviewed regional service"
        raise ValueError(msg)
    for part in request.portions:
        if (
            part.activity
            not in {
                "darwin_corrections",
                "alice_springs_corrections",
                "other_corrections",
            }
            or part.first_day >= due
        ):
            continue
        end = min(due, part.last_day + timedelta(days=1))
        if (
            _correctional_days(request.service, part.first_day, end)
            != (end - part.first_day).days
        ):
            msg = "Pre-due correctional duty must appear in the credited service"
            raise ValueError(msg)
    correctional_days = _correctional_days(request.service, start, credited_through)
    lump = request.retention
    if lump is not None and lump.correctional_exclusion and not correctional_days:
        msg = "Lump-sum correctional exclusion requires credited correctional service"
        raise ValueError(msg)
    return (credited_through - start).days, correctional_days


def price_nt_rural_retention(
    release: UnitQuoteRelease,
    request: NTRuralRetentionRequest,
) -> NTRuralRetentionResult:
    """Apply clauses 21.9, 31 and 32 to reviewed duty and service allocations."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTRuralRetentionRequest.model_validate_json(request.model_dump_json())
    days = tuple(
        day for part in request.portions for day in (part.first_day, part.last_day)
    )
    due = request.retention_due_on
    if request.retention is not None:
        days = (*days, due)
    service_days, correctional_days = _service_credit(
        request,
        _require_authority(release, request, days),
    )
    selections: list[NTRuralPortionSelection] = []
    quantities: list[QuoteQuantity] = []
    for part in request.portions:
        component = _component(part, due)
        selections.append(NTRuralPortionSelection(part.portion_id, component))
        if component is not None and part.full_time_share:
            quantities.append(
                QuoteQuantity(
                    quantity_id=part.portion_id,
                    quote_id=_quote_id(
                        release,
                        component,
                        "year",
                        part.first_day,
                        part.last_day,
                    ),
                    unit="year",
                    quantity=part.full_time_share * _FORTNIGHT_OF_YEAR,
                    valued_on=part.first_day,
                    quantity_kind=request.quantity_kind,
                    basis=request.basis,
                ),
            )
    lump = request.retention
    if lump is not None and lump.payable_share:
        component = f"rural-retention-level-{lump.level}"
        quantities.append(
            QuoteQuantity(
                quantity_id=f"retention-{due}",
                quote_id=_quote_id(release, component, "earned_lump_sum", due, due),
                unit="earned_lump_sum",
                quantity=lump.payable_share,
                valued_on=due,
                quantity_kind=request.quantity_kind,
                basis=lump.basis,
            ),
        )
    return NTRuralRetentionResult(
        request,
        service_days,
        correctional_days,
        tuple(selections),
        price_units(release, tuple(quantities)),
    )
