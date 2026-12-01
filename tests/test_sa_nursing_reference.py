# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep a historical SA nursing quote bounded to its synthetic appointment."""

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import cast

import pytest

from microcosting_healthworkforce.dapane_adapter import (
    DapaneQuoteBinding,
    evaluate_dapane,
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
    / "examples"
    / "dapane"
    / "sa-nursing-2025-reference.json"
)
_VALUED_ON = date(2025, 2, 3)
_KNOWN_ON = date(2026, 12, 1)
_QUOTE_ID = "sa-rnm1-first-20250203"
_EXPECTED = Fraction(224493, 4)


def _quantity(when: date = _VALUED_ON) -> QuoteQuantity:
    return QuoteQuantity(
        quantity_id="synthetic-three-quarter-annual-unit",
        quote_id=_QUOTE_ID,
        unit="year",
        quantity=Decimal("0.75"),
        valued_on=when,
        quantity_kind="analyst_assumption",
        basis="A synthetic valuation quantity, not an elapsed payroll period",
    )


def test_historical_nursing_quote_preserves_unit_scope_and_boundary() -> None:
    """A selected historical annual amount is not a current hourly wage."""
    release = UnitQuoteRelease.model_validate_json(_EXAMPLE.read_bytes())
    source = release.sources.records[0]
    (quote,) = release.quotes
    assert_that(source.kind == "synthetic")
    assert_that(source.nominal_expiry == date(2025, 7, 31))
    assert_that(quote.unit == "year" and quote.amount == Decimal(74831))
    assert_that(price_units(release, (_quantity(),)).total == _EXPECTED)
    with pytest.raises(ValueError, match="outside"):
        price_units(release, (_quantity(date(2025, 2, 4)),))


def test_historical_nursing_quote_replays_in_dapane() -> None:
    """Dapane receives the same price and explicitly synthetic provenance."""
    pytest.importorskip("dapane", reason="Dapane is an optional installed consumer")
    release = UnitQuoteRelease.model_validate_json(_EXAMPLE.read_bytes())
    binding = DapaneQuoteBinding(
        provider_quote_id=_QUOTE_ID,
        quote_id=_QUOTE_ID,
        target="hypothetical-worker",
        unit="year",
        per_quantity="1",
        components=("base_salary",),
        component_basis="Published historical annual base amount only",
        price_year=2025,
    )
    artifact = export_dapane_quotes(release, (binding,))
    exported = cast("list[JsonObject]", artifact["quotes"])
    source = cast("JsonObject", exported[0]["source"])
    assert_that(source["evidence"] == "synthetic")
    assert_that(source["validation"] == "unvalidated")
    report = evaluate_dapane(
        json.dumps(artifact, allow_nan=False),
        (_quantity(),),
        expected_sha256=str(artifact["artifact_sha256"]),
        run_id="hypothetical-worker",
        knowledge_cutoff=_KNOWN_ON,
    )
    totals = cast("JsonObject", report["totals"])
    assert_that(
        totals["exact"]
        == {
            "numerator": str(_EXPECTED.numerator),
            "denominator": str(_EXPECTED.denominator),
        },
    )
