# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Retain SA health ancillary schedule differences and hypothetical valuation."""

from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import cast

import pytest

from microcosting_healthworkforce.dapane_adapter import (
    DapaneQuoteBinding,
    export_dapane_quotes,
)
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
lazy from microcosting_healthworkforce.dapane_adapter import JsonObject

_ROOT = Path(__file__).resolve().parents[1]


def test_sa_ancillary_fine_scopes_keep_dates_and_appointment_unknown() -> None:
    """Both schedule links are review routes, not acceptance of a pay rate."""
    reviews = _ROOT / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-sa-ancillary-fine-scopes.json").read_text(),
    )
    registry = SourceRegistry.model_validate_json(
        (reviews / "workforce-sa-ancillary-source.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, registry)
    assert_that(
        set(report.scope_ids)
        == {"sa-ancillary-nonregional-l2i2", "sa-ancillary-regional-l2i2"},
    )
    assert_that(
        {link.broad for link in inventory.links}
        == {GapTarget("SA", "operational_support", "public")},
    )
    for target in inventory.targets:
        assert_that(target.effective_from is None)
        assert_that(target.employer is None)
        assert_that(target.employment_type is None)
        assert_that("effective_from" in report.missing_dimensions[target.scope_id])
        assert_that(target.source_ids == ("sa-weekly-paid-2025",))
    assert_that(registry.records[0].holding == "held")
    assert_that(registry.records[0].applicability == "unresolved")
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))


def test_sa_nonregional_hypothetical_uses_exact_weekly_units() -> None:
    """Synthetic exposure is not a payroll proration or an individual entitlement."""
    release = UnitQuoteRelease.model_validate_json(
        (_ROOT / "examples/dapane/sa-ancillary-nonregional-reference.json").read_text(),
    )
    quote = release.quotes[0]
    quantity = QuoteQuantity(
        quantity_id="assumed-three-quarter-week",
        quote_id=quote.quote_id,
        unit="week",
        quantity=Decimal("0.75"),
        valued_on=date(2026, 11, 30),
        quantity_kind="analyst_assumption",
        basis="Synthetic exposure at an assumed pay-period start",
    )
    assert_that(release.sources.records[0].kind == "synthetic")
    assert_that(quote.amount == Decimal("1268.82"))
    assert_that(price_units(release, (quantity,)).total == Fraction(190323, 200))
    with pytest.raises(ValueError, match="No verified source coverage"):
        UnitQuoteRelease.model_validate(
            release.model_dump() | {"employer": "SA Health"},
        )
    binding = DapaneQuoteBinding(
        provider_quote_id=quote.quote_id,
        quote_id=quote.quote_id,
        target="hypothetical-sa-worker",
        unit="week",
        per_quantity="1",
        components=("base_salary",),
        component_basis="Published weekly reference only",
        price_year=2026,
    )
    artifact = export_dapane_quotes(release, (binding,))
    exported = cast("list[JsonObject]", artifact["quotes"])
    source = cast("JsonObject", exported[0]["source"])
    assert_that(source["evidence"] == "synthetic")
    assert_that(source["validation"] == "unvalidated")
    with pytest.raises(ValueError, match="outside"):
        price_units(
            release,
            (quantity.model_copy(update={"valued_on": date(2026, 12, 1)}),),
        )
