# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise opt-in PSA aggregation against independently calculated examples."""

import argparse
import json
from hashlib import sha256
from typing import Any
lazy from pathlib import Path

import polars as pl
import pytest

from microcosting_healthworkforce.main import main
from microcosting_healthworkforce.psa_analysis import (
    PSAWeighting,
    StatisticalWeight,
    run_psa_analysis,
)
from microcosting_healthworkforce.psa_simulation import complete_mean_cost
from microcosting_healthworkforce.workbook_run import WorkforceRun
from tests.checks import assert_that


def reverse_calculation(frame: pl.DataFrame, _document: dict[str, Any]) -> pl.DataFrame:
    """Return workforce rows in a different order from the input."""
    return frame.with_columns(
        (pl.col("salary") * pl.col("rate")).alias("Calculated_Cost_Mid_Y0"),
    ).reverse()


@pytest.fixture
def weighted_inputs() -> dict[str, Any]:
    """Two distinct synthetic roles and one deterministic shared draw."""
    return {
        "base_case_df": pl.DataFrame(
            {
                "Jurisdiction": ["A", "B"],
                "Personnel type": ["one", "two"],
                "salary": [100.0, 400.0],
                "rate": [0.0, 0.0],
            },
        ),
        "formulas_data": {"outputs": [{"parameter_mapping": {"rate": "rate"}}]},
        "calculation_pipeline": reverse_calculation,
        "scenarios": [
            {
                "parameter_to_vary": "rate",
                "distribution": {"type": "normal", "mean": 1.0, "std_dev": 0.0},
            },
        ],
        "iterations": 2,
    }


def test_explicit_weights_follow_identity_and_preserve_the_draws(
    weighted_inputs: dict[str, Any],
) -> None:
    """1:3 weights give 325 per unit draw, regardless of row order."""
    weighted_inputs["scenarios"][0]["distribution"]["std_dev"] = 0.1
    weights = pl.DataFrame(
        {
            "Jurisdiction": ["B", "A"],
            "Personnel type": ["two", "one"],
            "weight": [3.0, 1.0],
        },
    )
    legacy_draws: list[dict[str, float]] = []
    weighted_draws: list[dict[str, float]] = []
    legacy = run_psa_analysis(
        **weighted_inputs,
        record_draw=lambda _i, draw: legacy_draws.append(dict(draw)),
    )
    weighted = run_psa_analysis(
        **weighted_inputs,
        row_weights=weights,
        weight_basis="synthetic workload",
        record_draw=lambda _i, draw: weighted_draws.append(dict(draw)),
    )
    assert_that(weighted_draws == legacy_draws)
    assert_that(legacy_draws[0]["rate"] != legacy_draws[1]["rate"])
    assert_that(
        legacy["mean_cost"].to_list()
        == pytest.approx([250.0 * draw["rate"] for draw in legacy_draws]),
    )
    assert_that(
        weighted["mean_cost"].to_list()
        == pytest.approx([325.0 * draw["rate"] for draw in weighted_draws]),
    )


@pytest.mark.parametrize(
    "rows",
    [
        [("A", "one", 1.0)],
        [("A", "one", 1.0), ("A", "one", 1.0)],
        [("A", "one", -1.0), ("B", "two", 2.0)],
        [("A", "one", 0.0), ("B", "two", 0.0)],
        [("A", "one", float("nan")), ("B", "two", 1.0)],
        [("A", "one", float("inf")), ("B", "two", 1.0)],
    ],
)
def test_invalid_weights_fail_before_any_draw(
    weighted_inputs: dict[str, Any],
    rows: list[tuple[str, str, float]],
) -> None:
    """Missing, duplicate, negative, nonfinite or all-zero weights are invalid."""
    draws: list[dict[str, float]] = []
    weights = pl.DataFrame(
        rows,
        schema=["Jurisdiction", "Personnel type", "weight"],
        orient="row",
    )
    with pytest.raises(ValueError, match="weight"):
        run_psa_analysis(
            **weighted_inputs,
            row_weights=weights,
            weight_basis="synthetic workload",
            record_draw=lambda _i, draw: draws.append(dict(draw)),
        )
    assert_that(draws == [])


