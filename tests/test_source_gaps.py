# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Screening records must not treat keyword leads as applicable coverage."""

from dataclasses import replace
from pathlib import Path

import pytest

from microcosting_healthworkforce import source_gaps
from microcosting_healthworkforce.source_gaps import (
    CandidateSourceLink,
    DiscoveryLead,
    GapTarget,
    ScreenedGap,
    link_held_candidates,
    screen_gaps,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_source_registry import source

SCREENED_TARGETS = 576
SCOPED_REFERENCES = SCREENED_TARGETS


def test_leads_remain_unverified_and_are_scoped() -> None:
    """A potentially relevant document is neither a holding nor an entitlement."""
    target = GapTarget("NSW", "nursing", "public")
    other = GapTarget("QLD", "nursing", "public")
    lead = DiscoveryLead(
        "award-1",
        "NSW",
        ("nursing",),
        "public",
        "title",
        "https://example.org/a",
    )
    screened = screen_gaps((target, other), (lead,))
    assert_that(screened[0].lead_ids == ("award-1",))
    assert_that(screened[0].status == "applicability_unassessed")
    assert_that(screened[1].lead_ids == ())


def test_duplicate_target_and_lead_ids_are_rejected() -> None:
    """Denominator and identities remain stable under report generation."""
    target = GapTarget("NSW", "medical", "public")
    with pytest.raises(ValueError, match="Duplicate"):
        screen_gaps((target, target), ())


def test_held_source_link_keeps_unassessed_status_and_existing_leads() -> None:
    """Holding a matching edition does not establish worker applicability."""
    target = GapTarget("QLD", "nursing", "public")
    lead = DiscoveryLead(
        "lead",
        "QLD",
        ("nursing",),
        "public",
        "lead",
        "https://example.org",
    )
    screened = screen_gaps((target,), (lead,))
    candidate = CandidateSourceLink(target, "synthetic-award-1", "candidate scope")
    result = link_held_candidates(
        screened,
        SourceRegistry(records=(source(),)),
        (candidate,),
    )
    assert_that(result[0].lead_ids == ("lead",))
    assert_that(result[0].status == "applicability_unassessed")
    assert_that(result[0].candidate_sources == (candidate,))
    assert_that(
        link_held_candidates(result, SourceRegistry(records=(source(),)), ()) == result,
    )


def test_source_links_reject_unknown_unheld_or_inconsistent_evidence() -> None:
    """No missing source, mismatched jurisdiction or duplicate is silently linked."""
    target = GapTarget("QLD", "nursing", "public")
    screened = screen_gaps((target,), ())
    held = SourceRegistry(records=(source(),))
    candidate = CandidateSourceLink(target, "synthetic-award-1", "candidate scope")
    with pytest.raises(ValueError, match="Duplicate"):
        link_held_candidates(screened, held, (candidate, candidate))
    invalid = (
        CandidateSourceLink(target, "missing", "scope"),
        CandidateSourceLink(target, "synthetic-award-1", " "),
        CandidateSourceLink(
            GapTarget("NSW", "nursing", "public"),
            "synthetic-award-1",
            "scope",
        ),
    )
    for item in invalid:
        with pytest.raises(ValueError, match="Candidate link"):
            link_held_candidates(screened, held, (item,))
    unheld = source(holding="referenced_only", sha256=None, applicability="unresolved")
    with pytest.raises(ValueError, match="held source"):
        link_held_candidates(screened, SourceRegistry(records=(unheld,)), (candidate,))
    other_jurisdiction = source(jurisdiction="NSW")
    with pytest.raises(ValueError, match="scope"):
        link_held_candidates(
            screened,
            SourceRegistry(records=(other_jurisdiction,)),
            (candidate,),
        )


def test_whitespace_discovery_uri_is_rejected() -> None:
    """A lead needs a usable source locator before it enters screening."""
    target = GapTarget("NSW", "nursing", "public")
    lead = DiscoveryLead("award", "NSW", ("nursing",), "public", "Award", " ")
    with pytest.raises(ValueError, match="identity, title and URI"):
        screen_gaps((target,), (lead,))


def test_target_scope_requires_nonblank_trimmed_identities() -> None:
    """Whitespace cannot create a second apparent jurisdiction or profession."""
    for values in (
        ("", "nursing", "public"),
        (" NSW ", "nursing", "public"),
        ("NSW", "nursing ", "public"),
        ("NSW", "nursing", " public"),
    ):
        with pytest.raises(ValueError, match="canonical"):
            GapTarget(*values)
    assert_that(GapTarget("NSW", "unknown", "public").profession_family == "unknown")


def test_case_variants_cannot_duplicate_a_target(tmp_path: Path) -> None:
    """Equivalent scope identities cannot inflate a screening denominator."""
    target = GapTarget("NSW", "medical", "public")
    other = GapTarget("nsw", "MEDICAL", "public")
    with pytest.raises(ValueError, match="Duplicate"):
        screen_gaps((target, other), ())
    with pytest.raises(ValueError, match="Duplicate"):
        link_held_candidates(
            (ScreenedGap(target, ()), ScreenedGap(other, ())),
            SourceRegistry(records=()),
            (),
        )
    screening = tmp_path / "screening.csv"
    screening.write_text(
        "jurisdiction,profession_family,sector\n"
        "NSW,medical,public\nnsw,MEDICAL,public\n",
    )
    review = tmp_path / "review.csv"
    review.write_text("jurisdiction,profession_family,sector\n")
    with pytest.raises(ValueError, match="distinct targets"):
        source_gaps.load_scope_review(screening, review)


def test_discovery_leads_require_complete_unambiguous_scope() -> None:
    """A lead with a blank or ambiguous scope cannot silently disappear."""
    target = GapTarget("NSW", "nursing", "public")
    lead = DiscoveryLead(
        "lead",
        "NSW",
        ("nursing",),
        "public",
        "title",
        "https://example.org",
    )
    for invalid in (
        replace(lead, lead_id=" lead"),
        replace(lead, jurisdiction=" "),
        replace(lead, sector="public "),
        replace(lead, profession_families=()),
        replace(lead, profession_families=(" nursing",)),
        replace(lead, profession_families=("nursing", "NURSING")),
    ):
        with pytest.raises(ValueError, match="canonical"):
            screen_gaps((target,), (invalid,))
    with pytest.raises(ValueError, match="Duplicate"):
        screen_gaps((target,), (lead, replace(lead, lead_id="LEAD")))
    unknown = GapTarget("NSW", "unknown", "public")
    result = screen_gaps((unknown,), (replace(lead, profession_families=("unknown",)),))
    assert_that(result[0].lead_ids == ("lead",))


def test_qld_practitioner_links_remain_conditional() -> None:
    """Named disciplines do not promote a broad target to default costing."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = source_gaps.load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    references = {
        "pharmacy": "QLD HPDO practitioner scope for pharmacists and technicians",
        "health_science_pathology": (
            "QLD HPDO practitioner scope for medical laboratory "
            "scientists and technicians"
        ),
        "technical_assistant": (
            "QLD HPDO practitioner scope for specified health technicians"
        ),
        "research_academic": (
            "QLD HPDO practitioner scope for specified research "
            "and clinical trial roles"
        ),
    }
    for family, reference in references.items():
        item = decisions[GapTarget("QLD", family, "public")]
        assert_that(item.scoped_reference == reference)
        assert_that(item.default_costing == "excluded")
        assert_that(item.required_scope.strip() != "")


def test_qld_ambulance_source_is_a_conditional_reference() -> None:
    """A QAS classification reference does not admit a broad default rate."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = source_gaps.load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    item = decisions[GapTarget("QLD", "ambulance_paramedic", "public")]
    assert_that(
        item.scoped_reference
        == "QLD QAS 2025 agreement ACP Level 2 Band 2 Increment 1 2026 reference",
    )
    assert_that(item.default_costing == "excluded")
    assert_that(item.required_scope.strip() != "")


def test_costing_scope_matches_every_published_screening_target() -> None:
    """Every screened cell has a reviewed decision and explicit default treatment."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = source_gaps.load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    assert_that(len(decisions) == SCREENED_TARGETS)
    assert_that(
        sum(item.scoped_reference is not None for item in decisions.values())
        == SCOPED_REFERENCES,
    )
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))
    nsw_nursing = decisions[GapTarget("NSW", "nursing_midwifery", "public")]
    assert_that(
        nsw_nursing.scoped_reference
        == (
            "NSW 2025 nursing award Table 1 2026 registered nurse and "
            "midwife weekly references"
        ),
    )
    assert_that(nsw_nursing.exclusion_reason == "public_appointment")
    nsw_pharmacy = decisions[GapTarget("NSW", "pharmacy", "public")]
    assert_that(
        nsw_pharmacy.scoped_reference
        == "NSW 2025 pharmacists award Grade 1 2026 weekly references",
    )
    assert_that(nsw_pharmacy.default_costing == "excluded")
    wa_medical = decisions[GapTarget("WA", "medical", "public")]
    assert_that(
        wa_medical.scoped_reference
        == "WA 2024 medical agreement RMO Year 1 general and northern 2026 references",
    )
    assert_that(wa_medical.default_costing == "excluded")
    assert_that(wa_medical.exclusion_reason == "public_appointment")
    nursing_references = {
        "SA": "SA 2022 nursing agreement RN/M Level 1 2025 annual references",
        "NT": "NT agreement Nurse 2 annual table references; pay dates unresolved",
        "TAS": "TAS 2023 nursing agreement Grade 3 2025 salary references",
        "VIC": "VIC public nursing agreement 2026 RN Grade 2 weekly references",
        "WA": "WA Health ANF agreement 2026 RN Level 1 annual references",
    }
    for jurisdiction, reference in nursing_references.items():
        item = decisions[GapTarget(jurisdiction, "nursing_midwifery", "public")]
        assert_that(item.scoped_reference == reference)
        assert_that(item.default_costing == "excluded")
        assert_that(item.exclusion_reason == "public_appointment")
    national_references = {
        "medical": (
            "MA000031 resident medical practitioner pay point 1 minimum references"
        ),
        "nursing_midwifery": "MA000034 non-aged-care RN level 1 minimum references",
        "pharmacy": "MA000012 community pharmacist adult minimum references",
        "ambulance_paramedic": "MA000098 Ambulance Officer Year 1 minimum references",
        "aboriginal_torres_strait_islander_health": (
            "MA000115 generalist health worker Grade 3 Level 1 minimum references"
        ),
    }
    for jurisdiction in ("ACT", "NSW", "NT", "QLD", "SA", "TAS", "VIC", "WA"):
        for sector in ("private", "not_for_profit"):
            for family, reference in national_references.items():
                item = decisions[GapTarget(jurisdiction, family, sector)]
                assert_that(item.scoped_reference == reference)
                assert_that(item.default_costing == "excluded")
                assert_that(item.required_scope.strip() != "")
        on_hire = decisions[GapTarget(jurisdiction, "medical", "agency_on_hire")]
        assert_that(on_hire.scoped_reference == national_references["medical"])
        assert_that(on_hire.exclusion_reason == "agency_and_order")
        for sector in (
            "private",
            "not_for_profit",
            "research_academic",
            "agency_on_hire",
        ):
            academic = decisions[GapTarget(jurisdiction, "research_academic", sector)]
            assert_that(
                academic.scoped_reference is not None
                and "MA000006 Level A step 6 academic minimum references"
                in academic.scoped_reference,
            )
            assert_that(academic.default_costing == "excluded")
            for family in (
                "research_academic",
                "technical_assistant",
                "administrative_managerial",
            ):
                staff = decisions[GapTarget(jurisdiction, family, sector)]
                assert_that("MA000007" in staff.source_route)
                assert_that(
                    staff.scoped_reference is not None
                    and "MA000007 HEW 5.1 general-staff minimum references"
                    in staff.scoped_reference,
                )
                assert_that(staff.default_costing == "excluded")
    research = decisions[GapTarget("VIC", "research_academic", "research_academic")]
    assert_that(
        research.scoped_reference
        == (
            "MCRI 2022 research-role advertisements; "
            "MA000006 Level A step 6 academic minimum references; "
            "MA000007 HEW 5.1 general-staff minimum references"
        ),
    )
    assert_that(research.exclusion_reason == "research_appointment")
    technician = decisions[GapTarget("VIC", "technical_assistant", "not_for_profit")]
    assert_that(
        technician.scoped_reference
        == (
            "VCGS 2022 laboratory-technician advertisement; "
            "MA000007 HEW 5.1 general-staff minimum references"
        ),
    )
    assert_that(technician.exclusion_reason == "nonprofit_instrument")
    act_references = {
        "medical": "ACTPS Registrar 1 2025 table",
        "nursing_midwifery": "ACTPS Registered Nurse Level 1 2025 table",
        "dental": "ACTPS Dental Assistant Level 1 2025 table",
        "ambulance_paramedic": "ACTPS Paramedic 1 44-hour roster table",
        "technical_assistant": "ACTPS Allied Health Assistant Level 1 2025 table",
        "administrative_managerial": (
            "ACTPS Administrative Services Officer Class 3 2025 table"
        ),
        "operational_support": "ACTPS Health Service Officer Level 2 2025 table",
        "research_academic": "ACTPS Research Officer Grade 1 2025 table",
    }
    for family, reference in act_references.items():
        item = decisions[GapTarget("ACT", family, "public")]
        assert_that(item.scoped_reference == reference)
        assert_that(item.default_costing == "excluded")
    legacy_rows = {
        f"Labour - Prices!D{row}"
        for start in (4, 10, 16, 22, 28)
        for row in range(start, start + 5)
    }
    assert_that(
        {
            address
            for item in decisions.values()
            for address in item.legacy_reference_cells
        }
        == legacy_rows,
    )


@pytest.mark.parametrize(
    ("family", "reference"),
    [
        (
            "allied_health",
            "NSW 2025 health professionals award Level 1 2026 annual references",
        ),
        (
            "aboriginal_torres_strait_islander_health",
            "NSW 2025 Aboriginal health worker 2026 annual references",
        ),
    ],
)
def test_nsw_public_classifications_remain_conditional(
    family: str,
    reference: str,
) -> None:
    """A selected classification does not price its entire broad target."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = source_gaps.load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    item = decisions[GapTarget("NSW", family, "public")]
    assert_that(item.scoped_reference == reference)
    assert_that(item.default_costing == "excluded")
    assert_that(item.exclusion_reason == "public_appointment")


@pytest.mark.parametrize(
    ("family", "reference"),
    [
        (
            "aboriginal_torres_strait_islander_health",
            "QLD HWF EB3 HWF1.3 2026 table; award mapping unresolved",
        ),
        (
            "operational_support",
            "QLD HHS operational OO2.1 2026 award and EB12 table references",
        ),
    ],
)
def test_qld_public_support_references_remain_conditional(
    family: str,
    reference: str,
) -> None:
    """A related classification is not a default price for a broad cell."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = source_gaps.load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    item = decisions[GapTarget("QLD", family, "public")]
    assert_that(item.scoped_reference == reference)
    assert_that(item.default_costing == "excluded")
    assert_that(item.exclusion_reason == "public_appointment")
    assert_that(item.required_scope.strip() != "")


def test_sa_public_ancillary_reference_remains_conditional() -> None:
    """A regional or non-regional schedule is not a broad default price."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = source_gaps.load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    item = decisions[GapTarget("SA", "operational_support", "public")]
    assert_that(
        item.scoped_reference
        == "SA weekly paid 2025 health ancillary Level 2 2026 schedules",
    )
    assert_that(item.default_costing == "excluded")
    assert_that(item.exclusion_reason == "public_appointment")


def test_sa_public_aboriginal_health_reference_remains_conditional() -> None:
    """One advertised role does not price every public health-worker role."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = source_gaps.load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    item = decisions[
        GapTarget("SA", "aboriginal_torres_strait_islander_health", "public")
    ]
    assert_that(
        item.scoped_reference
        == "SA WCHN ASO5 Aboriginal health worker 2026 role and salary table",
    )
    assert_that(item.default_costing == "excluded")
    assert_that(item.exclusion_reason == "public_appointment")


@pytest.mark.parametrize(
    ("family", "reference"),
    [
        ("allied_health", "MA000027 Schedule C for its covered health professionals"),
        ("dental", "MA000027 Schedule C transitional dental assistant quotes"),
        (
            "health_science_pathology",
            "MA000027 Schedule C transitional pathology collector quotes",
        ),
        (
            "operational_support",
            "MA000027 Schedule C for covered support services classifications",
        ),
        ("nursing_midwifery", "MA000034 non-aged-care RN level 1 minimum references"),
        ("pharmacy", "MA000012 community pharmacist adult minimum references"),
        ("ambulance_paramedic", "MA000098 Ambulance Officer Year 1 minimum references"),
        (
            "aboriginal_torres_strait_islander_health",
            "MA000115 generalist health worker Grade 3 Level 1 minimum references",
        ),
    ],
)
def test_on_hire_reuses_only_the_narrow_reference(family: str, reference: str) -> None:
    """On-hire links retain their scope and exclude an unqualified default price."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = source_gaps.load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    for jurisdiction in ("ACT", "NSW", "NT", "QLD", "SA", "TAS", "VIC", "WA"):
        item = decisions[GapTarget(jurisdiction, family, "agency_on_hire")]
        assert_that(item.scoped_reference == reference)
        assert_that(item.default_costing == "excluded")
        assert_that(item.exclusion_reason == "agency_and_order")
        assert_that("Agency and host" in item.required_scope)
        assert_that("protected-pay order" in item.required_scope)
        assert_that("charge schedule" in item.required_scope)
        for sector in ("private", "not_for_profit"):
            prior = decisions[GapTarget(jurisdiction, family, sector)]
            assert_that(
                prior.scoped_reference is not None
                and reference in prior.scoped_reference.split("; "),
            )


@pytest.mark.parametrize(
    ("decision_rows", "problem"),
    [
        ("", "Missing reviewed targets"),
        (
            "QLD,medical,public,state,register,excluded,appointment,,named employer\n",
            "Unexpected reviewed target",
        ),
        (
            "NSW,medical,public,state,register,approved,appointment,,named employer\n",
            "must explicitly exclude default costing",
        ),
    ],
)
def test_scope_review_rejects_broken_identity_or_authority(
    tmp_path: Path,
    decision_rows: str,
    problem: str,
) -> None:
    """Missing scope, invented targets and unqualified default prices fail."""
    screening = tmp_path / "screening.csv"
    screening.write_text("jurisdiction,profession_family,sector\nNSW,medical,public\n")
    review = tmp_path / "review.csv"
    review.write_text(
        "jurisdiction,profession_family,sector,system_route,source_route,"
        "default_costing,exclusion_reason,scoped_reference,required_scope\n"
        + decision_rows,
    )
    with pytest.raises(ValueError, match=problem):
        source_gaps.load_scope_review(screening, review)
