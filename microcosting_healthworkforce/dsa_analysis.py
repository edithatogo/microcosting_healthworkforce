# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
# src/dsa_analysis.py
"""Evaluate declared deterministic workforce scenarios."""

import json
import logging
from pathlib import Path
from typing import Any
lazy from collections.abc import Callable

import polars as pl

from microcosting_healthworkforce.contracts import (
    DSAScenario,
    dsa_changes,
    parameter_mapping,
    validate_dsa_scenarios,
)
from microcosting_healthworkforce.numeric import numeric

logger = logging.getLogger(__name__)


def load_dsa_scenarios(file_path: str) -> list[DSAScenario]:
    """Load the DSA scenario definitions from a specified JSON file."""
    try:
        with Path(file_path).open() as f:
            scenarios = json.load(f)
    except FileNotFoundError as error:
        message = f"DSA scenarios file not found at: {file_path}"
        raise FileNotFoundError(message) from error
    except json.JSONDecodeError as error:
        message = f"Invalid JSON format in DSA scenarios file: {file_path}"
        raise ValueError(message) from error
    return validate_dsa_scenarios(scenarios)


def apply_dsa_scenario(
    data: pl.DataFrame,
    mapping: dict[str, str],
    scenario: DSAScenario,
) -> pl.DataFrame:
    """Apply perturbations to the selected rows of the raw workforce inputs."""
    name = scenario["name"]
    filters = scenario.get("row_filter") or {}
    unknown_filters = sorted(set(filters).difference(data.columns))
    if unknown_filters:
        message = f"DSA scenario {name!r} filters unknown columns: {unknown_filters}"
        raise ValueError(message)
    mask = pl.lit(value=True)
    for key, value in filters.items():
        mask = mask & (pl.col(key) == value)
    schema = data.schema
    varied_columns: set[str] = set()
    for parameter, variation in dsa_changes(scenario):
        column = mapping.get(parameter)
        if column is None:
            message = f"DSA scenario {name!r} has unknown parameter {parameter!r}"
            raise ValueError(message)
        if column not in schema or not schema[column].is_numeric():
            message = f"DSA parameter {parameter!r} requires numeric column {column!r}"
            raise ValueError(message)
        if column in varied_columns:
            message = f"DSA scenario {name!r} varies column {column!r} twice"
            raise ValueError(message)
        varied_columns.add(column)
        old = pl.col(column)
        value = variation["value"]
        changed = (
            old * (1 + value) if variation["type"] == "percentage" else old + value
        )
        data = data.with_columns(
            pl.when(mask).then(changed).otherwise(old).alias(column),
        )
    return data


def run_dsa_analysis(
    base_case_df: pl.DataFrame,
    formulas_data: dict[str, Any],
    calculation_pipeline: Callable[[pl.DataFrame, dict[str, Any]], pl.DataFrame],
    scenarios: object,
) -> dict[str, pl.DataFrame]:
    """Run a series of Deterministic Sensitivity Analysis scenarios."""
    dsa_results: dict[str, pl.DataFrame] = {}

    param_to_col_map = parameter_mapping(formulas_data)
    derived = [
        output["name"] + "_Y0"
        for output in formulas_data.get("outputs", [])
        if "name" in output
    ]
    for scenario in validate_dsa_scenarios(scenarios):
        scenario_name = scenario["name"]
        logger.info("Running scenario: %s", scenario_name)
        scenario_df = apply_dsa_scenario(base_case_df, param_to_col_map, scenario)
        dsa_results[scenario_name] = calculation_pipeline(
            scenario_df.drop(derived, strict=False),
            formulas_data,
        )

    return dsa_results


def report_dsa_results(
    dsa_results: dict[str, pl.DataFrame],
    base_case_results: pl.DataFrame,
) -> None:
    """Print a summary report of the DSA results."""
    logger.info("--- DSA Results Summary (showing Year 0 Mid-point Cost) ---")
    base_case_cost = numeric(base_case_results["Calculated_Cost_Mid_Y0"].mean())
    logger.info("Base Case Average Cost: %s", format(base_case_cost, ",.2f"))

    for scenario_name, result_df in dsa_results.items():
        scenario_cost = numeric(result_df["Calculated_Cost_Mid_Y0"].mean())
        percentage_change = ((scenario_cost - base_case_cost) / base_case_cost) * 100
        logger.info(
            "  - %s | Result: %s | Change: %s%%",
            format(scenario_name, "<25"),
            format(scenario_cost, ",.2f"),
            format(percentage_change, "+.2f"),
        )
