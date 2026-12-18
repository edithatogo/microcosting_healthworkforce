# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""MA000027 on-call duty, overtime, rest, time off and annual leave."""

from calendar import SATURDAY, SUNDAY, monthrange
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
lazy from datetime import date

from pydantic import AwareDatetime, Field

from microcosting_healthworkforce.condition_candidates import OrdinaryHourSelection
from microcosting_healthworkforce.numeric import nearest_nonnegative_units
from microcosting_healthworkforce.overtime_intervals import (
    FIRST_TIER_HOURS,
    check_calendar_source,
    duty_cuts,
    holiday_at,
    overtime_portions,
)
from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    first_full_period,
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
lazy from microcosting_healthworkforce.leave_pricing import (
    select_leave_loading_alternative,
)
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar

HEALTH_AWARD_ID = "ma000027-official-award-source-20261201"
HEALTH_AWARD_SHA256 = "0a35755a0bd01020ff71218b29a7c10e6240a4b4cccfd53d0ae3c6967b5dff74"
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
    *,
    split_tiers: bool,
) -> list[HealthOvertimeSegment]:
    cuts = duty_cuts(duty, request.calendar)
    # The accepted column can change within one weekday.
    tier = timedelta(hours=FIRST_TIER_HOURS)
    if (
        split_tiers or request.rate_basis == "published_hourly"
    ) and duty.ends_at - duty.starts_at > tier:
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


def health_price(
    release: UnitQuoteRelease,
    day: date,
    component: str,
    unit: str = "hour",
) -> UnitQuote:
    """Require a positive quote in the correct unit from the held award."""
    price = next(
        (
            q
            for q in release.quotes
            if q.component == component
            and q.unit == unit
            and q.starts_on <= day < q.ends_on
        ),
        None,
    )
    if (
        price is None
        or (price.source_id, price.source_sha256)
        != (HEALTH_AWARD_ID, HEALTH_AWARD_SHA256)
        or price.amount <= 0
    ):
        msg = f"Require a published {component} quote on {day}"
        raise ValueError(msg)
    return price


def _checked_column(
    release: UnitQuoteRelease,
    day: date,
    minimum: UnitQuote,
    component: str,
    percent: Fraction,
) -> UnitQuote:
    printed = health_price(release, day, component)
    cents = nearest_nonnegative_units(Fraction(minimum.amount) * percent, "half_up")
    if Fraction(printed.amount) * 100 != cents:
        msg = "The published column disagrees with the minimum hourly rate"
        raise ValueError(msg)
    return printed


def _quantity(
    release: UnitQuoteRelease,
    request: HealthOvertimeRequest,
    row: HealthOvertimeSegment,
) -> QuoteQuantity:
    day = row.starts_at.astimezone(ZoneInfo(request.calendar.timezone)).date()
    if request.quantity_kind == "observed_use" and day > release.as_known_on:
        msg = "Observed duty exceeds the knowledge date"
        raise ValueError(msg)
    price = health_price(release, day, "ma000027-minimum-hourly")
    units = row.weighted_hours
    if request.rate_basis == "published_hourly":
        units = row.worked_hours + row.minimum_increment_hours
        percent = row.weighted_hours * 100 / units
        price = _checked_column(
            release,
            day,
            price,
            f"ma000027-overtime-{percent}",
            percent,
        )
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
    return _cash_overtime(release, request, split_tiers=False)


def health_zone(release: UnitQuoteRelease, calendar: HolidayCalendar) -> ZoneInfo:
    """Check currency, time zone and holiday source for this appointment."""
    if release.currency != "AUD" or not calendar.timezone.startswith("Australia/"):
        msg = "Require AUD and an Australian holiday calendar"
        raise ValueError(msg)
    try:
        zone = ZoneInfo(calendar.timezone)
    except ZoneInfoNotFoundError as error:
        msg = "Require a known calendar timezone"
        raise ValueError(msg) from error
    check_calendar_source(release, calendar)
    return zone


