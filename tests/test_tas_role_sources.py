# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep Tasmanian employment-register roles and salary columns conditional."""

from collections import Counter
from datetime import date
from pathlib import Path

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that


def test_tas_register_links_roles_without_assuming_a_worker_or_pay_point() -> None:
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
        "tas-doh-ahp-pharmacist-level1-2": (
            "Pharmacist",
            "pharmacy",
            "Allied Health Professional Level 1-2",
            "tas-doh-ahp-recruitment-2026-2028",
        ),
        "tas-doh-ahp-medical-scientist-level1-2": (
            "Medical Scientist",
            "health_science_pathology",
            "Allied Health Professional Level 1-2",
            "tas-doh-ahp-recruitment-2026-2028",
        ),
        "tas-doh-oral-health-therapist": (
            "Dental or Oral Health Therapist",
            "dental",
            "Allied Health Professional Level 1-2",
            "tas-doh-oral-health-register-2026",
        ),
        "tas-doh-dental-assistant": (
            "Dental Assistant",
            "technical_assistant",
            "General Stream Band 3",
            "tas-doh-dental-assistant-register-2026",
        ),
        "tas-doh-administrative-assistant": (
            "Administrative Assistant",
            "administrative_managerial",
            "General Stream Band 2",
            "tas-doh-administrative-assistant-2026",
        ),
        "tas-doh-tasequip-maintenance": (
            "Asset Officer Maintenance",
            "operational_support",
            "Operational Health Officer Level 2",
            "tas-doh-tasequip-maintenance-2026",
        ),
        "tas-doh-intensive-care-paramedic": (
            "Intensive Care Paramedic",
            "ambulance_paramedic",
            "Intensive Care Paramedic",
            "tas-doh-ic-paramedic-register-2026",
        ),
        "tas-doh-occupational-therapy-education-lead-ahp4": (
            "Occupational Therapy Lead - Clinical Education and Support",
            "allied_health",
            "Allied Health Professional Level 4",
            "tas-doh-ot-clinical-education-526834",
        ),
        "tas-doh-launceston-medical-scientist-research-ahp1-2": (
            "Medical Scientist, Launceston Pathology research and education duties",
            "health_science_pathology",
            "Allied Health Professional Level 1-2",
            "tas-doh-launceston-medical-scientist-529141",
        ),
        "tas-rural-medical-2025-employer-approved-recall": (
            "Rural Medical Practitioner",
            "medical",
            "Rural Medical Practitioner",
            "tas-rural-medical-2025",
        ),
        "tas-rural-medical-2022-employer-approved-recall": (
            "Rural Medical Practitioner",
            "medical",
            "Rural Medical Practitioner",
            "tas-rural-medical-2022",
        ),
        "tas-medical-2025-schedule-1": (
            "Medical Practitioner",
            "medical",
            "Schedule 1 medical classifications",
            "tas-medical-2025",
        ),
    }
    research_work_patterns = {
        "tas-doh-occupational-therapy-education-lead-ahp4": (
            "Part-time day work up to 38 hours per fortnight"
        ),
        "tas-doh-launceston-medical-scientist-research-ahp1-2": (
            "Part-time shift work, 60.8 hours per fortnight"
        ),
    }
    assert_that({item.scope_id for item in inventory.targets} == set(roles))
    for item in inventory.targets:
        occupation, family, classification, source_id = roles[item.scope_id]
        work_pattern = research_work_patterns.get(item.scope_id)
        sector = "research_academic" if work_pattern else "public"
        broad = GapTarget("TAS", family, sector)
        assert_that(item.occupation == occupation)
        assert_that(item.classification == classification)
        assert_that(source_id in item.source_ids)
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
                "effective_from",
                "effective_to",
            }.issubset(report.missing_dimensions[item.scope_id]),
        )
        assert_that(item.work_pattern == work_pattern)
        assert_that(item.employment_type == ("Permanent" if work_pattern else None))
        if work_pattern:
            assert_that("tas-allied-health-agreement-2025" in item.source_ids)
        else:
            assert_that("employment_type" in report.missing_dimensions[item.scope_id])
    oral = next(
        item
        for item in inventory.targets
        if item.scope_id == "tas-doh-oral-health-therapist"
    )
    assert_that(oral.instrument_family is None)
    assert_that(oral.source_ids == ("tas-doh-oral-health-register-2026",))
    assert_that(all(record.applicability == "unresolved" for record in sources.records))
    assert_that(all(record.holding == "held" for record in sources.records))
    predecessor = next(
        record for record in sources.records if record.source_id == "tas-medical-2022"
    )
    assert_that(
        predecessor.sha256
        == "6d0febe3874af93a9b09d89dcccf0479ce146f82f72645fc5e42e26d49434026",
    )
    assert_that(predecessor.authority == "primary")
    assert_that(predecessor.applicability == "unresolved")
    earlier = next(
        record
        for record in sources.records
        if record.source_id == "tas-salaried-medical-2019"
    )
    decision = next(
        record
        for record in sources.records
        if record.source_id == "tas-salaried-medical-2019-decision"
    )
    assert_that(predecessor.supersedes == (earlier.source_id,))
    assert_that(earlier.approved_on == decision.approved_on == date(2020, 12, 23))
    assert_that(
        earlier.sha256
        == "ebf6390b358b6245f6a4f13ea150e9316be3f89237e9648f20512950a56a78bd",
    )
    assert_that(
        decision.sha256
        == "c4fef8dff7b707e7de90bffd339d45f64350888627071c92421e1b2088cbc380",
    )
    assert_that(
        all(decision.default_costing == "excluded" for decision in decisions.values()),
    )


