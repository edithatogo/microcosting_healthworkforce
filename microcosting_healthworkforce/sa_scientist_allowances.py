# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reviewed SA scientist meals and rostered holidays, November 2025 edition."""

from calendar import SATURDAY
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import Field

from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.overtime_intervals import duty_cuts, holiday_at
from microcosting_healthworkforce.sa_scientist_overtime import (
    check_scientist_day_window,
    scientist_rates,
)
from microcosting_healthworkforce.started_units import ExposureInterval
from microcosting_healthworkforce.unit_quotes import QuoteModel
lazy from microcosting_healthworkforce.capped_overtime import PayrollBasisReview
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar
lazy from microcosting_healthworkforce.started_units import StartedUnitWindow

_ZONE = ZoneInfo("Australia/Adelaide")
_TRIGGER = timedelta(hours=2)
_MEAL_CENTS = {"evening": 1900, "other": 1330}  # 5.3.1.1 and 5.3.1.3, PDF p. 8


class ScientistMeal(ExposureInterval):
    """One necessary meal away from home, with the employer's actual charge in cents."""

    trigger: Literal["directed_early", "directed_late", "directed_exceptional"]
    kind: Literal["evening", "other"]
    employer_charge_cents: int | None = Field(ge=0)
    necessary_away_evidence: str
    normal_special_duty: bool | None = None


@dataclass(frozen=True)
class MealPayment:
    """Keep the applicable rate even when a free or subsidised meal reduces cash."""

    interval_id: str
    clause: str
    rate: Fraction
    amount: Fraction


def _special(when: datetime, calendar: HolidayCalendar) -> bool:
    return when.astimezone(_ZONE).weekday() >= SATURDAY or holiday_at(when, calendar)


def _check_meal_day(meal: ScientistMeal, calendar: HolidayCalendar) -> bool:
    """Reject partial coverage and require the weekend or holiday exclusion review."""
    if (
        meal.starts_at.astimezone(_ZONE).date()
        != (meal.ends_at - timedelta.resolution).astimezone(_ZONE).date()
    ):
        msg = "A meal must belong to a single local date"
        raise ValueError(msg)
    special = {_special(when, calendar) for when in duty_cuts(meal, calendar)[:-1]}
    if len(special) != 1:
        msg = "Review a meal crossing a partial holiday boundary separately"
        raise ValueError(msg)
    applies = True in special
    if (applies and meal.normal_special_duty is not False) or (
        not applies and meal.normal_special_duty is not None
    ):
        msg = "Only exceptional weekend or holiday duty passes the special day check"
        raise ValueError(msg)
    return applies


def _check_meal(
    meal: ScientistMeal,
    ordinary: list[ExposureInterval],
    work: list[ExposureInterval],
    calendar: HolidayCalendar,
) -> str:
    """Use actual arrival and departure, never rounded time or a recall minimum."""
    start, end = work[0].starts_at, work[-1].ends_at
    if not start <= meal.starts_at < meal.ends_at <= end:
        msg = "Require a meal within the reviewed duty"
        raise ValueError(msg)
    special = _check_meal_day(meal, calendar)
    if meal.trigger == "directed_exceptional":
        if not special or not any(
            a.ends_at <= meal.starts_at
            and meal.ends_at <= b.starts_at
            and _special(a.ends_at - timedelta.resolution, calendar)
            and _special(b.starts_at, calendar)
            for a, b in pairwise(work)
        ):
            msg = "Require additional weekend or holiday work around an unpaid meal gap"
            raise ValueError(msg)
        return "5.3.1.3"
    if not ordinary:
        msg = "Require the normal roster for an early or late meal"
        raise ValueError(msg)
    if meal.trigger == "directed_early":
        boundary = ordinary[0].starts_at
        qualifies = boundary - start >= _TRIGGER and meal.ends_at <= boundary
    else:
        boundary = ordinary[-1].ends_at
        qualifies = end - boundary >= _TRIGGER and meal.starts_at >= boundary
    if not qualifies:
        msg = "Require a meal on the side extended by at least two hours"
        raise ValueError(msg)
    return "5.3.1.1"


