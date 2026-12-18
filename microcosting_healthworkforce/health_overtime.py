# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""MA000027 clauses 25.2, 25.3 and 25.6 for reviewed cash overtime duties."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
lazy from datetime import date

from pydantic import AwareDatetime, Field

from microcosting_healthworkforce.numeric import nearest_nonnegative_units
from microcosting_healthworkforce.overtime_intervals import (
    FIRST_TIER_HOURS,
    check_calendar_source,
    duty_cuts,
    overtime_portions,
)
from microcosting_healthworkforce.started_units import TimedExposure
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar

_AWARD = "ma000027-official-award-source-20261201"
_DIGEST = "0a35755a0bd01020ff71218b29a7c10e6240a4b4cccfd53d0ae3c6967b5dff74"
_MINIMUM = timedelta(hours=2)
_BREAK = timedelta(hours=4)


class HealthDuty(TimedExposure):
    """One complete, separately eligible overtime duty including paid breaks."""

    duty_id: str
    kind: Literal["overtime", "recall_after_leaving"]
    left_at: AwareDatetime | None = None
    minimum_at: AwareDatetime | None = None
    break_review: str | None = None


class HealthOvertimeRequest(QuoteModel):
    """One appointment with an explicit separate-duty interpretation."""

    mode: Literal["health_overtime"] = "health_overtime"
    employment_type: Literal["full_time", "part_time", "casual"]
    duties: tuple[HealthDuty, ...] = Field(min_length=1)
    calendar: HolidayCalendar
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    grouping: Literal["separate_duties"]
    rate_basis: Literal["exact_multipliers", "published_hourly"]
    roster_review: str
    eligibility_verified: bool
    history_complete: bool

    def checked_duties(self) -> list[HealthDuty]:
        """Reject overlapping duties, artificial tier resets and unverified returns."""
        if not self.eligibility_verified or not self.history_complete:
            msg = "Require reviewed eligibility and complete duty history"
            raise ValueError(msg)
        if len({d.duty_id.strip() for d in self.duties}) != len(self.duties):
            msg = "Require unique duty IDs"
            raise ValueError(msg)
        ordered = sorted(self.duties, key=lambda d: d.starts_at)
        previous = None
        for duty in ordered:
            if previous is not None and previous >= duty.starts_at:
                msg = "Review overlaps and join contiguous overtime in the history"
                raise ValueError(msg)
            if duty.kind == "recall_after_leaving":
                left = duty.left_at.astimezone(UTC) if duty.left_at else None
                if (
                    left is None
                    or left >= duty.starts_at
                    or (previous is not None and left < previous)
                ):
                    msg = "Each recall requires a fresh departure before the return"
                    raise ValueError(msg)
            elif duty.left_at is not None:
                msg = "Supply a departure only for a recall"
                raise ValueError(msg)
            if duty.ends_at - duty.starts_at > _BREAK and not duty.break_review:
                msg = "Review paid breaks for overtime beyond four hours"
                raise ValueError(msg)
            previous = duty.ends_at
        return ordered


@dataclass(frozen=True)
class HealthOvertimeSegment:
    """Actual duty, separately allocated guarantee and inclusive wage units."""

    duty_id: str
    starts_at: datetime
    ends_at: datetime
    worked_hours: Fraction
    minimum_increment_hours: Fraction
    weighted_hours: Fraction


@dataclass(frozen=True)
class HealthOvertimeResult:
    """Ordered segments and matching dated rows for one exact price release."""

    request: HealthOvertimeRequest
    segments: tuple[HealthOvertimeSegment, ...]
    prices: UnitQuoteResult
    method_id: Literal["ma000027_cash_overtime_v1"] = "ma000027_cash_overtime_v1"


def _segments(
    request: HealthOvertimeRequest,
    duty: HealthDuty,
) -> list[HealthOvertimeSegment]:
    cuts = duty_cuts(duty, request.calendar)
    # The accepted column can change within one weekday.
    tier = timedelta(hours=FIRST_TIER_HOURS)
    if (
        request.rate_basis == "published_hourly"
        and duty.ends_at - duty.starts_at > tier
    ):
        cuts = sorted({*cuts, duty.starts_at + tier})
    minimum = _MINIMUM if duty.kind == "recall_after_leaving" else timedelta()
    # Clause 25.3 includes the casual loading before applying the overtime rate.
    factor = Fraction(5, 4) if request.employment_type == "casual" else Fraction(1)
    return [
        HealthOvertimeSegment(
            duty.duty_id,
            row.starts_at,
            row.ends_at,
            row.worked_hours,
            row.minimum_increment_hours,
            row.weighted_hours * factor,
        )
        for row in overtime_portions(cuts, request.calendar, minimum, duty.minimum_at)
    ]


def _hourly(release: UnitQuoteRelease, day: date, component: str) -> UnitQuote:
    price = next(
        (
            q
            for q in release.quotes
            if q.component == component
            and q.unit == "hour"
            and q.starts_on <= day < q.ends_on
        ),
        None,
    )
    if (
        price is None
        or (price.source_id, price.source_sha256) != (_AWARD, _DIGEST)
        or price.amount <= 0
    ):
        msg = f"Require a published {component} quote on {day}"
        raise ValueError(msg)
    return price


def _quantity(
    release: UnitQuoteRelease,
    request: HealthOvertimeRequest,
    row: HealthOvertimeSegment,
) -> QuoteQuantity:
    day = row.starts_at.astimezone(ZoneInfo(request.calendar.timezone)).date()
    if request.quantity_kind == "observed_use" and day > release.as_known_on:
        msg = "Observed duty exceeds the knowledge date"
        raise ValueError(msg)
    price = _hourly(release, day, "ma000027-minimum-hourly")
    units = row.weighted_hours
    if request.rate_basis == "published_hourly":
        units = row.worked_hours + row.minimum_increment_hours
        percent = row.weighted_hours * 100 / units
        printed = _hourly(release, day, f"ma000027-overtime-{percent}")
        cents = nearest_nonnegative_units(Fraction(price.amount) * percent, "half_up")
        if Fraction(printed.amount) * 100 != cents:
            msg = "The published overtime price disagrees with the minimum hourly rate"
            raise ValueError(msg)
        price = printed
    return QuoteQuantity(
        quantity_id=f"{row.duty_id}:{row.starts_at.isoformat()}",
        quote_id=price.quote_id,
        unit="hour",
        quantity=units,
        valued_on=day,
        quantity_kind="analyst_assumption",
        basis=request.roster_review,
    )


def price_health_overtime(
    release: UnitQuoteRelease,
    request: HealthOvertimeRequest,
) -> HealthOvertimeResult:
    """Price eligible overtime once without ordinary penalties or assumed travel."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = HealthOvertimeRequest.model_validate(request.model_dump())
    if request.rate_basis == "published_hourly" and request.employment_type == "casual":
        msg = "Use exact multipliers for casual overtime without a printed schedule"
        raise ValueError(msg)
    calendar = request.calendar
    if release.currency != "AUD" or not calendar.timezone.startswith("Australia/"):
        msg = "Require AUD and an Australian holiday calendar"
        raise ValueError(msg)
    try:
        ZoneInfo(calendar.timezone)
    except ZoneInfoNotFoundError as error:
        msg = "Require a known calendar timezone"
        raise ValueError(msg) from error
    check_calendar_source(release, calendar)
    segments = tuple(
        row for duty in request.checked_duties() for row in _segments(request, duty)
    )
    quantities = tuple(_quantity(release, request, row) for row in segments)
    return HealthOvertimeResult(request, segments, price_units(release, quantities))
