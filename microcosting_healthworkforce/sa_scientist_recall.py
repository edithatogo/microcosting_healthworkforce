# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""SA scientist cash recalls and next-roster recovery, clauses 6.2.7 to 6.2.11."""

from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Literal
from zoneinfo import ZoneInfo
lazy from datetime import date
lazy from decimal import Decimal

lazy from pydantic import AwareDatetime

from microcosting_healthworkforce.capped_overtime import quarter_hour_cash_duration
from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.overtime_intervals import duty_cuts
from microcosting_healthworkforce.recall_exclusions import (
    RecallEpisode,
    RecallExclusionPlan,
    RecallHistory,
    RecallSegment,
    partition_repeat_recalls,
)
from microcosting_healthworkforce.recall_windows import uncovered_intervals
from microcosting_healthworkforce.sa_scientist_overtime import (
    ScientistRates,
    check_scientist_scope,
    elapsed_hours,
    scientist_multiplier,
    scientist_rates,
)
from microcosting_healthworkforce.unit_quotes import QuoteModel
lazy from microcosting_healthworkforce.capped_overtime import PayrollBasisReview
lazy from microcosting_healthworkforce.roster_costing import HolidayCalendar
lazy from microcosting_healthworkforce.started_units import (
    ExposureInterval,
    StartedUnitWindow,
)

_ZONE = ZoneInfo("Australia/Adelaide")
_MINIMUM = timedelta(hours=3)
_REST = timedelta(hours=8)
_ZERO = timedelta()


class SaScientistRecall(QuoteModel):
    """Complete recall-only gap and following paid roster, excluding unpaid breaks."""

    gap: StartedUnitWindow
    following: StartedUnitWindow
    calendar: HolidayCalendar
    scope: Literal["authorised_full_time_workplace_recalls_only"]
    method: Literal[
        "previous_commencement_half_open_v1",
        "first_commencement_half_open_v1",
    ]
    minimum: Literal["elapsed_from_start_daily_tail_at_last_rate"]
    action: Literal["normal", "released", "directed"]
    directed_until: AwareDatetime | None = None
    directed_basis: Literal["ordinary_salary", "overtime_basis"] | None = None
    payroll_basis_review: PayrollBasisReview | None = None


@dataclass(frozen=True)
class RecallTime:
    """Chronological amounts before daily rounding, with no duplicate paid interval."""

    start: datetime
    end: datetime
    actual: bool
    payment: Literal["minimum", "extension", "excluded"]
    multiplier: Decimal


@dataclass(frozen=True)
class RecallDay:
    """Actual time drives base components and tier progression even inside a minimum."""

    day: date
    rates: ScientistRates
    portions: tuple[RecallTime, ...]
    worked_hours: Fraction
    payment_hours: Fraction
    rounding_hours: Fraction
    cash: Fraction
    salary_adjustment: Fraction
    total: Fraction


@dataclass(frozen=True)
class Recovery:
    """Report protected time within paid intervals separately from work."""

    ignored_for_rest: bool
    longest_gap_hours: Fraction
    rest_until: datetime | None
    ordinary_hours: Fraction
    protected_hours: Fraction
    directed_hours: Fraction
    salary_adjustment: Fraction


@dataclass(frozen=True)
class SaScientistRecallCost:
    """One joined ledger for returns and the following roster, excluding prior duty."""

    request: SaScientistRecall
    partition: RecallExclusionPlan
    days: tuple[RecallDay, ...]
    worked_hours: Fraction
    payment_hours: Fraction
    cash: Fraction
    salary_adjustment: Fraction
    rest: Recovery
    roster_cost: Fraction
    total: Fraction


def _check_windows(release: ConditionRelease, request: SaScientistRecall) -> None:
    gap, shift = request.gap, request.following
    for window in (gap, shift):
        check_scientist_scope(release, window, request.calendar)
    paid = shift.checked_intervals()
    if (
        not paid
        or not gap.intervals
        or gap.resource_id != shift.resource_id
        or gap.window_id == shift.window_id
        or gap.ends_at != shift.starts_at
        or gap.ends_at - gap.starts_at < _REST
        or gap.valued_on != gap.starts_at.astimezone(_ZONE).date()
        or shift.valued_on != gap.valued_on + timedelta(days=1)
        or shift.valued_on != shift.starts_at.astimezone(_ZONE).date()
        or (shift.ends_at - timedelta.resolution).astimezone(_ZONE).date()
        != shift.valued_on
        or paid[0].starts_at != shift.starts_at
        or paid[-1].ends_at != shift.ends_at
        or (
            gap.input_kind == "observed_case_evidence"
            and gap.known_on < shift.valued_on
        )
    ):
        msg = "Require one complete gap and next-day paid roster for the same worker"
        raise ValueError(msg)


