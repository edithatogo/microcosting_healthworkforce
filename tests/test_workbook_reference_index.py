# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Index direct workbook identity references without evaluating formulas."""

from dataclasses import replace
from pathlib import Path

import openpyxl
import pytest

from microcosting_healthworkforce.workbook_catalog import (
    WorkbookCatalog,
    read_workbook_catalog,
)
from microcosting_healthworkforce.workbook_profile import load_candidate_profile
from microcosting_healthworkforce.workbook_tables import (
    ColumnMeaning,
    TableDefinition,
    TableExtraction,
    extract_tables,
    index_direct_reference_rows,
    index_table_rows,
)
from tests.checks import assert_that


def _catalogue(
    tmp_path: Path,
    *,
    formula: str = "=A2",
    source: str = "VIC",
    role_formula: str = "=B2",
) -> tuple[WorkbookCatalog, TableExtraction]:
    book = openpyxl.Workbook()
    sheet = book["Sheet"]
    sheet["A2"], sheet["B2"] = source, "nurse"
    sheet["A3"], sheet["B3"] = "NSW", "doctor"
    sheet["D2"], sheet["E2"], sheet["F2"] = formula, role_formula, "=1/0"
    sheet["D3"], sheet["E3"], sheet["F3"] = "=A3", "=B3", 5
    path = tmp_path / "references.xlsx"
    book.save(path)
    book.close()
    catalog = read_workbook_catalog(path)
    definition = TableDefinition(
        "references",
        "Sheet",
        "D2:F3",
        "archived_candidate",
        "Synthetic direct identity references",
        (
            ColumnMeaning("D", "place", None, "identity"),
            ColumnMeaning("E", "role", None, "identity"),
            ColumnMeaning("F", "value", None, "historical_reference"),
        ),
    )
    return catalog, extract_tables(catalog, (definition,))


def test_direct_reference_index_preserves_formula_and_literal_source(
    tmp_path: Path,
) -> None:
    """Require an explicit matching catalogue and retain both cell origins."""
    catalog, extraction = _catalogue(tmp_path)
    with pytest.raises(ValueError, match="row identity"):
        index_table_rows(extraction.tables[0])
    rows = index_direct_reference_rows(extraction, catalog, "references")
    row = rows[("VIC", "nurse")]
    assert_that(row.identity_cells[0].source.value == "=A2")
    assert_that(row.identity_cells[0].source.cached is None)
    assert_that(row.identity_sources[0].coordinate == "A2")
    assert_that(row.identity_sources[0].value == "VIC")
    assert_that(row.cells[-1].source.value == "=1/0")
    assert_that(row.cells[-1].source.cached is None)
    absolute_catalog, absolute_extraction = _catalogue(tmp_path, formula="=$a$2")
    absolute_rows = index_direct_reference_rows(
        absolute_extraction,
        absolute_catalog,
        "references",
    )
    assert_that(absolute_rows[("VIC", "nurse")].identity_sources[0].coordinate == "A2")
    with pytest.raises(ValueError, match="workbook"):
        index_direct_reference_rows(
            extraction,
            replace(catalog, sha256="0" * 64),
            "references",
        )
    with pytest.raises(ValueError, match="section"):
        index_direct_reference_rows(extraction, catalog, "unknown")

    sheet = catalog.sheets[0]
    formula = next(cell for cell in sheet.cells if cell.coordinate == "D2")
    stale = replace(formula, cached="OTHER", cached_type="s")
    stale_sheet = replace(
        sheet,
        cells=tuple(stale if cell.coordinate == "D2" else cell for cell in sheet.cells),
    )
    with pytest.raises(ValueError, match="catalogue"):
        index_direct_reference_rows(
            extraction,
            replace(catalog, sheets=(stale_sheet,)),
            "references",
        )
    stale_table = replace(
        extraction.tables[0],
        cells=tuple(
            replace(cell, source=stale) if cell.coordinate == "D2" else cell
            for cell in extraction.tables[0].cells
        ),
    )
    with pytest.raises(ValueError, match="row identity"):
        index_direct_reference_rows(
            replace(extraction, tables=(stale_table,)),
            replace(catalog, sheets=(stale_sheet,)),
            "references",
        )


def test_direct_reference_index_rejects_unsupported_or_error_sources(
    tmp_path: Path,
) -> None:
    """Do not follow expressions, missing cells, chains or Excel errors."""
    for formula, source in (
        ('=A2&""', "VIC"),
        ("=Other!A2", "VIC"),
        ("=Z99", "VIC"),
        ("=D2", "VIC"),
        ("=A2", "#DIV/0!"),
    ):
        catalog, extraction = _catalogue(tmp_path, formula=formula, source=source)
        with pytest.raises(ValueError, match="row identity"):
            index_direct_reference_rows(extraction, catalog, "references")
    catalog, extraction = _catalogue(tmp_path, formula="=A3", role_formula="=B3")
    with pytest.raises(ValueError, match="Duplicate"):
        index_direct_reference_rows(extraction, catalog, "references")


@pytest.mark.parametrize(
    ("table_id", "expected_rows"),
    [("WS10-R01-formatted_formula", 300), ("WS10-R01-display_formula", 30)],
)
def test_original_direct_identity_references_retain_all_origins(
    table_id: str,
    expected_rows: int,
) -> None:
    """Every identity formula retains its referenced literal and missing cache."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    extraction = load_candidate_profile().reconcile(catalog).extraction
    rows = index_direct_reference_rows(extraction, catalog, table_id)
    assert_that(len(rows) == expected_rows)
    for key, row in rows.items():
        for value, formula, source in zip(
            key,
            row.identity_cells,
            row.identity_sources,
            strict=True,
        ):
            assert_that(formula.source.excel_type == "f")
            assert_that(formula.source.value == f"={source.coordinate}")
            assert_that(formula.source.cached is None)
            assert_that(source.excel_type == "s" and source.value == value)
