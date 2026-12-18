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
from microcosting_healthworkforce.main import main
from microcosting_healthworkforce.psa_analysis import (
    parse_psa_scenarios,
    run_psa_analysis,
)
from microcosting_healthworkforce.psa_simulation import SimulationSpec, parameter_draws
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
    spec_path = folder / "scenarios.json"
    args.psa_scenarios = str(spec_path)
    runner = WorkforceRun(args)
    runner.frame = inputs["frame"]
    runner.formulas = cast("FormulaDocument", inputs["formulas"])
    runner.mapping = parameter_mapping(inputs["formulas"])
    spec_path.write_text(json.dumps(inputs["scenarios"]))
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
            "baseline_support": {
                "rate": {"below": 0, "within": 2, "above": 0, "unknown": 0},
            },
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
            "baseline_support": {
                "super_rate": {"below": 0, "within": 1, "above": 1, "unknown": 0},
                "productive_time_factor": {
                    "below": 0,
                    "within": 2,
                    "above": 0,
                    "unknown": 0,
                },
                "professional_development_allowance": {
                    "below": 1,
                    "within": 0,
                    "above": 1,
                    "unknown": 0,
                },
            },
            "productive_time_above_one_draws": 2,
            "productive_time_nonpositive_draws": 1,
            "allowance_positive_draws": 4,
            "allowance_zero_baseline_rows": 1,
            "distinct_baseline_super_rates": 2,
        },
    )
    assert_that("draws_file" not in receipt)
    assert_that(not list(tmp_path.glob("*.jsonl")))


@pytest.mark.parametrize(
    ("distribution", "expected"),
    [
        ({"type": "triangular", "min": 0, "mode": 500, "max": 2000}, (1, 3, 1)),
        ({"type": "gamma", "shape": 2, "scale": 50}, (1, 4, 0)),
        ({"type": "uniform", "min": 500, "max": 500}, (2, 1, 2)),
    ],
)
def test_baseline_support_counts_selected_inputs_once(
    simulation: dict[str, Any],
    tmp_path: Path,
    distribution: dict[str, object],
    expected: tuple[int, int, int],
) -> None:
    """Include endpoints and distinguish replaced null or nonfinite values."""
    simulation["frame"] = pl.DataFrame(
        {
            "salary": [1.0] * 8,
            "rate": [
                -1.0,
                0.0,
                500.0,
                2000.0,
                2000.01,
                None,
                float("nan"),
                float("inf"),
            ],
        },
    )
    simulation["scenarios"][0]["distribution"] = distribution
    simulation["iterations"] = 3
    assert_that(
        execute("runner", simulation, tmp_path).equals(
            execute("api", simulation, tmp_path),
        ),
    )
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    below, within, above = expected
    assert_that(
        receipt["draw_application"]["baseline_support"]["rate"]
        == {"below": below, "within": within, "above": above, "unknown": 3},
    )


def test_missing_baselines_do_not_count_as_zero(
    scoped: dict[str, Any],
    tmp_path: Path,
) -> None:
    """An untyped missing column can be replaced but supplies no prior amounts."""
    scoped["frame"] = scoped["frame"].with_columns(pl.lit(None).alias("training"))
    allowance = scoped["scenarios"][1]
    allowance.pop("application")
    allowance["sharing"] = sharing("jurisdiction")
    execute("runner", scoped, tmp_path)
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    info = receipt["draw_application"]
    assert_that(
        info["baseline_support"]["professional_development_allowance"]
        == {"below": 0, "within": 0, "above": 0, "unknown": 3},
    )
    assert_that("allowance_zero_baseline_rows" not in info)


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


