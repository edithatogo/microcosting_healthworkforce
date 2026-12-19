# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare historical annual inputs with published limits, funding and pay."""

from dataclasses import asdict, dataclass
from datetime import date
from fractions import Fraction
from typing import Literal

from microcosting_healthworkforce.config import LABOUR_PRICES_SHEET
from microcosting_healthworkforce.reimbursement import (
    ReimbursementClaim,
    ReimbursementLedger,
    ReimbursementPeriod,
    ReimbursementSubcap,
    build_reimbursement_ledger,
    nsw_level_one_tesl_available_funding,
    nsw_level_one_tesl_funding,
    sa_consultant_development_caps,
    vic_specialist_cme_annual_cap,
)
from microcosting_healthworkforce.unit_quotes import NonnegativeQuantity, QuoteModel
from microcosting_healthworkforce.workbook_profile import (
    PRICE_ROLES,
    load_candidate_profile,
)
lazy from microcosting_healthworkforce.source_registry import SourceRegistry
lazy from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog


@dataclass(frozen=True)
class _Edition:
    source_id: str
    sha256: str
    citation: str


@dataclass(frozen=True)
class _Reference:
    row: int
    jurisdiction: str
    basis: Literal[
        "reimbursement_cap",
        "funding_allocation",
        "paid_allowance",
        "allowance_table",
        "recorded_zero",
    ]
    amount: Fraction | None
    evidence_needed: str
    sources: tuple[_Edition, ...]
    personnel: str = PRICE_ROLES[-1]


_NSW_FULL_CREDIT = Fraction(38000)
_PATHOLOGISTS = (
    _Reference(
        8,
        "VIC",
        "reimbursement_cap",
        vic_specialist_cme_annual_cap(date(2022, 3, 1)),
        "Confirm full-time specialist coverage, pay period, prior funding and approved "
        "expenses.",
        (
            _Edition(
                "vic-medical-specialists-agreement-2022-2026",
                "4e5eae6493b54a74fff53a21270bda0d76bbe21890035a0163610c456f62f727",
                "Clause 41.1(a), table 2.1, PDF pp. 65 and 133. First full pay period "
                "on or after 1 March 2022.",
            ),
        ),
    ),
    _Reference(
        14,
        "SA",
        "reimbursement_cap",
        sa_consultant_development_caps(Fraction(5))[0],
        "Recover the workbook basis. Confirm non-casual consultant status, at least "
        "five nominal half days per week, balance and approved expenses including "
        "applicable FBT.",
        (
            _Edition(
                "sa-health-salaried-medical-officers-agreement-2022",
                "13912dc0b0198c72e8a91420ca058abac4dd547a608b220b0417ecea65b8c530",
                "Clauses 45.1.2 and 45.1.3, PDF p. 29. First full pay period on or "
                "after approval on 2 February 2022.",
            ),
        ),
    ),
    _Reference(
        20,
        "NSW",
        "funding_allocation",
        _NSW_FULL_CREDIT,
        "Confirm Level 1 private-practice election separately from salary grade, "
        "appointment fraction, available funding and approved expenses.",
        (
            _Edition(
                "nsw-ib2022-037-tesl-funding",
                "7fa3f2d88ed1575a76fd28a18b608280884369a7fac1054f220da357d44673a8",
                "IB2022_037, PDF p. 2. Full-time Level 1 TESL allocation for 2022/23.",
            ),
            _Edition(
                "nsw-pd2019-043-tesl-policy",
                "0c866b202fd5a795b862bb92cec9ce8cac44ca1fd0d0efff2f5ae3e9fd716eb8",
                "PD2019_043 section 5.1, PDF pp. 15 and 16. Part-time funding and "
                "accumulation.",
            ),
        ),
    ),
    _Reference(
        26,
        "QLD",
        "paid_allowance",
        Fraction(21500),
        "Confirm employer, SMO, MSPP or MOPP status, award interaction and pay period. "
        "Resolve retrospective treatment at MOCA6 certification on 2 June 2023.",
        (
            _Edition(
                "qld-medical-officers-agreement-5-reprint-2020",
                "d7eb84f4170e2654a8bef74c23f8704a2557b0608d6cb1350b99c1967c43e4c6",
                "MOCA5 clause 7.5.2, PDF pp. 22 and 42. Paid fortnightly from 1 July "
                "2020.",
            ),
            _Edition(
                "qld-medical-officers-agreement-6-2022",
                "2d4aaf2e5c9f4c0693df5e2dfedb11310cb13c410c3a2d6a0bf800659eb6c86b",
                "MOCA6 clause 7.6.2 and table 1.5, PDF pp. 33 and 59. Paid "
                "fortnightly, rate dated 1 July 2022.",
            ),
        ),
    ),
    _Reference(
        32,
        "WA",
        "paid_allowance",
        Fraction(28909),
        "Confirm employer, appointment, fraction and pay period. Check any alternative "
        "arrangement and establish Arrangement A by election or verified no election "
        "under clause 27(13). Missing records cannot establish either basis.",
        (
            _Edition(
                "wa-health-ama-medical-practitioners-agreement-2022-registered",
                "b5875a85dce3b21fde75f23950fd122356ec1a67bcbc5fdeeb9fcd0957d0de16",
                "Registered text, clauses 27(10)-(14) and 30(6)(a), PDF pp. 30-31 "
                "and 36. Arrangement A, first pay period on or after 1 July 2022.",
            ),
            _Edition(
                "wa-health-ama-medical-practitioners-agreement-2022-varied-2024",
                "9f8075a5df9ae1a67fa2cbf1a6ada1aa21860148b651a4a1bbb060d65f5e27d0",
                "Clause 30(6)(a), PDF p. 38. Pro rata fortnightly from first pay "
                "period on or after 1 July 2022.",
            ),
        ),
    ),
)