def _partition(request: SaScientistRecall) -> RecallExclusionPlan:
    gap = request.gap
    calls = gap.checked_intervals()
    if (
        calls[0].starts_at == gap.starts_at
        or calls[-1].ends_at == gap.ends_at
        or any(a.ends_at == b.starts_at for a, b in pairwise(calls))
    ):
        msg = "Exclude continuous duty and supply one interval per separate return"
        raise ValueError(msg)
    episodes = tuple(
        RecallEpisode(
            i.interval_id,
            gap.resource_id,
            i.starts_at,
            (RecallSegment(i.interval_id, "work", i.starts_at, i.ends_at),),
        )
        for i in calls
    )
    return partition_repeat_recalls(
        episodes,
        _MINIMUM,
        RecallHistory(gap.resource_id, gap.starts_at, None, complete=True),
        request.method,
    )


def _boundaries(
    request: SaScientistRecall,
    plan: RecallExclusionPlan,
) -> tuple[list[datetime], dict[datetime, datetime]]:
    """Cut at actual, exclusion, guarantee and calendar edges in UTC."""
    cuts = set(duty_cuts(request.gap, request.calendar))
    guarantees: dict[datetime, datetime] = {}
    for row in plan.recalls:
        start = row.episode.commences_at
        cuts.update((start, row.segments[0].original.ends_at))
        if row.exclusion_ends_at is None or start >= row.exclusion_ends_at:
            stop = start + _MINIMUM
            if stop > request.gap.ends_at:
                msg = "A minimum overlapping the following roster needs separate review"
                raise ValueError(msg)
            guarantees[start] = stop
            cuts.add(stop)
        elif row.segments[0].eligible_starts_at is not None:
            cuts.add(row.segments[0].eligible_starts_at)
    for day in (request.gap.valued_on, request.following.valued_on):
        noon = datetime.combine(day, time(12), tzinfo=_ZONE).astimezone(UTC)
        if request.gap.starts_at < noon < request.gap.ends_at:
            cuts.add(noon)
    return sorted(cuts), guarantees


def _portions(
    request: SaScientistRecall,
    plan: RecallExclusionPlan,
) -> dict[date, list[RecallTime]]:
    """Keep the payment clock independent from actual work and split at rate edges."""
    cuts, guarantees = _boundaries(request, plan)
    by_day: dict[date, list[RecallTime]] = {
        request.gap.valued_on: [],
        request.following.valued_on: [],
    }
    elapsed = dict.fromkeys(by_day, _ZERO)
    calls = iter(r.segments[0] for r in plan.recalls)
    segment = next(calls, None)
    covered_until = request.gap.starts_at
    for start, end in pairwise(cuts):
        if segment is not None and start >= segment.original.ends_at:
            segment = next(calls, None)
        active = (
            segment
            if segment is not None and start >= segment.original.starts_at
            else None
        )
        covered_until = guarantees.get(start, covered_until)
        kind: Literal["minimum", "extension", "excluded"]
        if start < covered_until:
            kind = "minimum"
        elif active is None:
            continue
        elif (
            active.eligible_starts_at is not None and start >= active.eligible_starts_at
        ):
            kind = "extension"
        else:
            kind = "excluded"
        day = start.astimezone(_ZONE).date()
        prior = elapsed[day]
        points = [start, end]
        if active is not None:
            elapsed[day] += end - start
            if prior < _MINIMUM < elapsed[day]:
                points.insert(1, start + (_MINIMUM - prior))
        for a, b in pairwise(points):
            rate = scientist_multiplier(a, prior + (a - start), request.calendar)
            by_day[day].append(RecallTime(a, b, active is not None, kind, rate))
    return by_day


