# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit anchored recall minimum windows with actual work kept separate."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from typing import Literal
lazy from collections.abc import Iterable, Iterator, Mapping

type PactsRecallKind = Literal["remote", "complete_remote", "new_workplace"]
type RecallMinimum = timedelta | Mapping[str, timedelta]


@dataclass(frozen=True)
class RecallEvent:
    """One evidenced recall interval for an opaque worker allocation."""

    event_id: str
    allocation_id: str
    starts_at: datetime
    ends_at: datetime


@dataclass(frozen=True)
class PactsRecall(RecallEvent):
    """A reviewed on-call event under the 2024 WA PACTS agreement."""

    kind: PactsRecallKind


@dataclass(frozen=True)
class RecallCall(RecallEvent):
    """Keep the documented commencement of a call alongside its work interval."""

    call_started_at: datetime


@dataclass(frozen=True)
class RecallWindow:
    """An anchored guarantee plus its original non-overlapping work events."""

    method: str
    allocation_id: str
    starts_at: datetime
    minimum_ends_at: datetime
    paid_ends_at: datetime
    events: tuple[RecallEvent, ...]
    worked_microseconds: int
    payable_microseconds: int


@dataclass(frozen=True)
class RollingRecallDecision:
    """Retain the previous event used to decide a further minimum."""

    event: RecallEvent
    previous_event_id: str | None
    minimum_applies: bool


@dataclass(frozen=True)
class RecallPaidInterval:
    """One disjoint minimum or actual-work interval to be priced."""

    kind: Literal["minimum", "actual"]
    event_id: str
    allocation_id: str
    starts_at: datetime
    ends_at: datetime


type RollingRecallMethod = Literal[
    "previous_start_half_open_v1",
    "previous_call_start_half_open_v1",
]


@dataclass(frozen=True)
class RollingRecallPlan:
    """The selected convention, original events and disjoint payable time."""

    method: RollingRecallMethod
    minimum: timedelta
    complete_history: bool
    decisions: tuple[RollingRecallDecision, ...]
    paid_intervals: tuple[RecallPaidInterval, ...]
    worked_microseconds: int
    payable_microseconds: int


@dataclass(frozen=True)
class WaWorkplaceRecall:
    """Original work, direction, outbound journey and next normal duty."""

    event: RecallEvent
    recalled_at: datetime
    on_call: bool
    journey_starts_at: datetime | None
    normal_duty_starts_at: datetime | None


@dataclass(frozen=True)
class WaWorkplaceRecallPlan:
    """Keep work-start decisions and the separately derived paid intervals."""

    method: Literal["wa_previous_start_contiguous_v1"]
    complete_history: bool
    travel_at_two_hours: Literal["include", "exclude"] | None
    recalls: tuple[WaWorkplaceRecall, ...]
    decisions: tuple[RollingRecallDecision, ...]
    eligible_intervals: tuple[RecallPaidInterval, ...]
    paid_intervals: tuple[RecallPaidInterval, ...]
    observed_work_microseconds: int
    payable_microseconds: int


def _micros(value: timedelta) -> int:
    return (value.days * 86400 + value.seconds) * 1000000 + value.microseconds


def _ordered_events[E: RecallEvent](events: tuple[E, ...]) -> list[E]:
    seen: set[str] = set()
    allocation: str | None = None
    for event in events:
        if not event.event_id.strip() or event.event_id in seen:
            msg = "Recall events require unique nonblank identities"
            raise ValueError(msg)
        seen.add(event.event_id)
        if not event.allocation_id.strip():
            msg = "Recall allocation must be nonblank"
            raise ValueError(msg)
        if allocation is not None and allocation != event.allocation_id:
            msg = "Plan one worker allocation at a time"
            raise ValueError(msg)
        allocation = event.allocation_id
        for instant in (event.starts_at, event.ends_at):
            if instant.tzinfo is None or instant.utcoffset() is None:
                msg = "Recall timestamps must be timezone aware"
                raise ValueError(msg)
        if event.ends_at.astimezone(UTC) <= event.starts_at.astimezone(UTC):
            msg = "Recall work interval must be positive"
            raise ValueError(msg)
    ordered = sorted(events, key=lambda e: e.starts_at.astimezone(UTC))
    if any(
        following.starts_at.astimezone(UTC) < prior.ends_at.astimezone(UTC)
        for prior, following in pairwise(ordered)
    ):
        msg = "Recall work intervals overlap"
        raise ValueError(msg)
    return ordered