_OTHER_ROLES = PRICE_ROLES[:-1]
_QLD_SCOPE = {
    "Lab technician": (
        "Distinguish a medical laboratory technician from a clinical assistant "
        "using duties, qualifications and the employment stream."
    ),
    "Medical scientist": (
        "Check the HP2 to HP3 classification against the employer and actual duties."
    ),
    "Admin staff": (
        "Establish the stream and duties. An administration title alone does "
        "not establish practitioner coverage."
    ),
    "Bioinformatics staff": (
        "Identify the bioinformatics appointment and distinguish practitioner, "
        "professional and technical streams."
    ),
}
_HPDO3 = _Edition(
    "qld-health-hpdo-agreement-3-2019",
    "4c75a431aa7b47f9f15ff99a8cecaae11824c7a03c6b63d1de4c4925266c62f0",
    "Clause 64, PDF pp. 25 and 26. Other eligible practitioners and dental "
    "officers from 17 April 2022. Clause 69 on PDF pp. 27 and 28 covers a separate "
    "clinical assistant incentive.",
)

_C42_2022 = _Edition(
    "qld-health-c42-2022-06",
    "9ae346adba27b152b25158325147ead33b6bbf32c4f46bc495e1e17e77ee8e12",
    "June 2022 C42 section 1.1, PDF p. 2. The April 2022 amount matches. "
    "Section 1.3 on p. 3 illustrates the annual basis for October 2021 only.",
)


