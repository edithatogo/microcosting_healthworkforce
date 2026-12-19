# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reproduce the five-state salary comparison without selecting an entitlement."""

import re
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from typing import TYPE_CHECKING, Literal

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.config import LABOUR_PRICES_SHEET
from microcosting_healthworkforce.workbook_profile import (
    PRICE_ROLES,
    load_candidate_profile,
)
from microcosting_healthworkforce.workbook_weight_mapping import (
    compare_enrolment_weight_literals,
)

if TYPE_CHECKING:
    from microcosting_healthworkforce.condition_candidates import PublishedWageCandidate
    from microcosting_healthworkforce.source_registry import SourceRegistry
    from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog

HISTORICAL_WAGES = "conductor/reviews/workforce-historical-wage-source-rates.json"
HISTORICAL_WAGES_SHA256 = (
    "1fddb51235bea480f610b8c7d7f345bd92216a9954a2390d5e1a034eb1eec5fa"
)
_WEEKS = 52


@dataclass(frozen=True)
class SalaryComparison:
    """One dated wage and its signed annual difference from a workbook cell."""

    candidate_id: str
    classification: str
    source_id: str
    source_sha256: str
    citation: str
    trigger_on: str
    date_basis: str
    unit: str
    published_aud: str
    annual_aud: str
    difference_aud: str


@dataclass(frozen=True)
class SalaryEndpoint:
    """Keep the reviewed selection even when an alternative is closer."""

    cell: str
    workbook_aud: str
    selected: SalaryComparison
    alternatives: tuple[SalaryComparison, ...]


@dataclass(frozen=True)
class SalaryRow:
    """Two comparisons and their direct source dependencies."""

    jurisdiction: str
    personnel: str
    lower: SalaryEndpoint
    upper: SalaryEndpoint
    source_ids: tuple[str, ...]
    evidence_needed: str
    applicability: Literal["unresolved"] = "unresolved"


# In each endpoint list, the first ID reproduces the retained comparison.
# Use the historical IDs even when grades or amounts coincide.
_HS5 = ("vic-hpa-hs5-2022-07-01",)
_HS7 = ("vic-hpa-hs7-2022-07-01",)
_PRO_LOW = (
    "qld-2022-general-professional-l2-1",
    "qld-2022-general-professional-l2-1-2023-03-01",
)
_PRO_HIGH = (
    "qld-2022-general-professional-l6-4",
    "qld-2022-general-professional-l6-4-2023-03-01",
)
_ENTRY = ("wa-pacts-g1-2-1-2022-07-01",)


@dataclass(frozen=True)
class _Pair:
    lower: tuple[str, ...]
    upper: tuple[str, ...]
    review: str