def pacts_on_call_minima(
    events: tuple[PactsRecall, ...],
    *,
    complete_history: bool,
) -> dict[str, timedelta]:
    """Derive effective anchored minima for reviewed WA PACTS 2024 calls.

    Select clauses 19.10 and 19.11 for eligible on-call work away from normal
    duty. The caller identifies attendance to complete the opening remote
    matter. New workplace recalls cut short the prior guarantee.
    """
    if complete_history is not True:
        msg = "PACTS planning requires complete qualifying history"
        raise ValueError(msg)
    remote = timedelta(hours=1)
    workplace = timedelta(hours=3)
    minima: dict[str, timedelta] = {}
    anchor: PactsRecall | None = None
    for event in _ordered_events(events):
        if event.kind not in ("remote", "complete_remote", "new_workplace"):
            msg = "Unknown PACTS recall kind"
            raise ValueError(msg)
        starts = event.starts_at.astimezone(UTC)
        minima[event.event_id] = remote if event.kind == "remote" else workplace
        if anchor is not None:
            elapsed = starts - anchor.starts_at.astimezone(UTC)
            duration = minima[anchor.event_id]
            if elapsed < duration:
                if event.kind == "remote":
                    continue
                if event.kind == "new_workplace":
                    minima[anchor.event_id] = elapsed
                elif duration == remote:
                    minima[anchor.event_id] = workplace
                    continue
        if event.kind == "complete_remote":
            msg = (
                "Attendance to complete a remote matter requires an open remote minimum"
            )
            raise ValueError(msg)
        anchor = event
    return minima


def plan_recall_windows(
    events: tuple[RecallEvent, ...],
    minimum: RecallMinimum,
    method: Literal["anchored_first_recall_v1"],
) -> tuple[RecallWindow, ...]:
    """Group starts strictly inside the minimum of the triggering recall.

    Supply a shared duration or one reviewed duration per event ID. A grouped
    event does not reset the anchor. Work beyond the guarantee extends payable
    duration. This planner supplies no entitlement or pay rate.
    """
    if method != "anchored_first_recall_v1" or (
        isinstance(minimum, timedelta) and minimum <= timedelta(0)
    ):
        msg = "Select the supported method and a positive minimum"
        raise ValueError(msg)
    ordered = _ordered_events(events)
    event_ids = {event.event_id for event in ordered}
    minima = (
        dict.fromkeys(event_ids, minimum)
        if isinstance(minimum, timedelta)
        else dict(minimum)
    )
    if minima.keys() != event_ids or any(
        duration <= timedelta(0) for duration in minima.values()
    ):
        msg = "Supply one positive minimum per recall event"
        raise ValueError(msg)
    groups: list[list[RecallEvent]] = []
    window_end: datetime | None = None
    for event in ordered:
        start = event.starts_at.astimezone(UTC)
        if window_end is None or start >= window_end:
            groups.append([])
            window_end = start + minima[event.event_id]
        groups[-1].append(event)
    result: list[RecallWindow] = []
    for group in groups:
        start = group[0].starts_at.astimezone(UTC)
        guaranteed_end = start + minima[group[0].event_id]
        paid_end = max(guaranteed_end, group[-1].ends_at.astimezone(UTC))
        worked = sum(
            _micros(e.ends_at.astimezone(UTC) - e.starts_at.astimezone(UTC))
            for e in group
        )
        result.append(
            RecallWindow(
                method,
                group[0].allocation_id,
                start,
                guaranteed_end,
                paid_end,
                tuple(group),
                worked,
                _micros(paid_end - start),
            ),
        )
    return tuple(result)


def _call_start(event: RecallEvent) -> datetime:
    clock = event.call_started_at if isinstance(event, RecallCall) else None
    if clock is None:
        msg = "Every recall needs a documented call commencement"
        raise ValueError(msg)
    if clock.utcoffset() is None:
        msg = "Call commencement must be timezone-aware"
        raise ValueError(msg)
    start = clock.astimezone(UTC)
    if start > event.starts_at.astimezone(UTC):
        msg = "Call commencement cannot be later than the start of work"
        raise ValueError(msg)
    return start


def _rolling_decisions(
    ordered: list[RecallEvent],
    minimum: timedelta,
    *,
    use_call_start: bool = False,
) -> list[RollingRecallDecision]:
    """Select by the stated clock, returning decisions in work order."""
    timed = [
        (
            _call_start(event) if use_call_start else event.starts_at.astimezone(UTC),
            event,
        )
        for event in ordered
    ]
    timed.sort(key=lambda item: item[0])
    decisions: dict[str, RollingRecallDecision] = {}
    previous: tuple[datetime, str] | None = None
    for start, event in timed:
        if previous is not None and start == previous[0]:
            msg = "Call commencements must be distinct to identify the previous call"
            raise ValueError(msg)
        decisions[event.event_id] = RollingRecallDecision(
            event,
            None if previous is None else previous[1],
            previous is None or start - previous[0] >= minimum,
        )
        previous = (start, event.event_id)
    return [decisions[event.event_id] for event in ordered]


