# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Identity and cell lineage for historical Medicare workbook observations."""

from dataclasses import replace
from pathlib import Path
from typing import cast

import pytest

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_profile import load_candidate_profile
from microcosting_healthworkforce.workbook_tables import index_table_rows
from microcosting_healthworkforce.workbook_weight_mapping import (
    MedicareObservation,
    extract_medicare_observations,
)
from tests.checks import assert_that
lazy from microcosting_healthworkforce.workbook_catalog import (
    Scalar,
    SheetCatalog,
    WorkbookCatalog,
)


@pytest.fixture(scope="module")
def catalog() -> WorkbookCatalog:
    """Use the pinned original source without storing its data in the test."""
    return read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))


def changed_cell(
    original: WorkbookCatalog,
    coordinate: str,
    *,
    value: Scalar,
    excel_type: str,
) -> WorkbookCatalog:
    """Change a catalogue cell in memory for failure and error-preservation cases."""
    sheets: list[SheetCatalog] = []
    for sheet in original.sheets:
        if sheet.name == "Medicare Enrolments":
            cells = tuple(
                replace(cell, value=value, excel_type=excel_type)
                if cell.coordinate == coordinate
                else cell
                for cell in sheet.cells
            )
            sheets.append(replace(sheet, cells=cells))
        else:
            sheets.append(sheet)
    return replace(original, sheets=tuple(sheets))


def test_observations_retain_measure_jurisdiction_unit_and_source_cells(
    catalog: WorkbookCatalog,
) -> None:
    """Every original measure and jurisdiction has a separate archival record."""
    result = extract_medicare_observations(catalog)
    total, cards, persons, ratios = 153, 117, 27, 9
    assert_that(result.workbook_sha256 == catalog.sha256)
    assert_that(len(result.observations) == total)
    assert_that(sum(x.unit == "cards" for x in result.observations.values()) == cards)
    assert_that(
        sum(x.unit == "persons" for x in result.observations.values()) == persons,
    )
    assert_that(
        sum(x.unit == "persons/card" for x in result.observations.values()) == ratios,
    )
    nsw = result.observations[("Total eligible persons", "NSW")]
    assert_that(nsw.measure_cell.coordinate == "A19")
    assert_that(nsw.jurisdiction_cell.coordinate == "B5")
    assert_that(nsw.value_cell.coordinate == "B19")
    original_sheet = next(
        sheet for sheet in catalog.sheets if sheet.name == "Medicare Enrolments"
    )
    original_cell = next(
        cell for cell in original_sheet.cells if cell.coordinate == "B19"
    )
    assert_that(nsw.value_cell.source == original_cell)
    assert_that(nsw.unit == "persons" and nsw.status == "archived_candidate")
    ratio = result.observations[("Average persons per card", "Australia")]
    assert_that(ratio.value_cell.coordinate == "J22" and ratio.unit == "persons/card")
    with pytest.raises(TypeError):
        cast("dict[tuple[str, str], MedicareObservation]", result.observations)[
            ("forged", "NSW")
        ] = nsw


def test_excel_errors_and_formulas_remain_source_values(
    catalog: WorkbookCatalog,
) -> None:
    """An input error or formula is retained rather than changed to zero or a cache."""
    error = changed_cell(catalog, "B19", value="#DIV/0!", excel_type="e")
    result = extract_medicare_observations(error)
    cell = result.observations[("Total eligible persons", "NSW")].value_cell.source
    assert_that(cell.excel_type == "e" and cell.value == "#DIV/0!")
    formula = changed_cell(catalog, "B19", value="=1/0", excel_type="f")
    source = (
        extract_medicare_observations(formula)
        .observations[("Total eligible persons", "NSW")]
        .value_cell.source
    )
    assert_that(source.excel_type == "f" and source.value == "=1/0")


def test_summary_measure_labels_are_profile_row_identities(
    catalog: WorkbookCatalog,
) -> None:
    """The shared candidate profile indexes all five original summary rows."""
    extraction = load_candidate_profile().reconcile(catalog).extraction
    expected = {
        "WS03-R02-total_cards": {"Total number of cards"},
        "WS03-R02-persons": {
            "Total eligible persons",
            "Total persons on cards",
            "Persons on two or more cards",
        },
        "WS03-R02-persons_per_card": {"Average persons per card"},
    }
    actual = {
        table.definition.table_id: {key[0] for key in index_table_rows(table)}
        for table in extraction.tables
        if table.definition.table_id in expected
    }
    assert_that(actual == expected)


def test_changed_or_duplicate_identities_fail_closed(catalog: WorkbookCatalog) -> None:
    """A moved jurisdiction, duplicate measure or missing label cannot be relabelled."""
    changed_header = changed_cell(catalog, "B5", value="VIC", excel_type="s")
    duplicate_measure = changed_cell(
        catalog,
        "A20",
        value="Total eligible persons",
        excel_type="s",
    )
    missing_label = changed_cell(catalog, "A19", value=None, excel_type="n")
    for altered in (changed_header, duplicate_measure, missing_label):
        with pytest.raises(ValueError, match=r"identity|jurisdiction|Duplicate"):
            extract_medicare_observations(altered)


def test_other_workbook_fingerprint_is_not_silently_accepted(
    catalog: WorkbookCatalog,
) -> None:
    """Reviewed coordinates cannot be reused for a different edition."""
    with pytest.raises(ValueError, match="SHA-256"):
        extract_medicare_observations(replace(catalog, sha256="0" * 64))


def test_missing_value_cell_does_not_become_zero(catalog: WorkbookCatalog) -> None:
    """An incomplete source row cannot silently become a complete observation."""
    sheets = tuple(
        replace(
            sheet,
            cells=tuple(cell for cell in sheet.cells if cell.coordinate != "B19"),
        )
        if sheet.name == "Medicare Enrolments"
        else sheet
        for sheet in catalog.sheets
    )
    with pytest.raises(ValueError, match="missing or duplicated"):
        extract_medicare_observations(replace(catalog, sheets=sheets))
