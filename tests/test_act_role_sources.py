# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep ACT role descriptions as conditional source-review targets."""

from pathlib import Path

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that


def test_act_roles_keep_appointments_and_pay_periods_unresolved() -> None:
    """Role and classification evidence leaves individual coverage unresolved."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-act-role-fine-scopes.json").read_text(),
    )
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-act-role-sources.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    expected = {
        "act-chs-clinical-pharmacist-ph2-3": (
            "Pharmacist Level 2/3",
            "pharmacy",
            "public",
            "act-health-professional-2023-2026",
        ),
        "act-chs-diagnostic-genomics-hp3": (
            "Health Professional Level 3",
            "health_science_pathology",
            "public",
            "act-health-professional-2023-2026",
        ),
        "act-chs-community-aboriginal-health-po2": (
            "Professional Officer Class 2",
            "aboriginal_torres_strait_islander_health",
            "public",
            "act-technical-professional-2023-2026",
        ),
        "act-chs-clinical-trials-pharmacist-ph2-3": (
            "Pharmacist Level 2/3",
            "pharmacy",
            "research_academic",
            "act-health-professional-2023-2026",
        ),
    }
    described_roles = [item for item in inventory.targets if item.scope_id in expected]
    assert_that({item.scope_id for item in described_roles} == set(expected))
    for item in described_roles:
        classification, family, sector, agreement = expected[item.scope_id]
        broad = GapTarget("ACT", family, sector)
        assert_that(item.classification == classification)
        assert_that(agreement in item.source_ids)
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
