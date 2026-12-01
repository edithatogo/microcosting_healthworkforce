# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise the reviewed legacy worksheet mapping against original cells."""

from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

import microcosting_healthworkforce.workbook_component_mapping as component_mapping
from microcosting_healthworkforce.workbook_catalog import (
    CellRecord,
    WorkbookCatalog,
    read_workbook_catalog,
)
from microcosting_healthworkforce.workbook_component_mapping import (
    ComponentRecord,
    ComponentRecords,
    component_table_definitions,
    extract_component_records,
)
from microcosting_healthworkforce.workbook_tables import (
    ColumnMeaning,
    TableDefinition,
    extract_tables,
)
from tests.checks import assert_that


def test_component_mapping_preserves_numeric_and_display_distinction() -> None:
    """Separate historical amounts and shares from formatted aggregate text."""
    path = Path("data/Labour Model - v3, 20240328.xlsx")
    catalog = read_workbook_catalog(path)
    result = extract_tables(catalog, component_table_definitions(catalog.sha256))
    cells = {cell.coordinate: cell for table in result.tables for cell in table.cells}
    expected_populated_cells = 870
    assert_that(len(cells) == expected_populated_cells)
    assert_that(cells["C3"].unit == "AUD/year")
    assert_that(cells["C35"].unit == "fraction")
    assert_that(cells["C28"].role == "display_text")
    assert_that(cells["C60"].role == "display_text")
    assert_that(cells["C28"].unit is None)
    assert_that(cells["C2"].role is None)
    assert_that(cells["I3"].column_name == "professional_development")


def test_component_mapping_rejects_unreviewed_workbook() -> None:
    """Do not apply a reviewed coordinate mapping to different bytes."""
    with pytest.raises(ValueError, match="SHA-256"):
        component_table_definitions("0" * 64)