_PAIRS = {
    ("VIC", 4): (
        _Pair(
            _HS5,
            _HS7,
            "Recover the technician's employer, grade and governing schedule.",
        ),
        _Pair(
            (
                "vic-mseba-rx1-2022-12-01",
                "vic-mseba-rx4-2022-12-01",
            ),
            ("vic-mseba-rz7-2022-12-01",),
            "Resolve the RX4 grade label versus the RX1 amount.",
        ),
        _Pair(
            _HS5,
            _HS7,
            "Reconcile the grade range with the separate HS5 and HS7 references.",
        ),
        _Pair(
            _HS5,
            ("vic-hpa-hs8-2022-07-01", *_HS7),
            "Recover the dated MCRI salary schedule and classification.",
        ),
        _Pair(
            ("vic-specialist-hm33-2022-03-01",),
            ("vic-specialist-hm41-2022-03-01",),
            "Confirm specialist year and private practice terms.",
        ),
    ),
    ("SA", 10): (
        _Pair(
            (
                "sa-tgo0-adult-5-2022-08-01",
                "sa-tgo1-adult-1-2022-08-01",
            ),
            (
                "sa-tgo3-3-2022-08-01",
                "sa-tgo5-3-2022-08-01",
            ),
            "Confirm the technical grades and the original wage column.",
        ),
        _Pair(
            ("sa-mes1-degree-3-2022-08-01",),
            (
                "sa-mes4-scientific-excellence-2022-08-01",
                "sa-mes5-scientific-excellence-2022-08-01",
            ),
            "Confirm the scientist grade and scientific excellence criteria.",
        ),
        _Pair(
            ("sa-aso2-1-2022-08-01",),
            ("sa-aso3-3-2022-08-01",),
            "Confirm the administrative stream and increase date.",
        ),
        _Pair(
            ("sa-po1-degree-3-2022-08-01",),
            ("sa-po4-4-2022-08-01",),
            "Confirm the professional stream and qualifications.",
        ),
        _Pair(
            (
                "sa-smoea-2022-sch1-step1-20220414",
                "sa-smoea-2022-sch2-step1-20220414",
            ),
            (
                "sa-smoea-2022-sch1-step9-20220414",
                "sa-smoea-2022-sch2-step9-20220414",
            ),
            "Establish the consultant schedule, step and employment basis.",
        ),
    ),
    ("NSW", 16): (
        _Pair(
            ("nsw-technical-g1-y1-2022-07-01",),
            ("nsw-senior-technical-y3-2022-07-01",),
            "Verify technical versus senior technical duties and grade.",
        ),
        _Pair(
            ("nsw-hospital-scientist-y1-2022-07-01",),
            ("nsw-senior-hospital-scientist-y8-2022-07-01",),
            "Verify the hospital scientist and senior classifications.",
        ),
        _Pair(
            (
                "nsw-admin-l1-y1-2022-07-01",
                "nsw-admin-l1-y1-2021-07-01",
            ),
            (
                "nsw-admin-l4-y2-2022-07-01",
                "nsw-admin-l4-y2-2021-07-01",
            ),
            "Recover the missing award and check the two salary years.",
        ),
        _Pair(
            ("nsw-transferred-scientific-g1-y1-2022-07-01",),
            ("nsw-transferred-scientific-g3-y3-2022-07-01",),
            "Verify transferred-staff eligibility and the earlier lower column.",
        ),
        _Pair(
            ("nsw-staff-specialist-1-2022-07-01",),
            (
                "nsw-staff-specialist-5-2022-07-01",
                "nsw-senior-staff-specialist-2022-07-01",
            ),
            "Resolve Step 5 versus the separate Senior rate.",
        ),
    ),
    ("QLD", 22): (
        _Pair(
            (
                "qld-2022-eb11-technical-l1-1",
                "qld-2022-eb11-professional-l1-1",
            ),
            (
                "qld-2022-eb11-technical-l3-4",
                "qld-2022-eb11-professional-l2-6",
            ),
            "Resolve technical versus professional stream and certification dates.",
        ),
        _Pair(
            (*_PRO_LOW, "qld-2022-hpdo-hp2-1"),
            (*_PRO_HIGH, "qld-2022-hpdo-hp3-8"),
            "Reconcile the HP grade label with the general professional rates.",
        ),
        _Pair(
            ("qld-public-eb11-administrative-l1-1",),
            ("qld-2022-eb11-administrative-l3-4",),
            "Confirm administrative classification and retrospective authority.",
        ),
        _Pair(
            _PRO_LOW,
            _PRO_HIGH,
            "Verify the applicable professional stream and wage date.",
        ),
        _Pair(
            (
                "qld-2022-medical-l18-c2-1",
                "qld-public-medical-officer-l18-mo1-1",
                "qld-2022-medical-l18-c2-1-2023-03-01",
                "qld-public-medical-officer-l18-mo1-1-2023-03-01",
            ),
            (
                "qld-2022-medical-l27-mo2-3",
                "qld-2022-medical-l29-mo4-1",
                "qld-2022-medical-l27-mo2-3-2023-03-01",
                "qld-2022-medical-l29-mo4-1-2023-03-01",
            ),
            "Resolve both L18 points, L27 versus L29 and award versus agreement.",
        ),
    ),
    ("WA", 28): (
        _Pair(
            _ENTRY,
            ("wa-pacts-g4-3-2022-07-01",),
            "Reconcile G-4.3 with the stated G1 to G3 range.",
        ),
        _Pair(
            ("wa-pacts-p1-1-2022-07-01",),
            (
                "wa-pacts-p4-2-2023-07-01",
                "wa-pacts-p4-2-2022-07-01",
            ),
            "Confirm the division and the use of two different wage years.",
        ),
        _Pair(
            _ENTRY,
            (
                "wa-pacts-g2-4-2022-07-01",
                "wa-pacts-g1-2-8-2022-07-01",
            ),
            "Resolve two grades sharing the upper amount.",
        ),
        _Pair(
            ("wa-pacts-g4-1-2022-07-01",),
            ("wa-pacts-g5-4-2022-07-01",),
            "Verify general division duties and employer.",
        ),
        _Pair(
            ("wa-medical-a-consultant-y1-2022-07-01",),
            ("wa-medical-a-consultant-y9-2022-07-01",),
            "Confirm Arrangement A election, service year and registration.",
        ),
    ),
}


