# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile reviewed source batches without inferring worker coverage."""

import json
import re
import sys
from collections import Counter
from datetime import date, timedelta
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.source_coverage_handoff import (
    SourceCoverageHandoff,
    load_coverage_handoff,
    main,
)
from microcosting_healthworkforce.source_fine_scopes import (
    FineScope,
    FineScopeInventory,
    FineScopeLink,
    review_fine_scope_batches,
)
from microcosting_healthworkforce.source_follow_up import build_source_follow_up
from microcosting_healthworkforce.source_gaps import (
    GapTarget,
    ScopeDecision,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.source_scope_report import summarize_scope_review
from tests.checks import assert_that
from tests.test_source_gaps import SCOPED_REFERENCES, SCREENED_TARGETS
from tests.test_source_registry import source

_FINE_SCOPE_COUNT = 531
_SOURCE_RECORD_COUNT = 329
_NSW_LAB_AWARDS = (
    "nsw-professional-salaries-2021-archive",
    "nsw-professional-salaries-2022-archive",
    "nsw-professional-salaries-2023-archive",
    "nsw-professional-salaries-2024-archive",
    "nsw-irc-770-c9400",
    "nsw-industrial-gazette-2022-11-04",
    "nsw-irc-770-c9688",
    "nsw-irc-770-c9901",
    "nsw-health-professional-salaries-award-2025",
)
_SA_MEDICAL_REVISIONS = (
    "sa-medical-officers-award-swc-2022",
    "sa-medical-officers-award-swc-2023",
    "sa-medical-officers-award-swc-2024",
    "sa-medical-officers-award-swc-2025",
)
_BASELINE_COUNTS = (
    _FINE_SCOPE_COUNT,
    803,
    SCOPED_REFERENCES,
    _SOURCE_RECORD_COUNT,
    322,
)


def test_nsw_study_directives_preserve_rescinded_editions() -> None:
    """Keep historical publication order separate from appointment coverage."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    registry = {r.source_id: r for r in portfolio.sources.records}
    earlier: tuple[str, ...] = ()
    for code, published in (
        ("2019-010", "2019-03-11"),
        ("2022-006", "2022-03-09"),
        ("2023-006", "2023-02-15"),
    ):
        record = registry[f"nsw-pd{code}-leave"]
        assert_that(
            str(record.published_on) == published and record.supersedes == earlier,
        )
        assert_that(record.authority == "primary" and record.holding == "held")
        assert_that(
            record.applicability == "unresolved" and record.effective_from is None,
        )
        earlier = (record.source_id,)


def test_published_workforce_supplement_is_held_without_accepting_wages() -> None:
    """A published model output does not resolve the underlying wage source."""
    root = Path(__file__).resolve().parents[1]
    sources = load_coverage_handoff(root).portfolio.sources
    record = next(
        item
        for item in sources.records
        if item.source_id == "victorian-workforce-study-table-s2"
    )
    assert_that(record.holding == "held" and record.authority == "primary")
    assert_that(record.applicability == "unresolved")
    assert_that(record.effective_from is None)
    assert_that(
        record.sha256
        == "c56c2f0d1e4ec644ad61ff419e761714e5c8fe730c24e0f65b79c8f2308900b0",
    )


def test_issuer_publication_dates_remain_distinct_from_source_capture() -> None:
    """The printed bulletin and gazette dates do not backdate held copies."""
    root = Path(__file__).resolve().parents[1]
    sources = load_coverage_handoff(root).portfolio.sources
    records = {record.source_id: record for record in sources.records}
    dates = {
        "nsw-ib2026-006-staff-specialist-rates": date(2026, 1, 20),
        "nsw-ib2026-006-clinical-academic-rates": date(2026, 1, 20),
        "nsw-health-nursing-research-grade-ib2014-036": date(2014, 6, 16),
        "act-chs-neonatal-research-nurse-02cfo-20230810": date(2023, 8, 10),
        "act-gazette-clinical-trials-pharmacist-02q3c": date(2026, 4, 2),
        "act-gazette-dentist-25853-20240509": date(2024, 5, 9),
    }
    for identity, published in dates.items():
        record = records[identity]
        assert_that(record.published_on == published)
        assert_that(record.holding == "held" and record.authority == "primary")
        assert_that(record.applicability == "unresolved")
        with pytest.raises(ValueError, match="publication postdates"):
            record.require_published_by(published - timedelta(days=1))
        with pytest.raises(ValueError, match="retrieval is after"):
            record.require_retrieved_by(published)
        assert_that(record.require_published_by(published) is record)
    old_bulletin = records["nsw-health-nursing-research-grade-ib2014-036"]
    assert_that("28 July 2014" in old_bulletin.edition)


def test_held_public_wages_preserve_trigger_and_column_dates() -> None:
    """Keep each reviewed schedule's distinct dates, pay points and units."""
    root = Path(__file__).resolve().parents[1]
    sources = load_coverage_handoff(root).portfolio.sources
    path = root / "conductor/reviews/workforce-held-public-wage-source-rates.json"
    wages = PublishedWageCandidates.model_validate_json(path.read_bytes())
    wages.check_sources(sources)
    assert_that(
        Counter(row.source_id for row in wages.records)
        == {
            "tas-ambulance-agreement-2025": 46,
            "nt-general-2025-2029-schedule-11": 260,
            "nt-ahp-2025-2029-approved-agreement": 124,
            "nt-nurses-midwives-agreement-2022-2026": 168,
        },
    )
    rows = {row.candidate_id: row for row in wages.records}
    suffix = date(2026, 8, 10)
    ao3 = rows["nt-schedule-11-ao3-salary-row-1-2026-08-10"]
    assert_that(ao3.trigger_on == suffix and ao3.date_basis == "first_full_pay_period")
    assert_that(ao3.amounts_aud == {"year": "70839"} and "2026-08-13" in ao3.citation)
    first = rows["nt-schedule-11-ao3-salary-row-1-2025-11-17"]
    assert_that(
        first.date_basis == "calendar" and first.amounts_aud == {"year": "68776"},
    )
    future = rows["nt-schedule-11-sao2-salary-row-3-2028-08-10"]
    assert_that(future.amounts_aud == {"year": "183696"} and "CPI" in future.citation)
    ahp = rows["nt-aboriginal-health-ahp-class-8-salary-row-4-2028-08-10"]
    assert_that(ahp.amounts_aud == {"year": "185422"})
    nurse = rows["nt-nursing-nurse-2-point-2-1-2025-08-09"]
    assert_that(nurse.amounts_aud == {"year": "80665"})
    assert_that(nurse.date_basis == "first_full_pay_period")
    assert_that("2025-08-19" in nurse.citation and "2025-08-14" in nurse.citation)
    student = rows["nt-nursing-ruson-or-rusom-third-year-casual-2024-08-15"]
    assert_that(
        student.date_basis == "calendar" and student.amounts_aud == {"hour": "37.86"},
    )
    fixed = rows["nt-nursing-ruson-or-rusom-third-year-fixed-period-2024-08-15"]
    assert_that(fixed.amounts_aud == {"year": "61512"})
    cso = rows[
        "tas-ambulance-clinical-support-officer-03-pre-registration-structure-2025-12-01"
    ]
    assert_that(cso.amounts_aud == {"year": "124747"} and "7.2 and 7.3" in cso.citation)


def test_nt_technical_grades_are_separate_from_market_allowance() -> None:
    """The general salary scale cannot identify a technician's grade or premium."""
    root = Path(__file__).resolve().parents[1]
    handoff = load_coverage_handoff(root)
    target = GapTarget("NT", "technical_assistant", "public")
    technical = handoff.portfolio.targets_for(target)
    (scope,) = (t for t in technical if t.occupation == "Pharmacy Technician")
    dental = handoff.portfolio.targets_for(GapTarget("NT", "dental", "public"))
    (assistant,) = (t for t in technical if t in dental)
    assert_that(assistant.scope_id == "nt-health-dental-assistant-technical-1")
    assert_that(assistant.classification == "Dental Assistant T1")
    assert_that(assistant.pay_point is None)
    assert_that(assistant.source_ids == ("nt-general-2025-2029-schedule-11",))
    agreement = "nt-general-2025-2029-schedule-11"
    amendment = "nt-ocpe-determination-1020-2026-amendment"
    assert_that(scope.source_ids == (amendment, agreement))
    assert_that(scope.classification is None)
    assert_that(handoff.decisions[target].default_costing == "excluded")
    sources = {r.source_id: r for r in handoff.portfolio.sources.records}
    assert_that(all(sources[k].applicability == "unresolved" for k in scope.source_ids))
    path = root / "conductor/reviews/workforce-held-public-wage-source-rates.json"
    wages = PublishedWageCandidates.model_validate_json(path.read_bytes())
    technical = {
        row.candidate_id: row
        for row in wages.records
        if row.candidate_id.startswith("nt-schedule-11-t")
    }
    assert_that(
        Counter(row.trigger_on for row in technical.values())
        == dict.fromkeys(
            (
                date(2025, 11, 17),
                date(2026, 8, 10),
                date(2027, 8, 10),
                date(2028, 8, 10),
            ),
            32,
        ),
    )
    assert_that(
        all(
            row.source_id == agreement
            and row.source_sha256 == sources[agreement].sha256
            and "PDF p. 238" in row.citation
            for row in technical.values()
        ),
    )
    first = technical["nt-schedule-11-t1-salary-row-1-2025-11-17"]
    trainee = technical["nt-schedule-11-trainee-87-t2-salary-row-1-2026-08-10"]
    last = technical["nt-schedule-11-t6-salary-row-3-2028-08-10"]
    assert_that(
        first.date_basis == "calendar" and first.amounts_aud == {"year": "62094"},
    )
    assert_that(trainee.date_basis == "first_full_pay_period")
    assert_that(
        trainee.amounts_aud == {"year": "63497"} and "2026-08-13" in trainee.citation,
    )
    assert_that(last.amounts_aud == {"year": "135059"} and "CPI" in last.citation)


def test_each_named_award_has_a_direct_link_in_its_own_screen() -> None:
    """A different profession, sector or related edition cannot fill a missing link."""
    handoff = load_coverage_handoff(Path(__file__).resolve().parents[1])
    portfolio = handoff.portfolio
    sources = {source.source_id: source for source in portfolio.sources.records}
    by_scope = {scope.scope_id: scope for scope in portfolio.inventory.targets}
    linked: set[tuple[GapTarget, str]] = set()
    for link in portfolio.inventory.links:
        for source_id in by_scope[link.scope_id].source_ids:
            source = sources[source_id]
            if source.holding == "held" and source.authority == "primary":
                linked.add((link.broad, source.uri))
    expected = {
        (target, f"https://awards.fairwork.gov.au/{award}.html")
        for target, decision in handoff.decisions.items()
        for award in re.findall(r"\bMA[0-9]{6}\b", decision.scoped_reference or "")
    }
    award_links = 361
    assert_that(len(expected) == award_links)
    assert_that(expected <= linked, expected - linked)


def test_technical_research_and_health_reception_keep_distinct_duties() -> None:
    """Share HEW technical duties and keep health reception separate."""
    handoff = load_coverage_handoff(Path(__file__).resolve().parents[1])
    portfolio = handoff.portfolio
    for jurisdiction in {target.jurisdiction for target in handoff.decisions}:
        for sector in (
            "private",
            "not_for_profit",
            "research_academic",
            "agency_on_hire",
        ):
            technical = GapTarget(jurisdiction, "technical_assistant", sector)
            research = GapTarget(jurisdiction, "research_academic", sector)
            shared = set(portfolio.targets_for(technical)) & set(
                portfolio.targets_for(research),
            )
            assert_that(
                {(item.occupation, item.pay_point) for item in shared}
                == {("Higher Education Technical Employee", "HEW Level 5.1")},
            )
        for sector in ("private", "not_for_profit"):
            admin = GapTarget(jurisdiction, "administrative_managerial", sector)
            (receptionist,) = (
                item
                for item in portfolio.targets_for(admin)
                if item.source_ids == ("ma000027-official-award-source-20261201",)
            )
            assert_that(
                receptionist.occupation
                == "Receptionist performing routine clerical duties",
            )
            assert_that(
                receptionist.classification == "Support Services employee Level 3",
            )
            assert_that(
                receptionist.employer is None and receptionist.pay_point is None,
            )


def test_victorian_schedule_points_are_independent_of_study_roles() -> None:
    """Bind every comparison to the cited agreement without assigning it to a worker."""
    root = Path(__file__).resolve().parents[1]
    portfolio = load_coverage_handoff(root).portfolio
    path = root / "conductor/reviews/workforce-historical-wage-source-rates.json"
    wages = PublishedWageCandidates.model_validate_json(path.read_bytes())
    by_id = {row.candidate_id: row for row in wages.records}
    for family, points in (
        ("medical", {"HM33", "HM41"}),
        ("administrative_managerial", {"HS5", "HS7", "HS8"}),
        ("health_science_pathology", {"RX1", "RX4", "RZ7"}),
    ):
        targets = portfolio.targets_for(GapTarget("VIC", family, "public"))
        comparisons = [item for item in targets if item.scope_id in by_id]
        assert_that({item.pay_point for item in comparisons} == points)
        for item in comparisons:
            wage = by_id[item.scope_id]
            assert_that(item.source_ids == (wage.source_id,))
            assert_that(item.classification == wage.classification)
            assert_that(item.pay_point and item.pay_point in wage.classification)
            assert_that(item.employer is None and item.effective_from is None)
            assert_that(item.effective_to is None)
            assert_that(
                item.employment_type == ("Full-time" if family == "medical" else None),
            )


def test_historical_wages_bind_held_primary_editions() -> None:
    """The packaged reference set preserves source identity, dates and printed units."""
    root = Path(__file__).resolve().parents[1]
    wage_file = root / "conductor/reviews/workforce-historical-wage-source-rates.json"
    candidates = PublishedWageCandidates.model_validate_json(wage_file.read_bytes())
    sources = load_coverage_handoff(root).portfolio.sources
    candidates.check_sources(sources)
    jurisdictions = {
        record.source_id: record.jurisdiction for record in sources.records
    }
    counts = Counter(jurisdictions[row.source_id] for row in candidates.records)
    assert_that(counts == {"NSW": 13, "QLD": 20, "SA": 15, "VIC": 8, "WA": 11})
    rows = {row.candidate_id: row for row in candidates.records}
    for code, weekly in (("hm33", "4797.50"), ("hm41", "6596.65")):
        specialist = rows[f"vic-specialist-{code}-2022-03-01"]
        assert_that(specialist.date_basis == "first_full_pay_period")
        assert_that(specialist.trigger_on == date(2022, 3, 1))
        assert_that(specialist.amounts_aud == {"week": weekly})
    wa_scientist = rows["wa-pacts-p4-2-2023-07-01"]
    assert_that(wa_scientist.date_basis == "calendar")
    assert_that(wa_scientist.trigger_on == date(2023, 7, 1))
    assert_that(wa_scientist.amounts_aud == {"year": "140249"})


def test_shared_scopes_sources_and_lineage_remain_distinct_from_coverage() -> None:
    """Multiple links and source IDs do not multiply targets or acquired bytes."""
    public = GapTarget("QLD", "nursing", "public")
    private = GapTarget("QLD", "nursing", "private")
    other = GapTarget("QLD", "medical", "public")
    decision = ScopeDecision("route", "source", "reason", None, "scope needed")
    shared = FineScope(
        scope_id="example",
        jurisdiction="QLD",
        occupation="nurse",
        source_ids=("successor",),
    )
    earlier = source(source_id="earlier")
    later = source(source_id="successor", supersedes=("earlier",))
    registry = SourceRegistry(records=(earlier, later))
    first = FineScopeInventory(
        targets=(shared,),
        links=(FineScopeLink(scope_id="example", broad=public),),
    )
    second = FineScopeInventory(
        targets=(shared,),
        links=(FineScopeLink(scope_id="example", broad=private),),
    )
    portfolio = review_fine_scope_batches(
        {public: decision, private: decision, other: decision},
        {"first": (first, registry), "second": (second, registry)},
    )
    assert_that(portfolio.review.scope_ids == ("example",))
    assert_that(portfolio.review.link_count == len(first.links) + len(second.links))
    assert_that(portfolio.review.unlinked_broad == (other,))
    assert_that(portfolio.scope_batches["example"] == ("first", "second"))
    assert_that(portfolio.source_batches["earlier"] == ("first", "second"))
    assert_that(portfolio.related_source_chain("example") == ("earlier", "successor"))
    assert_that(portfolio.held_fingerprints == {"a" * 64: ("earlier", "successor")})
    assert_that(portfolio.targets_for(public) == (shared,))
    assert_that(portfolio.targets_for(other) == ())
    assert_that("employer" in portfolio.review.missing_dimensions["example"])
    with pytest.raises(ValueError, match="broad"):
        portfolio.targets_for(GapTarget("VIC", "nursing", "public"))
    with pytest.raises(ValueError, match="scope"):
        portfolio.related_source_chain("missing")


def test_conflicting_cross_batch_identities_are_rejected() -> None:
    """A reused ID cannot silently refer to different evidence or targets."""
    broad = GapTarget("QLD", "nursing", "public")
    decision = ScopeDecision("route", "source", "reason", None, "scope needed")
    record = source()
    target = FineScope(
        scope_id="example",
        jurisdiction="QLD",
        source_ids=(record.source_id,),
    )
    link = FineScopeLink(scope_id="example", broad=broad)
    inventory = FineScopeInventory(targets=(target,), links=(link,))
    registry = SourceRegistry(records=(record,))
    different_target = FineScopeInventory(
        targets=(target.model_copy(update={"occupation": "nurse"}),),
        links=(link,),
    )
    different_source = SourceRegistry(
        records=(source(source_id=record.source_id, title="Different source"),),
    )
    for other in ((different_target, registry), (inventory, different_source)):
        with pytest.raises(ValueError, match="Conflicting"):
            review_fine_scope_batches(
                {broad: decision},
                {"one": (inventory, registry), "two": other},
            )
    with pytest.raises(ValueError, match="batch"):
        review_fine_scope_batches(
            {broad: decision},
            {"one": (inventory, registry), "One": (inventory, registry)},
        )
    missing_ancestor = registry.model_copy(
        update={
            "records": (record.model_copy(update={"supersedes": ("missing",)}),),
        },
    )
    with pytest.raises(ValueError, match="unknown source supersession"):
        review_fine_scope_batches(
            {broad: decision},
            {"one": (inventory, missing_ancestor)},
        )


def test_wa_pathologist_edition_chain() -> None:
    """Trace the order, registered text, variation and successor independently."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    sources = {record.source_id: record for record in portfolio.sources.records}
    pathologist = next(
        scope
        for scope in portfolio.targets_for(GapTarget("WA", "medical", "public"))
        if scope.scope_id == "wa-study-pathologist-arrangement-a-2022"
    )
    alternate = next(
        scope
        for scope in portfolio.targets_for(GapTarget("WA", "medical", "public"))
        if scope.scope_id == "wa-pathologist-arrangement-b-2022"
    )
    assert_that(alternate.classification == "Consultant under Arrangement B")
    assert_that(alternate.occupation == pathologist.occupation == "Pathologist")
    assert_that(alternate.employment_type == pathologist.employment_type == "full-time")
    assert_that(alternate.employer is None and alternate.pay_point is None)
    assert_that(alternate.source_ids == pathologist.source_ids)
    assert_that(alternate.effective_from == pathologist.effective_from)
    assert_that(alternate.effective_to == pathologist.effective_to == date(2023, 7, 1))
    registered, original, varied = (
        sources[source] for source in pathologist.source_ids
    )
    assert_that(pathologist.employer is None and pathologist.pay_point is None)
    assert_that(
        pathologist.effective_from == registered.approved_on == date(2022, 9, 2),
    )
    assert_that(
        original.approved_on == registered.approved_on == original.effective_from,
    )
    assert_that(original.nominal_expiry == date(2024, 9, 2))
    assert_that(original.applicability == "unresolved")
    assert_that(varied.supersedes == (original.source_id,))
    assert_that(
        original.supersedes == ("wa-health-ama-medical-practitioners-agreement-2016",),
    )
    assert_that(varied.approved_on == date(2024, 3, 28))
    assert_that(registered.applicability == varied.applicability == "unresolved")
    assert_that(
        set(portfolio.related_source_chain(pathologist.scope_id))
        == {
            registered.source_id,
            original.source_id,
            varied.source_id,
            "wa-health-ama-medical-practitioners-agreement-2016",
        },
    )
    assert_that(
        sources["wa-health-ama-medical-practitioners-agreement-2024"].supersedes
        == (varied.source_id,),
    )


def test_current_batches_reconcile_with_original_decisions() -> None:
    """Exercise the actual reviewed inventories and their source dependencies."""
    root = Path(__file__).resolve().parents[1]
    handoff = load_coverage_handoff(root)
    decisions = handoff.decisions
    portfolio = handoff.portfolio
    assert_that(handoff.summary.total.targets == SCREENED_TARGETS)
    assert_that(handoff.summary.total.with_reference == SCOPED_REFERENCES)
    assert_that(handoff.payload()["status"] == "candidate")
    assert_that(
        (
            len(portfolio.inventory.targets),
            len(portfolio.inventory.links),
            len({link.broad for link in portfolio.inventory.links}),
            len(portfolio.sources.records),
            len(portfolio.held_fingerprints),
        )
        == _BASELINE_COUNTS,
    )
    assert_that(
        all(decision.default_costing == "excluded" for decision in decisions.values()),
    )
    assert_that(
        all(
            decision.scoped_reference is not None
            for target, decision in decisions.items()
            if target.sector == "public"
        ),
    )
    assert_that(not portfolio.review.unlinked_broad)
    tas_allied = GapTarget("TAS", "allied_health", "public")
    tas_research = GapTarget("TAS", "allied_health", "research_academic")
    assert_that(
        "tas-doh-occupational-therapy-education-lead-ahp4"
        in {scope.scope_id for scope in portfolio.targets_for(tas_allied)}
        & {scope.scope_id for scope in portfolio.targets_for(tas_research)},
    )
    sources = {record.source_id: record for record in portfolio.sources.records}
    nt_medical = sources["nt-medical-2026"]
    assert_that(
        portfolio.related_source_chain("nt-health-aeromedical-retrieval-consultant")
        == ("nt-health-medical-retrieval-360658", nt_medical.source_id),
    )
    assert_that(nt_medical.approved_on == date(2026, 10, 13))
    assert_that(nt_medical.effective_from == date(2026, 10, 20))
    assert_that(nt_medical.applicability == "unresolved")
    national_awards = [
        sources[source_id]
        for source_id, batches in portfolio.source_batches.items()
        if "national-award-scopes" in batches
    ]
    award_count = 8
    assert_that(len(national_awards) == award_count)
    assert_that(
        all(
            award.holding == "held"
            and award.authority == "primary"
            and award.applicability == "unresolved"
            for award in national_awards
        ),
    )
    first, previous, historical, successor = (
        sources[f"wa-pacts-{year}-agreement"] for year in (2018, 2020, 2022, 2024)
    )
    assert_that(
        (first.effective_from, first.nominal_expiry, first.effective_to)
        == (date(2018, 9, 18), date(2020, 6, 30), date(2020, 12, 30)),
    )
    assert_that(first.holding == "held" and first.applicability == "unresolved")
    assert_that(first.effective_to == previous.effective_from)
    assert_that(
        previous.effective_to == historical.effective_from == date(2022, 12, 16),
    )
    assert_that(
        historical.effective_to == successor.effective_from == date(2025, 3, 19),
    )
    assert_that(
        portfolio.related_source_chain("wa-pacts-2022-workbook-medical-scientist")
        == (first.source_id, previous.source_id, historical.source_id),
    )
    assert_that(
        portfolio.related_source_chain("wa-pacts-medical-scientist")
        == (
            first.source_id,
            previous.source_id,
            historical.source_id,
            successor.source_id,
        ),
    )
    nt_research_nurse = portfolio.targets_for(
        GapTarget("NT", "nursing_midwifery", "research_academic"),
    )
    assert_that(len(nt_research_nurse) == 1)
    assert_that(
        nt_research_nurse
        == portfolio.targets_for(GapTarget("NT", "research_academic", "public")),
    )
    assert_that(all(portfolio.review.missing_dimensions.values()))
    assert_that(
        "employer"
        in portfolio.review.missing_dimensions["victorian-study-laboratory-technician"],
    )
    assert_that(
        "classification"
        in portfolio.review.missing_dimensions["victorian-study-bioinformatics"],
    )


def test_held_act_and_nsw_pay_tables_extend_conditional_public_scopes() -> None:
    """Share held editions across named classes and preserve unresolved appointments."""
    root = Path(__file__).resolve().parents[1]
    handoff = load_coverage_handoff(root)
    portfolio = handoff.portfolio
    public_cells = {
        target
        for target in handoff.decisions
        if target.jurisdiction in {"ACT", "NSW"} and target.sector == "public"
    }
    assert_that(public_cells <= {link.broad for link in portfolio.inventory.links})
    levels = portfolio.targets_for(GapTarget("ACT", "allied_health", "public"))
    assert_that({target.pay_point for target in levels} == {"1.1", "2.1"})
    assert_that(
        {target.source_ids for target in levels}
        == {("act-health-professional-2023-2026",)},
    )
    (ambulance,) = portfolio.targets_for(
        GapTarget("ACT", "ambulance_paramedic", "public"),
    )
    assert_that(ambulance.work_pattern == "44-hour shift pattern")
    (aboriginal,) = portfolio.targets_for(
        GapTarget("NSW", "aboriginal_torres_strait_islander_health", "public"),
    )
    assert_that(
        set(aboriginal.source_ids)
        == {
            "nsw-health-aboriginal-health-workers-award-2025",
            "nsw-health-professional-salaries-award-2025",
        },
    )
    sources = {record.source_id: record for record in portfolio.sources.records}
    for target in (*levels, ambulance, aboriginal):
        assert_that(target.employer is None and target.effective_from is None)
        assert_that(
            all(
                sources[source_id].holding == "held"
                and sources[source_id].authority == "primary"
                and sources[source_id].applicability == "unresolved"
                for source_id in target.source_ids
            ),
        )


def test_nsw_historical_awards_keep_pay_points_and_operative_dates_separate() -> None:
    """The historical candidates retain editions and missing worker scope."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    administration = (
        "nsw-health-admin-award-2021",
        "nsw-health-admin-award-2022",
        "nsw-admin-2022-archive",
    )
    specialist = (
        "nsw-staff-specialists-award-2022",
        "nsw-ib2022-037-tesl-funding",
        "nsw-pd2019-043-tesl-policy",
        "nsw-ib2022-033-specialist-salaries",
        "nsw-specialist-determination-2015",
        "nsw-staff-specialists-2022-archive",
    )
    expectations = {
        "administrative_managerial": {
            ("Level 1", "1st Year", administration),
            ("Level 4", "2nd Year", administration),
        },
        "medical": {
            ("Staff Specialist", "1", specialist),
            ("Staff Specialist", "5", specialist),
            ("Senior Staff Specialist", "Senior", specialist),
        },
    }
    current_ids = {
        "administrative_managerial": "nsw-public-administration-officer-level1",
        "medical": "nsw-public-staff-specialist1",
    }
    for family, expected in expectations.items():
        references = portfolio.targets_for(GapTarget("NSW", family, "public"))
        historical = [
            scope for scope in references if scope.scope_id.startswith("nsw-2022-")
        ]
        assert_that(
            {
                (scope.classification, scope.pay_point, scope.source_ids)
                for scope in historical
            }
            == expected,
        )
        current = next(
            scope for scope in references if scope.scope_id == current_ids[family]
        )
        assert_that(
            {scope.instrument_family for scope in historical}
            == {current.instrument_family},
        )
        assert_that(
            all(
                scope.employer is None and scope.effective_from is None
                for scope in historical
            ),
        )
    sources = {record.source_id: record for record in portfolio.sources.records}
    earlier, newer, archived = (sources[key] for key in administration)
    assert_that(newer.sha256 != archived.sha256)
    assert_that(newer.supersedes == (earlier.source_id,))
    assert_that(earlier.nominal_expiry == newer.effective_from == date(2022, 7, 1))
    for record in (newer, sources[specialist[0]]):
        assert_that(record.effective_from == date(2022, 7, 1))
        assert_that(record.holding == "held" and record.applicability == "unresolved")
    for source_id in specialist[1:-1]:
        record = sources[source_id]
        assert_that(record.holding == "held" and record.authority == "primary")
        assert_that(record.applicability == "unresolved")


