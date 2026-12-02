# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep ACT role descriptions as conditional source-review targets."""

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


def test_act_nursing_wages_retain_three_scheduled_columns() -> None:
    """Bind the salary table to its held source and preserve both date meanings."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-act-role-sources.json").read_bytes(),
    )
    wages = PublishedWageCandidates.model_validate_json(
        (reviews / "workforce-act-nursing-wage-source-rates.json").read_bytes(),
    )
    wages.check_sources(sources)
    assert_that(
        {row.source_id for row in wages.records}
        == {"act-nursing-and-midwifery-2023-2026"},
    )
    assert_that(
        Counter(row.trigger_on for row in wages.records)
        == {date(2024, 12, 1): 61, date(2025, 6, 1): 61, date(2025, 12, 1): 61},
    )
    assert_that(
        all(
            row.date_basis == "first_full_pay_period"
            and row.amounts_aud.keys() == {"year"}
            for row in wages.records
        ),
    )
    selected = [row for row in wages.records if row.trigger_on == date(2025, 12, 1)]
    salaries = {row.classification: row for row in selected}
    assert_that(len(salaries) == len(selected))
    first = salaries["Registered Nurse Level 1, salary row 1"]
    assert_that(first.amounts_aud == {"year": "82993"})
    assert_that("Column printed from 2025-12-04" in first.citation)
    assert_that(
        salaries["Midwife (RM) Level 2, salary row 4"].amounts_aud
        == {"year": "119223"},
    )
    assert_that(
        {
            name: row.amounts_aud["year"]
            for name, row in salaries.items()
            if name.startswith(("Assistant in Nursing", "Enrolled Nurse"))
        }
        == {
            "Assistant in Nursing, salary row 1": "65279",
            "Assistant in Nursing, salary row 2": "67279",
            "Enrolled Nurse Level 1, salary row 1": "75849",
            "Enrolled Nurse Level 1, salary row 2": "77041",
            "Enrolled Nurse Level 1, salary row 3": "78230",
            "Enrolled Nurse Level 1, salary row 4": "79421",
            "Enrolled Nurse Level 1, salary row 5": "80611",
            "Enrolled Nurse Level 2": "81806",
        },
    )
