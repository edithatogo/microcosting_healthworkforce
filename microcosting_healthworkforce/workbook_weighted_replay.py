# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare five-state weighted base costs with the reviewed original workbook."""

import argparse
import csv
import json
import sys
import tempfile
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from pathlib import Path

import openpyxl

from microcosting_healthworkforce.config import EXPECTED_STATE_ROLE_ROWS
from microcosting_healthworkforce.libreoffice import recalculate
from microcosting_healthworkforce.workbook_weight_mapping import WORKBOOK_SHA256

PRICE_COLUMNS = (
    ("Calculated_Cost_Mid_Y0", "AUD_per_year", "Z"),
    ("Calculated_Hourly_Mid_Y0", "AUD_per_hour", "AC"),
)
WEIGHTED_ROWS = range(46, 51)
TOLERANCE = Fraction("0.00000001")


def _base_cases(payload: bytes) -> dict[tuple[str, str], dict[str, str]]:
    """Read decimal costs as written by the existing base-case command."""
    result: dict[tuple[str, str], dict[str, str]] = {}
    with StringIO(payload.decode("utf-8"), newline="") as stream:
        for row in csv.DictReader(stream):
            key = (row["Jurisdiction"], row["Personnel type"])
            if key in result:
                message = "Base case has a duplicate state and personnel type"
                raise ValueError(message)
            result[key] = row
    return result


def compare_weighted_costs(workbook: Path, base_cases_csv: Path) -> dict[str, object]:
    """Use column G counts and verify the ten midpoint results in the WM sheet."""
    data = workbook.read_bytes()
    digest = sha256(data).hexdigest()
    if digest != WORKBOOK_SHA256:
        message = "Weighted replay requires the reviewed workbook SHA-256"
        raise ValueError(message)
    base_bytes = base_cases_csv.read_bytes()
    base = _base_cases(base_bytes)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        snapshot = root / "source" / workbook.name
        snapshot.parent.mkdir()
        snapshot.write_bytes(data)
        recalculate([snapshot], root, root / "profile")
        report = openpyxl.load_workbook(
            root / workbook.name,
            read_only=True,
            data_only=True,
        )
        try:
            weights: dict[str, int] = {}
            for state, count in report["Weightings"].iter_rows(
                min_row=2,
                max_row=6,
                min_col=6,
                max_col=7,
                values_only=True,
            ):
                if not isinstance(state, str) or type(count) is not int or count <= 0:
                    message = "Recalculated workbook is missing an enrolment count"
                    raise ValueError(message)
                weights[state] = count
            prices = report["Labour - Prices (WM)"]
            roles = [prices[f"B{row}"].value for row in WEIGHTED_ROWS]
            if any(not isinstance(role, str) for role in roles):
                message = "Recalculated workbook is missing a weighted personnel type"
                raise ValueError(message)
            references = {
                f"{column}{row}": prices[f"{column}{row}"].value
                for row in WEIGHTED_ROWS
                for _, _, column in PRICE_COLUMNS
            }
        finally:
            report.close()

    expected_keys = {(state, role) for state in weights for role in roles}
    if len(expected_keys) != EXPECTED_STATE_ROLE_ROWS or set(base) != expected_keys:
        message = "Expected the reviewed five-state and five-personnel-type base case"
        raise ValueError(message)
    denominator = sum(weights.values())
    comparisons: list[dict[str, str | bool]] = []
    for row, role in zip(WEIGHTED_ROWS, roles, strict=True):
        for field, unit, column in PRICE_COLUMNS:
            address = f"{column}{row}"
            expected = references[address]
            if not isinstance(expected, (int, float)):
                message = (
                    f"Recalculated workbook is missing a weighted cost at {address}"
                )
                raise TypeError(message)
            amount = (
                sum(
                    weight * Fraction(base[state, str(role)][field])
                    for state, weight in weights.items()
                )
                / denominator
            )
            difference = abs(amount - Fraction(str(expected)))
            comparisons.append(
                {
                    "personnel_type": str(role),
                    "unit": unit,
                    "cell": f"Labour - Prices (WM)!{address}",
                    "calculated": str(amount),
                    "workbook": str(expected),
                    "absolute_difference": str(difference),
                    "within_tolerance": difference <= TOLERANCE,
                },
            )
    return {
        "workbook_sha256": digest,
        "base_case_sha256": sha256(base_bytes).hexdigest(),
        "enrolments": weights,
        "tolerance": str(TOLERANCE),
        "comparisons": comparisons,
        "passed": all(row["within_tolerance"] for row in comparisons),
    }


def main() -> None:
    """Emit the verified results as exact JSON or exit nonzero on discrepancy."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("base_cases_csv", type=Path)
    args = parser.parse_args()
    result = compare_weighted_costs(args.workbook, args.base_cases_csv)
    sys.stdout.write(json.dumps(result, indent=2) + "\n")
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
