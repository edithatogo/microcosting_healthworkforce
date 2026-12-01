# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Segment catalogued workbook cells using explicit, reviewable table definitions."""

import re
from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType
from typing import TYPE_CHECKING, cast

from openpyxl.utils.cell import column_index_from_string, range_boundaries

if TYPE_CHECKING:
    from collections.abc import Mapping

    from microcosting_healthworkforce.workbook_catalog import (
        CellRecord,
        WorkbookCatalog,
    )


@dataclass(frozen=True)
class ColumnMeaning:
    """A reviewed column interpretation, never inferred from a display header."""

    column: str
    name: str
    unit: str | None
    role: str


@dataclass(frozen=True)
class TableDefinition:
    """One explicit rectangular table or unresolved physical region."""

    table_id: str
    sheet: str
    area: str
    status: str
    purpose: str
    columns: tuple[ColumnMeaning, ...] = ()
    header_rows: tuple[int, ...] = ()


@dataclass(frozen=True)
class TableCell:
    """One original cell and its declared column meaning, if reviewed."""

    source: CellRecord
    table_id: str
    column_name: str | None
    unit: str | None
    role: str | None

    @property
    def coordinate(self) -> str:
        """Return the unaltered workbook cell coordinate."""
        return self.source.coordinate


@dataclass(frozen=True)
class ExtractedTable:
    """An identified table retaining every assigned original cell."""

    definition: TableDefinition
    cells: tuple[TableCell, ...]


@dataclass(frozen=True)
class IndexedTableRow:
    """A source row with its identity cells and all populated cells intact."""

    row: int
    identity_cells: tuple[TableCell, ...]
    cells: tuple[TableCell, ...]
    identity_sources: tuple[CellRecord, ...] = ()


@dataclass(frozen=True)
class LinkedTableRow:
    """One indexed identity and the separate section's original row cells."""

    identity: IndexedTableRow
    value_cells: tuple[TableCell, ...]


@dataclass(frozen=True)
class TableExtraction:
    """Reconciled extraction, including uncovered cells and empty sheets."""

    workbook_sha256: str
    tables: tuple[ExtractedTable, ...]
    unassigned: tuple[tuple[str, str], ...]
    empty_sheets: tuple[str, ...]


def _columns(
    definition: TableDefinition,
    min_col: int,
    max_col: int,
) -> dict[int, ColumnMeaning]:
    result: dict[int, ColumnMeaning] = {}
    for meaning in definition.columns:
        column = column_index_from_string(meaning.column)
        if column in result or not min_col <= column <= max_col:
            msg = "Table columns must be unique and inside the range"
            raise ValueError(msg)
        result[column] = meaning
    return result


def extract_tables(
    catalog: WorkbookCatalog,
    definitions: tuple[TableDefinition, ...],
) -> TableExtraction:
    """Assign populated cells once; preserve unknowns instead of inventing units."""
    sheets = {sheet.name: sheet for sheet in catalog.sheets}
    ids: set[str] = set()
    assigned: set[tuple[str, str]] = set()
    tables: list[ExtractedTable] = []
    for definition in definitions:
        if not definition.table_id or definition.table_id in ids:
            msg = "Table identities must be nonempty and unique"
            raise ValueError(msg)
        ids.add(definition.table_id)
        if definition.sheet not in sheets:
            msg = f"Unknown sheet in table definition: {definition.sheet}"
            raise ValueError(msg)
        min_col, min_row, max_col, max_row = range_boundaries(definition.area)
        if min_col is None or min_row is None or max_col is None or max_row is None:
            msg = "Table range must have explicit finite bounds"
            raise ValueError(msg)
        column_map = _columns(definition, min_col, max_col)
        cells: list[TableCell] = []
        for cell in sheets[definition.sheet].cells:
            if min_row <= cell.row <= max_row and min_col <= cell.column <= max_col:
                key = (definition.sheet, cell.coordinate)
                if key in assigned:
                    msg = f"Table definitions overlap at {key}"
                    raise ValueError(msg)
                assigned.add(key)
                meaning = column_map.get(cell.column)
                # Header rows are descriptions, not values with a monetary unit.
                if cell.row in definition.header_rows:
                    meaning = None
                cells.append(
                    TableCell(
                        cell,
                        definition.table_id,
                        meaning.name if meaning else None,
                        meaning.unit if meaning else None,
                        meaning.role if meaning else None,
                    ),
                )
        if not cells:
            msg = f"Table definition has no populated cells: {definition.table_id}"
            raise ValueError(msg)
        tables.append(ExtractedTable(definition, tuple(cells)))
    unassigned = tuple(
        (sheet.name, cell.coordinate)
        for sheet in catalog.sheets
        for cell in sheet.cells
        if (sheet.name, cell.coordinate) not in assigned
    )
    return TableExtraction(
        catalog.sha256,
        tuple(tables),
        unassigned,
        tuple(sheet.name for sheet in catalog.sheets if not sheet.cells),
    )


