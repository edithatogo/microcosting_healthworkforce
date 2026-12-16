# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Require both PSA entry points to execute the entire declared finite model."""

import argparse
import json
from hashlib import sha256
from stat import S_IMODE, S_IRUSR, S_IWUSR
from typing import Any, cast
from unittest.mock import patch
lazy from pathlib import Path

import polars as pl
import pytest
from numpy.random import default_rng

from microcosting_healthworkforce.contracts import parameter_mapping
from microcosting_healthworkforce.formula_engine import apply_formulas, prepare_formulas
from microcosting_healthworkforce.psa_analysis import run_psa_analysis
from microcosting_healthworkforce.workbook_run import WorkforceRun
from tests.checks import assert_that
lazy from microcosting_healthworkforce.contracts import FormulaDocument


@pytest.fixture
def simulation() -> dict[str, Any]:
    """Provide a two-role calculation with an observable sampled effect."""
    return {
        "frame": pl.DataFrame({"salary": [100.0, 200.0], "rate": [0.0, 0.0]}),
        "formulas": {
            "formulas": [
                {
                    "id": "cost",
                    "expression": "salary * (1 + rate)",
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
        },
        "scenarios": [
            {
                "parameter_to_vary": "rate",
                "distribution": {"type": "normal", "mean": 1.0, "std_dev": 0.0},
            },
        ],
        "iterations": 1,
        "seed": 20261103,
    }


def execute(entrypoint: str, inputs: dict[str, Any], folder: Path) -> pl.DataFrame:
    """Exercise the real API or runner, including its persisted result."""
    if entrypoint == "api":
        return run_psa_analysis(
            inputs["frame"],
            inputs["formulas"],
            apply_formulas,
            inputs["scenarios"],
            inputs["iterations"],
            seed=inputs["seed"],
        )
    args = argparse.Namespace(
        output_dir=str(folder),
        psa_iterations=inputs["iterations"],
        seed=inputs["seed"],
        record_psa_draws=inputs.get("record_psa_draws", False),
    )
    runner = WorkforceRun(args)
    runner.frame = inputs["frame"]
    runner.formulas = cast("FormulaDocument", inputs["formulas"])
    runner.mapping = parameter_mapping(inputs["formulas"])
    spec_path = folder / "scenarios.json"
    spec_path.write_text(json.dumps(inputs["scenarios"]))
    with patch(
        "microcosting_healthworkforce.workbook_run.config.PSA_SCENARIOS_FILE_PATH",
        str(spec_path),
    ):
        runner.run_psa()
    return pl.read_csv(folder / "psa_results.csv")


@pytest.mark.parametrize("entrypoint", ["api", "runner"])
@pytest.mark.parametrize(
    "scenario",
    [
        {
            "parameter_to_vary": "typo",
            "distribution": {"type": "normal", "mean": 1.0, "std_dev": 0.0},
        },
        {"parameter_to_vary": "rate", "distribution": {"type": "unknown"}},
        {
            "parameter_to_vary": "rate",
            "distribution": {"type": "normal", "mean": float("nan"), "std_dev": 0.0},
        },
        {
            "parameter_to_vary": "rate",
            "distribution": {"type": "uniform", "min": 2.0, "max": 1.0},
        },
        {
            "parameter_to_vary": "rate",
            "distribution": {"type": "triangular", "min": 0.0, "mode": 3.0, "max": 2.0},
        },
    ],
)
def test_invalid_scenario_fails_before_output(
    entrypoint: str,
    scenario: dict[str, Any],
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Catch silent omission of requested uncertainty or invalid distribution data."""
    simulation["scenarios"] = [scenario]
    with pytest.raises(ValueError, match=r"unmapped|validation error"):
        execute(entrypoint, simulation, tmp_path)
    assert_that(not (tmp_path / "psa_results.csv").exists())
    if entrypoint == "runner":
        failure = json.loads((tmp_path / "psa_failure.json").read_text())
        assert_that(failure["status"] == "failed")
        assert_that("draw_application" not in failure)
        assert_that(
            failure["sha256"]["scenario_file"]
            == sha256((tmp_path / "scenarios.json").read_bytes()).hexdigest(),
        )


@pytest.mark.parametrize("entrypoint", ["api", "runner"])
@pytest.mark.parametrize("iterations", [0, -1, True])
def test_nonpositive_or_boolean_iterations_rejected(
    entrypoint: str,
    iterations: int,
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Catch empty simulations or bool-to-int coercion of run length."""
    simulation["iterations"] = iterations
    with pytest.raises(ValueError, match="iterations"):
        execute(entrypoint, simulation, tmp_path)


@pytest.mark.parametrize("entrypoint", ["api", "runner"])
def test_duplicate_parameter_rejected(
    entrypoint: str,
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Catch a later draw silently overwriting an earlier parameter definition."""
    simulation["scenarios"] *= 2
    with pytest.raises(ValueError, match="unique"):
        execute(entrypoint, simulation, tmp_path)


@pytest.mark.parametrize("entrypoint", ["api", "runner"])
@pytest.mark.parametrize("bad_salary", [None, float("inf")])
def test_incomplete_or_nonfinite_cost_rows_rejected(
    entrypoint: str,
    bad_salary: float | None,
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Catch a finite-looking mean that omitted a missing or invalid role cost."""
    simulation["frame"] = pl.DataFrame(
        {"salary": [bad_salary, 200.0], "rate": [0.0, 0.0]},
    )
    with pytest.raises(ValueError, match="finite numeric cost"):
        execute(entrypoint, simulation, tmp_path)
    assert_that(not (tmp_path / "psa_results.csv").exists())


def test_api_and_runner_agree_on_seeded_valid_model(
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Catch differing draw order or aggregation between the real entry points."""
    simulation["iterations"] = 3
    simulation["scenarios"][0]["distribution"]["std_dev"] = 0.1
    api = execute("api", simulation, tmp_path)
    runner = execute("runner", simulation, tmp_path)
    assert_that(api.equals(runner))
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    assert_that(receipt["qualification"] == "exploratory")
    assert_that(
        receipt["draw_application"]
        == {
            "parameter_sampling": "independent",
            "sharing": "common_across_rows",
        },
    )
    assert_that(receipt["seed"] == simulation["seed"])
    assert_that(receipt["iterations"] == runner.height)
    assert_that(receipt["workforce_rows"] == simulation["frame"].height)
    assert_that(receipt["sha256"]["workbook"] is None)
    for field, name in (
        ("results_csv", "psa_results.csv"),
        ("scenario_file", "scenarios.json"),
    ):
        expected_digest = sha256((tmp_path / name).read_bytes()).hexdigest()
        assert_that(receipt["sha256"][field] == expected_digest)


def test_workbook_reports_sampled_columns_without_retaining_draws(
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Count draws separately from baseline rows under custom column bindings."""
    mapping = {
        "productive_time_factor": "time",
        "professional_development_allowance": "training",
        "super_rate": "rate",
    }
    simulation["frame"] = pl.DataFrame(
        {"time": [1.0, 1.0], "training": [0.0, 5.0], "rate": [0.1, 0.2]},
    )
    formula = simulation["formulas"]["formulas"][0]
    formula.update(parameters=list(mapping), expression=" + ".join(mapping))
    simulation["formulas"]["outputs"][0]["parameter_mapping"] = mapping
    simulation["seed"] = 14  # Two above one, one negative and one in (0, 1].
    simulation["iterations"] = 4
    simulation["scenarios"] = [
        {
            "parameter_to_vary": name,
            "distribution": {"type": "normal", "mean": mean, "std_dev": deviation},
        }
        for name, (mean, deviation) in zip(
            mapping,
            [(1.0, 1.0), (2.0, 0.0), (0.1, 0.0)],
            strict=True,
        )
    ]
    result = execute("runner", simulation, tmp_path)
    assert_that(result.equals(execute("api", simulation, tmp_path)))
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    assert_that(
        receipt["draw_application"]
        == {
            "parameter_sampling": "independent",
            "sharing": "common_across_rows",
            "productive_time_above_one_draws": 2,
            "productive_time_nonpositive_draws": 1,
            "allowance_positive_draws": 4,
            "allowance_zero_baseline_rows": 1,
            "distinct_baseline_super_rates": 2,
        },
    )
    assert_that("draws_file" not in receipt)
    assert_that(not list(tmp_path.glob("*.jsonl")))


def test_builtin_psa_reuses_a_plan_per_declared_model(
    simulation: dict[str, Any],
) -> None:
    """The optimized path matches an eager caller and rereads changed formulas."""
    frame = simulation["frame"]
    formulas = simulation["formulas"]
    scenarios = simulation["scenarios"]
    scenarios[0]["distribution"]["std_dev"] = 0.1
    expected_preparations = 2

    def eager(data: pl.DataFrame, spec: dict[str, Any]) -> pl.DataFrame:
        return apply_formulas(data, spec)

    with patch(
        "microcosting_healthworkforce.psa_analysis.prepare_formulas",
        wraps=prepare_formulas,
    ) as prepare:
        before = run_psa_analysis(frame, formulas, apply_formulas, scenarios, 3)
        eager_before = run_psa_analysis(frame, formulas, eager, scenarios, 3)
        assert_that(before.equals(eager_before))
        assert_that(prepare.call_count == 1)
        formulas["formulas"][0]["expression"] = "salary * (1 + rate) * 2"
        after = run_psa_analysis(frame, formulas, apply_formulas, scenarios, 3)
        eager_after = run_psa_analysis(frame, formulas, eager, scenarios, 3)
        assert_that(after.equals(eager_after))
        assert_that(not before.equals(after))
        assert_that(prepare.call_count == expected_preparations)


@pytest.mark.parametrize("entrypoint", ["api", "runner"])
def test_psa_rejects_a_substituted_workforce_row(
    entrypoint: str,
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """A second copy of a role cannot replace the same number of expected rows."""
    simulation["frame"] = simulation["frame"].with_columns(
        pl.Series("Jurisdiction", ["QLD", "QLD"]),
        pl.Series("Personnel type", ["Role A", "Role B"]),
    )
    calculate = apply_formulas

    def substitute(frame: pl.DataFrame, formulas: dict[str, Any]) -> pl.DataFrame:
        result = calculate(frame, formulas)
        return pl.concat([result.head(1), result.head(1)])

    with (
        patch(f"{__name__}.apply_formulas", substitute),
        patch("microcosting_healthworkforce.workbook_run.apply_formulas", substitute),
        pytest.raises(ValueError, match="workforce row identities"),
    ):
        execute(entrypoint, simulation, tmp_path)
    assert_that(not (tmp_path / "psa_results.csv").exists())
    assert_that(not (tmp_path / "psa_provenance.json").exists())


def test_gamma_applies_common_draws_to_api_and_runner(
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Compare both entry points with the seeded gamma draw and manual cost."""
    simulation["iterations"] = 3
    simulation["scenarios"][0]["distribution"] = {
        "type": "gamma",
        "shape": 2.5,
        "scale": 0.1,
    }
    simulation["record_psa_draws"] = True
    api = execute("api", simulation, tmp_path)
    runner = execute("runner", simulation, tmp_path)
    draws = default_rng(simulation["seed"]).gamma(2.5, 0.1, 3)
    expected = [150.0 * (1.0 + float(draw)) for draw in draws]
    assert_that(api.equals(runner))
    assert_that(api["mean_cost"].to_list() == pytest.approx(expected))
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    archive = tmp_path / receipt["draws_file"]
    data = archive.read_bytes()
    assert_that(receipt["sha256"]["draws_jsonl"] == sha256(data).hexdigest())
    assert_that(S_IMODE(archive.stat().st_mode) == (S_IRUSR | S_IWUSR))
    records = [json.loads(line) for line in data.splitlines()]
    assert_that(
        records
        == [
            {"iteration": i, "values_by_column": {"rate": float(draw)}}
            for i, draw in enumerate(draws, start=1)
        ],
    )
    original_manifest = (tmp_path / "psa_provenance.json").read_bytes()
    original_costs = (tmp_path / "psa_results.csv").read_bytes()
    simulation["scenarios"][0]["parameter_to_vary"] = "unmapped"
    with pytest.raises(ValueError, match="unmapped"):
        execute("runner", simulation, tmp_path)
    assert_that((tmp_path / "psa_provenance.json").read_bytes() == original_manifest)
    assert_that((tmp_path / "psa_results.csv").read_bytes() == original_costs)
    assert_that(archive.read_bytes() == data)


@pytest.mark.parametrize(
    ("parameter", "value"),
    [("shape", 0.0), ("scale", float("inf"))],
)
def test_gamma_requires_positive_finite_parameters(
    parameter: str,
    value: float,
    simulation: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Invalid choices fail before drawing or writing a cost result."""
    simulation["scenarios"][0]["distribution"] = {
        "type": "gamma",
        "shape": 2.5,
        "scale": 0.1,
    }
    simulation["scenarios"][0]["distribution"][parameter] = value
    with pytest.raises(ValueError, match=parameter):
        execute("runner", simulation, tmp_path)
    assert_that(not (tmp_path / "psa_results.csv").exists())
