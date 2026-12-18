# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""MA000027 weekly allowance comparisons for reviewed activities and leave."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Annotated, Literal
lazy from decimal import Decimal
lazy from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field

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
    day: date,
    component: str,
    unit: str,
    expected: str,
) -> UnitQuote:
    price = health_price(release, day, component, unit)
    if price.ends_on < day + _WEEK or Fraction(price.amount) != Fraction(expected):
        msg = f"Require the published {component} {unit} amount for the full week"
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
        for key, unit, amount, bound in _TERMS:
            component = f"ma000027-{key}"
            price = _price(release, day, component, unit, amount)
            limit = _price(release, day, component, "week", bound)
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
