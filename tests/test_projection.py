# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit workbook indexation on aligned salary-dependent cost bases."""

from decimal import Decimal

import polars as pl
import pytest

from microcosting_healthworkforce.projection import (
    project_costs,
    project_workbook_costs,
    project_workbook_pda_amount,
    project_workbook_vehicle_amounts,
)
from tests.checks import assert_that


def test_workbook_projection_uses_simple_indexation_and_fixed_cost() -> None:
    """Preserve each tier and index only the salary-dependent portion."""
    base = pl.DataFrame(
        {
            "Calculated_Cost_LL_Y0": [100000, 100000],
            "Calculated_Cost_Mid_Y0": [110000, 110000],
            "Calculated_Cost_UL_Y0": [120000, 120000],
        },
    )
    result = project_workbook_costs(
        base,
        pl.Series([0.015, 0.0]),
        pl.Series([10000, 10000]),
    )
    tiers = ("LL", "Mid", "UL")
    workbook_horizon = 5
    legacy_horizon = 6
    historical_execution = project_costs(
        base,
        pl.DataFrame({"Grade(s)_Indexation per annum (%)": [0.015, 0.0]}),
    )
    assert_that(
        result.columns
        == [
            f"Calculated_Cost_{tier}_Y{year}"
            for year in range(workbook_horizon)
            for tier in tiers
        ],
    )
    assert_that(
        historical_execution.columns
        == [
            f"Calculated_Cost_{tier}_Y{year}"
            for year in range(legacy_horizon)
            for tier in tiers
        ],
    )
    assert_that(
        result["Calculated_Cost_Mid_Y1"].to_list()
        == pytest.approx([110015, 110000], abs=1e-8, rel=0),
    )
    assert_that(
        result["Calculated_Cost_LL_Y4"].to_list()
        == pytest.approx([100054, 100000], abs=1e-8, rel=0),
    )
    assert_that(
        result["Calculated_Cost_Mid_Y4"].to_list()
        == pytest.approx([110060, 110000], abs=1e-8, rel=0),
    )
    assert_that(
        result["Calculated_Cost_UL_Y4"].to_list()
        == pytest.approx([120066, 120000], abs=1e-8, rel=0),
    )
    assert_that(
        project_workbook_costs(
            base,
            pl.Series([0.015, 0.0]),
            pl.Series([10000, 10000]),
            num_years=0,
        ).equals(base),
    )
    with pytest.raises(ValueError, match="align"):
        project_workbook_costs(base, pl.Series([0.015]), pl.Series([10000, 10000]))
    with pytest.raises(ValueError, match="finite"):
        project_workbook_costs(
            base,
            pl.Series([0.015, None]),
            pl.Series([10000, 10000]),
        )


def test_vehicle_projection_rounds_each_carried_amount() -> None:
    """A half-dollar tie rounds up and the rounded amount feeds the next month."""
    rates = (Decimal("0.005"), Decimal("0.005"))
    assert_that(project_workbook_vehicle_amounts(Decimal(100), rates) == (101, 102))
    assert_that(project_workbook_vehicle_amounts(None, rates) == (0, 0))
    with pytest.raises(ValueError, match="indexation rates"):
        project_workbook_vehicle_amounts(Decimal(100), (Decimal("NaN"),))


def test_pda_projection_preserves_binary_rounding_boundary() -> None:
    """Replay the cached binary rounding on either side of a boundary."""
    assert_that(project_workbook_pda_amount(1.15, 1) == pytest.approx(1.1))
    assert_that(project_workbook_pda_amount(1.16, 1) == pytest.approx(1.2))
    with pytest.raises(ValueError, match="finite"):
        project_workbook_pda_amount(100, float("nan"))
