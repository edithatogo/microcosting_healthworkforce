# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Link explicitly selected workbook sections without copying source values."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, cast

import openpyxl
import pytest

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_profile import load_candidate_profile
from microcosting_healthworkforce.workbook_tables import (
    ColumnMeaning,
    LinkedTableRow,
    TableDefinition,
    extract_tables,
    link_table_rows,
)
from tests.checks import assert_that

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog
    from microcosting_healthworkforce.workbook_tables import TableExtraction


def _example(
    tmp_path: Path,
    *,
    missing_identity: bool = False,
    direct_identity: bool = False,
) -> tuple[WorkbookCatalog, TableExtraction]:
    book = openpyxl.Workbook()
    sheet = book["Sheet"]
    sheet.append(["state", "role", "value", "error"])
    sheet.append(["NSW", "nurse", "=1/0", "#DIV/0!"])
    sheet.append(["VIC", "doctor", 10, None])
    if missing_identity:
        sheet.append([None, None, 3, None])
    else:
        sheet.append(["QLD", "nurse", None, None])
    if direct_identity:
        sheet["E2"], sheet["F2"] = "NSW", "nurse"
        sheet["A2"], sheet["B2"] = "=E2", "=F2"
    path = tmp_path / "rows.xlsx"
    book.save(path)
    book.close()
    catalog = read_workbook_catalog(path)
    definitions = (
        TableDefinition(
            "identities",
            "Sheet",
            "A1:B4",
            "candidate",
            "Explicit synthetic identities",
            (
                ColumnMeaning("A", "state", None, "identity"),
                ColumnMeaning("B", "role", None, "identity"),
            ),
            (1,),
        ),
        TableDefinition(
            "values",
            "Sheet",
            "C1:D4",
            "candidate",
            "Explicit synthetic values",
            (
                ColumnMeaning("C", "value", "AUD", "value"),
                ColumnMeaning("D", "error", None, "value"),
            ),
            (1,),
        ),
    )
    return catalog, extract_tables(catalog, definitions)


def test_selected_rows_keep_identity_and_original_value_cells(tmp_path: Path) -> None:
    """Formula, error and empty cells remain distinct and retain their origins."""
    catalog, extraction = _example(tmp_path)
    rows = link_table_rows(extraction, catalog, "identities", "values")
    nsw = rows[("NSW", "nurse")]
    expected_row = 2
    assert_that(nsw.identity.row == expected_row)
    assert_that(nsw.identity.identity_cells[0].coordinate == "A2")
    assert_that([cell.coordinate for cell in nsw.value_cells] == ["C2", "D2"])
    assert_that(nsw.value_cells[0].source.value == "=1/0")
    assert_that(nsw.value_cells[0].source.cached is None)
    assert_that(nsw.value_cells[1].source.excel_type == "e")
    assert_that(rows[("QLD", "nurse")].value_cells == ())
    with pytest.raises(TypeError):
        cast("dict[tuple[str, ...], LinkedTableRow]", rows)[("NSW", "nurse")] = nsw


def test_direct_reference_identity_keeps_its_source(tmp_path: Path) -> None:
    """A direct identity formula retains both the formula and literal origin."""
    catalog, extraction = _example(tmp_path, direct_identity=True)
    row = link_table_rows(extraction, catalog, "identities", "values")[("NSW", "nurse")]
    assert_that(row.identity.identity_cells[0].source.value == "=E2")
    assert_that(row.identity.identity_sources[0].coordinate == "E2")
    assert_that(row.identity.identity_cells[0].source.cached is None)
    assert_that(row.value_cells[0].coordinate == "C2")


