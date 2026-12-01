# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep Queensland public support references separate from worker eligibility."""

from pathlib import Path

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that


def test_qld_support_scope_and_source_evidence_remain_conditional() -> None:
    """The award streams and incomplete source holdings must stay visible."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-qld-support-fine-scopes.json").read_text(),
    )
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-qld-support-sources.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    assert_that(
        set(report.scope_ids)
        == {"qld-hwf-health-worker-hwf1-3", "qld-hhs-operational-officer-oo2-1"},
    )
    assert_that(report.link_count == len(report.scope_ids))
    assert_that(
        {link.broad for link in inventory.links}
        == {
            GapTarget("QLD", "aboriginal_torres_strait_islander_health", "public"),
            GapTarget("QLD", "operational_support", "public"),
        },
    )
    expected = {
        "qld-hwf-health-worker-hwf1-3": (
            "HWF1",
            "HWF1.3",
            {"qld-hwf-eb3", "qld-hhs-general-award-20260901", "qld-hwf-wage-page"},
        ),
        "qld-hhs-operational-officer-oo2-1": (
            "OO2",
            "1",
            {"qld-eb12", "qld-hhs-general-award-20260901", "qld-operational-wage-page"},
        ),
    }
    for target in inventory.targets:
        classification, point, source_ids = expected[target.scope_id]
        assert_that(target.classification == classification)
        assert_that(target.pay_point == point)
        assert_that(set(target.source_ids) == source_ids)
        assert_that(target.employer is None)
        assert_that(target.employment_type is None)
        assert_that(target.work_pattern is None)
        assert_that(target.effective_to is None)
        assert_that("employer" in report.missing_dimensions[target.scope_id])
        assert_that("employment_type" in report.missing_dimensions[target.scope_id])
    records = {record.source_id: record for record in sources.records}
    assert_that(
        set(records)
        == {
            "qld-hwf-eb3",
            "qld-eb12",
            "qld-hhs-general-award-20260901",
            "qld-hwf-wage-page",
            "qld-operational-wage-page",
        },
    )
    assert_that(
        all(record.applicability == "unresolved" for record in records.values()),
    )
    assert_that(
        {item.source_id for item in records.values() if item.holding == "held"}
        == {"qld-hwf-eb3", "qld-eb12", "qld-hhs-general-award-20260901"},
    )
    for identity in ("qld-hwf-wage-page", "qld-operational-wage-page"):
        assert_that(records[identity].holding == "referenced_only")
        assert_that(records[identity].sha256 is None)
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))