_VIC_ADMIN = _Edition(
    "vic-health-allied-admin-agreement-2021-2025",
    "db84fc0bb3b7ea577a33e7818e6f73b54347e60c6e8f4875331bf4d2f02add39",
    "Section 3 clauses 12-15, PDF pp. 244-245. Distinguish study leave from the two "
    "named hospitals' development leave. Check Schedule 1A and Schedule 3B.",
)
_VIC_SCIENTIST = _Edition(
    "vic-medical-scientists-agreement-2021-2025",
    "184c2235b2550194a316521ef919ef1415ea9dba6f3003d7dab3ed28127dfde0",
    "Clauses 73 and 75, PDF pp. 114-115. Paid time and approved reasonable expenses "
    "with receipt evidence. Check the 28 November 2022 changeover.",
)
_VCGS_TECH = _Edition(
    "vcgs-2022-technician-comparator",
    "2feaa87a2172ce747ab2d681ac93fe962022f39ab553a779320fec67ce0ec607",
    "2022 position description, PDF pp. 1-2. Level 3-4 comparator and a development "
    "activity, without a corresponding annual amount.",
)
_VCGS_BIO = _Edition(
    "vcgs-2021-bioinformatics-comparator",
    "d5f934e58bb71707e46bb2d19d69e26caca34a749372a8466e89ecf2890957b5",
    "2021 position description, PDF p. 1. Level 8-9 comparator only. The original "
    "MCRI schedule and grade remain unverified.",
)
_SA_SALARIED = _Edition(
    "sa-public-salaried-agreement-2021",
    "a9f6609303ee5591868a7203894d735a969375dcbee748662989ac9aa4eb1b32",
    "Clauses 21-22, PDF pp. 25-27. Check compulsory accreditation, agency "
    "requirements, completion, expense approval and leave separately.",
)
_SA_SCIENTIST = _Edition(
    "sa-medical-scientists-swc-2022",
    "5707e28c1bd8d851fd98d6e40f86dd58c69bc52894a8d684a6fb48cd3ef1d7c5",
    "Clause 8.1.5, PDF p. 28. Study leave has a separate conditions benchmark.",
)
_NSW_AWARDS = _Edition(
    "nsw-industrial-gazette-2022-11-04",
    "08f4491b6c71d003144195b5ca99e11cc235a1dd7e9eb559e6e73e5791951334",
    "Conditions clause 42, PDF pp. 57-59. Technical clause 4 on p. 107 refers to "
    "the conditions award. Review Hospital Scientists separately from p. 153.",
)
_NSW_LEAVE = _Edition(
    "nsw-pd2022-006-leave",
    "e8bd65f5b7972f6b599296f5f274eb1c8b4218aea1602191563f7fcbc90ec555",
    "PD2022_006 section 6, PDF pp. 46-51. Check award precedence, required "
    "training, discretionary study time and responsibility for fees.",
)
_NSW_ADMIN = _Edition(
    "nsw-health-admin-award-2022",
    "5116e7c9fd2b531ab654f125b0cddb6740fa3925d0a4ff0c5456717b824c12e2",
    "Administrative Staff clause 4, PDF p. 15. Check the conditions award as varied "
    "or replaced.",
)
_WA_2020 = _Edition(
    "wa-pacts-2020-agreement",
    "a3c9853d73e6f9b13644210724fffb1854823e781d7d22955c073326583f2a1c",
    "PACTS 2020 clauses 18.5 and 48, PDF pp. 53 and 124-125. Check salary stream "
    "and paid time before the changeover.",
)
_WA_2022 = _Edition(
    "wa-pacts-2022-agreement",
    "1eef47a45950617e88992b2eba84f6a32cf97e4cc8e9fd0fbec1e76414adfff7",
    "PACTS 2022 clauses 20.5 and 51, PDF pp. 48 and 118-119. Distinguish non-cash "
    "leave hours from discretionary time off.",
)


def _zero_review(jurisdiction: str, role: str) -> tuple[str, tuple[_Edition, ...]]:
    """Trace possible non-cash conditions without inferring why a zero was entered."""
    if jurisdiction == "VIC":
        return {
            "Lab technician": (
                "Verify employer and grade. The managers list omits VCGS.",
                (_VIC_ADMIN, _VCGS_TECH),
            ),
            "Medical scientist": (
                "Check scientist grade, edition, leave approval and receipts.",
                (_VIC_SCIENTIST,),
            ),
            "Admin staff": (
                "Confirm the employer and applicable administrative stream.",
                (_VIC_ADMIN,),
            ),
            "Bioinformatics staff": (
                "Verify the MCRI scale. VCGS and public rates are comparators.",
                (_VIC_ADMIN, _VCGS_BIO),
            ),
        }[role]
    if jurisdiction == "SA":
        return (
            "Check MeS, PO or required qualifications and clause 22 approval.",
            (_SA_SALARIED, _SA_SCIENTIST)
            if role == "Medical scientist"
            else (_SA_SALARIED,),
        )
    if jurisdiction == "NSW":
        return (
            "Confirm the award, policy date and employer-required expenses.",
            (_NSW_AWARDS, _NSW_LEAVE, _NSW_ADMIN)
            if role == "Admin staff"
            else (_NSW_AWARDS, _NSW_LEAVE),
        )
    if jurisdiction == "WA":
        return (
            "Check PACTS salary stream, employment fraction and agreed activity.",
            (_WA_2020, _WA_2022),
        )
    msg = f"Unreviewed development input for {jurisdiction} {role}"
    raise ValueError(msg)


