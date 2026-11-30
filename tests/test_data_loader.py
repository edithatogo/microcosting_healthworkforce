# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Verify original workbook identity rows and positive reference costs."""

import openpyxl
import pytest

from microcosting_healthworkforce import config
from microcosting_healthworkforce.data_loader import (
    load_and_clean_data,
    load_dsa_validation_data,
)
from microcosting_healthworkforce.formula_engine import load_formulas
from microcosting_healthworkforce.numeric import numeric
from microcosting_healthworkforce.workbook_run import parameters
from tests.checks import assert_that

EXPECTED_25 = 25


def test_load_and_clean_data() -> None:
    """Retain the complete, uniquely identified workforce input table."""
    frame = load_and_clean_data(config.DATA_FILE_PATH, config.LABOUR_PRICES_SHEET)
    assert_that(frame.height == EXPECTED_25)
    assert_that(
        frame.select("Jurisdiction", "Personnel type").unique().height == EXPECTED_25,
    )
    assert_that(frame["Personnel type"].null_count() == 0)
    assert_that(numeric(frame["Base Salary_Mid-point"].min()) > 0)


def test_load_dsa_validation_data() -> None:
    """Retain every archived workforce validation row and its reference costs."""
    frame = load_dsa_validation_data(config.DATA_FILE_PATH, config.DSA_VALIDATION_SHEET)
    assert_that(frame.height == EXPECTED_25)
    assert_that(
        frame.select("Jurisdiction", "Personnel type").unique().height == EXPECTED_25,
    )
    assert_that(frame["Personnel type"].null_count() == 0)
    assert_that(numeric(frame["Superannuation Rate_Base Salary + Costs_MP"].min()) > 0)


@pytest.mark.parametrize(
    ("field", "invalid"),
    [
        ("Hours per week", 0),
        ("Professional Development Allowance ($)", -1),
        ("Average Penalties %", float("inf")),
        ("Personnel type", "Role 1"),
        ("Jurisdiction", " "),
    ],
)
def test_workforce_loader_rejects_invalid_inputs(
    field: str,
    invalid: float | str,
) -> None:
    """Apply domain checks at the actual workbook admission boundary."""
    formulas = load_formulas(config.FORMULAS_FILE_PATH)
    mapping = formulas["outputs"][1].get("parameter_mapping", {})
    headings = [
        column.removeprefix("Grade(s)_")
        for column in mapping.values()
        if column.startswith("Grade(s)_")
    ]
    headings.append("Indexation per annum (%)")
    workbook = openpyxl.Workbook()
    try:
        sheet = workbook.create_sheet(config.LABOUR_PRICES_SHEET)
        sheet.append(["Synthetic workforce input"])
        sheet.append(["Synthetic scenario"])
        sheet.append([None] * 9 + headings + [None] * 9)
        for row in range(EXPECTED_25):
            sheet.append(
                ["VIC", f"Role {row}", *([None] * 7), *([1.0] * len(headings))]
                + [100.0] * 9,
            )
        column = {"Jurisdiction": 1, "Personnel type": 2}.get(field)
        if column is None:
            column = 10 + headings.index(field)
        sheet.cell(4, column).value = invalid
        with pytest.raises(ValueError, match="Invalid workforce input"):
            parameters(workbook)
    finally:
        workbook.close()
