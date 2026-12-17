# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise SA scientist duty requirements with one fictional appointment."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from zoneinfo import ZoneInfo
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.sa_first_aid import (
    SaFirstAidRequest,
    price_sa_first_aid,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.started_units import ExposureInterval
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import SaFirstAidRun, main
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_started_units import window
from tests.test_unit_quotes import quote, release
from tests.test_unit_quotes_cli import inputs

_SOURCE = "sa-medical-scientists-nov-2025"
_DIGEST = "faa30cedf6dd3f95dee4ae2dba54b02c51c7aa88d47242a44448f163b32c7624"
_START = datetime(2026, 3, 30, tzinfo=ZoneInfo("Australia/Adelaide"))
_END = _START + timedelta(days=7)
_KNOWN = date(2026, 5, 1)


def _prices(digest: str = _DIGEST) -> UnitQuoteRelease:
    quotes = tuple(
        quote(
            quote_id=unit,
            component=f"{_SOURCE}-first-aid-{suffix}",
            unit=unit,
            amount=Decimal(amount),
            citation="Fictional appointment under clause 5.3.2.4",
            source_id=_SOURCE,
            source_sha256=digest,
        )
        for unit, suffix, amount in (
            ("hour", "hourly", "0.57"),
            ("week", "weekly", "21.05"),
        )
    )
    held = source(source_id=_SOURCE, sha256=digest, jurisdiction="SA", kind="synthetic")
    return UnitQuoteRelease.model_validate(
        dict(
            release(),
            quotes=quotes,
            jurisdiction="SA",
            as_known_on=_KNOWN,
            sources=SourceRegistry(records=(held,)),
        ),
    )


def _request(*minutes: tuple[int, int], weekly: bool = False) -> SaFirstAidRequest:
    intervals = tuple(
        ExposureInterval(
            interval_id=str(i),
            starts_at=_START + timedelta(minutes=a),
            ends_at=_START + timedelta(minutes=b),
        )
        for i, (a, b) in enumerate(minutes)
    )
    return SaFirstAidRequest(
        week=window(
            starts_at=_START,
            ends_at=_END,
            valued_on=_START.date(),
            quote_id="week" if weekly else "hour",
            intervals=intervals,
            no_exposure_confirmed=not intervals,
            known_on=_KNOWN,
            input_kind="analyst_assumption",
            basis="Fictional roster of required availability",
        ),
        hour_grouping=None if weekly else "local_day",
    )


def test_days_are_distinct_and_grouping_is_explicit() -> None:
    """Three fragments over two dates never trigger the weekly payment."""
    case = _request((0, 10), (30, 40), (1440, 1480))
    daily = price_sa_first_aid(_prices(), case)
    assert_that(daily.prices.total == Fraction(114, 100))
    combined = case.model_copy(update={"hour_grouping": "week"})
    assert_that(
        price_sa_first_aid(_prices(), combined).prices.total == Fraction(57, 100),
    )
    assert_that(price_sa_first_aid(_prices(), _request()).prices.total == 0)
    extra = _request((0, 60), (65, 66))
    assert_that(price_sa_first_aid(_prices(), extra).prices.total == daily.prices.total)


def test_local_dates_and_weekly_price_through_cli(tmp_path: Path) -> None:
    """Midnight endings are exclusive, including across an Adelaide clock change."""
    case = _request((1439, 1441), (2880, 4320), weekly=True)
    payload = case.model_dump_json()
    args, output = inputs(tmp_path, payload, _prices())
    assert_that(main(args) == 0)
    run = TypeAdapter(SaFirstAidRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.encode()).hexdigest())
    assert_that([d.day.day for d in run.result.required_days] == [30, 31, 1])
    assert_that(run.result.prices.total == Fraction(2105, 100))
    assert_that(run.result.prices.rows[0].quantity.quantity == 1)
    full = _request((0, 7 * 1440), weekly=True)
    assert_that(
        price_sa_first_aid(_prices(), full).prices.total == run.result.prices.total,
    )


def test_observed_availability_preserves_the_hourly_grouping_assumption() -> None:
    """Only the weekly count follows directly from the reviewed duty dates."""
    for case, expected in (
        (_request((0, 60)), "analyst_assumption"),
        (_request((0, 3000), weekly=True), "observed_use"),
    ):
        week = case.week.model_copy(update={"input_kind": "observed_case_evidence"})
        result = price_sa_first_aid(_prices(), case.model_copy(update={"week": week}))
        assert_that(result.prices.rows[0].quantity.quantity_kind == expected)


def test_incomplete_wrong_or_ambiguous_inputs_fail() -> None:
    """Keep reviewed weeks inside one applicable price and source edition."""
    case = _request((0, 60))
    for change in (
        {"ends_at": _END - timedelta(hours=1)},
        {"history_complete": False},
        {"eligibility_verified": False},
        {"known_on": date(2026, 5, 2)},
        {"known_on": _START.date(), "input_kind": "observed_case_evidence"},
    ):
        week = case.week.model_copy(update=change)
        with pytest.raises(ValueError, match=r"week|history|knowledge"):
            price_sa_first_aid(_prices(), case.model_copy(update={"week": week}))
    with pytest.raises(ValueError, match="overlap"):
        price_sa_first_aid(_prices(), _request((0, 50), (30, 60)))
    with pytest.raises(ValueError, match="edition"):
        price_sa_first_aid(_prices("f" * 64), case)
    with pytest.raises(ValueError, match="grouping"):
        price_sa_first_aid(_prices(), case.model_copy(update={"hour_grouping": None}))
    for wrong in (_request((0, 60), weekly=True), _request((0, 3000))):
        with pytest.raises(ValueError, match="quote"):
            price_sa_first_aid(_prices(), wrong)
    hourly = _prices().quotes[0].model_copy(update={"ends_on": date(2026, 4, 1)})
    prices = _prices().model_copy(update={"quotes": (hourly,)})
    with pytest.raises(ValueError, match="week"):
        price_sa_first_aid(prices, case)
