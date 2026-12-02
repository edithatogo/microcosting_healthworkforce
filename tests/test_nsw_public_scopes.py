# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep NSW public source references distinct from accepted worker costs."""

from datetime import date
from pathlib import Path

import pytest

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that

_REVIEWS = Path(__file__).resolve().parents[1] / "conductor/reviews"


def test_nsw_public_sources_remain_conditional() -> None:
    """Role, award and published rate do not establish individual eligibility."""
    inventory = FineScopeInventory.model_validate_json(
        (_REVIEWS / "workforce-nsw-public-fine-scopes.json").read_bytes(),
    )
    sources = SourceRegistry.model_validate_json(
        (_REVIEWS / "workforce-nsw-public-sources.json").read_bytes(),
    )
    decisions = load_scope_review(
        _REVIEWS / "workforce-source-gap-screening-20261106.csv",
        _REVIEWS / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    roles = {
        "nsw-public-dental-officer-level1": (
            "Dental Officer",
            "dental",
            "Dental Officer Level 1",
            "nsw-dental-officers-award-2025",
        ),
        "nsw-public-hospital-assistant-grade1": (
            "Hospital Assistant",
            "operational_support",
            "Hospital Assistant Grade 1",
            "nsw-hsu-pay-attachment-2026",
        ),
        "nsw-ambulance-paramedic-level1": (
            "Paramedic",
            "ambulance_paramedic",
            "Paramedic Level 1",
            "nsw-ambulance-paramedics-award-2026",
        ),
    }
    reviewed_roles = [
        target for target in inventory.targets if target.scope_id in roles
    ]
    assert_that({target.scope_id for target in reviewed_roles} == set(roles))
    for target in reviewed_roles:
        occupation, family, classification, source_id = roles[target.scope_id]
        broad = GapTarget("NSW", family, "public")
        assert_that(target.occupation == occupation)
        assert_that(target.classification == classification)
        assert_that(source_id in target.source_ids)
        linked = any(
            link.scope_id == target.scope_id and link.broad == broad
            for link in inventory.links
        )
        assert_that(linked)
        assert_that(decisions[broad].scoped_reference is not None)
        assert_that(decisions[broad].default_costing == "excluded")
        missing = set(report.missing_dimensions[target.scope_id])
        assert_that({"employer", "pay_point", "employment_type"} <= missing)
        with pytest.raises(ValueError, match="No verified source coverage"):
            sources.require_applicable(
                source_id,
                date(2026, 12, 2),
                "NSW",
                "NSW Health",
                classification,
            )
    assert_that(
        all(
            record.holding == "held" and record.applicability == "unresolved"
            for record in sources.records
        ),
    )
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))
