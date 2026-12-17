# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify the narrow QAS source reference without accepting an appointment."""

from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest

from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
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
    benchmark = UnitQuoteRelease.model_validate_json(
        (
            _ROOT / "examples" / "dapane" / "qas-night-reference-release.json"
        ).read_bytes(),
    )
    assert_that(
        benchmark.sources.records[0].sha256 == release.sources.records[0].sha256,
    )
    registry = SourceRegistry(
        records=instruments.records
        + release.sources.records
        + benchmark.sources.records,
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, registry)
    expected = {
        f"qas-acp-qualified-level2-band2-increment{i}-20260901": f"Increment {i}"
        for i in range(1, 8)
    }
    assert_that(report.scope_ids == tuple(expected))
    assert_that(
        {target.scope_id: target.pay_point for target in inventory.targets} == expected,
    )
    assert_that(
        {link.broad for link in inventory.links}
        == {GapTarget("QLD", "ambulance_paramedic", "public")},
    )
    for target in inventory.targets:
        assert_that(target.classification == "Level 2 Band 2")
        assert_that(target.occupation == "qualified advanced care paramedic")
        assert_that(target.employer == "Queensland Ambulance Service")
        assert_that(target.effective_from == date(2026, 9, 1))
        assert_that(
            target.source_ids
            == (
                "qas-2025-certified-agreement",
                "qas-2016-award-20260901-reprint",
                "qas-2026-cpi-night-reference-increment5"
                if target.pay_point == "Increment 5"
                else "qas-2026-cpi-updated-wage-schedule",
            ),
        )
        assert_that(
            set(report.missing_dimensions[target.scope_id])
            == {
                "employment_type",
                "work_pattern",
                "effective_to",
            },
        )
    assert_that(
        release.classification
        == "ACP Level 2 Band 2 Increment 1 (published reference only)",
    )
    assert_that(release.sources.records[0].classifications == (release.classification,))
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


def test_qas_named_roles_have_separate_review_only_sources() -> None:
    """Schedule 3 names multiple entry routes at some of the same pay points."""
    handoff = load_coverage_handoff(_ROOT)
    portfolio = handoff.portfolio
    broad = GapTarget("QLD", "ambulance_paramedic", "public")
    roles = [
        item
        for item in portfolio.targets_for(broad)
        if "qld-ambulance-roles" in portfolio.scope_batches[item.scope_id]
    ]
    # Agreement PDF pages 48-57. Cadet higher duties and restricted senior
    # supervisor increments do not establish substantive appointments.
    expected = {
        "Ambulance attendant": ("Level 1", (1,)),
        "Certificate IV officer": ("Level 1", (4,)),
        "Paramedic": ("Level 1", (5,)),
        "Patient transport paramedic": ("Level 1", (5,)),
        "Advanced skills paramedic point 1": ("Level 1", (6,)),
        "Advanced skills paramedic point 2": ("Level 1", (7,)),
        "Emergency medical dispatcher": ("Level 1", tuple(range(1, 9))),
        "Indigenous and culturally and linguistically diverse cadet program": (
            "Level 1",
            (1, 2, 3, 4),
        ),
        "Patient transport officer": ("Level 1", (1, 2, 3)),
        "Designated Certificate IV patient transport officer": ("Level 1", (4,)),
        "Advanced care paramedic intern": ("Level 2 Band 1", (1, 2)),
        "Extended role advanced care paramedic": ("Level 3 Band 1", (1, 2, 3)),
        "Critical care paramedic intern": ("Level 3 Band 1", (1,)),
        "Qualified critical care paramedic": ("Level 3 Band 2", (1, 2, 3, 4, 5)),
        "Extended role critical care paramedic": ("Level 3 Band 3", (1, 2, 3)),
        "Operations centre supervisor": ("Level 4 Band 2", (1, 2, 3)),
    }
    pairs = {
        (name, level, f"Increment {number}")
        for name, (level, steps) in expected.items()
        for number in steps
    }
    assert_that(len(roles) == len(pairs))
    assert_that({(r.occupation, r.classification, r.pay_point) for r in roles} == pairs)
    schedule = "qas-2026-cpi-schedule-1-role-review"
    sources = {record.source_id: record for record in portfolio.sources.records}
    assert_that(
        sources[schedule].sha256
        == sources["qas-2026-cpi-updated-wage-schedule"].sha256,
    )
    assert_that(handoff.decisions[broad].default_costing == "excluded")
    for role in roles:
        assert_that(role.employer == "Queensland Ambulance Service")
        assert_that(role.effective_from == date(2026, 9, 1))
        assert_that(
            role.source_ids
            == (
                "qas-2025-certified-agreement",
                "qas-2016-award-20260901-reprint",
                schedule,
            ),
        )
        assert_that(
            all(sources[key].applicability == "unresolved" for key in role.source_ids),
        )
        assert_that(
            set(portfolio.review.missing_dimensions[role.scope_id])
            == {"employment_type", "work_pattern", "effective_to"},
        )
