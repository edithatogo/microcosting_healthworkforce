# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check major local-day selection with the existing started-unit pricer."""

import json
from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from zoneinfo import ZoneInfo
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce import started_units
from microcosting_healthworkforce.started_units import (
    ExposureInterval,
    StartedUnitWindow,
)
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import main
from tests.checks import assert_that
from tests.test_crib_away import release
from tests.test_started_units import policy, window
from tests.test_unit_quotes_cli import ARGUMENT_ERROR, inputs

HOUR_MICROS = 3_600_000_000


def rates() -> UnitQuoteRelease:
    """Use a fictional reviewed scope and the published Saturday amount."""
    original = release()
    selected = tuple(
        item.model_copy(update={"amount": Decimal("43.17")})
        if item.quote_id == "single_context-2026"
        else item
        for item in original.quotes
    )
    return UnitQuoteRelease.model_validate(original.model_dump() | {"quotes": selected})


def on_call(start: datetime, end: datetime, day: date) -> StartedUnitWindow:
    """Build a fully observed fictional on-call period."""
    exposure = ExposureInterval(interval_id="on-call", starts_at=start, ends_at=end)
    return window(starts_at=start, ends_at=end, valued_on=day, intervals=(exposure,))


def test_major_portion_checks_day_and_prices_once() -> None:
    """Friday two hours and Saturday six use one reviewed Saturday amount."""
    zone = ZoneInfo("Australia/Sydney")
    start = datetime(2026, 7, 10, 22, tzinfo=zone)
    end = datetime(2026, 7, 11, 6, tzinfo=zone)
    group = on_call(start, end, date(2026, 7, 11))
    rule = policy(quantum=timedelta(hours=24))
    result = started_units.price_major_portion_units(rule, rates(), (group,))
    assert_that(result.started.prices.total == Fraction(4317, 100))
    assert_that(result.started.quantities[0].payable_units == 1)
    decision = result.selections[0]
    assert_that(decision.day == date(2026, 7, 11))
    assert_that(
        [(item.day, item.microseconds) for item in decision.portions]
        == [(date(2026, 7, 10), 2 * HOUR_MICROS), (date(2026, 7, 11), 6 * HOUR_MICROS)],
    )
    midpoint = datetime(2026, 7, 11, tzinfo=zone)
    fragments = (
        ExposureInterval(interval_id="a", starts_at=start, ends_at=midpoint),
        ExposureInterval(interval_id="b", starts_at=midpoint, ends_at=end),
    )
    split = started_units.price_major_portion_units(
        rule,
        rates(),
        (group.model_copy(update={"intervals": fragments}),),
    )
    assert_that(split.started.prices.total == result.started.prices.total)
    assert_that(split.selections == result.selections)
    later = on_call(
        start + timedelta(days=7),
        end + timedelta(days=7),
        date(2026, 7, 18),
    ).model_copy(update={"window_id": "later"})
    series = started_units.price_major_portion_units(rule, rates(), (later, group))
    assert_that(series.started.prices.total == Fraction(4317, 50))
    assert_that(
        [item.day for item in series.selections]
        == [date(2026, 7, 11), date(2026, 7, 18)],
    )