def test_nsw_lab_series_preserve_groups_and_periods() -> None:
    """Separate the five annual scales, hourly analysts and two weekly scales."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    targets = portfolio.targets_for(
        GapTarget("NSW", "health_science_pathology", "public"),
    )
    lab = [t for t in targets if t.scope_id.startswith("nsw-lab-series-")]
    expected = {
        ("Transferred staff Grade 1", "Years 1 to 6 per annum"),
        ("Transferred staff Grade 2", "Years 1 to 4 per annum"),
        ("Transferred staff Grade 3", "Years 1 to 3 per annum"),
        ("Transferred staff Grade 4", "Years 1 to 3 per annum"),
        ("Transferred staff Grade 5", "Years 1 to 2 per annum"),
        ("Part-Time Graduate Analyst", "Per hour"),
        ("Hospital Scientist (Scientific Officer)", "Years 1 to 8 per week"),
        (
            "Principal Hospital Scientist (Principal Scientific Officer)",
            "Years 1 to 10 per week",
        ),
        (
            "Senior or Chief Hospital Scientist (Senior Scientific Officer)",
            "Years 1 to 8 per week",
        ),
    }
    assert_that(len(lab) == len(expected))
    assert_that({(t.classification, t.pay_point) for t in lab} == expected)
    sources = {r.source_id: r for r in portfolio.sources.records}
    for target in lab:
        assert_that(target.source_ids == _NSW_LAB_AWARDS)
        assert_that(target.effective_from is None and target.employer is None)
        if target.classification == "Part-Time Graduate Analyst":
            assert_that(target.employment_type == "part_time")
    for k in _NSW_LAB_AWARDS[:4]:
        assert_that(sources[k].authority == "unverified")
    for k in _NSW_LAB_AWARDS[4:]:
        assert_that(sources[k].authority == "primary")
    for k in _NSW_LAB_AWARDS:
        assert_that(sources[k].applicability == "unresolved")
        assert_that(sources[k].effective_from is None)


def test_nsw_science_pay_points_keep_their_distinct_instruments() -> None:
    """Preserve pay points, staff transfer restrictions and unresolved eligibility."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    gazette = "nsw-industrial-gazette-2022-11-04"
    technical = (gazette, "nsw-technical-2022-archive")
    transferred = (gazette, "nsw-professional-salaries-2022-archive")
    scientist = (*transferred, "nsw-hospital-scientists-2022-archive")
    expected = {
        "technical_assistant": {
            ("Technical Officer Grade 1", "1st Year", technical),
            ("Senior Technical Officer", "3rd Year", technical),
        },
        "health_science_pathology": {
            ("Hospital Scientist (Scientific Officer)", "1st Year", scientist),
            (
                "Senior or Chief Hospital Scientist (Senior Scientific Officer)",
                "8th Year",
                scientist,
            ),
            ("Transferred staff Grade 1", "1st Year", transferred),
            ("Transferred staff Grade 3", "3rd Year", transferred),
        },
    }
    for family, points in expected.items():
        targets = portfolio.targets_for(GapTarget("NSW", family, "public"))
        historical = [t for t in targets if t.scope_id.startswith("nsw-2022-")]
        assert_that(
            {(t.classification, t.pay_point, t.source_ids) for t in historical}
            == points,
        )
        for target in historical:
            assert_that(target.employer is None and target.effective_from is None)
            if target.source_ids == transferred:
                assert_that(
                    "Division of Analytical Laboratories" in str(target.occupation),
                )


