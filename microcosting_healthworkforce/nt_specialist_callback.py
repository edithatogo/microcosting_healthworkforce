# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Cost reviewed NT medical overtime and specialist workplace callbacks."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from heapq import heappop, heappush
from itertools import pairwise
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, model_validator

from microcosting_healthworkforce.unit_quotes import (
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


class NTCallbackAttendance(QuoteModel):
    """One reviewed First Roster workplace attendance and actual overtime interval."""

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
        if len({item.attendance_id for item in self.attendances}) != len(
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
        components = (self.annual_salary_component, *self.annual_salary_additions)
        if len(set(components)) != len(components) or any(
            not component.strip() for component in components
        ):
            msg = "Use distinct named annual overtime salary components"
            raise ValueError(msg)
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
class _NTOvertimeResult[Request]:
    request: Request
    attendances: tuple[NTCallbackAttendanceCost, ...]
    gaps: tuple[NTCallbackInterval, ...]
    ceilings: tuple[NTCallbackCeiling, ...]
    actual: Fraction
    before_ceilings: Fraction
    payable: Fraction


@dataclass(frozen=True)
class NTCallbackResult(_NTOvertimeResult[NTCallbackRequest]):
    """Retain actual work, hypothetical gap prices and the resulting allowance."""

    request: NTCallbackRequest


@dataclass(frozen=True)
class NTMedicalOvertimeResult(_NTOvertimeResult[NTMedicalOvertimeRequest]):
    """Retain the dated salary inputs, valued hours, ceilings and exact payment."""

    request: NTMedicalOvertimeRequest


def _multiplier(day: date, holidays: tuple[date, ...]) -> Fraction:
    if day in holidays:
        return Fraction(5, 2)
    return Fraction(2) if day.weekday() >= _WEEKEND_START else Fraction(3, 2)


@dataclass(frozen=True)
class _CallbackPrices:
    release: UnitQuoteRelease
    request: NTCallbackRequest | NTMedicalOvertimeRequest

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
        penalty = (
            Fraction(1)
            if request.attendances[0].duty == "training"
            else _multiplier(day, request.public_holidays)
        )
        return (salary, *additions), _SALARY_YEAR_PER_HOUR * penalty

    def interval(
        self,
        start: datetime,
        end: datetime,
        identity: str,
    ) -> NTCallbackInterval:
        """Split at Darwin midnight and price exact penalty-adjusted quantities."""
        left, right = start.astimezone(UTC), end.astimezone(UTC)
        quantities: list[QuoteQuantity] = []
        highest = Fraction(0)
        while left < right or not quantities:
            day = left.astimezone(_DARWIN).date()
            midnight = datetime.combine(day + timedelta(days=1), time.min, _DARWIN)
            stop = min(right, midnight.astimezone(UTC))
            quotes, per_hour = self.rate(day)
            duration = (stop - left) // timedelta(microseconds=1)
            quantity = Fraction(duration, _MICROSECONDS_PER_HOUR) * per_hour
            quantities.extend(
                QuoteQuantity(
                    quantity_id=(
                        f"{identity}-{day}"
                        if len(quotes) == 1
                        else f"{identity}-{day}-{quote.quote_id}"
                    ),
                    quote_id=quote.quote_id,
                    unit=quote.unit,
                    quantity=quantity,
                    valued_on=day,
                    quantity_kind=self.request.quantity_kind,
                    basis=self.request.basis,
                )
                for quote in quotes
            )
            highest = max(highest, sum(Fraction(q.amount) for q in quotes) * per_hour)
            left = stop
        return NTCallbackInterval(price_units(self.release, tuple(quantities)), highest)


def _reviewed_gaps(pricer: _CallbackPrices) -> tuple[NTCallbackInterval, ...]:
    return tuple(
        pricer.interval(left.ends_at, right.starts_at, f"gap-{index}")
        if left.ends_at.astimezone(UTC) < right.starts_at.astimezone(UTC)
        else NTCallbackInterval(price_units(pricer.release, ()), Fraction(0))
        for index, (left, right) in enumerate(pairwise(pricer.request.attendances))
    )


def _ceiling_weights(
    attendances: tuple[NTCallbackAttendanceCost, ...],
    gaps: tuple[NTCallbackInterval, ...],
    minimum_hours: tuple[int, ...],
    comparator: Literal["actual_time", "one_minimum"],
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
            continuous += right.work.prices.total + gap.prices.total
            highest = max(highest, gap.highest_hourly, right.work.highest_hourly)
            longest_minimum = max(longest_minimum, minimum_hours[last])
            ceiling = (
                max(continuous, highest * longest_minimum)
                if comparator == "one_minimum"
                else continuous
            )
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


def _assess_series(
    pricer: _CallbackPrices,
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
    reviewed: list[NTCallbackAttendanceCost] = []
    for item, minimum in zip(pricer.request.attendances, minimum_hours, strict=True):
        work = pricer.interval(item.starts_at, item.ends_at, item.attendance_id)
        reviewed.append(
            NTCallbackAttendanceCost(
                item.attendance_id,
                work,
                work.highest_hourly * minimum,
            ),
        )
    attendances = tuple(reviewed)
    if any(minimum_hours):
        gaps = _reviewed_gaps(pricer)
        ceilings, topup = _ceiling_weights(
            attendances,
            gaps,
            minimum_hours,
            pricer.request.continuous_comparator,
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
        *_assess_series(
            _CallbackPrices(release, request),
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
        *_assess_series(
            _CallbackPrices(release, request),
            tuple(_DUTY_MINIMUMS[item.duty] for item in request.attendances),
        ),
    )