def test_links_reject_changed_or_incompatible_sections(tmp_path: Path) -> None:
    """A different workbook, omitted cell, or unrelated layout cannot be joined."""
    catalog, extraction = _example(tmp_path)
    wrong_catalog = replace(catalog, sha256="0" * 64)
    with pytest.raises(ValueError, match="workbook"):
        link_table_rows(extraction, wrong_catalog, "identities", "values")
    values = extraction.tables[1]
    missing = replace(values, cells=values.cells[:-1])
    with pytest.raises(ValueError, match="catalogue"):
        link_table_rows(
            replace(extraction, tables=(extraction.tables[0], missing)),
            catalog,
            "identities",
            "values",
        )
    with pytest.raises(ValueError, match="section"):
        link_table_rows(extraction, catalog, "identities", "missing")
    with pytest.raises(ValueError, match="distinct"):
        link_table_rows(extraction, catalog, "identities", "identities")
    other_sheet = replace(values, definition=replace(values.definition, sheet="Other"))
    with pytest.raises(ValueError, match="same sheet"):
        link_table_rows(
            replace(extraction, tables=(extraction.tables[0], other_sheet)),
            catalog,
            "identities",
            "values",
        )
    layouts = (
        (replace(values.definition, area="B1:D4"), "ranges"),
        (replace(values.definition, area="C1:D5"), "ranges"),
        (replace(values.definition, header_rows=()), "header"),
        (
            replace(
                values.definition,
                columns=(ColumnMeaning("C", "other", None, "identity"),),
            ),
            "identity columns",
        ),
    )
    for definition, problem in layouts:
        altered = replace(values, definition=definition)
        changed = replace(extraction, tables=(extraction.tables[0], altered))
        with pytest.raises(ValueError, match=problem):
            link_table_rows(changed, catalog, "identities", "values")
    header_only = replace(values.definition, area="C1:D1")
    without_rows = extract_tables(
        catalog,
        (extraction.tables[0].definition, header_only),
    )
    with pytest.raises(ValueError, match="no identity rows"):
        link_table_rows(without_rows, catalog, "identities", "values")


def test_unmatched_populated_row_fails(tmp_path: Path) -> None:
    """A value with no source identity is never assigned to another row."""
    catalog, extraction = _example(tmp_path, missing_identity=True)
    with pytest.raises(ValueError, match="identity"):
        link_table_rows(extraction, catalog, "identities", "values")


def test_original_output_sections_match_their_selected_identity_rows() -> None:
    """All reviewed same-row candidates retain their original workbook cells."""
    workbook = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "Labour Model - v3, 20240328.xlsx"
    )
    catalog = read_workbook_catalog(workbook)
    extraction = load_candidate_profile().reconcile(catalog).extraction
    tables = {table.definition.table_id: table for table in extraction.tables}
    pairs: list[tuple[str, str]] = []
    three_parts = 3
    for name in tables:
        parts = name.split("-")
        if parts[0] in ("WS01", "WS02") and parts[-1].startswith("year"):
            base = "-".join(parts[:-1]) + "-inputs"
        elif (
            parts[0] == "WS06"
            and len(parts) == three_parts
            and parts[1] in ("R01", "R02", "R03", "R04", "R05")
            and parts[2] != "inputs"
        ):
            base = "-".join(parts[:2]) + "-inputs"
        elif (
            parts[0] == "WS07"
            and len(parts) == three_parts
            and parts[2] != "identities"
        ):
            base = "-".join(parts[:2]) + "-identities"
        else:
            continue
        pairs.append((base, name))
    expected_sections, expected_rows = 137, 955
    assert_that(len(pairs) == expected_sections)
    linked_rows = 0
    for base, name in pairs:
        rows = link_table_rows(extraction, catalog, base, name)
        linked_rows += len(rows)
        returned_cells = [cell for row in rows.values() for cell in row.value_cells]
        target = tables[name]
        expected_cells = [
            cell
            for cell in target.cells
            if cell.source.row not in target.definition.header_rows
        ]
        assert_that(
            sorted(cell.coordinate for cell in returned_cells)
            == sorted(cell.coordinate for cell in expected_cells),
        )
        for row in rows.values():
            same_row = all(
                cell.source.row == row.identity.row for cell in row.value_cells
            )
            assert_that(same_row)
            assert_that(all(cell.table_id == name for cell in row.value_cells))
    assert_that(linked_rows == expected_rows)
    example = link_table_rows(extraction, catalog, "WS01-R01-inputs", "WS01-R01-year0")
    row = example[("VIC", "Lab technician", "LT")]
    expected_row = 4
    assert_that(row.identity.row == expected_row)
    assert_that(all(cell.coordinate.endswith("4") for cell in row.value_cells))
