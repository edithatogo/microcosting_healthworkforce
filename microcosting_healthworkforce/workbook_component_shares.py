# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare archived component shares with an explicit Year 0 midpoint output."""

import argparse
import csv
import json
from collections import Counter
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from math import isfinite
from pathlib import Path
from typing import Literal

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_component_mapping import (
    ComponentRecords,
    extract_component_records,
)
lazy from microcosting_healthworkforce.workbook_tables import TableCell

type ShareStatus = Literal["exact", "within_tolerance", "different"]
TOLERANCE = Fraction(1, 1_000_000_000)
DENOMINATOR_COLUMN = "Calculated_Cost_Mid_Y0"


@dataclass(frozen=True)
class ComponentShareComparison:
    """Keep both archived cell addresses and their compared values."""

    jurisdiction: str
    personnel: str
    component: str
    amount_cell: str
    share_cell: str
    amount: str
    archived_share: str
    midpoint_cost: str
    expected_share: str
    absolute_difference: str
    status: ShareStatus


@dataclass(frozen=True)
class ComponentShareAudit:
    """Bind all comparisons to both exact input byte streams."""

    workbook_sha256: str
    base_case_sha256: str
    denominator_column: str
    tolerance: str
    statuses: dict[str, int]
    comparisons: tuple[ComponentShareComparison, ...]
    passed: bool


def _base_cases(payload: bytes) -> dict[tuple[str, str], Fraction]:
    """Read one positive midpoint per unique supplied jurisdiction and role."""
    result: dict[tuple[str, str], Fraction] = {}
    with StringIO(payload.decode("utf-8"), newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"Jurisdiction", "Personnel type", DENOMINATOR_COLUMN}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            msg = "Base case is missing identity or midpoint columns"
            raise ValueError(msg)
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            msg = "Base case has duplicate column names"
            raise ValueError(msg)
        for row in reader:
            jurisdiction = row["Jurisdiction"]
            personnel = row["Personnel type"]
            if not jurisdiction or not personnel:
                msg = "Base case has an incomplete identity"
                raise ValueError(msg)
            key = (jurisdiction, personnel)
            if key in result:
                msg = "Base case has a duplicate identity"
                raise ValueError(msg)
            try:
                value = Fraction(row[DENOMINATOR_COLUMN])
            except (TypeError, ValueError, ZeroDivisionError) as exc:
                msg = "Base case midpoint must be finite and numeric"
                raise ValueError(msg) from exc
            if value <= 0:
                msg = "Base case midpoint must be positive"
                raise ValueError(msg)
            result[key] = value
    return result


def _number(cell: TableCell) -> Fraction:
    """Reject errors and nonnumeric cells without filling a value."""
    value = cell.source.value
    if (
        cell.source.excel_type != "n"
        or isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
    ):
        msg = f"Invalid numeric component cell: {cell.coordinate}"
        raise ValueError(msg)
    return Fraction(str(value))


def _status(actual: Fraction, expected: Fraction) -> ShareStatus:
    if actual == expected:
        return "exact"
    limit = max(TOLERANCE, TOLERANCE * max(abs(actual), abs(expected)))
    return "within_tolerance" if abs(actual - expected) <= limit else "different"


def compare_component_shares(
    records: ComponentRecords,
    base_case: bytes,
) -> ComponentShareAudit:
    """Compare paired archive cells to a supplied model midpoint, not an entitlement.

    Supply records produced by the reviewed component extraction. The base-case
    bytes are independently identified by hash; their origin and acceptance
    remain the caller's responsibility. Salary bounds are alternative values.
    """
    amounts = {
        (place, role): record
        for (table, place, role), record in records.records.items()
        if table == "component_dollars"
    }
    shares = {
        (place, role): record
        for (table, place, role), record in records.records.items()
        if table == "component_shares"
    }
    base = _base_cases(base_case)
    if not amounts or amounts.keys() != shares.keys() or amounts.keys() != base.keys():
        msg = "Component and base-case identities must match exactly"
        raise ValueError(msg)
    comparisons: list[ComponentShareComparison] = []
    for (place, role), amount_row in sorted(amounts.items()):
        share_row = shares[(place, role)]
        if (
            not amount_row.components
            or amount_row.definition.sheet != share_row.definition.sheet
            or len(amount_row.components) != len(share_row.components)
        ):
            msg = "Component rows must contain paired cells"
            raise ValueError(msg)
        seen: set[str] = set()
        for amount_cell, share_cell in zip(
            amount_row.components,
            share_row.components,
            strict=True,
        ):
            name = amount_cell.column_name
            if (
                not name
                or name in seen
                or share_cell.column_name != name
                or amount_cell.role != "historical_component"
                or share_cell.role != "historical_share"
                or amount_cell.unit != "AUD/year"
                or share_cell.unit != "fraction"
            ):
                msg = "Component column meanings or units do not match"
                raise ValueError(msg)
            seen.add(name)
            amount = _number(amount_cell)
            observed = _number(share_cell)
            denominator = base[(place, role)]
            expected = amount / denominator
            comparisons.append(
                ComponentShareComparison(
                    jurisdiction=place,
                    personnel=role,
                    component=name,
                    amount_cell=f"{amount_row.definition.sheet}!{amount_cell.coordinate}",
                    share_cell=f"{share_row.definition.sheet}!{share_cell.coordinate}",
                    amount=str(amount),
                    archived_share=str(observed),
                    midpoint_cost=str(denominator),
                    expected_share=str(expected),
                    absolute_difference=str(abs(observed - expected)),
                    status=_status(observed, expected),
                ),
            )
    if not comparisons:
        msg = "At least one component comparison is required"
        raise ValueError(msg)
    counts = dict(Counter(item.status for item in comparisons))
    return ComponentShareAudit(
        workbook_sha256=records.workbook_sha256,
        base_case_sha256=sha256(base_case).hexdigest(),
        denominator_column=DENOMINATOR_COLUMN,
        tolerance=str(TOLERANCE),
        statuses=counts,
        comparisons=tuple(comparisons),
        passed="different" not in counts,
    )


def main(argv: list[str] | None = None) -> int:
    """Write a new private report without overwriting an earlier result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--base-case", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    catalog = read_workbook_catalog(args.workbook)
    records = extract_component_records(catalog)
    report = compare_component_shares(records, args.base_case.read_bytes())
    with args.output.open("x", encoding="utf-8") as target:
        json.dump(asdict(report), target, indent=2)
        target.write("\n")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