def test_queensland_workbook_reference_scopes_keep_streams_and_editions() -> None:
    """Separate distinct rates and pay points before appointment review."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    expected = {
        "administrative_managerial": {("Administrative Stream L3", "4")},
        "technical_assistant": {
            ("Technical Stream L1", "1"),
            ("Technical Stream L3", "4"),
            ("Professional Stream L1", "1"),
            ("Professional Stream L2", "6"),
            ("HP2", "1"),
            ("HP3", "8"),
        },
        "health_science_pathology": {
            ("Professional Stream Level 2", "1"),
            ("Professional Stream Level 6", "4"),
            ("HP2", "1"),
            ("HP3", "8"),
        },
        "medical": {("L18", "C2-1"), ("L27", "MO2-3"), ("L29", "MO4-1")},
    }
    for family, pay_points in expected.items():
        historical = [
            scope
            for scope in portfolio.targets_for(GapTarget("QLD", family, "public"))
            if scope.scope_id.startswith("qld-2022-")
        ]
        assert_that(
            {(scope.classification, scope.pay_point) for scope in historical}
            == pay_points,
        )
        assert_that(
            all(
                scope.employer is None and scope.effective_from is None
                for scope in historical
            ),
        )
    sources = {record.source_id: record for record in portfolio.sources.records}
    for family in ("general-employees", "medical-officers"):
        earlier = sources[f"qld-{family}-award-20220901"]
        later = sources[f"qld-{family}-award-20230301"]
        assert_that(earlier.effective_from == date(2022, 9, 1))
        assert_that(later.effective_from == date(2023, 3, 1))
        assert_that(later.supersedes == (earlier.source_id,))
        assert_that(earlier.applicability == later.applicability == "unresolved")
    amendment = sources["qld-health-hpdo-agreement-4-amended-20230801"]
    reprint = sources["qld-health-hpdo-agreement-4-2022"]
    assert_that(reprint.effective_from == date(2024, 9, 23))
    assert_that(reprint.supersedes == (amendment.source_id,))
    assert_that(amendment.effective_from == date(2023, 5, 26))
    previous = sources["qld-health-hpdo-agreement-3-2019"]
    assert_that(previous.nominal_expiry == date(2022, 10, 16))
    assert_that(previous.effective_to == amendment.effective_from)
    assert_that(amendment.supersedes == (previous.source_id,))
    assert_that(previous.applicability == "unresolved")
    assert_that(reprint.sha256 != amendment.sha256 and reprint.uri != amendment.uri)


def test_qld_c42_history_keeps_capture_separate_from_operation() -> None:
    """Follow the policy editions without choosing a facility or pay date."""
    root = Path(__file__).resolve().parents[1]
    records = load_coverage_handoff(root).portfolio.sources.records
    sources = {r.source_id: r for r in records}
    previous: tuple[str, ...] = ()
    for issue in ("2018-10", "2020-06", "2022-06", "2024-10"):
        record = sources[f"qld-health-c42-{issue}"]
        assert_that(record.supersedes == previous)
        assert_that(record.authority == "primary" and record.holding == "held")
        assert_that(record.applicability == "unresolved")
        assert_that(record.effective_from is None and record.effective_to is None)
        previous = (record.source_id,)
    june = sources["qld-health-c42-2022-06"]
    assert_that(june.published_on is None and "/20230605101219id_/" in june.uri)
    assert_that(
        sources["qld-health-c42-2024-10"].published_on == date(2024, 10, 11),
    )


def test_qld_medical_grade_source_chains() -> None:
    """Trace each staff specialist grade independently of the C2 stream."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    records = {r.source_id: r for r in portfolio.sources.records}
    prior = records["qld-medical-officers-award-20210901"]
    assert_that(prior.effective_from == date(2021, 9, 1))
    assert_that(
        prior.sha256
        == "0f5983116322e7b7c10e6383e738d9aa9474e728c0c5c2c482ac31f5b91cb4f2",
    )
    award = records["qld-medical-officers-award-20220901"]
    assert_that(award.supersedes == (prior.source_id,))
    chain = {
        prior.source_id,
        award.source_id,
        "qld-medical-officers-award-20230301",
        "qld-medical-officers-agreement-5-reprint-2020",
        "qld-medical-officers-agreement-6-2022",
    }
    assert_that(all(records[key].applicability == "unresolved" for key in chain))
    scopes = {
        t.scope_id: t
        for t in portfolio.targets_for(GapTarget("QLD", "medical", "public"))
    }
    points = (
        "MO1-1",
        "MO1-2",
        "MO1-3",
        "MO1-4",
        "MO1-5",
        "MO1-6",
        "MO1-7",
        "MO2-1",
        "MO2-2",
        "MO2-3",
        "MO3-1",
        "MO4-1",
    )
    existing = {
        "MO1-1": "qld-public-medical-officer-l18-mo1-1",
        "MO2-3": "qld-2022-medical-l27-mo2-3",
        "MO4-1": "qld-2022-medical-l29-mo4-1",
    }
    for level, point in enumerate(points, start=18):
        identity = existing.get(
            point,
            f"qld-staff-specialist-2022-l{level}-{point.lower()}",
        )
        scope = scopes[identity]
        assert_that((scope.classification, scope.pay_point) == (f"L{level}", point))
        assert_that(set(portfolio.related_source_chain(identity)) == chain)
        assert_that(scope.employer is None)
        if point not in existing:
            assert_that(scope.occupation == "Staff Specialist")
            assert_that(scope.employment_type == "full-time")
            assert_that(scope.effective_from == date(2022, 7, 1))
            assert_that(scope.effective_to == date(2023, 7, 1))
    assert_that(scopes["qld-2022-medical-l18-c2-1"].pay_point == "C2-1")


