# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check an explicitly selected previous-start recall payment convention."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from itertools import combinations
from zoneinfo import ZoneInfo

import pytest

from microcosting_healthworkforce.recall_costing import cost_rolling_recall_payments
from microcosting_healthworkforce.recall_windows import (
    RecallCall,
    RecallEvent,
    plan_rolling_recall_payments,
)
from tests.checks import assert_that
from tests.test_costing import release

START = datetime(2026, 1, 1, 10, tzinfo=UTC)
MINUTE = 60_000_000
METHOD = "previous_start_half_open_v1"
CALL_METHOD = "previous_call_start_half_open_v1"


def event(identity: str, start: int, end: int) -> RecallEvent:
    """Construct one fictional qualifying workplace recall in minutes."""
    return RecallEvent(
        identity,
        "worker",
        START + timedelta(minutes=start),
        START + timedelta(minutes=end),
    )


def recall_call(identity: str, called: int, start: int, end: int) -> RecallCall:
    """Keep both clocks for one fictional recall."""
    return RecallCall(
        identity,
        "worker",
        START + timedelta(minutes=start),
        START + timedelta(minutes=end),
        START + timedelta(minutes=called),
    )


def test_call_commencement_selects_minima_and_work_start_places_them() -> None:
    """A 90-minute call boundary and the dated work ledger use distinct clocks."""
    calls = (
        recall_call("a", 0, 10, 20),
        recall_call("b", 75, 110, 130),
        recall_call("c", 165, 170, 180),
    )
    minimum = timedelta(minutes=90)
    by_work = plan_rolling_recall_payments(
        calls,
        minimum,
        METHOD,
        complete_history=True,
    )
    by_call = plan_rolling_recall_payments(
        (calls[2], calls[0], calls[1]),
        minimum,
        CALL_METHOD,
        complete_history=True,
    )
    assert_that([d.minimum_applies for d in by_work.decisions] == [True, True, False])
    assert_that([d.minimum_applies for d in by_call.decisions] == [True, False, True])
    assert_that([d.event for d in by_call.decisions] == list(calls))
    expected_intervals = [("a", 10, 100), ("b", 110, 130), ("c", 170, 260)]
    assert_that(
        [(r.event_id, r.starts_at, r.ends_at) for r in by_call.paid_intervals]
        == [
            (key, START + timedelta(minutes=first), START + timedelta(minutes=last))
            for key, first, last in expected_intervals
        ],
    )
    worked_minutes, paid_minutes, exact_aud = 40, 200, 200
    assert_that(by_call.worked_microseconds == worked_minutes * MINUTE)
    assert_that(by_call.payable_microseconds == paid_minutes * MINUTE)
    result = cost_rolling_recall_payments(release(), "staff", by_call)
    assert_that(
        Fraction(
            result.ledger.exact_total_numerator,
            result.ledger.exact_total_denominator,
        )
        == exact_aud,
    )


def test_call_order_can_differ_from_work_order() -> None:
    """Earlier work can relate to a later call when dispatch and work diverge."""
    calls = (
        recall_call("second-call", 75, 80, 90),
        recall_call("first-call", 0, 100, 110),
    )
    plan = plan_rolling_recall_payments(
        calls,
        timedelta(minutes=90),
        CALL_METHOD,
        complete_history=True,
    )
    assert_that(
        [
            (d.event.event_id, d.previous_event_id, d.minimum_applies)
            for d in plan.decisions
        ]
        == [("second-call", "first-call", False), ("first-call", None, True)],
    )
    assert_that([r.kind for r in plan.paid_intervals] == ["actual", "minimum"])


@pytest.mark.parametrize(
    ("calls", "message"),
    [
        ((event("a", 0, 10),), "call commencement"),
        ((recall_call("a", 5, 0, 10),), "later than"),
        (
            (
                replace(
                    recall_call("a", 0, 5, 10),
                    call_started_at=START.replace(tzinfo=None),
                ),
            ),
            "timezone-aware",
        ),
        (
            (recall_call("a", 0, 5, 10), recall_call("b", 0, 90, 100)),
            "distinct",
        ),
        (
            (recall_call("a", 0, 80, 85), recall_call("b", 90, 90, 95)),
            "minimum placements",
        ),
    ],
)
def test_reject_unqualified_call_clock(
    calls: tuple[RecallEvent, ...],
    message: str,
) -> None:
    """Require complete clock evidence and disjoint guaranteed placements."""
    with pytest.raises(ValueError, match=message):
        plan_rolling_recall_payments(
            calls,
            timedelta(minutes=90),
            CALL_METHOD,
            complete_history=True,
        )


def test_three_calls_use_the_previous_start_without_paying_a_gap() -> None:
    """The third call has actual pay but no new minimum under this convention."""
    plan = plan_rolling_recall_payments(
        (event("c", 240, 250), event("a", 0, 5), event("b", 120, 130)),
        timedelta(hours=3),
        METHOD,
        complete_history=True,
    )
    assert_that([d.event.event_id for d in plan.decisions] == ["a", "b", "c"])
    assert_that([d.previous_event_id for d in plan.decisions] == [None, "a", "b"])
    assert_that([d.minimum_applies for d in plan.decisions] == [True, False, False])
    assert_that(
        [(p.kind, p.event_id, p.starts_at, p.ends_at) for p in plan.paid_intervals]
        == [
            ("minimum", "a", START, START + timedelta(hours=3)),
            ("actual", "c", START + timedelta(hours=4), START + timedelta(minutes=250)),
        ],
    )
    assert_that(plan.worked_microseconds == 25 * MINUTE)
    assert_that(plan.payable_microseconds == 190 * MINUTE)