def _minimum_intervals(
    decisions: list[RollingRecallDecision],
    eligible: list[RecallEvent],
    minimum: timedelta,
) -> list[RecallPaidInterval]:
    """Place chosen minima from the corresponding eligible payment starts."""
    return [
        RecallPaidInterval(
            "minimum",
            event.event_id,
            event.allocation_id,
            event.starts_at.astimezone(UTC),
            event.starts_at.astimezone(UTC) + minimum,
        )
        for decision, event in zip(decisions, eligible, strict=True)
        if decision.minimum_applies
    ]


def uncovered_intervals(
    starts_at: datetime,
    ends_at: datetime,
    covered: Iterable[tuple[datetime, datetime]],
) -> Iterator[tuple[datetime, datetime]]:
    """Subtract ordered half-open intervals on a common UTC timeline."""
    cursor = starts_at
    for first, last in covered:
        if first >= ends_at:
            break
        if cursor < first:
            yield cursor, first
        cursor = max(cursor, last)
        if cursor >= ends_at:
            return
    if cursor < ends_at:
        yield cursor, ends_at


def _actual_outside_minima(
    event: RecallEvent,
    guarantees: list[RecallPaidInterval],
    first_possible: int,
) -> list[RecallPaidInterval]:
    """Subtract guaranteed time from one original work interval."""
    remaining = (guarantees[index] for index in range(first_possible, len(guarantees)))
    return [
        RecallPaidInterval("actual", event.event_id, event.allocation_id, start, end)
        for start, end in uncovered_intervals(
            event.starts_at.astimezone(UTC),
            event.ends_at.astimezone(UTC),
            ((item.starts_at, item.ends_at) for item in remaining),
        )
    ]


def _rolling_paid_intervals(
    ordered: list[RecallEvent],
    guarantees: list[RecallPaidInterval],
) -> list[RecallPaidInterval]:
    """Retain the union of minima and original work as disjoint intervals."""
    paid = list(guarantees)
    first_possible = 0
    for event in ordered:
        start = event.starts_at.astimezone(UTC)
        while (
            first_possible < len(guarantees)
            and guarantees[first_possible].ends_at <= start
        ):
            first_possible += 1
        paid.extend(_actual_outside_minima(event, guarantees, first_possible))
    paid.sort(key=lambda item: (item.starts_at, item.ends_at))
    return paid


def plan_rolling_recall_payments(
    events: tuple[RecallEvent, ...],
    minimum: timedelta,
    method: RollingRecallMethod,
    *,
    complete_history: bool,
) -> RollingRecallPlan:
    """Plan a selected previous-start convention without paying gaps twice.

    Every supplied event is asserted to be a qualifying recall. The caller
    attests that the history is complete, including that no omitted earlier
    qualifying start affects the first event. Work starts determine eligibility
    in `previous_start_half_open_v1`. The call-start method uses documented
    call commencements. Both place each selected minimum from its work start.
    Work outside the minimum intervals remains payable, excluding gaps.
    """
    if method not in (
        "previous_start_half_open_v1",
        "previous_call_start_half_open_v1",
    ) or minimum <= timedelta(0):
        msg = "Select the supported method and a positive minimum"
        raise ValueError(msg)
    if complete_history is not True:
        msg = "Rolling recall planning requires complete qualifying history"
        raise ValueError(msg)
    ordered = _ordered_events(events)
    decisions = _rolling_decisions(
        ordered,
        minimum,
        use_call_start=method == "previous_call_start_half_open_v1",
    )
    guarantees = _minimum_intervals(decisions, ordered, minimum)
    if any(b.starts_at < a.ends_at for a, b in pairwise(guarantees)):
        msg = "Overlapping recall minimum placements require a reviewed allocation"
        raise ValueError(msg)
    paid = _rolling_paid_intervals(ordered, guarantees)
    return RollingRecallPlan(
        method,
        minimum,
        complete_history,
        tuple(decisions),
        tuple(paid),
        sum(
            _micros(e.ends_at.astimezone(UTC) - e.starts_at.astimezone(UTC))
            for e in ordered
        ),
        sum(_micros(item.ends_at - item.starts_at) for item in paid),
    )


def validate_rolling_recall_plan(plan: RollingRecallPlan) -> None:
    """Require a plan that can be rederived exactly from its original events."""
    checked = plan_rolling_recall_payments(
        tuple(decision.event for decision in plan.decisions),
        plan.minimum,
        plan.method,
        complete_history=plan.complete_history,
    )
    if checked != plan:
        msg = "Recall payment plan does not match its original events"
        raise ValueError(msg)


