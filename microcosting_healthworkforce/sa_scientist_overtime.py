# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""SA Medical Scientists Award, November 2025, reviewed daily overtime."""

from calendar import SATURDAY, SUNDAY
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from fractions import Fraction
from itertools import pairwise
from typing import Literal
from zoneinfo import ZoneInfo

from microcosting_healthworkforce.capped_overtime import (
    check_capped_salary_basis,
    quarter_hour_cash_duration,
)
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    price_validated_condition_hours,
)
from microcosting_healthworkforce.overtime_intervals import duty_cuts, holiday_at
from microcosting_healthworkforce.unit_quotes import QuoteModel
lazy from microcosting_healthworkforce.capped_overtime import PayrollBasisReview
lazy from microcosting_healthworkforce.conditions import Condition
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar
lazy from microcosting_healthworkforce.started_units import StartedUnitWindow

_ZONE = ZoneInfo("Australia/Adelaide")
_SOURCE = "sa-medical-scientists-nov-2025"
_DIGEST = "faa30cedf6dd3f95dee4ae2dba54b02c51c7aa88d47242a44448f163b32c7624"
_MS1_MAX = 77712  # Schedule 4, PDF p. 38, sixth increment
_MS1 = {f"MS1 increment {n}" for n in range(1, 7)}
_MS2 = {f"MS2 increment {n}" for n in range(1, 5)} | {"MS2 Scientific Excellence"}
_HOUR = timedelta(hours=1)
_FIRST = Decimal("1.5")
_DOUBLE = Decimal(2)
_HOLIDAY = Decimal("2.5")


class SaScientistDay(QuoteModel):
    """One complete day of eligible work. The window names the salary condition."""

    window: StartedUnitWindow
    calendar: HolidayCalendar
    scope: Literal["authorised_full_time_no_recall_or_rest_override"]
    settlement: Literal[
        "daily_cash",
        "time_off_holiday_actual",
        "time_off_holiday_rounded",
    ]
    rounding_multiplier: Decimal | None = None
    payroll_basis_review: PayrollBasisReview | None = None


@dataclass(frozen=True)
class ScientistTier:
    """Actual work assigned to a rate and the cash duration after allocation."""

    overtime_multiplier: Decimal
    cash_multiplier: Decimal
    worked_hours: Fraction
    payable_hours: Fraction
    cash: Fraction


@dataclass(frozen=True)
class SaScientistCost:
    """Base ledger and salary replacement for one reviewed date."""

    request: SaScientistDay
    conditions: tuple[Condition, ...]
    base_components: dict[str, Fraction]
    hourly_basis: Fraction
    tiers: tuple[ScientistTier, ...]
    worked_hours: Fraction
    time_off_hours: Fraction
    cash: Fraction
    salary_adjustment: Fraction
    total: Fraction


