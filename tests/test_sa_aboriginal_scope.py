# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Retain one advertised SA Aboriginal health role as a conditional scope."""

from pathlib import Path

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that


def test_sa_wchn_role_and_salary_endpoints_are_review_routes() -> None:
    """Employer, temporary basis and salary steps do not prove an appointment."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-sa-aboriginal-fine-scopes.json").read_text(),
    )
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-sa-aboriginal-sources.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    assert_that({target.pay_point for target in inventory.targets} == {"1", "4"})
    assert_that(
        {link.broad for link in inventory.links}
        == {GapTarget("SA", "aboriginal_torres_strait_islander_health", "public")},
    )
    for target in inventory.targets:
        assert_that(target.employer == "Women's and Children's Health Network")
        assert_that(target.employment_type == "full-time fixed-term")
        assert_that(target.effective_from is None)
        assert_that("effective_from" in report.missing_dimensions[target.scope_id])
        assert_that(
            set(target.source_ids)
            == {"sa-salaried-2026", "sa-wchn-job-949158", "sa-wchn-role-949158"},
        )
    assert_that(
        all(
            record.holding == "held" and record.applicability == "unresolved"
            for record in sources.records
        ),
    )
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))