def _cash_overtime(
    release: UnitQuoteRelease,
    request: HealthOvertimeRequest,
    *,
    split_tiers: bool,
) -> HealthOvertimeResult:
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = HealthOvertimeRequest.model_validate(request.model_dump())
    if request.rate_basis == "published_hourly" and request.employment_type == "casual":
        msg = "Use exact multipliers for casual overtime without a printed schedule"
        raise ValueError(msg)
    health_zone(release, request.calendar)
    segments = tuple(
        row
        for duty in request.checked_duties()
        for row in _segments(request, duty, split_tiers=split_tiers)
    )
    quantities = tuple(_quantity(release, request, row) for row in segments)
    return HealthOvertimeResult(request, segments, price_units(release, quantities))


_REST = timedelta(hours=10)
_ROSTER_LIMIT = timedelta(hours=10)
_ORDINARY_PERCENT = {
    "weekday": 100,
    "weekday_shift": 115,
    "weekend": 150,
    "public_holiday": 250,
}


class HealthPaidInterval(TimedExposure):
    """One paid portion of the planned roster, classified before any absence."""

    shiftwork: bool


class HealthRestRoster(QuoteModel):
    """Reviewed following shift with unpaid breaks excluded."""

    previous_workday: date
    action: Literal["normal", "released", "directed"]
    directed_until: AwareDatetime | None = None
    ordinary_basis: Literal["rostered_schedule_c"]
    review: str
    history_complete: bool
    intervals: tuple[HealthPaidInterval, ...] = Field(min_length=1)

    def checked_intervals(
        self,
        last_end: datetime,
        zone: ZoneInfo,
    ) -> list[HealthPaidInterval]:
        """Check the next roster against the reviewed preceding workday."""
        paid = sorted(self.intervals, key=lambda p: p.starts_at)
        start = paid[0].starts_at
        following = start.astimezone(zone).date()
        last_day = (last_end - timedelta.resolution).astimezone(zone).date()
        if (
            not self.history_complete
            or start < last_end
            or last_day not in (self.previous_workday, following)
            or following - self.previous_workday != timedelta(days=1)
            or any(a.ends_at > b.starts_at for a, b in pairwise(paid))
            or paid[-1].ends_at - start > timedelta(days=1)
            or sum((p.ends_at - p.starts_at for p in paid), timedelta()) > _ROSTER_LIMIT
        ):
            msg = "Require one complete next roster of at most ten paid hours"
            raise ValueError(msg)
        if (start - last_end >= _REST) != (self.action == "normal"):
            msg = "Select normal only with sufficient rest and record any early return"
            raise ValueError(msg)
        return paid

    def release_instant(self, paid: list[HealthPaidInterval]) -> datetime | None:
        """Only an instructed early return has a new release from duty."""
        if self.action == "directed" and self.directed_until is not None:
            end = self.directed_until.astimezone(UTC)
            if any(p.starts_at < end <= p.ends_at for p in paid):
                return end
        elif self.action != "directed" and self.directed_until is None:
            return None
        msg = "Only a directed return requires a release in paid time"
        raise ValueError(msg)


class HealthRestRequest(QuoteModel):
    """One eligible overtime history and the immediately following roster."""

    mode: Literal["health_rest"] = "health_rest"
    overtime: HealthOvertimeRequest
    roster: HealthRestRoster


@dataclass(frozen=True)
class HealthRestSegment:
    """A disjoint roster portion with one payment basis."""

    starts_at: datetime
    ends_at: datetime
    kind: Literal["directed", "protected", "ordinary"]
    hours: Fraction
    shiftwork: bool


@dataclass(frozen=True)
class HealthRestResult:
    """Keep the preceding duty costs distinct from the next roster."""

    overtime: HealthOvertimeResult
    roster: HealthRestRoster
    off_duty_hours: Fraction
    sufficient: bool
    rest_until: datetime
    segments: tuple[HealthRestSegment, ...]
    prices: UnitQuoteResult
    total: Fraction
    method_id: Literal["ma000027_rest_v1"] = "ma000027_rest_v1"


def _hours(delta: timedelta) -> Fraction:
    return Fraction(
        delta // timedelta.resolution,
        timedelta(hours=1) // timedelta.resolution,
    )