def _price_day(day: date, rates: ScientistRates, rows: list[RecallTime]) -> RecallDay:
    worked = sum((elapsed_hours(p.end - p.start) for p in rows if p.actual), Fraction())
    paid = [p for p in rows if p.payment != "excluded"]
    extra = [p for p in paid if p.payment == "extension"]
    duration = sum((p.end - p.start for p in extra), _ZERO)
    # Each extension follows a qualified three-hour minimum. Never round away
    # a guarantee at midnight or impose another minimum on its remaining tail.
    rounding = elapsed_hours(
        quarter_hour_cash_duration(_MINIMUM + duration) - _MINIMUM - duration,
    )
    weighted = sum(
        (elapsed_hours(p.end - p.start) * Fraction(p.multiplier) for p in paid),
        Fraction(),
    )
    if rounding:
        rate = extra[-1].multiplier
        available = sum(
            (elapsed_hours(p.end - p.start) for p in extra if p.multiplier == rate),
            Fraction(),
        )
        if available + rounding < 0:
            msg = "Last extension rate cannot absorb the rounding adjustment"
            raise ValueError(msg)
        weighted += rounding * Fraction(rate)
    hours = sum((elapsed_hours(p.end - p.start) for p in paid), rounding)
    cash = rates.basis * weighted
    adjustment = cash - worked * rates.salary
    return RecallDay(
        day,
        rates,
        tuple(rows),
        worked,
        hours,
        rounding,
        cash,
        adjustment,
        worked * sum(rates.components.values(), Fraction()) + adjustment,
    )


def _overlap(
    paid: tuple[ExposureInterval, ...],
    start: datetime,
    end: datetime,
) -> Fraction:
    return sum(
        (
            elapsed_hours(max(_ZERO, min(end, i.ends_at) - max(start, i.starts_at)))
            for i in paid
        ),
        Fraction(),
    )


def _recovery(
    request: SaScientistRecall,
    worked: Fraction,
    rates: ScientistRates,
) -> Recovery:
    gap, shift = request.gap, request.following
    calls = gap.checked_intervals()
    free = uncovered_intervals(
        gap.starts_at,
        gap.ends_at,
        ((i.starts_at, i.ends_at) for i in calls),
    )
    longest = max(end - start for start, end in free)
    ignored = worked < elapsed_hours(_MINIMUM)
    if (ignored or longest >= _REST) != (request.action == "normal"):
        msg = "Choose the roster response that matches the actual work and rest gaps"
        raise ValueError(msg)
    paid = shift.checked_intervals()
    released = shift.starts_at
    until = None
    adjustment = Fraction()
    if request.action == "directed":
        if (
            request.directed_until is None
            or request.directed_basis is None
            or not any(i.starts_at < request.directed_until <= i.ends_at for i in paid)
        ):
            msg = (
                "A directed return needs an explicit basis and release within paid duty"
            )
            raise ValueError(msg)
        released = request.directed_until.astimezone(UTC)
        until = released + _REST
        rate = (
            rates.salary if request.directed_basis == "ordinary_salary" else rates.basis
        )
        adjustment = _overlap(paid, shift.starts_at, released) * (
            2 * rate - rates.salary
        )
    elif request.directed_until is not None or request.directed_basis is not None:
        msg = "Direction details require a directed return"
        raise ValueError(msg)
    elif request.action == "released":
        until = calls[-1].ends_at + _REST
    directed = _overlap(paid, shift.starts_at, released)
    protected = _overlap(paid, released, until) if until else Fraction()
    ordinary = _overlap(paid, shift.starts_at, shift.ends_at) - directed - protected
    return Recovery(
        ignored,
        elapsed_hours(longest),
        until,
        ordinary,
        protected,
        directed,
        adjustment,
    )


def cost_sa_scientist_recall(
    release: ConditionRelease,
    request: SaScientistRecall,
) -> SaScientistRecallCost:
    """Reconcile a reviewed recall chain and recovery without charging salary twice."""
    release = ConditionRelease.model_validate(release.model_dump())
    request = SaScientistRecall.model_validate(request.model_dump())
    _check_windows(release, request)
    plan = _partition(request)
    pieces = _portions(request, plan)
    days = tuple(
        _price_day(
            w.valued_on,
            scientist_rates(release, w, request.payroll_basis_review),
            pieces[w.valued_on],
        )
        for w in (request.gap, request.following)
    )
    worked = sum((d.worked_hours for d in days), Fraction())
    rates = days[-1].rates
    rest = _recovery(request, worked, rates)
    roster_cost = (
        rest.protected_hours + rest.ordinary_hours + rest.directed_hours
    ) * sum(rates.components.values(), Fraction()) + rest.salary_adjustment
    return SaScientistRecallCost(
        request,
        plan,
        days,
        worked,
        sum((d.payment_hours for d in days), Fraction()),
        sum((d.cash for d in days), Fraction()),
        sum((d.salary_adjustment for d in days), Fraction()),
        rest,
        roster_cost,
        sum((d.total for d in days), roster_cost),
    )