def test_work_crossing_a_guarantee_and_boundary_start_are_not_double_paid() -> None:
    """Pay excess work once; an exact boundary starts another minimum."""
    plan = plan_rolling_recall_payments(
        (event("a", 0, 5), event("b", 170, 200), event("c", 350, 355)),
        timedelta(hours=3),
        METHOD,
        complete_history=True,
    )
    assert_that([d.minimum_applies for d in plan.decisions] == [True, False, True])
    assert_that(
        [(p.kind, p.event_id, p.starts_at, p.ends_at) for p in plan.paid_intervals]
        == [
            ("minimum", "a", START, START + timedelta(minutes=180)),
            (
                "actual",
                "b",
                START + timedelta(minutes=180),
                START + timedelta(minutes=200),
            ),
            (
                "minimum",
                "c",
                START + timedelta(minutes=350),
                START + timedelta(minutes=530),
            ),
        ],
    )
    assert_that(plan.worked_microseconds == 40 * MINUTE)
    assert_that(plan.payable_microseconds == 380 * MINUTE)


def test_rolling_cost_uses_actual_paid_intervals_and_dated_rates() -> None:
    """Two hours at 50 plus one and one-sixth at 70 total 545/3."""
    plan = plan_rolling_recall_payments(
        (event("a", 0, 5), event("b", 120, 130), event("c", 240, 250)),
        timedelta(hours=3),
        METHOD,
        complete_history=True,
    )
    result = cost_rolling_recall_payments(release(), "staff", plan)
    assert_that(
        Fraction(
            result.ledger.exact_total_numerator,
            result.ledger.exact_total_denominator,
        )
        == Fraction(545, 3),
    )
    assert_that(
        [r.rate_id for r in result.ledger.rows]
        == [
            "morning",
            "afternoon",
            "afternoon",
        ],
    )
    assert_that(result.plan.payable_microseconds == 190 * MINUTE)
    partial = release().model_copy(update={"rates": (release().rates[0],)})
    with pytest.raises(ValueError, match="coverage"):
        cost_rolling_recall_payments(partial, "staff", plan)
    with pytest.raises(ValueError, match="does not match"):
        cost_rolling_recall_payments(
            release(),
            "staff",
            replace(plan, paid_intervals=plan.paid_intervals[:-1]),
        )


def test_incomplete_or_ambiguous_recall_evidence_is_rejected() -> None:
    """A caller must attest the full qualifying history and supply valid events."""
    with pytest.raises(ValueError, match="complete"):
        plan_rolling_recall_payments(
            (event("a", 0, 5),),
            timedelta(hours=3),
            METHOD,
            complete_history=False,
        )
    with pytest.raises(ValueError, match="overlap"):
        plan_rolling_recall_payments(
            (event("a", 0, 10), event("b", 5, 15)),
            timedelta(hours=3),
            METHOD,
            complete_history=True,
        )
    with pytest.raises(ValueError, match="positive"):
        plan_rolling_recall_payments((), timedelta(0), METHOD, complete_history=True)


def test_rolling_uses_elapsed_time_across_a_daylight_saving_transition() -> None:
    """A repeated clock hour does not shorten or reset the selected window."""
    zone = ZoneInfo("Australia/Sydney")
    start = datetime(2026, 4, 5, 2, 30, tzinfo=zone, fold=0)
    first = start.astimezone(UTC)
    events = (
        RecallEvent("a", "worker", start, first + timedelta(minutes=5)),
        RecallEvent(
            "b",
            "worker",
            first + timedelta(minutes=45),
            first + timedelta(minutes=50),
        ),
    )
    plan = plan_rolling_recall_payments(
        events,
        timedelta(hours=1),
        METHOD,
        complete_history=True,
    )
    assert_that([d.minimum_applies for d in plan.decisions] == [True, False])
    assert_that(plan.payable_microseconds == 60 * MINUTE)


def test_small_histories_match_an_independent_minute_set() -> None:
    """Paid minutes equal the union of selected guarantees and actual work."""
    for starts in combinations(range(0, 12, 2), 3):
        events = tuple(event(str(start), start, start + 1) for start in starts)
        for minimum in (1, 3, 5):
            expected = set(starts)
            for index, start in enumerate(starts):
                if index == 0 or start - starts[index - 1] >= minimum:
                    expected.update(range(start, start + minimum))
            plan = plan_rolling_recall_payments(
                events,
                timedelta(minutes=minimum),
                METHOD,
                complete_history=True,
            )
            paid: set[int] = set()
            for interval in plan.paid_intervals:
                start = int((interval.starts_at - START).total_seconds() // 60)
                end = int((interval.ends_at - START).total_seconds() // 60)
                minutes = set(range(start, end))
                assert_that(paid.isdisjoint(minutes))
                paid.update(minutes)
            assert_that(paid == expected)
            assert_that(plan.payable_microseconds == len(expected) * MINUTE)