@pytest.fixture
def scoped(simulation: dict[str, Any]) -> dict[str, Any]:
    """Use different absolute replacement rules for the two parameters."""
    mapping = {"super_rate": "rate", "professional_development_allowance": "training"}
    simulation["frame"] = pl.DataFrame(
        {
            "Jurisdiction": ["A", "B", "A"],
            "Personnel type": ["one", "one", "two"],
            "training": [0.0, 0.0, 60.0],
            "rate": [0.1, 0.2, 0.3],
        },
    )
    simulation["formulas"]["formulas"][0].update(
        parameters=list(mapping),
        expression="1000 * super_rate + professional_development_allowance",
    )
    simulation["formulas"]["outputs"][0]["parameter_mapping"] = mapping
    simulation["scenarios"] = [
        {
            "parameter_to_vary": name,
            "distribution": {"type": "normal", "mean": mean, "std_dev": 0.0},
            "application": {
                "version": 1,
                "period": "synthetic year",
                "basis": "synthetic scope comparison",
                "rows": [
                    {
                        "jurisdiction": "A",
                        "personnel_type": "two",
                        "action": "baseline",
                    },
                    {"jurisdiction": "A", "personnel_type": "one", "action": first},
                    {"jurisdiction": "B", "personnel_type": "one", "action": second},
                ],
            },
        }
        for name, mean, first, second in (
            ("super_rate", 0.5, "draw", "baseline"),
            ("professional_development_allowance", 90.0, "baseline", "draw"),
        )
    ]
    return simulation


