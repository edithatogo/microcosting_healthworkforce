# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile a reviewed SA scientist roster with daily overtime and unpaid breaks."""

from calendar import SATURDAY
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import Field

from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.overtime_intervals import duty_cuts, holiday_at
from microcosting_healthworkforce.sa_scientist_allowances import (
    MealPayment,
    ScientistMeal,
    scientist_meal_payments,
)
from microcosting_healthworkforce.sa_scientist_overtime import (
    SaScientistCost,
    SaScientistDay,
    ScientistRates,
    ScientistWork,
    elapsed_hours,
    prepare_scientist_day,
    price_scientist_day,
)
from microcosting_healthworkforce.unit_quotes import QuoteModel
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar
lazy from microcosting_healthworkforce.started_units import ExposureInterval

_ZONE = ZoneInfo("Australia/Adelaide")
_BREAK = timedelta(minutes=30)
_LIMIT = timedelta(hours=5)


class SaScientistDuty(QuoteModel):
    """One complete duty with reviewed unpaid gaps and no recall or rest override."""

    days: tuple[SaScientistDay, ...] = Field(min_length=1, max_length=2)
    ordinary: tuple[ExposureInterval, ...]
    roster: Literal["standard", "approved_shift", "overtime_only"]
    gaps: Literal["all_gaps_unpaid"]
    premium_method: Literal["calendar_first", "calendar_plus_shift"]
    review: str
    permanent_night: (
        Literal[
            "night_only",
            "over_four_weeks",
            "under_one_third_off",
            "employee_request",
        ]
        | None
    ) = None
    holiday_leave_agreement: str | None = None
    meals: tuple[ScientistMeal, ...] = Field(default=(), exclude_if=lambda v: not v)


@dataclass(frozen=True)
class OrdinaryPortion:
    """Keep dated straight-time amounts separate from additional percentages."""

    start: datetime
    end: datetime
    hours: Fraction
    salary_rate: Fraction
    base: Fraction
    shift_loading: Fraction
    calendar_loading: Fraction
    premium: Fraction
    holiday_leave_hours: Fraction


@dataclass(frozen=True)
class SaScientistDutyCost:
    """One combined cost with the original daily overtime and break evidence."""

    request: SaScientistDuty
    days: tuple[SaScientistCost, ...]
    portions: tuple[OrdinaryPortion, ...]
    ordinary_hours: Fraction
    worked_hours: Fraction
    longest_restricted_hours: Fraction
    premium: Fraction
    time_off_hours: Fraction
    total: Fraction
    meals: Annotated[tuple[MealPayment, ...], Field(exclude_if=lambda v: not v)] = ()


def _timeline(
    request: SaScientistDuty,
    prepared: tuple[ScientistWork, ...],
) -> tuple[list[ExposureInterval], list[ExposureInterval]]:
    """Check a complete, consecutive timeline before combining payment types."""
    first = request.days[0]
    last = request.days[-1]
    if len(request.days) > 1 and (
        first.window.ends_at != last.window.starts_at
        or first.window.resource_id != last.window.resource_id
        or first.window.window_id == last.window.window_id
        or first.calendar != last.calendar
    ):
        msg = "Require consecutive windows, one worker and one calendar"
        raise ValueError(msg)
    if first.part_time and request.ordinary:
        msg = "A part-time day already contains the ordinary work"
        raise ValueError(msg)
    if len({v.interval_id for v in request.ordinary}) != len(request.ordinary):
        msg = "Require unique ordinary interval IDs"
        raise ValueError(msg)
    ordinary = list(request.ordinary)
    extra: list[ExposureInterval] = []
    for row in prepared:
        ordinary.extend(row.ordinary)
        extra.extend(row.overtime)
    ordinary.sort(key=lambda v: v.starts_at)
    work = sorted(ordinary + extra, key=lambda v: v.starts_at)
    if (
        not work
        or work[0].starts_at < first.window.starts_at
        or work[-1].ends_at > last.window.ends_at
        or work[0].starts_at >= first.window.ends_at
        or work[-1].ends_at <= last.window.starts_at
    ):
        msg = "Each declared date must cover work and all work must be covered"
        raise ValueError(msg)
    if any(a.ends_at > b.starts_at for a, b in pairwise(work)):
        msg = "Ordinary and overtime intervals must not overlap"
        raise ValueError(msg)
    if ordinary and any(
        ordinary[0].starts_at < v.starts_at < ordinary[-1].ends_at for v in extra
    ):
        msg = "Overtime inside the ordinary roster needs separate review"
        raise ValueError(msg)
    return ordinary, work


def _breaks(work: list[ExposureInterval], calendar: HolidayCalendar) -> Fraction:
    """Check each block touching weekend or holiday work without a midnight reset."""
    elapsed = longest = timedelta()
    restricted = False
    previous = work[0].starts_at
    for interval in work:
        if interval.starts_at - previous >= _BREAK:
            elapsed = timedelta()
            restricted = False
        elapsed += interval.ends_at - interval.starts_at
        previous = interval.ends_at
        restricted = restricted or any(
            t.astimezone(_ZONE).weekday() >= SATURDAY or holiday_at(t, calendar)
            for t in duty_cuts(interval, calendar)[:-1]
        )
        if restricted:
            longest = max(longest, elapsed)
    if longest > _LIMIT:
        msg = "Review over five hours without a 30-minute unpaid break"
        raise ValueError(msg)
    return elapsed_hours(longest)


