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


def test_act_medical_wages_and_leave_have_separate_source_editions() -> None:
    """Keep the unchanged wages tied to the original and date the correction."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-act-role-sources.json").read_bytes(),
    )
    wages = PublishedWageCandidates.model_validate_json(
        (reviews / "workforce-act-medical-wage-source-rates.json").read_bytes(),
    )
    wages.check_sources(sources)
    original_id = "act-medical-practitioners-determination-2025-original"
    correction_id = "act-medical-practitioners-determination-2023-2026"
    editions = {record.source_id: record for record in sources.records}
    original, correction = editions[original_id], editions[correction_id]
    commencement = date(2025, 11, 12)
    assert_that(original.effective_from == correction.effective_from == commencement)
    assert_that(original.approved_on == commencement)
    assert_that(correction.approved_on == date(2026, 2, 12))
    assert_that(correction.supersedes == (original_id,))
    assert_that(original.sha256 != correction.sha256)
    annex_row_count = 32
    assert_that(len(wages.records) == annex_row_count)
    assert_that(
        all(
            row.source_id == original_id
            and row.trigger_on == date(2025, 12, 1)
            and row.date_basis == "first_full_pay_period"
            and row.amounts_aud.keys() == {"year"}
            and "Column printed from 2025-12-04" in row.citation
            for row in wages.records
        ),
    )
    salaries = {row.classification: row.amounts_aud["year"] for row in wages.records}
    assert_that(len(salaries) == len(wages.records))
    assert_that(
        {name: amount for name, amount in salaries.items() if ", salary row " in name}
        == {
            "CMO 1, salary row 1": "154722",
            "CMO 1, salary row 2": "166190",
            "CMO 1, salary row 3": "173196",
            "CMO 1, salary row 4": "178830",
            "CMO 1, salary row 5": "185648",
            "CMO 2, salary row 1": "192551",
            "CMO 2, salary row 2": "198346",
            "CMO 2, salary row 3": "209607",
            "CMO 2, salary row 4": "227502",
            "Senior CMO, salary row 1": "244484",
            "Senior CMO, salary row 2": "261936",
        },
    )
    assert_that(salaries["Medical Student Emergency Worker"] == "72326")
    assert_that(salaries["Registrar 1"] == "125473")
    assert_that(salaries["Senior Specialist"] == "274696")


def test_act_registered_wages_preserve_scope_and_pay_period_trigger() -> None:
    """Keep successor pay points and roster-specific bases in one candidate batch."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-act-role-sources.json").read_bytes(),
    )
    wages = PublishedWageCandidates.model_validate_json(
        (reviews / "workforce-act-registered-wage-source-rates.json").read_bytes(),
    )
    wages.check_sources(sources)
    expected_by_agreement = {
        "health-professional": 78,
        "support-services": 28,
        "administrative-classifications": 60,
        "ambulance-service": 16,
        "technical-professional": 20,
    }
    assert_that(
        Counter(row.source_id for row in wages.records)
        == {
            f"act-{name}-2023-2026": count
            for name, count in expected_by_agreement.items()
        },
    )
    schedules = {
        date(2023, 12, 1): ("2023-12-07", 12),
        date(2024, 6, 1): ("2024-06-06", 28),
        date(2024, 12, 1): ("2024-12-05", 54),
        date(2025, 6, 1): ("2025-06-05", 54),
        date(2025, 12, 1): ("2025-12-04", 54),
    }
    assert_that(
        Counter(row.trigger_on for row in wages.records)
        == {trigger: count for trigger, (_, count) in schedules.items()},
    )
    assert_that(
        all(
            row.date_basis == "first_full_pay_period"
            and row.amounts_aud.keys() == {"year"}
            and f"Column printed from {schedules[row.trigger_on][0]}" in row.citation
            for row in wages.records
        ),
    )
    salaries = {
        (row.classification, row.trigger_on): row.amounts_aud["year"]
        for row in wages.records
    }
    assert_that(len(salaries) == len(wages.records))
    december_2025 = date(2025, 12, 1)
    expected = {
        ("Health Professional Level 2, point 2.2", date(2024, 12, 1)): "92535",
        ("Pharmacist Level 2/3, point 3.5 (personal upgrade)", december_2025): "135130",
        (
            "Health Service Officer Level 2, TCH-only retention point",
            date(2024, 6, 1),
        ): "59496",
        (
            "Ambulance Paramedic 1, 44-hour shift pattern, salary row 1",
            december_2025,
        ): "91571",
    }
    assert_that({key: salaries[key] for key in expected} == expected)
