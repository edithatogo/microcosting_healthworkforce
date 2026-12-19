# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Verify workbook evidence without promoting a reimbursement or funding limit."""

from dataclasses import replace
from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce import workbook_development as development
from microcosting_healthworkforce.reimbursement import (
    ReimbursementClaim,
    SaDirectedNonattendance,
)
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.successor_bundle import main
from microcosting_healthworkforce.workbook_catalog import (
    WorkbookCatalog,
    read_workbook_catalog,
)
from microcosting_healthworkforce.workbook_development import review_development
from tests.checks import assert_that

_ROOT = Path(__file__).resolve().parents[1]
_WORKBOOK = _ROOT / "data/Labour Model - v3, 20240328.xlsx"
_OBJECT = TypeAdapter(dict[str, JsonValue])


@pytest.fixture(scope="module")
def catalog() -> WorkbookCatalog:
    """Read only the price sheet for input rejection checks."""
    return read_workbook_catalog(_WORKBOOK, sheet_names=("Labour - Prices",))


@pytest.fixture(scope="module")
def sources() -> SourceRegistry:
    """Exercise the real source registry, including both agreement editions."""
    return load_coverage_handoff(_ROOT).portfolio.sources


def test_pathologist_development_comparison(tmp_path: Path) -> None:
    """Four numeric matches leave one annual cap conflict and five open scopes."""
    output = tmp_path / "candidate.json"
    main(
        [
            "--root",
            str(_ROOT),
            "--workbook",
            str(_WORKBOOK),
            "--development-crosswalk",
            "--output",
            str(output),
        ],
    )
    data = _OBJECT.validate_python(_OBJECT.validate_json(output.read_bytes())["data"])
    assert_that("published_allowance_batches" not in data)
    assert_that("published_funding_candidates" not in data)
    all_rows = TypeAdapter(list[dict[str, JsonValue]]).validate_python(
        data["development_crosswalk"],
    )
    assert_that(
        [r["cell"] for r in all_rows]
        == [f"R{i}" for first in (4, 10, 16, 22, 28) for i in range(first, first + 5)],
    )
    rows = [r for r in all_rows if r["personnel"] == "Pathologists"]
    assert_that(
        [
            (
                r["cell"],
                r["jurisdiction"],
                r["basis"],
                r["workbook_aud"],
                r["reference_aud"],
                r["difference_aud"],
                r["comparison"],
            )
            for r in rows
        ]
        == [
            ("R8", "VIC", "reimbursement_cap", "29000.16", "29000.16", "0.00", "equal"),
            (
                "R14",
                "SA",
                "reimbursement_cap",
                "26000.00",
                "22000.00",
                "4000.00",
                "different",
            ),
            (
                "R20",
                "NSW",
                "funding_allocation",
                "38000.00",
                "38000.00",
                "0.00",
                "equal",
            ),
            ("R26", "QLD", "paid_allowance", "21500.00", "21500.00", "0.00", "equal"),
            ("R32", "WA", "paid_allowance", "28909.00", "28909.00", "0.00", "equal"),
        ],
    )
    assert_that(
        all(
            r["sheet"] == "Labour - Prices"
            and r["unit"] == "AUD/year"
            and r["default_costing"] == "excluded"
            and r["applicability"] == "unresolved"
            and r["evidence_needed"]
            and r["sources"]
            for r in rows
        ),
    )
    agreements = TypeAdapter(list[dict[str, str]]).validate_python(rows[3]["sources"])
    assert_that(
        [ref["source_id"] for ref in agreements]
        == [
            "qld-medical-officers-agreement-5-reprint-2020",
            "qld-medical-officers-agreement-6-2022",
        ],
    )


