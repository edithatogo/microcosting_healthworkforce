# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NTPS Schedule 3 coverage and single-occurrence health duty prices."""

import re
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import BeforeValidator, Field, StrictBool, TypeAdapter, model_validator

from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    first_full_period,
)
from microcosting_healthworkforce.started_units import TimedExposure, started_unit_count
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

AGREEMENT = "nt-general-2025-2029-schedule-11"
AGREEMENT_SHA256 = "893ac4e32e5078581d40dca32bfa438efcedf2ebfb943c3e9f4fa24ec55616ec"
AUGUST_CHANGE = date(2026, 8, 13)

type Verified = Annotated[
    Literal[True],
    BeforeValidator(TypeAdapter(StrictBool).validate_python),
]


def check_august_calendar(calendar: PeriodCalendar, release: UnitQuoteRelease) -> None:
    """Reconcile the general agreement trigger with the printed 2026 boundary."""
    zone = ZoneInfo("Australia/Darwin")
    rule = FirstFullPeriodRule(
        rule_id="ntps-2026",
        jurisdiction=release.jurisdiction,
        employer=release.employer,
        classification=release.classification,
        timezone=zone.key,
        trigger_at=datetime(2026, 8, 10, tzinfo=zone),
        source_id=AGREEMENT,
        source_sha256=AGREEMENT_SHA256,
        citation="NTPS 35.3(b), Schedule 11 Part B",
        reviewed=True,
    )
    period = first_full_period(rule, calendar, release.sources)
    start = datetime.combine(AUGUST_CHANGE, time.min, tzinfo=zone)
    if period.starts_at != start or period.ends_at != start + timedelta(
        days=14,
    ):
        msg = "Reconcile the printed date with the first full fortnight"
        raise ValueError(msg)


class NTHealthScope(QuoteModel):
    """Reviewed Department of Health and union coverage for Schedule 3."""

    calendar: PeriodCalendar
    health_and_union_coverage_verified: Verified
    commencement_eligibility_verified: Verified

    def check_scope(self, release: UnitQuoteRelease) -> None:
        """Check the employer-scoped grade, jurisdiction and August effective date."""
        if release.jurisdiction != "NT" or release.currency != "AUD":
            msg = "Expected NT health duties in AUD"
            raise ValueError(msg)
        if not re.fullmatch(
            r"PH[2-9]|T[1-6]|P[1-3]|SP[12]|AO2",
            release.classification,
        ):
            msg = "Expected a Schedule 3 classification"
            raise ValueError(msg)
        check_august_calendar(self.calendar, release)


type _Key = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")]


class _Occurrence(QuoteModel):
    day: date = Field(ge=date(2026, 2, 6), lt=date(2027, 1, 1))


class _Body(_Occurrence):
    """Clause 8.7 requires the examining pathologist and a payment decision."""

    kind: Literal["body"]
    body_key: _Key
    role: Literal["post_mortem_assistant", "orderly", "clinical_photographer"]
    required_handling_verified: Verified
    pathologist_determination: str
    payment_approved: Verified


class _Examination(_Occurrence):
    """One examination under 8.8(a), even if both preparations were required."""

    kind: Literal["post_mortem"]
    examination_key: _Key
    preparation: Literal["before_examination", "burial_after_examination", "both"]
    required_preparation_verified: Verified
    non_assistant_verified: Verified
    cross_reference_review: str


class _Shift(_Occurrence):
    """One worked security mental health unit shift under 8.5."""

    kind: Literal["security_shift"]
    shift_key: _Key
    agency_orderly_verified: Verified
    required_security_unit_contact_verified: Verified


class _WindowDay(_Occurrence):
    """Clause 8.3(a) covers a day or part thereof."""

    kind: Literal["window_cleaning"]
    exterior_multistorey_cleaner_verified: Verified
    access: Literal["scaffold", "similar_device"]


_WEEK = timedelta(days=7)
_BAND_MM = 9000
_MICROS_PER_HOUR = 3_600_000_000
_SMALL_TEAM = 10


class _Week(_Occurrence):
    full_week_verified: Verified

    @model_validator(mode="after")
    def complete_week(self) -> Self:
        """Require a full seven-day period within a single rate column."""
        stop = self.day + _WEEK
        if stop > date(2027, 1, 1) or self.day < AUGUST_CHANGE < stop:
            msg = "Keep the whole week inside one reviewed 2026 rate period"
            raise ValueError(msg)
        return self


class _LeadingHand(_Week):
    kind: Literal["leading_hand"]
    employees: int = Field(ge=2)
    appointment_verified: Verified


