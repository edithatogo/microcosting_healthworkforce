# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Candidate profile covers source cells without admitting conditions."""

from dataclasses import replace
from pathlib import Path

import pytest

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_profile import load_candidate_profile
from microcosting_healthworkforce.workbook_tables import (
    extract_tables,
    index_table_rows,
)
from microcosting_healthworkforce.workbook_weight_mapping import (
    weight_table_definitions,
)
from tests.checks import assert_that


def test_candidate_profile_reconciles_original_workbook() -> None:
    """Every populated cell is assigned, including unresolved sections."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    profile = load_candidate_profile()
    reconciled = profile.reconcile(catalog)
    extraction = reconciled.extraction
    expected_sections = 273
    expected_cells = 27929
    expected_regions = 94
    assert_that(len(extraction.tables) == expected_sections)
    assert_that(sum(len(table.cells) for table in extraction.tables) == expected_cells)
    assert_that(len(reconciled.regions) == expected_regions)
    assert_that(
        [(region.sheet, region.area) for region in reconciled.regions]
        == [(sheet.name, area) for sheet in catalog.sheets for area in sheet.regions],
    )
    assert_that(
        sorted(
            table_id for region in reconciled.regions for table_id in region.table_ids
        )
        == sorted(table.definition.table_id for table in extraction.tables),
    )
    assert_that(extraction.unassigned == ())
    assert_that(extraction.empty_sheets == ("Labour - BY (%)",))
    assert_that(
        any(
            table.definition.status == "physical_region_unresolved"
            for table in extraction.tables
        ),
    )
    assert_that(
        {
            (table.definition.sheet, cell.coordinate)
            for table in extraction.tables
            for cell in table.cells
            if cell.role == "unresolved_historical_value"
        }
        == {("Labour - Prices (DSA)", "AK39"), ("PSA - Validation", "A2")},
    )
    for table in extraction.tables:
        for cell in table.cells:
            if cell.source.row not in table.definition.header_rows:
                assert_that(cell.role is not None and cell.column_name is not None)
            if cell.unit and isinstance(cell.source.value, str):
                assert_that(cell.source.excel_type == "f")

    wrong_empty_sheets = profile.model_copy(update={"empty_sheets": []})
    with pytest.raises(ValueError, match="cell or empty-sheet dispositions"):
        wrong_empty_sheets.reconcile(catalog)

    missing_region = replace(catalog.sheets[0], regions=catalog.sheets[0].regions[1:])
    changed_topology = replace(catalog, sheets=(missing_region, *catalog.sheets[1:]))
    with pytest.raises(ValueError, match="one physical region"):
        profile.reconcile(changed_topology)

    original = catalog.sheets[0]
    extra_region = replace(original, regions=(*original.regions, "A500:A500"))
    changed_topology = replace(catalog, sheets=(extra_region, *catalog.sheets[1:]))
    with pytest.raises(ValueError, match="Every physical region"):
        profile.reconcile(changed_topology)

    unspecified = profile.definitions[0].model_copy(update={"columns": []})
    changed_profile = profile.model_copy(
        update={"definitions": [unspecified, *profile.definitions[1:]]},
    )
    with pytest.raises(ValueError, match="Missing column disposition"):
        changed_profile.reconcile(catalog)


def test_candidate_profile_does_not_apply_to_other_source() -> None:
    """Coordinates from one historical workbook are never inferred for another."""
    with pytest.raises(ValueError, match="SHA-256"):
        load_candidate_profile().table_definitions("0" * 64)


def test_candidate_layouts_separate_weights_and_publication_views() -> None:
    """Keep weight checks and the two archived display layouts distinct."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    extraction = load_candidate_profile().reconcile(catalog).extraction
    tables = {table.definition.table_id: table for table in extraction.tables}
    weight_rows = index_table_rows(tables["WS04-R01-reordered"])
    expected_states = 5
    assert_that(len(weight_rows) == expected_states)
    targeted = extract_tables(catalog, weight_table_definitions(catalog.sha256))
    targeted_cells = {
        cell.coordinate: cell.source
        for table in targeted.tables
        if table.definition.table_id in {"weight_reordered", "weight_fraction_sum"}
        for cell in table.cells
    }
    candidate_cells = {
        cell.coordinate: cell.source
        for table_id in ("WS04-R01-reordered", "WS04-R01-fraction-sum")
        for cell in tables[table_id].cells
        if cell.source.row > 1
    }
    assert_that(candidate_cells == targeted_cells)
    assert_that(candidate_cells["H7"].value == "=SUM(H2:H6)")

    flat = index_table_rows(tables["WS10-R01-display_other_below"])
    wide_table = tables["WS10-R01-display_other_below_2"]
    wide = index_table_rows(wide_table)
    expected_flat, expected_wide = 30, 5
    assert_that(len(flat) == expected_flat and len(wide) == expected_wide)
    headers = {cell.coordinate: cell.source.value for cell in wide_table.cells}
    meanings = {column.column: column for column in wide_table.definition.columns}
    for (personnel, axis), row in wide.items():
        cells = {cell.coordinate: cell.source.value for cell in row.cells}
        for column in ("AO", "AP", "AQ", "AR", "AS", "AT"):
            jurisdiction = headers[f"{column}36"]
            if not isinstance(jurisdiction, str):
                msg = "Publication header must retain its literal jurisdiction"
                raise TypeError(msg)
            assert_that(
                meanings[column].name == f"{jurisdiction.lower()}_archived_display",
            )
            assert_that(meanings[column].role == "presentation")
            flat_row = flat[(personnel, jurisdiction, axis)]
            flat_cells = {cell.coordinate: cell.source.value for cell in flat_row.cells}
            assert_that(cells[f"{column}{row.row}"] == flat_cells[f"AK{flat_row.row}"])