def elapsed_hours(delta: timedelta) -> Fraction:
    """Return exact hours from elapsed UTC time."""
    return Fraction(delta // timedelta.resolution, _HOUR // timedelta.resolution)


def check_scientist_scope(
    release: ConditionRelease,
    window: StartedUnitWindow,
    calendar: HolidayCalendar,
) -> None:
    """Verify scope and knowledge at a reviewed Adelaide valuation date."""
    day = window.valued_on
    if (
        release.jurisdiction != "SA"
        or release.employment_basis is None
        or release.employment_basis.kind != "full_time"
        or release.classification not in _MS1 | _MS2
    ):
        msg = "Expected an SA full-time MS1 or MS2 pay point"
        raise ValueError(msg)
    if (
        day < date(2025, 11, 6)
        or release.as_known_at is None
        or window.known_on > release.as_known_at
        or (window.input_kind == "observed_case_evidence" and window.known_on < day)
    ):
        msg = "Require one complete Adelaide day and known evidence under clause 6.2"
        raise ValueError(msg)
    calendar.check_scope(release, _ZONE.key)
    if not calendar.effective_from <= day < calendar.effective_to:
        msg = "Calendar must cover the overtime day"
        raise ValueError(msg)


def _validate_day(release: ConditionRelease, request: SaScientistDay) -> None:
    window = request.window
    day = window.valued_on
    check_scientist_scope(release, window, request.calendar)
    if window.starts_at != datetime.combine(
        day,
        time.min,
        tzinfo=_ZONE,
    ) or window.ends_at != datetime.combine(
        day + timedelta(days=1),
        time.min,
        tzinfo=_ZONE,
    ):
        msg = "Require one complete Adelaide day"
        raise ValueError(msg)


def scientist_multiplier(
    start: datetime,
    prior: timedelta,
    calendar: HolidayCalendar,
) -> Decimal:
    """Price one portion split at the daily threshold, noon and holiday edges."""
    local = start.astimezone(_ZONE)
    if holiday_at(start, calendar):
        return _HOLIDAY
    if (
        prior >= 3 * _HOUR
        or local.weekday() == SUNDAY
        or (local.weekday() == SATURDAY and local.time() >= time(12))
    ):
        return _DOUBLE
    return _FIRST


def _worked(request: SaScientistDay) -> dict[Decimal, timedelta]:
    """Split at clock and holiday changes, advancing the daily clock only on work."""
    day = request.window.valued_on
    noon = datetime.combine(day, time(12), tzinfo=_ZONE).astimezone(UTC)
    elapsed = timedelta()
    worked: dict[Decimal, timedelta] = {}
    for interval in request.window.checked_intervals():
        threshold = interval.starts_at + 3 * _HOUR - elapsed
        cuts = set(duty_cuts(interval, request.calendar))
        cuts.update(
            t for t in (threshold, noon) if interval.starts_at < t < interval.ends_at
        )
        for start, end in pairwise(sorted(cuts)):
            rate = scientist_multiplier(
                start,
                elapsed + (start - interval.starts_at),
                request.calendar,
            )
            worked[rate] = worked.get(rate, timedelta()) + (end - start)
        elapsed += interval.ends_at - interval.starts_at
    return worked


def _payable(
    worked: dict[Decimal, timedelta],
    request: SaScientistDay,
) -> dict[Decimal, timedelta]:
    """Round once per day. Require a reviewed rate for any mixed cash remainder."""
    selected = request.rounding_multiplier
    if request.settlement != "daily_cash":
        if selected is not None:
            msg = "Time off has no tier rounding allocation"
            raise ValueError(msg)
        holiday = worked.get(_HOLIDAY, timedelta())
        if request.settlement == "time_off_holiday_rounded":
            holiday = quarter_hour_cash_duration(holiday)
        return {_HOLIDAY: holiday}
    actual = sum(worked.values(), timedelta())
    paid = quarter_hour_cash_duration(actual)
    if paid == actual or not paid or len(worked) == 1:
        if selected is not None:
            msg = "No rounding allocation is needed"
            raise ValueError(msg)
        return worked if paid == actual else dict.fromkeys(worked, paid)
    if selected is None or selected not in worked or worked[selected] + paid < actual:
        msg = "Provide a valid rounding multiplier from the worked tiers"
        raise ValueError(msg)
    return worked | {selected: worked[selected] + paid - actual}


@dataclass(frozen=True)
class ScientistRates:
    """Reviewed straight-time components and capped salary for one pay point."""

    conditions: tuple[Condition, ...]
    components: dict[str, Fraction]
    salary: Fraction
    basis: Fraction


def scientist_rates(
    release: ConditionRelease,
    window: StartedUnitWindow,
    review: PayrollBasisReview | None,
) -> ScientistRates:
    """Use the same reviewed divisor for counted salary and the MS1 maximum."""
    conditions, rates = price_validated_condition_hours(
        release,
        window.valued_on,
        Fraction(1),
    )
    salary = next(c for c in conditions if c.kind == "salary")
    if (
        salary.condition_id != window.quote_id
        or salary.source_id != _SOURCE
        or salary.source_sha256 != _DIGEST
        or salary.value <= 0
        or (release.classification in _MS2) != (salary.value > _MS1_MAX)
    ):
        msg = "Verify the unbundled salary, pay point and November 2025 award edition"
        raise ValueError(msg)
    check_capped_salary_basis(release, salary, review)
    rate = rates[salary.component]
    basis = (
        rate * _MS1_MAX / Fraction(salary.value)
        if release.classification in _MS2
        else rate
    )
    return ScientistRates(conditions, rates, rate, basis)


def cost_sa_scientist_overtime(
    release: ConditionRelease,
    request: SaScientistDay,
) -> SaScientistCost:
    """Reconcile clause 6.2 overtime with the original straight-time ledger."""
    release = ConditionRelease.model_validate(release.model_dump())
    request = SaScientistDay.model_validate(request.model_dump())
    _validate_day(release, request)
    worked = _worked(request)
    hours = elapsed_hours(sum(worked.values(), timedelta()))
    rates = scientist_rates(release, request.window, request.payroll_basis_review)
    base = {name: amount * hours for name, amount in rates.components.items()}
    payable = _payable(worked, request)
    leave = request.settlement != "daily_cash"
    tiers: list[ScientistTier] = []
    for multiplier, actual in worked.items():
        paid = elapsed_hours(payable.get(multiplier, timedelta()))
        cash_rate = (
            multiplier
            if not leave
            else (_FIRST if multiplier == _HOLIDAY else Decimal(0))
        )
        tiers.append(
            ScientistTier(
                multiplier,
                cash_rate,
                elapsed_hours(actual),
                paid,
                paid * rates.basis * Fraction(cash_rate),
            ),
        )
    cash = sum((t.cash for t in tiers), Fraction())
    adjustment = cash - hours * rates.salary
    total = sum(base.values(), adjustment)
    return SaScientistCost(
        request,
        rates.conditions,
        base,
        rates.basis,
        tuple(tiers),
        hours,
        hours if leave else Fraction(),
        cash,
        adjustment,
        total,
    )