def test_component_records_preserve_identity_values_and_cell_lineage() -> None:
    """Keep amounts, shares and formatted summaries as separate archived rows."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    result = extract_component_records(catalog)
    assert_that(result.workbook_sha256 == catalog.sha256)
    expected_rows = 60
    assert_that(len(result.records) == expected_rows)
    mutable = dict(result.records)
    frozen = ComponentRecords(result.workbook_sha256, mutable)
    mutable.clear()
    assert_that(len(frozen.records) == expected_rows)
    with pytest.raises(TypeError):
        cast("dict[tuple[str, str, str], ComponentRecord]", result.records)[
            ("component_dollars", "NSW", "Lab technician")
        ] = result.records[("component_dollars", "NSW", "Lab technician")]
    keys = result.records.keys()
    assert_that(
        {(place, role) for table, place, role in keys if table == "component_dollars"}
        == {
            (place, role) for table, place, role in keys if table == "component_shares"
        },
    )
    assert_that(
        {
            (place, role)
            for table, place, role in keys
            if table == "component_dollar_display"
        }
        == {
            (place, role)
            for table, place, role in keys
            if table == "component_share_display"
        },
    )

    amount = result.records[("component_dollars", "NSW", "Lab technician")]
    share = result.records[("component_shares", "NSW", "Lab technician")]
    display = result.records[("component_dollar_display", "ALL", "Lab technician")]
    assert_that(amount.definition.status == "archived_candidate")
    assert_that(amount.identity_cells[0].coordinate == "A3")
    assert_that(amount.identity_cells[1].coordinate == "B3")
    assert_that(amount.components[0].coordinate == "C3")
    assert_that(amount.components[0].unit == "AUD/year")
    assert_that(share.components[0].coordinate == "C35")
    assert_that(share.components[0].unit == "fraction")
    assert_that(display.components[0].coordinate == "C28")
    assert_that(display.components[0].role == "display_text")
    assert_that(display.components[0].unit is None)

    tables = extract_tables(catalog, component_table_definitions(catalog.sha256))
    expected = {
        (table.definition.table_id, cell.coordinate): cell
        for table in tables.tables
        for cell in table.cells
        if cell.source.row not in table.definition.header_rows
    }
    actual = {
        (record.definition.table_id, cell.coordinate): cell
        for record in result.records.values()
        for cell in (*record.identity_cells, *record.components)
    }
    expected_cells = 840
    assert_that(len(actual) == expected_cells)
    assert_that(actual == expected)


def test_component_records_reject_missing_or_duplicate_identities() -> None:
    """Do not silently drop incomplete rows or overwrite an existing key."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    sheet = next(item for item in catalog.sheets if item.name == "Components $ and %")

    def changed_catalog(cells: tuple[CellRecord, ...]) -> WorkbookCatalog:
        changed = replace(sheet, cells=cells)
        return replace(
            catalog,
            sheets=tuple(
                changed if item.name == sheet.name else item for item in catalog.sheets
            ),
        )

    missing = tuple(cell for cell in sheet.cells if cell.coordinate != "C3")
    with pytest.raises(ValueError, match="Incomplete"):
        extract_component_records(changed_catalog(missing))
    original = {cell.coordinate: cell for cell in sheet.cells}
    duplicated = tuple(
        replace(cell, value=original["B3"].value, cached=original["B3"].cached)
        if cell.coordinate == "B4"
        else cell
        for cell in sheet.cells
    )
    with pytest.raises(ValueError, match="Duplicate"):
        extract_component_records(changed_catalog(duplicated))

    padded = tuple(
        replace(cell, value=" Lab technician ", cached=" Lab technician ")
        if cell.coordinate == "B4"
        else cell
        for cell in sheet.cells
    )
    with pytest.raises(ValueError, match="row identity"):
        extract_component_records(changed_catalog(padded))
    padded_unique = tuple(
        replace(cell, value=" Medical scientist ", cached=" Medical scientist ")
        if cell.coordinate == "B4"
        else cell
        for cell in sheet.cells
    )
    with pytest.raises(ValueError, match="component row identity"):
        extract_component_records(changed_catalog(padded_unique))
    case_duplicate = tuple(
        replace(cell, value="LAB TECHNICIAN", cached="LAB TECHNICIAN")
        if cell.coordinate == "B4"
        else cell
        for cell in sheet.cells
    )
    with pytest.raises(ValueError, match="Duplicate"):
        extract_component_records(changed_catalog(case_duplicate))

    errored = tuple(
        replace(
            cell,
            value="#DIV/0!",
            cached="#DIV/0!",
            excel_type="e",
            cached_type="e",
        )
        if cell.coordinate == "C3"
        else cell
        for cell in sheet.cells
    )
    with pytest.raises(ValueError, match="Invalid component value"):
        extract_component_records(changed_catalog(errored))
    changed_display = tuple(
        replace(cell, value=1, cached=1, excel_type="n", cached_type="n")
        if cell.coordinate == "C28"
        else cell
        for cell in sheet.cells
    )
    with pytest.raises(ValueError, match="Invalid component value"):
        extract_component_records(changed_catalog(changed_display))


def test_component_columns_follow_the_reviewed_definition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A reviewed extra column cannot disappear from an extracted row."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    definitions = component_table_definitions(catalog.sha256)
    first = definitions[0]
    extended = replace(
        first,
        area="A1:O27",
        columns=(
            *first.columns,
            ColumnMeaning("O", "synthetic_extra", "AUD/year", "historical_component"),
        ),
    )

    def extended_definitions(_sha: str) -> tuple[TableDefinition, ...]:
        return (extended, *definitions[1:])

    monkeypatch.setattr(
        component_mapping,
        "component_table_definitions",
        extended_definitions,
    )
    sheet = next(item for item in catalog.sheets if item.name == first.sheet)
    source_column, first_row, last_row = 3, 3, 27
    extras = tuple(
        replace(cell, coordinate=f"O{cell.row}", column=15)
        for cell in sheet.cells
        if cell.column == source_column and first_row <= cell.row <= last_row
    )
    changed = replace(sheet, cells=(*sheet.cells, *extras))
    changed_catalog = replace(
        catalog,
        sheets=tuple(
            changed if item.name == sheet.name else item for item in catalog.sheets
        ),
    )
    result = extract_component_records(changed_catalog)
    row = result.records[("component_dollars", "NSW", "Lab technician")]
    assert_that(row.components[-1].coordinate == "O3")
    assert_that(row.components[-1].column_name == "synthetic_extra")
