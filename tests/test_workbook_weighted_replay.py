# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile weighted midpoints and separately selected historical bounds."""

import csv
from pathlib import Path
from typing import cast

from openpyxl import Workbook, load_workbook
lazy import pytest

from microcosting_healthworkforce.workbook_weighted_replay import compare_weighted_costs
from tests.checks import assert_that


def test_replay_keeps_population_midpoints_and_state_extrema_distinct(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A changed lower bound fails without changing the weighted midpoint."""
    states = ("VIC", "SA", "NSW", "QLD", "WA")
    roles = tuple(f"Role {number}" for number in range(5))
    fields = (
        "Calculated_Cost_LL_Y0",
        "Calculated_Cost_Mid_Y0",
        "Calculated_Cost_UL_Y0",
        "Calculated_Hourly_LL_Y0",
        "Calculated_Hourly_Mid_Y0",
        "Calculated_Hourly_UL_Y0",
    )
    rows: list[dict[str, str]] = []
    for role_index, role in enumerate(roles):
        for state_index, state in enumerate(states):
            values = (
                10 + 100 * role_index + 10 * state_index,
                100 + 100 * role_index + 3 * state_index,
                200 + 100 * role_index + 10 * state_index,
                1 + 10 * role_index + state_index,
                20 + 10 * role_index + 3 * state_index,
                30 + 10 * role_index + state_index,
            )
            rows.append(
                {"Jurisdiction": state, "Personnel type": role}
                | {
                    field: str(value)
                    for field, value in zip(fields, values, strict=True)
                },
            )
    source = tmp_path / "base.csv"
    headers: list[str] = ["Jurisdiction", "Personnel type", *fields]

    def write_rows() -> None:
        with source.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)

    calculated = Workbook()
    weights = calculated.create_sheet("Weightings")
    prices = calculated.create_sheet("Labour - Prices (WM)")
    for offset, state in enumerate(states, start=2):
        weights[f"F{offset}"] = state
        weights[f"G{offset}"] = 2 if state == "WA" else 1
    for role_index, role in enumerate(roles):
        row = 46 + role_index
        prices[f"B{row}"] = role
        for column, amount in (
            ("Y", 10 + 100 * role_index),
            ("Z", 107 + 100 * role_index),
            ("AA", 240 + 100 * role_index),
            ("AB", 1 + 10 * role_index),
            ("AC", 27 + 10 * role_index),
            ("AD", 34 + 10 * role_index),
        ):
            prices[f"{column}{row}"] = amount

    def recalculate(_sources: list[Path], target: Path, _profile: Path) -> None:
        calculated.save(target / workbook.name)

    workbook = Path("data/Labour Model - v3, 20240328.xlsx")
    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_weighted_replay.recalculate",
        recalculate,
    )
    write_rows()
    report = compare_weighted_costs(workbook, source)
    midpoints = cast("list[dict[str, str | bool]]", report["comparisons"])
    bounds = cast("list[dict[str, str | bool]]", report["bounds_comparisons"])
    assert_that(len(midpoints) == len(roles) * 2)
    assert_that(len(bounds) == len(roles) * 4)
    assert_that(report["passed"] is True)
    assert_that(
        {item["cell"] for item in bounds}
        == {
            f"Labour - Prices (WM)!{col}{row}"
            for col in ("Y", "AA", "AB", "AD")
            for row in range(46, 51)
        },
    )
    assert_that({item["aggregation"] for item in bounds} == {"minimum", "maximum"})
    rows[0]["Calculated_Cost_LL_Y0"] = "15"
    write_rows()
    changed = compare_weighted_costs(workbook, source)
    assert_that(changed["passed"] is False)
    changed_midpoints = cast("list[dict[str, str | bool]]", changed["comparisons"])
    changed_bounds = cast("list[dict[str, str | bool]]", changed["bounds_comparisons"])
    assert_that(all(item["within_tolerance"] for item in changed_midpoints))
    assert_that(
        [item["cell"] for item in changed_bounds if not item["within_tolerance"]]
        == ["Labour - Prices (WM)!Y46"],
    )


def test_original_weighted_bounds_trace_through_all_state_extrema() -> None:
    """Retain the workbook's intermediate ALL and display-cell references."""
    workbook = load_workbook(
        Path("data/Labour Model - v3, 20240328.xlsx"),
        read_only=True,
        data_only=False,
    )
    try:
        sheet = workbook["Labour - Prices (WM)"]
        for offset in range(5):
            for column, operation in (
                ("Y", "MIN"),
                ("AA", "MAX"),
                ("AB", "MIN"),
                ("AD", "MAX"),
            ):
                references = ",".join(
                    f"{column}{row + offset}" for row in (40, 34, 28, 22, 16)
                )
                all_references = ",".join(
                    f"{column}{row + offset}" for row in (28, 22, 16, 10, 4)
                )
                assert_that(
                    sheet[f"{column}{46 + offset}"].value
                    == f"={operation}({references})",
                )
                assert_that(
                    sheet[f"{column}{34 + offset}"].value
                    == f"={operation}({all_references})",
                )
            for column in ("Y", "AB"):
                value = str(sheet[f"{column}{40 + offset}"].value)
                assert_that(value.startswith('="AUD "'))
            for column in ("AA", "AD"):
                assert_that(sheet[f"{column}{40 + offset}"].value is None)
    finally:
        workbook.close()
