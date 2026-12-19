# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""SA Medical Scientists Award, November 2025, reviewed daily overtime."""

from calendar import SATURDAY, SUNDAY
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import Field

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
lazy from microcosting_healthworkforce.started_units import (
    ExposureInterval,
    StartedUnitWindow,
)

_ZONE = ZoneInfo("Australia/Adelaide")
_SOURCE = "sa-medical-scientists-nov-2025"
_DIGEST = "faa30cedf6dd3f95dee4ae2dba54b02c51c7aa88d47242a44448f163b32c7624"
_EDITION_START = date(2025, 11, 6)
_MS1_MAX = 77712  # Schedule 4, PDF p. 38, sixth increment
_MS1 = {f"MS1 increment {n}" for n in range(1, 7)}
_MS2 = {f"MS2 increment {n}" for n in range(1, 5)} | {"MS2 Scientific Excellence"}
_HOUR = timedelta(hours=1)
_EXTENSION_MINUTES = 450  # Clause 6.2.12, PDF p. 14
_OVERTIME_TRIGGER = 8 * _HOUR
_FIRST = Decimal("1.5")
_DOUBLE = Decimal(2)
_HOLIDAY = Decimal("2.5")


class PartTimeTerms(QuoteModel):
    """Reviewed contract time and explicit treatment of the half-hour gap."""

    contract_minutes: int = Field(ge=0, le=_EXTENSION_MINUTES)
    overtime_from: Literal["after_7h30_if_over_8h", "after_8h"]
    agreement_evidence: str | None = None
    short_cash: Literal["retain_salary", "no_cash"] | None = None


class SaScientistDay(QuoteModel):
    """One complete day of eligible work. The window names the salary condition."""

    window: StartedUnitWindow
    calendar: HolidayCalendar
    scope: Literal[
        "authorised_full_time_no_recall_or_rest_override",
        "authorised_part_time_full_rate_no_recall_or_rest_override",
    ]
    settlement: Literal[
        "daily_cash",
        "time_off_holiday_actual",
        "time_off_holiday_rounded",
    ]
    rounding_multiplier: Decimal | None = None
    payroll_basis_review: PayrollBasisReview | None = None
    part_time: PartTimeTerms | None = Field(
        default=None,
        exclude_if=lambda v: v is None,
    )


@dataclass(frozen=True)
class PartTimeHours:
    """Disjoint parts of all actual work, before any rounding of cash."""

    contract_hours: Fraction
    extension_hours: Fraction
    ordinary_above_extension_hours: Fraction
    overtime_hours: Fraction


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
    part_time: Annotated[
        PartTimeHours | None,
        Field(exclude_if=lambda v: v is None),
    ] = None


