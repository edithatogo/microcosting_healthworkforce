# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check five-year ALL means and extrema against identified state inputs."""

from dataclasses import replace
from fractions import Fraction

import pytest
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

from microcosting_healthworkforce.workbook_projection_audit import (
    ProjectionComparison,
    compare_all_projection_rows,
)
from tests.checks import assert_that


def example() -> tuple[Workbook, tuple[ProjectionComparison, ...]]:
    """Build a synthetic five-state, five-personnel, five-year workbook."""
    book = Workbook()
    original = book.create_sheet("source")
    saved = book.create_sheet("historical")
    states = ("VIC", "SA", "NSW", "QLD", "WA")
    first_rows = (4, 10, 16, 22, 28)
    fields = (
        ("Cost", "LL", "MIN"),
        ("Cost", "Mid", "AVERAGE"),
        ("Cost", "UL", "MAX"),
        ("Hourly", "LL", "MIN"),
        ("Hourly", "Mid", "AVERAGE"),
        ("Hourly", "UL", "MAX"),
    )
    projections: list[ProjectionComparison] = []
    for role_index in range(5):
        role = f"Role {role_index}"
        original[f"A{34 + role_index}"], original[f"B{34 + role_index}"] = "ALL", role
        for year in range(5):
            for field_index, (measure, tier, function) in enumerate(fields):
                column = get_column_letter(25 + 9 * year + field_index)
                address = f"{column}{34 + role_index}"
                refs = ",".join(
                    f"{column}{row + role_index}" for row in reversed(first_rows)
                )
                original[address] = f"={function}({refs})"
                amounts: list[float] = []
                for state_index, (state, row) in enumerate(
                    zip(states, first_rows, strict=True),
                ):
                    original[f"A{row + role_index}"] = state
                    original[f"B{row + role_index}"] = role
                    value = float(
                        1000 * year + 100 * role_index + 10 * state_index + field_index,
                    )
                    coordinate = f"{column}{row + role_index}"
                    saved[coordinate] = value
                    amounts.append(value)
                    projections.append(
                        ProjectionComparison(
                            state,
                            role,
                            coordinate,
                            year,
                            measure,
                            tier,
                            value,
                            "n",
                            value,
                            "exact",
                        ),
                    )
                saved[address] = (
                    min(amounts)
                    if tier == "LL"
                    else max(amounts)
                    if tier == "UL"
                    else sum(amounts) / len(amounts)
                )
    return book, tuple(projections)


def test_all_projection_retains_state_sources_and_errors() -> None:
    """ALL means and extrema preserve source addresses, errors and missing caches."""
    book, projections = example()
    source = book["source"]
    saved = book["historical"]
    saved["Z4"] = "#DIV/0!"
    saved["Z34"] = None
    saved["Y34"] = 999.0
    rows = compare_all_projection_rows(source, saved, projections)
    by_address = {row.coordinate: row for row in rows}
    expected_outputs, expected_sources = 150, 750
    assert_that(len(rows) == expected_outputs)
    assert_that(sum(len(row.sources) for row in rows) == expected_sources)
    assert_that(by_address["Y34"].aggregation == "minimum")
    assert_that(by_address["Y34"].status == "different")
    assert_that(by_address["Z34"].aggregation == "mean")
    assert_that(by_address["Z34"].status == "missing_cache")
    assert_that(by_address["Z34"].sources[0].status == "excel_error")
    assert_that(by_address["Z34"].sources[0].historical_value == "#DIV/0!")
    assert_that(by_address["Z34"].sources[0].coordinate == "Z4")
    expected_mean = 21
    assert_that(Fraction(by_address["Z34"].model_value) == expected_mean)
    assert_that(by_address["AA34"].aggregation == "maximum")
    assert_that(by_address["AA34"].status == "exact")
    final_year = 4
    assert_that(by_address["BN38"].year == final_year)
    book.close()


def test_all_projection_rejects_changed_source_formulas_and_labels() -> None:
    """A state omission or changed personnel label cannot inherit a passing audit."""
    book, projections = example()
    source = book["source"]
    saved = book["historical"]
    source["Y34"] = "=MIN(Y28,Y22,Y16,Y10)"
    with pytest.raises(ValueError, match="formula"):
        compare_all_projection_rows(source, saved, projections)
    source["Y34"] = "=MIN(Y28,Y22,Y16,Y10,Y4)"
    source["B10"] = "Different role"
    with pytest.raises(ValueError, match="identities"):
        compare_all_projection_rows(source, saved, projections)
    book.close()


def test_all_projection_rejects_missing_or_misaddressed_inputs() -> None:
    """The aggregation requires every unique model identity and source coordinate."""
    book, projections = example()
    source = book["source"]
    saved = book["historical"]
    with pytest.raises(ValueError, match="750 distinct"):
        compare_all_projection_rows(source, saved, projections[:-1])
    with pytest.raises(ValueError, match="750 distinct"):
        compare_all_projection_rows(source, saved, (*projections[:-1], projections[0]))
    changed = (replace(projections[0], coordinate="Y5"), *projections[1:])
    with pytest.raises(ValueError, match="identity or address"):
        compare_all_projection_rows(source, saved, changed)
    book.close()