def test_scoped_application_matches_by_identity_and_reports_affected_rows(
    scoped: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Keep both zero and nonzero baselines where the declaration requires it."""
    expected = (500 + 290 + 360) / 3
    runner = execute("runner", scoped, tmp_path)
    assert_that(runner["mean_cost"].item() == pytest.approx(expected))
    scoped["frame"] = scoped["frame"].reverse()
    assert_that(execute("api", scoped, tmp_path).equals(runner))
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    application = receipt["draw_application"]
    assert_that(application["sharing"] == "common_across_selected_rows")
    assert_that(application["allowance_zero_baseline_rows"] == 1)
    assert_that(
        application["baseline_support"]["professional_development_allowance"]
        == {"below": 1, "within": 0, "above": 0, "unknown": 0},
    )
    assert_that(application["distinct_baseline_super_rates"] == 1)
    assert_that(
        application["scopes"]["super_rate"]
        == {
            "version": 1,
            "unit": "fraction",
            "draw_rows": 1,
            "baseline_rows": 2,
            "period": "synthetic year",
            "basis": "synthetic scope comparison",
        },
    )
    assert_that(
        application["scopes"]["professional_development_allowance"]["unit"]
        == "AUD/year",
    )


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "duplicate",
        "unknown",
        "unused",
        "unkeyed",
        "blank",
        "unit",
        "version",
        "unsupported",
        "null",
        "missing_baseline",
        "duplicate_input",
    ],
)
def test_bad_scope_fails_before_any_draw(
    scoped: dict[str, Any],
    fault: str,
) -> None:
    """Never let an incomplete or ambiguous scope fall back to every row."""
    spec = scoped["scenarios"][1]["application"]
    rows = spec["rows"]
    if fault == "missing":
        rows.pop()
    elif fault == "duplicate":
        rows.append(rows[0])
    elif fault == "unknown":
        rows[0]["jurisdiction"] = "other"
    elif fault == "unused":
        rows[-1]["action"] = "baseline"
    elif fault == "unkeyed":
        scoped["frame"] = scoped["frame"].drop("Personnel type")
    elif fault == "unsupported":
        scoped["scenarios"][1]["parameter_to_vary"] = "salary"
    elif fault == "null":
        scoped["scenarios"][1]["application"] = None
    elif fault == "missing_baseline":
        scoped["frame"] = scoped["frame"].with_columns(training=pl.lit(float("nan")))
    elif fault == "duplicate_input":
        scoped["frame"] = scoped["frame"].with_columns(Jurisdiction=pl.lit("A"))
    else:
        key = "basis" if fault == "blank" else fault
        spec[key] = " "
    with (
        patch(
            "microcosting_healthworkforce.psa_simulation.sample_distribution",
        ) as draw,
        pytest.raises(ValueError, match=r"scope|validation error"),
    ):
        run_psa_analysis(
            scoped["frame"],
            scoped["formulas"],
            apply_formulas,
            scoped["scenarios"],
            1,
        )
    draw.assert_not_called()


def test_scope_does_not_change_weights_or_draw_order(scoped: dict[str, Any]) -> None:
    """A zero-weight row still has a scope, and a retained row still costs money."""
    weights = (
        scoped["frame"]
        .select("Jurisdiction", "Personnel type")
        .with_columns(
            weight=pl.Series([1, 0, 3]),
        )
    )
    scoped["scenarios"][0]["distribution"]["std_dev"] = 0.05
    draws: list[float] = []
    result = run_psa_analysis(
        scoped["frame"],
        scoped["formulas"],
        apply_formulas,
        scoped["scenarios"],
        2,
        seed=13,
        row_weights=weights.reverse(),
        weight_basis="synthetic",
        record_draw=lambda _i, values: draws.append(values["rate"]),
    )
    rng = default_rng(13)
    expected: list[float] = []
    for _ in range(2):
        expected.append(float(rng.normal(0.5, 0.05)))
        rng.normal(90.0, 0.0)
    assert_that(draws == expected)
    assert_that(
        result["mean_cost"].to_list()
        == pytest.approx(
            [(1000 * value + 3 * 360) / 4 for value in expected],
        ),
    )


def test_scope_must_be_consumed(scoped: dict[str, Any]) -> None:
    """A scalar-only sampling consumer cannot silently ignore the scope."""
    with pytest.raises(ValueError, match="row-aware"):
        next(
            parameter_draws(
                scoped["scenarios"],
                parameter_mapping(scoped["formulas"]),
                set(scoped["frame"].columns),
                SimulationSpec(iterations=1, seed=77),
            ),
        )


def test_scenario_override_requires_psa_and_unique_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reject unused files, empty paths and ambiguous JSON declarations."""
    for args in (
        ["--psa-scenarios", "custom.json"],
        ["--run-psa", "--psa-scenarios", " "],
    ):
        monkeypatch.setattr("sys.argv", ["microcosting-healthworkforce", *args])
        with pytest.raises(SystemExit, match=r"^2$"):
            main()
    with pytest.raises(ValueError, match="Duplicate PSA JSON field"):
        parse_psa_scenarios('[{"rows":[{"action":"draw","action":"baseline"}]}]')


def test_scoped_draw_retains_sampler_precision(scoped: dict[str, Any]) -> None:
    """A Float32 workbook column must not round the shared Float64 draw."""
    scoped["scenarios"][0]["distribution"]["mean"] = 0.105987398133
    frame = scoped["frame"].with_columns(pl.col("rate").cast(pl.Float32))

    def capture(inputs: pl.DataFrame, _spec: dict[str, Any]) -> pl.DataFrame:
        return inputs.with_columns(pl.col("rate").alias("Calculated_Cost_Mid_Y0"))

    result = run_psa_analysis(
        frame,
        scoped["formulas"],
        capture,
        scoped["scenarios"],
        1,
    )
    expected = (0.105987398133 + frame["rate"][1] + frame["rate"][2]) / 3
    assert_that(result["mean_cost"].item() == pytest.approx(expected, abs=1e-15))


@pytest.fixture
def productivity(simulation: dict[str, Any]) -> dict[str, Any]:
    """Cost two rows with distinct productive fractions and a common draw."""
    mapping = {"salary": "salary", "productive_time_factor": "time"}
    simulation["formulas"]["formulas"][0].update(
        parameters=list(mapping),
        expression="salary / productive_time_factor",
    )
    simulation["formulas"]["outputs"][0]["parameter_mapping"] = mapping
    simulation["frame"] = pl.DataFrame({"salary": [100, 200], "time": [0.5, 0.8]})
    simulation["scenarios"] = [
        {
            "parameter_to_vary": "productive_time_factor",
            "distribution": {"type": "uniform", "min": 1.01, "max": 1.25},
            "application": {
                "version": 1,
                "period": "Synthetic year",
                "basis": "Test assumption",
                "mode": "baseline_multiplier",
            },
        },
    ]
    simulation["iterations"] = 3
    simulation["record_psa_draws"] = True
    return simulation


def test_productive_time_multiplier_preserves_rows_and_raw_draws(
    productivity: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Scale the initial values each time, preserving the raw sampled factor."""
    runner = execute("runner", productivity, tmp_path)
    assert_that(execute("api", productivity, tmp_path).equals(runner))
    factors = default_rng(productivity["seed"]).uniform(1.01, 1.25, 3)
    expected = [(100 / (0.5 * f) + 200 / (0.8 * f)) / 2 for f in factors]
    assert_that(runner["mean_cost"].to_list() == pytest.approx(expected, rel=1e-15))
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    application = receipt["draw_application"]
    assert_that(
        application["productive_time"] == productivity["scenarios"][0]["application"],
    )
    assert_that(
        application["productive_time_multiplier_above_one_draws"]
        == productivity["iterations"],
    )
    assert_that("productive_time_above_one_draws" not in application)
    archive = (tmp_path / receipt["draws_file"]).read_text()
    assert_that(
        [json.loads(s)["values_by_column"]["time"] for s in archive.splitlines()]
        == factors.tolist(),
    )


def test_productive_time_compares_multiplier_with_one(
    productivity: dict[str, Any],
    tmp_path: Path,
) -> None:
    """A multiplier of one preserves either baseline even when both are below 0.95."""
    productivity["scenarios"][0]["distribution"] = {
        "type": "uniform",
        "min": 0.95,
        "max": 1.05,
    }
    execute("runner", productivity, tmp_path)
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    assert_that(
        receipt["draw_application"]["baseline_support"]["productive_time_factor"]
        == {"below": 0, "within": 2, "above": 0, "unknown": 0},
    )


def test_explicit_absolute_fraction_replaces_baselines(
    productivity: dict[str, Any],
    tmp_path: Path,
) -> None:
    """The boundary at one is valid and the supplied fractions are replaced."""
    scenario = productivity["scenarios"][0]
    scenario["application"]["mode"] = "absolute_fraction"
    scenario["distribution"] = {"type": "normal", "mean": 1, "std_dev": 0}
    result = execute("runner", productivity, tmp_path)
    assert_that(result["mean_cost"].to_list() == [150.0] * 3)
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    assert_that(
        receipt["draw_application"]["productive_time"] == scenario["application"],
    )
    assert_that(receipt["draw_application"]["productive_time_above_one_draws"] == 0)


@pytest.mark.parametrize(
    "distribution",
    [
        {"type": "uniform", "min": 0.95, "max": 1.05},
        {"type": "normal", "mean": 0.5, "std_dev": 0.01},
        {"type": "gamma", "shape": 2, "scale": 0.1},
        {"type": "triangular", "min": 0, "mode": 0.5, "max": 1},
    ],
)
def test_fraction_checks_support_before_sampling(
    productivity: dict[str, Any],
    distribution: dict[str, Any],
    tmp_path: Path,
) -> None:
    """A plausible first draw cannot qualify invalid distribution support."""
    scenario = productivity["scenarios"][0]
    scenario["application"]["mode"] = "absolute_fraction"
    scenario["distribution"] = distribution
    with (
        patch(
            "microcosting_healthworkforce.psa_simulation.sample_distribution",
        ) as draw,
        pytest.raises(ValueError, match="productive time"),
    ):
        execute("api", productivity, tmp_path)
    draw.assert_not_called()


@pytest.mark.parametrize("baseline", [1, 0, -1, 1.01, float("nan"), None, "0.8"])
def test_multiplier_requires_compatible_baselines(
    productivity: dict[str, Any],
    baseline: object,
    tmp_path: Path,
) -> None:
    """Even one unsupported row prevents a multiplier run."""
    productivity["frame"] = productivity["frame"].with_columns(
        pl.Series("time", [baseline, 0.8], strict=False),
    )
    with pytest.raises(ValueError, match="productive time"):
        execute("api", productivity, tmp_path)


def test_time_application_requires_matching_calculation(
    productivity: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Reject callers or parameters that would lose the intended units."""
    with pytest.raises(ValueError, match="row-aware"):
        next(
            parameter_draws(
                productivity["scenarios"],
                parameter_mapping(productivity["formulas"]),
                set(productivity["frame"].columns),
                SimulationSpec(iterations=1, seed=77),
            ),
        )
    productivity["scenarios"][0]["parameter_to_vary"] = "salary"
    with pytest.raises(ValueError, match="productive_time_factor"):
        execute("api", productivity, tmp_path)


def sharing(by: str) -> dict[str, object]:
    """Describe an exploratory dependence assumption for one parameter."""
    return {"version": 1, "period": "Y0", "basis": "Synthetic comparison", "by": by}


@pytest.mark.parametrize(
    ("by", "expected_groups"),
    [
        ("jurisdiction", ["A", "B", "A"]),
        ("personnel_type", ["one", "one", "two"]),
        ("row", ["A/one", "B/one", "A/two"]),
    ],
)
def test_productivity_groups_follow_identities(
    productivity: dict[str, Any],
    tmp_path: Path,
    by: str,
    expected_groups: list[str],
) -> None:
    """Use one multiplier per group, independent of table order and weights."""
    frame = pl.DataFrame(
        {
            "Jurisdiction": ["A", "B", "A"],
            "Personnel type": ["one", "one", "two"],
            "salary": [100, 200, 140],
            "time": [0.5, 0.8, 0.7],
        },
    )
    productivity["frame"] = frame
    productivity["scenarios"][0]["sharing"] = sharing(by)
    result = execute("runner", productivity, tmp_path)
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    application = receipt["draw_application"]
    assert_that(application["sharing"] == "by_parameter")
    info = application["groups"]["productive_time_factor"]
    groups = sorted(set(expected_groups))
    assert_that(info == {**sharing(by), "count": len(groups)})
    assert_that(
        application["productive_time_multiplier_above_one_draws"]
        == len(groups) * productivity["iterations"],
    )
    archive = (tmp_path / receipt["draws_file"]).read_text().splitlines()
    rng = default_rng(productivity["seed"])
    extra = rng.spawn(1)[0]
    expected: list[float] = []
    weighted: list[float] = []
    for line in archive:
        draws = {
            label: (rng if i == 0 else extra).uniform(1.01, 1.25)
            for i, label in enumerate(groups)
        }
        values = json.loads(line)["values_by_column"]
        assert_that(
            values
            == {
                json.dumps(["time", by, *key.split("/")], separators=(",", ":")): value
                for key, value in draws.items()
            },
        )
        costs = [
            base / draws[group]
            for base, group in zip((200, 250, 200), expected_groups, strict=True)
        ]
        expected.append(sum(costs) / 3)
        weighted.append((costs[0] + 3 * costs[1]) / 4)
    assert_that(result["mean_cost"].to_list() == pytest.approx(expected, rel=1e-15))
    weights = frame.select("Jurisdiction", "Personnel type").with_columns(
        weight=pl.Series([1, 3, 0]),
    )
    reordered = run_psa_analysis(
        frame.reverse(),
        productivity["formulas"],
        apply_formulas,
        productivity["scenarios"],
        productivity["iterations"],
        seed=productivity["seed"],
        row_weights=weights,
        weight_basis="Synthetic",
    )
    assert_that(reordered["mean_cost"].to_list() == pytest.approx(weighted, rel=1e-15))


def test_groups_respect_baselines_and_preserve_other_draws(
    scoped: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Only active groups draw, while unrelated parameters keep their sequence."""
    rate, allowance = scoped["scenarios"]
    rate["sharing"] = sharing("jurisdiction")
    rate["application"]["rows"][2]["action"] = "draw"
    rate["distribution"]["std_dev"] = 0.1
    allowance["distribution"]["std_dev"] = 1.0
    scoped["iterations"] = 3
    scoped["record_psa_draws"] = True
    result = execute("runner", scoped, tmp_path)
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    draws = (tmp_path / receipt["draws_file"]).read_text().splitlines()
    rng = default_rng(scoped["seed"])
    extra = rng.spawn(2)[0]
    expected: list[float] = []
    for line in draws:
        first = rng.normal(0.5, 0.1)
        second = extra.normal(0.5, 0.1)
        payment = rng.normal(90.0, 1.0)
        assert_that(json.loads(line)["values_by_column"]["training"] == payment)
        expected.append((1000 * (first + second) + payment + 360) / 3)
    assert_that(result["mean_cost"].to_list() == pytest.approx(expected, rel=1e-15))
    allowance["sharing"] = sharing("row")
    again = execute("runner", scoped, tmp_path)
    assert_that(result.equals(again))
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    info = receipt["draw_application"]["groups"]["professional_development_allowance"]
    assert_that(info["count"] == 1)
    line = (tmp_path / receipt["draws_file"]).read_text().splitlines()[0]
    values = json.loads(line)["values_by_column"]
    assert_that('["training","row","B","one"]' in values)


def test_grouping_needs_exact_identities_before_sampling(
    productivity: dict[str, Any],
    tmp_path: Path,
) -> None:
    """A missing identity cannot silently become a common draw."""
    productivity["scenarios"][0]["sharing"] = sharing("jurisdiction")
    with (
        patch(
            "microcosting_healthworkforce.psa_simulation.sample_distribution",
        ) as draw,
        pytest.raises(ValueError, match="identit"),
    ):
        execute("api", productivity, tmp_path)
    draw.assert_not_called()


def test_group_keys_cannot_replace_input_columns(
    scoped: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Reject ambiguous draw keys even for input columns outside the model."""
    scoped["scenarios"][0]["sharing"] = sharing("jurisdiction")
    scoped["frame"] = scoped["frame"].with_columns(
        pl.lit(1).alias('["rate","jurisdiction","A"]'),
    )
    with pytest.raises(ValueError, match="distinct from input columns"):
        execute("runner", scoped, tmp_path)
    assert_that(not (tmp_path / "psa_results.csv").exists())


def test_sharing_requires_supported_parameters_and_row_aware_sampler(
    scoped: dict[str, Any],
    tmp_path: Path,
) -> None:
    """A scalar-only caller must not silently discard a dependence assumption."""
    first = scoped["scenarios"][0]
    del first["application"]
    first["sharing"] = sharing("personnel_type")
    with pytest.raises(ValueError, match="row-aware"):
        next(
            parameter_draws(
                [first],
                parameter_mapping(scoped["formulas"]),
                set(scoped["frame"].columns),
                SimulationSpec(iterations=1, seed=77),
            ),
        )
    first["parameter_to_vary"] = "salary"
    with pytest.raises(ValueError, match="Unsupported PSA sharing"):
        execute("api", scoped, tmp_path)


@pytest.fixture
def paired(simulation: dict[str, Any]) -> dict[str, Any]:
    """Pair two different marginal families with a third, unpaired draw."""
    simulation["frame"] = simulation["frame"].with_columns(
        pl.col("salary").alias("pay"),
        pl.lit(0.0).alias("bonus"),
    )
    mapping = {"salary": "pay", "rate": "rate", "bonus": "bonus"}
    simulation["formulas"]["formulas"][0].update(
        parameters=list(mapping),
        expression="salary * (1 + rate) + bonus",
    )
    simulation["formulas"]["outputs"][0]["parameter_mapping"] = mapping
    simulation["iterations"] = 9
    simulation["record_psa_draws"] = True
    simulation["scenarios"][0]["distribution"]["std_dev"] = 0.1
    simulation["scenarios"].extend(
        [
            {
                "parameter_to_vary": "salary",
                "distribution": {"type": "uniform", "min": 100.0, "max": 200.0},
                "rank_pairing": {
                    "version": 1,
                    "period": "Y0",
                    "basis": "Synthetic stress comparison",
                    "directions": {"rate": "reverse"},
                },
            },
            {
                "parameter_to_vary": "bonus",
                "distribution": {"type": "gamma", "shape": 2.0, "scale": 3.0},
            },
        ],
    )
    return simulation


@pytest.mark.parametrize("direction", ["same", "reverse"])
def test_empirical_pairing_preserves_seeded_values_and_costs(
    paired: dict[str, Any],
    tmp_path: Path,
    direction: str,
) -> None:
    """Compare paired and untouched values with the original NumPy stream."""
    pairing = paired["scenarios"][1]["rank_pairing"]
    pairing["directions"]["rate"] = direction
    rng = default_rng(paired["seed"])
    base = [
        (rng.normal(1.0, 0.1), rng.uniform(100, 200), rng.gamma(2, 3))
        for _ in range(paired["iterations"])
    ]
    api = execute("api", paired, tmp_path)
    assert_that(api.equals(execute("runner", paired, tmp_path)))
    receipt = json.loads((tmp_path / "psa_provenance.json").read_text())
    info = receipt["draw_application"]
    assert_that(info["parameter_sampling"] == "empirical_rank_pairing")
    assert_that(info["rank_pairing"] == {"salary": pairing})
    assert_that(info["independent_iterations"] is False)
    archive = (tmp_path / receipt["draws_file"]).read_text().splitlines()
    draws = [json.loads(s)["values_by_column"] for s in archive]
    assert_that([d["pay"] for d in draws] == [b[1] for b in base])
    assert_that([d["bonus"] for d in draws] == [b[2] for b in base])
    by_pay = sorted(draws, key=lambda row: row["pay"])
    rates = sorted((b[0] for b in base), reverse=direction == "reverse")
    assert_that([d["rate"] for d in by_pay] == rates)
    expected = [d["pay"] * (1 + d["rate"]) + d["bonus"] for d in draws]
    assert_that(api["mean_cost"].to_list() == pytest.approx(expected, rel=1e-15))


@pytest.mark.parametrize("target", ["salary", "missing"])
def test_bad_rank_reference_preserves_results(
    paired: dict[str, Any],
    tmp_path: Path,
    target: str,
) -> None:
    """Reject self-pairing and undeclared targets before replacing any output."""
    paired["scenarios"][1]["rank_pairing"]["directions"] = {target: "same"}
    results = tmp_path / "psa_results.csv"
    results.write_text("prior")
    with pytest.raises(ValueError, match="rank pairing"):
        execute("runner", paired, tmp_path)
    assert_that(results.read_text() == "prior")
    assert_that(not list(tmp_path.glob("psa_draws-*.jsonl")))


def test_rank_pairing_rejects_ambiguous_or_constant_draws(
    paired: dict[str, Any],
    tmp_path: Path,
) -> None:
    """Require one anchor and actual variation in each participating column."""
    scenarios = paired["scenarios"]
    scenarios[0]["rank_pairing"] = scenarios[1]["rank_pairing"]
    with pytest.raises(ValueError, match="one rank pairing"):
        execute("api", paired, tmp_path)
    del scenarios[0]["rank_pairing"]
    scenarios[0]["distribution"]["std_dev"] = 0.0
    with pytest.raises(ValueError, match="distinct"):
        execute("api", paired, tmp_path)


def test_rank_pairing_preserves_iteration_order_for_ties(
    paired: dict[str, Any],
) -> None:
    """Pair two columns in opposite directions without shuffling the anchor."""
    paired["scenarios"][1]["rank_pairing"]["directions"]["bonus"] = "same"
    rows = [(1.0, 20.0, 6.0), (2.0, 10.0, 5.0), (3.0, 20.0, 4.0)]
    with patch(
        "microcosting_healthworkforce.psa_simulation.sample_distribution",
        side_effect=[v for row in rows for v in row],
    ):
        draws = list(
            parameter_draws(
                paired["scenarios"],
                parameter_mapping(paired["formulas"]),
                set(paired["frame"].columns),
                SimulationSpec(iterations=len(rows), seed=0),
            ),
        )
    assert_that(
        [tuple(s.values()) for s in draws]
        == [
            (2.0, 20.0, 5.0),
            (3.0, 10.0, 4.0),
            (1.0, 20.0, 6.0),
        ],
    )


@pytest.mark.parametrize("participant", [0, 1])
def test_rank_pairing_rejects_grouped_participants_before_sampling(
    scoped: dict[str, Any],
    tmp_path: Path,
    participant: int,
) -> None:
    """A group-specific column has no single value per iteration to rank."""
    scoped["scenarios"][0]["rank_pairing"] = {
        "version": 1,
        "period": "synthetic year",
        "basis": "Assumed dependence",
        "directions": {"professional_development_allowance": "same"},
    }
    scoped["scenarios"][participant]["sharing"] = sharing("row")
    with patch(
        "microcosting_healthworkforce.psa_simulation.sample_distribution",
    ) as sample:
        with pytest.raises(ValueError, match="declared common"):
            execute("api", scoped, tmp_path)
        sample.assert_not_called()