def test_publication_blocks_keep_context_and_match_archived_views() -> None:
    """Retain one source label per block without filling the blank rows."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    extraction = load_candidate_profile().reconcile(catalog).extraction
    tables = {table.definition.table_id: table for table in extraction.tables}
    headers = {
        cell.coordinate: cell.source.value
        for cell in tables["WS10-R01-jurisdiction_headers"].cells
    }
    archive = index_table_rows(tables["WS10-R01-formatted_archive"])
    salary = index_table_rows(tables["WS10-R01-display_other_below"])
    expected_labels = (
        "Admin staff",
        "Bioinformatics staff",
        "Lab technician",
        "Medical scientist",
        "Pathologists",
    )
    expected_variables, expected_jurisdictions = 11, 6
    compared = 0
    for number, label in enumerate(expected_labels, start=1):
        block = tables[f"WS10-R01-jurisdiction_display-{number}"]
        context = [c for c in block.cells if c.column_name == "personnel_type"]
        assert_that(len(context) == 1)
        assert_that(context[0].source.value == label and context[0].role == "context")
        rows = index_table_rows(block)
        assert_that(len(rows) == expected_variables)
        for (axis,), row in rows.items():
            cells = {cell.coordinate: cell.source.value for cell in row.cells}
            for column in ("V", "W", "X", "Y", "Z", "AA"):
                jurisdiction = headers[f"{column}2"]
                if not isinstance(jurisdiction, str):
                    msg = "Publication header must retain its literal jurisdiction"
                    raise TypeError(msg)
                if axis == "Base Salary":
                    other = salary[(label, jurisdiction, axis)]
                    source_column = "AK"
                else:
                    other = archive[(label, axis, jurisdiction)]
                    source_column = "R"
                other_cells = {c.coordinate: c.source.value for c in other.cells}
                assert_that(
                    cells[f"{column}{row.row}"]
                    == other_cells[f"{source_column}{other.row}"],
                )
                compared += 1

        comparison = tables[f"WS10-R01-comparison-{number}"]
        labels = [
            c
            for c in comparison.cells
            if c.column_name == "denominator_personnel_label"
        ]
        assert_that(len(labels) == 1)
        assert_that(labels[0].source.value == label and labels[0].role == "context")
        assert_that(len(index_table_rows(comparison)) == expected_jurisdictions)
    expected_displays = 330
    assert_that(compared == expected_displays)


def test_candidate_identity_index_keeps_unresolved_sections_explicit() -> None:
    """Index only sections whose declared identities are complete literal labels."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    extraction = load_candidate_profile().reconcile(catalog).extraction
    indexed_sections = 0
    indexed_rows = 0
    unresolved: set[str] = set()
    no_identity = 0
    for table in extraction.tables:
        if not any(column.role == "identity" for column in table.definition.columns):
            no_identity += 1
            continue
        try:
            rows = index_table_rows(table)
        except ValueError:
            unresolved.add(table.definition.table_id)
        else:
            indexed_sections += 1
            indexed_rows += len(rows)
            if table.definition.table_id == "WS08-R01":
                key = ("Lab technician", "VIC", "Leave Loading (%)\t\t")
                assert_that(key in rows)
                assert_that(rows[key].identity_cells[-1].source.value == key[-1])
    expected_sections, expected_rows, expected_no_identity = 126, 2367, 145
    assert_that(indexed_sections == expected_sections)
    assert_that(indexed_rows == expected_rows)
    assert_that(no_identity == expected_no_identity)
    assert_that(
        unresolved
        == {
            "WS10-R01-formatted_formula",
            "WS10-R01-display_formula",
        },
    )


