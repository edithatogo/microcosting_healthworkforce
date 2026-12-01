# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify the narrow QAS source reference without accepting an appointment."""

from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import (
    QuoteQuantity,
    UnitQuoteRelease,
    price_units,
)
from tests.checks import assert_that

_ROOT = Path(__file__).resolve().parents[1]


def test_qas_reference_stays_scoped_and_prices_explicit_units() -> None:
    """Keep the two published columns separate and stop at the evidence horizon."""
    reviews = _ROOT / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-qas-acp-qualified-fine-scope.json").read_text(),
    )
    instruments = SourceRegistry.model_validate_json(
        (reviews / "workforce-qas-instruments.json").read_text(),
    )
    release = UnitQuoteRelease.model_validate_json(
        (_ROOT / "examples" / "dapane" / "qas-acp-qualified-release.json").read_text(),
    )
    registry = SourceRegistry(records=instruments.records + release.sources.records)
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, registry)
    assert_that(
        report.scope_ids == ("qas-acp-qualified-level2-band2-increment1-20260901",),
    )
    target = inventory.targets[0]
    assert_that(target.employment_type is None)
    assert_that(target.effective_to is None)
    assert_that("employment_type" in report.missing_dimensions[target.scope_id])
    assert_that(
        decisions[GapTarget("QLD", "ambulance_paramedic", "public")].default_costing
        == "excluded",
    )
    assert_that(
        all(record.applicability == "unresolved" for record in instruments.records),
    )

    for unit, quantity, expected in (
        ("fortnight", Decimal("0.75"), Fraction(5373, 2)),
        ("year", Decimal("0.25"), Fraction(93452, 4)),
    ):
        quote = next(item for item in release.quotes if item.unit == unit)
        use = QuoteQuantity(
            quantity_id=f"synthetic-{unit}",
            quote_id=quote.quote_id,
            unit=unit,
            quantity=quantity,
            valued_on=date(2026, 11, 13),
            quantity_kind="analyst_assumption",
            basis="Assumed separate exposure to one published reference column",
        )
        assert_that(price_units(release, (use,)).total == expected)
        with pytest.raises(ValueError, match="outside"):
            price_units(
                release,
                (use.model_copy(update={"valued_on": date(2026, 12, 2)}),),
            )