def _rest_segments(
    paid: list[HealthPaidInterval],
    calendar: HolidayCalendar,
    released: datetime | None,
    until: datetime,
) -> tuple[HealthRestSegment, ...]:
    rows: list[HealthRestSegment] = []
    for interval in paid:
        cuts = set(duty_cuts(interval, calendar))
        cuts.update(
            t
            for t in (released, until)
            if t is not None and interval.starts_at < t < interval.ends_at
        )
        for start, end in pairwise(sorted(cuts)):
            kind: Literal["directed", "protected", "ordinary"] = "ordinary"
            if released is not None and start < released:
                kind = "directed"
            elif start < until:
                kind = "protected"
            rows.append(
                HealthRestSegment(
                    start,
                    end,
                    kind,
                    _hours(end - start),
                    interval.shiftwork,
                ),
            )
    return tuple(rows)


def _ordinary_price(
    release: UnitQuoteRelease,
    day: date,
    minimum: UnitQuote,
    selection: OrdinaryHourSelection,
) -> UnitQuote:
    """Validate the single applicable Schedule C column."""
    casual = selection.employment_type == "casual"
    if not casual and selection.column == "weekday":
        return minimum
    percent = _ORDINARY_PERCENT[selection.column] + (25 if casual else 0)
    return _checked_column(
        release,
        day,
        minimum,
        f"ma000027-ordinary-{selection.column}",
        Fraction(percent),
    )


def _rest_quantity(
    release: UnitQuoteRelease,
    request: HealthRestRequest,
    row: HealthRestSegment,
) -> QuoteQuantity:
    history = request.overtime
    day = row.starts_at.astimezone(ZoneInfo(history.calendar.timezone)).date()
    if history.quantity_kind == "observed_use" and day > release.as_known_on:
        msg = "Observed roster exceeds the knowledge date"
        raise ValueError(msg)
    price = health_price(release, day, "ma000027-minimum-hourly")
    casual = history.employment_type == "casual"
    units = row.hours
    if row.kind == "directed":
        units *= Fraction(5, 2) if casual else 2
    else:
        selection = OrdinaryHourSelection(
            employment_type=history.employment_type,
            day="public_holiday"
            if holiday_at(row.starts_at, history.calendar)
            else "weekend"
            if day.weekday() >= SATURDAY
            else "weekday",
            shiftwork=row.shiftwork,
        )
        price = _ordinary_price(release, day, price, selection)
    return QuoteQuantity(
        quantity_id=f"{row.kind}:{row.starts_at.isoformat()}",
        quote_id=price.quote_id,
        unit="hour",
        quantity=units,
        valued_on=day,
        quantity_kind="analyst_assumption",
        basis=request.roster.review,
    )