def test_all_component_formulas_expose_first_jurisdiction_salary_basis() -> None:
    """Preserve the historical aggregation without making it an accepted mean."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    profile = load_candidate_profile()
    extraction = extract_tables(catalog, profile.table_definitions(catalog.sha256))
    table = next(t for t in extraction.tables if t.definition.table_id == "WS01-R13")
    cells = {cell.coordinate: cell for cell in table.cells}
    for offset in range(5):
        rows = tuple(start + offset for start in (28, 22, 16, 10, 4))
        for column in "JMNOPQST":
            refs = ",".join(f"{column}{row}" for row in rows)
            weeks = "/52" if column == "S" else ""
            cell = cells[f"{column}{77 + offset}"]
            assert_that(cell.source.value == f"=AVERAGE({refs}){weeks}*$W{4 + offset}")
            assert_that(cell.role == "mean_input_first_jurisdiction_salary")
        for column in "RVWX":
            refs = ",".join(f"{column}{row}" for row in rows)
            cell = cells[f"{column}{77 + offset}"]
            assert_that(cell.source.value == f"=AVERAGE({refs})")
            assert_that(cell.unit == "AUD/year")


def test_primary_component_formulas_and_candidate_meanings() -> None:
    """Check every jurisdiction-role component against its actual formula basis."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    profile = load_candidate_profile()
    extraction = extract_tables(catalog, profile.table_definitions(catalog.sha256))
    tables = {table.definition.table_id: table for table in extraction.tables}
    columns = ("J", "M", "N", "O", "P", "Q", "R", "S", "T", "V", "W", "X")
    meanings = (
        "superannuation",
        "average_penalties",
        "public_holiday_penalty",
        "private_practice_loading",
        "attraction_retention_allowance",
        "sick_leave_proxy",
        "professional_development_allowance",
        "annual_leave_proxy",
        "annual_leave_loading_proxy",
        "salary_lower",
        "salary_midpoint",
        "salary_upper",
    )
    for block, (source, dollars, shares) in enumerate(
        zip(
            (4, 10, 16, 22, 28),
            (47, 53, 59, 65, 71),
            (90, 96, 102, 108, 114),
            strict=True,
        ),
    ):
        dollar_table = tables[f"WS01-R{8 + block:02}"]
        share_table = tables[f"WS01-R{15 + block:02}"]
        dollar_cells = {cell.coordinate: cell for cell in dollar_table.cells}
        share_cells = {cell.coordinate: cell for cell in share_table.cells}
        for offset in range(5):
            row = source + offset
            for column, meaning in zip(columns, meanings, strict=True):
                term = f"{column}{row}"
                if column in "JMNOPQT":
                    term += f"*$W{row}"
                elif column == "S":
                    term += f"/52*$W{row}"
                expected_dollar = f"=({term})" if column in "JMNOPQST" else f"={term}"
                amount = dollar_cells[f"{column}{dollars + offset}"]
                share = share_cells[f"{column}{shares + offset}"]
                assert_that(amount.source.value == expected_dollar)
                assert_that(share.source.value == f"=({term})/$Z{row}")
                assert_that(amount.unit == "AUD/year" and share.unit == "fraction")
                assert_that(amount.column_name == f"{meaning}_annual")
                assert_that(share.column_name == f"{meaning}_share_of_midpoint_cost")
                if column in ("V", "X"):
                    assert_that(amount.role == share.role == "alternative_salary_bound")