def elapsed_hours(delta: timedelta) -> Fraction:
    """Return exact hours from elapsed UTC time."""
    return Fraction(delta // timedelta.resolution, _HOUR // timedelta.resolution)


def _eligible_appointment(
    release: ConditionRelease,
    day: date,
    expected: str | None = None,
) -> bool:
    return (
        release.jurisdiction == "SA"
        and release.classification in _MS1 | _MS2
        and release.employment_basis is not None
        and release.employment_basis.kind in {"full_time", "part_time"}
        and (expected is None or release.employment_basis.kind == expected)
        and day >= _EDITION_START
    )


def check_scientist_scope(
    release: ConditionRelease,
    window: StartedUnitWindow,
    calendar: HolidayCalendar,
    *,
    expected: Literal["full_time", "part_time"] = "full_time",
) -> None:
    """Verify scope and knowledge at a reviewed Adelaide valuation date."""
    day = window.valued_on
    if not _eligible_appointment(release, day, expected):
        label = expected.replace("_", "-")
        msg = f"Expected an SA {label} MS1 or MS2 pay point on a covered day"
        raise ValueError(msg)
    if (
        release.as_known_at is None
        or window.known_on > release.as_known_at
        or (window.input_kind == "observed_case_evidence" and window.known_on < day)
    ):
        msg = "Require one complete Adelaide day and known evidence under clause 6.2"
        raise ValueError(msg)
    calendar.check_scope(release, _ZONE.key)
    if not calendar.effective_from <= day < calendar.effective_to:
        msg = "Calendar must cover the overtime day"
        raise ValueError(msg)


def check_scientist_day_window(
    release: ConditionRelease,
    window: StartedUnitWindow,
    calendar: HolidayCalendar,
    *,
    expected: Literal["full_time", "part_time"],
) -> None:
    """Require a complete local day on the selected appointment and calendar."""
    check_scientist_scope(release, window, calendar, expected=expected)
    day = window.valued_on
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


def _validate_day(release: ConditionRelease, request: SaScientistDay) -> None:
    window = request.window
    part_time = (
        request.scope == "authorised_part_time_full_rate_no_recall_or_rest_override"
    )
    if part_time != (request.part_time is not None):
        msg = "Part-time terms must match the day scope"
        raise ValueError(msg)
    check_scientist_day_window(
        release,
        window,
        request.calendar,
        expected="part_time" if part_time else "full_time",
    )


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


def _ordinary_duration(terms: PartTimeTerms, actual: timedelta) -> timedelta:
    """Require more than eight hours before applying either overtime convention."""
    if timedelta(minutes=terms.contract_minutes) > actual:
        msg = "The contract hours worked exceed the submitted day"
        raise ValueError(msg)
    if actual <= _OVERTIME_TRIGGER:
        return actual
    if terms.agreement_evidence is None:
        msg = "Require part-time overtime agreement evidence for this day"
        raise ValueError(msg)
    return (
        _OVERTIME_TRIGGER
        if terms.overtime_from == "after_8h"
        else timedelta(minutes=_EXTENSION_MINUTES)
    )


def _part_time_hours(
    request: SaScientistDay,
    ordinary: timedelta,
    overtime: Fraction,
    cash: Fraction,
) -> PartTimeHours | None:
    """Reconcile actual time and require a decision on a sub-minimum cash tail."""
    terms = request.part_time
    if terms is None:
        return None
    short = request.settlement == "daily_cash" and overtime > 0 and not cash
    if short != (terms.short_cash is not None):
        msg = "Specify short_cash only for overtime below the cash minimum"
        raise ValueError(msg)
    contract = Fraction(terms.contract_minutes, 60)
    normal = elapsed_hours(ordinary)
    extension_end = min(normal, Fraction(_EXTENSION_MINUTES, 60))
    return PartTimeHours(
        contract,
        extension_end - contract,
        normal - extension_end,
        overtime,
    )


def _day_intervals(
    request: SaScientistDay,
) -> tuple[tuple[ExposureInterval, ...], tuple[ExposureInterval, ...]]:
    """Split actual work once at the part-time cutoff, preserving unpaid gaps."""
    intervals = request.window.checked_intervals()
    if request.part_time is None:
        return (), intervals
    actual = sum((i.ends_at - i.starts_at for i in intervals), timedelta())
    remaining = _ordinary_duration(request.part_time, actual)
    for index, duty in enumerate(intervals):
        duration = duty.ends_at - duty.starts_at
        if remaining >= duration:
            remaining -= duration
            continue
        if not remaining:
            return intervals[:index], intervals[index:]
        cut = duty.starts_at + remaining
        first = duty.model_copy(update={"ends_at": cut})
        last = duty.model_copy(update={"starts_at": cut})
        return (*intervals[:index], first), (last, *intervals[index + 1 :])
    return intervals, ()


def _worked(
    request: SaScientistDay,
    intervals: tuple[ExposureInterval, ...],
) -> dict[Decimal, timedelta]:
    """Split overtime at clock and holiday changes, advancing only on work."""
    day = request.window.valued_on
    noon = datetime.combine(day, time(12), tzinfo=_ZONE).astimezone(UTC)
    elapsed = timedelta()
    worked: dict[Decimal, timedelta] = {}
    for interval in intervals:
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


def scientist_salary(
    release: ConditionRelease,
    day: date,
) -> tuple[tuple[Condition, ...], dict[str, Fraction], Condition]:
    """Identify the active salary for one reviewed November 2025 appointment."""
    if not _eligible_appointment(release, day) or release.as_known_at is None:
        msg = "Require a dated SA MS1 or MS2 salary appointment"
        raise ValueError(msg)
    conditions, rates = price_validated_condition_hours(release, day, Fraction(1))
    salary = next(c for c in conditions if c.kind == "salary")
    if (
        salary.source_id != _SOURCE
        or salary.source_sha256 != _DIGEST
        or salary.value <= 0
        or (release.classification in _MS2) != (salary.value > _MS1_MAX)
    ):
        msg = "Verify the unbundled salary, pay point and November 2025 award edition"
        raise ValueError(msg)
    return conditions, rates, salary


def scientist_rates(
    release: ConditionRelease,
    window: StartedUnitWindow,
    review: PayrollBasisReview | None,
) -> ScientistRates:
    """Use the same reviewed divisor for counted salary and the MS1 maximum."""
    conditions, rates, salary = scientist_salary(release, window.valued_on)
    if salary.condition_id != window.quote_id:
        msg = "Verify the salary identity for this overtime window"
        raise ValueError(msg)
    check_capped_salary_basis(release, salary, review)
    rate = rates[salary.component]
    basis = (
        rate * _MS1_MAX / Fraction(salary.value)
        if release.classification in _MS2
        else rate
    )
    return ScientistRates(conditions, rates, rate, basis)


@dataclass(frozen=True)
class ScientistWork:
    """One checked partition and salary basis for the roster and daily ledgers."""

    day: SaScientistDay
    ordinary: tuple[ExposureInterval, ...]
    overtime: tuple[ExposureInterval, ...]
    rates: ScientistRates


def prepare_scientist_day(
    release: ConditionRelease,
    request: SaScientistDay,
) -> ScientistWork:
    """Check the scope, partition actual work and select the dated salary once."""
    _validate_day(release, request)
    regular, extra = _day_intervals(request)
    rates = scientist_rates(release, request.window, request.payroll_basis_review)
    return ScientistWork(request, regular, extra, rates)


def cost_sa_scientist_overtime(
    release: ConditionRelease,
    request: SaScientistDay,
) -> SaScientistCost:
    """Reconcile clause 6.2 overtime with the original straight-time ledger."""
    release = ConditionRelease.model_validate(release.model_dump())
    request = SaScientistDay.model_validate(request.model_dump())
    return price_scientist_day(prepare_scientist_day(release, request))


def price_scientist_day(work: ScientistWork) -> SaScientistCost:
    """Price the checked intervals after any whole-roster checks."""
    request, rates = work.day, work.rates
    ordinary = sum((i.ends_at - i.starts_at for i in work.ordinary), timedelta())
    worked = _worked(request, work.overtime)
    overtime = elapsed_hours(sum(worked.values(), timedelta()))
    hours = elapsed_hours(ordinary) + overtime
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
    split = _part_time_hours(request, ordinary, overtime, cash)
    adjustment = cash - overtime * rates.salary
    if request.part_time and request.part_time.short_cash == "retain_salary":
        adjustment = Fraction()
    total = sum(base.values(), adjustment)
    return SaScientistCost(
        request,
        rates.conditions,
        base,
        rates.basis,
        tuple(tiers),
        hours,
        overtime if leave else Fraction(),
        cash,
        adjustment,
        total,
        split,
    )
