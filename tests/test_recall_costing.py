# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Recall guarantees compose with explicit effective-dated rates."""

from datetime import UTC, datetime, timedelta
from fractions import Fraction

import pytest

from microcosting_healthworkforce.recall_costing import cost_recall_windows
from microcosting_healthworkforce.recall_windows import (
    PactsRecall,
    PactsRecallKind,
    RecallEvent,
    pacts_on_call_minima,
    plan_recall_windows,
)
from tests.checks import assert_that
from tests.test_costing import release


def test_recall_window_crosses_rate_change_with_work_separate() -> None:
    """Ten minutes at 50/hour and twenty at 70/hour cost exactly 95/3."""
    start = datetime(2026, 1, 1, 11, 50, tzinfo=UTC)
    events = (
        RecallEvent("a", "worker", start, start + timedelta(minutes=5)),
        RecallEvent(
            "b",
            "worker",
            start + timedelta(minutes=15),
            start + timedelta(minutes=20),
        ),
    )
    result = cost_recall_windows(
        release(),
        "staff",
        events,
        timedelta(minutes=30),
        "anchored_first_recall_v1",
    )
    assert_that(
        Fraction(
            result.ledger.exact_total_numerator,
            result.ledger.exact_total_denominator,
        )
        == Fraction(95, 3),
    )
    assert_that([r.rate_id for r in result.ledger.rows] == ["morning", "afternoon"])
    minute_microseconds = 60 * 1_000_000
    assert_that(result.windows[0].worked_microseconds == 10 * minute_microseconds)
    assert_that(result.windows[0].payable_microseconds == 30 * minute_microseconds)
    assert_that(result.ledger.release_id == "synthetic-1")
    assert_that(result.method_id == "anchored_window_flat_rate_v1")


def test_uncovered_guarantee_fails_even_when_work_is_covered() -> None:
    """Coverage must extend through guaranteed paid time, not only actual work."""
    old = release()
    partial = old.model_copy(update={"rates": (old.rates[0],)})
    start = datetime(2026, 1, 1, 11, 50, tzinfo=UTC)
    with pytest.raises(ValueError, match="coverage"):
        cost_recall_windows(
            partial,
            "staff",
            (RecallEvent("a", "worker", start, start + timedelta(minutes=5)),),
            timedelta(minutes=30),
            "anchored_first_recall_v1",
        )


def test_mixed_recall_minima_use_the_triggering_recall() -> None:
    """Workplace and remote recalls use the same grouping and pricing paths."""
    start = datetime(2026, 1, 1, 9, tzinfo=UTC)
    events = tuple(
        RecallEvent(
            name,
            "worker",
            start + offset,
            start + offset + timedelta(minutes=15),
        )
        for name, offset in (
            ("workplace", timedelta()),
            ("remote-during-workplace", timedelta(hours=1, minutes=30)),
            ("remote", timedelta(hours=3, minutes=15)),
            ("workplace-during-remote", timedelta(hours=4)),
        )
    )
    minima = {
        "workplace": timedelta(hours=3),
        "remote-during-workplace": timedelta(hours=1),
        "remote": timedelta(hours=1),
        "workplace-during-remote": timedelta(hours=3),
    }
    result = cost_recall_windows(
        release(),
        "staff",
        events,
        minima,
        "anchored_first_recall_v1",
    )
    assert_that(
        [window.events for window in result.windows] == [events[:2], events[2:]],
    )
    assert_that(
        [window.minimum_ends_at - window.starts_at for window in result.windows]
        == [timedelta(hours=3), timedelta(hours=1)],
    )
    assert_that(
        Fraction(
            result.ledger.exact_total_numerator,
            result.ledger.exact_total_denominator,
        )
        == 3 * 50 + 70,
    )
    for invalid in (
        {},
        {**minima, "unmatched": timedelta(hours=1)},
        {**minima, "remote": timedelta()},
    ):
        with pytest.raises(ValueError, match="one positive minimum per recall event"):
            cost_recall_windows(
                release(),
                "staff",
                events,
                invalid,
                "anchored_first_recall_v1",
            )


def test_separate_windows_keep_guarantees_and_no_event_costs_nothing() -> None:
    """Boundary events create two guarantees; empty evidence creates no charge."""
    start = datetime(2026, 1, 1, 10, tzinfo=UTC)
    minimum = timedelta(minutes=30)
    events = tuple(
        RecallEvent(str(index), "worker", instant, instant + timedelta(minutes=5))
        for index, instant in enumerate((start, start + minimum))
    )
    result = cost_recall_windows(
        release(),
        "staff",
        events,
        minimum,
        "anchored_first_recall_v1",
    )
    expected_cost = 50
    expected_windows = 2
    assert_that(result.ledger.total == expected_cost)
    assert_that(len(result.windows) == expected_windows)
    assert_that(
        len({row.activity_id for row in result.ledger.rows}) == expected_windows,
    )
    empty = cost_recall_windows(
        release(),
        "staff",
        (),
        minimum,
        "anchored_first_recall_v1",
    )
    assert_that(empty.windows == ())
    assert_that(empty.ledger.total == 0)


def test_pacts_on_call_changes_the_anchor_only_for_a_new_matter() -> None:
    """An escalation keeps the remote start. Fresh attendance resets payment."""
    start = datetime(2026, 1, 1, 11, tzinfo=UTC)
    minute_us = 60_000_000

    def call(name: str, minute: int, kind: PactsRecallKind) -> PactsRecall:
        first = start + timedelta(minutes=minute)
        return PactsRecall(name, "worker", first, first + timedelta(minutes=10), kind)

    remote = call("first", 0, "remote")
    again = call("second", 20, "remote")
    cases: tuple[tuple[PactsRecallKind, list[int], int], ...] = (
        ("complete_remote", [180], 190),
        ("new_workplace", [30, 180], 225),
    )
    for kind, minutes, total in cases:
        events = (call("attend", 30, kind), again, remote)
        result = cost_recall_windows(
            release(),
            "staff",
            events,
            pacts_on_call_minima(events, complete_history=True),
            "anchored_first_recall_v1",
        )
        assert_that(
            [window.payable_microseconds for window in result.windows]
            == [duration * minute_us for duration in minutes],
        )
        assert_that(
            sum(w.worked_microseconds for w in result.windows) == 30 * minute_us,
        )
        assert_that(
            Fraction(
                result.ledger.exact_total_numerator,
                result.ledger.exact_total_denominator,
            )
            == total,
        )

    repeat = (
        call("attend", 0, "new_workplace"),
        call("return", 90, "new_workplace"),
        call("inside", 265, "remote"),
    )
    planned = plan_recall_windows(
        repeat,
        pacts_on_call_minima(repeat, complete_history=True),
        "anchored_first_recall_v1",
    )
    assert_that(
        [w.payable_microseconds for w in planned] == [90 * minute_us, 185 * minute_us],
    )
    assert_that(planned[1].events == repeat[1:])

    with pytest.raises(ValueError, match="history"):
        pacts_on_call_minima((remote,), complete_history=False)
    for unsupported in (
        (call("missing", 0, "complete_remote"),),
        (remote, call("expired", 60, "complete_remote")),
        (repeat[0], call("wrong", 30, "complete_remote")),
    ):
        with pytest.raises(ValueError, match="remote"):
            pacts_on_call_minima(unsupported, complete_history=True)