def price_health_rest(
    release: UnitQuoteRelease,
    request: HealthRestRequest,
) -> HealthRestResult:
    """Price clause 25.4 once per paid instant, measuring rest from actual release."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = HealthRestRequest.model_validate(request.model_dump())
    overtime = price_health_overtime(release, request.overtime)
    calendar = overtime.request.calendar
    roster = request.roster
    last_end = overtime.segments[-1].ends_at
    paid = roster.checked_intervals(last_end, ZoneInfo(calendar.timezone))
    released = roster.release_instant(paid)
    until = (released or last_end) + _REST
    gap = paid[0].starts_at - last_end
    segments = _rest_segments(paid, calendar, released, until)
    prices = price_units(
        release,
        tuple(_rest_quantity(release, request, row) for row in segments),
    )
    return HealthRestResult(
        overtime,
        roster,
        _hours(gap),
        gap >= _REST,
        until,
        segments,
        prices,
        overtime.prices.total + prices.total,
    )


def _ordered[T: TimedExposure](
    intervals: tuple[T, ...],
    kind: str = "agreement",
) -> list[T]:
    ordered = sorted(intervals, key=lambda i: i.starts_at)
    if any(a.ends_at > b.starts_at for a, b in pairwise(ordered)):
        msg = f"Overlapping {kind} intervals would count time twice"
        raise ValueError(msg)
    return ordered


class HealthLeaveRequest(QuoteModel):
    """One reviewed leave period and the paid roster that would have applied."""

    mode: Literal["health_leave"] = "health_leave"
    employment_type: Literal["full_time", "part_time"]
    intervals: tuple[HealthPaidInterval, ...] = Field(min_length=1)
    calendar: HolidayCalendar
    shiftworker: bool
    ordinary_basis: Literal["minimum", "quoted_base"]
    rate_basis: Literal["exact_multipliers", "published_hourly"]
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    history_complete: bool
    eligibility_verified: bool
    review: str


@dataclass(frozen=True)
class HealthLeaveSegment:
    """Minimum and counterfactual premium alongside the ordinary pay ledger."""

    starts_at: datetime
    ends_at: datetime
    hours: Fraction
    minimum: UnitQuote
    column: str
    printed: UnitQuote | None
    forgone: Fraction


@dataclass(frozen=True)
class HealthLeaveResult:
    """Keep ordinary pay, the two alternatives and the selected loading separate."""

    request: HealthLeaveRequest
    segments: tuple[HealthLeaveSegment, ...]
    excluded_holiday_hours: Fraction
    ordinary: UnitQuoteResult
    minimum_pay: Fraction
    standard_loading: Fraction
    forgone_penalties: Fraction
    loading: Fraction
    total: Fraction
    method_id: Literal["ma000027_annual_leave_v1"] = "ma000027_annual_leave_v1"


def _leave_base(
    release: UnitQuoteRelease,
    request: HealthLeaveRequest,
    day: date,
    minimum: UnitQuote,
) -> UnitQuote:
    base = next(
        (
            q
            for q in release.quotes
            if q.component == "ma000027-base-hourly"
            and q.unit == "hour"
            and q.starts_on <= day < q.ends_on
        ),
        None,
    )
    if request.ordinary_basis == "minimum":
        if base is None or base.amount == minimum.amount:
            return minimum
    elif (
        base is not None
        and base.amount >= minimum.amount
        and base.source_id != HEALTH_AWARD_ID
        and base.source_sha256 != HEALTH_AWARD_SHA256
    ):
        return base
    msg = "Check the dated ordinary base against the selected basis and minimum"
    raise ValueError(msg)


def _leave_segment(
    release: UnitQuoteRelease,
    request: HealthLeaveRequest,
    paid: HealthPaidInterval,
    start: datetime,
    end: datetime,
) -> tuple[HealthLeaveSegment, QuoteQuantity]:
    day = start.astimezone(ZoneInfo(request.calendar.timezone)).date()
    minimum = health_price(release, day, "ma000027-minimum-hourly")
    base = _leave_base(release, request, day, minimum)
    hours = _hours(end - start)
    selection = OrdinaryHourSelection(
        employment_type=request.employment_type,
        day="weekend" if day.weekday() >= SATURDAY else "weekday",
        shiftwork=paid.shiftwork,
    )
    printed = None
    premium = Fraction()
    if request.shiftworker and selection.column != "weekday":
        if request.rate_basis == "published_hourly":
            printed = _ordinary_price(release, day, minimum, selection)
            premium = Fraction(printed.amount) - Fraction(minimum.amount)
        else:
            premium = Fraction(minimum.amount) * Fraction(
                _ORDINARY_PERCENT[selection.column] - 100,
                100,
            )
    return HealthLeaveSegment(
        start,
        end,
        hours,
        minimum,
        selection.column,
        printed,
        premium * hours,
    ), QuoteQuantity(
        quantity_id=f"leave:{start.isoformat()}",
        quote_id=base.quote_id,
        unit="hour",
        quantity=hours,
        valued_on=day,
        quantity_kind="analyst_assumption",
        basis=request.review,
    )


def price_health_leave(
    release: UnitQuoteRelease,
    request: HealthLeaveRequest,
) -> HealthLeaveResult:
    """Apply one clause 27.3 comparison across all eligible leave hours."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = HealthLeaveRequest.model_validate(request.model_dump())
    if not request.history_complete or not request.eligibility_verified:
        msg = "Require reviewed eligibility and a complete annual leave period"
        raise ValueError(msg)
    zone = health_zone(release, request.calendar)
    segments: list[HealthLeaveSegment] = []
    quantities: list[QuoteQuantity] = []
    excluded = Fraction()
    for paid in _ordered(request.intervals, "leave"):
        if paid.shiftwork and not request.shiftworker:
            msg = "A shift penalty requires a reviewed shiftworker"
            raise ValueError(msg)
        for start, end in pairwise(duty_cuts(paid, request.calendar)):
            if (
                request.quantity_kind == "observed_use"
                and start.astimezone(zone).date() > release.as_known_on
            ):
                msg = "Observed leave exceeds the knowledge date"
                raise ValueError(msg)
            if holiday_at(start, request.calendar):
                excluded += _hours(end - start)
                continue
            segment, quantity = _leave_segment(release, request, paid, start, end)
            segments.append(segment)
            quantities.append(quantity)
    if not segments:
        msg = "Require non-holiday annual leave hours"
        raise ValueError(msg)
    ordinary = price_units(release, tuple(quantities))
    minimum_pay = sum(
        (Fraction(s.minimum.amount) * s.hours for s in segments),
        Fraction(),
    )
    forgone = sum((s.forgone for s in segments), Fraction())
    rate = Fraction(7, 40)
    loading = select_leave_loading_alternative(minimum_pay, rate, forgone).cash
    return HealthLeaveResult(
        request,
        tuple(segments),
        excluded,
        ordinary,
        minimum_pay,
        minimum_pay * rate,
        forgone,
        loading,
        ordinary.total + loading,
    )


