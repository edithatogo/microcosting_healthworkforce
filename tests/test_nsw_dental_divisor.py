# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay a fictional NSW dental salary using three separate source documents."""

import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from microcosting_healthworkforce.capacity_costing import (
    CapacityScenarioInputs,
    capacity_scenario,
)
from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    cost_condition_activity,
    cost_condition_snapshot,
)
from microcosting_healthworkforce.conditions_cli import main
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


@pytest.mark.parametrize("valid_source", [True, False])
def test_dental_part_time_start_cli(tmp_path: Path, *, valid_source: bool) -> None:
    """An eligible start pays three exact salary hours and requires its source."""
    request = _FIXTURE.with_name("nsw-dental-minimum-synthetic-request.json")
    if not valid_source:
        fixture = json.loads(request.read_bytes())
        fixture["rule"]["source_sha256"] = "0" * 64
        request = tmp_path / "wrong-source.json"
        request.write_text(json.dumps(fixture), encoding="utf-8")
    output = tmp_path / "minimum.json"
    args = [
        "--release",
        str(_FIXTURE),
        "--minimum-engagement",
        str(request),
        "--output",
        str(output),
    ]
    if not valid_source:
        with pytest.raises(ValueError, match="source hash mismatch"):
            main(args)
        assert_that(not output.exists())
        return

    assert_that(main(args) == 0)
    receipt = json.loads(output.read_bytes())
    release = ConditionRelease.model_validate_json(_FIXTURE.read_bytes())
    assert_that(receipt["schema_version"] == 1)
    assert_that(receipt["request_sha256"] == sha256(request.read_bytes()).hexdigest())
    assert_that(receipt["release_sha256"] == release_sha256(release))
    priced = receipt["result"]
    assert_that(priced["worked_hours"] == "1")
    assert_that(priced["paid_minimum_hours"] == "3")
    assert_that(priced["source_sha256"] == receipt["request"]["rule"]["source_sha256"])
    assert_that(
        Fraction(priced["exact_total_numerator"], priced["exact_total_denominator"])
        == Fraction(16718850000, 99139283),
    )
