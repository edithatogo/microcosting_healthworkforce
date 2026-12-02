# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep Victorian public role references separate from individual prices."""

from pathlib import Path

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that


def test_victorian_roles_are_conditional_and_dated_by_their_sources() -> None:
    """Advertisements identify role examples, not actual workers or pay points."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-vic-public-role-fine-scopes.json").read_text(),
    )
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-vic-public-role-sources.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    expected = {
        "vic-monash-ot-grade2": (
            "Occupational Therapist",
            "allied_health",
            "Occupational Therapist Grade 2",
            "vic-monash-ot-9995-2026",
        ),
        "vic-av-triage-paramedic": (
            "Triage Practitioner, paramedic pathway",
            "ambulance_paramedic",
            None,
            "vic-av-triage-1957499-2026",
        ),
        "vic-alfred-aboriginal-trainee": (
            "Aboriginal Mental Health Trainee",
            "aboriginal_torres_strait_islander_health",
            None,
            "vic-alfred-trainee-76305-2025",
        ),
    }
    assert_that({item.scope_id for item in inventory.targets} == set(expected))
    for item in inventory.targets:
        occupation, family, classification, source_id = expected[item.scope_id]
        target = GapTarget("VIC", family, "public")
        assert_that(
            item.occupation == occupation and item.classification == classification,
        )
        assert_that(source_id in item.source_ids)
        assert_that(
            any(
                link.scope_id == item.scope_id and link.broad == target
                for link in inventory.links
            ),
        )
        assert_that(decisions[target].scoped_reference is not None)
        assert_that(decisions[target].default_costing == "excluded")
        assert_that(
            {
                "employer",
                "pay_point",
                "employment_type",
                "effective_from",
                "effective_to",
            }.issubset(report.missing_dimensions[item.scope_id]),
        )
    historical = next(
        item
        for item in inventory.targets
        if item.scope_id == "vic-alfred-aboriginal-trainee"
    )
    assert_that(historical.instrument_family is None)
    assert_that(
        all(
            item.holding == "held"
            and item.authority == "primary"
            and item.applicability == "unresolved"
            for item in sources.records
        ),
    )
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))