class HealthAgreement(QuoteModel):
    """One retained written agreement, with all events through the valuation instant."""

    agreement_id: str
    periods: PeriodCalendar
    terms_verified: bool
    record_retained: bool
    history_complete: bool
    review: str
    agreed_at: AwareDatetime
    as_at: AwareDatetime
    covered: tuple[TimedExposure, ...] = Field(min_length=1)
    taken: tuple[TimedExposure, ...]
    allocation: Literal["oldest_worked_first"]
    expiry_basis: Literal["six_month_anniversary_midnight"]
    requested_at: AwareDatetime | None = None
    terminated_at: AwareDatetime | None = None

    def check_history(self, overtime: HealthOvertimeResult) -> None:
        """Validate evidence and order before allocating a single minute."""
        first = overtime.segments[0].starts_at
        last = overtime.segments[-1].ends_at
        bounds = self.periods.boundaries
        if not any(a <= first and last <= b for a, b in pairwise(bounds)):
            msg = "One agreement requires overtime from a single supplied pay period"
            raise ValueError(msg)
        agreed = self.agreed_at.astimezone(UTC)
        at = self.as_at.astimezone(UTC)
        end = self.terminated_at.astimezone(UTC) if self.terminated_at else at
        cutoff = self.requested_at.astimezone(UTC) if self.requested_at else end
        if not (
            self.terms_verified
            and self.record_retained
            and self.history_complete
            and self.periods.calendar_id.strip()
            and last <= agreed <= cutoff <= end <= at
        ):
            msg = "Require a retained, verified agreement and ordered event history"
            raise ValueError(msg)
        if any(p.starts_at < agreed or p.ends_at > cutoff for p in self.taken):
            msg = "Use time off after agreement and before payment or termination"
            raise ValueError(msg)
        zone = ZoneInfo(overtime.request.calendar.timezone)
        if (
            overtime.request.quantity_kind == "observed_use"
            and at.astimezone(zone).date() > overtime.prices.as_known_on
        ):
            msg = "Observed agreement history exceeds the knowledge date"
            raise ValueError(msg)

    def next_period(self, trigger: datetime, *, expiry: bool) -> TimedExposure:
        """Use the first period after the window or the request's own period."""
        for a, b in pairwise(self.periods.boundaries):
            if a > trigger or (expiry and a == trigger):
                return TimedExposure(starts_at=a, ends_at=b)
        msg = "Supply the pay period immediately following the payment trigger"
        raise ValueError(msg)


class HealthTimeOffRequest(QuoteModel):
    """Reconcile one pay period of overtime with the agreed hours."""

    mode: Literal["health_time_off"] = "health_time_off"
    overtime: HealthOvertimeRequest
    agreement: HealthAgreement


type _TimeOffStatus = Literal["banked", "used", "requested", "expired", "terminated"]


@dataclass(frozen=True)
class HealthTimeOffPortion:
    """One original dated rate and one deadline for a slice of worked time."""

    duty_id: str
    starts_at: datetime
    ends_at: datetime
    expires_at: datetime
    hours: Fraction
    used: Fraction
    remaining: Fraction
    hourly_rate: Fraction
    status: _TimeOffStatus
    pay_period: TimedExposure | None


@dataclass(frozen=True)
class HealthTimeOffResult:
    """Separate cash still payable from the value of leave still available."""

    overtime: HealthOvertimeResult
    agreement: HealthAgreement
    portions: tuple[HealthTimeOffPortion, ...]
    cash_outside_agreement: Fraction
    cash_triggered: Fraction
    cash_total: Fraction
    banked_value: Fraction
    method_id: Literal["ma000027_time_off_v1"] = "ma000027_time_off_v1"


