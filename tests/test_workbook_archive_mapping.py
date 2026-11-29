# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify units, identity and source lineage for legacy sensitivity archives."""

from pathlib import Path

import pytest

from microcosting_healthworkforce.workbook_archive_mapping import (
    archive_table_definitions,
    compare_publication_bounds,
)
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_tables import extract_tables
from tests.checks import assert_that


def test_archived_long_tables_preserve_units_and_complete_cells() -> None:
    """Keep annual and hourly bounds distinct without treating them as draws."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    extraction = extract_tables(catalog, archive_table_definitions(catalog.sha256))
    cells = {
        (t.definition.table_id, c.coordinate): c
        for t in extraction.tables
        for c in t.cells
    }
    expected_cells = 7139
    assert_that(len(cells) == expected_cells)
    assert_that(cells[("dsa_annual_hourly_long", "D3")].unit == "AUD/year")
    assert_that(cells[("dsa_annual_hourly_long", "G3")].unit == "AUD/hour")
    assert_that(cells[("psa_labelled_annual_long", "D2")].role == "archived_bound")
    assert_that(cells[("psa_labelled_hourly_baseline", "D2")].unit == "AUD/hour")
    assert_that(cells[("dsa_annual_hourly_long", "D2")].role is None)
    for row in range(2, 332):
        for original_col, copy_col in zip("ABCGHI", "ABCDEF", strict=True):
            original = cells[("dsa_annual_hourly_long", f"{original_col}{row + 1}")]
            copy = cells[("dsa_hourly_long", f"{copy_col}{row}")]
            assert_that(original.source.value == copy.source.value)


def test_archived_mapping_rejects_another_source_version() -> None:
    """Coordinates are applicable only to the reviewed workbook hash."""
    with pytest.raises(ValueError, match="SHA-256"):
        archive_table_definitions("0" * 64)


def test_publication_bound_comparison_accounts_for_every_literal() -> None:
    """Record exact matches and unresolved cells against both workbook archives."""
    rows = compare_publication_bounds(Path("data/Labour Model - v3, 20240328.xlsx"))
    expected_count = 900
    expected_baseline_matches = 555
    expected_unresolved = 285
    assert_that(len(rows) == expected_count)
    assert_that(len({row.publication_cell for row in rows}) == len(rows))
    expected = {"lower": 5, "midpoint": 300, "upper": 5}
    assert_that(
        {
            bound: sum(row.matches_archive for row in rows if row.bound == bound)
            for bound in expected
        }
        == expected,
    )
    assert_that(sum(row.matches_baseline for row in rows) == expected_baseline_matches)
    unresolved = [
        row for row in rows if not row.matches_archive and not row.matches_baseline
    ]
    assert_that(len(unresolved) == expected_unresolved)
    sample = next(row for row in rows if row.publication_cell.endswith("!D2"))
    assert_that(sample.archive_cell == "Labour - Prices (DSA,Val,Lo (2)!D299")
    assert_that(sample.baseline_cell == "Labour - Pr (PSA,Val,Hr)!D2")
    assert_that(not sample.matches_archive and not sample.matches_baseline)
    next_row = next(row for row in rows if row.publication_cell.endswith("!D3"))
    assert_that(next_row.published == next_row.baseline)
