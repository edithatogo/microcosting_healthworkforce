# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Connect conditional Queensland scopes to their published source records."""

from datetime import date
from pathlib import Path

import pytest

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from tests.checks import assert_that

_ROOT = Path(__file__).resolve().parents[1]
_REVIEWS = _ROOT / "conductor" / "reviews"
_EXAMPLES = _ROOT / "examples" / "dapane"


def test_qld_hpdo_fine_scopes_keep_appointment_and_basis_unresolved() -> None:
    """The two wage references do not qualify an employee or a whole sector."""
    inventory = FineScopeInventory.model_validate_json(
        (_REVIEWS / "workforce-qld-hpdo-fine-scopes.json").read_text(),
    )
    award = SourceRegistry.model_validate_json(
        (_REVIEWS / "workforce-qld-hpdo-award-source.json").read_text(),
    )
    releases = {
        point: UnitQuoteRelease.model_validate_json(
            (_EXAMPLES / f"qld-hp3p{point}-release.json").read_text(),
        )
        for point in ("1", "2")
    }
    registry = SourceRegistry(
        records=award.records
        + tuple(
            record
            for release in releases.values()
            for record in release.sources.records
        ),
    )
    decisions = load_scope_review(
        _REVIEWS / "workforce-source-gap-screening-20261106.csv",
        _REVIEWS / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, registry)
    roles = {
        "pharmacist",
        "pharmacy technician",
        "medical laboratory scientist",
        "medical laboratory technician",
        "researcher",
        "clinical trial coordinator",
    }
    assert_that(
        {(item.occupation, item.pay_point) for item in inventory.targets}
        == {(role, point) for role in roles for point in releases},
    )
    assert_that(len(report.scope_ids) == len(roles) * len(releases))
    assert_that(
        {link.broad for link in inventory.links}
        == {
            GapTarget("QLD", "pharmacy", "public"),
            GapTarget("QLD", "health_science_pathology", "public"),
            GapTarget("QLD", "technical_assistant", "public"),
            GapTarget("QLD", "research_academic", "public"),
        },
    )
    technician_families = {
        "medical-laboratory-technician": {
            "health_science_pathology",
            "technical_assistant",
        },
        "pharmacy-technician": {"pharmacy", "technical_assistant"},
    }
    for role, families in technician_families.items():
        for point in releases:
            scope_id = f"qld-hpdo-{role}-hp3-{point}-20260901"
            assert_that(
                {
                    link.broad.profession_family
                    for link in inventory.links
                    if link.scope_id == scope_id
                }
                == families,
            )
    assert_that(
        all(
            any(
                source.source_id == quote.source_id
                and source.applicability == "verified"
                for source in release.sources.records
            )
            for release in releases.values()
            for quote in release.quotes
        ),
    )
    for item in inventory.targets:
        assert_that(item.effective_from == date(2026, 9, 1))
        assert_that(item.effective_to is None)
        assert_that(item.employer is None)
        assert_that(item.employment_type is None)
        assert_that(item.work_pattern is None)
        point = item.pay_point
        if point is None:
            pytest.fail("Queensland reference target is missing a pay point")
        assert_that(releases[point].quotes[0].source_id in item.source_ids)
        assert_that("employer" in report.missing_dimensions[item.scope_id])
        assert_that("employment_type" in report.missing_dimensions[item.scope_id])
    assert_that(
        all(decision.default_costing == "excluded" for decision in decisions.values()),
    )