def _expiry(start: datetime, zone: ZoneInfo) -> datetime:
    day = start.astimezone(zone).date()
    years, month = divmod(day.month - 1 + 6, 12)
    year = day.year + years
    last = monthrange(year, month + 1)[1]
    return datetime(year, month + 1, min(day.day, last), tzinfo=zone).astimezone(UTC)


def _consume(
    uses: deque[TimedExposure],
    earned: timedelta,
    expires: datetime,
) -> timedelta:
    left = earned
    while left and uses and uses[0].starts_at < expires:
        taken = uses.popleft()
        debit = min(left, min(taken.ends_at, expires) - taken.starts_at)
        left -= debit
        if taken.starts_at + debit < taken.ends_at:
            uses.appendleft(
                TimedExposure(starts_at=taken.starts_at + debit, ends_at=taken.ends_at),
            )
    return left


def _outcome(
    agreement: HealthAgreement,
    expires: datetime,
    remaining: timedelta,
) -> tuple[
    _TimeOffStatus,
    TimedExposure | None,
]:
    if not remaining:
        return "used", None
    requested = (
        agreement.requested_at.astimezone(UTC) if agreement.requested_at else None
    )
    terminated = (
        agreement.terminated_at.astimezone(UTC) if agreement.terminated_at else None
    )
    if (
        terminated is not None
        and terminated <= expires
        and (requested is None or terminated <= requested)
    ):
        return "terminated", None
    if requested is not None and requested < expires:
        return "requested", agreement.next_period(requested, expiry=False)
    if agreement.as_at >= expires:
        return "expired", agreement.next_period(expires, expiry=True)
    return "banked", None


def _allocate(
    overtime: HealthOvertimeResult,
    agreement: HealthAgreement,
) -> tuple[HealthTimeOffPortion, ...]:
    zone = ZoneInfo(overtime.request.calendar.timezone)
    covered = _ordered(agreement.covered)
    uses = deque(_ordered(agreement.taken))
    rows: list[HealthTimeOffPortion] = []
    for seg, price in zip(overtime.segments, overtime.prices.rows, strict=True):
        rate = price.cost / (seg.worked_hours + seg.minimum_increment_hours)
        for window in covered:
            start = max(window.starts_at, seg.starts_at)
            end = min(window.ends_at, seg.ends_at)
            if end <= start:
                continue
            expires = _expiry(start, zone)
            if expires <= agreement.agreed_at:
                msg = "An agreement must precede expiry of the covered time"
                raise ValueError(msg)
            left = _consume(uses, end - start, expires)
            status, period = _outcome(agreement, expires, left)
            hours = _hours(end - start)
            rows.append(
                HealthTimeOffPortion(
                    seg.duty_id,
                    start,
                    end,
                    expires,
                    hours,
                    hours - _hours(left),
                    _hours(left),
                    rate,
                    status,
                    period,
                ),
            )
    if sum((p.hours for p in rows), Fraction()) != sum(
        (_hours(w.ends_at - w.starts_at) for w in covered),
        Fraction(),
    ):
        msg = "The agreement can cover only actual overtime worked"
        raise ValueError(msg)
    if uses:
        msg = "Requested time off exceeds available unexpired hours"
        raise ValueError(msg)
    return tuple(rows)


def price_health_time_off(
    release: UnitQuoteRelease,
    request: HealthTimeOffRequest,
) -> HealthTimeOffResult:
    """Allocate worked hours one for one and retain original overtime rates."""
    request = HealthTimeOffRequest.model_validate(request.model_dump())
    overtime = _cash_overtime(release, request.overtime, split_tiers=True)
    agreement = request.agreement
    agreement.check_history(overtime)
    portions = _allocate(overtime, agreement)
    cash = overtime.prices.total
    triggered = Fraction()
    banked = Fraction()
    for row in portions:
        cash -= row.hours * row.hourly_rate
        if row.status == "banked":
            banked += row.remaining * row.hourly_rate
        else:
            triggered += row.remaining * row.hourly_rate
    return HealthTimeOffResult(
        overtime,
        agreement,
        portions,
        cash,
        triggered,
        cash + triggered,
        banked,
    )