def _identity_source(
    cell: TableCell | None,
    table_id: str,
    row: int,
    source_cells: Mapping[str, CellRecord] | None,
) -> tuple[str, CellRecord]:
    origin = cell.source if cell is not None else None
    if (
        origin is not None
        and origin.excel_type == "f"
        and isinstance(origin.value, str)
        and source_cells is not None
    ):
        reference = re.fullmatch(
            r"=\$?([A-Za-z]{1,3})\$?([1-9][0-9]*)",
            origin.value,
        )
        target = (
            source_cells.get(f"{reference.group(1).upper()}{reference.group(2)}")
            if reference
            else None
        )
        if (
            target is None
            or origin.cached_type == "e"
            or (origin.cached is not None and origin.cached != target.value)
        ):
            origin = None
        else:
            origin = target
    if origin is not None and origin.excel_type == "s":
        value = origin.value
        if isinstance(value, str) and value.strip():
            return value, origin
    msg = f"Invalid table row identity: {table_id} row {row}"
    raise ValueError(msg)


def _index_table_rows(
    table: ExtractedTable,
    source_cells: Mapping[str, CellRecord] | None,
) -> Mapping[tuple[str, ...], IndexedTableRow]:
    identity_columns = tuple(
        column_index_from_string(column.column)
        for column in table.definition.columns
        if column.role == "identity"
    )
    if not identity_columns or len(set(identity_columns)) != len(identity_columns):
        msg = f"Table requires distinct identity columns: {table.definition.table_id}"
        raise ValueError(msg)
    rows: dict[int, dict[int, TableCell]] = {}
    for cell in table.cells:
        if cell.table_id != table.definition.table_id:
            msg = f"Table cell provenance does not match: {cell.coordinate}"
            raise ValueError(msg)
        if cell.source.row in table.definition.header_rows:
            continue
        row = rows.setdefault(cell.source.row, {})
        if cell.source.column in row:
            msg = f"Duplicate table cell: {table.definition.table_id} {cell.coordinate}"
            raise ValueError(msg)
        row[cell.source.column] = cell
    result: dict[tuple[str, ...], IndexedTableRow] = {}
    seen: set[tuple[str, ...]] = set()
    for row_number, cells in rows.items():
        resolved = tuple(
            _identity_source(
                cells.get(column),
                table.definition.table_id,
                row_number,
                source_cells,
            )
            for column in identity_columns
        )
        identity = tuple(value for value, _ in resolved)
        folded = tuple(value.strip().casefold() for value in identity)
        if folded in seen:
            msg = (
                f"Duplicate table row identity: {table.definition.table_id} {identity}"
            )
            raise ValueError(msg)
        seen.add(folded)
        result[identity] = IndexedTableRow(
            row_number,
            tuple(cells[column] for column in identity_columns),
            tuple(cells[column] for column in sorted(cells)),
            tuple(source for _, source in resolved),
        )
    return MappingProxyType(result)


def index_table_rows(
    table: ExtractedTable,
) -> Mapping[tuple[str, ...], IndexedTableRow]:
    """Index explicit literal identity labels while preserving original cells."""
    return _index_table_rows(table, None)


def index_direct_reference_rows(
    extraction: TableExtraction,
    catalog: WorkbookCatalog,
    table_id: str,
) -> Mapping[tuple[str, ...], IndexedTableRow]:
    """Resolve single same-sheet identity references to literal source cells."""
    if extraction.workbook_sha256 != catalog.sha256:
        msg = "The workbook catalogue does not match the extraction"
        raise ValueError(msg)
    matches = [
        table for table in extraction.tables if table.definition.table_id == table_id
    ]
    if len(matches) != 1:
        msg = "The extraction must contain one requested section"
        raise ValueError(msg)
    (table,) = matches
    sheets = [sheet for sheet in catalog.sheets if sheet.name == table.definition.sheet]
    if len(sheets) != 1:
        msg = "The workbook catalogue must contain the section sheet"
        raise ValueError(msg)
    source_cells = {cell.coordinate: cell for cell in sheets[0].cells}
    if len(source_cells) != len(sheets[0].cells) or any(
        source_cells.get(cell.coordinate) != cell.source for cell in table.cells
    ):
        msg = "The section cells do not match the workbook catalogue"
        raise ValueError(msg)
    return _index_table_rows(table, source_cells)


def _linked_sections(
    extraction: TableExtraction,
    catalog: WorkbookCatalog,
    identity_id: str,
    value_id: str,
) -> tuple[ExtractedTable, ExtractedTable]:
    if extraction.workbook_sha256 != catalog.sha256:
        msg = "The workbook catalogue does not match the extraction"
        raise ValueError(msg)
    if identity_id == value_id:
        msg = "Linked sections must be distinct"
        raise ValueError(msg)
    selected: list[ExtractedTable] = []
    for table_id in (identity_id, value_id):
        matches = [
            table
            for table in extraction.tables
            if table.definition.table_id == table_id
        ]
        if len(matches) != 1:
            msg = "The extraction must contain one of each requested section"
            raise ValueError(msg)
        selected.append(matches[0])
    return selected[0], selected[1]


