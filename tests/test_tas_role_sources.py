# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep Tasmanian employment-register roles and salary columns conditional."""

from pathlib import Path

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that


def test_tas_register_links_two_roles_without_assuming_a_worker_or_pay_point() -> None:
    """The shared source and several employment options do not multiply prices."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-tas-role-fine-scopes.json").read_text(),
    )
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-tas-role-sources.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    roles = {
        "tas-doh-ahp-pharmacist-level1-2": ("Pharmacist", "pharmacy"),
        "tas-doh-ahp-medical-scientist-level1-2": (
            "Medical Scientist",
            "health_science_pathology",
        ),
    }
    assert_that({item.scope_id for item in inventory.targets} == set(roles))
    for item in inventory.targets:
        occupation, family = roles[item.scope_id]
        broad = GapTarget("TAS", family, "public")
        assert_that(item.occupation == occupation)
        assert_that(item.classification == "Allied Health Professional Level 1-2")
        assert_that(
            any(
                link.scope_id == item.scope_id and link.broad == broad
                for link in inventory.links
            ),
        )
        assert_that(decisions[broad].scoped_reference is not None)
        assert_that(decisions[broad].default_costing == "excluded")
        assert_that(
            {
                "employer",
                "pay_point",
                "employment_type",
                "effective_from",
                "effective_to",
            }.issubset(report.missing_dimensions[item.scope_id]),
        )
    assert_that(
        all(
            record.holding == "held" and record.applicability == "unresolved"
            for record in sources.records
        ),
    )
    assert_that(
        all(decision.default_costing == "excluded" for decision in decisions.values()),
    )