def test_qld_nursing_agreement_is_a_conditional_source_link() -> None:
    """A held agreement does not establish an individual nurse's applicability."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    scope = next(
        item
        for item in portfolio.inventory.targets
        if item.scope_id == "qld-public-registered-nurse-grade5"
    )
    agreement_id = "qld-nurses-eb12-certified-2025"
    agreement = next(
        item for item in portfolio.sources.records if item.source_id == agreement_id
    )
    assert_that(agreement_id in scope.source_ids and scope.employer is None)
    assert_that(agreement.holding == "held" and agreement.authority == "primary")
    assert_that(agreement.applicability == "unresolved")
    assert_that(agreement.approved_on == agreement.effective_from == date(2025, 10, 29))


def test_cpi_series_and_employer_guide_are_not_accepted_employment_sources() -> None:
    """Holding the guide and the quarterly data does not prove worker scope."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    sources = {item.source_id: item for item in portfolio.sources.records}
    guide = sources["qld-nurses-eb12-cua-faq-2025"]
    series = sources["abs-brisbane-quarterly-cpi-2026-03"]
    assert_that(guide.kind == "employer explanatory guide")
    assert_that(series.kind == "official statistical series")
    assert_that(guide.sha256 != series.sha256)
    assert_that(all(item.holding == "held" for item in (guide, series)))
    assert_that(all(item.applicability == "unresolved" for item in (guide, series)))