def _finite_range(definition: TableDefinition) -> tuple[int, int, int, int]:
    bounds = range_boundaries(definition.area)
    if None in bounds:
        msg = "Linked sections require finite ranges"
        raise ValueError(msg)
    return cast("tuple[int, int, int, int]", bounds)


def _linked_layout(
    identity: ExtractedTable,
    values: ExtractedTable,
) -> tuple[int, int, set[int]]:
    if identity.definition.sheet != values.definition.sheet:
        msg = "Linked sections must be on the same sheet"
        raise ValueError(msg)
    if any(column.role == "identity" for column in values.definition.columns):
        msg = "The value section must not declare separate identity columns"
        raise ValueError(msg)
    i_col, i_row, i_last_col, i_last_row = _finite_range(identity.definition)
    v_col, v_row, v_last_col, v_last_row = _finite_range(values.definition)
    if not (i_last_col < v_col or v_last_col < i_col) or not (
        i_row <= v_row <= v_last_row <= i_last_row
    ):
        msg = "Linked section ranges must have disjoint columns and covered rows"
        raise ValueError(msg)
    identity_headers = {
        row for row in identity.definition.header_rows if v_row <= row <= v_last_row
    }
    value_headers = {
        row for row in values.definition.header_rows if v_row <= row <= v_last_row
    }
    if identity_headers != value_headers:
        msg = "Linked sections must agree on header rows"
        raise ValueError(msg)
    return v_row, v_last_row, value_headers


def _check_linked_cells(
    catalog: WorkbookCatalog,
    identity: ExtractedTable,
    values: ExtractedTable,
) -> None:
    checked = extract_tables(catalog, (identity.definition, values.definition)).tables
    for original, expected in zip((identity, values), checked, strict=True):
        actual_cells = {cell.coordinate: cell for cell in original.cells}
        expected_cells = {cell.coordinate: cell for cell in expected.cells}
        if len(actual_cells) != len(original.cells) or actual_cells != expected_cells:
            msg = "The section cells do not match the workbook catalogue"
            raise ValueError(msg)


def link_table_rows(
    extraction: TableExtraction,
    catalog: WorkbookCatalog,
    identity_id: str,
    value_id: str,
) -> Mapping[tuple[str, ...], LinkedTableRow]:
    """Link caller-selected same-sheet sections by their original row numbers.

    The caller reviews the meaning of the relationship. The function checks
    catalogue integrity and layout, retains empty value rows, and does not
    infer values, recompute formulas or establish source applicability.
    """
    identity, values = _linked_sections(extraction, catalog, identity_id, value_id)
    v_row, v_last_row, value_headers = _linked_layout(identity, values)
    _check_linked_cells(catalog, identity, values)
    indexed = index_direct_reference_rows(extraction, catalog, identity_id)
    selected_rows = {
        row.row: (key, row)
        for key, row in indexed.items()
        if v_row <= row.row <= v_last_row and row.row not in value_headers
    }
    if not selected_rows:
        msg = "The value range contains no identity rows"
        raise ValueError(msg)
    value_rows: dict[int, list[TableCell]] = {}
    for cell in values.cells:
        if cell.source.row in value_headers:
            continue
        if cell.source.row not in selected_rows:
            msg = "A populated value row has no matching identity"
            raise ValueError(msg)
        value_rows.setdefault(cell.source.row, []).append(cell)
    linked: dict[tuple[str, ...], LinkedTableRow] = {}
    for number, (key, row) in selected_rows.items():
        cells = tuple(sorted(value_rows.get(number, []), key=lambda c: c.source.column))
        linked[key] = LinkedTableRow(row, cells)
    return MappingProxyType(linked)


def extract_vehicle_opening_amounts(
    catalog: WorkbookCatalog,
) -> dict[str, Decimal | None]:
    """Read the Queensland template's core vehicle lookup using cached keys.

    A present key with no opening amount remains None. Unknown keys remain
    absent from the mapping. An uncalculated or erroneous key is invalid.
    """
    (table,) = extract_tables(
        catalog,
        (
            TableDefinition(
                "qld-vehicle-opening",
                "MV Allowance",
                "C2:D25",
                "reviewed",
                "Core vehicle lookup keys and opening annual budget amounts",
            ),
        ),
    ).tables
    cells = {(cell.source.row, cell.source.column): cell.source for cell in table.cells}
    amounts: dict[str, Decimal | None] = {}
    for row in range(2, 26):
        key_cell = cells.get((row, 3))
        key = key_cell.cached if key_cell and key_cell.cached_type != "e" else None
        if not isinstance(key, str) or not key.strip() or key in amounts:
            msg = f"Missing, invalid or duplicate vehicle lookup key at C{row}"
            raise ValueError(msg)
        amount = cells.get((row, 4))
        if amount is None:
            amounts[key] = None
            continue
        if type(amount.cached) not in (int, float):
            msg = f"Invalid vehicle opening amount at D{row}"
            raise ValueError(msg)
        value = Decimal(str(amount.cached))
        if not value.is_finite() or value < 0:
            msg = f"Invalid vehicle opening amount at D{row}"
            raise ValueError(msg)
        amounts[key] = value
    return amounts
