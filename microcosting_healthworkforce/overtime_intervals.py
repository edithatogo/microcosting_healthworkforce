# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Shared elapsed-time arithmetic for two-hour overtime tiers and recall floors."""

from calendar import SUNDAY
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import NamedTuple
from zoneinfo import ZoneInfo

from microcosting_healthworkforce.started_units import local_day_portions
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar
lazy from microcosting_healthworkforce.started_units import TimedExposure
lazy from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease

FIRST_TIER_HOURS = 2
_HOUR_US = timedelta(hours=1) // timedelta.resolution


def check_calendar_source(release: UnitQuoteRelease, calendar: HolidayCalendar) -> None:
    """Check both ends of the calendar against the release scope and knowledge date."""
    if calendar.jurisdiction != release.jurisdiction:
        msg = "Require a calendar for the release jurisdiction"
        raise ValueError(msg)
    for day in (calendar.effective_from, calendar.effective_to - timedelta(days=1)):
        source = release.sources.require_applicable(
            calendar.source_id,
            day,
            release.jurisdiction,
            release.employer,
            release.classification,
        )
        source.require_published_by(release.as_known_on).require_retrieved_by(
            release.as_known_on,
        )
        if source.sha256 != calendar.source_sha256:
            msg = "Holiday calendar hash mismatch"
            raise ValueError(msg)


def duty_cuts(duty: TimedExposure, calendar: HolidayCalendar) -> list[datetime]:
    """Split a covered interval at local midnight and both edges of timed holidays."""
    zone = ZoneInfo(calendar.timezone)
    first = duty.starts_at.astimezone(zone).date()
    last = (duty.ends_at - timedelta.resolution).astimezone(zone).date()
    if not calendar.effective_from <= first <= last < calendar.effective_to:
        msg = "Interval exceeds the reviewed calendar"
        raise ValueError(msg)
    cuts = {duty.starts_at}
    cursor = duty.starts_at
    for part in local_day_portions(duty, zone):
        cursor += timedelta(microseconds=part.microseconds)
        cuts.add(cursor)
    cuts.update(
        boundary
        for holiday in calendar.part_day_holidays
        for boundary in (holiday.starts_at, holiday.ends_at)
        if duty.starts_at < boundary < duty.ends_at
    )
    return sorted(cuts)


def holiday_at(when: datetime, calendar: HolidayCalendar) -> bool:
    """Treat the end of a part-day holiday as exclusive."""
    day = when.astimezone(ZoneInfo(calendar.timezone)).date()
    return day in calendar.holidays or any(
        p.starts_at <= when < p.ends_at for p in calendar.part_day_holidays
    )


def overtime_hours(
    hours: Fraction,
    prior: Fraction,
    when: datetime,
    calendar: HolidayCalendar,
) -> Fraction:
    """Apply one total multiplier and retain the cumulative first-two-hour clock."""
    if holiday_at(when, calendar):
        return hours * Fraction(5, 2)
    if when.astimezone(ZoneInfo(calendar.timezone)).weekday() == SUNDAY:
        return hours * 2
    first = min(hours, max(Fraction(), FIRST_TIER_HOURS - prior))
    return hours * 2 - first / 2


class OvertimePortion(NamedTuple):
    """A real interval with an independently allocated payment increment."""

    starts_at: datetime
    ends_at: datetime
    worked_hours: Fraction
    minimum_increment_hours: Fraction
    weighted_hours: Fraction


def overtime_portions(
    cuts: list[datetime],
    calendar: HolidayCalendar,
    minimum: timedelta,
    minimum_at: datetime | None,
) -> list[OvertimePortion]:
    """Price actual time first, then value any shortfall on one reviewed segment."""
    elapsed = cuts[-1] - cuts[0]
    worked = Fraction(elapsed // timedelta.resolution, _HOUR_US)
    extra = max(
        Fraction(),
        Fraction(minimum // timedelta.resolution, _HOUR_US) - worked,
    )
    if (minimum_at is not None) != bool(extra and cuts[1] != cuts[-1]):
        msg = "Specify minimum_at only for a split duty below its minimum"
        raise ValueError(msg)
    at = cuts[0] if minimum_at is None else minimum_at.astimezone(UTC)
    if not cuts[0] <= at < cuts[-1]:
        msg = "The minimum valuation instant must lie inside this duty"
        raise ValueError(msg)
    rows: list[OvertimePortion] = []
    prior = Fraction()
    for start, end in pairwise(cuts):
        hours = Fraction((end - start) // timedelta.resolution, _HOUR_US)
        increment = extra if start <= at < end else Fraction()
        weighted = overtime_hours(hours, prior, start, calendar)
        if increment:
            weighted += overtime_hours(increment, worked, start, calendar)
        rows.append(OvertimePortion(start, end, hours, increment, weighted))
        prior += hours
    return rows