def _amount(raw: object, address: str) -> Fraction:
    if isinstance(raw, int | float) and not isinstance(raw, bool):
        value = Fraction(str(raw))
    elif isinstance(raw, str) and (
        m := re.fullmatch(r"=([0-9]+(?:\.[0-9]+)?)\*52", raw)
    ):
        value = Fraction(m[1]) * _WEEKS
    else:
        msg = f"Unexpected salary value or formula at {address}"
        raise ValueError(msg)
    if value <= 0 or (value * 100).denominator != 1:
        msg = f"Expected positive salary in whole cents at {address}"
        raise ValueError(msg)
    return value


def _annual(wage: PublishedWageCandidate) -> tuple[Literal["year", "week"], Fraction]:
    # Prefer the printed annual reference to any other column in the same row.
    unit: Literal["year", "week"] = "year" if "year" in wage.amounts_aud else "week"
    published = Fraction(wage.amounts_aud[unit])
    annual = published if unit == "year" else published * _WEEKS
    return unit, annual


def _compare(wage: PublishedWageCandidate, value: Fraction) -> SalaryComparison:
    unit, annual = _annual(wage)
    published = Fraction(wage.amounts_aud[unit])
    return SalaryComparison(
        wage.candidate_id,
        wage.classification,
        wage.source_id,
        wage.source_sha256,
        wage.citation,
        wage.trigger_on.isoformat(),
        wage.date_basis,
        unit,
        f"{published:.2f}",
        f"{annual:.2f}",
        f"{annual - value:.2f}",
    )


def _endpoint(
    wages: dict[str, PublishedWageCandidate],
    ids: tuple[str, ...],
    cell: str,
    raw: object,
) -> SalaryEndpoint:
    value = _amount(raw, cell)
    first, *others = (_compare(wages[key], value) for key in ids)
    return SalaryEndpoint(cell, f"{value:.2f}", first, tuple(others))


def review_salaries(
    catalog: WorkbookCatalog,
    wage_data: bytes,
    sources: SourceRegistry,
) -> dict[str, SalaryRow]:
    """Link each D reference to its V and X comparisons, without using the cache."""
    if catalog.sha256 != load_candidate_profile().workbook_sha256:
        msg = "Salary comparison requires the reviewed workbook"
        raise ValueError(msg)
    if sha256(wage_data).hexdigest() != HISTORICAL_WAGES_SHA256:
        msg = "Expected the reviewed historical wage file"
        raise ValueError(msg)
    batch = PublishedWageCandidates.model_validate_json(wage_data)
    batch.check_sources(sources)
    wages = {w.candidate_id: w for w in batch.records}
    states = {s.source_id: s.jurisdiction for s in sources.records}
    cells = {
        c.coordinate: c.value
        for s in catalog.sheets
        if s.name == LABOUR_PRICES_SHEET
        for c in s.cells
    }
    rows: dict[str, SalaryRow] = {}
    for (state, start), pairs in _PAIRS.items():
        for n, (person, pair) in enumerate(zip(PRICE_ROLES, pairs, strict=True), start):
            if cells.get(f"A{n}") != state or cells.get(f"B{n}") != person:
                msg = f"Unexpected salary identity at row {n}"
                raise ValueError(msg)
            ids = {wages[key].source_id for key in pair.lower + pair.upper}
            if any(states[key] != state for key in ids):
                msg = f"Wrong salary source jurisdiction for row {n}"
                raise ValueError(msg)
            rows[f"{LABOUR_PRICES_SHEET}!D{n}"] = SalaryRow(
                state,
                person,
                _endpoint(wages, pair.lower, f"V{n}", cells.get(f"V{n}")),
                _endpoint(wages, pair.upper, f"X{n}", cells.get(f"X{n}")),
                tuple(sorted(ids)),
                pair.review,
            )
    return rows


@dataclass(frozen=True, order=True)
class SalaryColumn:
    """A shared source and trigger need not mean a shared classification."""

    source_id: str
    trigger_on: str
    date_basis: str


