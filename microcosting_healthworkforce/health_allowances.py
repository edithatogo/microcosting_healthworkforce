# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""MA000027 activity, weekly allowance and leave comparisons."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal
lazy from decimal import Decimal
lazy from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, field_validator

from microcosting_healthworkforce.health_overtime import (
    health_allowance_start,
    health_price,
    health_zone,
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
lazy from microcosting_healthworkforce.pay_period_effective import PeriodCalendar
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar

_WEEK = timedelta(weeks=1)
_HOUR = timedelta(hours=1) // timedelta.resolution
_PRIOR_WEEKS = 4
_PERSONAL_LIMIT = timedelta(days=21)
_TERMS = (
    ("nauseous", "hour_or_part", "0.61", "3.29"),
    ("interpreting", "occasion", "1.34", "15.49"),
    ("uniform", "shift", "1.26", "6.41"),
    ("laundry", "shift", "0.33", "1.53"),
)


class HealthAllowanceShift(TimedExposure):
    """One shift with independent agreed uniform and laundering eligibility."""

    shift_id: str
    uniform: bool
    laundry: bool


class HealthUniformLeave(QuoteModel):
    """One whole leave spell and the reviewed share falling in this week."""

    kind: Literal["long_service", "personal_carer", "other"]
    starts_on: date
    ends_before: date
    share: Decimal = Field(gt=0, le=1, allow_inf_nan=False)
    basis: Literal["weekly", "prior_four", "excluded"]
    prior_payments: tuple[
        Annotated[Decimal, Field(ge=0, allow_inf_nan=False)],
        ...,
    ] = ()

    def payment(self, weekly: Fraction) -> Fraction:
        """Apply the four preceding payments or the weekly amount where eligible."""
        excluded = self.kind == "long_service" or (
            self.kind == "personal_carer"
            and self.ends_before - self.starts_on > _PERSONAL_LIMIT
        )
        if excluded != (self.basis == "excluded") or len(self.prior_payments) != (
            _PRIOR_WEEKS if self.basis == "prior_four" else 0
        ):
            msg = "Check uniform leave exclusion and the four-week payment history"
            raise ValueError(msg)
        if excluded:
            return Fraction()
        amount = weekly
        if self.basis == "prior_four":
            amount = sum(map(Fraction, self.prior_payments), Fraction()) / _PRIOR_WEEKS
        return amount * Fraction(self.share)


class HealthAllowanceWeek(QuoteModel):
    """Complete paid shifts, qualifying work and occasional interpreting events."""

    starts_on: date
    shifts: tuple[HealthAllowanceShift, ...]
    nauseous: tuple[TimedExposure, ...]
    interpreting: tuple[AwareDatetime, ...]
    leave: HealthUniformLeave | None = None

    def check_dates(self, zone: ZoneInfo) -> None:
        """Bound each input to one local week and exclude concurrent leave."""
        end = self.starts_on + _WEEK
        if self.leave:
            first = max(self.starts_on, self.leave.starts_on)
            last = min(end, self.leave.ends_before)
            if first >= last or (last - first == _WEEK and self.leave.share != 1):
                msg = "Check uniform leave dates and full-week share"
                raise ValueError(msg)
        for group in (self.shifts, self.nauseous):
            ordered = sorted(group, key=lambda p: p.starts_at)
            if any(
                a.ends_at > b.starts_at
                or (group is self.nauseous and a.ends_at == b.starts_at)
                for a, b in pairwise(ordered)
            ):
                msg = "Remove overlap and join continuous exposures in the week"
                raise ValueError(msg)
            for item in ordered:
                self._check_days(
                    item.starts_at,
                    item.ends_at - timedelta.resolution,
                    zone,
                )
        events = {when.astimezone(UTC) for when in self.interpreting}
        if len(events) != len(self.interpreting):
            msg = "Require distinct interpreting occasions in the week"
            raise ValueError(msg)
        for event in events:
            self._check_days(event, event, zone)

    def _check_days(self, start: datetime, last: datetime, zone: ZoneInfo) -> None:
        first = start.astimezone(zone).date()
        final = last.astimezone(zone).date()
        if not self.starts_on <= first <= final < self.starts_on + _WEEK or (
            self.leave
            and first < self.leave.ends_before
            and final >= self.leave.starts_on
        ):
            msg = "Keep activity within its week and outside the leave spell"
            raise ValueError(msg)

    def counts(self, grouping: str) -> dict[str, int]:
        """Count each eligible shift once and round only the agreed exposure groups."""
        times = [
            (p.ends_at - p.starts_at) // timedelta.resolution for p in self.nauseous
        ]
        if grouping == "weekly_elapsed":
            times = [sum(times)]
        return {
            "nauseous": sum(started_unit_count(n, _HOUR) for n in times),
            "interpreting": len(self.interpreting),
            "uniform": sum(s.uniform for s in self.shifts),
            "laundry": sum(s.laundry for s in self.shifts),
        }


def _check_spells(weeks: list[HealthAllowanceWeek], cutoff: date | None) -> None:
    for week in weeks:
        if (
            week.leave
            and cutoff
            and week.leave.ends_before - timedelta(days=1) > cutoff
        ):
            msg = "Observed leave spell exceeds the release knowledge date"
            raise ValueError(msg)
    for current, following in pairwise(weeks):
        a, b = current.leave, following.leave
        spans_boundary = (a and a.ends_before > following.starts_on) or (
            b and b.starts_on < following.starts_on
        )
        if spans_boundary and (
            not a
            or not b
            or a.model_dump(exclude={"share"}) != b.model_dump(exclude={"share"})
        ):
            msg = "Carry the same leave and history through each week"
            raise ValueError(msg)


class HealthWeeklyRequest(QuoteModel):
    """One appointment and its reviewed, consecutive seven-day weeks."""

    mode: Literal["health_weekly_allowances"] = "health_weekly_allowances"
    weeks: tuple[HealthAllowanceWeek, ...] = Field(min_length=1)
    calendar: HolidayCalendar
    pay_periods: PeriodCalendar
    quantity_kind: Literal["analyst_assumption", "observed_use"]
    history_complete: bool
    eligibility_verified: bool
    nauseous_grouping: Literal["weekly_elapsed", "per_period"]
    review: str

    def checked_weeks(
        self,
        release: UnitQuoteRelease,
        zone: ZoneInfo,
    ) -> list[HealthAllowanceWeek]:
        """Validate chronology and the publication boundary before pricing."""
        if not self.history_complete or not self.eligibility_verified:
            msg = "Require complete weekly history and verified eligibility"
            raise ValueError(msg)
        weeks = sorted(self.weeks, key=lambda w: w.starts_on)
        start = weeks[0].starts_on
        end = weeks[-1].starts_on + _WEEK
        if any(a.starts_on + _WEEK != b.starts_on for a, b in pairwise(weeks)):
            msg = "Require consecutive nonoverlapping weeks"
            raise ValueError(msg)
        if (
            not self.calendar.effective_from
            <= start
            < end
            <= self.calendar.effective_to
        ):
            msg = "Weeks must fall inside the reviewed calendar"
            raise ValueError(msg)
        if datetime.combine(start, time.min, zone) < health_allowance_start(
            release,
            self.pay_periods,
            zone,
        ):
            msg = "Start the week on or after the first full pay period"
            raise ValueError(msg)
        if (
            self.quantity_kind == "observed_use"
            and end - timedelta(days=1) > release.as_known_on
        ):
            msg = "Observed weeks exceed the release knowledge date"
            raise ValueError(msg)
        ids = [s.shift_id.strip() for w in weeks for s in w.shifts]
        if len(set(ids)) != len(ids):
            msg = "Require unique shift IDs across weeks"
            raise ValueError(msg)
        for week in weeks:
            week.check_dates(zone)
        _check_spells(
            weeks,
            release.as_known_on if self.quantity_kind == "observed_use" else None,
        )
        return weeks


@dataclass(frozen=True)
class HealthWeeklyAmount:
    """One comparison, with signed adjustment from the raw activity cost."""

    starts_on: date
    component: str
    limit: UnitQuote
    leave: Fraction
    adjustment: Fraction
    paid: Fraction


@dataclass(frozen=True)
class HealthWeeklyResult:
    """Bind the paid total and unadjusted activity to the reviewed release."""

    request: HealthWeeklyRequest
    raw: UnitQuoteResult
    rows: tuple[HealthWeeklyAmount, ...]
    total: Fraction
    method_id: Literal["ma000027_weekly_allowances_v1"] = (
        "ma000027_weekly_allowances_v1"
    )


def _price(
    release: UnitQuoteRelease,
    period: tuple[date, date],
    component: str,
    unit: str,
    expected: str,
) -> UnitQuote:
    day, end = period
    price = health_price(release, day, component, unit)
    if price.ends_on < end or Fraction(price.amount) != Fraction(expected):
        msg = f"Require the published {component} {unit} amount for the full interval"
        raise ValueError(msg)
    return price


def price_health_weekly(
    release: UnitQuoteRelease,
    request: HealthWeeklyRequest,
) -> HealthWeeklyResult:
    """Apply one positive-use floor and three caps to each reviewed week."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = HealthWeeklyRequest.model_validate(request.model_dump())
    zone = health_zone(release, request.calendar)
    weeks = request.checked_weeks(release, zone)
    quantities: list[QuoteQuantity] = []
    rows: list[HealthWeeklyAmount] = []
    for week in weeks:
        counts = week.counts(request.nauseous_grouping)
        day = week.starts_on
        period = (day, day + _WEEK)
        for key, unit, amount, bound in _TERMS:
            component = f"ma000027-{key}"
            price = _price(release, period, component, unit, amount)
            limit = _price(release, period, component, "week", bound)
            threshold = Fraction(limit.amount)
            units = counts[key]
            quantities.append(
                QuoteQuantity(
                    quantity_id=f"{key}:{day}",
                    quote_id=price.quote_id,
                    unit=unit,
                    quantity=Fraction(units),
                    valued_on=day,
                    quantity_kind="analyst_assumption",
                    basis=request.review,
                ),
            )
            raw = Fraction(price.amount) * units
            leave = (
                week.leave.payment(threshold)
                if week.leave and key == "uniform"
                else Fraction()
            )
            paid = (
                max(raw, threshold)
                if key == "nauseous" and units
                else min(raw + leave, threshold)
            )
            rows.append(
                HealthWeeklyAmount(day, component, limit, leave, paid - raw, paid),
            )
    raw_prices = price_units(release, tuple(quantities))
    return HealthWeeklyResult(
        request,
        raw_prices,
        tuple(rows),
        sum((r.paid for r in rows), Fraction()),
    )


_SITE_CUTOFF = date(1991, 8, 8)
_LOW_HEAT = 40
_HIGH_HEAT = 46
_REST_MINUTES = 20
_ACTIVITY_PRICES = {
    "heat-40-to-46": ("hour_or_part", "0.61"),
    "heat-over-46": ("hour_or_part", "0.73"),
    "meal": ("occasion", "17.30"),
    "further-meal": ("occasion", "15.60"),
    "tools": ("week", "13.41"),
    "vehicle": ("km", "1.01"),
}
_BOARD = {
    "adult": Fraction("-36.83"),
    "trainee": Fraction("-16.64"),
    "none": Fraction(),
}


class _WorkGroup(QuoteModel):
    """A single reviewed group of work intervals, excluding gaps and guarantees."""

    entry_id: str
    work: tuple[TimedExposure, ...] = Field(min_length=1)

    @field_validator("work")
    @classmethod
    def ordered(cls, work: tuple[TimedExposure, ...]) -> tuple[TimedExposure, ...]:
        """Keep only the actual time spent working, counted once."""
        ordered = sorted(work, key=lambda w: w.starts_at)
        if any(a.ends_at > b.starts_at for a, b in pairwise(ordered)):
            msg = "Remove overlapping work intervals"
            raise ValueError(msg)
        return tuple(ordered)

    def elapsed(self, after: datetime | None = None) -> int:
        """Return exact working microseconds after an optional local finish."""
        return sum(
            max(
                0,
                (w.ends_at - max(w.starts_at, after or w.starts_at))
                // timedelta.resolution,
            )
            for w in self.work
        )


class HealthHeatGroup(_WorkGroup):
    """One employer-measured temperature group, with paid rest kept separate."""

    celsius: Decimal = Field(allow_inf_nan=False)
    employer_measured: bool
    site_since: date
    artificial: bool
    shade: bool
    rounding: Literal["all_started_hours"]
    rest_basis: Literal["continuing_work", "completed_pairs"]

    @property
    def band(self) -> str | None:
        """Distinguish genuine band changes from a split at the same rate."""
        if self.celsius > _HIGH_HEAT:
            return "heat-over-46"
        return "heat-40-to-46" if self.celsius > _LOW_HEAT else None

    def amounts(self, day: date) -> tuple[str, int, int]:
        """Count qualifying started hours and independently model paid rest."""
        if not self.employer_measured or self.site_since > day:
            msg = (
                "Require employer measurement and service at the site by the work date"
            )
            raise ValueError(msg)
        elapsed = self.elapsed()
        band = self.band
        paid = (
            self.shade
            and self.artificial
            and self.site_since < _SITE_CUTOFF
            and band is not None
            and elapsed > _HOUR
        )
        rests = 0
        if band == "heat-over-46" and elapsed > 2 * _HOUR:
            rests, remainder = divmod(elapsed, 2 * _HOUR)
            if self.rest_basis == "continuing_work" and not remainder:
                rests -= 1
        return (
            band or "heat-40-to-46",
            started_unit_count(elapsed, _HOUR) if paid else 0,
            rests * _REST_MINUTES,
        )


class HealthMealShift(_WorkGroup):
    """One shift's actual overtime, with the alternative meal provision recorded."""

    required: bool
    shiftworker: bool
    usual_finish: AwareDatetime | None = None
    provision: Literal["cash", "supplied", "return_home"]
    further_after_supply: bool | None = None
    same_day_requested: bool

    def counts(self) -> tuple[int, int]:
        """Apply the one-hour trigger and the separate four-hour threshold."""
        if self.shiftworker == (self.usual_finish is not None):
            msg = "Supply a usual finish only for a non-shiftworker"
            raise ValueError(msg)
        qualifies = (
            self.required
            and self.provision != "return_home"
            and self.elapsed(self.usual_finish) > _HOUR
        )
        further = qualifies and self.elapsed() > 4 * _HOUR
        supplied = self.provision == "supplied"
        if (further and supplied) != (self.further_after_supply is not None):
            msg = "Review the further payment only after a qualifying supplied meal"
            raise ValueError(msg)
        return int(qualifies and not supplied), int(
            further and (not supplied or self.further_after_supply is True),
        )


class HealthExpenseWeek(QuoteModel):
    """One complete week of reviewed tools and employer-provided board and lodging."""

    starts_on: date
    tools: Literal["chef_or_cook_missing_tools", "tools_provided", "other_role"]
    board: Literal["adult", "trainee", "none"]
    cafeteria: bool


class HealthTrip(QuoteModel):
    """Actual journey and evidence for the minimum own-vehicle rate."""

    entry_id: str
    day: date
    km: Decimal = Field(gt=0, allow_inf_nan=False)
    own_vehicle: bool
    required: bool
    authorised: bool
    on_duty: bool

    def distance(self) -> Fraction:
        """Keep the reviewed distance exact even at fractional kilometres."""
        if self.own_vehicle and self.required and self.authorised and self.on_duty:
            return Fraction(self.km)
        return Fraction()


def _work_conflict(a: _WorkGroup, b: _WorkGroup) -> bool:
    """Adjacent work can change heat bands without a gap or a new shift."""
    end, start = a.work[-1].ends_at, b.work[0].starts_at
    if (
        end == start
        and isinstance(a, HealthHeatGroup)
        and isinstance(b, HealthHeatGroup)
    ):
        return a.band == b.band
    return end >= start


class HealthActivityRequest(QuoteModel):
    """Reviewed clause 23 activity for one appointment and one source edition."""

    mode: Literal["health_activity"] = "health_activity"
    heat: tuple[HealthHeatGroup, ...]
    meals: tuple[HealthMealShift, ...]
    weeks: tuple[HealthExpenseWeek, ...]
    trips: tuple[HealthTrip, ...]
    calendar: HolidayCalendar
    pay_periods: PeriodCalendar
    quantity_kind: Literal["analyst_assumption", "observed_use"]
    history_complete: bool
    eligibility_verified: bool
    review: str

    def check_history(self) -> None:
        """Prevent duplicate billing within each kind of work or week."""
        if not self.eligibility_verified or not self.history_complete:
            msg = "Require reviewed eligibility and complete activity history"
            raise ValueError(msg)
        ids = [item.entry_id.strip() for item in (*self.heat, *self.meals, *self.trips)]
        if (not ids and not self.weeks) or len(ids) != len(set(ids)):
            msg = "Require activity with unique entry IDs"
            raise ValueError(msg)
        for groups in (self.heat, self.meals):
            ordered = sorted(groups, key=lambda g: g.work[0].starts_at)
            if any(_work_conflict(a, b) for a, b in pairwise(ordered)):
                msg = "Review overlapping groups and join continuous work in one band"
                raise ValueError(msg)
        days = sorted(w.starts_on for w in self.weeks)
        if any(a == b or (b - a) % _WEEK for a, b in pairwise(days)):
            msg = "Require distinct, aligned expense weeks"
            raise ValueError(msg)


@dataclass(frozen=True)
class HealthBoardReduction:
    """Signed clause 23.3(d) reductions from the same checked weekly edition."""

    starts_on: date
    board: Fraction
    cafeteria: Fraction
    source_id: str
    source_sha256: str
    citation: str = "MA000027 clause 23.3(d), Schedule D.2.2"


@dataclass(frozen=True)
class HealthActivityResult:
    """Only the signed adjustment is added to other independently reviewed costs."""

    request: HealthActivityRequest
    effective_from: datetime
    prices: UnitQuoteResult
    reductions: tuple[HealthBoardReduction, ...]
    rest_minutes: dict[str, int]
    total: Fraction
    method_id: Literal["ma000027_activity_v1"] = "ma000027_activity_v1"


@dataclass
class _ActivityLedger:
    release: UnitQuoteRelease
    request: HealthActivityRequest
    zone: ZoneInfo
    effective: datetime
    entries: list[QuoteQuantity]

    def add(
        self,
        item: _WorkGroup | HealthExpenseWeek | HealthTrip,
        key: str,
        units: int | Fraction,
    ) -> UnitQuote:
        first, last, entry = self._window(item)
        unit, expected = _ACTIVITY_PRICES[key]
        price = _price(
            self.release,
            (first, last + timedelta(days=1)),
            f"ma000027-{key}",
            unit,
            expected,
        )
        self.entries.append(
            QuoteQuantity(
                quantity_id=f"{key}:{entry}",
                quote_id=price.quote_id,
                unit=unit,
                quantity=Fraction(units),
                valued_on=first,
                quantity_kind="analyst_assumption",
                basis=self.request.review,
            ),
        )
        return price

    def _window(
        self,
        item: _WorkGroup | HealthExpenseWeek | HealthTrip,
    ) -> tuple[date, date, str]:
        if isinstance(item, _WorkGroup):
            start = item.work[0].starts_at
            last = (
                (item.work[-1].ends_at - timedelta.resolution)
                .astimezone(self.zone)
                .date()
            )
            entry = item.entry_id
        else:
            week = isinstance(item, HealthExpenseWeek)
            day = item.starts_on if week else item.day
            start = datetime.combine(day, time.min, self.zone)
            last = day + _WEEK - timedelta(days=1) if week else day
            entry = str(day) if week else item.entry_id
        first = start.astimezone(self.zone).date()
        calendar = self.request.calendar
        if (
            start < self.effective
            or not calendar.effective_from <= first <= last < calendar.effective_to
        ):
            msg = "Require a covered activity after the first full pay period starts"
            raise ValueError(msg)
        if (
            self.request.quantity_kind == "observed_use"
            and last > self.release.as_known_on
        ):
            msg = "Observed activity exceeds the release knowledge date"
            raise ValueError(msg)
        return first, last, entry

    def expense_week(self, week: HealthExpenseWeek) -> HealthBoardReduction:
        if week.cafeteria and week.board == "none":
            msg = "The cafeteria reduction requires board and lodging"
            raise ValueError(msg)
        rate = self.add(week, "tools", int(week.tools == "chef_or_cook_missing_tools"))
        return HealthBoardReduction(
            week.starts_on,
            _BOARD[week.board],
            Fraction("-22.93") if week.cafeteria else Fraction(),
            rate.source_id,
            rate.source_sha256,
        )


def price_health_activity(
    release: UnitQuoteRelease,
    request: HealthActivityRequest,
) -> HealthActivityResult:
    """Compare heat, meals, tools and distance offset by board, without wages."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = HealthActivityRequest.model_validate(request.model_dump())
    request.check_history()
    zone = health_zone(release, request.calendar)
    effective = health_allowance_start(release, request.pay_periods, zone)
    ledger = _ActivityLedger(release, request, zone, effective, [])
    rest: dict[str, int] = {}
    for group in request.heat:
        key, hours, minutes = group.amounts(
            group.work[0].starts_at.astimezone(zone).date(),
        )
        ledger.add(group, key, hours)
        rest[group.entry_id] = minutes
    for shift in request.meals:
        first, further = shift.counts()
        ledger.add(shift, "meal", first)
        ledger.add(shift, "further-meal", further)
    for trip in request.trips:
        ledger.add(trip, "vehicle", trip.distance())
    reductions = tuple(ledger.expense_week(w) for w in request.weeks)
    prices = price_units(release, tuple(ledger.entries))
    total = prices.total + sum(r.board + r.cafeteria for r in reductions)
    return HealthActivityResult(request, effective, prices, reductions, rest, total)
