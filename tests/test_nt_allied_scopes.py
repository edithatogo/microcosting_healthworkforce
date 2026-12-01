# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep NT recruitment references separate from accepted wage coverage."""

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

_ROOT = Path(__file__).resolve().parents[1]
_REVIEWS = _ROOT / "conductor/reviews"


def test_nt_allied_recruitment_is_a_conditional_reference() -> None:
    """A named recruitment stream cannot establish a person's pay or eligibility."""
    inventory = FineScopeInventory.model_validate_json(
        (_REVIEWS / "workforce-nt-allied-fine-scopes.json").read_bytes(),
    )
    sources = SourceRegistry.model_validate_json(
        (_REVIEWS / "workforce-nt-allied-sources.json").read_bytes(),
    )
    decisions = load_scope_review(
        _REVIEWS / "workforce-source-gap-screening-20261106.csv",
        _REVIEWS / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    expected = {
        GapTarget("NT", "pharmacy", "public"),
        GapTarget("NT", "dental", "public"),
    }
    assert_that({link.broad for link in inventory.links} == expected)
    assert_that(all(decisions[item].scoped_reference is not None for item in expected))
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))
    assert_that(sources.records[0].holding == "held")
    assert_that(sources.records[0].authority == "primary")
    assert_that(sources.records[0].applicability == "unresolved")
    required = {"employer", "classification", "pay_point", "instrument_family"}
    for target in inventory.targets:
        missing = set(report.missing_dimensions[target.scope_id])
        assert_that(required <= missing)
    with pytest.raises(ValueError, match="No verified source coverage"):
        sources.require_applicable(
            "nt-health-allied-register-2026",
            date(2026, 12, 2),
            "NT",
            "NT Department of Health",
            "Professional 2",
        )
