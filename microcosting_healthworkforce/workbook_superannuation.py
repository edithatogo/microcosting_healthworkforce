# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare column J numerically without assigning an employer or payment date."""

from fractions import Fraction
from hashlib import sha256

from microcosting_healthworkforce.config import LABOUR_PRICES_SHEET
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.workbook_profile import (
    PRICE_ROLES,
    load_candidate_profile,
)
lazy from microcosting_healthworkforce.workbook_catalog import Scalar, WorkbookCatalog

# Reviewed edition set, including the Act, regulations and explanatory notes.
_SOURCES = "977583452c188d52d258b49ea66230e07ffbe18bf385ba673137bd753b11099c"
_BLOCKS = ((4, "VIC"), (10, "SA"), (16, "NSW"), (22, "QLD"), (28, "WA"))
# ATO tables 21 and 24. The workbook year alone cannot select a payment window.
_GENERAL = (
    ("2022-23", "2022-07-01", 1050, 60220),
    ("2023-24", "2023-07-01", 1100, 62270),
)
_QLD_BP = 1275


def _row(
    cells: dict[str, Scalar],
    row: int,
    state: str,
    role: str,
) -> dict[str, object]:
    address = f"J{row}"
    year = 2023 if address == "J5" else 2022
    qld = state == "QLD"
    expected = _QLD_BP if qld else 1050
    raw = cells.get(address)
    bp = Fraction(str(raw)) * 10000 if isinstance(raw, float) and 0 < raw < 1 else None
    if (
        cells.get(f"A{row}") != state
        or cells.get(f"B{row}") != role
        or cells.get(f"I{row}") != year
        or bp is None
        or bp != expected
    ):
        msg = f"Expected reviewed {state} {role} superannuation input at {address}"
        raise ValueError(msg)
    bp = int(bp)
    return {
        "cell": address,
        "jurisdiction": state,
        "personnel": role,
        "workbook_year": year,
        "workbook_bp": bp,
        "minus_general_bp": {fy: bp - rate for fy, _, rate, _ in _GENERAL},
        "minus_qld_example_bp": bp - _QLD_BP if qld else None,
        "applicability": "unresolved",
    }


def review_superannuation(
    catalog: WorkbookCatalog,
    raw_sources: bytes,
) -> dict[str, object]:
    """Return workbook-minus-reference basis points for the pinned 25 rows."""
    if catalog.sha256 != load_candidate_profile().workbook_sha256:
        msg = "Superannuation comparison requires the reviewed workbook"
        raise ValueError(msg)
    if sha256(raw_sources).hexdigest() != _SOURCES:
        msg = "Superannuation comparison requires the reviewed historical sources"
        raise ValueError(msg)
    sources = SourceRegistry.model_validate_json(raw_sources)
    cells: dict[str, Scalar] = {}
    for sheet in catalog.sheets:
        if sheet.name != LABOUR_PRICES_SHEET:
            continue
        for cell in sheet.cells:
            if cell.coordinate in cells:
                msg = f"Duplicate price input at {cell.coordinate}"
                raise ValueError(msg)
            cells[cell.coordinate] = cell.value
    return {
        "sheet": LABOUR_PRICES_SHEET,
        "default_costing": "excluded",
        "sources": [
            s.model_dump(mode="json", exclude_unset=True) for s in sources.records
        ],
        "general": [
            {
                "source_id": "ato-sg-tables",
                "year": fy,
                "start": start,
                "rate_bp": rate,
                "basis": "ordinary_time_earnings",
                "quarterly_cap_aud": cap,
            }
            for fy, start, rate, cap in _GENERAL
        ],
        "qld_examples": [
            {
                "source_id": "qld-deed",
                "basis": "deed_payday_salary",
                "rate_bp": _QLD_BP,
                "condition": "Non-police comprehensive accumulation with a 5% member "
                "rate. Check transition and exceptions.",
            },
            {
                "source_id": "qld-top-up",
                "basis": "prior_year_ote_total_target",
                "rate_bp": _QLD_BP,
                "condition": "Eligible one-off adjustment in 2023-24 to the total for "
                "2022-23. Credit existing contributions.",
            },
            {
                "source_id": "qld-regulation-2023",
                "basis": "regulation_period_salary",
                "rate_bp": _QLD_BP,
                "condition": "From July 2023 under schedule 1 part 1 item 5, "
                "subject to coverage and agreements.",
            },
        ],
        "rows": [
            _row(cells, row, state, role)
            for start, state in _BLOCKS
            for row, role in enumerate(PRICE_ROLES, start)
        ],
    }