def _check_roster(request: SaScientistDuty, ordinary: list[ExposureInterval]) -> None:
    """Require one ordinary roster, or an explicit overtime-only review."""
    if bool(ordinary) == (request.roster == "overtime_only"):
        msg = "The roster must match the supplied ordinary work"
        raise ValueError(msg)
    if not ordinary:
        return
    duration = sum((i.ends_at - i.starts_at for i in ordinary), timedelta())
    if not request.days[0].part_time and duration != timedelta(minutes=450):
        msg = "Require a complete 7.5-hour full-time ordinary shift"
        raise ValueError(msg)
    if request.roster == "standard":
        start = ordinary[0].starts_at.astimezone(_ZONE)
        end = ordinary[-1].ends_at.astimezone(_ZONE)
        if (
            start.weekday() >= SATURDAY
            or start.time() < time(8)
            or end.date() != start.date()
            or end.time() > time(19)
        ):
            msg = "Standard ordinary hours must be on weekdays within 08:00 to 19:00"
            raise ValueError(msg)
        if not any(
            _BREAK <= b.starts_at - a.ends_at <= 2 * _BREAK
            for a, b in pairwise(ordinary)
        ):
            msg = "Require a reviewed standard unpaid meal break of 30 to 60 minutes"
            raise ValueError(msg)


def _shift(request: SaScientistDuty, ordinary: list[ExposureInterval]) -> Fraction:
    """Determine one shift rate from the complete local roster, excluding overtime."""
    if request.roster == "approved_shift":
        start = ordinary[0].starts_at.astimezone(_ZONE)
        end = ordinary[-1].ends_at.astimezone(_ZONE)
        midnight = datetime.combine(start.date() + timedelta(days=1), time.min, _ZONE)
        if start.time() >= time(18) and midnight < end <= midnight + timedelta(hours=8):
            if request.permanent_night not in (None, "employee_request"):
                return Fraction(3, 10)
            return Fraction(3, 20)
        outside = start.weekday() >= SATURDAY or end > datetime.combine(
            start.date(),
            time(19),
            _ZONE,
        )
        if (
            not request.permanent_night
            and outside
            and start.time() >= time(12)
            and datetime.combine(start.date(), time(18), _ZONE) < end <= midnight
        ):
            return Fraction(3, 20)
    if request.permanent_night is not None:
        msg = "Permanent night evidence requires a complete approved night shift"
        raise ValueError(msg)
    return Fraction()


def _portions(
    request: SaScientistDuty,
    ordinary: list[ExposureInterval],
    rates: dict[date, ScientistRates],
) -> list[OrdinaryPortion]:
    """Price each calendar slice at its own uncapped salary."""
    calendar = request.days[0].calendar
    loading = _shift(request, ordinary)
    parts: list[OrdinaryPortion] = []
    for interval in ordinary:
        for a, b in pairwise(duty_cuts(interval, calendar)):
            local = a.astimezone(_ZONE)
            rate = rates[local.date()]
            hours = elapsed_hours(b - a)
            holiday = holiday_at(a, calendar)
            leave = holiday and request.holiday_leave_agreement is not None
            supplement = Fraction()
            if holiday and not leave:
                supplement = Fraction(3, 2)
            elif holiday or local.weekday() >= SATURDAY:
                supplement = Fraction(1, 2)
            shift = (
                Fraction()
                if supplement and request.premium_method == "calendar_first"
                else loading
            )
            parts.append(
                OrdinaryPortion(
                    a,
                    b,
                    hours,
                    rate.salary,
                    hours * sum(rate.components.values(), Fraction()),
                    shift,
                    supplement,
                    hours * rate.salary * (shift + supplement),
                    hours if leave else Fraction(),
                ),
            )
    if request.holiday_leave_agreement and not any(
        p.holiday_leave_hours for p in parts
    ):
        msg = "Require ordinary holiday work for the agreed holiday leave option"
        raise ValueError(msg)
    return parts


def cost_sa_scientist_duty(
    release: ConditionRelease,
    request: SaScientistDuty,
) -> SaScientistDutyCost:
    """Join ordinary and overtime ledgers and count every paid interval once."""
    release = ConditionRelease.model_validate(release.model_dump())
    request = SaScientistDuty.model_validate(request.model_dump())
    prepared = tuple(prepare_scientist_day(release, d) for d in request.days)
    ordinary, work = _timeline(request, prepared)
    _check_roster(request, ordinary)
    longest = _breaks(work, request.days[0].calendar)
    meals = scientist_meal_payments(
        request.meals,
        ordinary,
        work,
        request.days[0].calendar,
    )
    days = tuple(price_scientist_day(row) for row in prepared)
    rates = {row.day.window.valued_on: row.rates for row in prepared}
    parts = _portions(request, ordinary, rates)
    premium = sum((p.premium for p in parts), Fraction())
    leave = sum((p.holiday_leave_hours for p in parts), Fraction())
    total = sum((d.total for d in days), premium)
    # A part-time day has already charged every actual hour in its base.
    if request.ordinary:
        total += sum((p.base for p in parts), Fraction())
    return SaScientistDutyCost(
        request,
        days,
        tuple(parts),
        sum((p.hours for p in parts), Fraction()),
        sum((elapsed_hours(i.ends_at - i.starts_at) for i in work), Fraction()),
        longest,
        premium,
        sum((d.time_off_hours for d in days), leave),
        total + sum((meal.amount for meal in meals), Fraction()),
        meals,
    )