def test_wa_development_requires_both_editions_and_an_arrangement_review(
    sources: SourceRegistry,
    catalog: WorkbookCatalog,
) -> None:
    """The same printed amount is one reference, with a conditional pay basis."""
    rows = [r for r in review_development(catalog, sources) if r["cell"] == "R32"]
    (wa,) = rows
    editions = TypeAdapter(list[dict[str, str]]).validate_python(wa["sources"])
    original, varied = editions
    assert_that(
        original["source_id"]
        == "wa-health-ama-medical-practitioners-agreement-2022-registered",
    )
    assert_that(
        original["sha256"]
        == "b5875a85dce3b21fde75f23950fd122356ec1a67bcbc5fdeeb9fcd0957d0de16",
    )
    assert_that("36" in original["citation"] and "38" in varied["citation"])
    assert_that(original["sha256"] != varied["sha256"])
    assert_that("27(13)" in str(wa["evidence_needed"]))
    assert_that("no election" in str(wa["evidence_needed"]))
    for edition in editions:
        altered = SourceRegistry(
            records=tuple(
                r.model_copy(update={"sha256": "0" * 64})
                if r.source_id == edition["source_id"]
                else r
                for r in sources.records
            ),
        )
        with pytest.raises(ValueError, match="R32"):
            review_development(catalog, altered)