def test_weighting_requires_an_explicit_basis(weighted_inputs: dict[str, Any]) -> None:
    """A weight vector cannot silently become an unlabeled estimand."""
    weights = pl.DataFrame(
        {
            "Jurisdiction": ["A", "B"],
            "Personnel type": ["one", "two"],
            "weight": [1, 3],
        },
    )
    with pytest.raises(ValueError, match="basis"):
        run_psa_analysis(**weighted_inputs, row_weights=weights)
    with pytest.raises(ValueError, match="weight"):
        run_psa_analysis(**weighted_inputs, weight_basis="synthetic workload")


def test_weight_scaling_does_not_overflow(weighted_inputs: dict[str, Any]) -> None:
    """Finite weights need not sum to a finite float before normalization."""
    weights = pl.DataFrame(
        {
            "Jurisdiction": ["A", "B"],
            "Personnel type": ["one", "two"],
            "weight": [1e308, 1e308],
        },
    )
    result = run_psa_analysis(
        **weighted_inputs,
        row_weights=weights,
        weight_basis="synthetic equal weights",
    )
    assert_that(result["mean_cost"].to_list() == [250.0, 250.0])


def test_weighted_input_identities_must_be_unique(
    weighted_inputs: dict[str, Any],
) -> None:
    """A single weight cannot disambiguate two identical workforce rows."""
    weighted_inputs["base_case_df"] = weighted_inputs["base_case_df"].with_columns(
        pl.lit("A").alias("Jurisdiction"),
        pl.lit("one").alias("Personnel type"),
    )
    weights = pl.DataFrame(
        {"Jurisdiction": ["A"], "Personnel type": ["one"], "weight": [1.0]},
    )
    with pytest.raises(ValueError, match="weights"):
        run_psa_analysis(
            **weighted_inputs,
            row_weights=weights,
            weight_basis="synthetic workload",
        )


def test_resolved_weights_are_independent_of_draws_and_input_order(
    weighted_inputs: dict[str, Any],
) -> None:
    """Expose one immutable, identity-sorted record for each weighted run."""
    captured: list[PSAWeighting] = []
    weights = (
        weighted_inputs["base_case_df"]
        .select("Jurisdiction", "Personnel type")
        .with_columns(pl.Series("weight", [1, 3]))
    )
    run_psa_analysis(**weighted_inputs, record_weights=captured.append)
    assert_that(not captured)
    for table, basis in (
        (weights, "synthetic workload"),
        (weights.reverse().with_columns(pl.col("weight") * 2), "synthetic workload"),
        (weights, "headcount"),
        (weights.with_columns(pl.Series("weight", [0, 1])), "headcount"),
    ):
        run_psa_analysis(
            **weighted_inputs,
            row_weights=table,
            weight_basis=basis,
            record_weights=captured.append,
        )
    first, reordered, changed_basis, changed_weights = captured
    assert_that(
        first.rows
        == (
            StatisticalWeight(jurisdiction="A", personnel_type="one", share=0.25),
            StatisticalWeight(jurisdiction="B", personnel_type="two", share=0.75),
        ),
    )
    assert_that(first == reordered)
    assert_that(first.digest() == reordered.digest())
    assert_that(first.digest() != changed_basis.digest())
    assert_that(changed_basis.digest() != changed_weights.digest())
    assert_that(changed_weights.rows[0].share == 0.0)


def test_aggregation_rejects_unvalidated_normalized_weights() -> None:
    """The aggregation boundary cannot accept negative or incomplete weights."""
    result = pl.DataFrame(
        {
            "Jurisdiction": ["A", "B"],
            "Personnel type": ["one", "two"],
            "Calculated_Cost_Mid_Y0": [100.0, 400.0],
        },
    )
    identity = result.select("Jurisdiction", "Personnel type")
    for weights in ({("A", "one"): -1.0, ("B", "two"): 2.0}, {("A", "one"): 1.0}):
        with pytest.raises(ValueError, match="weights"):
            complete_mean_cost(
                result,
                2,
                expected_identity=identity,
                row_weights=weights,
            )