@dataclass(frozen=True)
class SalaryMatch:
    """Point back to the full published row, including its exact amounts."""

    column: SalaryColumn
    input_sha256: str
    candidate_id: str
    classification: str
    unit: str


@dataclass(frozen=True)
class SalaryMatches:
    """Exact matches per endpoint, with no inferred grade or appointment."""

    lower: tuple[SalaryMatch, ...]
    upper: tuple[SalaryMatch, ...]
    shared_columns: tuple[SalaryColumn, ...]

    @property
    def outcome(self) -> str:
        """Classify the row once, regardless of the number of matching grades."""
        if self.shared_columns:
            return "shared_column"
        if self.lower and self.upper:
            return "separate_columns"
        if self.lower:
            return "lower_only"
        return "upper_only" if self.upper else "neither"


@dataclass(frozen=True)
class SalarySearch:
    """Partition the selected records once, independent of match multiplicity."""

    annual: int
    weekly: int
    other_units: int
    other_jurisdictions: int
    rows: dict[str, SalaryMatches]


def find_salary_matches(
    salaries: dict[str, SalaryRow],
    batches: dict[str, PublishedWageCandidates],
    sources: SourceRegistry,
) -> SalarySearch:
    """Search all validated batches for same-state amounts before rounding."""
    states = {s.source_id: s.jurisdiction for s in sources.records}
    wanted = {r.jurisdiction for r in salaries.values()}
    index: dict[tuple[str, Fraction], list[SalaryMatch]] = {}
    counts = {"year": 0, "week": 0}
    other_units = other_states = 0
    for digest, batch in batches.items():
        for wage in batch.records:
            state = states[wage.source_id]
            if state not in wanted:
                other_states += 1
                continue
            if "year" not in wage.amounts_aud and "week" not in wage.amounts_aud:
                other_units += 1
                continue
            unit, amount = _annual(wage)
            counts[unit] += 1
            column = SalaryColumn(
                wage.source_id,
                wage.trigger_on.isoformat(),
                wage.date_basis,
            )
            index.setdefault((state, amount), []).append(
                SalaryMatch(
                    column,
                    digest,
                    wage.candidate_id,
                    wage.classification,
                    unit,
                ),
            )
    rows: dict[str, SalaryMatches] = {}
    for cell, row in salaries.items():
        lower, upper = (
            tuple(index.get((row.jurisdiction, Fraction(ep.workbook_aud)), ()))
            for ep in (row.lower, row.upper)
        )
        common = {m.column for m in lower} & {m.column for m in upper}
        rows[cell] = SalaryMatches(lower, upper, tuple(sorted(common)))
    return SalarySearch(counts["year"], counts["week"], other_units, other_states, rows)


def salary_match_weights(
    catalog: WorkbookCatalog,
    salaries: dict[str, SalaryRow],
    search: SalarySearch,
) -> dict[str, object]:
    """Group historical eligible persons per role without changing wage selection."""
    comparison = compare_enrolment_weight_literals(catalog)
    counts: dict[str, int] = {}
    for item in comparison.counts:
        if item.reordered is None:
            continue
        value = item.reordered.source.value
        if (
            not item.original_matches
            or not item.reordered_matches
            or type(value) is not int
        ):
            msg = "Expected the original and reordered Medicare counts to agree"
            raise ValueError(msg)
        counts[item.jurisdiction] = value

    expected = {(state, role) for state in counts for role in PRICE_ROLES}
    identities = {(row.jurisdiction, row.personnel) for row in salaries.values()}
    if (
        identities != expected
        or len(salaries) != len(expected)
        or salaries.keys() != search.rows.keys()
    ):
        msg = "Expected all five-state salary identities exactly once"
        raise ValueError(msg)
    groups: list[str] = [
        "shared_column",
        "separate_columns",
        "lower_only",
        "upper_only",
        "neither",
    ]
    totals = {role: dict.fromkeys(groups, 0) for role in PRICE_ROLES}
    outcomes = {cell: found.outcome for cell, found in search.rows.items()}
    for cell, row in salaries.items():
        totals[row.personnel][outcomes[cell]] += counts[row.jurisdiction]
    return {
        "basis": "Medicare eligible persons at 31 December 2023, Weightings!G2:G6",
        "denominator": comparison.reordered_five_state_total,
        "counts_by_state": counts,
        "outcome_by_cell": outcomes,
        "counts_by_role": totals,
    }
