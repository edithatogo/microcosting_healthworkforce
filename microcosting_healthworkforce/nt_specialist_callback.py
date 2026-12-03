# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Cost reviewed First Roster specialist workplace callbacks under clause 48."""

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
_DARWIN = ZoneInfo("Australia/Darwin")
_MINIMUM_HOURS = 3
_WEEKEND_START = 5
_MICROSECONDS_PER_HOUR = 3_600_000_000
_SPECIALIST_CLASSES = {
    *(f"SMO1.{point}" for point in range(1, 7)),
    *(f"SMO2.{point}" for point in range(1, 4)),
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


class NTCallbackRequest(QuoteModel):
    """The complete reviewed attendance series and its calendar and comparator."""

    mode: Literal["nt_specialist_callback"]
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    attendances: tuple[NTCallbackAttendance, ...] = Field(min_length=1)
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
class NTCallbackResult:
    """Retain actual work, hypothetical gap prices and the resulting allowance."""

    request: NTCallbackRequest
    attendances: tuple[NTCallbackAttendanceCost, ...]
    gaps: tuple[NTCallbackInterval, ...]
    ceilings: tuple[NTCallbackCeiling, ...]
    actual: Fraction
    before_ceilings: Fraction
    payable: Fraction


def _multiplier(day: date, holidays: tuple[date, ...]) -> Fraction:
    if day in holidays:
        return Fraction(5, 2)
    return Fraction(2) if day.weekday() >= _WEEKEND_START else Fraction(3, 2)


@dataclass(frozen=True)
class _CallbackPrices:
    release: UnitQuoteRelease
    request: NTCallbackRequest

    def quote(self, day: date) -> UnitQuote:
        component = f"specialist-callback-{self.release.classification.lower()}"
        quote = next(
            (
                rate
                for rate in self.release.quotes
                if rate.component == component
                and rate.unit == "hour"
                and rate.source_id == _SOURCE_ID
                and rate.source_sha256 == self.request.source_sha256
                and rate.starts_on <= day < rate.ends_on
            ),
            None,
        )
        if quote is None:
            msg = (
                f"Missing reviewed fixed hourly callback quote for {component} on {day}"
            )
            raise ValueError(msg)
        return quote

    def interval(
        self,
        start: datetime,
        end: datetime,
        identity: str,
    ) -> NTCallbackInterval:
        """Split at Darwin midnight and price exact penalty-adjusted hours."""
        left, right = start.astimezone(UTC), end.astimezone(UTC)
        quantities: list[QuoteQuantity] = []
        highest = Fraction(0)
        while left < right or not quantities:
            day = left.astimezone(_DARWIN).date()
            midnight = datetime.combine(day + timedelta(days=1), time.min, _DARWIN)
            stop = min(right, midnight.astimezone(UTC))
            quote = self.quote(day)
            multiplier = _multiplier(day, self.request.public_holidays)
            duration = (stop - left) // timedelta(microseconds=1)
            quantities.append(
                QuoteQuantity(
                    quantity_id=f"{identity}-{day}",
                    quote_id=quote.quote_id,
                    unit="hour",
                    quantity=Fraction(duration, _MICROSECONDS_PER_HOUR) * multiplier,
                    valued_on=day,
                    quantity_kind=self.request.quantity_kind,
                    basis=self.request.basis,
                ),
            )
            highest = max(highest, Fraction(quote.amount) * multiplier)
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
    comparator: Literal["actual_time", "one_minimum"],
) -> tuple[tuple[NTCallbackCeiling, ...], Fraction]:
    edges: list[list[tuple[int, Fraction]]] = [[] for _ in range(len(attendances) + 1)]
    ceilings: list[NTCallbackCeiling] = []
    for first, left in enumerate(attendances):
        actual = continuous = left.work.prices.total
        highest = left.work.highest_hourly
        edges[first].append((first + 1, max(Fraction(0), left.minimum - actual)))
        edges[first + 1].append((first, Fraction(0)))
        for last in range(first + 1, len(attendances)):
            right = attendances[last]
            gap = gaps[last - 1]
            actual += right.work.prices.total
            continuous += right.work.prices.total + gap.prices.total
            highest = max(highest, gap.highest_hourly, right.work.highest_hourly)
            ceiling = (
                max(continuous, highest * _MINIMUM_HOURS)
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
    pricer = _CallbackPrices(release, request)
    reviewed: list[NTCallbackAttendanceCost] = []
    for item in request.attendances:
        work = pricer.interval(item.starts_at, item.ends_at, item.attendance_id)
        reviewed.append(
            NTCallbackAttendanceCost(
                item.attendance_id,
                work,
                work.highest_hourly * _MINIMUM_HOURS,
            ),
        )
    attendances = tuple(reviewed)
    gaps = _reviewed_gaps(pricer)
    ceilings, topup = _ceiling_weights(attendances, gaps, request.continuous_comparator)
    actual = sum((item.work.prices.total for item in attendances), Fraction(0))
    before = sum(
        (max(item.minimum, item.work.prices.total) for item in attendances),
        Fraction(0),
    )
    return NTCallbackResult(
        request,
        attendances,
        gaps,
        ceilings,
        actual,
        before,
        actual + topup,
    )
