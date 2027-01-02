# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare archived component amounts and shares with explicit model output."""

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
_SALARY = "Base Salary_Mid-point"
_RATES = {
    "superannuation": "Grade(s)_Superannuation Rate (%)",
    "average_penalties": "Grade(s)_Average Penalties %",
    "public_holiday_penalty": "Grade(s)_Public Holiday Penalty %",
    "private_practice_loading": "Grade(s)_Private Practice Loading %",
    "retention_allowance": "Grade(s)_Attraction and Retention Allowance %",
    "sick_leave": "Grade(s)_Sick Leave %",
    "leave_loading": "Grade(s)_Annual Leave Loading (%)",
}
_DIRECT = {
    "professional_development": "Grade(s)_Professional Development Allowance ($)",
    "salary_lower": "Base Salary_LL",
    "salary_midpoint": _SALARY,
    "salary_upper": "Base Salary_UL",
}
_LEAVE_WEEKS = "Grade(s)_Annual Leave Entitlement (Weeks)"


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


@dataclass(frozen=True)
class ComponentAmountComparison:
    """One historical amount, its source cell and explicit model inputs."""

    jurisdiction: str
    personnel: str
    component: str
    amount_cell: str
    amount: str
    inputs: dict[str, str]
    expected_amount: str
    absolute_difference: str
    status: ShareStatus


@dataclass(frozen=True)
class ComponentAmountAudit:
    """Bind archived amount comparisons to both exact input streams."""

    workbook_sha256: str
    base_case_sha256: str
    tolerance: str
    statuses: dict[str, int]
    comparisons: tuple[ComponentAmountComparison, ...]
    passed: bool


def read_component_base_rows(
    payload: bytes,
    *,
    require_midpoint: bool,
) -> dict[tuple[str, str], dict[str, str]]:
    """Read unique supplied identities without inventing missing data."""
    result: dict[tuple[str, str], dict[str, str]] = {}
    with StringIO(payload.decode("utf-8"), newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"Jurisdiction", "Personnel type"}
        if require_midpoint:
            required.add(DENOMINATOR_COLUMN)
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            msg = (
                "Base case is missing identity or midpoint columns"
                if require_midpoint
                else "Base case is missing identity columns"
            )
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
            result[key] = row
    return result


def _base_cases(payload: bytes) -> dict[tuple[str, str], Fraction]:
    """Read one positive midpoint per unique supplied jurisdiction and role."""
    result: dict[tuple[str, str], Fraction] = {}
    for key, row in read_component_base_rows(payload, require_midpoint=True).items():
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


def component_comparison_status(actual: Fraction, expected: Fraction) -> ShareStatus:
    """Classify an exact-rational comparison using the reviewed tolerance."""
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
                    status=component_comparison_status(observed, expected),
                ),
            )
    if not comparisons:
        msg = "At least one component comparison is required"
        raise ValueError(msg)
    counts: dict[str, int] = dict(Counter(item.status for item in comparisons))
    return ComponentShareAudit(
        workbook_sha256=records.workbook_sha256,
        base_case_sha256=sha256(base_case).hexdigest(),
        denominator_column=DENOMINATOR_COLUMN,
        tolerance=str(TOLERANCE),
        statuses=counts,
        comparisons=tuple(comparisons),
        passed="different" not in counts,
    )


def _component_proxy(
    name: str,
    row: dict[str, str],
) -> tuple[Fraction, dict[str, str]]:
    """Select one of the three explicit archived proxy patterns."""
    if name in _DIRECT:
        fields = (_DIRECT[name],)
    elif name in _RATES:
        fields = (_SALARY, _RATES[name])
    elif name == "annual_leave":
        fields = (_SALARY, _LEAVE_WEEKS)
    else:
        msg = "Unknown archived component"
        raise ValueError(msg)
    try:
        inputs = {field: row[field] for field in fields}
        values = tuple(Fraction(inputs[field]) for field in fields)
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        msg = "Component proxy input must be present and finite"
        raise ValueError(msg) from exc
    if len(values) == 1:
        return values[0], inputs
    expected = values[0] * values[1]
    if name == "annual_leave":
        expected /= 52
    return expected, inputs


def compare_component_amounts(
    records: ComponentRecords,
    base_case: bytes,
) -> ComponentAmountAudit:
    """Compare archived proxies, without replacing the full annual cost model.

    Leave loading here is the archive's salary-times-loading proxy. It is not
    the larger loading contribution in the original annual model expression.
    """
    rows = read_component_base_rows(base_case, require_midpoint=False)
    amounts = {
        (place, role): record
        for (table, place, role), record in records.records.items()
        if table == "component_dollars"
    }
    if not amounts or amounts.keys() != rows.keys():
        msg = "Component and base-case identities must match exactly"
        raise ValueError(msg)
    comparisons: list[ComponentAmountComparison] = []
    for (place, role), amount_row in sorted(amounts.items()):
        if not amount_row.components:
            msg = "Component rows must contain cells"
            raise ValueError(msg)
        seen: set[str] = set()
        for cell in amount_row.components:
            name = cell.column_name
            if (
                not name
                or name in seen
                or cell.role != "historical_component"
                or cell.unit != "AUD/year"
            ):
                msg = "Component column meanings or units do not match"
                raise ValueError(msg)
            seen.add(name)
            observed = _number(cell)
            expected, inputs = _component_proxy(name, rows[(place, role)])
            comparisons.append(
                ComponentAmountComparison(
                    jurisdiction=place,
                    personnel=role,
                    component=name,
                    amount_cell=f"{amount_row.definition.sheet}!{cell.coordinate}",
                    amount=str(observed),
                    inputs=inputs,
                    expected_amount=str(expected),
                    absolute_difference=str(abs(observed - expected)),
                    status=component_comparison_status(observed, expected),
                ),
            )
    counts: dict[str, int] = dict(Counter(item.status for item in comparisons))
    return ComponentAmountAudit(
        workbook_sha256=records.workbook_sha256,
        base_case_sha256=sha256(base_case).hexdigest(),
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
    parser.add_argument("--amounts", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    catalog = read_workbook_catalog(args.workbook)
    records = extract_component_records(catalog)
    data = args.base_case.read_bytes()
    report = (
        compare_component_amounts(records, data)
        if args.amounts
        else compare_component_shares(records, data)
    )
    with args.output.open("x", encoding="utf-8") as target:
        json.dump(asdict(report), target, indent=2)
        target.write("\n")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