def test_sa_medical_scientist_references_keep_agreement_and_awards() -> None:
    """Retain each dated minimum without assigning the worker an award grade."""
    portfolio = load_coverage_handoff(Path(__file__).resolve().parents[1]).portfolio
    (scope,) = (
        item
        for item in portfolio.targets_for(
            GapTarget("SA", "health_science_pathology", "public"),
        )
        if item.scope_id == "sa-public-medical-scientist-mes1"
    )
    assert_that(scope.classification == "MeS1" and scope.employer is None)
    assert_that(
        scope.source_ids
        == (
            "sa-public-salaried-agreement-2021",
            "sa-medical-scientists-june-2020",
            "sa-medical-scientists-nov-2020",
            "sa-medical-scientists-may-2021",
            "sa-medical-scientists-swc-2021",
            "sa-medical-scientists-swc-2022",
            "sa-medical-scientists-swc-2023",
            "sa-medical-scientists-swc-2024",
            "sa-medical-scientists-july-2025",
            "sa-medical-scientists-nov-2025",
        ),
    )


def test_sa_casual_consultant_keeps_salary_schemes_separate() -> None:
    """Preserve the two rule-specific salary references and their source scope."""
    handoff = load_coverage_handoff(Path(__file__).resolve().parents[1])
    portfolio = handoff.portfolio
    scopes = [
        scope
        for scope in portfolio.targets_for(GapTarget("SA", "medical", "public"))
        if scope.classification == "Casual Consultant"
    ]
    assert_that(
        {scope.scope_id for scope in scopes}
        == {
            "sa-public-casual-consultant-schedule1-step2",
            "sa-public-casual-consultant-schedule2-step2",
        },
    )
    agreement = "sa-health-salaried-medical-officers-agreement-2022"
    original = "sa-medical-officers-award-may-2022"
    award = "sa-medical-officers-award-2026-consolidation"
    assert_that(
        all(
            scope.pay_point == "Step 2 hourly rate reference under clause 7.3"
            and scope.source_ids == (agreement, original, *_SA_MEDICAL_REVISIONS, award)
            and scope.employer is None
            and scope.employment_type == "casual"
            for scope in scopes
        ),
    )
    sources = {record.source_id: record for record in portfolio.sources.records}
    assert_that(sources[agreement].effective_from == date(2022, 2, 2))
    assert_that(sources[agreement].nominal_expiry == date(2025, 2, 2))
    assert_that(sources[original].applicability == "unresolved")
    for source_id, year in zip(_SA_MEDICAL_REVISIONS, range(2022, 2026), strict=True):
        assert_that(f"1 July {year}" in sources[source_id].edition)
        assert_that(sources[source_id].applicability == "unresolved")
    assert_that(sources[award].applicability == "unresolved")


def assert_archived_counterparts_preserved(
    historical: list[dict[str, JsonValue]],
    root: Path,
) -> None:
    """Keep both dated archive copies and prior counterpart records in the report."""
    register = TypeAdapter(dict[str, JsonValue]).validate_json(
        (
            root / "conductor/reviews/source-candidate-register-20261106.json"
        ).read_bytes(),
    )
    rows = TypeAdapter(list[dict[str, JsonValue]])
    registered = {
        str(row["candidate_id"]): row
        for row in rows.validate_python(register["records"])
    }
    for candidate_id in (
        "HIST-001",
        "HIST-002",
        "HIST-003",
        "HIST-004",
        "HIST-005",
        "HIST-006",
        "HIST-014",
        "HIST-016",
    ):
        result = next(row for row in historical if row["candidate_id"] == candidate_id)
        assert_that(
            result["archived_counterparts"]
            == registered[candidate_id]["archived_counterparts"],
        )
        assert_that(
            result["official_counterpart"]
            == registered[candidate_id]["official_counterpart"],
        )
        assert_that(result["holding_status"] == "referenced_only_not_held")
        assert_that(result["applicability_status"] == "unresolved")

    related_ids = {"HIST-044", "HIST-045", "HIST-046", "HIST-047", "HIST-061"}
    for candidate_id in related_ids:
        result = next(row for row in historical if row["candidate_id"] == candidate_id)
        assert_that(
            result["related_archived_editions"]
            == registered[candidate_id]["related_archived_editions"],
        )
        assert_that(result["holding_status"] == "referenced_only_not_held")
        assert_that(result["applicability_status"] == "unresolved")


def assert_linked_editions(
    reference: dict[str, JsonValue],
    source_ids: tuple[str, ...],
    source_by_id: dict[str, dict[str, JsonValue]],
) -> None:
    """Match each archive to exactly one held edition, including historical series."""
    rows = TypeAdapter(list[dict[str, JsonValue]])
    assert_that(reference["holding_status"] == "referenced_only_not_held")
    assert_that(reference["applicability_status"] == "unresolved")
    links = rows.validate_python(reference["related_held_sources"])
    archives = rows.validate_python(reference.get("archived_counterparts", []))
    if reference["candidate_id"] == "HIST-001":
        official_copy = TypeAdapter(dict[str, JsonValue]).validate_python(
            reference["official_counterpart"],
        )
        assert_that(
            official_copy["sha256"] == source_by_id[source_ids[-1]]["sha256"],
        )
    archived_ids = [
        link["sha256"]
        for link in links
        if link["relation"] == "historical_filename_archive"
    ]
    if archived_ids:
        assert_that(archived_ids == [a["sha256"] for a in archives])
    for link, source_id in zip(links, source_ids, strict=True):
        held = source_by_id[source_id]
        assert_that(link["source_id"] == source_id)
        assert_that(link["sha256"] == held["sha256"] and held["holding"] == "held")
        assert_that(link["handoff_status"] == "matched")
        assert_that(link["historical_copy_byte_identity"] == "unknown")
        assert_that(held["applicability"] == "unresolved")
        if link["relation"] == "historical_filename_archive":
            (archive,) = (a for a in archives if a["sha256"] == held["sha256"])
            assert_that(archive["sha256"] == held["sha256"])
            assert_that(archive["archive_uri"] == held["uri"])
            assert_that(archive["retrieved_at"] == held["retrieved_at"])
            if source_id.startswith("nsw-"):
                assert_that(held["authority"] == "unverified")
                assert_that(held["effective_from"] is None)
        elif "official_counterpart" in reference:
            official = TypeAdapter(dict[str, JsonValue]).validate_python(
                reference["official_counterpart"],
            )
            assert_that(official["sha256"] == held["sha256"])
            assert_that(reference["official_identifier_source"] == held["uri"])