class _Toxic(_Week):
    kind: Literal["toxic"]
    agency_decision: str
    required_outside_normal_duties: Verified


class _Hourly(_Occurrence):
    """One complete, independently reviewed grouping within a single local day."""

    intervals: tuple[TimedExposure, ...] = Field(min_length=1)
    grouping_evidence: str
    single_day_group_verified: Verified

    @model_validator(mode="after")
    def disjoint(self) -> Self:
        """Do not merge overlapping fragments or silently split local dates."""
        spans = sorted(self.intervals, key=lambda t: t.starts_at)
        midnight = datetime.combine(
            self.day,
            time.min,
            tzinfo=ZoneInfo("Australia/Darwin"),
        )
        if (
            spans[0].starts_at < midnight
            or spans[-1].ends_at > midnight + timedelta(days=1)
            or any(a.ends_at > b.starts_at for a, b in pairwise(spans))
        ):
            msg = "Require non-overlapping intervals within the selected Darwin day"
            raise ValueError(msg)
        return self

    def hours(self) -> Fraction:
        """Round only combined grease trap and behind-stove time under 8.3(c-d)."""
        elapsed = sum((i.ends_at - i.starts_at for i in self.intervals), timedelta())
        micros = elapsed // timedelta(microseconds=1)
        if isinstance(self, _Grease | _Stove):
            return Fraction(started_unit_count(micros, _MICROS_PER_HOUR))
        return Fraction(micros, _MICROS_PER_HOUR)


class _HighCleaning(_Hourly):
    kind: Literal["high_cleaning"]
    height_mm: int = Field(ge=_BAND_MM)
    no_window_entitlement_verified: Verified


class _Grease(_Hourly):
    kind: Literal["grease_trap"]
    required_cleaning_verified: Verified


class _Stove(_Hourly):
    kind: Literal["confined_space"]
    behind_stove_verified: Verified


class _DirtyWork(_Hourly):
    kind: Literal["dirty_work"]
    agency_decision: str
    outside_normal_duties_verified: Verified


type _Event = Annotated[
    _Body
    | _Examination
    | _Shift
    | _WindowDay
    | _LeadingHand
    | _Toxic
    | _HighCleaning
    | _Grease
    | _Stove
    | _DirtyWork,
    Field(discriminator="kind"),
]


