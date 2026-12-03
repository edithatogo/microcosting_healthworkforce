# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep Queensland public support references separate from worker eligibility."""

from collections import Counter
from datetime import date
from pathlib import Path

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that


def test_qld_support_scope_and_source_evidence_remain_conditional() -> None:
    """Preserve both award streams and their appointment requirements."""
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
            "qld-brisbane-cpi-mar-2026",
            "qld-qps-officers-award-20260901",
            "qld-state-wage-ruling-20260901",
        },
    )
    assert_that(
        all(record.applicability == "unresolved" for record in records.values()),
    )
    assert_that(all(item.holding == "held" for item in records.values()))
    assert_that(records["qld-brisbane-cpi-mar-2026"].published_on == date(2026, 4, 29))
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))


def test_qld_support_wages_keep_dated_amounts_and_award_streams() -> None:
    """The selected batch retains the payable values and classification notes."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-qld-support-sources.json").read_bytes(),
    )
    wages = PublishedWageCandidates.model_validate_json(
        (reviews / "workforce-qld-support-wage-source-rates.json").read_bytes(),
    )
    wages.check_sources(sources)
    assert_that(
        Counter(
            (row.candidate_id.split("-")[1], row.trigger_on) for row in wages.records
        )
        == {
            (stream, date(year, 9, 1)): count
            for stream, count in {"hwf": 43, "qpso": 30, "hhso": 40}.items()
            for year in (2025, 2026, 2027)
        },
    )
    assert_that(all(row.date_basis == "calendar" for row in wages.records))
    rows = {row.candidate_id: row for row in wages.records}
    adult = rows["qld-hwf-1-3-2026-09-01"]
    assert_that(adult.classification == "HWF1.3" and "note 1" in adult.citation)
    assert_that(adult.amounts_aud == {"fortnight": "2719.40"})
    hhs = rows["qld-hhso-oo2-4e-2026-09-01"]
    qps = rows["qld-qpso-oo2-4e-2026-09-01"]
    assert_that("76-hour" in hhs.classification and "72.5-hour" in qps.classification)
    assert_that("note 1, 2" in hhs.citation and "note 1." in qps.citation)
    assert_that(hhs.amounts_aud == {"fortnight": "2732.00"})
    assert_that(qps.amounts_aud == {"fortnight": "2712.40"})


def test_qld_operational_award_floors_preserve_printed_points() -> None:
    """Bind the two streams, with age footnotes outside the payable values."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-qld-support-sources.json").read_bytes(),
    )
    awards = PublishedWageCandidates.model_validate_json(
        (reviews / "workforce-qld-operational-award-source-rates.json").read_bytes(),
    )
    awards.check_sources(sources)
    assert_that(
        Counter(row.source_id for row in awards.records)
        == {
            "qld-qps-officers-award-20260901": 28,
            "qld-hhs-general-award-20260901": 39,
        },
    )
    assert_that(
        all(
            row.trigger_on == date(2026, 9, 1)
            and row.date_basis == "calendar"
            and row.amounts_aud.keys() == {"fortnight"}
            for row in awards.records
        ),
    )
    rows = {row.candidate_id: row for row in awards.records}
    qps_adult = rows["qld-qpso-award-oo2-1-2026-09-01"]
    hhs_adult = rows["qld-hhso-award-oo2-1-2026-09-01"]
    assert_that(qps_adult.amounts_aud == {"fortnight": "2446"})
    assert_that(hhs_adult.amounts_aud == {"fortnight": "2497"})
    assert_that("Note 4" in qps_adult.citation and "Note 4" in hhs_adult.citation)
    qps_floor = rows["qld-qpso-award-oo4-2-2026-09-01"]
    assert_that(qps_floor.amounts_aud == {"fortnight": "3059"})
    hhs_point_five = rows["qld-hhso-award-oo2-5-2026-09-01"]
    assert_that(hhs_point_five.amounts_aud == {"fortnight": "2732"})
    assert_that(all("-4e-" not in identity for identity in rows))
