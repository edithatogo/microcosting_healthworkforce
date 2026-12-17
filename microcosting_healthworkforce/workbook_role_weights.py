# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Export one historical five-state role comparison for the PSA weights input."""

import argparse
from pathlib import Path

import polars as pl

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_weight_mapping import (
    compare_enrolment_weight_literals,
)
from microcosting_healthworkforce.workbook_weighted_replay import WEIGHTED_ROWS

_SHEET = "Labour - Prices (WM)"
_ROLE_CELLS = {f"B{row}" for row in WEIGHTED_ROWS}


def role_weights(workbook: Path, personnel_type: str) -> pl.DataFrame:
    """Retain all identities and select one role with the workbook's G2:G6 counts.

    The existing PSA normalizer divides by their sum, matching H2:H6 without
    rounding fractions or using cached formulas. These counts refer to eligible
    persons in December 2023 and cannot establish a workforce or workload mix.
    """
    catalog = read_workbook_catalog(
        workbook,
        sheet_names=("Medicare Enrolments", "Weightings", _SHEET),
    )
    comparison = compare_enrolment_weight_literals(catalog)
    prices = next(sheet for sheet in catalog.sheets if sheet.name == _SHEET)
    roles = tuple(cell.value for cell in prices.cells if cell.coordinate in _ROLE_CELLS)
    if personnel_type not in roles:
        msg = f"Expected an exact workbook personnel type from {roles}"
        raise ValueError(msg)
    rows = [
        (
            entry.jurisdiction,
            role,
            entry.reordered.source.value if role == personnel_type else 0,
        )
        for entry in comparison.counts
        if entry.reordered is not None
        for role in roles
    ]
    return pl.DataFrame(
        rows,
        schema=["Jurisdiction", "Personnel type", "weight"],
        orient="row",
    )


def main(argv: list[str] | None = None) -> None:
    """Write a new CSV for the existing explicit weight and basis options."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("personnel_type")
    parser.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    weights = role_weights(args.workbook, args.personnel_type)
    with args.output.open("xb") as stream:
        weights.write_csv(stream)


if __name__ == "__main__":
    main()