def _wa_eligible_interval(
    recall: WaWorkplaceRecall,
    travel_at_two_hours: Literal["include", "exclude"] | None,
) -> RecallEvent:
    """Use qualified WA payment boundaries and retain the original work clock."""
    if type(recall.on_call) is not bool:
        msg = "WA recall requires an explicit on-call status"
        raise ValueError(msg)
    for instant in (
        recall.recalled_at,
        recall.journey_starts_at,
        recall.normal_duty_starts_at,
    ):
        if instant is not None and instant.utcoffset() is None:
            msg = "WA recall boundary timestamps must be timezone aware"
            raise ValueError(msg)
    work = recall.event
    work_start = work.starts_at.astimezone(UTC)
    called = recall.recalled_at.astimezone(UTC)
    journey = recall.journey_starts_at
    departure = journey.astimezone(UTC) if journey is not None else work_start
    if not called <= departure <= work_start:
        msg = "WA recall needs ordered direction, journey and work evidence"
        raise ValueError(msg)
    work_end = work.ends_at.astimezone(UTC)
    duty = (
        recall.normal_duty_starts_at.astimezone(UTC)
        if recall.normal_duty_starts_at is not None
        else None
    )
    ends_at = min(work_end, duty) if duty is not None else work_end
    if ends_at <= work_start:
        msg = "WA recall needs a positive work interval before normal duty"
        raise ValueError(msg)
    travel_possible = not recall.on_call and departure < work_start
    lead = duty - called if duty is not None else None
    threshold = timedelta(hours=2)
    if travel_possible and lead == threshold and travel_at_two_hours is None:
        msg = "Select a reviewed travel treatment at the exact two-hour boundary"
        raise ValueError(msg)
    pay_travel = travel_possible and (
        lead is None
        or lead > threshold
        or (lead == threshold and travel_at_two_hours == "include")
    )
    starts_at = departure if pay_travel else work_start
    return RecallEvent(work.event_id, work.allocation_id, starts_at, ends_at)


def plan_wa_workplace_recall_payments(
    recalls: tuple[WaWorkplaceRecall, ...],
    method: Literal["wa_previous_start_contiguous_v1"],
    *,
    complete_history: bool,
    travel_at_two_hours: Literal["include", "exclude"] | None = None,
) -> WaWorkplaceRecallPlan:
    """Apply a reviewed WA previous-work-start and contiguous minimum choice.

    Supply complete qualifying clause 33(2)(a)(i) history. Travel can affect
    payment start. Minimum eligibility uses original work starts. Choose and
    substantiate the supplied placement before using this method for payroll.
    """
    if method != "wa_previous_start_contiguous_v1" or travel_at_two_hours not in (
        None,
        "include",
        "exclude",
    ):
        msg = "Select the WA workplace recall and supported travel conventions"
        raise ValueError(msg)
    if complete_history is not True:
        msg = "WA recall planning requires complete qualifying history"
        raise ValueError(msg)
    ordered = _ordered_events(tuple(recall.event for recall in recalls))
    minimum = timedelta(hours=3)
    decisions = _rolling_decisions(ordered, minimum)
    by_event = {recall.event.event_id: recall for recall in recalls}
    ordered_recalls = tuple(by_event[event.event_id] for event in ordered)
    eligible = [
        _wa_eligible_interval(item, travel_at_two_hours) for item in ordered_recalls
    ]
    if any(
        (following.journey_starts_at or following.event.starts_at).astimezone(UTC)
        < prior.event.ends_at.astimezone(UTC)
        for prior, following in pairwise(ordered_recalls)
    ):
        msg = "WA recall work and journey evidence overlap"
        raise ValueError(msg)
    guarantees = _minimum_intervals(decisions, eligible, minimum)
    if any(b.starts_at < a.ends_at for a, b in pairwise(guarantees)):
        msg = "Overlapping WA minimum placements require a reviewed allocation"
        raise ValueError(msg)
    paid = _rolling_paid_intervals(eligible, guarantees)
    return WaWorkplaceRecallPlan(
        method,
        complete_history,
        travel_at_two_hours,
        ordered_recalls,
        tuple(decisions),
        tuple(
            RecallPaidInterval(
                "actual",
                e.event_id,
                e.allocation_id,
                e.starts_at,
                e.ends_at,
            )
            for e in eligible
        ),
        tuple(paid),
        sum(
            _micros(e.ends_at.astimezone(UTC) - e.starts_at.astimezone(UTC))
            for e in ordered
        ),
        sum(_micros(item.ends_at - item.starts_at) for item in paid),
    )