def scientist_meal_payments(
    meals: tuple[ScientistMeal, ...],
    ordinary: list[ExposureInterval],
    work: list[ExposureInterval],
    calendar: HolidayCalendar,
) -> tuple[MealPayment, ...]:
    """Add each reviewed meal once, applying clause 5.3.1.2 before summing."""
    ordered = sorted(meals, key=lambda m: m.starts_at)
    if len({m.interval_id.strip() for m in ordered}) != len(ordered) or any(
        a.ends_at > b.starts_at for a, b in pairwise(ordered)
    ):
        msg = "Reject duplicate or overlapping meals"
        raise ValueError(msg)
    rows: list[MealPayment] = []
    for meal in ordered:
        clause = _check_meal(meal, ordinary, work, calendar)
        cents = _MEAL_CENTS[meal.kind]
        charge = meal.employer_charge_cents
        paid = cents if charge is None else min(cents, charge)
        rows.append(
            MealPayment(
                meal.interval_id,
                clause,
                Fraction(cents, 100),
                Fraction(paid, 100),
            ),
        )
    return tuple(rows)


class AlternativeDay(QuoteModel):
    """Adjacent actual working dates and evidence for a later practicable day."""

    on: date
    previous_workday: date
    next_workday: date
    agreement: str
    delay_review: str | None = None

    def check(self, holiday: date) -> None:
        """Check the reviewed working-day sequence, including intervening weekends."""
        adjacent = self.on in (self.previous_workday, self.next_workday)
        if not self.previous_workday < holiday < self.next_workday or not (
            (adjacent and self.delay_review is None)
            or (self.on > self.next_workday and self.delay_review is not None)
        ):
            msg = "Check the adjacent workdays and any later alternative timing"
            raise ValueError(msg)


class SaScientistDayOff(QuoteModel):
    """One confirmed weekday public holiday on a seven-day worker's rostered day off."""

    window: StartedUnitWindow
    calendar: HolidayCalendar
    employment: Literal["full_time", "part_time"]
    scope: Literal["seven_day_active_duty_rostered_off"]
    usual_minutes: int = Field(gt=0, le=1440)
    review: str
    pay_basis: Literal["salary_only", "ordinary_components"] | None = None
    alternative: AlternativeDay | None = None
    payroll_basis_review: PayrollBasisReview | None = None


@dataclass(frozen=True)
class SaScientistDayOffCost:
    """Price the incremental benefit only, with no actual hours or holiday premium."""

    request: SaScientistDayOff
    usual_hours: Fraction
    hourly_rate: Fraction | None
    cash: Fraction
    alternative_days: int


def cost_sa_scientist_day_off(
    release: ConditionRelease,
    request: SaScientistDayOff,
) -> SaScientistDayOffCost:
    """Apply 6.4 to reviewed usual hours or record one agreed replacement day."""
    release = ConditionRelease.model_validate(release.model_dump())
    request = SaScientistDayOff.model_validate(request.model_dump())
    window = request.window
    check_scientist_day_window(
        release,
        window,
        request.calendar,
        expected=request.employment,
    )
    day = window.valued_on
    if (
        not window.no_exposure_confirmed
        or day.weekday() >= SATURDAY
        or day not in request.calendar.holidays
    ):
        msg = "Require a full weekday public holiday and confirmed rostered day off"
        raise ValueError(msg)
    if (request.pay_basis is None) == (request.alternative is None):
        msg = "Select exactly one cash basis or agreed alternative"
        raise ValueError(msg)
    rates = scientist_rates(release, window, request.payroll_basis_review)
    usual = Fraction(request.usual_minutes, 60)
    if request.alternative:
        request.alternative.check(day)
        return SaScientistDayOffCost(request, usual, None, Fraction(), 1)
    hourly = (
        rates.salary
        if request.pay_basis == "salary_only"
        else sum(rates.components.values(), Fraction())
    )
    return SaScientistDayOffCost(request, usual, hourly, usual * hourly, 0)
