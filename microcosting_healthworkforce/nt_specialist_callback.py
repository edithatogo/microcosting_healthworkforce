# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Cost reviewed NT medical overtime, standby, emergency duty and excess travel."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from heapq import heappop, heappush
from itertools import pairwise
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, model_validator

from microcosting_healthworkforce.recall_windows import uncovered_intervals
from microcosting_healthworkforce.started_units import ExposureInterval, TimedExposure
from microcosting_healthworkforce.unit_quotes import (
    NonnegativeQuantity,
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_SOURCE_ID = "nt-medical-2026-specialist-callback"
_SALARY_SOURCE_ID = "nt-medical-2026-schedule-1-1"
_DARWIN = ZoneInfo("Australia/Darwin")
_MINIMUM_HOURS = 3
_WEEKEND_START = 5
_MICROSECONDS_PER_HOUR = 3_600_000_000
_SALARY_YEAR_PER_HOUR = Fraction(6, 313 * 38)
_IMMEDIATE_ROSTER_FRACTION = Fraction(21, 100)
_EMERGENCY_RATE_MULTIPLIER = Fraction(2)
_EMERGENCY_MINIMUM_HOURS = Fraction(2)
_MINIMUM_DAILY_TRAVEL = Fraction(1, 2)
_MINIMUM_PERIOD_TRAVEL = Fraction(5, 2)
_MAXIMUM_DAILY_TRAVEL_CLAIM = Fraction(5)
_SPECIALIST_CLASSES = {
    *(f"SMO1.{point}" for point in range(1, 7)),
    *(f"SMO2.{point}" for point in range(1, 4)),
}
type OvertimeDuty = Literal[
    "continuous",
    "separate",
    "immediate_roster",
    "first_roster",
    "clinical_advice",
    "training",
]
_DUTY_MINIMUMS: dict[OvertimeDuty, int] = {
    "continuous": 0,
    "separate": 4,
    "immediate_roster": _MINIMUM_HOURS,
    "first_roster": _MINIMUM_HOURS,
    "clinical_advice": _MINIMUM_HOURS,
    "training": 0,
}
type EmergencyPeriodKind = Literal["outbound_travel", "work", "return_travel"]
_EMERGENCY_PERIOD_ORDER: dict[EmergencyPeriodKind, int] = {
    "outbound_travel": 0,
    "work": 1,
    "return_travel": 2,
}


def _require_distinct_components(salary: str, additions: tuple[str, ...]) -> None:
    components = (salary, *additions)
    if len(set(components)) != len(components) or any(
        not component.strip() for component in components
    ):
        msg = "Use distinct named annual overtime salary components"
        raise ValueError(msg)


class NTCallbackAttendance(QuoteModel):
    """One reviewed attendance with an actual overtime interval."""

    attendance_id: str
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def valid_bounds(self) -> Self:
        """Permit a required attendance that qualifies with zero work time."""
        if self.ends_at.astimezone(UTC) < self.starts_at.astimezone(UTC):
            msg = "Callback work cannot end before attendance starts"
            raise ValueError(msg)
        return self


class NTMedicalOvertimeAttendance(NTCallbackAttendance):
    """One approved attendance with its separately reviewed minimum eligibility."""

    duty: OvertimeDuty


class _NTAttendanceRequest[Mode: str, Attendance: NTCallbackAttendance](QuoteModel):
    mode: Mode
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    attendances: tuple[Attendance, ...] = Field(min_length=1)
    public_holidays: tuple[date, ...]
    continuous_comparator: Literal["actual_time", "one_minimum"]
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    basis: str

    @model_validator(mode="after")
    def check_sequence(self) -> Self:
        """Require separately assessed attendances in chronological order."""
        if len({item.attendance_id.strip() for item in self.attendances}) != len(
            self.attendances,
        ):
            msg = "Use a distinct identity for each callback attendance"
            raise ValueError(msg)
        if any(
            left.ends_at.astimezone(UTC) > right.starts_at.astimezone(UTC)
            for left, right in pairwise(self.attendances)
        ):
            msg = "Callback attendances must be ordered and must not overlap"
            raise ValueError(msg)
        return self


class NTCallbackRequest(
    _NTAttendanceRequest[Literal["nt_specialist_callback"], NTCallbackAttendance],
):
    """The complete reviewed specialist callback series and its comparator."""


class NTMedicalOvertimeRequest(
    _NTAttendanceRequest[Literal["nt_medical_overtime"], NTMedicalOvertimeAttendance],
):
    """Authorised salary-based overtime with approved inclusions and duty categories."""

    annual_salary_component: str
    annual_salary_additions: tuple[str, ...] = ()
    holds_or_acts_as_specialist: bool

    @model_validator(mode="after")
    def check_overtime_basis(self) -> Self:
        """Require distinct salary inputs and a separate series for training."""
        _require_distinct_components(
            self.annual_salary_component,
            self.annual_salary_additions,
        )
        duties = {attendance.duty for attendance in self.attendances}
        if "training" in duties and len(duties) != 1:
            msg = "Price approved single-time training as a separate series"
            raise ValueError(msg)
        if any(
            attendance.starts_at.astimezone(UTC) == attendance.ends_at.astimezone(UTC)
            and attendance.duty in {"continuous", "separate", "training"}
            for attendance in self.attendances
        ):
            msg = "Zero-work attendance requires reviewed restrictive duty"
            raise ValueError(msg)
        return self


class NTAdvicePeriod(ExposureInterval):
    """One directed roster period, including any number of telephone calls."""

    unit: Literal["night", "day_or_night"]
    quote_id: str
    calls: int = Field(ge=0)


class NTClinicalAdviceRequest(QuoteModel):
    """One reviewed telephone roster and its complete exceptional return series."""

    mode: Literal["nt_clinical_advice"]
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    approval_evidence: str
    periods: tuple[NTAdvicePeriod, ...] = Field(min_length=1)
    workplace_returns: NTMedicalOvertimeRequest | None

    @model_validator(mode="after")
    def check_periods(self) -> Self:
        """Bind each workplace attendance to a single directed restriction."""
        if len({p.interval_id.strip() for p in self.periods}) != len(
            self.periods,
        ) or any(a.ends_at > b.starts_at for a, b in pairwise(self.periods)):
            msg = "Require distinct, ordered and non-overlapping advice periods"
            raise ValueError(msg)
        returns = self.workplace_returns
        if returns is None:
            return self
        if (
            returns.source_sha256 != self.source_sha256
            or returns.quantity_kind != self.quantity_kind
        ):
            msg = "Advice and returns require the same agreement and quantity kind"
            raise ValueError(msg)
        for visit in returns.attendances:
            if visit.duty != "clinical_advice" or not any(
                p.starts_at <= visit.starts_at < p.ends_at
                and visit.ends_at <= p.ends_at
                for p in self.periods
            ):
                msg = "Require clinical advice returns within one restriction period"
                raise ValueError(msg)
        return self


class _NTMedicalDutyRequest[Mode: str](QuoteModel):
    mode: Mode
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    annual_salary_component: str
    annual_salary_additions: tuple[str, ...] = ()
    eligibility_verified: Literal[True]
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    basis: str

    @model_validator(mode="after")
    def check_salary_components(self) -> Self:
        """Keep the reviewed ordinary salary and its additions distinct."""
        _require_distinct_components(
            self.annual_salary_component,
            self.annual_salary_additions,
        )
        return self


class NTImmediateRosterRequest(_NTMedicalDutyRequest[Literal["nt_immediate_roster"]]):
    """One approved Immediate Roster period and its other paid intervals."""

    standby: TimedExposure
    other_paid_periods: tuple[ExposureInterval, ...] = ()

    @model_validator(mode="after")
    def check_payment_ids(self) -> Self:
        """Keep each payment's evidence independently identifiable."""
        if len({period.interval_id for period in self.other_paid_periods}) != len(
            self.other_paid_periods,
        ):
            msg = "Use distinct identities for other paid periods"
            raise ValueError(msg)
        return self


class NTEmergencyDutyPeriod(ExposureInterval):
    """One interval of actual emergency work or necessary travel."""

    kind: EmergencyPeriodKind


class NTEmergencyDutyRequest(_NTMedicalDutyRequest[Literal["nt_emergency_duty"]]):
    """One assessed clause 52 emergency, including necessary travel."""

    periods: tuple[NTEmergencyDutyPeriod, ...] = Field(min_length=1)
    minimum_valued_on: date

    @model_validator(mode="after")
    def check_periods(self) -> Self:
        """Require real, disjoint time and the reviewed local date of the floor."""
        if (
            len({period.interval_id for period in self.periods}) != len(self.periods)
            or not any(period.kind == "work" for period in self.periods)
            or any(
                left.ends_at > right.starts_at
                or _EMERGENCY_PERIOD_ORDER[left.kind]
                > _EMERGENCY_PERIOD_ORDER[right.kind]
                for left, right in pairwise(self.periods)
            )
        ):
            msg = "Supply distinct, ordered emergency work and necessary travel periods"
            raise ValueError(msg)
        if not any(
            period.starts_at.astimezone(_DARWIN).date()
            <= self.minimum_valued_on
            <= (period.ends_at - timedelta(microseconds=1)).astimezone(_DARWIN).date()
            for period in self.periods
        ):
            msg = (
                "Value the emergency minimum on a reviewed local date of eligible duty"
            )
            raise ValueError(msg)
        return self


class NTTravelDay(QuoteModel):
    """Reviewed Darwin-local on-duty travel, excess time and overlap on one day."""

    day: date
    on_duty_hours: NonnegativeQuantity
    excess_hours: NonnegativeQuantity
    already_paid_excess_hours: NonnegativeQuantity

    @model_validator(mode="after")
    def check_hours(self) -> Self:
        """Require nested quantities with no duplicate paid overlap."""
        if not (
            Fraction(self.already_paid_excess_hours)
            <= Fraction(self.excess_hours)
            <= Fraction(self.on_duty_hours)
        ):
            msg = "Paid travel must be within the excess hours and total on-duty travel"
            raise ValueError(msg)
        return self


class NTExcessTravelCashRequest(
    _NTMedicalDutyRequest[Literal["nt_excess_travel_cash"]],
):
    """One complete pay-period claim for the approved single-time cash alternative."""

    period_starts_on: date
    period_ends_on: date
    days: tuple[NTTravelDay, ...] = Field(min_length=1)
    history_complete: Literal[True]
    time_off_unavailable: Literal[True]

    @model_validator(mode="after")
    def check_period(self) -> Self:
        """Require distinct days in the reviewed half-open pay period."""
        dates = [entry.day for entry in self.days]
        if dates != sorted(set(dates)) or any(
            not self.period_starts_on <= day < self.period_ends_on for day in dates
        ):
            msg = "Use distinct ordered travel days within one reviewed pay period"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NTCallbackInterval:
    """Exact dated quote ledger and the highest rate used in the interval."""

    prices: UnitQuoteResult
    highest_hourly: Fraction


@dataclass(frozen=True)
class NTCallbackAttendanceCost:
    """The actual attendance cost and separate minimum before series limits."""

    attendance_id: str
    work: NTCallbackInterval
    minimum: Fraction


@dataclass(frozen=True)
class NTCallbackCeiling:
    """The reviewed continuous comparator for one contiguous attendance range."""

    from_attendance: str
    through_attendance: str
    continuous_work_cost: Fraction
    ceiling: Fraction


@dataclass(frozen=True)
class NTOvertimeSeries[Request]:
    """Actual work, standalone guarantees and the capped series total."""

    request: Request
    attendances: tuple[NTCallbackAttendanceCost, ...]
    gaps: tuple[NTCallbackInterval, ...]
    ceilings: tuple[NTCallbackCeiling, ...]
    actual: Fraction
    before_ceilings: Fraction
    payable: Fraction


@dataclass(frozen=True)
class NTCallbackResult(NTOvertimeSeries[NTCallbackRequest]):
    """Retain actual work, hypothetical gap prices and the resulting allowance."""

    request: NTCallbackRequest


@dataclass(frozen=True)
class NTMedicalOvertimeResult(NTOvertimeSeries[NTMedicalOvertimeRequest]):
    """Retain the dated salary inputs, valued hours, ceilings and exact payment."""

    request: NTMedicalOvertimeRequest


@dataclass(frozen=True)
class NTImmediateRosterResult:
    """Retain the original paid overlaps and the uncovered standby ledger."""

    request: NTImmediateRosterRequest
    eligible_periods: tuple[TimedExposure, ...]
    prices: UnitQuoteResult


@dataclass(frozen=True)
class NTEmergencyDutyResult:
    """Retain actual work and travel and the separate double-time minimum."""

    request: NTEmergencyDutyRequest
    actual: UnitQuoteResult
    minimum: UnitQuoteResult
    payable: Fraction


@dataclass(frozen=True)
class NTExcessTravelCashResult:
    """Keep actual on-duty travel, payable daily hours and the exact cash ledger."""

    request: NTExcessTravelCashRequest
    period_on_duty_hours: Fraction
    cash_hours_by_date: dict[date, Fraction]
    prices: UnitQuoteResult


def _multiplier(day: date, holidays: tuple[date, ...]) -> Fraction:
    if day in holidays:
        return Fraction(5, 2)
    return Fraction(2) if day.weekday() >= _WEEKEND_START else Fraction(3, 2)


type _AttendanceRequest = NTCallbackRequest | NTMedicalOvertimeRequest
type _SalaryDutyRequest = (
    NTImmediateRosterRequest | NTEmergencyDutyRequest | NTExcessTravelCashRequest
)


@dataclass(frozen=True)
class _NTPrices[Request: _AttendanceRequest | _SalaryDutyRequest]:
    release: UnitQuoteRelease
    request: Request

    def quote(
        self,
        day: date,
        component: str,
        unit: str,
        description: str,
        source_id: str | None = None,
    ) -> UnitQuote:
        quote = next(
            (
                rate
                for rate in self.release.quotes
                if rate.component == component
                and rate.unit == unit
                and rate.starts_on <= day < rate.ends_on
                and (
                    source_id is None
                    or (
                        rate.source_id == source_id
                        and rate.source_sha256 == self.request.source_sha256
                    )
                )
            ),
            None,
        )
        if quote is None:
            msg = f"Missing reviewed {description} quote for {component} on {day}"
            raise ValueError(msg)
        return quote

    def rate(self, day: date) -> tuple[tuple[UnitQuote, ...], Fraction]:
        """Select the equivalent quote units for one hour on the local day."""
        request = self.request
        if isinstance(request, NTCallbackRequest):
            component = f"specialist-callback-{self.release.classification.lower()}"
            quote = self.quote(
                day,
                component,
                "hour",
                "fixed hourly callback",
                _SOURCE_ID,
            )
            return (quote,), _multiplier(day, request.public_holidays)
        salary = self.quote(
            day,
            request.annual_salary_component,
            "year",
            "annual salary",
            _SALARY_SOURCE_ID,
        )
        additions = tuple(
            self.quote(day, component, "year", "annual salary addition")
            for component in request.annual_salary_additions
        )
        if isinstance(request, NTImmediateRosterRequest):
            penalty = _IMMEDIATE_ROSTER_FRACTION
        elif isinstance(request, NTEmergencyDutyRequest):
            penalty = _EMERGENCY_RATE_MULTIPLIER
        elif (
            isinstance(request, NTExcessTravelCashRequest)
            or request.attendances[0].duty == "training"  # ty: ignore[missing-attribute]
        ):
            penalty = Fraction(1)
        else:
            penalty = _multiplier(day, request.public_holidays)
        return (salary, *additions), _SALARY_YEAR_PER_HOUR * penalty

    def hours_on(
        self,
        day: date,
        identity: str,
        hours: Fraction,
    ) -> tuple[tuple[QuoteQuantity, ...], Fraction]:
        """Convert exact hours to each quote's unit at the applicable rate."""
        quotes, per_hour = self.rate(day)
        rows = tuple(
            QuoteQuantity(
                quantity_id=(
                    f"{identity}-{day}"
                    if len(quotes) == 1
                    else f"{identity}-{day}-{quote.quote_id}"
                ),
                quote_id=quote.quote_id,
                unit=quote.unit,
                quantity=hours * per_hour,
                valued_on=day,
                quantity_kind=self.request.quantity_kind,
                basis=self.request.basis,
            )
            for quote in quotes
        )
        return rows, sum(Fraction(q.amount) for q in quotes) * per_hour

    def interval_rows(
        self,
        start: datetime,
        end: datetime,
        identity: str,
    ) -> tuple[list[QuoteQuantity], Fraction]:
        """Split at Darwin midnight and price exact penalty-adjusted quantities."""
        left, right = start.astimezone(UTC), end.astimezone(UTC)
        quantities: list[QuoteQuantity] = []
        highest = Fraction(0)
        while left < right or not quantities:
            day = left.astimezone(_DARWIN).date()
            midnight = datetime.combine(day + timedelta(days=1), time.min, _DARWIN)
            stop = min(right, midnight.astimezone(UTC))
            duration = (stop - left) // timedelta(microseconds=1)
            rows, hourly = self.hours_on(
                day,
                identity,
                Fraction(duration, _MICROSECONDS_PER_HOUR),
            )
            quantities.extend(rows)
            highest = max(highest, hourly)
            left = stop
        return quantities, highest

    def interval(
        self,
        start: datetime,
        end: datetime,
        identity: str,
    ) -> NTCallbackInterval:
        """Price a callback or overtime span with its highest hourly rate."""
        quantities, highest = self.interval_rows(start, end, identity)
        return NTCallbackInterval(price_units(self.release, tuple(quantities)), highest)


type _IntervalPrice = Callable[[datetime, datetime, str], NTCallbackInterval]
# Inclusive attendance indices and longest minimum in hours -> cost and guarantee.
type _SpanPrice = Callable[[int, int, int], tuple[Fraction, Fraction]]


@dataclass(frozen=True)
class NTContinuousPricing:
    """Price actual intervals and uninterrupted spans on different clocks."""

    interval: _IntervalPrice
    span: _SpanPrice


def _reviewed_gaps(
    release: UnitQuoteRelease,
    visits: tuple[NTCallbackAttendance, ...],
    interval: _IntervalPrice,
) -> tuple[NTCallbackInterval, ...]:
    return tuple(
        interval(left.ends_at, right.starts_at, f"gap-{index}")
        if left.ends_at.astimezone(UTC) < right.starts_at.astimezone(UTC)
        else NTCallbackInterval(price_units(release, ()), Fraction(0))
        for index, (left, right) in enumerate(pairwise(visits))
    )


def _ceiling_weights(
    attendances: tuple[NTCallbackAttendanceCost, ...],
    gaps: tuple[NTCallbackInterval, ...],
    minimum_hours: tuple[int, ...],
    comparator: Literal["actual_time", "one_minimum"],
    reprice: _SpanPrice | None,
) -> tuple[tuple[NTCallbackCeiling, ...], Fraction]:
    edges: list[list[tuple[int, Fraction]]] = [[] for _ in range(len(attendances) + 1)]
    ceilings: list[NTCallbackCeiling] = []
    for first, left in enumerate(attendances):
        actual = continuous = left.work.prices.total
        highest = left.work.highest_hourly
        longest_minimum = minimum_hours[first]
        edges[first].append((first + 1, max(Fraction(0), left.minimum - actual)))
        edges[first + 1].append((first, Fraction(0)))
        for last in range(first + 1, len(attendances)):
            right = attendances[last]
            gap = gaps[last - 1]
            actual += right.work.prices.total
            longest_minimum = max(longest_minimum, minimum_hours[last])
            if reprice is None:
                continuous += right.work.prices.total + gap.prices.total
                highest = max(highest, gap.highest_hourly, right.work.highest_hourly)
                minimum = highest * longest_minimum
            else:
                # With tiers or midnight carry, the gaps are not additive.
                continuous, minimum = reprice(first, last, longest_minimum)
            ceiling = (
                max(continuous, minimum) if comparator == "one_minimum" else continuous
            )
            if ceiling < actual:
                msg = "A continuous comparison cannot reduce actual work"
                raise ValueError(msg)
            edges[first].append((last + 1, ceiling - actual))
            ceilings.append(
                NTCallbackCeiling(
                    left.attendance_id,
                    right.attendance_id,
                    continuous,
                    ceiling,
                ),
            )
    return tuple(ceilings), _maximum_topup(edges)


def _maximum_topup(edges: list[list[tuple[int, Fraction]]]) -> Fraction:
    """Find the tightest upper bound on the total above actual work.

    Each forward edge bounds the extra pay for a contiguous set of attendances.
    Zero-cost reverse edges keep paid extras nonnegative. Using every bound
    retains overlapping ceilings without cutting the actual-work component.
    """
    distance: list[Fraction | None] = [None] * len(edges)
    distance[0] = Fraction(0)
    queue = [(Fraction(0), 0)]
    while queue:
        cap, node = heappop(queue)
        if cap != distance[node]:
            continue
        if node == len(edges) - 1:
            return cap
        for following, limit in edges[node]:
            candidate = cap + limit
            current = distance[following]
            if current is None or candidate < current:
                distance[following] = candidate
                heappush(queue, (candidate, following))
    msg = "Each callback requires a minimum and a calculable attendance ceiling"
    raise ValueError(msg)


def assess_nt_series(
    release: UnitQuoteRelease,
    visits: tuple[NTCallbackAttendance, ...],
    interval: _IntervalPrice | NTContinuousPricing,
    comparator: Literal["actual_time", "one_minimum"],
    minimum_hours: tuple[int, ...],
) -> tuple[
    tuple[NTCallbackAttendanceCost, ...],
    tuple[NTCallbackInterval, ...],
    tuple[NTCallbackCeiling, ...],
    Fraction,
    Fraction,
    Fraction,
]:
    """Price actual work once and bound the guarantees above it."""
    reprice = None
    if isinstance(interval, NTContinuousPricing):
        reprice = interval.span
        interval = interval.interval
    reviewed: list[NTCallbackAttendanceCost] = []
    for index, (item, minimum) in enumerate(zip(visits, minimum_hours, strict=True)):
        work = interval(item.starts_at, item.ends_at, item.attendance_id)
        reviewed.append(
            NTCallbackAttendanceCost(
                item.attendance_id,
                work,
                work.highest_hourly * minimum
                if reprice is None
                else reprice(index, index, minimum)[1],
            ),
        )
    attendances = tuple(reviewed)
    if any(minimum_hours):
        gaps = _reviewed_gaps(release, visits, interval)
        ceilings, topup = _ceiling_weights(
            attendances,
            gaps,
            minimum_hours,
            comparator,
            reprice,
        )
    else:
        gaps, ceilings, topup = (), (), Fraction(0)
    actual = sum((item.work.prices.total for item in attendances), Fraction(0))
    before = sum(
        (max(item.minimum, item.work.prices.total) for item in attendances),
        Fraction(0),
    )
    return attendances, gaps, ceilings, actual, before, actual + topup


def price_nt_specialist_callback(
    release: UnitQuoteRelease,
    request: NTCallbackRequest,
) -> NTCallbackResult:
    """Price the clause 48.14 and 48.16 rates and the restrictive-duty minimum."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTCallbackRequest.model_validate_json(request.model_dump_json())
    if (
        release.jurisdiction != "NT"
        or release.currency != "AUD"
        or release.classification not in _SPECIALIST_CLASSES
    ):
        msg = "Callback costing requires a reviewed NT specialist AUD release"
        raise ValueError(msg)
    return NTCallbackResult(
        request,
        *assess_nt_series(
            release,
            request.attendances,
            _NTPrices(release, request).interval,
            request.continuous_comparator,
            (_MINIMUM_HOURS,) * len(request.attendances),
        ),
    )


def price_nt_medical_overtime(
    release: UnitQuoteRelease,
    request: NTMedicalOvertimeRequest,
) -> NTMedicalOvertimeResult:
    """Apply the approved category and dated annual salary under clause 48."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTMedicalOvertimeRequest.model_validate_json(request.model_dump_json())
    if release.jurisdiction != "NT" or release.currency != "AUD":
        msg = "Medical overtime requires a reviewed NT AUD release"
        raise ValueError(msg)
    if (
        request.holds_or_acts_as_specialist or release.classification.startswith("SMO")
    ) and any(item.duty == "first_roster" for item in request.attendances):
        msg = "Specialist First Roster attendance requires the fixed callback rate"
        raise ValueError(msg)
    return NTMedicalOvertimeResult(
        request,
        *assess_nt_series(
            release,
            request.attendances,
            _NTPrices(release, request).interval,
            request.continuous_comparator,
            tuple(_DUTY_MINIMUMS[item.duty] for item in request.attendances),
        ),
    )


@dataclass(frozen=True)
class NTClinicalAdviceResult:
    """Count the duty once and keep the separately assessed workplace returns."""

    request: NTClinicalAdviceRequest
    advice: UnitQuoteResult
    overtime: NTMedicalOvertimeResult | None
    total: Fraction


def price_nt_clinical_advice(
    release: UnitQuoteRelease,
    request: NTClinicalAdviceRequest,
) -> NTClinicalAdviceResult:
    """Use one Schedule 1.2 unit per direction and clause 48 for actual returns."""
    request = NTClinicalAdviceRequest.model_validate_json(request.model_dump_json())
    if release.jurisdiction != "NT" or release.currency != "AUD":
        msg = "Clinical advice requires a reviewed NT AUD release"
        raise ValueError(msg)
    quantities = tuple(
        QuoteQuantity(
            quantity_id=p.interval_id,
            quote_id=p.quote_id,
            unit=p.unit,
            quantity=Fraction(1),
            valued_on=p.starts_at.astimezone(_DARWIN).date(),
            quantity_kind=request.quantity_kind,
            basis=request.approval_evidence,
        )
        for p in request.periods
    )
    advice = price_units(release, quantities)
    for period, row in zip(request.periods, advice.rows, strict=True):
        quote = row.quote
        component = "telephone-advice-" + period.unit.replace("_", "-")
        if (
            quote.component != component
            or quote.source_id != "nt-medical-2026-schedule-1-2"
            or quote.source_sha256 != request.source_sha256
            or period.ends_at > datetime.combine(quote.ends_on, time.min, _DARWIN)
        ):
            msg = "Require one matching Schedule 1.2 price for the entire advice period"
            raise ValueError(msg)
    overtime = None
    total = advice.total
    if request.workplace_returns is not None:
        overtime = price_nt_medical_overtime(release, request.workplace_returns)
        total += overtime.payable
    return NTClinicalAdviceResult(request, advice, overtime, total)


def _medical_duty_prices[Request: _SalaryDutyRequest](
    release: UnitQuoteRelease,
    request: Request,
) -> _NTPrices[Request]:
    release = UnitQuoteRelease.model_validate(release.model_dump())
    if release.jurisdiction != "NT" or release.currency != "AUD":
        msg = "NT medical duty requires a reviewed NT AUD release"
        raise ValueError(msg)
    return _NTPrices(release, request)


def price_nt_immediate_roster(
    release: UnitQuoteRelease,
    request: NTImmediateRosterRequest,
) -> NTImmediateRosterResult:
    """Price uncovered, reviewed standby time at 21% of the hourly salary."""
    request = NTImmediateRosterRequest.model_validate_json(request.model_dump_json())
    pricer = _medical_duty_prices(release, request)
    eligible = tuple(
        TimedExposure(starts_at=start, ends_at=end)
        for start, end in uncovered_intervals(
            request.standby.starts_at,
            request.standby.ends_at,
            sorted(
                (item.starts_at, item.ends_at) for item in request.other_paid_periods
            ),
        )
    )
    if not eligible:
        pricer.rate(request.standby.starts_at.astimezone(_DARWIN).date())
    quantities = tuple(
        quantity
        for index, period in enumerate(eligible, start=1)
        for quantity in pricer.interval_rows(
            period.starts_at,
            period.ends_at,
            f"standby-{index}",
        )[0]
    )
    return NTImmediateRosterResult(
        request,
        eligible,
        price_units(pricer.release, quantities),
    )


def price_nt_emergency_duty(
    release: UnitQuoteRelease,
    request: NTEmergencyDutyRequest,
) -> NTEmergencyDutyResult:
    """Price one emergency at double time, including travel and one two-hour floor."""
    request = NTEmergencyDutyRequest.model_validate_json(request.model_dump_json())
    pricer = _medical_duty_prices(release, request)
    quantities = tuple(
        quantity
        for index, period in enumerate(request.periods, start=1)
        for quantity in pricer.interval_rows(
            period.starts_at,
            period.ends_at,
            f"emergency-{index}-{period.interval_id}",
        )[0]
    )
    floor, _ = pricer.hours_on(
        request.minimum_valued_on,
        "emergency-minimum",
        _EMERGENCY_MINIMUM_HOURS,
    )
    actual = price_units(pricer.release, quantities)
    minimum = price_units(pricer.release, floor)
    return NTEmergencyDutyResult(
        request,
        actual,
        minimum,
        max(actual.total, minimum.total),
    )


def price_nt_excess_travel_cash(
    release: UnitQuoteRelease,
    request: NTExcessTravelCashRequest,
) -> NTExcessTravelCashResult:
    """Apply the clause 53 cash thresholds and pay approved excess at single time."""
    request = NTExcessTravelCashRequest.model_validate_json(request.model_dump_json())
    pricer = _medical_duty_prices(release, request)
    period_hours = sum(
        (Fraction(day.on_duty_hours) for day in request.days),
        Fraction(0),
    )
    cash_hours = {
        day.day: (
            min(
                Fraction(day.excess_hours) - Fraction(day.already_paid_excess_hours),
                _MAXIMUM_DAILY_TRAVEL_CLAIM,
            )
            if period_hours >= _MINIMUM_PERIOD_TRAVEL
            and Fraction(day.on_duty_hours) >= _MINIMUM_DAILY_TRAVEL
            else Fraction(0)
        )
        for day in request.days
    }
    if not any(cash_hours.values()):
        pricer.rate(request.days[0].day)
    quantities = tuple(
        quantity
        for day, hours in cash_hours.items()
        if hours
        for quantity in pricer.hours_on(day, "excess-travel", hours)[0]
    )
    return NTExcessTravelCashResult(
        request,
        period_hours,
        cash_hours,
        price_units(pricer.release, quantities),
    )
