# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise economic invariants on the delivered formula and rate interfaces."""

import math

import polars as pl
from hypothesis import given
from hypothesis import strategies as st

from microcosting_healthworkforce import config
from microcosting_healthworkforce.calculations import run_calculation_pipeline
from microcosting_healthworkforce.formula_engine import apply_formulas, load_formulas
from microcosting_healthworkforce.numeric import numeric
from microcosting_healthworkforce.polars_rates import annual_to_rates
from tests.checks import assert_that

FORMULAS = load_formulas(config.FORMULAS_FILE_PATH)
SALARY = "Base Salary_Mid-point"
DEVELOPMENT = "Grade(s)_Professional Development Allowance ($)"
PRODUCTIVITY = "Grade(s)_Average productive time (%)"
HOURS = "Grade(s)_Hours per week"
INDEXATION = "Grade(s)_Indexation per annum (%)"
MIDPOINT = "Calculated_Cost_Mid_Y0"


@given(st.integers(0, 1000000), st.integers(1, 80))
def test_hourly_rate_recovers_annual_amount(salary: int, hours: int) -> None:
    """Annual and hourly valuations agree at the contracted hours."""
    frame = pl.DataFrame(
        {"Grade(s)_Hours per week": [hours], "Calculated_Cost_LL_Y0": [salary]},
    )
    rate = annual_to_rates(frame).item(0, "Calculated_Hourly_LL_Y0")
    assert_that(math.isclose(rate * 52 * hours, salary))


def two_worker_inputs(
    salary: int,
    development: int,
    productivity: float,
    hours: int,
) -> pl.DataFrame:
    """Create two synthetic rows under the delivered input mappings."""
    mapping = FORMULAS["outputs"][1].get("parameter_mapping", {})
    return pl.DataFrame(
        {
            **{column: [0, 0] for column in mapping.values()},
            "Jurisdiction": ["VIC", "QLD"],
            "Personnel type": ["Example", "Example"],
            SALARY: [salary, salary + 1],
            DEVELOPMENT: [development, development],
            PRODUCTIVITY: [productivity, productivity],
            HOURS: [hours, hours],
            INDEXATION: [0.0, 0.0],
            "Base Salary + Costs_LL": [20, 30],
            "Base Salary + Costs_UL": [40, 50],
        },
    )


@given(
    salary=st.integers(1, 1_000_000),
    development=st.integers(0, 10_000),
    productive_percent=st.integers(1, 50),
    scale=st.integers(2, 5),
)
def test_midpoint_salary_and_productivity_properties(
    salary: int,
    development: int,
    productive_percent: int,
    scale: int,
) -> None:
    """Check positive costs under salary scaling and productive time changes."""
    inputs = two_worker_inputs(salary, development, productive_percent / 100, 38)
    baseline = apply_formulas(inputs, FORMULAS)
    amount = numeric(baseline.item(0, MIDPOINT))
    salary_only = apply_formulas(
        inputs.with_columns(pl.col(SALARY) * scale),
        FORMULAS,
    )
    scaled = apply_formulas(
        inputs.with_columns(pl.col(SALARY) * scale, pl.col(DEVELOPMENT) * scale),
        FORMULAS,
    )
    more_productive = apply_formulas(
        inputs.with_columns(pl.col(PRODUCTIVITY) * 2),
        FORMULAS,
    )
    assert_that(numeric(salary_only.item(0, MIDPOINT)) > amount)
    assert_that(math.isclose(numeric(scaled.item(0, MIDPOINT)), amount * scale))
    assert_that(math.isclose(numeric(more_productive.item(0, MIDPOINT)), amount / 2))
    assert_that(
        scaled["Calculated_Cost_LL_Y0"].equals(baseline["Calculated_Cost_LL_Y0"]),
    )
    assert_that(
        scaled["Calculated_Cost_UL_Y0"].equals(baseline["Calculated_Cost_UL_Y0"]),
    )


@given(
    salary=st.integers(1, 1_000_000),
    hours=st.integers(1, 80),
    basis_points=st.integers(1, 1_000),
)
def test_projection_preserves_year_zero_and_row_identity(
    salary: int,
    hours: int,
    basis_points: int,
) -> None:
    """Check projection recurrence, row isolation and order independence."""
    inputs = two_worker_inputs(salary, 0, 1.0, hours)
    baseline = run_calculation_pipeline(inputs, FORMULAS)
    rate = basis_points / 10_000
    changed = inputs.with_columns(
        pl.when(pl.col("Jurisdiction") == "VIC")
        .then(rate)
        .otherwise(pl.col(INDEXATION))
        .alias(INDEXATION),
    )
    projected = run_calculation_pipeline(changed, FORMULAS)
    permuted = run_calculation_pipeline(changed.reverse(), FORMULAS)
    assert_that(projected[MIDPOINT].equals(baseline[MIDPOINT]))
    assert_that(
        numeric(projected.item(0, "Calculated_Cost_Mid_Y1"))
        > numeric(
            baseline.item(0, "Calculated_Cost_Mid_Y1"),
        ),
    )
    assert_that(
        math.isclose(
            numeric(projected.item(0, "Calculated_Cost_Mid_Y2")),
            numeric(projected.item(0, "Calculated_Cost_Mid_Y1")) * (1 + rate),
        ),
    )
    assert_that(projected.row(1) == baseline.row(1))
    assert_that(projected.equals(permuted.reverse()))