_ON_CALL_UNIT = "24_hours_or_part"
_DAY = timedelta(hours=24)
_ON_CALL_RATES = {
    "monday_to_saturday": Fraction("26.34"),
    "sunday_or_public_holiday": Fraction("52.56"),
}


class HealthOnCallPeriod(TimedExposure):
    """A complete uninterrupted direction and one choice per mixed block."""

    period_id: str
    mixed_at: tuple[AwareDatetime, ...] = ()


class HealthOnCallRequest(QuoteModel):
    """Review roster boundaries, allowance eligibility and any eligible returns."""

    mode: Literal["health_on_call"] = "health_on_call"
    periods: tuple[HealthOnCallPeriod, ...] = Field(min_length=1)
    calendar: HolidayCalendar
    pay_periods: PeriodCalendar
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    grouping: Literal["elapsed_24h_per_period"]
    recall_interaction: Literal["no_returns", "allowance_plus_recalls"]
    recalls: HealthOvertimeRequest | None = None
    eligibility_verified: bool
    history_complete: bool
    roster_review: str

    def checked_periods(self) -> list[HealthOnCallPeriod]:
        """Forbid duplicate or contiguous periods that restart the 24-hour clock."""
        if not self.eligibility_verified or not self.history_complete:
            msg = "Require verified on-call eligibility and complete history"
            raise ValueError(msg)
        ordered = sorted(self.periods, key=lambda p: p.starts_at)
        if len({p.period_id.strip() for p in ordered}) != len(ordered) or any(
            a.ends_at >= b.starts_at for a, b in pairwise(ordered)
        ):
            msg = "Use unique on-call periods and combine continuous duty"
            raise ValueError(msg)
        return ordered

    def checked_recalls(self, release: UnitQuoteRelease) -> HealthOvertimeResult | None:
        """Match each separately priced return to the roster in effect at its start."""
        if self.recalls is None and self.recall_interaction == "no_returns":
            return None
        if (
            self.recalls is None
            or self.recall_interaction != "allowance_plus_recalls"
            or self.recalls.calendar != self.calendar
            or self.recalls.quantity_kind != self.quantity_kind
            or any(
                d.kind != "recall_after_leaving"
                or not any(p.starts_at <= d.starts_at < p.ends_at for p in self.periods)
                for d in self.recalls.duties
            )
        ):
            msg = "Require eligible recalls starting on call with matching evidence"
            raise ValueError(msg)
        return price_health_overtime(release, self.recalls)


@dataclass(frozen=True)
class HealthOnCallBlock:
    """A single charge with elapsed hours on both sides of the rate decision."""

    period_id: str
    starts_at: datetime
    ends_at: datetime
    standard_hours: Fraction
    premium_hours: Fraction
    valued_at: datetime
    quote_id: str
    recall_ids: tuple[str, ...]


@dataclass(frozen=True)
class HealthOnCallResult:
    """Preserve allowance rows separately from any cash recall guarantees."""

    request: HealthOnCallRequest
    effective_at: datetime
    blocks: tuple[HealthOnCallBlock, ...]
    prices: UnitQuoteResult
    recalls: HealthOvertimeResult | None
    total: Fraction
    method_id: Literal["ma000027_on_call_v1"] = "ma000027_on_call_v1"


def health_allowance_start(
    release: UnitQuoteRelease,
    periods: PeriodCalendar,
    zone: ZoneInfo,
) -> datetime:
    """Resolve the shared July 2026 allowance pay-period boundary."""
    local = [b.astimezone(zone) for b in periods.boundaries]
    gaps = {b - a for a, b in pairwise(local)}
    monthly = all(
        (b.year - a.year) * 12 + b.month - a.month == 1
        and b.time() == a.time()
        and b.day == min(local[0].day, monthrange(b.year, b.month)[1])
        for a, b in pairwise(local)
    )
    if not periods.calendar_id.strip() or (
        gaps not in ({timedelta(weeks=1)}, {timedelta(weeks=2)}) and not monthly
    ):
        msg = "Require reviewed weekly, fortnightly or agreed monthly pay periods"
        raise ValueError(msg)
    rule = FirstFullPeriodRule(
        rule_id="ma000027-july-allowances",
        jurisdiction=release.jurisdiction,
        employer=release.employer,
        classification=release.classification,
        timezone=zone.key,
        trigger_at=datetime(2026, 7, 1, tzinfo=zone),
        source_id=HEALTH_AWARD_ID,
        source_sha256=HEALTH_AWARD_SHA256,
        citation="MA000027 clause 23, July 2026 boundary, PR799308 and PR799465",
        reviewed=True,
    )
    return first_full_period(rule, periods, release.sources).starts_at