def _references() -> tuple[_Reference, ...]:
    """Each state block ends with a pathologist after the same four roles."""
    refs: list[_Reference] = []
    for last in _PATHOLOGISTS:
        for row, role in enumerate(_OTHER_ROLES, last.row - len(_OTHER_ROLES)):
            if last.jurisdiction == "QLD":
                ref = _Reference(
                    row,
                    last.jurisdiction,
                    "allowance_table",
                    Fraction(1826),
                    f"{_QLD_SCOPE[role]} Verify practitioner or dental officer "
                    "coverage, the dated C42 category, unit, hours, service and "
                    "protected amount. A matching figure alone cannot establish these.",
                    (_HPDO3, _C42_2022),
                    role,
                )
            else:
                evidence, editions = _zero_review(last.jurisdiction, role)
                ref = _Reference(
                    row,
                    last.jurisdiction,
                    "recorded_zero",
                    None,
                    evidence,
                    editions,
                    role,
                )
            refs.append(ref)
        refs.append(last)
    return tuple(refs)


def _comparison(ref: _Reference, amount: Fraction) -> dict[str, str | None]:
    if ref.amount is None:
        if amount:
            msg = f"Expected recorded zero at R{ref.row}"
            raise ValueError(msg)
        return {
            "comparison": "unassessed",
            "reference_unit": None,
            "difference_aud": None,
        }
    if ref.basis == "allowance_table":
        return {
            "comparison": "same_number" if ref.amount == amount else "different_number",
            "reference_unit": None,
            "difference_aud": None,
        }
    return {
        "comparison": "equal" if amount == ref.amount else "different",
        "reference_unit": "AUD/year",
        "difference_aud": f"{amount - ref.amount:.2f}",
    }