def assert_held_historical_links(
    historical: list[dict[str, JsonValue]],
    sources: list[dict[str, JsonValue]],
) -> None:
    """Match held counterparts without accepting the original copy or scope."""
    rows = TypeAdapter(list[dict[str, JsonValue]])
    linked_ids = {
        "HIST-001": _NSW_LAB_AWARDS[:3],
        "HIST-002": (
            "nsw-health-professional-award-2025",
            "nsw-health-professionals-2021-archive",
        ),
        "HIST-003": ("nsw-admin-2022-archive",),
        "HIST-004": ("nsw-employees-2022-archive",),
        "HIST-005": ("nsw-technical-2022-archive",),
        "HIST-006": ("nsw-hospital-scientists-2022-archive",),
        "HIST-007": ("nsw-ib2022-033-specialist-salaries",),
        "HIST-008": ("nsw-ib2022-037-tesl-funding",),
        "HIST-013": ("nsw-pd2019-043-tesl-policy",),
        "HIST-014": ("nsw-medical-officers-2021-archive",),
        "HIST-015": ("nsw-specialist-determination-2015",),
        "HIST-016": ("nsw-staff-specialists-2022-archive",),
        "HIST-018": ("qld-health-eb11-administrative-2022",),
        "HIST-019": ("qld-hpdo-award-reprint-20220901",),
        "HIST-020": ("qld-general-employees-award-20220901",),
        "HIST-022": ("qld-medical-officers-award-20220901",),
        "HIST-033": ("sa-health-salaried-medical-officers-agreement-2022",),
        "HIST-034": (
            "sa-medical-scientists-june-2020",
            "sa-medical-scientists-nov-2020",
            "sa-medical-scientists-may-2021",
        ),
        "HIST-035": (
            "sa-medical-officers-award-may-2022",
            *_SA_MEDICAL_REVISIONS,
            "sa-medical-officers-award-2026-consolidation",
        ),
        "HIST-036": (
            "sa-salaried-interim-award-2020-archive",
            "sa-salaried-interim-award-2022-catalogue",
            "sa-salaried-interim-award-2023-catalogue",
        ),
        "HIST-038": (
            "sa-medical-scientists-swc-2021",
            "sa-medical-scientists-swc-2022",
            "sa-medical-scientists-swc-2023",
            "sa-medical-scientists-swc-2024",
            "sa-medical-scientists-july-2025",
            "sa-medical-scientists-nov-2025",
        ),
        "HIST-050": ("vic-medical-specialists-agreement-2022-2026",),
        "HIST-062": ("vic-medical-scientists-agreement-2021-2025",),
        "HIST-063": (
            "wa-health-ama-medical-practitioners-agreement-2022-registration",
            "wa-health-ama-medical-practitioners-agreement-2022-registered",
            "wa-health-ama-medical-practitioners-agreement-2022-varied-2024",
        ),
        "HIST-067": (
            "wa-pacts-2018-agreement",
            "wa-pacts-2020-agreement",
            "wa-pacts-2022-agreement",
            "wa-pacts-2024-agreement",
        ),
        "HIST-069": ("wa-health-ama-medical-practitioners-agreement-2016",),
    }
    source_by_id = {str(row["source_id"]): row for row in sources}
    references = {str(row["candidate_id"]): row for row in historical}
    for candidate_id, source_ids in linked_ids.items():
        reference = references[candidate_id]
        assert_linked_editions(reference, source_ids, source_by_id)
    for source_id, trigger in zip(
        linked_ids["HIST-036"],
        ("1 July 2019", "1 July 2021", "1 July 2022"),
        strict=True,
    ):
        assert_that(trigger in str(source_by_id[source_id]["edition"]))
    sa = references["HIST-036"]
    assert_that("427P-Award-June-2020.pdf" in str(sa["historical_map_line"]))
    june, november, may = (source_by_id[k] for k in linked_ids["HIST-034"])
    assert_that(str(june["uri"]).endswith("/279P-Award-June-2020.pdf"))
    assert_that("1 July 2019" in str(june["edition"]))
    assert_that("1 July 2019" in str(november["edition"]))
    assert_that("1 July 2020" in str(may["edition"]))
    assert_that(june["sha256"] != november["sha256"])
    scientists = references["HIST-038"]
    assert_that("SWC-2021.pdf" in str(scientists["historical_map_line"]))
    for source_id, year in zip(
        linked_ids["HIST-038"],
        (2021, 2022, 2023, 2024, 2025, 2025),
        strict=True,
    ):
        assert_that(f"1 July {year}" in str(source_by_id[source_id]["edition"]))
    disputed = references["HIST-062"]
    assert_that(disputed["historical_jurisdiction_heading"] == "WA")
    assert_that(disputed["verified_official_identifier_title"] is None)
    assert_that(
        rows.validate_python(disputed["related_held_sources"])[0]["relation"]
        == "possible_counterpart_different_jurisdiction",
    )
    for candidate_id, relations in (
        (
            "HIST-063",
            [
                "registration_order",
                "registered_agreement_counterpart",
                "later_variation",
            ],
        ),
        (
            "HIST-067",
            [
                "predecessor",
                "predecessor",
                "registered_agreement_counterpart",
                "successor",
            ],
        ),
    ):
        links = rows.validate_python(references[candidate_id]["related_held_sources"])
        assert_that([link["relation"] for link in links] == relations)
    general = references["HIST-020"]
    assert_that("Certified Agreement" in str(general["historical_map_line"]))
    assert_that("Award" in str(general["verified_official_identifier_title"]))
    issues = TypeAdapter(list[str]).validate_python(general["issues"])
    assert_that(any("differs" in issue for issue in issues))