def test_tas_medical_2017_holds_sources_without_resolving_payroll_dates() -> None:
    """The approval trigger and disputed relationship are not actual dates."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-tas-role-sources.json").read_text(),
    )
    by_id = {record.source_id: record for record in sources.records}
    earliest = by_id["tas-salaried-medical-2017"]
    decision = by_id["tas-salaried-medical-2017-decision"]
    assert_that(earliest.approved_on == decision.approved_on == date(2017, 12, 22))
    assert_that(earliest.nominal_expiry == date(2019, 7, 31))
    assert_that(decision.nominal_expiry == earliest.nominal_expiry)
    assert_that(earliest.effective_from is None and decision.effective_from is None)
    assert_that(by_id["tas-salaried-medical-2019"].supersedes == ())
    assert_that(
        earliest.sha256
        == "07cc71af866b70859603fc3f77f14f3409e678c28259ed947771d3f058bc2089",
    )
    assert_that(
        decision.sha256
        == "b292b963a28fc4e73bbbcf4510f9f8e0acbae5f6e6efa36169d83c8b7dcb61cb",
    )


def test_tas_medical_wages_preserve_distinct_schedules_and_triggers() -> None:
    """Retain the published rows and keep predecessor comparisons out of export."""
    root = Path(__file__).resolve().parents[1]
    reviews = root / "conductor" / "reviews"
    portfolio = load_coverage_handoff(root).portfolio
    expected_chains = {
        "tas-rural-medical-2022-employer-approved-recall": (
            "tas-rural-medical-2022",
            "tas-rural-medical-2022-decision",
        ),
        "tas-rural-medical-2025-employer-approved-recall": (
            "tas-rural-medical-2022",
            "tas-rural-medical-2025",
            "tas-rural-medical-2025-decision",
        ),
        "tas-medical-2025-schedule-1": (
            "tas-medical-2022",
            "tas-medical-2025",
            "tas-medical-2025-decision",
            "tas-medical-award-s099-2025",
            "tas-salaried-medical-2019",
        ),
    }
    for scope, chain in expected_chains.items():
        assert_that(portfolio.related_source_chain(scope) == chain)
    wages = PublishedWageCandidates.model_validate_json(
        (reviews / "workforce-tas-medical-wage-source-rates.json").read_bytes(),
    )
    wages.check_sources(portfolio.sources)
    assert_that(all(row.date_basis == "first_full_pay_period" for row in wages.records))
    assert_that(
        [
            (row.source_id, row.trigger_on, row.amounts_aud)
            for row in wages.records
            if row.classification == "Rural Medical Practitioner"
        ]
        == [
            ("tas-rural-medical-2022", date(2023, 9, 1), {"hour": "191.64"}),
            ("tas-rural-medical-2022", date(2024, 4, 1), {"hour": "197.39"}),
            ("tas-rural-medical-2025", date(2025, 4, 1), {"hour": "203.31"}),
            ("tas-rural-medical-2025", date(2026, 4, 1), {"hour": "209.41"}),
        ],
    )
    annual = tuple(row for row in wages.records if row.source_id == "tas-medical-2025")
    assert_that(len(annual) + 4 == len(wages.records))
    assert_that(all(row.amounts_aud.keys() == {"year"} for row in annual))
    assert_that(all(row.trigger_on == date(2026, 1, 1) for row in annual))
    classification_count = 36
    assert_that(
        len(annual)
        == len({row.classification for row in annual})
        == classification_count,
    )
    by_id = {row.candidate_id: row for row in annual}
    assert_that(
        by_id["tas-medical-mp-l4a-2026-01-01"].amounts_aud == {"year": "121540"},
    )
    assert_that(by_id["tas-medical-mp-l3-2026-01-01"].amounts_aud == {"year": "105029"})
    assert_that(
        by_id["tas-medical-ssmp-l3-2026-01-01"].amounts_aud == {"year": "319701"},
    )


def test_tas_nursing_and_allied_wages_retain_approved_base_columns() -> None:
    """Keep the two sources' distinct increments, pay points and approval dates."""
    root = Path(__file__).resolve().parents[1]
    sources = load_coverage_handoff(root).portfolio.sources
    wages = PublishedWageCandidates.model_validate_json(
        (
            root
            / "conductor"
            / "reviews"
            / "workforce-tas-nursing-allied-wage-source-rates.json"
        ).read_bytes(),
    )
    wages.check_sources(sources)
    nursing = "tas-nurses-midwives-agreement-2023"
    allied = "tas-allied-health-agreement-2025"
    source_by_id = {record.source_id: record for record in sources.records}
    assert_that(source_by_id[nursing].approved_on == date(2023, 11, 30))
    assert_that(source_by_id[nursing].effective_from == date(2023, 7, 1))
    assert_that(source_by_id[allied].approved_on == date(2026, 5, 7))
    assert_that(source_by_id[allied].effective_from == date(2025, 7, 1))
    counts = {
        (nursing, date(2023, 12, 1)): 14,
        (nursing, date(2024, 12, 1)): 14,
        (nursing, date(2025, 12, 1)): 14,
        (allied, date(2025, 12, 1)): 54,
        (allied, date(2026, 12, 1)): 54,
        (allied, date(2027, 9, 1)): 54,
    }
    assert_that(
        Counter((row.source_id, row.trigger_on) for row in wages.records) == counts,
    )
    assert_that(
        all(
            row.date_basis == "first_full_pay_period"
            and row.amounts_aud.keys() == {"year"}
            for row in wages.records
        ),
    )
    salary = {
        (row.source_id, row.classification, row.trigger_on): row.amounts_aud["year"]
        for row in wages.records
    }
    assert_that(len(salary) == len(wages.records))
    expected = {
        (nursing, "Grade 3, Year 1", date(2025, 12, 1)): "80524",
        (nursing, "Grade 3, Year 4", date(2025, 12, 1)): "90081",
        (nursing, "Grade 4, Year 5", date(2025, 12, 1)): "109175",
        (allied, "AHPA", date(2025, 12, 1)): "72076",
        (allied, "AHPA", date(2026, 12, 1)): "75063",
        (allied, "AHP6-G3-Y2", date(2027, 9, 1)): "214150",
    }
    assert_that({key: salary[key] for key in expected} == expected)


