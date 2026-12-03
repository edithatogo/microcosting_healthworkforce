# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify NT medical overtime's sourced rates, day boundaries and ceilings."""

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
    PublishedWageCandidates,
)
from microcosting_healthworkforce.nt_specialist_callback import (
    NTCallbackRequest,
    NTMedicalOvertimeRequest,
    OvertimeDuty,
    price_nt_medical_overtime,
    price_nt_specialist_callback,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    NTCallbackRun,
    NTMedicalOvertimeRun,
    main,
)
from tests.checks import assert_that

_REVIEWS = Path(__file__).resolve().parents[1] / "conductor/reviews"


@pytest.fixture
def registry() -> SourceRegistry:
    """Read the approved public authority metadata."""
    return SourceRegistry.model_validate_json(
        (_REVIEWS / "workforce-public-sector-sources.json").read_bytes(),
    )


@pytest.fixture
def release(registry: SourceRegistry) -> UnitQuoteRelease:
    """Bind the published SMO2.1 value to a fictional reviewed scope."""
    candidates = PublishedAllowanceCandidates.model_validate_json(
        (_REVIEWS / "workforce-nt-medical-callback-source-rates.json").read_bytes(),
    )
    candidates.check_sources(registry)
    source = next(
        row for row in registry.records if row.source_id == candidates.source_id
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


@pytest.fixture
def salary_release(registry: SourceRegistry) -> UnitQuoteRelease:
    """Use the published MO1 figures and a declared higher-duties assumption."""
    table = PublishedWageCandidates.model_validate_json(
        (_REVIEWS / "workforce-nt-medical-wage-source-rates.json").read_bytes(),
    )
    table.check_sources(registry)
    older, newer = (
        next(row for row in table.records if row.candidate_id == candidate)
        for candidate in ("nt-medical-mo1-2026-03-12", "nt-medical-mo1-2027-01-01")
    )
    source = next(row for row in registry.records if row.source_id == older.source_id)
    scope = source.model_dump(mode="json", exclude_none=True) | {
        "applicability": "verified",
        "classifications": ["MO1"],
        "verified_through": "2027-02-01",
        "reason": "Fictional MO1 scope and reviewed Darwin pay calendar.",
    }
    provenance = {
        "unit": "year",
        "known_from": "2026-11-06",
        "source_id": older.source_id,
        "source_sha256": older.source_sha256,
        "status": "accepted",
    }
    return UnitQuoteRelease.model_validate_json(
        json.dumps(
            {
                "release_id": "fictional-nt-medical-mo1-overtime",
                "currency": "AUD",
                "as_known_on": "2026-12-03",
                "jurisdiction": "NT",
                "employer": "NT Department of Health",
                "classification": "MO1",
                "sources": {"records": [scope]},
                "quotes": [
                    provenance
                    | {
                        "quote_id": row.candidate_id,
                        "component": "annual-salary",
                        "amount": str(row.amounts_aud["year"]),
                        "starts_on": start,
                        "ends_on": end,
                        "citation": row.citation,
                    }
                    for row, start, end in (
                        (older, "2026-10-20", "2027-01-14"),
                        (newer, "2027-01-14", "2027-02-01"),
                    )
                ]
                + [
                    provenance
                    | {
                        "quote_id": "fictional-higher-duties",
                        "component": "higher-duties",
                        "amount": "3130",
                        "starts_on": "2026-10-20",
                        "ends_on": "2027-02-01",
                        "citation": "Clause 48.6. Fictional approved annual addition.",
                    },
                ],
            },
        ),
    )


def _overtime_request(
    release: UnitQuoteRelease,
    spans: tuple[tuple[str, str, OvertimeDuty], ...],
    *,
    comparator: Literal["actual_time", "one_minimum"] = "actual_time",
    additions: tuple[str, ...] = (),
    holidays: tuple[str, ...] = (),
) -> NTMedicalOvertimeRequest:
    return NTMedicalOvertimeRequest.model_validate_json(
        json.dumps(
            {
                "mode": "nt_medical_overtime",
                "source_sha256": release.sources.records[0].sha256,
                "attendances": [
                    {
                        "attendance_id": f"overtime-{index}",
                        "starts_at": f"{start}+09:30",
                        "ends_at": f"{end}+09:30",
                        "duty": duty,
                    }
                    for index, (start, end, duty) in enumerate(spans, 1)
                ],
                "public_holidays": holidays,
                "continuous_comparator": comparator,
                "quantity_kind": "analyst_assumption",
                "basis": "Fictional reviewed MO1 overtime and duty categories.",
                "annual_salary_component": "annual-salary",
                "annual_salary_additions": additions,
                "holds_or_acts_as_specialist": False,
            },
        ),
    )


def test_nt_salary_overtime_weekend_and_addition_cli(
    salary_release: UnitQuoteRelease,
    tmp_path: Path,
) -> None:
    """The higher Saturday rate supplies the four-hour floor once."""
    request = _overtime_request(
        salary_release,
        (("2026-11-27T23:30:00", "2026-11-28T00:30:00", "separate"),),
        additions=("higher-duties",),
    )
    release_path = tmp_path / "release.json"
    request_path = tmp_path / "request.json"
    output_path = tmp_path / "output.json"
    raw = request.model_dump_json().encode()
    release_path.write_text(salary_release.model_dump_json(), encoding="utf-8")
    request_path.write_bytes(raw)
    assert_that(
        main(
            [
                "--release",
                str(release_path),
                "--request",
                str(request_path),
                "--output",
                str(output_path),
            ],
        )
        == 0,
    )
    observed = TypeAdapter(NTMedicalOvertimeRun).validate_json(output_path.read_bytes())
    rate = Fraction((92_584 + 3_130) * 6, 313 * 38)
    assert_that(observed.request_sha256 == sha256(raw).hexdigest())
    assert_that(observed.result.actual == rate * Fraction(7, 4))
    assert_that(observed.result.payable == 8 * rate)
    assert_that(
        [row.quote.component for row in observed.result.attendances[0].work.prices.rows]
        == ["annual-salary", "higher-duties"] * 2,
    )


@pytest.mark.parametrize(
    ("comparator", "factor"),
    [("actual_time", Fraction(21, 8)), ("one_minimum", Fraction(27, 4))],
)
def test_nt_salary_overtime_mixed_attendance_ceilings(
    salary_release: UnitQuoteRelease,
    comparator: Literal["actual_time", "one_minimum"],
    factor: Fraction,
) -> None:
    """Apply at most one applicable floor for the declared continuous comparator."""
    request = _overtime_request(
        salary_release,
        (
            ("2026-11-27T17:00:00", "2026-11-27T17:30:00", "separate"),
            ("2026-11-27T17:45:00", "2026-11-27T18:15:00", "immediate_roster"),
            ("2026-11-27T22:00:00", "2026-11-27T22:30:00", "continuous"),
        ),
        comparator=comparator,
    )
    result = price_nt_medical_overtime(salary_release, request)
    rate = Fraction(92_584 * 6, 313 * 38)
    assert_that(result.before_ceilings == rate * Fraction(45, 4))
    assert_that(result.payable == rate * factor)


def test_nt_salary_overtime_picks_new_salary_across_pay_period(
    salary_release: UnitQuoteRelease,
) -> None:
    """Use both dated wage quotes and the higher of the weekday minima."""
    request = _overtime_request(
        salary_release,
        (("2027-01-13T23:30:00", "2027-01-14T00:30:00", "first_roster"),),
    )
    result = price_nt_medical_overtime(salary_release, request)
    assert_that(result.actual == Fraction((92_584 + 95_084) * 9, 313 * 76))
    assert_that(result.payable == Fraction(95_084 * 27, 313 * 38))


@pytest.mark.parametrize(
    ("duty", "span_end", "factor"),
    [
        ("training", "10:30:00", Fraction(1, 2)),
        ("clinical_advice", "10:00:00", Fraction(15, 2)),
    ],
)
def test_nt_salary_overtime_training_and_zero_work_restrictive(
    salary_release: UnitQuoteRelease,
    duty: OvertimeDuty,
    span_end: str,
    factor: Fraction,
) -> None:
    """Single-time training and required workplace attendance are separate rules."""
    request = _overtime_request(
        salary_release,
        (("2026-11-28T10:00:00", f"2026-11-28T{span_end}", duty),),
        holidays=("2026-11-28",),
    )
    result = price_nt_medical_overtime(salary_release, request)
    assert_that(result.payable == Fraction(92_584 * 6, 313 * 38) * factor)


def test_nt_salary_overtime_requires_reviewed_annual_source_and_route(
    salary_release: UnitQuoteRelease,
) -> None:
    """Reject a stale source, a missing salary addition, and an acting specialist."""
    request = _overtime_request(
        salary_release,
        (("2026-11-27T17:00:00", "2026-11-27T17:30:00", "first_roster"),),
    )
    for change, message in (
        ({"source_sha256": "a" * 64}, "Missing reviewed annual salary quote"),
        (
            {"annual_salary_additions": ("uncovered",)},
            "Missing reviewed annual salary addition",
        ),
        ({"holds_or_acts_as_specialist": True}, "requires the fixed callback rate"),
    ):
        with pytest.raises(ValueError, match=message):
            price_nt_medical_overtime(salary_release, request.model_copy(update=change))
