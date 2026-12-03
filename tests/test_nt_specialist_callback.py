# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify specialist callback's sourced rates, day boundary and ceilings."""

import json
from datetime import date
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from typing import Literal

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_candidates import (
    PublishedAllowanceCandidates,
)
from microcosting_healthworkforce.nt_specialist_callback import (
    NTCallbackRequest,
    price_nt_specialist_callback,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import NTCallbackRun, main
from tests.checks import assert_that


@pytest.fixture
def release() -> UnitQuoteRelease:
    """Bind the published SMO2.1 value to a fictional reviewed scope."""
    reviews = Path(__file__).resolve().parents[1] / "conductor/reviews"
    candidates = PublishedAllowanceCandidates.model_validate_json(
        (reviews / "workforce-nt-medical-callback-source-rates.json").read_bytes(),
    )
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-public-sector-sources.json").read_bytes(),
    )
    candidates.check_sources(sources)
    source = next(
        row for row in sources.records if row.source_id == candidates.source_id
    )
    quote = next(
        row
        for row in candidates.schedules[0].rates
        if row.allowance_id == "specialist-callback-smo2.1"
    )
    scoped = source.model_dump(mode="json", exclude_none=True) | {
        "applicability": "verified",
        "classifications": ["SMO2.1"],
        "verified_through": "2026-12-04",
        "reason": "Fictional SMO2.1 workplace callback scope and reviewed hours.",
    }
    data = {
        "release_id": "fictional-nt-medical-specialist-callback",
        "currency": "AUD",
        "as_known_on": "2026-12-03",
        "jurisdiction": "NT",
        "employer": "NT Department of Health",
        "classification": "SMO2.1",
        "sources": {"records": [scoped]},
        "quotes": [
            {
                "quote_id": "fixed-callback",
                "component": quote.allowance_id,
                "unit": quote.unit,
                "amount": quote.amounts_aud[1],
                "starts_on": "2026-10-20",
                "ends_on": "2026-12-04",
                "known_from": "2026-11-06",
                "source_id": candidates.source_id,
                "source_sha256": candidates.source_sha256,
                "citation": quote.citation,
                "status": "accepted",
            },
        ],
    }
    return UnitQuoteRelease.model_validate_json(json.dumps(data))


def _request(
    release: UnitQuoteRelease,
    spans: tuple[tuple[str, str], ...],
    comparator: Literal["actual_time", "one_minimum"] = "actual_time",
    holidays: tuple[str, ...] = (),
) -> NTCallbackRequest:
    data = {
        "mode": "nt_specialist_callback",
        "source_sha256": release.sources.records[0].sha256,
        "attendances": [
            {
                "attendance_id": f"attend-{index}",
                "starts_at": f"{start}+09:30",
                "ends_at": f"{end}+09:30",
            }
            for index, (start, end) in enumerate(spans, 1)
        ],
        "public_holidays": holidays,
        "continuous_comparator": comparator,
        "quantity_kind": "analyst_assumption",
        "basis": "Fictional reviewed separate First Roster workplace attendances",
    }
    return NTCallbackRequest.model_validate_json(json.dumps(data))


def test_nt_specialist_callback_prices_one_higher_midnight_floor(
    release: UnitQuoteRelease,
    tmp_path: Path,
) -> None:
    """Split actual time and use the higher day rate for a single minimum."""
    request = _request(release, (("2026-11-27T23:30:00", "2026-11-28T00:30:00"),))
    release_path = tmp_path / "release.json"
    request_path = tmp_path / "request.json"
    output_path = tmp_path / "output.json"
    release_path.write_text(release.model_dump_json(), encoding="utf-8")
    raw = request.model_dump_json().encode()
    request_path.write_bytes(raw)
    args = (
        "--release",
        str(release_path),
        "--request",
        str(request_path),
        "--output",
        str(output_path),
    )
    assert_that(main(list(args)) == 0)
    observed = TypeAdapter(NTCallbackRun).validate_json(output_path.read_bytes())
    assert_that(observed.request_sha256 == sha256(raw).hexdigest())
    result = observed.result
    assert_that(result.actual == Fraction(1029, 4))
    assert_that(result.payable == Fraction(882))
    assert_that(
        [row.quantity.valued_on for row in result.attendances[0].work.prices.rows]
        == [
            date(2026, 11, 27),
            date(2026, 11, 28),
        ],
    )


@pytest.mark.parametrize(
    ("comparator", "expected"),
    [("actual_time", Fraction(7497, 8)), ("one_minimum", Fraction(4851, 4))],
)
def test_nt_callback_caps_each_contiguous_series(
    release: UnitQuoteRelease,
    comparator: Literal["actual_time", "one_minimum"],
    expected: Fraction,
) -> None:
    """Apply the reviewed continuous comparator to an internal pair and full group."""
    request = _request(
        release,
        (
            ("2026-11-27T17:00:00", "2026-11-27T17:30:00"),
            ("2026-11-27T17:45:00", "2026-11-27T18:15:00"),
            ("2026-11-27T22:00:00", "2026-11-27T22:30:00"),
        ),
        comparator,
    )
    result = price_nt_specialist_callback(release, request)
    assert_that(result.actual == Fraction(1323, 4))
    assert_that(result.before_ceilings == Fraction(3969, 2))
    assert_that(result.payable == expected)
    assert_that(result.ceilings[0].continuous_work_cost == Fraction(2205, 8))


def test_nt_callback_retains_holiday_minimum_for_a_required_attendance(
    release: UnitQuoteRelease,
) -> None:
    """Zero work after a qualifying attendance retains the reviewed minimum."""
    request = _request(
        release,
        (("2026-11-28T10:00:00", "2026-11-28T10:00:00"),),
        holidays=("2026-11-28",),
    )
    result = price_nt_specialist_callback(release, request)
    assert_that(result.actual == 0)
    assert_that(result.payable == Fraction(2205, 2))


def test_nt_callback_rejects_an_uncovered_rate_boundary(
    release: UnitQuoteRelease,
) -> None:
    """Avoid applying one day's quote to an uncovered part of a callback."""
    request = _request(release, (("2026-12-03T23:30:00", "2026-12-04T00:30:00"),))
    with pytest.raises(
        ValueError,
        match="Missing reviewed fixed hourly callback quote",
    ):
        price_nt_specialist_callback(release, request)