def test_tas_ambulance_wages_keep_legacy_increments_and_later_salary_columns() -> None:
    """Retain the source dates and avoid inferring translated classifications."""
    root = Path(__file__).resolve().parents[1]
    portfolio = load_coverage_handoff(root).portfolio
    agreement = "tas-ambulance-agreement-2025"
    award = "tas-ambulance-award-s004-2026"
    role = next(
        row
        for row in portfolio.inventory.targets
        if row.scope_id == "tas-doh-intensive-care-paramedic"
    )
    source_ids = {
        agreement,
        award,
        f"{agreement}-decision",
        f"{agreement}-annexure",
        f"{award}-decision",
    }
    assert_that(source_ids <= set(role.source_ids))
    sources = {record.source_id: record for record in portfolio.sources.records}
    assert_that(all(sources[key].applicability == "unresolved" for key in source_ids))
    assert_that(sources[agreement].effective_from == date(2025, 7, 1))
    assert_that(sources[agreement].approved_on == date(2026, 8, 11))
    wages = PublishedWageCandidates.model_validate_json(
        (
            root / "conductor/reviews/workforce-tas-ambulance-wage-source-rates.json"
        ).read_bytes(),
    )
    wages.check_sources(portfolio.sources)
    legacy, current, scheduled = date(2025, 12, 1), date(2026, 12, 1), date(2027, 9, 1)
    assert_that(
        Counter(row.trigger_on for row in wages.records)
        == {
            legacy: 5,
            current: 67,
            scheduled: 67,
        },
    )
    assert_that(
        all(
            row.source_id == agreement
            and row.date_basis == "first_full_pay_period"
            and row.amounts_aud.keys() == {"year"}
            for row in wages.records
        ),
    )
    rows = {(row.classification, row.trigger_on): row for row in wages.records}
    assert_that(len(rows) == len(wages.records))
    expected = {
        ("Intensive Care Paramedic 03, pre-registration structure", legacy): "104898",
        ("Intensive Care Paramedic 01", current): "108766",
        ("Intensive Care Paramedic 03", current): "114663",
        ("Paramedic Educator Level 2 Year 2", scheduled): "167782",
        ("Communication Centre Educator 02", scheduled): "118258",
        (
            "Clinical Support Officer, transition row for former increment 04",
            current,
        ): "130475",
    }
    assert_that({key: rows[key].amounts_aud["year"] for key in expected} == expected)
    cso = [
        row
        for row in wages.records
        if row.classification.startswith("Clinical Support Officer")
    ]
    assert_that(Counter(row.trigger_on for row in cso) == {current: 4, scheduled: 4})
    assert_that(all("Merged classification cells" in row.citation for row in cso))