def test_source_follow_up_preserves_scope_and_historical_identity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The installed report connects original source records to review actions."""
    root = Path(__file__).resolve().parents[1]
    output = tmp_path / "follow-up.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "source_coverage_handoff",
            "--root",
            str(root),
            "--follow-up",
            "--output",
            str(output),
        ],
    )
    main()
    document = TypeAdapter(dict[str, JsonValue]).validate_json(output.read_bytes())
    rows = TypeAdapter(list[dict[str, JsonValue]])
    broad = rows.validate_python(document["broad_scopes"])
    fine = rows.validate_python(document["fine_scopes"])
    sources = rows.validate_python(document["source_editions"])
    historical = rows.validate_python(document["historical_instruments"])
    workbook = rows.validate_python(document["workbook_references"])
    assert_that(
        (len(broad), len(fine), len(sources), len(historical), len(workbook))
        == (SCREENED_TARGETS, _FINE_SCOPE_COUNT, _SOURCE_RECORD_COUNT, 69, 25),
    )
    assert_that(
        len({str(item["source_id"]) for item in sources}) == len(sources),
    )
    contracted = [item for item in broad if item["sector"] == "contracted_service"]
    contracted_cells = 96
    assert_that(len(contracted) == contracted_cells)
    assert_that(
        all(
            item["scoped_reference"] is not None
            and item["owner_role"] == "service_cost_reviewer"
            and item["default_costing"] == "excluded"
            for item in contracted
        ),
    )
    bioinformatics = next(
        row for row in fine if row["scope_id"] == "victorian-study-bioinformatics"
    )
    assert_that(bioinformatics["priority"] == "historical")
    assert_that(bioinformatics["owner_role"] == "study_evidence_custodian")
    study_scopes = [row for row in fine if row["priority"] == "historical"]
    for row in (*study_scopes, *workbook):
        action = str(row["next_action"])
        assert_that("study's original source" in action)
        assert_that("appointment" not in action)
    dependencies = TypeAdapter(list[str]).validate_python(bioinformatics["depends_on"])
    assert_that("mcri-athena-swan-2023" in dependencies)
    missing = TypeAdapter(list[str]).validate_python(
        bioinformatics["missing_dimensions"],
    )
    assert_that("classification" in missing and "effective_from" in missing)
    excluded = [row for row in sources if row["holding"] == "referenced_only"]
    assert_that(all(row["next_action"] for row in excluded))
    verified = [row for row in sources if row["applicability"] == "verified"]
    directly_verified = 4
    assert_that(len(verified) == directly_verified)
    assert_that(all(row["next_action"] is None for row in verified))
    assert_that(any(row["cell"] == "Labour - Prices!D18" for row in workbook))
    assert_archived_counterparts_preserved(historical, root)
    assert_held_historical_links(historical, sources)
    historical_wa = next(row for row in historical if row["candidate_id"] == "HIST-069")
    assert_that(
        historical_wa["historical_map_line"]
        == "-   `wah020.pdf`: Unidentified document."
        and historical_wa["holding_status"] == "referenced_only_not_held"
        and historical_wa["applicability_status"] == "unresolved",
    )
    assert_that(
        historical_wa["official_identifier_source"]
        == "https://www.wairc.wa.gov.au/resources/agreements?id=WAH020",
    )
    official_wa = next(
        row
        for row in sources
        if row["source_id"] == "wa-health-ama-medical-practitioners-agreement-2016"
    )
    assert_that(official_wa["holding"] == "held")
    assert_that(official_wa["applicability"] == "unresolved")
    retained_patterns = {"HIST-017", "HIST-018", "HIST-052"}
    pattern_rows = [
        row for row in historical if str(row["candidate_id"]) in retained_patterns
    ]
    assert_that({str(row["candidate_id"]) for row in pattern_rows} == retained_patterns)
    assert_that(
        all(
            row["holding_status"] == "referenced_only_not_held"
            and row["applicability_status"] == "unresolved"
            for row in pattern_rows
        ),
    )


def test_historical_links_require_matching_held_source(
    tmp_path: Path,
) -> None:
    """A stale fingerprint cannot claim a matching held source."""
    root = Path(__file__).resolve().parents[1]
    relative = Path("conductor/reviews/source-candidate-register-20261106.json")
    data = (root / relative).read_text(encoding="utf-8")
    original = "9f3297aba197f31e6143bcfce32ed56e66f6785bceb3dd850e34af28b0012b62"
    assert_that(original in data)
    copy = tmp_path / relative
    copy.parent.mkdir(parents=True)
    copy.write_text(data.replace(original, "0" * 64, 1), encoding="utf-8")
    with pytest.raises(ValueError, match="matching held source"):
        build_source_follow_up(load_coverage_handoff(root), tmp_path)


def test_source_follow_up_separates_employee_and_buyer_evidence() -> None:
    """Keep shared award references distinct from agency and service charges."""
    root = Path(__file__).resolve().parents[1]
    result = build_source_follow_up(load_coverage_handoff(root), root)
    records = TypeAdapter(list[dict[str, JsonValue]])
    broad = records.validate_json(json.dumps(result["broad_scopes"]))
    fine = records.validate_json(json.dumps(result["fine_scopes"]))
    questions = TypeAdapter(dict[str, str])
    sectors = {
        "agency_on_hire": {"employee_entitlement", "agency_charge", "tax_and_on_costs"},
        "contracted_service": {
            "provider_terms",
            "employment_status",
            "tax_and_on_costs",
        },
    }
    counts: Counter[str] = Counter()
    for item in broad:
        sector = str(item["sector"])
        if sector not in sectors:
            assert_that("open_cost_questions" not in item)
            continue
        counts[sector] += 1
        gaps = questions.validate_python(item["open_cost_questions"])
        assert_that(set(gaps) == sectors[sector])
        assert_that("GST" in gaps["tax_and_on_costs"])
        assert_that("on-costs" in gaps["tax_and_on_costs"])
        assert_that(item["default_costing"] == "excluded")
    assert_that(counts == {"agency_on_hire": 96, "contracted_service": 96})
    services: set[str] = set()
    shared_awards: set[str] = set()
    for row in fine:
        links = records.validate_python(row["linked_broad_scopes"])
        linked = {str(link["sector"]) for link in links}
        if linked == {"contracted_service"}:
            services.add(str(row["scope_id"]))
            assert_that(row["owner_role"] == "service_cost_reviewer")
            assert_that("purchased unit" in str(row["next_action"]))
            assert_that("wage basis" not in str(row["next_action"]))
        if {"agency_on_hire", "private"} <= linked:
            shared_awards.add(str(row["scope_id"]))
            assert_that(row["owner_role"] == "applicability_reviewer")
            assert_that("agency charge" in str(row["next_action"]))
    assert_that((len(services), len(shared_awards)) == (113, 96))


def test_service_link_keeps_separate_actions_when_shared() -> None:
    """A later link to a service must not replace an existing employment review."""
    root = Path(__file__).resolve().parents[1]
    sectors = ("private", "contracted_service")
    decisions = {
        GapTarget("QLD", "nursing", sector): ScopeDecision(
            "route",
            "example",
            "reason",
            None,
            "scope needed",
        )
        for sector in sectors
    }
    inventory = FineScopeInventory(
        targets=(FineScope(scope_id="shared", jurisdiction="QLD"),),
        links=tuple(
            FineScopeLink(scope_id="shared", broad=target) for target in decisions
        ),
    )
    portfolio = review_fine_scope_batches(
        decisions,
        {"example": (inventory, SourceRegistry(records=()))},
    )
    handoff = SourceCoverageHandoff(
        {},
        decisions,
        summarize_scope_review(decisions),
        portfolio,
    )
    report = build_source_follow_up(handoff, root)
    rows = TypeAdapter(list[dict[str, JsonValue]]).validate_json(
        json.dumps(report["fine_scopes"]),
    )
    action = str(rows[0]["next_action"])
    assert_that("wage basis" in action and "provider terms" in action)


def test_source_follow_up_retains_access_failure_and_conflict() -> None:
    """Keep source access, unresolved conflicts and exclusions separate."""
    root = Path(__file__).resolve().parents[1]
    target = GapTarget("QLD", "nursing", "public")
    decisions = {
        target: ScopeDecision("route", "source", "reason", None, "scope needed"),
    }
    registry = SourceRegistry(
        records=(
            source(
                source_id="restricted",
                holding="restricted",
                sha256=None,
                retrieved_at=None,
                applicability="unresolved",
            ),
            source(
                source_id="failed",
                holding="unavailable",
                sha256=None,
                retrieved_at=None,
                applicability="unresolved",
            ),
            source(source_id="conflicting", applicability="conflicting"),
            source(
                source_id="excluded",
                applicability="not_applicable",
                reason="Different employer",
            ),
        ),
    )
    portfolio = review_fine_scope_batches(
        decisions,
        {"example": (FineScopeInventory(targets=(), links=()), registry)},
    )
    handoff = SourceCoverageHandoff(
        {},
        decisions,
        summarize_scope_review(decisions),
        portfolio,
    )
    result = build_source_follow_up(handoff, root)
    historical = TypeAdapter(list[dict[str, JsonValue]]).validate_json(
        json.dumps(result["historical_instruments"]),
    )
    hpdo = next(row for row in historical if row["candidate_id"] == "HIST-019")
    links = TypeAdapter(list[dict[str, JsonValue]]).validate_python(
        hpdo["related_held_sources"],
    )
    assert_that(links[0]["handoff_status"] == "not_in_handoff")
    rows = TypeAdapter(list[dict[str, JsonValue]]).validate_json(
        json.dumps(result["source_editions"]),
    )
    by_id = {str(row["source_id"]): row for row in rows}
    assert_that(by_id["restricted"]["owner_role"] == "evidence_custodian")
    assert_that(by_id["failed"]["holding"] == "unavailable")
    assert_that(by_id["conflicting"]["applicability"] == "conflicting")
    assert_that(
        all(
            by_id[name]["next_action"]
            for name in ("restricted", "failed", "conflicting")
        ),
    )
    assert_that(by_id["excluded"]["reason"] == "Different employer")
    assert_that(by_id["excluded"]["next_action"] is None)


def test_nt_medical_salary_spine_preserves_all_dated_columns() -> None:
    """Separate the normal commencement and first-full-pay-period dates."""
    root = Path(__file__).resolve().parents[1]
    sources = load_coverage_handoff(root).portfolio.sources
    path = root / "conductor/reviews/workforce-nt-medical-wage-source-rates.json"
    batch = PublishedWageCandidates.model_validate_json(path.read_bytes())
    batch.check_sources(sources)
    assert_that(
        Counter((row.trigger_on, row.date_basis) for row in batch.records)
        == {
            (date(2025, 1, 1), "first_full_pay_period"): 23,
            (date(2026, 3, 12), "calendar"): 31,
            (date(2027, 1, 1), "first_full_pay_period"): 31,
            (date(2028, 1, 1), "first_full_pay_period"): 31,
            (date(2029, 1, 1), "first_full_pay_period"): 31,
        },
    )
    rows = {row.candidate_id: row for row in batch.records}
    assert_that(rows["nt-medical-mo1-2027-01-01"].amounts_aud == {"year": "95084"})
    assert_that(rows["nt-medical-smo1-2026-03-12"].amounts_aud == {"year": "219141"})
    assert_that(rows["nt-medical-smo7-2025-01-01"].amounts_aud == {"year": "270033"})
    assert_that(rows["nt-medical-vt2-2026-03-12"].amounts_aud == {"year": "141316"})
    assert_that("nt-medical-vt2-2025-01-01" not in rows)
    end = rows["nt-medical-smo9-2029-01-01"]
    assert_that(end.amounts_aud == {"year": "334240"})
    assert_that("RL4.6 (previous RL5)" in end.classification)
    ordinary = batch.ordinary_hours[0]
    full_time_minutes = 38 * 60
    first_current_salary = date(2026, 3, 12)
    assert_that(ordinary.minutes_per_week == full_time_minutes)
    assert_that(
        set(ordinary.wage_candidate_ids)
        == {
            row.candidate_id
            for row in batch.records
            if row.trigger_on >= first_current_salary
        },
    )


@pytest.mark.parametrize(
    ("source_id", "approved", "effective", "nominal_expiry"),
    [
        (
            "sa-nursing-midwifery-agreement-2022",
            date(2022, 12, 1),
            date(2022, 12, 1),
            date(2025, 7, 31),
        ),
        (
            "wa-health-ama-medical-practitioners-agreement-2024",
            date(2024, 11, 28),
            date(2024, 11, 28),
            date(2027, 9, 2),
        ),
        (
            "wa-health-anf-agreement-2024",
            date(2025, 2, 19),
            date(2025, 2, 19),
            date(2027, 10, 11),
        ),
        (
            "vic-allied-health-agreement-ae518146",
            date(2022, 11, 11),
            date(2022, 11, 18),
            date(2026, 2, 28),
        ),
        (
            "vic-public-nurses-midwives-agreement-2024-2028",
            date(2024, 11, 8),
            date(2024, 11, 15),
            date(2028, 4, 30),
        ),
    ],
)
def test_primary_agreement_terms_do_not_establish_applicability(
    source_id: str,
    approved: date,
    effective: date,
    nominal_expiry: date,
) -> None:
    """Keep order dates and nominal expiry separate from verified coverage."""
    root = Path(__file__).resolve().parents[1]
    registry = load_coverage_handoff(root).portfolio.sources
    record = next(row for row in registry.records if row.source_id == source_id)
    assert_that(record.approved_on == approved)
    assert_that(record.effective_from == effective)
    assert_that(record.nominal_expiry == nominal_expiry)
    assert_that(record.effective_to is None)
    assert_that(record.verified_through is None)
    assert_that(record.applicability == "unresolved")
    with pytest.raises(ValueError, match="approval postdates"):
        record.require_published_by(approved - timedelta(days=1))
    assert_that(record.require_published_by(approved) == record)
    with pytest.raises(ValueError, match="No verified source coverage"):
        registry.require_applicable(
            source_id,
            effective,
            record.jurisdiction,
            "synthetic employer",
            "synthetic classification",
        )


def test_review_held_files_checks_bytes_and_ancestors(tmp_path: Path) -> None:
    """One file can support two records while a previous edition is missing."""
    broad = GapTarget("QLD", "nursing", "public")
    decisions = {broad: ScopeDecision("route", "source", "reason", None, "scope")}
    digest = sha256(b"current").hexdigest()
    old = sha256(b"earlier").hexdigest()
    sources = SourceRegistry(
        records=(
            source(source_id="old", sha256=old),
            source(source_id="new", sha256=digest, supersedes=("old",)),
            source(source_id="other", sha256=digest),
        ),
    )
    target = FineScope(scope_id="example", jurisdiction="QLD", source_ids=("new",))
    inventory = FineScopeInventory(
        targets=(target,),
        links=(FineScopeLink(scope_id="example", broad=broad),),
    )
    handoff = SourceCoverageHandoff(
        {},
        decisions,
        summarize_scope_review(decisions),
        review_fine_scope_batches(decisions, {"sample": (inventory, sources)}),
    )
    index = tmp_path / "index.csv"
    no_sources = review_fine_scope_batches(
        decisions,
        {
            "empty": (
                FineScopeInventory(targets=(), links=()),
                SourceRegistry(records=()),
            ),
        },
    )
    with pytest.raises(ValueError, match="No held editions"):
        SourceCoverageHandoff({}, decisions, handoff.summary, no_sources).verify_files(
            index,
        )
    private = tmp_path / "private,source.pdf"
    private.write_bytes(b"current")
    header = "expected_sha256,verified_path\n"
    current = f'{digest},"{private}"\n'
    index.write_text(header + current)
    report = handoff.verify_files(index)
    assert_that(report["file_status"] == {old: "not_supplied", digest: "matched"})
    assert_that(report["affected_scopes"] == {"example": ("old",)})
    assert_that(
        report["held_fingerprints"] == {old: ("old",), digest: ("new", "other")},
    )
    assert_that(str(private) not in json.dumps(report))
    earlier = tmp_path / "previous.pdf"
    index.write_text(header + current + f"{old},{earlier.name}\n")
    assert_that(
        handoff.verify_files(index)["file_status"]
        == {old: "unreadable", digest: "matched"},
    )
    earlier.write_bytes(b"changed")
    assert_that(
        handoff.verify_files(index)["file_status"]
        == {old: "mismatch", digest: "matched"},
    )
    earlier.write_bytes(b"earlier")
    complete = handoff.verify_files(index)
    assert_that(complete["status"] == "all_held_files_matched")
    assert_that(complete["affected_scopes"] == {})
    for bad in (
        header + current * 2,
        header + "unknown,x",
        "expected_sha256\n",
        header + digest,
    ):
        index.write_text(bad)
        with pytest.raises(ValueError, match="Source file index"):
            handoff.verify_files(index)


def test_cli_reports_incomplete_files_without_overwriting(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The byte check is opt-in and writes its gaps before failing."""
    root = Path(__file__).resolve().parents[1]
    index = tmp_path / "index.csv"
    index.write_text("expected_sha256,verified_path\n")
    output = tmp_path / "audit.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "handoff",
            "--root",
            str(root),
            "--verify-files",
            str(index),
            "--output",
            str(output),
        ],
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert_that(exc.value.code == 1)
    document = TypeAdapter(dict[str, JsonValue]).validate_json(output.read_bytes())
    assert_that(document["status"] == "incomplete_held_files")
    assert_that(document["input_sha256"] == load_coverage_handoff(root).input_sha256)
    with pytest.raises(FileExistsError):
        main()


