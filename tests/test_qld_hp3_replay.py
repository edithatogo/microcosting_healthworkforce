# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay two published wage references through static and dated costing."""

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

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "dapane"
_SERVICE_DAY = date(2026, 11, 13)
_CUTOFF = date(2026, 11, 29)
_ZONE = ZoneInfo("Australia/Brisbane")
_HOURS = Decimal("0.75")
_BASIS = "Synthetic 45-minute ordinary-hours reference activity"
_CASES = [
    ("qld-hp3p1", "46.0658", Fraction(690987, 20000), "34.55"),
    ("qld-hp3p2", "48.6842", Fraction(730263, 20000), "36.51"),
]


def _inputs(
    pay_point: str,
) -> tuple[UnitQuoteRelease, QuoteQuantity, CostRelease, DatedResourceUse]:
    release = UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / f"{pay_point}-release.json").read_bytes(),
    )
    quote = release.quotes[0]
    static = QuoteQuantity(
        quantity_id="synthetic-activity",
        quote_id=quote.quote_id,
        unit="hour",
        quantity=_HOURS,
        valued_on=_SERVICE_DAY,
        quantity_kind="analyst_assumption",
        basis=_BASIS,
    )
    rate = RatePeriod(
        rate_id=quote.quote_id,
        resource_id=pay_point,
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
    starts_at = datetime.combine(_SERVICE_DAY, time(9), _ZONE)
    activity = DatedResourceUse(
        quantity_id=static.quantity_id,
        resource_id=pay_point,
        starts_at=starts_at,
        ends_at=starts_at + timedelta(minutes=45),
        hours=_HOURS,
        unit="resource_hours",
        distribution="uniform_elapsed_v1",
        quantity_kind=static.quantity_kind,
        quantity_basis=static.basis,
    )
    return release, static, dated, activity


@pytest.mark.parametrize(
    ("pay_point", "hourly", "expected"),
    [case[:3] for case in _CASES],
)
def test_provider_replays_hp3_sources(
    pay_point: str,
    hourly: str,
    expected: Fraction,
) -> None:
    """The two source editions agree with independent exact totals."""
    release, static, dated, activity = _inputs(pay_point)
    quote = release.quotes[0]
    assert_that(str(quote.amount) == hourly and quote.starts_on == date(2026, 9, 1))
    ledger = cost_dated_quantities(dated, (activity,)).ledger
    assert_that(price_units(release, (static,)).total == expected)
    assert_that(
        Fraction(ledger.exact_total_numerator, ledger.exact_total_denominator)
        == expected,
    )


@pytest.mark.parametrize(
    ("pay_point", "expected", "rounded"),
    [(point, total, rounded) for point, _, total, rounded in _CASES],
)
def test_installed_dapane_replays_hp3_sources(
    pay_point: str,
    expected: Fraction,
    rounded: str,
) -> None:
    """Installed Dapane and the provider agree at both source pay points."""
    pytest.importorskip(
        "dapane",
        reason="Native Dapane is an optional installed consumer",
    )
    release, static, dated, activity = _inputs(pay_point)
    quote = release.quotes[0]
    binding = DapaneQuoteBinding(
        provider_quote_id=quote.quote_id,
        quote_id=quote.quote_id,
        target=pay_point,
        unit="hour",
        per_quantity="1",
        components=(quote.component,),
        component_basis="Direct published base hourly reference",
        price_year=2026,
    )
    artifact = export_dapane_quotes(release, (binding,))
    static_report = evaluate_dapane(
        json.dumps(artifact, allow_nan=False),
        (static,),
        expected_sha256=str(artifact["artifact_sha256"]),
        run_id=pay_point,
        knowledge_cutoff=_CUTOFF,
    )
    native, dated_report = evaluate_dated_dapane(
        dated,
        (activity,),
        DapaneDatedPolicy(pay_point, _CUTOFF, 2026),
    )
    assert_that(native == cost_dated_quantities(dated, (activity,)))
    assert_that(Fraction(native.ledger.components["base_salary"]) == expected)
    for report in (static_report, dated_report):
        totals = cast("JsonObject", report["totals"])
        assert_that(
            totals["exact"]
            == {
                "numerator": str(expected.numerator),
                "denominator": str(expected.denominator),
            },
        )
        assert_that(totals["rounded"] == rounded)
