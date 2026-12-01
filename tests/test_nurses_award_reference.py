# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay a conditional national nursing reference using explicit quantities."""

import json
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo

import pytest

from microcosting_healthworkforce.costing import (
    CostRelease,
    DatedResourceUse,
    RatePeriod,
    cost_dated_quantities,
)
from microcosting_healthworkforce.dapane_adapter import (
    DapaneDatedPolicy,
    DapaneQuoteBinding,
    evaluate_dapane,
    evaluate_dated_dapane,
    export_dapane_quotes,
)
from microcosting_healthworkforce.unit_quotes import (
    QuoteQuantity,
    UnitQuoteRelease,
    price_units,
)
from tests.checks import assert_that
lazy from microcosting_healthworkforce.dapane_adapter import JsonObject

_EXAMPLE = (
    Path(__file__).resolve().parents[1]
    / "examples/dapane/ma000034-rn1p1-reference.json"
)
_PERIOD_START = date(2026, 11, 30)
_KNOWLEDGE = date(2026, 12, 1)
_ZONE = ZoneInfo("Australia/Sydney")


def _reference() -> UnitQuoteRelease:
    return UnitQuoteRelease.model_validate_json(_EXAMPLE.read_bytes())


def _quantity(quote_id: str, unit: str, amount: str) -> QuoteQuantity:
    return QuoteQuantity(
        quantity_id=f"synthetic-{unit}",
        quote_id=quote_id,
        unit=unit,
        quantity=Decimal(amount),
        valued_on=_PERIOD_START,
        quantity_kind="analyst_assumption",
        basis="Synthetic quantity valued at an assumed pay-period start",
    )


def test_nursing_reference_keeps_weekly_and_hourly_prices_separate() -> None:
    """Published columns are separate amounts and the example has a bounded date."""
    release = _reference()
    assert_that(release.sources.records[0].kind == "synthetic")
    weekly, hourly = release.quotes
    assert_that((weekly.unit, str(weekly.amount)) == ("week", "1219.50"))
    assert_that((hourly.unit, str(hourly.amount)) == ("hour", "32.09"))
    assert_that(
        price_units(release, (_quantity(weekly.quote_id, "week", "0.75"),)).total
        == Fraction(7317, 8),
    )
    assert_that(
        price_units(release, (_quantity(hourly.quote_id, "hour", "0.75"),)).total
        == Fraction(9627, 400),
    )
    assert_that(Fraction(hourly.amount) * 38 != Fraction(weekly.amount))
    outside = _quantity(hourly.quote_id, "hour", "1").model_copy(
        update={"valued_on": date(2026, 12, 1)},
    )
    with pytest.raises(ValueError, match="outside"):
        price_units(release, (outside,))


def test_nursing_reference_replays_through_installed_dapane() -> None:
    """The same hypothetical activity agrees through static and dated paths."""
    pytest.importorskip("dapane", reason="Dapane is an optional installed consumer")
    release = _reference()
    quote = release.quotes[1]
    quantity = _quantity(quote.quote_id, "hour", "0.75")
    binding = DapaneQuoteBinding(
        provider_quote_id=quote.quote_id,
        quote_id=quote.quote_id,
        target="hypothetical-nurse",
        unit="hour",
        per_quantity="1",
        components=(quote.component,),
        component_basis="Published ordinary hourly minimum only",
        price_year=2026,
    )
    artifact = export_dapane_quotes(release, (binding,))
    exported = cast("list[JsonObject]", artifact["quotes"])
    source = cast("JsonObject", exported[0]["source"])
    assert_that(source["evidence"] == "synthetic")
    assert_that(source["validation"] == "unvalidated")
    static = evaluate_dapane(
        json.dumps(artifact, allow_nan=False),
        (quantity,),
        expected_sha256=str(artifact["artifact_sha256"]),
        run_id="hypothetical-nurse",
        knowledge_cutoff=_KNOWLEDGE,
    )
    rate = RatePeriod(
        rate_id=quote.quote_id,
        resource_id="hypothetical-nurse",
        jurisdiction=release.jurisdiction,
        employer=release.employer,
        classification=release.classification,
        starts_at=datetime.combine(quote.starts_on, time.min, _ZONE),
        ends_at=datetime.combine(quote.ends_on, time.min, _ZONE),
        local_timezone=_ZONE.key,
        components={quote.component: quote.amount},
        source_id=quote.source_id,
        source_sha256=quote.source_sha256,
        citation=quote.citation,
        reviewed=True,
    )
    dated = CostRelease(
        release_id=release.release_id,
        method_id="flat_hourly_v1",
        currency=release.currency,
        sources=release.sources,
        rates=(rate,),
    )
    starts_at = datetime.combine(_PERIOD_START, time(9), _ZONE)
    activity = DatedResourceUse(
        quantity_id=quantity.quantity_id,
        resource_id="hypothetical-nurse",
        starts_at=starts_at,
        ends_at=starts_at + timedelta(minutes=45),
        hours=Decimal("0.75"),
        unit="resource_hours",
        distribution="uniform_elapsed_v1",
        quantity_kind=quantity.quantity_kind,
        quantity_basis=quantity.basis,
    )
    native, report = evaluate_dated_dapane(
        dated,
        (activity,),
        DapaneDatedPolicy("hypothetical-nurse", _KNOWLEDGE, 2026),
    )
    assert_that(native == cost_dated_quantities(dated, (activity,)))
    assert_that(
        Fraction(native.ledger.components["base_salary"]) == Fraction(9627, 400),
    )
    for result in (static, report):
        totals = cast("JsonObject", result["totals"])
        assert_that(totals["exact"] == {"numerator": "9627", "denominator": "400"})
        assert_that(totals["rounded"] == "24.07")
