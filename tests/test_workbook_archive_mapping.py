# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify units, identity and source lineage for legacy sensitivity archives."""

from hashlib import sha256
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from microcosting_healthworkforce.workbook_archive_mapping import (
    PublicationComparison,
    archive_table_definitions,
    audit_sensitivity_baselines,
    compare_publication_bounds,
    replay_publication_bounds,
)
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_tables import extract_tables
from tests.checks import assert_that


def test_sensitivity_baseline_audit_preserves_conflicts_and_missing_caches() -> None:
    """Separate archived midpoint comparisons from configured DSA variations."""
    audit = audit_sensitivity_baselines(
        Path("data/Labour Model - v3, 20240328.xlsx"),
    )
    assert_that(audit.primary_sheet == "Labour - Prices")
    assert_that(audit.dsa_sheet == "Labour - Prices (DSA)")
    assert_that(audit.archive_sheet == "Labour - Prices (DSA, Values)")
    inputs = audit.input_comparisons
    expected_pairs, missing_caches = 300, 26
    assert_that(len(inputs) == expected_pairs)
    assert_that(sum(row.matches is None for row in inputs) == missing_caches)
    assert_that(
        {
            parameter: sum(
                row.matches is False for row in inputs if row.parameter == parameter
            )
            for parameter in ("superannuation", "weekly_hours", "private_practice")
        }
        == {"superannuation": 25, "weekly_hours": 13, "private_practice": 5},
    )
    example = next(
        row
        for row in inputs
        if row.jurisdiction == "vic"
        and row.personnel_type == "lab technician"
        and row.parameter == "superannuation"
    )
    assert_that(example.primary_cell.coordinate == "J4")
    assert_that(example.dsa_cell.coordinate == "K4")
    assert_that((example.primary_cell.value, example.dsa_cell.value) == (0.105, 0.11))
    salary = next(row for row in inputs if row.parameter == "salary")
    assert_that(salary.primary_cell.excel_type == "f")
    assert_that(salary.primary_cell.cached is None and salary.matches is None)

    archived = audit.archive_comparisons
    jurisdiction_matches = 250
    assert_that(len(archived) == expected_pairs)
    assert_that(sum(row.matches for row in archived) == jurisdiction_matches)
    assert_that(all(row.matches == (row.jurisdiction != "all") for row in archived))
    aggregate = next(
        row
        for row in archived
        if row.jurisdiction == "all"
        and row.personnel_type == "lab technician"
        and row.scenario == "Superannuation Rate"
    )
    assert_that(aggregate.baseline_cell.coordinate == "D29")
    assert_that(aggregate.scenario_cell.coordinate == "J29")
    assert_that(aggregate.dsa_baseline_formula.coordinate == "AV34")
    assert_that(aggregate.dsa_scenario_formula.coordinate == "BB34")
    expected_formula = "=AVERAGE(AV28,AV22,AV16,AV10,AV4)"
    assert_that(aggregate.dsa_baseline_formula.value == expected_formula)
    assert_that(aggregate.dsa_scenario_formula.excel_type == "f")


def test_sensitivity_baseline_audit_rejects_a_different_workbook(
    tmp_path: Path,
) -> None:
    """The fixed coordinates cannot silently apply to another workbook edition."""
    source = Path("data/Labour Model - v3, 20240328.xlsx")
    other = tmp_path / "other.xlsx"
    other.write_bytes(source.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="SHA-256"):
        audit_sensitivity_baselines(other)


def test_sensitivity_baseline_audit_retains_excel_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An error is neither a zero nor a numeric mismatch."""
    book = load_workbook(Path("data/Labour Model - v3, 20240328.xlsx"))
    book["Labour - Prices"]["J4"] = "#DIV/0!"
    altered = tmp_path / "error.xlsx"
    book.save(altered)
    book.close()
    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_archive_mapping.WORKBOOK_SHA256",
        sha256(altered.read_bytes()).hexdigest(),
    )
    audit = audit_sensitivity_baselines(altered)
    row = next(
        item for item in audit.input_comparisons if item.primary_cell.coordinate == "J4"
    )
    assert_that(row.primary_cell.excel_type == "e")
    assert_that(row.primary_cell.value == "#DIV/0!")
    assert_that(row.matches is None)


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
    """Record exact matches and differences against both workbook archives."""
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


def test_publication_replay_combines_salary_and_scenario_endpoints(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Vary four inputs, reverse the hours endpoints and keep other inputs fixed."""
    dsa_row = dict.fromkeys(
        ("K", "T", "W", "Z", "AC", "AF"),
        0.0,
    ) | {
        "AR": 3328.0,
        "AS": 4992.0,
        "AT": 6656.0,
        "AI": 416.0,
        "AL": 13.0,
        "AO": 0.25,
        "Q": 0.5,
        "N": 32.0,
        "O": 64.0,
        "M": 16.0,
        "J": 0.5,
        "S": 0.25,
        "V": 0.125,
    }
    expected = {
        ("annual leave", "lower"): 10.75,
        ("annual leave", "midpoint"): 15.875,
        ("annual leave", "upper"): 21.0,
        ("hours worked per week", "lower"): 5.375,
        ("hours worked per week", "upper"): 42.0,
        ("average penalties", "lower"): 11.75,
        ("public holiday penalty", "lower"): 11.25,
        ("superannuation rate", "lower"): 12.75,
    }
    book = Workbook()
    dsa = book.create_sheet("Labour - Prices (DSA)")
    dsa["A4"], dsa["B4"] = "ALL", "Example"
    for column, value in dsa_row.items():
        dsa[f"{column}4"] = value
    published = book.create_sheet("Labour - Prices (DSA, Pub)")
    targets: list[PublicationComparison] = []
    bound_columns = {"lower": "D", "midpoint": "E", "upper": "F"}
    for row, ((scenario, bound), cost) in enumerate(expected.items(), start=2):
        address = f"{bound_columns[bound]}{row}"
        published[address] = cost
        targets.append(
            PublicationComparison(
                personnel_type="example",
                jurisdiction="all",
                scenario=scenario,
                bound=bound,
                publication_cell=f"{published.title}!{address}",
                archive_cell="archive",
                baseline_cell="baseline",
                published=str(cost),
                archived="0",
                baseline="0",
                matches_archive=False,
                matches_baseline=False,
            ),
        )
    historical = tmp_path / "cached.xlsx"
    book.save(historical)

    def example_targets(_path: Path) -> tuple[PublicationComparison, ...]:
        return tuple(targets)

    module = "microcosting_healthworkforce.workbook_archive_mapping"
    monkeypatch.setattr(f"{module}.compare_publication_bounds", example_targets)
    monkeypatch.setattr(
        f"{module}.HISTORICAL_WORKBOOK_SHA256",
        sha256(historical.read_bytes()).hexdigest(),
    )
    replay = replay_publication_bounds(tmp_path / "current.xlsx", historical)
    assert_that(replay["passed"] is True)
    assert_that(replay["recovered"] == len(expected))