def test_nt_research_nursing_and_practitioner_pay_bases() -> None:
    """Preserve the research reference and the published annual share."""
    root = Path(__file__).resolve().parents[1]
    portfolio = load_coverage_handoff(root).portfolio
    (scope,) = portfolio.targets_for(GapTarget("NT", "research_academic", "public"))
    nurse = "nt-nurses-midwives-agreement-2022-2026"
    assert_that(scope.source_ids == ("nt-health-nurse-research-362395", nurse))
    assert_that(scope.pay_point is None)
    assert_that(
        scope
        in portfolio.targets_for(
            GapTarget("NT", "nursing_midwifery", "research_academic"),
        ),
    )
    path = root / "conductor/reviews/workforce-held-public-wage-source-rates.json"
    batch = PublishedWageCandidates.model_validate_json(path.read_bytes())
    hours = {item.source_id: item for item in batch.ordinary_hours}
    practitioner = "nt-ahp-2025-2029-approved-agreement"
    numbered = {
        w.candidate_id
        for w in batch.records
        if w.source_id == nurse and ", point " in w.classification
    }
    annual = {
        w.candidate_id
        for w in batch.records
        if w.source_id == nurse and "year" in w.amounts_aud
    }
    expected_numbered = 34 * 4
    assert_that(len(numbered) == expected_numbered and numbered < annual)
    assert_that(set(hours[nurse].wage_candidate_ids) == annual)
    for name, count in ((nurse, 160), (practitioner, 124)):
        rule = hours[name]
        assert_that(len(rule.wage_candidate_ids) == count)
        assert_that(rule.minutes_per_week == 38 * 60)
        assert_that(rule.fortnightly_share == Fraction(12, 313))
    with pytest.raises(ValueError, match="full-time hours"):
        PublishedWageCandidates(
            records=batch.records,
            ordinary_hours=(
                hours[nurse].model_copy(update={"basis": "nes_reference"}),
            ),
        )
    advertised = [
        w.amounts_aud["year"]
        for w in batch.records
        if w.source_id == nurse
        and w.classification.startswith("Nurse 4,")
        and w.trigger_on == date(2025, 8, 9)
    ]
    assert_that(advertised == ["123717", "128048", "132915", "134257"])


def test_nt_nursing_training_and_student_columns() -> None:
    """Keep published training amounts and inclusive casual rates intact."""
    root = Path(__file__).resolve().parents[1]
    path = root / "conductor/reviews/workforce-held-public-wage-source-rates.json"
    batch = PublishedWageCandidates.model_validate_json(path.read_bytes())
    rows = [
        w
        for w in batch.records
        if w.source_id == "nt-nurses-midwives-agreement-2022-2026"
    ]
    casual = [w for w in rows if "hour" in w.amounts_aud]
    assert_that(all("includes 22% casual loading" in w.citation for w in casual))
    assert_that(all(w.date_basis == "calendar" for w in casual))
    assert_that(
        [w.amounts_aud["hour"] for w in casual]
        == ["33.90", "34.92", "35.96", "37.04", "35.68", "36.75", "37.86", "38.99"],
    )
    assert_that(
        [
            w.amounts_aud["year"]
            for w in rows
            if w.classification == "RN in Training 75%"
        ]
        == ["55367", "57028", "58739", "60501"],
    )


def test_checked_follow_up_keeps_shared_files_and_missing_history(
    tmp_path: Path,
) -> None:
    """Distinguish a missing predecessor from an unheld or unlinked source."""
    root = Path(__file__).resolve().parents[1]
    linked = GapTarget("QLD", "nursing", "public")
    empty = GapTarget("QLD", "nursing", "private")
    decisions = {
        target: ScopeDecision("route", "source", "reason", None, "scope")
        for target in (linked, empty)
    }
    digest = sha256(b"shared").hexdigest()
    old = sha256(b"earlier").hexdigest()
    sources = SourceRegistry(
        records=(
            source(source_id="old", sha256=old),
            source(source_id="new", sha256=digest, supersedes=("old",)),
            source(source_id="alias", sha256=digest),
            source(
                source_id="restricted",
                holding="restricted",
                sha256=None,
                retrieved_at=None,
                applicability="unresolved",
            ),
        ),
    )
    inventory = FineScopeInventory(
        targets=(
            FineScope(scope_id="a", jurisdiction="QLD", source_ids=("new",)),
            FineScope(
                scope_id="b",
                jurisdiction="QLD",
                source_ids=("alias", "restricted"),
            ),
        ),
        links=tuple(FineScopeLink(scope_id=i, broad=linked) for i in ("a", "b")),
    )
    handoff = SourceCoverageHandoff(
        {},
        decisions,
        summarize_scope_review(decisions),
        review_fine_scope_batches(decisions, {"sample": (inventory, sources)}),
    )
    index = tmp_path / "index.csv"
    private = tmp_path / "confidential.bin"
    private.write_bytes(b"shared")
    index.write_text(f"expected_sha256,verified_path\n{digest},{private.name}\n")
    report = handoff.verify_files(index, follow_up_root=root)
    assert_that(report["status"] == "incomplete_held_files")
    assert_that(report["affected_scopes"] == {"a": ("old",)})
    assert_that(private.name not in json.dumps(report))
    rows = TypeAdapter(list[dict[str, JsonValue]]).validate_json(
        json.dumps(report["broad_scopes"]),
    )
    assert_that(
        rows[0]["file_check"]
        == {
            "held_files": 2,
            "matched_files": 1,
            "unmatched_sources": ["old"],
            "unheld_sources": ["restricted"],
        },
    )
    assert_that(
        rows[1]["file_check"]
        == {
            "held_files": 0,
            "matched_files": 0,
            "unmatched_sources": [],
            "unheld_sources": [],
        },
    )
    assert_that(all(r["default_costing"] == "excluded" for r in rows))
    assert_that("file_check" not in json.dumps(build_source_follow_up(handoff, root)))
    recovery = TypeAdapter(dict[str, dict[str, JsonValue]]).validate_json(
        json.dumps(report["file_recovery"]),
    )
    assert_that(list(recovery) == [old])
    assert_that(recovery[old]["owner_role"] == "evidence_custodian")
    assert_that(recovery[old]["source_ids"] == ["old"])
    private.write_bytes(b"changed")
    changed = handoff.verify_files(index, follow_up_root=root)
    actions = TypeAdapter(dict[str, dict[str, JsonValue]]).validate_json(
        json.dumps(changed["file_recovery"]),
    )
    assert_that(actions[digest]["source_ids"] == ["alias", "new"])
    assert_that(actions[digest]["next_action"] != recovery[old]["next_action"])
    private.write_bytes(b"shared")
    earlier = tmp_path / "earlier"
    with index.open("a") as stream:
        stream.write(f"{old},{earlier.name}\n")
    missing = handoff.verify_files(index, follow_up_root=root)
    assert_that(missing["file_status"] == {old: "unreadable", digest: "matched"})
    earlier.write_bytes(b"earlier")
    complete = handoff.verify_files(index, follow_up_root=root)
    assert_that(complete["status"] == "all_held_files_matched")
    assert_that(complete["file_recovery"] == {})
    assert_that(complete["affected_scopes"] == {})
    assert_that(complete["summary"] == report["summary"])


def test_cli_combines_source_verification_and_follow_up(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Write a complete action report even when the supplied index is empty."""
    root = Path(__file__).resolve().parents[1]
    index = tmp_path / "index.csv"
    index.write_text("expected_sha256,verified_path\n")
    output = tmp_path / "checked.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "handoff",
            "--root",
            str(root),
            "--verify-files",
            str(index),
            "--follow-up",
            "--output",
            str(output),
        ],
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert_that(exc.value.code == 1)
    report = TypeAdapter(dict[str, JsonValue]).validate_json(output.read_bytes())
    expected = build_source_follow_up(load_coverage_handoff(root), root)
    assert_that(report["input_sha256"] == expected["input_sha256"])
    assert_that(report["status"] == "incomplete_held_files")
    assert_that(
        set(report) == {*expected, "file_status", "affected_scopes", "file_recovery"},
    )
    with pytest.raises(FileExistsError):
        main()
