# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise command-line argument handling without a workbook mutation."""

import argparse
import logging
lazy from pathlib import Path

import polars as pl
import pytest
lazy from _pytest.logging import LogCaptureFixture

from microcosting_healthworkforce.main import main
from microcosting_healthworkforce.workbook_run import WorkforceRun
from tests.checks import assert_that


def test_workforce_runner_reports_exploratory_psa(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: LogCaptureFixture,
) -> None:
    """The production PSA runner must expose the exploratory qualification."""
    scenarios = tmp_path / "scenarios.json"
    scenarios.write_text("[]")
    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_run.config.PSA_SCENARIOS_FILE_PATH",
        str(scenarios),
    )

    def synthetic_psa(*_args: object, **_kwargs: object) -> pl.DataFrame:
        return pl.DataFrame({"iteration": [1], "mean_cost": [100.0]})

    def skip_plot(_data: object, dest: Path) -> None:
        (dest / "psa_histogram.png").touch()

    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_run.run_psa_analysis",
        synthetic_psa,
    )
    monkeypatch.setattr("microcosting_healthworkforce.workbook_run.plot_psa", skip_plot)
    runner = WorkforceRun(
        argparse.Namespace(output_dir=str(tmp_path), psa_iterations=1, seed=1),
    )
    runner.frame = pl.DataFrame({"value": [1]})
    runner.formulas = {"formulas": [], "outputs": []}
    with caplog.at_level(logging.INFO):
        runner.run_psa()
    assert_that("Exploratory PSA" in caplog.text)
    assert_that("not scientifically validated" in caplog.text)
    assert_that((tmp_path / "psa_results.csv").is_file())


def test_main_does_not_raise_exceptions(monkeypatch: pytest.MonkeyPatch) -> None:
    """Exercise CLI help independently of pytest's own command-line arguments."""
    monkeypatch.setattr("sys.argv", ["microcosting-healthworkforce", "--help"])
    with pytest.raises(SystemExit, match=r"^0$"):
        main()


def test_archive_reports_missing_exact_header(
    tmp_path: Path,
    caplog: LogCaptureFixture,
) -> None:
    """Surface the skipped historical comparison without adding a result."""
    runner = WorkforceRun(argparse.Namespace(output_dir=str(tmp_path)))
    runner.values = [("Unrelated group",)]
    runner.validate_delivered_scenario("Annual Leave Loading +10%", pl.DataFrame())
    assert_that("no exact header" in caplog.text)
    assert_that(runner.validations == [])


@pytest.mark.parametrize("variant", ["+10%", "-10%"])
@pytest.mark.parametrize("header", ["Leave Loading (%)", "Leave Loading (%)\t\t"])
def test_archive_compares_the_literal_leave_loading_header(
    tmp_path: Path,
    variant: str,
    header: str,
) -> None:
    """Both variants select the midpoint next to the workbook's literal header."""
    runner = WorkforceRun(argparse.Namespace(output_dir=str(tmp_path)))
    runner.values = [
        (None, None, header, None),
        (),
        (),
        ("QLD", "Example role", 150, 200),
    ]
    scenario = f"Annual Leave Loading {variant}"
    runner.validate_delivered_scenario(
        scenario,
        pl.DataFrame(
            {
                "Jurisdiction": ["QLD"],
                "Personnel type": ["Example role"],
                "Calculated_Cost_Mid_Y0": [201],
            },
        ),
    )
    assert_that(
        runner.validations
        == [{"scenario": scenario, "maximum_difference": 1, "within_cent": False}],
    )


def test_archive_diagnostic_is_distinguished_from_scenario_parity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: LogCaptureFixture,
) -> None:
    """Keep the historical result and identify the independent parity output."""
    runner = WorkforceRun(argparse.Namespace(output_dir=str(tmp_path)))
    runner.frame = pl.DataFrame({"Jurisdiction": ["VIC"], "Personnel type": ["Role"]})
    runner.oracle_inputs = [("Example", runner.frame, {"name": "Example"}, {})]
    runner.validations = [
        {"scenario": "Example", "maximum_difference": 1, "within_cent": False},
    ]

    def scenario_check(*_args: object, **_kwargs: object) -> pl.DataFrame:
        return pl.DataFrame({"scenario": ["Example"], "within_cent": [True]})

    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_run.compare_scenarios",
        scenario_check,
    )
    with caplog.at_level(logging.WARNING):
        runner.verify()
    assert_that("Archived DSA comparisons use stored midpoints" in caplog.text)
    assert_that("dsa_validation.csv" in caplog.text)
    archived = pl.read_csv(tmp_path / "archived_dsa_comparison.csv")
    recalculated = pl.read_csv(tmp_path / "dsa_validation.csv")
    assert_that(archived["within_cent"].to_list() == [False])
    assert_that(recalculated["within_cent"].to_list() == [True])
