# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check historical Medicare units, denominators and original cell lineage."""

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_profile import load_candidate_profile
from microcosting_healthworkforce.workbook_tables import extract_tables
from microcosting_healthworkforce.workbook_weight_mapping import (
    compare_enrolment_weight_literals,
    weight_table_definitions,
)
from tests.checks import assert_that

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_catalog import (
        Scalar,
        SheetCatalog,
        WorkbookCatalog,
    )


def test_weight_mapping_separates_count_types_and_formulas() -> None:
    """Cover every populated source cell without inferring workforce weights."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    result = extract_tables(catalog, weight_table_definitions(catalog.sha256))
    cells = {
        (table.definition.sheet, cell.coordinate): cell
        for table in result.tables
        for cell in table.cells
    }
    expected_cells = 263
    assert_that(len(cells) == expected_cells)
    assert_that(cells[("Medicare Enrolments", "B6")].unit == "cards")
    assert_that(cells[("Medicare Enrolments", "B19")].unit == "persons")
    assert_that(cells[("Medicare Enrolments", "B22")].unit == "persons/card")
    assert_that(
        cells[("Medicare Enrolments", "B30")].role == "historical_method_change",
    )
    assert_that(cells[("Weightings", "C10")].column_name == "five_state_denominator")
    assert_that(
        cells[("Weightings", "B10")].column_name == "australian_eligible_persons",
    )
    assert_that(cells[("Weightings", "H7")].role == "formula")
    assert_that(cells[("Weightings", "H2")].unit == "fraction")


def test_weight_mapping_rejects_other_workbook_versions() -> None:
    """Never silently apply reviewed coordinates to different workbook bytes."""
    with pytest.raises(ValueError, match="SHA-256"):
        weight_table_definitions("0" * 64)


def test_method_change_person_counts_have_consistent_archival_disposition() -> None:
    """The reviewed note identifies a historical signed count, never a weight."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    targeted = extract_tables(catalog, weight_table_definitions(catalog.sha256))
    profile = load_candidate_profile()
    complete = extract_tables(catalog, profile.table_definitions(catalog.sha256))
    for extraction in (targeted, complete):
        table = next(
            t
            for t in extraction.tables
            if t.definition.sheet == "Medicare Enrolments"
            and t.definition.area == "A29:B37"
        )
        assert_that(table.definition.status == "archived_candidate")
        cells = {c.coordinate: c for c in table.cells}
        assert_that(cells["B29"].unit is None)
        for row in range(30, 38):
            cell = cells[f"B{row}"]
            assert_that(cell.unit == "persons")
            assert_that(cell.column_name == "eligible_persons_method_change")
            assert_that(cell.role == "historical_method_change")
    note = next(
        c
        for sheet in catalog.sheets
        if sheet.name == "Medicare Enrolments"
        for c in sheet.cells
        if c.coordinate == "A28"
    )
    assert_that(isinstance(note.value, str))
    assert_that("September 2005" in str(note.value))


def _with_weight_cell(
    catalog: WorkbookCatalog,
    coordinate: str,
    *,
    value: Scalar,
    excel_type: str,
) -> WorkbookCatalog:
    """Simulate a changed cell to exercise review failures and mismatches."""
    sheets: list[SheetCatalog] = []
    for sheet in catalog.sheets:
        if sheet.name == "Weightings":
            cells = tuple(
                replace(cell, value=value, excel_type=excel_type)
                if cell.coordinate == coordinate
                else cell
                for cell in sheet.cells
            )
            sheets.append(replace(sheet, cells=cells))
        else:
            sheets.append(sheet)
    return replace(catalog, sheets=tuple(sheets))


def test_historical_enrolments_match_original_and_reordered_weight_literals() -> None:
    """Compare all source addresses without claiming scientific acceptance."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    report = compare_enrolment_weight_literals(catalog)
    expected_count, expected_selected, expected_total = 9, 5, 25_542_702
    assert_that(report.workbook_sha256 == catalog.sha256)
    assert_that(len(report.counts) == expected_count)
    assert_that(all(row.original_matches for row in report.counts))
    selected = [row for row in report.counts if row.reordered is not None]
    assert_that(len(selected) == expected_selected)
    assert_that(all(row.reordered_matches for row in selected))
    assert_that(
        set(report.original_five_state_jurisdictions)
        == set(report.reordered_five_state_jurisdictions),
    )
    assert_that(
        report.original_five_state_total
        == report.reordered_five_state_total
        == expected_total,
    )
    assert_that(report.eight_state_total == report.australia_total)
    nsw = next(row for row in report.counts if row.jurisdiction == "NSW")
    assert_that(nsw.enrolment.coordinate == "B19")
    assert_that(nsw.original.coordinate == "B2")
    assert_that(nsw.reordered is not None and nsw.reordered.coordinate == "G4")
    assert_that(report.selection_formulas[0].source.value == "=B2")
    assert_that(report.original_fraction_formulas[0].source.value == "=C2/C$10")
    assert_that(
        report.reordered_fraction_formulas[0].source.value == "=G2/SUM(G$2:G$6)",
    )
    assert_that(report.denominator_formula.source.value == "=SUM(C2:C6)")
    assert_that(report.fraction_sum_formula.source.value == "=SUM(H2:H6)")


def test_weight_comparison_reports_mismatch_and_rejects_excel_error() -> None:
    """Do not hide a changed literal or coerce an Excel error into a count."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    changed = _with_weight_cell(catalog, "B2", value=1, excel_type="n")
    report = compare_enrolment_weight_literals(changed)
    nsw = next(row for row in report.counts if row.jurisdiction == "NSW")
    assert_that(not nsw.original_matches)
    assert_that(nsw.reordered_matches)
    assert_that(report.eight_state_total != report.australia_total)
    error = _with_weight_cell(catalog, "B2", value="#DIV/0!", excel_type="e")
    with pytest.raises(ValueError, match="count"):
        compare_enrolment_weight_literals(error)
    duplicate = _with_weight_cell(catalog, "F2", value="sa", excel_type="s")
    with pytest.raises(ValueError, match="Duplicate"):
        compare_enrolment_weight_literals(duplicate)
    changed_selection = _with_weight_cell(catalog, "C2", value="=B3", excel_type="f")
    with pytest.raises(ValueError, match="selection"):
        compare_enrolment_weight_literals(changed_selection)