def review_development(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> list[dict[str, object]]:
    """Return one comparison per historical cell, irrespective of edition count."""
    return _review_rows(catalog, sources, _references())


def _review_rows(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
    references: tuple[_Reference, ...],
) -> list[dict[str, object]]:
    if catalog.sha256 != load_candidate_profile().workbook_sha256:
        msg = "Development comparison requires the reviewed workbook"
        raise ValueError(msg)
    held = {
        (s.jurisdiction, s.source_id, s.sha256)
        for s in sources.records
        if s.holding == "held" and s.authority == "primary"
    }
    cells = {
        c.coordinate: c.value
        for sheet in catalog.sheets
        if sheet.name == LABOUR_PRICES_SHEET
        for c in sheet.cells
    }
    results: list[dict[str, object]] = []
    for ref in references:
        address = f"R{ref.row}"
        if any(
            (ref.jurisdiction, s.source_id, s.sha256) not in held for s in ref.sources
        ):
            msg = f"{address} requires the reviewed primary sources"
            raise ValueError(msg)
        raw = cells.get(address)
        if (
            cells.get(f"A{ref.row}") != ref.jurisdiction
            or cells.get(f"B{ref.row}") != ref.personnel
            or isinstance(raw, bool)
            or not isinstance(raw, int | float)
        ):
            msg = f"Expected a numeric {ref.personnel} development input at {address}"
            raise ValueError(msg)
        amount = Fraction(str(raw))
        if (amount * 100).denominator != 1:
            msg = f"Expected whole cents at {address}"
            raise ValueError(msg)
        results.append(
            {
                "sheet": LABOUR_PRICES_SHEET,
                "cell": address,
                "jurisdiction": ref.jurisdiction,
                "basis": ref.basis,
                "unit": "AUD/year",
                "workbook_aud": f"{amount:.2f}",
                "personnel": ref.personnel,
                "reference_aud": None if ref.amount is None else f"{ref.amount:.2f}",
                **_comparison(ref, amount),
                "applicability": "unresolved",
                "default_costing": "excluded",
                "evidence_needed": ref.evidence_needed,
                "sources": [asdict(s) for s in ref.sources],
            },
        )
    return results


class _DevelopmentClaims(QuoteModel):
    """One historical comparison window with independently reviewed balances."""

    starts_on: date
    ends_on: date
    reviewed_on: date
    applicability_evidence: str
    carry: NonnegativeQuantity
    prior_use: NonnegativeQuantity
    claims: tuple[ReimbursementClaim, ...]


class SAConsultantClaims(_DevelopmentClaims):
    """R14, eligible non-casual consultant on a stable appointment."""

    nominal_half_days: NonnegativeQuantity


class _DeviceClaims(_DevelopmentClaims):
    """The device component of prior use must already be in overall prior use."""

    device_prior_use: NonnegativeQuantity
    device_claim_ids: tuple[str, ...]

    def device_limit(self, cap: Fraction) -> ReimbursementSubcap:
        """Restrict only the explicitly reviewed subset of approved claims."""
        if self.device_prior_use > self.prior_use:
            msg = "Include previous device costs in overall prior use"
            raise ValueError(msg)
        return ReimbursementSubcap(
            subcap_id="device",
            cap=cap,
            prior_use=self.device_prior_use,
            claim_ids=self.device_claim_ids,
            applicability_evidence=self.applicability_evidence,
        )


class VicSpecialistClaims(_DeviceClaims):
    """R8, usual full-time or fractional benchmark with no device carry."""

    weekly_hours: NonnegativeQuantity


class NSWLevelOneClaims(_DeviceClaims):
    """R20, approved Level 1 funding with one active device allocation."""

    employment_fraction: NonnegativeQuantity
    device_carry: NonnegativeQuantity


type _Claims = SAConsultantClaims | VicSpecialistClaims | NSWLevelOneClaims


@dataclass(frozen=True)
class DevelopmentComparison:
    """Keep annual credit, available funds, actual claim costs and R cells distinct."""

    scenario: _Claims
    reference: dict[str, object]
    annual_credit: Fraction
    ledger: ReimbursementLedger


def _limits(
    case: _Claims,
) -> tuple[str, Fraction, Fraction, tuple[ReimbursementSubcap, ...]]:
    """Select historical comparisons only. Each window must keep one balance."""
    carry = Fraction(case.carry)
    if isinstance(case, SAConsultantClaims):
        annual, ceiling = sa_consultant_development_caps(case.nominal_half_days)
        if annual + carry > ceiling:
            msg = "SA carry exceeds the two-year limit"
            raise ValueError(msg)
        return "R14", annual, annual + carry, ()
    if isinstance(case, VicSpecialistClaims):
        full = vic_specialist_cme_annual_cap(date(2022, 3, 1))
        share = Fraction(case.weekly_hours) / 35
        if not 0 < share <= 1:
            msg = "Use positive contracted hours up to 35"
            raise ValueError(msg)
        annual = full * share
        if annual + carry > 2 * full:
            msg = "Victorian carry exceeds two full-time years"
            raise ValueError(msg)
        return "R8", annual, annual + carry, (case.device_limit(5000 * share),)

    full = _NSW_FULL_CREDIT
    annual = nsw_level_one_tesl_funding(full, Fraction(case.employment_fraction))
    available = nsw_level_one_tesl_available_funding(
        annual,
        carry,
        accumulation_ceiling=2 * full,
    )
    credit = Fraction(2338)
    device = credit + Fraction(case.device_carry)
    if device > 3 * credit:
        msg = "NSW device balance exceeds three annual allocations"
        raise ValueError(msg)
    return "R20", annual, available, (case.device_limit(device),)


def cost_development_claims(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
    scenario: _Claims,
) -> DevelopmentComparison:
    """Compare reviewed 2022-23 expenses without assuming the annual amount was paid."""
    case = type(scenario).model_validate(dict(scenario))
    cell, annual, cap, subcaps = _limits(case)
    # Limit the comparison to the historical accounting year and the retained
    # agreement start. SA uses the April anniversary scenario, not a new uplift.
    first, last = {
        "R8": (date(2022, 11, 3), date(2023, 7, 1)),
        "R14": (date(2022, 4, 14), date(2023, 4, 14)),
        "R20": (date(2022, 7, 1), date(2023, 7, 1)),
    }[cell]
    if case.starts_on < first or case.ends_on > last:
        msg = "Keep expenses in the reviewed historical window"
        raise ValueError(msg)
    ref = next(r for r in _PATHOLOGISTS if f"R{r.row}" == cell)
    (row,) = _review_rows(catalog, sources, (ref,))
    by_id = {s.source_id: s for s in sources.records}
    for edition in ref.sources:
        source = by_id[edition.source_id]
        source.require_published_by(case.reviewed_on)
        source.require_retrieved_by(case.reviewed_on)
    if len({c.claim_id.strip() for c in case.claims}) != len(case.claims):
        msg = "Reject duplicate expense identities"
        raise ValueError(msg)
    if any(
        c.sa_salaried_2021 is not None or c.health_2026 is not None for c in case.claims
    ):
        msg = "Keep other instruments separate from development claims"
        raise ValueError(msg)
    period = ReimbursementPeriod(
        currency="AUD",
        starts_on=case.starts_on,
        ends_on=case.ends_on,
        cap=cap,
        prior_use=case.prior_use,
        applicability_evidence=case.applicability_evidence,
        claims=case.claims,
        subcaps=subcaps,
    )
    return DevelopmentComparison(case, row, annual, build_reimbursement_ledger(period))