def test_other_development_inputs(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Four repeated numbers and sixteen zeros supply no automatic costs."""
    rows = review_development(catalog, sources)
    remaining = {r["cell"]: r for r in rows if r["personnel"] != "Pathologists"}
    assert_that(
        all(
            r["default_costing"] == "excluded"
            and r["applicability"] == "unresolved"
            and r["difference_aud"] is None
            and r["reference_unit"] is None
            and r["evidence_needed"]
            for r in remaining.values()
        ),
    )
    for k, marker in {
        "R22": "clinical assistant",
        "R23": "HP2",
        "R24": "administration",
        "R25": "bioinformatics",
    }.items():
        r = remaining.pop(k)
        assert_that(marker in str(r["evidence_needed"]))
        assert_that("C42" in str(r["evidence_needed"]))
        assert_that(r["reference_aud"] == r["workbook_aud"] == "1826.00")
        assert_that(
            r["comparison"] == "same_number" and r["basis"] == "allowance_table",
        )
        refs = TypeAdapter(list[dict[str, str]]).validate_python(r["sources"])
        assert_that(
            [row["source_id"] for row in refs]
            == ["qld-health-hpdo-agreement-3-2019", "qld-health-c42-2022-06"],
        )
    assert_that(
        all(
            r["workbook_aud"] == "0.00"
            and r["reference_aud"] is None
            and r["sources"]
            and r["basis"] == "recorded_zero"
            and r["comparison"] == "unassessed"
            for r in remaining.values()
        ),
    )


def test_zeros_trace_conditions_without_using_them_as_cash(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Check edition and stream boundaries, including the two unconfirmed jobs."""
    refs = {
        r["cell"]: [
            s["source_id"]
            for s in TypeAdapter(list[dict[str, str]]).validate_python(r["sources"])
        ]
        for r in review_development(catalog, sources)
        if r["basis"] == "recorded_zero"
    }
    assert_that("vcgs-2022-technician-comparator" in refs["R4"])
    assert_that("vcgs-2021-bioinformatics-comparator" in refs["R7"])
    assert_that(refs["R5"] == ["vic-medical-scientists-agreement-2021-2025"])
    assert_that(refs["R6"] == ["vic-health-allied-admin-agreement-2021-2025"])
    assert_that(
        refs["R10"]
        == refs["R12"]
        == refs["R13"]
        == ["sa-public-salaried-agreement-2021"],
    )
    assert_that(refs["R11"] == [*refs["R10"], "sa-medical-scientists-swc-2022"])
    policy = "nsw-pd2022-006-leave"
    assert_that(
        refs["R16"]
        == refs["R17"]
        == refs["R19"]
        == ["nsw-industrial-gazette-2022-11-04", policy],
    )
    assert_that(refs["R18"] == [*refs["R16"], "nsw-health-admin-award-2022"])
    assert_that(
        all(
            refs[f"R{i}"] == ["wa-pacts-2020-agreement", "wa-pacts-2022-agreement"]
            for i in range(28, 32)
        ),
    )
    without_policy = sources.model_copy(
        update={"records": tuple(r for r in sources.records if r.source_id != policy)},
    )
    with pytest.raises(ValueError, match="R16 requires"):
        review_development(catalog, without_policy)


def test_development_comparison_requires_the_dated_policy(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """A newer C42 example cannot stand in for the workbook period."""
    without_policy = sources.model_copy(
        update={
            "records": tuple(
                r for r in sources.records if r.source_id != "qld-health-c42-2022-06"
            ),
        },
    )
    with pytest.raises(ValueError, match="R22 requires"):
        review_development(catalog, without_policy)


def test_medical_agreement_changeover(sources: SourceRegistry) -> None:
    """Keep nominal expiry, replacement and retrospective rate dates separate."""
    records = {r.source_id: r for r in sources.records}
    old = records["qld-medical-officers-agreement-5-reprint-2020"]
    new = records["qld-medical-officers-agreement-6-2022"]
    assert_that(old.nominal_expiry == date(2022, 6, 30))
    assert_that(
        old.effective_to == new.approved_on == new.effective_from == date(2023, 6, 2),
    )
    assert_that(new.supersedes == (old.source_id,))
    assert_that(old.applicability == new.applicability == "unresolved")


@pytest.mark.parametrize(
    "change",
    [
        {"sha256": "0" * 64},
        {"authority": "secondary"},
        {"jurisdiction": "NSW"},
    ],
)
def test_reject_source_drift(
    sources: SourceRegistry,
    catalog: WorkbookCatalog,
    change: dict[str, str],
) -> None:
    """A matching amount from the earlier agreement cannot mask a changed edition."""
    altered = SourceRegistry(
        records=tuple(
            r.model_copy(update=change)
            if r.source_id == "qld-medical-officers-agreement-6-2022"
            else r
            for r in sources.records
        ),
    )
    with pytest.raises(ValueError, match="primary"):
        review_development(catalog, altered)


def test_reject_unreviewed_workbook(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Even a plausible cell must belong to the reviewed study."""
    with pytest.raises(ValueError, match="workbook"):
        review_development(replace(catalog, sha256="0" * 64), sources)
    (sheet,) = catalog.sheets
    cells = tuple(
        replace(c, value=1) if c.coordinate == "R4" else c for c in sheet.cells
    )
    with pytest.raises(ValueError, match="R4"):
        review_development(
            replace(catalog, sheets=(replace(sheet, cells=cells),)),
            sources,
        )
    for address, value in (
        ("R14", True),
        ("A14", "VIC"),
        ("B14", "Scientists"),
        ("R14", "26000"),
        ("R14", 26000.001),
    ):
        cells = tuple(
            replace(c, value=value) if c.coordinate == address else c
            for c in sheet.cells
        )
        with pytest.raises(ValueError, match="R14"):
            review_development(
                replace(catalog, sheets=(replace(sheet, cells=cells),)),
                sources,
            )


def _expense(key: str, amount: int) -> ReimbursementClaim:
    return ReimbursementClaim(
        claim_id=key,
        charged_on=date(2023, 2, 1),
        eligible_amount=Fraction(amount),
        approval_evidence="Synthetic approval",
    )


def _terms(**changes: object) -> dict[str, object]:
    return {
        "starts_on": date(2023, 1, 1),
        "ends_on": date(2023, 4, 1),
        "reviewed_on": date(2026, 12, 19),
        "applicability_evidence": "Fictional terms and balances",
        "prior_use": Fraction(0),
        "carry": Fraction(0),
        "claims": (_expense("device", 4000), _expense("course", 26000)),
        **changes,
    }


def test_sa_claims_need_balance_for_r14(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """The workbook input can fit with reviewed carry, never as annual credit."""
    case = development.SAConsultantClaims.model_validate(
        _terms(nominal_half_days=Fraction(5), claims=(_expense("course", 26000),)),
    )
    quoted = development.cost_development_claims(catalog, sources, case)
    assert_that(quoted.reference["cell"] == "R14")
    assert_that(quoted.reference["workbook_aud"] == "26000.00")
    assert_that(quoted.ledger.total == quoted.annual_credit == Fraction(22000))
    carried = case.model_copy(update={"carry": Fraction(4000)})
    assert_that(
        development.cost_development_claims(catalog, sources, carried).ledger.total
        == Fraction(26000),
    )
    reduced = case.model_copy(
        update={"nominal_half_days": Fraction(9, 2), "carry": Fraction(11000)},
    )
    assert_that(
        development.cost_development_claims(catalog, sources, reduced).ledger.total
        == Fraction(22000),
    )
    with pytest.raises(ValueError, match="carry"):
        development.cost_development_claims(
            catalog,
            sources,
            reduced.model_copy(update={"carry": Fraction(11001)}),
        )


def test_vic_claims_share_fractional_cap(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """An eligible device draws on both balances, including for a fractional doctor."""
    case = development.VicSpecialistClaims.model_validate(
        _terms(
            weekly_hours=Fraction(14),
            device_claim_ids=("device",),
            device_prior_use=Fraction(100),
            prior_use=Fraction(200),
        ),
    )
    result = development.cost_development_claims(catalog, sources, case)
    assert_that(result.reference["cell"] == "R8")
    assert_that(result.annual_credit == Fraction("11600.064"))
    assert_that([r.cost for r in result.ledger.rows] == [1900, Fraction("9500.064")])
    assert_that(result.ledger.subcaps_remaining[0].remaining == 0)
    with pytest.raises(ValueError, match="hours"):
        development.cost_development_claims(
            catalog,
            sources,
            case.model_copy(update={"weekly_hours": Fraction(36)}),
        )


def test_nsw_device_credit_does_not_increase_tesl(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """The overall ceiling remains full-time for a part-time Level 1 appointment."""
    case = development.NSWLevelOneClaims.model_validate(
        _terms(
            employment_fraction=Fraction(1, 2),
            carry=Fraction(65000),
            device_claim_ids=("device",),
            device_prior_use=Fraction(338),
            device_carry=Fraction(0),
            prior_use=Fraction(1000),
        ),
    )
    result = development.cost_development_claims(catalog, sources, case)
    assert_that(result.reference["cell"] == "R20")
    assert_that(result.annual_credit == Fraction(19000))
    assert_that(result.ledger.period.cap == Fraction(76000))
    assert_that([r.cost for r in result.ledger.rows] == [2000, 26000])
    assert_that(result.ledger.rows[-1].remaining == Fraction(47000))
    with pytest.raises(ValueError, match="device"):
        development.cost_development_claims(
            catalog,
            sources,
            case.model_copy(update={"device_carry": Fraction(4677)}),
        )
    empty = case.model_copy(update={"claims": (), "device_claim_ids": ()})
    assert_that(
        development.cost_development_claims(catalog, sources, empty).ledger.total == 0,
    )


def test_development_claims_recheck_period_and_source(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Require the dated comparison, known evidence and disjoint scope."""
    case = development.VicSpecialistClaims.model_validate(
        _terms(
            weekly_hours=Fraction(35),
            device_claim_ids=("device",),
            device_prior_use=Fraction(0),
        ),
    )
    for field, value, text in [
        ("starts_on", date(2022, 11, 2), "window"),
        ("ends_on", date(2023, 7, 2), "window"),
        ("reviewed_on", date(2024, 1, 1), "retrieval"),
        ("device_claim_ids", ("absent",), "subcap"),
        ("device_prior_use", Fraction(1), "prior"),
        ("claims", (_expense("x", 100), _expense(" x", 100)), "duplicate"),
    ]:
        with pytest.raises(ValueError, match=text):
            development.cost_development_claims(
                catalog,
                sources,
                case.model_copy(update={field: value}),
            )


def test_claims_need_only_the_selected_editions(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Keep missing and late sources local to the comparison that needs them."""
    records = tuple(
        r
        for r in sources.records
        if r.source_id == "vic-medical-specialists-agreement-2022-2026"
    )
    scope = SourceRegistry(records=records)
    case = development.VicSpecialistClaims.model_validate(
        _terms(
            weekly_hours=Fraction(35),
            device_prior_use=Fraction(0),
            device_claim_ids=(),
            claims=(_expense("course", 30000),),
            carry=Fraction("29000.16"),
        ),
    )
    result = development.cost_development_claims(catalog, scope, case)
    assert_that(result.ledger.period.cap == Fraction("58000.32"))
    with pytest.raises(ValueError, match="Victorian carry"):
        development.cost_development_claims(
            catalog,
            scope,
            case.model_copy(update={"carry": Fraction("29000.17")}),
        )
    altered = SourceRegistry(
        records=(records[0].model_copy(update={"sha256": "1" * 64}),),
    )
    with pytest.raises(ValueError, match="R8 requires"):
        development.cost_development_claims(catalog, altered, case)


def test_reject_claim_from_another_agreement(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """An approved expense must belong to the rule being priced."""
    other = SaDirectedNonattendance(
        clause="22.4",
        participation_approval="Reviewed",
        agreed_contribution="Approved",
        employer_direction="Directed",
        request_evidence="Example",
        item="travel",
        incurred_in_request=Fraction(300),
    )
    claim = _expense("travel", 300).model_copy(update={"sa_salaried_2021": other})
    case = development.SAConsultantClaims.model_validate(
        _terms(nominal_half_days=Fraction(5), claims=(claim,)),
    )
    with pytest.raises(ValueError, match="other instruments"):
        development.cost_development_claims(catalog, sources, case)


def _specialist(**changes: object) -> dict[str, object]:
    return {
        "as_of": date(2023, 6, 1),
        "reviewed_on": date(2026, 12, 19),
        "applicability_evidence": "Fictional full-time specialist, terms reviewed",
        **changes,
    }


@pytest.mark.parametrize(
    "example",
    [
        (date(2022, 7, 1), "MO1-1", 181084, 188800, "20210901"),
        (date(2022, 9, 1), "MO1-1", 189406, 188800, "20220901"),
        (date(2023, 3, 1), "MO1-4", 204329, 203971, "20230301"),
        (date(2023, 6, 1), "MO2-3", 239027, 239377, "20230301"),
        (date(2023, 6, 1), "MO4-1", 262090, 262978, "20230301"),
        (date(2023, 6, 2), "MO2-3", 239027, 248952, "20230301"),
    ],
)
def test_specialist_floor(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
    example: tuple[date, str, int, int, str],
) -> None:
    """Retain the workbook conflict and the award alongside each agreement."""
    day, point, award, agreement, edition = example
    case = development.QueenslandSpecialist.model_validate(
        _specialist(employer="department", as_of=day, pay_point=point),
    )
    result = development.compare_specialist_pay(catalog, sources, case)
    assert_that((result.award, result.agreement) == (award, agreement))
    assert_that(result.salary == max(award, agreement))
    assert_that(result.annual_subtotal == max(award, agreement) + 21500)
    assert_that(result.row["cell"] == "R26")
    assert_that(result.row["applicability"] == "unresolved")
    assert_that(result.workbook_grade == "L18-L27")
    assert_that(result.workbook_salary_range == (189406, 262090))
    assert_that(result.workbook_midpoint_delta == result.salary - 225748)
    assert_that(result.salary_source.endswith(edition) == (award > agreement))


@pytest.mark.parametrize(
    "example",
    [
        ("elected_a", 1, 297757, "28909"),
        ("verified_no_election", 9, 386515, "28909"),
        ("agreed_b", 1, 187895, "7177.65"),
        ("agreed_b", 9, 276654, "7177.65"),
    ],
)
def test_specialist_private_practice(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
    example: tuple[str, int, int, str],
) -> None:
    """Pair B with Table 3 and the Year 6 base whatever the consultant year."""
    basis, year, salary, allowance = example
    case = development.WASpecialist.model_validate(
        _specialist(
            employer="PathWest Laboratory Medicine WA",
            arrangement=basis,
            consultant_year=year,
            as_of=date(2022, 9, 2),
        ),
    )
    selected = SourceRegistry(
        records=tuple(
            s
            for s in sources.records
            if s.source_id
            in {
                "wa-health-ama-medical-practitioners-agreement-2022-registered",
                "wa-health-ama-medical-practitioners-agreement-2016",
            }
        ),
    )
    result = development.compare_specialist_pay(catalog, selected, case)
    assert_that(result.award is None)
    assert_that(result.salary == salary)
    assert_that(result.allowance == Fraction(allowance))
    assert_that(result.row["cell"] == "R32")
    assert_that(result.row["default_costing"] == "excluded")
    assert_that(result.row["reference_aud"] == f"{Fraction(allowance):.2f}")
    assert_that(
        (result.component == "professional_expenses_allowance")
        == (basis == "agreed_b"),
    )
    assert_that(result.workbook_midpoint_delta == salary + Fraction(allowance) - 371045)


def test_specialist_scope(catalog: WorkbookCatalog, sources: SourceRegistry) -> None:
    """Fail closed on an unreviewed employer, election, grade, date or source."""
    terms = _specialist(employer="PathWest Laboratory Medicine WA", consultant_year=1)
    with pytest.raises(ValueError, match="arrangement"):
        development.WASpecialist.model_validate(terms)
    wa = development.WASpecialist.model_validate({**terms, "arrangement": "agreed_b"})
    for change in (
        {"consultant_year": True},
        {"consultant_year": 10},
        {"arrangement": "unknown"},
        {"employer": "WA Country Health Service"},
        {"applicability_evidence": " "},
    ):
        with pytest.raises(ValueError, match="validation error"):
            development.compare_specialist_pay(
                catalog,
                sources,
                wa.model_copy(update=change),
            )
    with pytest.raises(ValueError, match="window"):
        development.compare_specialist_pay(
            catalog,
            sources,
            wa.model_copy(update={"as_of": date(2022, 9, 1)}),
        )
    qld = development.QueenslandSpecialist.model_validate(
        _specialist(employer="statutory_hhs", pay_point="MO1-1"),
    )
    for change, reason in (
        ({"pay_point": "C2-1"}, "pay_point"),
        ({"as_of": date(2023, 7, 1)}, "window"),
        ({"reviewed_on": date(2023, 6, 1)}, "retrieval"),
    ):
        with pytest.raises(ValueError, match=reason):
            development.compare_specialist_pay(
                catalog,
                sources,
                qld.model_copy(update=change),
            )
    award = "qld-medical-officers-award-20230301"
    for change, reason in (
        ({"sha256": "0" * 64}, "primary"),
        ({"effective_to": qld.as_of}, "operative"),
    ):
        changed = SourceRegistry(
            records=tuple(
                s.model_copy(update=change) if s.source_id == award else s
                for s in sources.records
            ),
        )
        with pytest.raises(ValueError, match=reason):
            development.compare_specialist_pay(catalog, changed, qld)


@pytest.mark.parametrize(
    ("address", "value"),
    [("E26", "L18-L29"), ("X26", 239027), ("W26", 225748), ("R26", 0)],
)
def test_specialist_workbook_conflict(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
    address: str,
    value: str | int,
) -> None:
    """Do not silently correct either side of the original classification conflict."""
    qld = development.QueenslandSpecialist.model_validate(
        _specialist(employer="department", pay_point="MO2-3"),
    )
    (sheet,) = catalog.sheets
    cells = tuple(
        replace(c, value=value) if c.coordinate == address else c for c in sheet.cells
    )
    with pytest.raises(ValueError, match="endpoints"):
        development.compare_specialist_pay(
            replace(catalog, sheets=(replace(sheet, cells=cells),)),
            sources,
            qld,
        )
