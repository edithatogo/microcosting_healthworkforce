# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Test traceable table segmentation without inferring spreadsheet semantics."""

from dataclasses import replace
from typing import cast
lazy from pathlib import Path

import openpyxl
import pytest

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_tables import (
    ColumnMeaning,
    ExtractedTable,
    IndexedTableRow,
    TableDefinition,
    extract_tables,
    extract_vehicle_opening_amounts,
    index_table_rows,
)
from tests.checks import assert_that


def test_tables_preserve_cells_units_and_unknown_disposition(tmp_path: Path) -> None:
    """Split stacked tables while keeping original coordinates and explicit units."""
    path = tmp_path / "tables.xlsx"
    book = openpyxl.Workbook()
    sheet = book["Sheet"]
    sheet.title = "Components"
    sheet.append(["role", "percentage"])
    sheet.append(["nurse", 120])
    sheet.append(["role", "percentage"])
    sheet.append(["nurse", 0.2])
    book.create_sheet("Empty")
    book.save(path)
    book.close()
    catalog = read_workbook_catalog(path)
    definitions = (
        TableDefinition(
            "dollars",
            "Components",
            "A1:B2",
            "archive",
            "cost",
            (ColumnMeaning("B", "component", "AUD", "value"),),
        ),
        TableDefinition(
            "shares",
            "Components",
            "A3:B4",
            "archive",
            "share",
            (ColumnMeaning("B", "component", "fraction", "value"),),
        ),
    )
    result = extract_tables(catalog, definitions)
    assert_that(result.unassigned == ())
    assert_that(result.empty_sheets == ("Empty",))
    assert_that(result.tables[0].cells[1].unit == "AUD")
    assert_that(result.tables[1].cells[-1].unit == "fraction")
    assert_that(result.tables[1].cells[-1].coordinate == "B4")
    assert_that(result.tables[0].cells[0].unit is None)


def test_overlapping_or_unmatched_definitions_fail(tmp_path: Path) -> None:
    """A source cell cannot be silently assigned twice or to an unknown sheet."""
    path = tmp_path / "book.xlsx"
    book = openpyxl.Workbook()
    sheet = book["Sheet"]
    sheet["A1"] = "hello"
    book.save(path)
    book.close()
    catalog = read_workbook_catalog(path)
    first = TableDefinition("a", "Sheet", "A1:A1", "candidate", "unknown")
    second = TableDefinition("b", "Sheet", "A1:B2", "candidate", "unknown")
    with pytest.raises(ValueError, match="overlap"):
        extract_tables(catalog, (first, second))
    missing = TableDefinition("c", "missing", "A1:A1", "candidate", "unknown")
    with pytest.raises(ValueError, match="sheet"):
        extract_tables(catalog, (missing,))


def test_identity_index_retains_cells_and_rejects_ambiguous_keys(
    tmp_path: Path,
) -> None:
    """Index explicit literal identities without converting formulas or errors."""
    path = tmp_path / "identities.xlsx"
    book = openpyxl.Workbook()
    sheet = book["Sheet"]
    sheet.append(["place", "role", "value"])
    sheet.append(["NSW", "nurse", "=1/0"])
    sheet.append(["QLD", "nurse", "#DIV/0!"])
    sheet.append(["VIC", "nurse", None])
    book.save(path)
    book.close()
    definition = TableDefinition(
        "example",
        "Sheet",
        "A1:C4",
        "archived_candidate",
        "Synthetic identity table",
        (
            ColumnMeaning("A", "place", None, "identity"),
            ColumnMeaning("B", "role", None, "identity"),
            ColumnMeaning("C", "value", "AUD", "historical_reference"),
        ),
        (1,),
    )
    (table,) = extract_tables(read_workbook_catalog(path), (definition,)).tables
    rows = index_table_rows(table)
    expected_rows, identity_cells = 3, 2
    assert_that(len(rows) == expected_rows)
    assert_that(rows[("NSW", "nurse")].cells[-1].source.value == "=1/0")
    assert_that(rows[("NSW", "nurse")].cells[-1].source.cached is None)
    assert_that(rows[("QLD", "nurse")].cells[-1].source.excel_type == "e")
    assert_that(len(rows[("VIC", "nurse")].cells) == identity_cells)
    shuffled = index_table_rows(replace(table, cells=tuple(reversed(table.cells))))
    assert_that(
        [cell.coordinate for cell in shuffled[("NSW", "nurse")].cells]
        == ["A2", "B2", "C2"],
    )
    with pytest.raises(TypeError):
        cast("dict[tuple[str, ...], IndexedTableRow]", rows)[("NSW", "nurse")] = rows[
            ("NSW", "nurse")
        ]

    def changed(coordinate: str, value: str, excel_type: str = "s") -> ExtractedTable:
        return replace(
            table,
            cells=tuple(
                replace(
                    cell,
                    source=replace(cell.source, value=value, excel_type=excel_type),
                )
                if cell.coordinate == coordinate
                else cell
                for cell in table.cells
            ),
        )

    padded = index_table_rows(changed("A3", " QLD "))
    assert_that((" QLD ", "nurse") in padded)
    with pytest.raises(ValueError, match="Duplicate"):
        index_table_rows(changed("A3", " NSW "))
    with pytest.raises(ValueError, match="Duplicate"):
        index_table_rows(changed("A3", "nsw"))
    with pytest.raises(ValueError, match="row identity"):
        index_table_rows(changed("A3", "=A2", "f"))
    missing = replace(
        table,
        cells=tuple(cell for cell in table.cells if cell.coordinate != "B3"),
    )
    with pytest.raises(ValueError, match="row identity"):
        index_table_rows(missing)
    no_identity = replace(definition, columns=(definition.columns[-1],))
    with pytest.raises(ValueError, match="identity columns"):
        index_table_rows(replace(table, definition=no_identity))
    wrong_source = replace(
        table,
        cells=(replace(table.cells[0], table_id="other"), *table.cells[1:]),
    )
    with pytest.raises(ValueError, match="provenance"):
        index_table_rows(wrong_source)


def test_vehicle_opening_lookup_preserves_blank_amount(tmp_path: Path) -> None:
    """Distinguish a matched blank, numeric zero and a missing key."""
    path = tmp_path / "vehicle.xlsx"
    book = openpyxl.Workbook()
    sheet = book["Sheet"]
    sheet.title = "MV Allowance"
    for row in range(2, 26):
        sheet[f"C{row}"] = f"key-{row}"
    sheet["D3"] = 0
    book.save(path)

    amounts = extract_vehicle_opening_amounts(read_workbook_catalog(path))
    assert_that("key-2" in amounts and amounts["key-2"] is None)
    assert_that(amounts["key-3"] == 0)
    assert_that("unknown" not in amounts)
    sheet["C25"] = "key-2"
    book.save(path)
    book.close()
    with pytest.raises(ValueError, match="duplicate vehicle lookup key"):
        extract_vehicle_opening_amounts(read_workbook_catalog(path))