def test_major_portion_rejects_wrong_date_ties_and_uncovered_time() -> None:
    """A tie, no strict majority or a gap needs separately reviewed treatment."""
    zone = ZoneInfo("Australia/Sydney")
    rule = policy(quantum=timedelta(hours=24))
    start = datetime(2026, 7, 10, 22, tzinfo=zone)
    end = datetime(2026, 7, 11, 6, tzinfo=zone)
    group = on_call(start, end, date(2026, 7, 11))
    with pytest.raises(ValueError, match="major portion"):
        started_units.price_major_portion_units(
            rule,
            rates(),
            (group.model_copy(update={"valued_on": date(2026, 7, 10)}),),
        )
    tie = on_call(
        datetime(2026, 7, 10, 20, tzinfo=zone),
        datetime(2026, 7, 11, 4, tzinfo=zone),
        date(2026, 7, 10),
    )
    with pytest.raises(ValueError, match="strict major portion"):
        started_units.price_major_portion_units(rule, rates(), (tie,))
    one_microsecond_later = on_call(
        datetime(2026, 7, 10, 20, tzinfo=zone),
        datetime(2026, 7, 11, 4, tzinfo=zone) + timedelta(microseconds=1),
        date(2026, 7, 11),
    )
    boundary = started_units.price_major_portion_units(
        rule,
        rates(),
        (one_microsecond_later,),
    )
    assert_that(boundary.selections[0].day == date(2026, 7, 11))
    longer = on_call(
        datetime(2026, 7, 10, 12, tzinfo=zone),
        datetime(2026, 7, 12, 12, tzinfo=zone),
        date(2026, 7, 11),
    )
    with pytest.raises(ValueError, match="strict major portion"):
        started_units.price_major_portion_units(rule, rates(), (longer,))
    gap = (
        ExposureInterval(
            interval_id="a",
            starts_at=start,
            ends_at=start + timedelta(hours=1),
        ),
        ExposureInterval(
            interval_id="b",
            starts_at=start + timedelta(hours=2),
            ends_at=end,
        ),
    )
    with pytest.raises(ValueError, match="continuous"):
        started_units.price_major_portion_units(
            rule,
            rates(),
            (group.model_copy(update={"intervals": gap}),),
        )


def test_major_portion_uses_elapsed_time_across_daylight_saving() -> None:
    """Sydney's skipped hour is not counted in the Sunday portion."""
    zone = ZoneInfo("Australia/Sydney")
    group = on_call(
        datetime(2026, 10, 3, 23, tzinfo=zone),
        datetime(2026, 10, 4, 5, tzinfo=zone),
        date(2026, 10, 4),
    )
    result = started_units.price_major_portion_units(
        policy(quantum=timedelta(hours=24)),
        rates(),
        (group,),
    )
    assert_that(
        [item.microseconds for item in result.selections[0].portions]
        == [HOUR_MICROS, 4 * HOUR_MICROS],
    )
    assert_that(result.started.quantities[0].payable_units == 1)


def test_major_portion_cli_uses_the_same_pricer(tmp_path: Path) -> None:
    """The installed units interface preserves the selected day and exact amount."""
    zone = ZoneInfo("Australia/Sydney")
    group = on_call(
        datetime(2026, 7, 10, 22, tzinfo=zone),
        datetime(2026, 7, 11, 6, tzinfo=zone),
        date(2026, 7, 11),
    )
    request = json.dumps(
        {
            "mode": "started_major_portion",
            "rule": json.loads(policy(quantum=timedelta(hours=24)).model_dump_json()),
            "windows": [json.loads(group.model_dump_json())],
        },
    )
    args, output = inputs(tmp_path, request, rates())
    assert_that(main(args) == 0)
    data = json.loads(output.read_bytes())
    assert_that(data["result"]["selections"][0]["day"] == "2026-07-11")
    assert_that(data["result"]["started"]["prices"]["total"] == "4317/100")
    ambiguous = on_call(
        datetime(2026, 7, 10, 20, tzinfo=zone),
        datetime(2026, 7, 11, 4, tzinfo=zone),
        date(2026, 7, 10),
    )
    invalid_path = tmp_path / "invalid"
    invalid_path.mkdir()
    invalid_request = json.loads(request) | {
        "windows": [json.loads(ambiguous.model_dump_json())],
    }
    invalid_args, rejected_output = inputs(
        invalid_path,
        json.dumps(invalid_request),
        rates(),
    )
    with pytest.raises(SystemExit) as error:
        main(invalid_args)
    assert_that(error.value.code == ARGUMENT_ERROR and not rejected_output.exists())
