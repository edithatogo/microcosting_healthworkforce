# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Verify a fictional local holiday and expressly reviewed wage rule."""

import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from zoneinfo import ZoneInfo
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.conditions_cli import main
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.roster_costing import RosterCostResult
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_roster_costing import period, release, rule
from tests.test_source_registry import source


def _request(
    tmp_path: Path,
    **calendar_changes: object,
) -> tuple[list[str], Path]:
    base = release()
    calendar_source = source(
        source_id="synthetic-metro-calendar",
        title="Synthetic metro calendar",
        edition="fictional-2026-v1",
        kind="holiday_calendar",
        sha256="c" * 64,
    )
    base = base.model_copy(
        update={
            "sources": SourceRegistry(records=(*base.sources.records, calendar_source)),
        },
    )
    zone = ZoneInfo("Australia/Brisbane")
    start = datetime(2026, 6, 2, 23, 30, tzinfo=zone)
    next_work = datetime(2026, 6, 4, 9, tzinfo=zone)
    history = period().model_copy(
        update={"history_through": start, "prior_hours": Decimal("39.25")},
    )
    overnight, later = (
        Activity(
            activity_id=name,
            resource_id="fictional-worker",
            starts_at=at,
            ends_at=at + timedelta(hours=1),
            resources=Decimal(1),
        )
        for name, at in (("overnight", start), ("later", next_work))
    )
    holiday = rule().model_copy(
        update={
            "rule_id": "fictional-holiday",
            "threshold_hours": Decimal(0),
            "multiplier": Decimal("2.5"),
            "citation": "Synthetic public-holiday substitution clause",
        },
    )
    calendar = {
        "calendar_id": "synthetic-metro-2026-v1",
        "jurisdiction": "QLD",
        "locality": "Fictional metro",
        "timezone": zone.key,
        "effective_from": date(2026, 6, 2).isoformat(),
        "effective_to": date(2026, 6, 5).isoformat(),
        "holidays": ["2026-06-03"],
        "source_id": calendar_source.source_id,
        "source_sha256": calendar_source.sha256,
        "citation": "Synthetic dates for the entire declared coverage window",
        "complete": True,
    }
    request = {
        "period": history.model_dump(mode="json"),
        "activities": [
            activity.model_dump(mode="json") for activity in (overnight, later)
        ],
        "timezone": zone.key,
        "rule": {
            "calendar": calendar | calendar_changes,
            "overtime": rule().model_dump(mode="json"),
            "holiday": holiday.model_dump(mode="json"),
            "precedence": "holiday_replaces_overtime",
        },
    }
    release_path, request_path, output = (
        tmp_path / name for name in ("release.json", "roster.json", "result.json")
    )
    release_path.write_text(base.model_dump_json())
    request_path.write_text(json.dumps(request))
    return [
        "--release",
        str(release_path),
        "--roster",
        str(request_path),
        "--output",
        str(output),
    ], output


def test_holiday_override_keeps_cumulative_hours(tmp_path: Path) -> None:
    """Apply the holiday premium once and carry actual work to the next day."""
    args, output = _request(tmp_path)
    assert_that(main(args) == 0)
    result = RosterCostResult.model_validate_json(output.read_bytes())
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(325, 2),
    )
    assert_that(result.ordinary_hours == Decimal("0.75"))
    assert_that(result.overtime_hours == Decimal("1.25"))
    before, holiday, later = result.rows
    assert_that(before.holiday_increment is None and before.overtime_increment == 0)
    assert_that(holiday.holiday_increment == Fraction(75, 2))
    assert_that(holiday.overtime_hours == Decimal("0.25"))
    assert_that(holiday.overtime_increment == 0)
    assert_that(later.holiday_increment is None)
    assert_that(later.overtime_increment == Decimal(25))
    policy = result.holiday_policy
    if policy is None:
        msg = "Missing holiday policy receipt"
        raise AssertionError(msg)
    assert_that(policy.calendar.source_sha256 == "c" * 64)
    assert_that(policy.holiday.rule_id == "fictional-holiday")


def test_timed_holidays_split_both_boundaries_and_keep_threshold(
    tmp_path: Path,
) -> None:
    """Price adjacent timed/full-day holidays and resume overtime inside a day."""
    args, output = _request(
        tmp_path,
        part_day_holidays=[
            {
                "starts_at": "2026-06-02T23:45:00+10:00",
                "ends_at": "2026-06-03T00:00:00+10:00",
            },
            {
                "starts_at": "2026-06-04T09:15:00+10:00",
                "ends_at": "2026-06-04T09:45:00+10:00",
            },
        ],
    )
    assert_that(main(args) == 0)
    result = RosterCostResult.model_validate_json(output.read_bytes())
    assert_that(result.method_id == "cumulative_salary_overtime_with_holiday_v2")
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(825, 4),
    )
    assert_that(result.ordinary_hours == Decimal("0.75"))
    assert_that(result.overtime_hours == Decimal("1.25"))
    zone = ZoneInfo("Australia/Brisbane")
    assert_that(
        [row.starts_at.astimezone(zone).strftime("%d %H:%M") for row in result.rows]
        == ["02 23:30", "02 23:45", "03 00:00", "04 09:00", "04 09:15", "04 09:45"],
    )
    assert_that(
        [row.holiday_increment for row in result.rows]
        == [None, Fraction(75, 4), Fraction(75, 2), None, Fraction(75, 2), None],
    )
    assert_that(
        [row.overtime_increment for row in result.rows]
        == [0, 0, 0, Decimal("6.25"), 0, Decimal("6.25")],
    )


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"timezone": "UTC"}, "jurisdiction and timezone"),
        ({"complete": False}, "Input should be True"),
        ({"source_sha256": "d" * 64}, "calendar source hash mismatch"),
        ({"effective_to": "2026-06-04"}, "calendar does not cover"),
    ],
)
def test_unqualified_calendars_fail_before_output(
    tmp_path: Path,
    change: dict[str, object],
    message: str,
) -> None:
    """A calendar must cover the exact local scope and have held evidence."""
    args, output = _request(tmp_path, **change)
    with pytest.raises(ValueError, match=message):
        main(args)
    assert_that(not output.exists())


@pytest.mark.parametrize(
    ("windows", "message"),
    [
        ([("2026-06-02T23:45:00+10:00", "2026-06-02T13:45:00Z")], "nonempty"),
        ([("2026-06-02T23:45:00", "2026-06-03T00:00:00+10:00")], "timezone"),
        (
            [("2026-06-02T23:45:00+10:00", "2026-06-03T00:01:00+10:00")],
            "one covered local date",
        ),
        (
            [("2026-06-03T22:00:00+10:00", "2026-06-04T00:00:00+10:00")],
            "overlap full holiday dates",
        ),
        (
            [
                ("2026-06-04T09:15:00+10:00", "2026-06-04T09:45:00+10:00"),
                ("2026-06-03T23:30:00Z", "2026-06-04T10:00:00+10:00"),
            ],
            "intervals must not overlap",
        ),
    ],
)
def test_invalid_part_day_intervals_fail_before_output(
    tmp_path: Path,
    windows: list[tuple[str, str]],
    message: str,
) -> None:
    """Reject ambiguous or overlapping intervals before any ledger is written."""
    args, output = _request(
        tmp_path,
        part_day_holidays=[
            {"starts_at": start, "ends_at": end} for start, end in windows
        ],
    )
    with pytest.raises(ValueError, match=message):
        main(args)
    assert_that(not output.exists())
