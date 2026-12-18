# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare historical annual inputs with published limits, funding and pay."""

from dataclasses import asdict, dataclass
from datetime import date
from fractions import Fraction
from typing import Literal

from microcosting_healthworkforce.config import LABOUR_PRICES_SHEET
from microcosting_healthworkforce.reimbursement import (
    sa_consultant_development_caps,
    vic_specialist_cme_annual_cap,
)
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
        Fraction(38000),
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
                ref = _Reference(
                    row,
                    last.jurisdiction,
                    "recorded_zero",
                    None,
                    "Distinguish genuine zero, missing input and ineligibility "
                    "using the original record and applicable terms.",
                    (),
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
    for ref in _references():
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