class NTHealthEventsRequest(NTHealthScope):
    """One employee with reviewed, non-identifying occurrence keys and history."""

    mode: Literal["nt_health_events"]
    employee_key: _Key
    no_agency_override: Verified
    eligibility_evidence: str
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    prior_quantity_ids: tuple[str, ...]
    events: tuple[_Event, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def own_history(self) -> Self:
        """Reject unrelated or malformed prior occurrence IDs."""
        for previous in self.prior_quantity_ids:
            employee, _, item = previous.partition(":")
            group, _, key = item.partition(":")
            if employee != self.employee_key:
                msg = "Expected a prior health quantity for this employee"
                raise ValueError(msg)
            if group in {
                "day",
                "leading_hand",
                "toxic",
                "high_cleaning",
                "high_cleaning_extra",
                "grease_trap",
                "confined_space",
                "dirty_work",
            }:
                if date.fromisoformat(key).isoformat() != key:
                    msg = "Use a canonical local date in the prior quantity ID"
                    raise ValueError(msg)
            elif not re.fullmatch(
                r"(?:body|post_mortem|shift):[a-z0-9][a-z0-9_-]*",
                item,
                re.ASCII,
            ):
                msg = "Expected a prior health quantity for this employee"
                raise ValueError(msg)
        return self


# Schedule 11 Part B, PDF p. 243. Preserve the printed denominator per row.
_RATES = {
    "body": ("body", "44.00", "45.30"),
    "post_mortem": ("post_mortem", "17.30", "17.80"),
    "security_shift": ("shift", "6.63", "6.83"),
    "window_cleaning": ("day", "7.70", "7.93"),
    "leading_2_to_10": ("week", "46.90", "48.30"),
    "leading_over_10": ("week", "70.00", "72.10"),
    "toxic": ("week", "10.40", "10.70"),
    "high_cleaning": ("hour", "0.56", "0.58"),
    "high_cleaning_extra": ("hour", "0.56", "0.58"),
    "grease_trap": ("hour", "0.80", "0.82"),
    "confined_space": ("hour", "1.13", "1.16"),
    "dirty_work": ("hour", "0.80", "0.82"),
}


def _key(event: _Event, grade: str) -> str:
    """Keep one occurrence key across price changes and duties."""
    if isinstance(event, _Body):
        return event.body_key
    if isinstance(event, _Examination):
        return event.examination_key
    if isinstance(event, _Shift):
        if grade != "PH2":
            msg = "Expected PH2 for the security mental health shift"
            raise ValueError(msg)
        return event.shift_key
    return event.day.isoformat()


def _charges(event: _Event, grade: str) -> tuple[tuple[str, Fraction], ...]:
    """Select one weekly band or the initial and additional height quantities."""
    if isinstance(event, _LeadingHand):
        if grade != "PH2":
            msg = "An appointed Schedule 3 leading hand must be PH2"
            raise ValueError(msg)
        band = (
            "leading_2_to_10" if event.employees <= _SMALL_TEAM else "leading_over_10"
        )
        return ((band, Fraction(1)),)
    quantity = event.hours() if isinstance(event, _Hourly) else Fraction(1)
    initial = (event.kind, quantity)
    if isinstance(event, _HighCleaning) and event.height_mm > _BAND_MM:
        extra = started_unit_count(event.height_mm - _BAND_MM, _BAND_MM)
        return initial, ("high_cleaning_extra", quantity * extra)
    return (initial,)


def _check_interactions(event: _Event, prefix: str, seen: set[str]) -> None:
    """Compare local days and whole weeks across the request and supplied history."""
    if isinstance(event, _Week) and any(
        f"{prefix}:{event.kind}:{event.day + timedelta(days=n)}" in seen
        for n in range(1 - _WEEK.days, _WEEK.days)
    ):
        msg = "Same-duty weeks overlap for this employee"
        raise ValueError(msg)
    if isinstance(event, _HighCleaning | _WindowDay):
        others = (
            ("day",)
            if isinstance(event, _HighCleaning)
            else ("high_cleaning", "high_cleaning_extra")
        )
        if any(f"{prefix}:{label}:{event.day}" in seen for label in others):
            msg = "Separate window and high-cleaning alternatives"
            raise ValueError(msg)


def _price(release: UnitQuoteRelease, event: _Event, row: str) -> UnitQuote:
    unit, old, new = _RATES[row]
    last = (
        event.day + timedelta(days=_WEEK.days - 1)
        if isinstance(event, _Week)
        else event.day
    )
    price = Decimal(new if event.day >= AUGUST_CHANGE else old)
    component = "nt-2026-" + row.replace("_", "-")
    for q in release.quotes:
        if (
            q.component == component
            and q.source_id == AGREEMENT
            and q.source_sha256 == AGREEMENT_SHA256
            and q.unit == unit
            and q.amount == price
            and q.starts_on <= event.day <= last < q.ends_on
            and not q.starts_on < AUGUST_CHANGE < q.ends_on
        ):
            return q
    msg = "Expected a split, reviewed NT event quote for the selected day and unit"
    raise ValueError(msg)


def price_nt_health_events(
    release: UnitQuoteRelease,
    request: NTHealthEventsRequest,
) -> UnitQuoteResult:
    """Translate reviewed occurrences to exact units independently of salary."""
    request = NTHealthEventsRequest.model_validate(request.model_dump())
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request.check_scope(release)
    seen = set(request.prior_quantity_ids)
    quantities: list[QuoteQuantity] = []
    for event in request.events:
        source = release.sources.require_applicable(
            AGREEMENT,
            event.day,
            release.jurisdiction,
            release.employer,
            release.classification,
        )
        if source.authority != "primary" or source.sha256 != AGREEMENT_SHA256:
            msg = "Require the primary Schedule 3 agreement"
            raise ValueError(msg)
        _check_interactions(event, request.employee_key, seen)
        key = _key(event, release.classification)
        for row, quantity in _charges(event, release.classification):
            q = _price(release, event, row)
            label = q.unit
            if isinstance(event, _Week):
                label = event.kind
            elif isinstance(event, _Hourly):
                label = row
            identity = f"{request.employee_key}:{label}:{key}"
            if identity in seen:
                msg = "Health duty already counted for this employee"
                raise ValueError(msg)
            seen.add(identity)
            quantities.append(
                QuoteQuantity(
                    quantity_id=identity,
                    quote_id=q.quote_id,
                    unit=q.unit,
                    quantity=quantity,
                    valued_on=event.day,
                    quantity_kind=request.quantity_kind,
                    basis=request.eligibility_evidence,
                ),
            )
    return price_units(release, tuple(quantities))
