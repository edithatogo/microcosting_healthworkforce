# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare modeled projections with separately retained workbook caches."""

from pathlib import Path

import polars as pl
import pytest
from openpyxl import Workbook

from microcosting_healthworkforce.formula_engine import load_formulas
from microcosting_healthworkforce.workbook_projection_audit import (
    audit_projection,
    compare_projection_rows,
    recompute_endpoint_costs,
)
from tests.checks import assert_that


def test_projection_comparison_keeps_address_errors_and_missing_values() -> None:
    """A cache error or blank is not a numeric zero or a passing comparison."""
    book = Workbook()
    sheet = book.create_sheet("test")
    sheet["A4"], sheet["B4"] = "VIC", "Lab technician"
    model: dict[str, object] = {
        "Jurisdiction": "VIC",
        "Personnel type": "Lab technician",
    }
    for year in range(5):
        for unit, offset in (("Cost", 25), ("Hourly", 28)):
            for index, tier in enumerate(("LL", "Mid", "UL")):
                value = float(100 + 10 * year + index + (50 if unit == "Hourly" else 0))
                model[f"Calculated_{unit}_{tier}_Y{year}"] = value
                sheet.cell(row=4, column=offset + 9 * year + index, value=value)
    sheet["Z4"] = "#DIV/0!"
    sheet["AA4"] = None
    sheet["AB4"] = 999.0
    sheet["AI4"] = 111.0 + 1e-11
    records = compare_projection_rows(sheet, pl.DataFrame([model]))
    by_address = {record.coordinate: record for record in records}
    expected_cells = 30
    assert_that(len(records) == expected_cells)
    assert_that(by_address["Y4"].status == "exact")
    assert_that(by_address["Z4"].status == "excel_error")
    assert_that(by_address["Z4"].historical_value == "#DIV/0!")
    assert_that(by_address["AA4"].status == "missing_cache")
    assert_that(by_address["AB4"].status == "different")
    assert_that(by_address["AI4"].year == 1)
    assert_that(by_address["AI4"].status == "within_tolerance")
    book.close()


def test_endpoint_costs_reuse_the_midpoint_formula_without_cached_costs() -> None:
    """Synthetic endpoint salaries of 100 and 300 give costs of 210 and 610."""
    formula_path = Path(__file__).resolve().parent.parent / "data" / "formulas.json"
    document = load_formulas(str(formula_path))
    frame = pl.DataFrame(
        {
            "Base Salary_LL": [100.0],
            "Base Salary_Mid-point": [200.0],
            "Base Salary_UL": [300.0],
            "Base Salary + Costs_LL": [9999.0],
            "Base Salary + Costs_UL": [8888.0],
            "Grade(s)_Superannuation Rate (%)": [0.0],
            "Grade(s)_Average Penalties %": [0.0],
            "Grade(s)_Public Holiday Penalty %": [0.0],
            "Grade(s)_Private Practice Loading %": [0.0],
            "Grade(s)_Attraction and Retention Allowance %": [0.0],
            "Grade(s)_Sick Leave %": [0.0],
            "Grade(s)_Professional Development Allowance ($)": [10.0],
            "Grade(s)_Annual Leave Entitlement (Weeks)": [0.0],
            "Grade(s)_Annual Leave Loading (%)": [0.0],
            "Grade(s)_Average productive time (%)": [1.0],
            "Grade(s)_Hours per week": [40.0],
        },
    )
    result = recompute_endpoint_costs(frame, document)
    expected_lower, expected_upper, original_cache = 210.0, 610.0, 9999.0
    assert_that(result["Base Salary + Costs_LL"][0] == expected_lower)
    assert_that(result["Base Salary + Costs_UL"][0] == expected_upper)
    assert_that(frame["Base Salary + Costs_LL"][0] == original_cache)


def test_projection_comparison_rejects_misaligned_identities() -> None:
    """A row cannot be compared against another jurisdiction or occupation."""
    book = Workbook()
    sheet = book.create_sheet("test")
    sheet["A4"], sheet["B4"] = "VIC", "Lab technician"
    frame = pl.DataFrame(
        {"Jurisdiction": ["NSW"], "Personnel type": ["Lab technician"]},
    )
    with pytest.raises(ValueError, match="identit"):
        compare_projection_rows(sheet, frame)
    book.close()


def test_projection_comparison_rejects_empty_or_incomplete_rows() -> None:
    """No compared rows and a partial identity cannot report successful parity."""
    book = Workbook()
    sheet = book.create_sheet("test")
    frame = pl.DataFrame({"Jurisdiction": [], "Personnel type": []})
    with pytest.raises(ValueError, match="nonempty"):
        compare_projection_rows(sheet, frame)
    sheet["A4"] = "VIC"
    with pytest.raises(ValueError, match="incomplete identity"):
        compare_projection_rows(sheet, frame)
    book.close()


def test_projection_audit_rejects_a_different_workbook(tmp_path: Path) -> None:
    """A different edition cannot inherit the retained cache's provenance."""
    book = Workbook()
    book.create_sheet("Labour - Prices")
    path = tmp_path / "other.xlsx"
    book.save(path)
    book.close()
    with pytest.raises(ValueError, match="SHA-256"):
        audit_projection(path, path, tmp_path / "unused.json")
