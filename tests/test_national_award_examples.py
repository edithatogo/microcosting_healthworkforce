# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay bounded award references without inferring individual coverage."""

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

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "dapane"
_DATE = date(2026, 11, 30)
_KNOWLEDGE = date(2026, 12, 1)
_CASES = (
    (
        "ma000012-pharmacist-reference.json",
        ("week", "1586.30"),
        "41.74",
        Fraction(47589, 40),
        Fraction(6261, 200),
    ),
    (
        "ma000098-ambulance-reference.json",
        ("week", "1309.50"),
        "34.46",
        Fraction(7857, 8),
        Fraction(5169, 200),
    ),
    (
        "ma000115-health-worker-reference.json",
        ("week", "1244.80"),
        "32.76",
        Fraction(4668, 5),
        Fraction(2457, 100),
    ),
    (
        "ma000031-resident-reference.json",
        ("week", "1356.33"),
        "35.69",
        Fraction(406899, 400),
        Fraction(10707, 400),
    ),
    (
        "ma000006-academic-reference.json",
        ("year", "81432"),
        "41.08",
        Fraction(61074),
        Fraction(3081, 100),
    ),
    (
        "ma000007-pacct-reference.json",
        ("year", "66928.49"),
        "35.02",
        Fraction(20078547, 400),
        Fraction(5253, 200),
    ),
    (
        "ma000007-other-reference.json",
        ("year", "66928.49"),
        "33.87",
        Fraction(20078547, 400),
        Fraction(10161, 400),
    ),
)
_DAPANE_CASES = tuple((case[0], case[4]) for case in _CASES)


def _quantity(quote_id: str, unit: str) -> QuoteQuantity:
    return QuoteQuantity(
        quantity_id=f"synthetic-{unit}",
        quote_id=quote_id,
        unit=unit,
        quantity=Decimal("0.75"),
        valued_on=_DATE,
        quantity_kind="analyst_assumption",
        basis="Synthetic quantity at the assumed pay-period start",
    )


@pytest.mark.parametrize(
    ("filename", "base", "hourly", "base_total", "hourly_total"),
    _CASES,
)
def test_national_examples_keep_published_units_and_boundaries(
    filename: str,
    base: tuple[str, str],
    hourly: str,
    base_total: Fraction,
    hourly_total: Fraction,
) -> None:
    """Keep independently published prices and reject dates outside the example."""
    release = UnitQuoteRelease.model_validate_json((_EXAMPLES / filename).read_bytes())
    assert_that(release.sources.records[0].kind == "synthetic")
    base_unit, base_amount = base
    quotes = {quote.unit: quote for quote in release.quotes}
    assert_that(set(quotes) == {base_unit, "hour"})
    for unit, expected, total in (
        (base_unit, base_amount, base_total),
        ("hour", hourly, hourly_total),
    ):
        quote = quotes[unit]
        assert_that(str(quote.amount) == expected)
        assert_that(
            price_units(release, (_quantity(quote.quote_id, unit),)).total == total,
        )
        outside = _quantity(quote.quote_id, unit).model_copy(
            update={"valued_on": _KNOWLEDGE},
        )
        with pytest.raises(ValueError, match="outside"):
            price_units(release, (outside,))


@pytest.mark.parametrize(("filename", "hourly_total"), _DAPANE_CASES)
def test_national_examples_replay_in_dapane(
    filename: str,
    hourly_total: Fraction,
) -> None:
    """A synthetic 45-minute ordinary activity has the same exact total."""
    pytest.importorskip("dapane", reason="Dapane is an optional installed consumer")
    release = UnitQuoteRelease.model_validate_json((_EXAMPLES / filename).read_bytes())
    quote = next(quote for quote in release.quotes if quote.unit == "hour")
    binding = DapaneQuoteBinding(
        provider_quote_id=quote.quote_id,
        quote_id=quote.quote_id,
        target="hypothetical-worker",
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
    report = evaluate_dapane(
        json.dumps(artifact, allow_nan=False),
        (_quantity(quote.quote_id, "hour"),),
        expected_sha256=str(artifact["artifact_sha256"]),
        run_id="hypothetical-worker",
        knowledge_cutoff=_KNOWLEDGE,
    )
    totals = cast("JsonObject", report["totals"])
    assert_that(
        totals["exact"]
        == {
            "numerator": str(hourly_total.numerator),
            "denominator": str(hourly_total.denominator),
        },
    )
