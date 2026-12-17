# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NT medical meals with published candidates and fictional approval evidence."""

import json
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_candidates import (
    PublishedAllowanceCandidates,
)
from microcosting_healthworkforce.nt_medical_meals import (
    NTMedicalMealRequest,
    price_nt_medical_meals,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import UnitQuoteRun, main
from tests.checks import assert_that
from tests.test_unit_quotes_cli import inputs

_RATE = 27
_REVIEWS = Path(__file__).resolve().parents[1] / "conductor/reviews"


@pytest.fixture
def rates() -> UnitQuoteRelease:
    """Bind both editions for the same fictional appointment only."""
    registry = SourceRegistry.model_validate_json(
        (_REVIEWS / "workforce-public-sector-sources.json").read_bytes(),
    )
    agreement, determination = (
        PublishedAllowanceCandidates.model_validate_json(
            (_REVIEWS / f"workforce-nt-medical-{name}-source-rates.json").read_bytes(),
        )
        for name in ("allowance", "determination")
    )
    agreement.check_sources(registry)
    determination.check_sources(registry)
    row = next(
        r for r in determination.schedules[0].rates if r.allowance_id == "overtime-meal"
    )
    sources = [
        record.model_dump(mode="json")
        | {
            "applicability": "verified",
            "employers": ["NT Department of Health"],
            "classifications": ["MO1"],
            "verified_through": "2027-02-01",
            "reason": "Fictional reviewed duties and no agency override.",
        }
        for record in registry.records
        if record.source_id in {agreement.source_id, determination.source_id}
    ]
    return UnitQuoteRelease.model_validate_json(
        json.dumps(
            {
                "release_id": "fictional-meals",
                "currency": "AUD",
                "as_known_on": "2026-12-17",
                "jurisdiction": "NT",
                "employer": "NT Department of Health",
                "classification": "MO1",
                "sources": {"records": sources},
                "quotes": [
                    {
                        "quote_id": "meal",
                        "component": row.allowance_id,
                        "unit": row.unit,
                        "amount": row.amounts_aud[0],
                        "starts_on": "2026-04-09",
                        "ends_on": "2027-02-01",
                        "known_from": "2026-11-07",
                        "source_id": determination.source_id,
                        "source_sha256": determination.source_sha256,
                        "citation": row.citation,
                        "status": "accepted",
                    },
                ],
            },
        ),
    )


def _span(start: str, end: str, day: str = "2026-11-07") -> dict[str, str]:
    return {"starts_at": f"{day}T{start}+09:30", "ends_at": f"{day}T{end}+09:30"}


def _meal(**changes: object) -> dict[str, object]:
    return {
        "clause": "38.1a",
        "day": "2026-11-07",
        "period": "evening",
        "attendance": _span("17:00", "19:00"),
        "ceo_no_return_home": True,
        "continuous_without_meal": True,
        "basis": "Fictional approved additional duty",
    } | changes


def _weekend(**changes: object) -> dict[str, object]:
    return {
        "clause": "48.13",
        "day": "2026-11-07",
        "period": "evening",
        "attendance": _span("17:00", "19:00"),
        "unpaid_break_impracticable": True,
        "outcome": "meal_unavailable_cash_approved",
        "basis": "Fictional approved overtime through a recognised period",
    } | changes


def _request(*occasions: dict[str, object], **changes: object) -> NTMedicalMealRequest:
    return NTMedicalMealRequest.model_validate_json(
        json.dumps(
            {
                "mode": "nt_medical_meals",
                "quote_id": "meal",
                "agency_override": False,
                "quantity_kind": "analyst_assumption",
                "public_holidays": [],
                "occasions": occasions,
            }
            | changes,
        ),
    )


def test_installed_contract_preserves_cash_and_provided_meals(
    rates: UnitQuoteRelease,
    tmp_path: Path,
) -> None:
    """Keep a zero cash line for a supplied meal, with the original request pinned."""
    request = _request(
        _meal(),
        _weekend(
            period="midday",
            attendance=_span("11:30", "14:00"),
            outcome="meal_provided",
        ),
        _weekend(day="2026-11-09", attendance=_span("17:00", "19:00", "2026-11-09")),
        public_holidays=["2026-11-09"],
    )
    raw = request.model_dump_json()
    args, output = inputs(tmp_path, raw, rates)
    assert_that(main(args) == 0)
    result = TypeAdapter(UnitQuoteRun).validate_json(output.read_bytes())
    assert_that(result.mode == "nt_medical_meals" and result.as_of is None)
    assert_that(result.request_sha256 == sha256(raw.encode()).hexdigest())
    assert_that(result.result == price_nt_medical_meals(rates, request))
    assert_that([r.cost for r in result.result.rows] == [27, 0, 27])
    assert_that(result.result.total == 2 * _RATE)


@pytest.mark.parametrize(
    ("clause", "boundary", "start", "end"),
    [
        ("38.1b", "11:30", "13:00", "14:00"),
        ("38.1c", None, "11:00", "14:00"),
        ("38.1d", "14:00", "11:00", "12:00"),
    ],
)
def test_unpaid_break_routes(
    rates: UnitQuoteRelease,
    clause: str,
    boundary: str | None,
    start: str,
    end: str,
) -> None:
    """An unpaid break must fit its window and the required duty sequence."""
    item: dict[str, object] = {
        "clause": clause,
        "day": "2026-11-07",
        "period": "midday",
        "attendance": _span(start, end),
        "meal_break": _span("12:00", "12:30"),
        "ceo_no_return_home": True,
        "break_payable": False,
        "basis": "Fictional additional duty with a reviewed unpaid break",
    }
    if boundary:
        item["ordinary_boundary"] = f"2026-11-07T{boundary}+09:30"
    else:
        item.update(additional_to_weekly_hours=True, rostered_day_off=False)
    assert_that(price_nt_medical_meals(rates, _request(item)).total == _RATE)
    if not boundary:
        weekday = item | {
            "day": "2026-11-09",
            "attendance": _span(start, end, "2026-11-09"),
            "meal_break": _span("12:00", "12:30", "2026-11-09"),
        }
        with pytest.raises(ValueError, match="rostered day off"):
            price_nt_medical_meals(rates, _request(weekday))
        weekday["rostered_day_off"] = True
        assert_that(price_nt_medical_meals(rates, _request(weekday)).total == _RATE)
    for changed in (
        {"break_payable": True},
        {"meal_break": _span("10:00", "10:30")},
        {"attendance": _span("12:00", "12:30")},
    ):
        with pytest.raises(ValueError, match="break"):
            price_nt_medical_meals(rates, _request(item | changed))


def test_midnight_uses_local_day_and_next_window(rates: UnitQuoteRelease) -> None:
    """UTC timestamps still select the next Darwin midnight occasion."""
    item = _meal(
        period="midnight",
        attendance={"starts_at": "2026-11-06T11:00Z", "ends_at": "2026-11-06T15:30Z"},
    )
    (row,) = price_nt_medical_meals(rates, _request(item)).rows
    assert_that(row.quantity.valued_on == date(2026, 11, 7) and row.cost == _RATE)


@pytest.mark.parametrize(
    "item",
    [
        _meal(ceo_no_return_home=False),
        _meal(ceo_no_return_home=1),
        _meal(
            period="midnight",
            day="2026-10-20",
            attendance={
                "starts_at": "2026-10-19T21:00+09:30",
                "ends_at": "2026-10-20T01:00+09:30",
            },
        ),
        _meal(continuous_without_meal=False),
        _meal(attendance=_span("17:00", "18:59:59")),
        _meal(attendance=_span("11:00", "19:00")),
        _weekend(unpaid_break_impracticable=False),
        _weekend(outcome="unapproved"),
        _weekend(attendance=_span("18:01", "19:00")),
        _weekend(day="2026-11-09", attendance=_span("17:00", "19:00", "2026-11-09")),
        _meal(day="2026-10-19", attendance=_span("17:00", "19:00", "2026-10-19")),
        _meal(day="2027-01-01", attendance=_span("17:00", "19:00", "2027-01-01")),
    ],
)
def test_ineligible_or_unresolved_occasion(
    rates: UnitQuoteRelease,
    item: dict[str, object],
) -> None:
    """Do not project approvals, annual rates or eligibility beyond the evidence."""
    with pytest.raises(ValueError, match=r"occasions|Meal requires|verified source"):
        price_nt_medical_meals(rates, _request(item))


def test_duplicate_across_routes_and_unverified_inputs(rates: UnitQuoteRelease) -> None:
    """An accepted price alone cannot establish agreement coverage."""
    with pytest.raises(ValueError, match="Duplicate"):
        price_nt_medical_meals(rates, _request(_weekend(), _meal()))
    for override in (True, 0):
        with pytest.raises(ValueError, match="agency_override"):
            price_nt_medical_meals(rates, _request(_meal(), agency_override=override))
    (quote,) = rates.quotes
    for change in (
        {"component": "medical-first-roster-on-call"},
        {"unit": "hour"},
        {"amount": Decimal("5.02")},
    ):
        bad = rates.model_copy(update={"quotes": (quote.model_copy(update=change),)})
        with pytest.raises(ValueError, match="determination meal quote"):
            price_nt_medical_meals(bad, _request(_meal()))
    determination = next(
        r for r in rates.sources.records if r.source_id == quote.source_id
    )
    missing = rates.model_copy(
        update={"sources": SourceRegistry(records=(determination,))},
    )
    with pytest.raises(ValueError, match="verified source"):
        price_nt_medical_meals(missing, _request(_meal()))


def test_each_primary_edition_is_pinned(rates: UnitQuoteRelease) -> None:
    """Reject a consistent replacement hash even when the dollar amount matches."""
    for source in rates.sources.records:
        (quote,) = rates.quotes
        records = tuple(
            r.model_copy(update={"sha256": "1" * 64}) if r == source else r
            for r in rates.sources.records
        )
        if quote.source_id == source.source_id:
            quote = quote.model_copy(update={"source_sha256": "1" * 64})
        copied = rates.model_copy(
            update={"sources": SourceRegistry(records=records), "quotes": (quote,)},
        )
        with pytest.raises(
            ValueError,
            match=r"agreement edition|determination meal quote",
        ):
            price_nt_medical_meals(copied, _request(_meal()))


def test_nested_copy_and_missing_approval_are_rechecked(
    rates: UnitQuoteRelease,
    tmp_path: Path,
) -> None:
    """Reject a modified nested decision and leave no price file on CLI failure."""
    request = _request(_meal())
    invalid = request.occasions[0].model_copy(
        update={
            "attendance": request.occasions[0].attendance.model_copy(
                update={"ends_at": request.occasions[0].attendance.starts_at},
            ),
        },
    )
    with pytest.raises(ValueError, match="positive"):
        price_nt_medical_meals(
            rates,
            request.model_copy(update={"occasions": (invalid,)}),
        )
    raw = request.model_dump_json().replace('"ceo_no_return_home":true,', "")
    args, output = inputs(tmp_path, raw, rates)
    with pytest.raises(SystemExit):
        main(args)
    assert_that(not output.exists())