def test_tas_fortnightly_salary_sources_preserve_separate_award_scopes() -> None:
    """A shared calculation does not make awards interchangeable."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    by_id = {r.source_id: r for r in portfolio.sources.records}
    nursing = {f"tas-nurses-midwives-award-s198-{year}" for year in (2023, 2024, 2025)}
    health = "tas-health-human-services-award-s177-2025"
    state = "tas-state-service-award-s085-2025"
    ambulance = "tas-ambulance-award-s004-2025"
    medical = "tas-medical-award-s099-2025"
    editions = nursing | {health, state, ambulance, medical}
    expected = {
        "tas-public-registered-nurse-midwife-grade3": nursing,
        "tas-medical-2025-schedule-1": {medical},
        "tas-doh-intensive-care-paramedic": {ambulance},
        "tas-doh-ahp-pharmacist-level1-2": {health},
        "tas-doh-ahp-medical-scientist-level1-2": {health},
        "tas-doh-occupational-therapy-education-lead-ahp4": {health},
        "tas-doh-launceston-medical-scientist-research-ahp1-2": {health},
        "tas-doh-dental-assistant": {health},
        "tas-doh-administrative-assistant": {health},
        "tas-doh-tasequip-maintenance": {health},
    }
    actual = {
        row.scope_id: linked
        for row in portfolio.inventory.targets
        if (linked := editions.intersection(row.source_ids))
    }
    assert_that(actual == expected)
    assert_that(len({by_id[key].sha256 for key in editions}) == len(editions))
    for key in editions:
        award = by_id[key]
        assert_that(award.jurisdiction == "TAS")
        assert_that(award.authority == "primary" and award.holding == "held")
        assert_that(award.applicability == "unresolved")
        assert_that(award.verified_through is None)
        assert_that("Internet Archive capture" in award.edition)
        if key.endswith("-2025"):
            assert_that(award.approved_on == date(2025, 9, 23))
            assert_that(award.effective_from is None)
    for start in (date(2023, 12, 1), date(2024, 11, 15)):
        edition = by_id[f"tas-nurses-midwives-award-s198-{start.year}"]
        assert_that(edition.effective_from == start)
