# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify NT medical overtime's sourced rates, day boundaries and ceilings."""

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from typing import Literal

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce import nt_specialist_callback as nt
from microcosting_healthworkforce.condition_candidates import (
    PublishedAllowanceCandidates,
    PublishedWageCandidates,
)
from microcosting_healthworkforce.nt_specialist_callback import (
    NTCallbackRequest,
    NTEmergencyDutyRequest,
    NTExcessTravelCashRequest,
    NTImmediateRosterRequest,
    NTMedicalOvertimeRequest,
    OvertimeDuty,
    price_nt_emergency_duty,
    price_nt_excess_travel_cash,
    price_nt_immediate_roster,
    price_nt_medical_overtime,
    price_nt_specialist_callback,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuote, UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    NTCallbackRun,
    NTClinicalAdviceRun,
    NTEmergencyDutyRun,
    NTExcessTravelCashRun,
    NTImmediateRosterRun,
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


def _annual_duty_basis(release: UnitQuoteRelease) -> dict[str, object]:
    return {
        "source_sha256": release.sources.records[0].sha256,
        "annual_salary_component": "annual-salary",
        "eligibility_verified": True,
        "quantity_kind": "analyst_assumption",
        "basis": "Fictional reviewed MO1 NT medical duty and its payable periods.",
    }


def _span(start: str, end: str) -> dict[str, str]:
    return {"starts_at": f"{start}+09:30", "ends_at": f"{end}+09:30"}


def _duty_cli(
    tmp_path: Path,
    release: UnitQuoteRelease,
    request: nt.NTClinicalAdviceRequest
    | NTImmediateRosterRequest
    | NTEmergencyDutyRequest
    | NTExcessTravelCashRequest,
) -> bytes:
    release_path, request_path, output_path = (
        tmp_path / name for name in ("release.json", "request.json", "output.json")
    )
    release_path.write_text(release.model_dump_json(), encoding="utf-8")
    request_path.write_text(request.model_dump_json(), encoding="utf-8")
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
    return output_path.read_bytes()


def test_nt_immediate_roster_clips_paid_overlaps_and_splits_salary_date(
    salary_release: UnitQuoteRelease,
    tmp_path: Path,
) -> None:
    """Subtract the union of already-paid periods before pricing eligible standby."""
    request = NTImmediateRosterRequest.model_validate_json(
        json.dumps(
            _annual_duty_basis(salary_release)
            | {
                "mode": "nt_immediate_roster",
                "annual_salary_additions": ["higher-duties"],
                "standby": _span("2027-01-13T22:00:00", "2027-01-14T03:00:00"),
                "other_paid_periods": [
                    _span("2027-01-14T02:30:00", "2027-01-14T04:00:00")
                    | {"interval_id": "remote-travel"},
                    _span("2027-01-13T22:30:00", "2027-01-14T00:30:00")
                    | {"interval_id": "first-overtime"},
                    _span("2027-01-13T23:30:00", "2027-01-14T01:00:00")
                    | {"interval_id": "second-overtime"},
                ],
            },
        ),
    )
    run = TypeAdapter(NTImmediateRosterRun).validate_json(
        _duty_cli(tmp_path, salary_release, request),
    )
    expected = Fraction((92_584 + 3_130) + 3 * (95_084 + 3_130), 2)
    assert_that(run.result.prices.total == expected * Fraction(6 * 21, 313 * 38 * 100))
    assert_that(
        [period.model_dump(mode="json") for period in run.result.eligible_periods]
        == [
            {"starts_at": "2027-01-13T12:30:00Z", "ends_at": "2027-01-13T13:00:00Z"},
            {"starts_at": "2027-01-13T15:30:00Z", "ends_at": "2027-01-13T17:00:00Z"},
        ],
    )


def test_nt_immediate_roster_fully_excluded_retains_verified_zero(
    salary_release: UnitQuoteRelease,
) -> None:
    """Keep zero eligible standby distinct from a stale salary source."""
    request = NTImmediateRosterRequest.model_validate_json(
        json.dumps(
            _annual_duty_basis(salary_release)
            | {
                "mode": "nt_immediate_roster",
                "standby": _span("2026-11-28T06:00:00", "2026-11-28T10:00:00"),
                "other_paid_periods": [
                    _span("2026-11-28T05:00:00", "2026-11-28T11:00:00")
                    | {"interval_id": "overtime"},
                ],
            },
        ),
    )
    result = price_nt_immediate_roster(salary_release, request)
    assert_that(result.prices.total == 0 and result.eligible_periods == ())
    with pytest.raises(ValueError, match="Missing reviewed annual salary quote"):
        price_nt_immediate_roster(
            salary_release,
            request.model_copy(update={"source_sha256": "a" * 64}),
        )


@pytest.fixture
def emergency_request(salary_release: UnitQuoteRelease) -> NTEmergencyDutyRequest:
    """Supply a reviewed emergency call and guarantee date at the salary cutover."""
    return NTEmergencyDutyRequest.model_validate_json(
        json.dumps(
            _annual_duty_basis(salary_release)
            | {
                "mode": "nt_emergency_duty",
                "minimum_valued_on": "2027-01-14",
                "periods": [
                    _span("2027-01-13T23:10:00", "2027-01-13T23:30:00")
                    | {"interval_id": "travel-to", "kind": "outbound_travel"},
                    _span("2027-01-13T23:45:00", "2027-01-14T00:15:00")
                    | {"interval_id": "work", "kind": "work"},
                    _span("2027-01-14T00:25:00", "2027-01-14T00:35:00")
                    | {"interval_id": "travel-back", "kind": "return_travel"},
                ],
            },
        ),
    )


def test_nt_emergency_counts_travel_and_applies_one_two_hour_minimum(
    salary_release: UnitQuoteRelease,
    emergency_request: NTEmergencyDutyRequest,
    tmp_path: Path,
) -> None:
    """Value short emergency duty and travel on their actual dates."""
    run = TypeAdapter(NTEmergencyDutyRun).validate_json(
        _duty_cli(tmp_path, salary_release, emergency_request),
    )
    assert_that(run.result.actual.total == Fraction(7 * 92_584 + 5 * 95_084, 313 * 38))
    assert_that(run.result.payable == Fraction(95_084 * 24, 313 * 38))
    assert_that(run.result.payable == run.result.minimum.total)


def test_nt_emergency_long_weekend_duty_is_double_time(
    salary_release: UnitQuoteRelease,
) -> None:
    """Use actual double-time work and travel when they exceed the guarantee."""
    request = NTEmergencyDutyRequest.model_validate_json(
        json.dumps(
            _annual_duty_basis(salary_release)
            | {
                "mode": "nt_emergency_duty",
                "minimum_valued_on": "2026-11-28",
                "periods": [
                    _span("2026-11-28T03:45:00", "2026-11-28T04:00:00")
                    | {"interval_id": "travel-to", "kind": "outbound_travel"},
                    _span("2026-11-28T04:00:00", "2026-11-28T06:30:00")
                    | {"interval_id": "work", "kind": "work"},
                    _span("2026-11-28T06:30:00", "2026-11-28T06:45:00")
                    | {"interval_id": "travel-back", "kind": "return_travel"},
                ],
            },
        ),
    )
    result = price_nt_emergency_duty(salary_release, request)
    assert_that(
        result.payable == result.actual.total == Fraction(92_584 * 36, 313 * 38),
    )


def test_nt_emergency_rejects_overlaps_and_an_unrelated_guarantee_date(
    salary_release: UnitQuoteRelease,
    emergency_request: NTEmergencyDutyRequest,
) -> None:
    """Keep travel disjoint and bind the reviewed floor to the assessed call."""
    outbound, work, inbound = emergency_request.periods
    for change, message in (
        (
            {
                "periods": (
                    outbound,
                    work.model_copy(update={"starts_at": outbound.starts_at}),
                    inbound,
                ),
            },
            "distinct, ordered emergency",
        ),
        ({"minimum_valued_on": date(2027, 1, 15)}, "reviewed local date"),
    ):
        with pytest.raises(ValueError, match=message):
            price_nt_emergency_duty(
                salary_release,
                emergency_request.model_copy(update=change),
            )


def _travel_claim(
    release: UnitQuoteRelease,
    rows: tuple[tuple[str, str, str, str], ...],
) -> NTExcessTravelCashRequest:
    return NTExcessTravelCashRequest.model_validate_json(
        json.dumps(
            _annual_duty_basis(release)
            | {
                "mode": "nt_excess_travel_cash",
                "period_starts_on": "2027-01-14",
                "period_ends_on": "2027-01-28",
                "history_complete": True,
                "time_off_unavailable": True,
                "days": [
                    {
                        "day": day,
                        "on_duty_hours": on_duty,
                        "excess_hours": excess,
                        "already_paid_excess_hours": already_paid,
                    }
                    for day, on_duty, excess, already_paid in rows
                ],
            },
        ),
    )


def test_nt_excess_travel_cash_applies_cap_and_paid_exclusion(
    salary_release: UnitQuoteRelease,
    tmp_path: Path,
) -> None:
    """Price only eligible excess time, with the correct rate at each date."""
    request = _travel_claim(
        salary_release,
        (
            ("2027-01-14", "7", "25/4", "3/4"),
            ("2027-01-16", "1/2", "1/2", "0"),
            ("2027-01-17", "1/4", "1/4", "0"),
            ("2027-01-18", "2", "5/4", "1/2"),
        ),
    )
    run = TypeAdapter(NTExcessTravelCashRun).validate_json(
        _duty_cli(tmp_path, salary_release, request),
    )
    assert_that(run.result.period_on_duty_hours == Fraction(39, 4))
    assert_that(
        run.result.cash_hours_by_date
        == {
            date(2027, 1, 14): Fraction(5),
            date(2027, 1, 16): Fraction(1, 2),
            date(2027, 1, 17): Fraction(0),
            date(2027, 1, 18): Fraction(3, 4),
        },
    )
    expected = Fraction(6 * 95_084, 313 * 38) * Fraction(25, 4)
    assert_that(run.result.prices.total == expected)


@pytest.mark.parametrize(
    ("on_duty", "paid_hours"),
    [("2", Fraction(3, 2)), ("7/4", Fraction(0))],
)
def test_nt_excess_travel_cash_uses_on_duty_period_threshold(
    salary_release: UnitQuoteRelease,
    on_duty: str,
    paid_hours: Fraction,
) -> None:
    """Test the inclusive 2.5-hour threshold separately from excess hours."""
    request = _travel_claim(
        salary_release,
        (("2027-01-14", on_duty, "1", "0"), ("2027-01-16", "1/2", "1/2", "0")),
    )
    result = price_nt_excess_travel_cash(salary_release, request)
    assert_that(sum(result.cash_hours_by_date.values(), Fraction(0)) == paid_hours)
    assert_that(bool(result.prices.rows) == bool(paid_hours))


def test_nt_excess_travel_cash_requires_a_valid_unpaid_claim(
    salary_release: UnitQuoteRelease,
) -> None:
    """Reject duplicated days, impossible overlap and an available time-off route."""
    request = _travel_claim(
        salary_release,
        (("2027-01-14", "3", "2", "0"),),
    )
    day = request.days[0]
    for change, message in (
        ({"days": (day, day)}, "distinct ordered travel days"),
        (
            {
                "days": (
                    day.model_copy(update={"already_paid_excess_hours": Fraction(3)}),
                ),
            },
            "within the excess hours",
        ),
        ({"time_off_unavailable": False}, "time_off_unavailable"),
    ):
        with pytest.raises(ValueError, match=message):
            price_nt_excess_travel_cash(
                salary_release,
                request.model_copy(update=change),
            )


@pytest.fixture
def advice_release(
    salary_release: UnitQuoteRelease,
    registry: SourceRegistry,
) -> UnitQuoteRelease:
    """Bind the two printed duty prices to the same fictional appointment."""
    grid = PublishedAllowanceCandidates.model_validate_json(
        (_REVIEWS / "workforce-nt-medical-allowance-source-rates.json").read_bytes(),
    )
    grid.check_sources(registry)
    source = next(r for r in registry.records if r.source_id == grid.source_id)
    scoped = source.model_copy(
        update={
            "applicability": "verified",
            "classifications": ("MO1",),
            "verified_through": date(2027, 2, 1),
            "reason": "Fictional MO1 duty review",
        },
    )
    quotes = tuple(
        UnitQuote(
            quote_id=row.unit,
            component=row.allowance_id,
            unit=row.unit,
            amount=Decimal(row.amounts_aud[1]),
            starts_on=date(2026, 10, 20),
            ends_on=date(2027, 1, 14),
            known_from=date(2026, 11, 6),
            source_id=grid.source_id,
            source_sha256=grid.source_sha256,
            citation=row.citation,
            status="accepted",
        )
        for table in grid.schedules
        for row in table.rates
        if row.allowance_id.startswith("telephone-advice-")
    )
    return salary_release.model_copy(
        update={
            "quotes": salary_release.quotes + quotes,
            "sources": SourceRegistry(
                records=(*salary_release.sources.records, scoped),
            ),
        },
    )


def _advice(release: UnitQuoteRelease) -> nt.NTClinicalAdviceRequest:
    return nt.NTClinicalAdviceRequest.model_validate_json(
        json.dumps(
            {
                "mode": "nt_clinical_advice",
                "source_sha256": release.quotes[-1].source_sha256,
                "quantity_kind": "analyst_assumption",
                "approval_evidence": "Fictional CEO direction and roster check",
                "periods": [
                    _span("2026-11-27T18:00:00", "2026-11-28T08:00:00")
                    | {
                        "interval_id": "one",
                        "unit": "night",
                        "quote_id": "night",
                        "calls": 0,
                    },
                    _span("2026-11-28T08:00:00", "2026-11-29T08:00:00")
                    | {
                        "interval_id": "two",
                        "unit": "day_or_night",
                        "quote_id": "day_or_night",
                        "calls": 6,
                    },
                ],
                "workplace_returns": None,
            },
        ),
    )


def test_nt_advice_prices_periods_not_calls(advice_release: UnitQuoteRelease) -> None:
    """Both no calls and many calls earn one unit of the selected type."""
    result = nt.price_nt_clinical_advice(advice_release, _advice(advice_release))
    assert_that([r.cost for r in result.advice.rows] == [195, 235])
    assert_that(result.total == Fraction(430) and result.overtime is None)


def test_nt_advice_retains_return_minimum(
    advice_release: UnitQuoteRelease,
    tmp_path: Path,
) -> None:
    """Use the salary route even when the required return involved no work."""
    overtime = _overtime_request(
        advice_release,
        (("2026-11-28T08:00:00", "2026-11-28T08:00:00", "clinical_advice"),),
        holidays=("2026-11-28",),
    )
    req = _advice(advice_release).model_copy(update={"workplace_returns": overtime})
    result = nt.price_nt_clinical_advice(advice_release, req)
    expected = Fraction(92584 * 6 * 15, 313 * 38 * 2)
    assert_that(result.overtime == price_nt_medical_overtime(advice_release, overtime))
    assert_that(result.total == 430 + expected)
    run = TypeAdapter(NTClinicalAdviceRun).validate_json(
        _duty_cli(tmp_path, advice_release, req),
    )
    assert_that(run.result == result)
    assert_that(
        run.request_sha256 == sha256(req.model_dump_json().encode()).hexdigest(),
    )


def test_nt_advice_rejects_unmatched_prices_and_duplicate_duties(
    advice_release: UnitQuoteRelease,
) -> None:
    """Require one applicable quote and distinct, disjoint periods."""
    request = _advice(advice_release)
    one, two = request.periods
    for periods, message in (
        ((one, two.model_copy(update={"interval_id": " one "})), "distinct"),
        ((two, one), "ordered"),
        ((one, two.model_copy(update={"starts_at": one.starts_at})), "overlapping"),
        ((one.model_copy(update={"quote_id": "day_or_night"}),), "denominator"),
    ):
        with pytest.raises(ValueError, match=message):
            nt.price_nt_clinical_advice(
                advice_release,
                request.model_copy(update={"periods": periods}),
            )
    with pytest.raises(ValueError, match="matching Schedule"):
        nt.price_nt_clinical_advice(
            advice_release,
            request.model_copy(update={"source_sha256": "1" * 64}),
        )
    with pytest.raises(ValueError, match="NT AUD"):
        nt.price_nt_clinical_advice(
            advice_release.model_copy(update={"currency": "USD"}),
            request,
        )


def test_nt_advice_uses_whole_local_period(advice_release: UnitQuoteRelease) -> None:
    """Allow an exact local midnight end but no unsourced tail beyond it."""
    request = _advice(advice_release)
    night = request.periods[0]

    def at_end(end: str) -> nt.NTClinicalAdviceRequest:
        period = nt.NTAdvicePeriod.model_validate_json(
            json.dumps(
                night.model_dump(mode="json") | _span("2027-01-13T19:00:00", end),
            ),
        )
        return request.model_copy(update={"periods": (period,)})

    result = nt.price_nt_clinical_advice(advice_release, at_end("2027-01-14T00:00:00"))
    assert_that(result.total == Fraction(195))
    with pytest.raises(ValueError, match="entire advice period"):
        nt.price_nt_clinical_advice(advice_release, at_end("2027-01-14T00:00:01"))


def test_nt_advice_rejects_unrelated_return_series(
    advice_release: UnitQuoteRelease,
) -> None:
    """Do not import another agreement, duty, quantity kind or time interval."""
    req = _advice(advice_release)
    overtime = _overtime_request(
        advice_release,
        (("2026-11-28T09:00:00", "2026-11-28T09:30:00", "clinical_advice"),),
    )
    for changes in ({"source_sha256": "0" * 64}, {"quantity_kind": "observed_use"}):
        with pytest.raises(ValueError, match="same agreement"):
            nt.price_nt_clinical_advice(
                advice_release,
                req.model_copy(
                    update={"workplace_returns": overtime.model_copy(update=changes)},
                ),
            )
    spans: tuple[tuple[str, str, OvertimeDuty], ...] = (
        ("2026-11-28T09:00:00", "2026-11-28T09:30:00", "first_roster"),
        ("2026-11-28T07:30:00", "2026-11-28T09:30:00", "clinical_advice"),
        ("2026-11-29T08:00:00", "2026-11-29T08:00:00", "clinical_advice"),
    )
    for span in spans:
        returns = _overtime_request(advice_release, (span,))
        with pytest.raises(ValueError, match="within one restriction"):
            nt.price_nt_clinical_advice(
                advice_release,
                req.model_copy(update={"workplace_returns": returns}),
            )


def test_nt_advice_duplicate_return_identity(advice_release: UnitQuoteRelease) -> None:
    """A second copy of a return cannot create another minimum."""
    overtime = _overtime_request(
        advice_release,
        (
            ("2026-11-27T20:00:00", "2026-11-27T20:30:00", "clinical_advice"),
            ("2026-11-28T18:00:00", "2026-11-28T19:00:00", "clinical_advice"),
        ),
    )
    a, b = overtime.attendances
    duplicate = overtime.model_copy(
        update={
            "attendances": (
                a,
                b.model_copy(update={"attendance_id": " " + a.attendance_id}),
            ),
        },
    )
    with pytest.raises(ValueError, match="distinct identity"):
        nt.price_nt_clinical_advice(
            advice_release,
            _advice(advice_release).model_copy(update={"workplace_returns": duplicate}),
        )