def _on_call_quote(
    release: UnitQuoteRelease,
    when: datetime,
    calendar: HolidayCalendar,
) -> tuple[UnitQuote, bool]:
    day = when.astimezone(ZoneInfo(calendar.timezone)).date()
    premium = day.weekday() == SUNDAY or holiday_at(when, calendar)
    rate = "sunday_or_public_holiday" if premium else "monday_to_saturday"
    price = health_price(release, day, f"ma000027-on-call-{rate}", _ON_CALL_UNIT)
    if Fraction(price.amount) != _ON_CALL_RATES[rate]:
        msg = "Require the published on-call amount for this edition"
        raise ValueError(msg)
    return price, premium


def _on_call_blocks(
    release: UnitQuoteRelease,
    request: HealthOnCallRequest,
    period: HealthOnCallPeriod,
) -> list[HealthOnCallBlock]:
    calendar = request.calendar
    choices = iter(period.mixed_at)
    duties = (
        sorted(request.recalls.duties, key=lambda d: d.starts_at)
        if request.recalls
        else []
    )
    rows: list[HealthOnCallBlock] = []
    start = period.starts_at
    while start < period.ends_at:
        end = start + min(_DAY, period.ends_at - start)
        cuts = duty_cuts(TimedExposure(starts_at=start, ends_at=end), calendar)
        # Check every date and band, including the part not selected for payment.
        slices = [
            (a, b, *_on_call_quote(release, a, calendar)) for a, b in pairwise(cuts)
        ]
        premium = sum((b - a for a, b, _, high in slices if high), timedelta())
        standard = end - start - premium
        at = start
        if premium and standard:
            choice = next(choices, None)
            if choice is None or not start <= choice.astimezone(UTC) < end:
                msg = "Supply one valuation instant within each mixed block in order"
                raise ValueError(msg)
            at = choice.astimezone(UTC)
        ids = tuple(d.duty_id for d in duties if start <= d.starts_at < end)
        rows.append(
            HealthOnCallBlock(
                period.period_id,
                start,
                end,
                _hours(standard),
                _hours(premium),
                at,
                next(q.quote_id for a, b, q, _ in slices if a <= at < b),
                ids,
            ),
        )
        start = end
    if next(choices, None) is not None:
        msg = "Supply valuation choices only for mixed blocks"
        raise ValueError(msg)
    return rows


def price_health_on_call(
    release: UnitQuoteRelease,
    request: HealthOnCallRequest,
) -> HealthOnCallResult:
    """Price each started 24 hours once and add separately reviewed recalls once."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = HealthOnCallRequest.model_validate(request.model_dump())
    periods = request.checked_periods()
    zone = health_zone(release, request.calendar)
    effective = health_allowance_start(release, request.pay_periods, zone)
    if periods[0].starts_at < effective:
        msg = "On-call period begins before the first full pay period"
        raise ValueError(msg)
    last = (periods[-1].ends_at - timedelta.resolution).astimezone(zone).date()
    if request.quantity_kind == "observed_use" and last > release.as_known_on:
        msg = "Observed on-call duty exceeds the knowledge date"
        raise ValueError(msg)
    recalls = request.checked_recalls(release)
    blocks = tuple(row for p in periods for row in _on_call_blocks(release, request, p))
    quantities = tuple(
        QuoteQuantity(
            quantity_id=f"{row.period_id}:{row.starts_at.isoformat()}",
            quote_id=row.quote_id,
            unit=_ON_CALL_UNIT,
            quantity=Fraction(1),
            valued_on=row.valued_at.astimezone(zone).date(),
            quantity_kind="analyst_assumption",
            basis=request.roster_review,
        )
        for row in blocks
    )
    prices = price_units(release, quantities)
    total = prices.total + recalls.prices.total if recalls else prices.total
    return HealthOnCallResult(request, effective, blocks, prices, recalls, total)