def test_cli_requires_weight_options_with_psa(monkeypatch: pytest.MonkeyPatch) -> None:
    """Do not silently ignore weights or allow an unnamed weighting basis."""
    for args in (
        ["--psa-weights", "weights.csv"],
        ["--run-psa", "--psa-weights", "weights.csv"],
        ["--run-psa", "--psa-weights", "weights.csv", "--psa-weight-basis", " "],
    ):
        monkeypatch.setattr("sys.argv", ["microcosting-healthworkforce", *args])
        with pytest.raises(SystemExit, match=r"^2$"):
            main()


def test_workbook_runner_records_weighted_input_identity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The production runner records the weight file hash and declared basis."""
    scenarios = tmp_path / "scenarios.json"
    scenarios.write_text(
        json.dumps(
            [
                {
                    "parameter_to_vary": "rate",
                    "distribution": {"type": "normal", "mean": 1.0, "std_dev": 0.0},
                },
            ],
        ),
    )
    weights = tmp_path / "weights.csv"
    weights.write_text("Jurisdiction,Personnel type,weight\nA,one,1\nB,two,3\n")
    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_run.config.PSA_SCENARIOS_FILE_PATH",
        str(scenarios),
    )

    def skip_plot(_data: object, dest: Path) -> None:
        (dest / "psa_histogram.png").touch()

    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_run.plot_psa",
        skip_plot,
    )
    runner = WorkforceRun(
        argparse.Namespace(
            output_dir=str(tmp_path),
            psa_iterations=1,
            seed=7,
            psa_weights=str(weights),
            psa_weight_basis="synthetic workload",
        ),
    )
    runner.frame = pl.DataFrame(
        {
            "Jurisdiction": ["A", "B"],
            "Personnel type": ["one", "two"],
            "salary": [100.0, 400.0],
            "rate": [0.0, 0.0],
        },
    )
    runner.formulas = {
        "formulas": [
            {
                "id": "cost",
                "expression": "salary * rate",
                "parameters": ["salary", "rate"],
            },
        ],
        "outputs": [
            {
                "name": "Calculated_Cost_Mid",
                "calculation_method": "formula",
                "uses_formula": "cost",
                "parameter_mapping": {"salary": "salary", "rate": "rate"},
            },
        ],
    }
    runner.run_psa()
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    assert_that(receipt["aggregation"] == "caller_weighted_workforce_row_mean")
    assert_that(receipt["weight_basis"] == "synthetic workload")
    assert_that(receipt["weight_rows"] == runner.frame.height)
    assert_that(receipt["positive_weight_rows"] == runner.frame.height)
    expected = {
        "basis": "synthetic workload",
        "rows": [
            {"jurisdiction": "A", "personnel_type": "one", "share": 0.25},
            {"jurisdiction": "B", "personnel_type": "two", "share": 0.75},
        ],
    }
    payload = json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()
    assert_that(receipt["sha256"]["resolved_weights"] == sha256(payload).hexdigest())
    assert_that(
        receipt["sha256"]["weights_file"] == sha256(weights.read_bytes()).hexdigest(),
    )
    assert_that(
        pl.read_csv(tmp_path / "psa_results.csv")["mean_cost"].to_list() == [325.0],
    )
    successful_results = (tmp_path / "psa_results.csv").read_bytes()
    weights.write_text("Jurisdiction,Personnel type,weight\nA,one,1\n")
    with pytest.raises(ValueError, match="weights"):
        runner.run_psa()
    assert_that((tmp_path / "psa_results.csv").read_bytes() == successful_results)
    failure = json.loads((tmp_path / "psa_failure.json").read_text())
    assert_that(failure["status"] == "failed")
    assert_that("resolved_weights" not in failure["sha256"])
    assert_that(
        failure["sha256"]["weights_file"] == sha256(weights.read_bytes()).hexdigest(),
    )
