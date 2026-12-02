# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check DSA workbook formula lineage and retained cache outcomes."""

from dataclasses import replace
lazy from pathlib import Path

import pytest
from openpyxl import Workbook

from microcosting_healthworkforce.workbook_catalog import (
    WorkbookCatalog,
    read_workbook_catalog,
)
from microcosting_healthworkforce.workbook_dsa_replay import SHEET, compare_dsa_costs
from microcosting_healthworkforce.workbook_tables import ColumnMeaning, TableDefinition
from tests.checks import assert_that

DEFINITIONS = (
    TableDefinition(
        "dsa-costs",
        SHEET,
        "AZ34:CZ34",
        "archived_candidate",
        "Synthetic DSA replay",
        (
            ColumnMeaning(
                "AZ",
                "base_case_hourly_upper",
                "AUD/hour",
                "archived_sensitivity_bound",
            ),
            ColumnMeaning(
                "CW",
                "annual_leave_lower_annual_cost",
                "AUD/year",
                "archived_sensitivity_scenario",
            ),
            ColumnMeaning(
                "CZ",
                "annual_leave_lower_hourly_cost",
                "AUD/hour",
                "archived_sensitivity_scenario",
            ),
        ),
    ),
)


def _catalog(tmp_path: Path, annual_formula: str) -> WorkbookCatalog:
    workbook = Workbook()
    sheet = workbook.active
    if sheet is None:
        msg = "Fixture requires an active sheet"
        raise AssertionError(msg)
    sheet.title = SHEET
    sheet["A34"] = "ALL"
    sheet["B34"] = "Example role"
    sheet["AB34"] = 2
    sheet["AZ34"] = 12
    sheet["AK39"] = 0
    sheet["CW34"] = annual_formula
    sheet["CZ34"] = "=CW34/$AB34"
    path = tmp_path / "synthetic.xlsx"
    workbook.save(path)
    workbook.close()
    return read_workbook_catalog(path, sheet_names=(SHEET,))


def test_hourly_replay_uses_recomputed_annual_and_preserves_excel_error(
    tmp_path: Path,
) -> None:
    """Only the verified absent operand can take Excel's arithmetic zero."""
    current = _catalog(tmp_path, "=($AZ34+$AK34)/2")
    sheet = current.sheets[0]
    historical = replace(
        current,
        sheets=(
            replace(
                sheet,
                cells=tuple(
                    replace(cell, cached="#DIV/0!", cached_type="e")
                    if cell.coordinate == "CW34"
                    else replace(cell, cached=3, cached_type="n")
                    if cell.coordinate == "CZ34"
                    else cell
                    for cell in sheet.cells
                ),
            ),
        ),
    )
    audit = compare_dsa_costs(current, historical, DEFINITIONS)
    annual, hourly = audit.comparisons
    expected_annual, expected_hourly = 6, 3
    assert_that(annual.coordinate == "CW34" and annual.model_value == expected_annual)
    assert_that(annual.blank_inputs == ("AK34",))
    assert_that(annual.historical_value == "#DIV/0!" and annual.status == "excel_error")
    assert_that(hourly.input_cells == ("CW34", "AB34"))
    assert_that(hourly.model_value == expected_hourly and hourly.status == "exact")
    assert_that(audit.delivered_missing_caches == len(audit.comparisons))
    assert_that(audit.statuses == {"excel_error": 1, "exact": 1})


@pytest.mark.parametrize(
    ("formula", "message"),
    [
        ("=AZ34+AK39", "same-row"),
        ("=AZ34+AL34", "Missing numeric DSA input at AL34"),
        ("=AZ34+CZ34", "Calculated DSA dependency is unavailable at CZ34"),
    ],
)
def test_replay_rejects_unreviewed_formula_dependencies(
    tmp_path: Path,
    formula: str,
    message: str,
) -> None:
    """Changed or omitted inputs cannot be substituted from historical outputs."""
    current = _catalog(tmp_path, formula)
    with pytest.raises(ValueError, match=message):
        compare_dsa_costs(current, current, DEFINITIONS)