def test_publication_comparisons_preserve_formula_derived_roles() -> None:
    """All 120 ratios retain their actual numerator and denominator lineage."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    extraction = extract_tables(
        catalog,
        load_candidate_profile().table_definitions(catalog.sha256),
    )
    tables = {table.definition.table_id: table for table in extraction.tables}
    roles = (
        "administrative_staff",
        "bioinformatics_staff",
        "lab_technician",
        "medical_scientist",
        "pathologists",
    )
    for index, denominator in enumerate(roles):
        table = tables[f"WS10-R01-comparison-{index + 1}"]
        cells = {cell.coordinate: cell for cell in table.cells}
        numerator_indices = [i for i in range(5) if i != index]
        for offset in range(6):
            row = 2 + 7 * index + offset
            for column, numerator_index in zip(
                ("BD", "BE", "BF", "BG"),
                numerator_indices,
                strict=True,
            ):
                cell = cells[f"{column}{row}"]
                numerator_row = 2 + 7 * numerator_index + offset
                expected_formula = f"=BC{numerator_row}/BC{row}"
                assert_that(str(cell.source.value).replace("$", "") == expected_formula)
                assert_that(
                    cell.column_name == f"{roles[numerator_index]}_over_{denominator}",
                )
                assert_that(cell.unit == "ratio" and cell.role == "formula_ratio")
        for column in ("BD", "BE", "BF", "BG"):
            header = cells[f"{column}{1 + 7 * index}"]
            assert_that(header.unit is None and header.role is None)
    assert_that(tables["WS10-R01-comparison-1"].cells[0].source.value == "BI")
    third = {cell.coordinate: cell for cell in tables["WS10-R01-comparison-3"].cells}
    assert_that(third["BE15"].source.value == "BS")
    assert_that(third["BE16"].column_name == "bioinformatics_staff_over_lab_technician")


def test_archived_leave_loading_preserves_header_and_midpoints() -> None:
    """Distinguish the archived leave-loading detail from its salary summary."""
    catalog = read_workbook_catalog(Path("data/Labour Model - v3, 20240328.xlsx"))
    profile = load_candidate_profile()
    extraction = extract_tables(catalog, profile.table_definitions(catalog.sha256))
    tables = {table.definition.table_id: table for table in extraction.tables}
    detail = {cell.coordinate: cell for cell in tables["WS07-R01-leave_loading"].cells}
    summary = {
        cell.coordinate: cell for cell in tables["WS07-R01-summary_salary"].cells
    }
    assert_that(detail["BK1"].source.value == "Leave Loading (%)\t\t")
    for columns, frequency, unit in (
        (["BK", "BL", "BM"], "annual", "AUD/year"),
        (["BN", "BO", "BP"], "hourly", "AUD/hour"),
    ):
        for column, label, bound in zip(
            columns,
            ("LL", "MP", "UL"),
            ("lower", "midpoint", "upper"),
            strict=True,
        ):
            assert_that(detail[f"{column}3"].source.value == label)
            detail_cell = detail[f"{column}4"]
            summary_cell = summary[f"{column}29"]
            assert_that(detail_cell.column_name == f"leave_loading_{frequency}_{bound}")
            assert_that(summary_cell.column_name == f"salary_{frequency}_{bound}")
            assert_that(detail_cell.unit == summary_cell.unit == unit)
