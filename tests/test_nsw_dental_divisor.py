# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay a fictional NSW dental salary using three separate source documents."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo

from microcosting_healthworkforce.capacity_costing import (
    CapacityScenarioInputs,
    capacity_scenario,
)
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    cost_condition_activity,
    cost_condition_snapshot,
)
from microcosting_healthworkforce.costing import Activity
from tests.checks import assert_that

_FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "examples/dapane/nsw-dental-divisor-synthetic-release.json"
)


def test_dental_snapshot_activity_and_capacity_keep_distinct_bases() -> None:
    """The fictional week uses 52.17857, while annual capacity counts salary once."""
    release = ConditionRelease.model_validate_json(_FIXTURE.read_bytes())
    assert_that(release.employer == "Hypothetical NSW public hospital")
    assert_that(all(record.kind == "synthetic" for record in release.sources.records))
    salary, hours = release.conditions
    divisor = salary.payroll_salary_divisor
    expected_divisor_sources = 2
    if divisor is None or len(divisor.sources) != expected_divisor_sources:
        msg = "The example needs separately sourced divisor evidence"
        raise AssertionError(msg)
    source_count = 3
    source_ids = {
        salary.source_id,
        hours.source_id,
        *(s.source_id for s in divisor.sources),
    }
    assert_that(len(source_ids) == source_count)
    day = date(2026, 12, 1)
    snapshot = cost_condition_snapshot(release, day, Decimal(38))
    expected_week = Fraction(11145900000, 5217857)
    assert_that(
        Fraction(snapshot.exact_total_numerator, snapshot.exact_total_denominator)
        == expected_week,
    )
    start = datetime(2026, 12, 1, 9, tzinfo=ZoneInfo("Australia/Sydney"))
    activity = Activity(
        activity_id="synthetic-work",
        resource_id="synthetic-dentist",
        starts_at=start,
        ends_at=start + timedelta(hours=3),
        resources=Decimal(1),
    )
    dynamic = cost_condition_activity(release, activity, "Australia/Sydney")
    assert_that(
        Fraction(dynamic.exact_total_numerator, dynamic.exact_total_denominator)
        == expected_week * Fraction(3, 38),
    )
    capacity = capacity_scenario(
        release,
        day,
        CapacityScenarioInputs(
            losses=(),
            cover_hours=Decimal(0),
            cover_hourly_cost=Decimal(0),
            losses_disjoint=True,
        ),
    )
    assert_that(capacity.paid_hours == Decimal(1976))
    assert_that(capacity.paid_cost == capacity.total_cost == Decimal(111459))
