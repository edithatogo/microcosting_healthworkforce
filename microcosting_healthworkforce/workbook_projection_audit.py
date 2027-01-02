# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare the existing projection with a separately retained workbook cache."""

import argparse
import json
from collections import Counter
from contextlib import closing
from copy import deepcopy
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from io import BytesIO
from math import isclose, isfinite
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import openpyxl
from openpyxl.utils import get_column_letter
lazy import polars as pl

from microcosting_healthworkforce.formula_engine import apply_formulas, load_formulas
from microcosting_healthworkforce.legacy_compatibility import (
    CompatibilityRequest,
    cost_legacy_compatibility,
)
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_run import parameters

if TYPE_CHECKING:
    from openpyxl.cell.cell import Cell, MergedCell
    from openpyxl.worksheet.worksheet import Worksheet

    from microcosting_healthworkforce.contracts import FormulaDocument
    from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog

SHEET = "Labour - Prices"
DELIVERED_SHA256 = "c72a5f9d8a232ee559516978537a7efdd1aea6df55738e9d851840fff837ddca"
HISTORICAL_SHA256 = "4f72fa10fdee05c166994e8dcfa7644c6b15e3d6ccb616ba91244d55876a1e4e"

type Aggregation = Literal["minimum", "mean", "maximum"]

type ProjectionStatus = Literal[
    "exact",
    "within_tolerance",
    "different",
    "missing_cache",
    "excel_error",
    "non_numeric",
]


@dataclass(frozen=True)
class ProjectionComparison:
    """Keep an output address, historical cache and comparison outcome together."""

    jurisdiction: str
    personnel: str
    coordinate: str
    year: int
    measure: str
    tier: str
    historical_value: int | float | str | bool | None
    historical_type: str
    model_value: float
    status: ProjectionStatus


@dataclass(frozen=True)
class ProjectionAudit:
    """Identify both editions and the exact compatibility run being compared."""

    scope: str
    delivered_sha256: str
    historical_sha256: str
    source_cells_compared: int
    delivered_missing_caches: int
    compatibility_run_sha256: str
    formulas_sha256: str
    python_version: str
    polars_version: str
    statuses: dict[str, int]
    comparisons: tuple[ProjectionComparison, ...]


@dataclass(frozen=True)
class AllProjectionSource:
    """Keep each state input and its historical workbook cache separate."""

    jurisdiction: str
    coordinate: str
    historical_value: int | float | str | bool | None
    historical_type: str
    model_value: float
    status: ProjectionStatus


@dataclass(frozen=True)
class AllProjectionComparison:
    """Retain the exact state aggregation and the original output address."""

    personnel: str
    coordinate: str
    formula: str
    year: int
    measure: str
    tier: str
    aggregation: Aggregation
    sources: tuple[AllProjectionSource, ...]
    model_value: str
    historical_value: int | float | str | bool | None
    historical_type: str
    status: ProjectionStatus


@dataclass(frozen=True)
class AllProjectionAudit:
    """Bind ALL results to both workbook editions and the original model run."""

    scope: str
    delivered_sha256: str
    historical_sha256: str
    source_cells_compared: int
    delivered_missing_caches: int
    compatibility_run_sha256: str
    formulas_sha256: str
    python_version: str
    polars_version: str
    projection_statuses: dict[str, int]
    state_statuses: dict[str, int]
    statuses: dict[str, int]
    comparisons: tuple[AllProjectionComparison, ...]


def same_worksheet_source(current: WorkbookCatalog, prior: WorkbookCatalog) -> bool:
    """Compare source cells and names without treating cached values as formulas."""

    def cells(catalog: WorkbookCatalog) -> tuple[object, ...]:
        return tuple(
            (
                cell.coordinate,
                cell.value,
                cell.excel_type,
                cell.number_format,
                cell.array_formula_range,
            )
            for cell in catalog.sheets[0].cells
        )

    return (
        len(current.sheets) == len(prior.sheets) == 1
        and current.sheets[0].name == prior.sheets[0].name
        and cells(current) == cells(prior)
        and current.defined_names == prior.defined_names
        and current.sheets[0].defined_names == prior.sheets[0].defined_names
    )


def compare_numeric_cache(
    value: object,
    excel_type: str,
    actual: float,
) -> ProjectionStatus:
    """Distinguish a value match from a failed or unavailable numeric cache."""
    if value is None:
        return "missing_cache"
    if excel_type == "e":
        return "excel_error"
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
    ):
        return "non_numeric"
    if value == actual:
        return "exact"
    if isclose(value, actual, rel_tol=1e-9, abs_tol=1e-9):
        return "within_tolerance"
    return "different"


def _retained_value(value: object) -> int | float | str | bool | None:
    if isinstance(value, float) and not isfinite(value):
        return str(value)
    if isinstance(value, (int, float, str, bool)) or value is None:
        return value
    return str(value)


def _identified_rows(sheet: Worksheet) -> tuple[tuple[Cell | MergedCell, ...], ...]:
    rows: list[tuple[Cell | MergedCell, ...]] = []
    for row in sheet.iter_rows(min_row=4, max_row=32, max_col=66):
        empty = tuple(cell.value in (None, "") for cell in row[:2])
        if empty[0] != empty[1]:
            msg = "Workbook row has an incomplete identity"
            raise ValueError(msg)
        if not empty[0]:
            rows.append(row)
    identities = [(row[0].value, row[1].value) for row in rows]
    if not rows or len(set(identities)) != len(identities):
        msg = "Workbook requires nonempty, unique row identities"
        raise ValueError(msg)
    return tuple(rows)


def compare_projection_rows(
    sheet: Worksheet,
    model: pl.DataFrame,
) -> tuple[ProjectionComparison, ...]:
    """Compare original row identities and addresses without filling missing caches."""
    rows = _identified_rows(sheet)
    identities = [(row[0].value, row[1].value) for row in rows]
    if identities != list(model.select("Jurisdiction", "Personnel type").iter_rows()):
        msg = "Workbook and model row identities do not align"
        raise ValueError(msg)
    records: list[ProjectionComparison] = []
    for row_index, row in enumerate(rows):
        jurisdiction, personnel = identities[row_index]
        if not isinstance(jurisdiction, str) or not isinstance(personnel, str):
            msg = "Workbook row identities must be text"
            raise TypeError(msg)
        for year in range(5):
            for measure, offset in (("Cost", 24), ("Hourly", 27)):
                for index, tier in enumerate(("LL", "Mid", "UL")):
                    cell = row[offset + 9 * year + index]
                    value = cell.value
                    actual = model[f"Calculated_{measure}_{tier}_Y{year}"][row_index]
                    if (
                        isinstance(actual, bool)
                        or not isinstance(actual, (int, float))
                        or not isfinite(actual)
                    ):
                        msg = "Model projection must be finite and numeric"
                        raise ValueError(msg)
                    records.append(
                        ProjectionComparison(
                            jurisdiction,
                            personnel,
                            cell.coordinate,  # ty: ignore[invalid-attribute-access]
                            year,
                            measure,
                            tier,
                            _retained_value(value),
                            cell.data_type,
                            float(actual),
                            compare_numeric_cache(value, cell.data_type, float(actual)),
                        ),
                    )
    return tuple(records)


def _midpoint_mapping(formulas: FormulaDocument) -> dict[str, str]:
    for output in formulas["outputs"]:
        if output["name"] == "Calculated_Cost_Mid" and "parameter_mapping" in output:
            return output["parameter_mapping"]
    msg = "Primary workforce output has no parameter mapping"
    raise ValueError(msg)


def recompute_endpoint_costs(
    inputs: pl.DataFrame,
    formulas: FormulaDocument,
) -> pl.DataFrame:
    """Reuse the declared midpoint formula with each original salary endpoint."""
    endpoints: list[pl.Series] = []
    for tier in ("LL", "UL"):
        selected = deepcopy(formulas)
        _midpoint_mapping(selected)["base_salary"] = f"Base Salary_{tier}"
        computed = apply_formulas(inputs, selected)
        endpoints.append(
            computed["Calculated_Cost_Mid_Y0"].alias(f"Base Salary + Costs_{tier}"),
        )
    return inputs.with_columns(endpoints)


def audit_projection(
    delivered: Path,
    historical: Path,
    formulas_path: Path,
) -> ProjectionAudit:
    """Bind both editions, then compare 25 rows against the historical caches."""
    current = read_workbook_catalog(delivered, sheet_names=(SHEET,))
    historical_bytes = historical.read_bytes()
    prior = read_workbook_catalog(historical, sheet_names=(SHEET,))
    if (
        current.sha256 != DELIVERED_SHA256
        or prior.sha256 != HISTORICAL_SHA256
        or sha256(historical_bytes).hexdigest() != prior.sha256
    ):
        msg = "Workbook SHA-256 does not match the selected historical editions"
        raise ValueError(msg)
    current_sheet = current.sheets[0]

    if not same_worksheet_source(current, prior):
        msg = "The selected worksheet source cells or defined names differ"
        raise ValueError(msg)
    formulas = load_formulas(str(formulas_path))
    with closing(
        openpyxl.load_workbook(BytesIO(historical_bytes), data_only=True),
    ) as workbook:
        inputs = parameters(workbook, _midpoint_mapping(formulas))
        inputs = recompute_endpoint_costs(inputs, formulas)
        request = CompatibilityRequest(
            mode="workbook_projection_v1",
            workbook_sha256=prior.sha256,
            sheet=SHEET,
            extraction_id="historical-cached-workbook",
            projection_years=4,
        )
        result = cost_legacy_compatibility(request, inputs, formulas)
        comparisons = compare_projection_rows(workbook[SHEET], result.frame)
    delivered_by_address = {cell.coordinate: cell for cell in current_sheet.cells}
    selected = [delivered_by_address[item.coordinate] for item in comparisons]
    if any(cell.excel_type != "f" for cell in selected):
        msg = "A selected delivered output is not a formula"
        raise ValueError(msg)
    return ProjectionAudit(
        "Historical cached comparison; no current recalculation or source acceptance",
        current.sha256,
        prior.sha256,
        len(current_sheet.cells),
        sum(cell.cached is None for cell in selected),
        result.manifest.run_sha256,
        result.manifest.formulas_sha256,
        result.manifest.python_version,
        result.manifest.polars_version,
        dict(Counter(item.status for item in comparisons)),
        comparisons,
    )


def compare_all_projection_rows(
    source: Worksheet,
    historical: Worksheet,
    projections: tuple[ProjectionComparison, ...],
) -> tuple[AllProjectionComparison, ...]:
    """Compare ALL extrema and means to five individually identified state rows.

    This checks the reviewed original formulas and retains each historical
    cache status. Fractional aggregation uses the decimal representation of the
    already-computed model floats; it does not recalculate the workbook.
    """
    first_rows = (4, 10, 16, 22, 28)
    states = tuple(source[f"A{row}"].value for row in first_rows)
    roles = tuple(source[f"B{row}"].value for row in range(34, 39))
    if (
        any(
            not isinstance(value, str) or not value.strip()
            for value in (*states, *roles)
        )
        or len(set(states)) != len(states)
        or len(set(roles)) != len(roles)
    ):
        msg = "ALL projections require five distinct state and personnel identities"
        raise ValueError(msg)
    indexed = {
        (row.jurisdiction, row.personnel, row.year, row.measure, row.tier): row
        for row in projections
    }
    expected_inputs = len(first_rows) * len(roles) * 5 * 6
    if len(indexed) != len(projections) or len(indexed) != expected_inputs:
        msg = "ALL projections require 750 distinct state projection inputs"
        raise ValueError(msg)
    result: list[AllProjectionComparison] = []
    for offset, role in enumerate(roles):
        if source[f"A{34 + offset}"].value != "ALL" or any(
            source[f"A{row + offset}"].value != state
            or source[f"B{row + offset}"].value != role
            for row, state in zip(first_rows, states, strict=True)
        ):
            msg = "ALL projection rows do not align with the source identities"
            raise ValueError(msg)
        for year in range(5):
            fields: tuple[tuple[str, str, str, Aggregation], ...] = (
                ("Cost", "LL", "MIN", "minimum"),
                ("Cost", "Mid", "AVERAGE", "mean"),
                ("Cost", "UL", "MAX", "maximum"),
                ("Hourly", "LL", "MIN", "minimum"),
                ("Hourly", "Mid", "AVERAGE", "mean"),
                ("Hourly", "UL", "MAX", "maximum"),
            )
            for index, (measure, tier, function, aggregation) in enumerate(fields):
                column = get_column_letter(25 + 9 * year + index)
                address = f"{column}{34 + offset}"
                references = ",".join(
                    f"{column}{row + offset}" for row in reversed(first_rows)
                )
                formula = f"={function}({references})"
                if source[address].value != formula:
                    msg = "ALL formula differs from the reviewed aggregation"
                    raise ValueError(msg)
                inputs: list[AllProjectionSource] = []
                values: list[Fraction] = []
                for row, state in zip(first_rows, states, strict=True):
                    key = (state, role, year, measure, tier)
                    projection = indexed.get(key)
                    coordinate = f"{column}{row + offset}"
                    if projection is None or projection.coordinate != coordinate:
                        msg = "State projection identity or address does not match"
                        raise ValueError(msg)
                    actual = historical[coordinate]
                    inputs.append(
                        AllProjectionSource(
                            str(state),
                            coordinate,
                            _retained_value(actual.value),
                            actual.data_type,
                            projection.model_value,
                            compare_numeric_cache(
                                actual.value,
                                actual.data_type,
                                projection.model_value,
                            ),
                        ),
                    )
                    values.append(Fraction(str(projection.model_value)))
                amount = (
                    min(values)
                    if tier == "LL"
                    else max(values)
                    if tier == "UL"
                    else sum(values) / len(values)
                )
                output = historical[address]
                result.append(
                    AllProjectionComparison(
                        str(role),
                        address,
                        formula,
                        year,
                        measure,
                        tier,
                        aggregation,
                        tuple(inputs),
                        str(amount),
                        _retained_value(output.value),
                        output.data_type,
                        compare_numeric_cache(
                            output.value,
                            output.data_type,
                            float(amount),
                        ),
                    ),
                )
    return tuple(result)


def audit_all_projection(
    delivered: Path,
    historical: Path,
    formulas_path: Path,
) -> AllProjectionAudit:
    """Compare the five-year ALL formulas with separately retained caches."""
    projection = audit_projection(delivered, historical, formulas_path)
    sheet_name = "Labour - Prices (WM)"
    current = read_workbook_catalog(delivered, sheet_names=(sheet_name,))
    prior = read_workbook_catalog(historical, sheet_names=(sheet_name,))
    if (
        current.sha256 != projection.delivered_sha256
        or prior.sha256 != projection.historical_sha256
        or not same_worksheet_source(current, prior)
    ):
        msg = "The ALL worksheet source or workbook fingerprint differs"
        raise ValueError(msg)
    delivered_bytes = delivered.read_bytes()
    historical_bytes = historical.read_bytes()
    if (
        sha256(delivered_bytes).hexdigest() != current.sha256
        or sha256(historical_bytes).hexdigest() != prior.sha256
    ):
        msg = "A workbook changed during the ALL audit"
        raise ValueError(msg)
    with (
        closing(
            openpyxl.load_workbook(BytesIO(delivered_bytes), data_only=False),
        ) as original,
        closing(
            openpyxl.load_workbook(BytesIO(historical_bytes), data_only=True),
        ) as saved,
    ):
        comparisons = compare_all_projection_rows(
            original[sheet_name],
            saved[sheet_name],
            projection.comparisons,
        )
    by_address = {cell.coordinate: cell for cell in current.sheets[0].cells}
    selected = [by_address[item.coordinate] for item in comparisons]
    if any(cell.excel_type != "f" for cell in selected):
        msg = "A selected ALL output is not a formula"
        raise ValueError(msg)
    return AllProjectionAudit(
        "Historical cached ALL comparison; no source or scientific acceptance",
        current.sha256,
        prior.sha256,
        len(current.sheets[0].cells),
        sum(cell.cached is None for cell in selected),
        projection.compatibility_run_sha256,
        projection.formulas_sha256,
        projection.python_version,
        projection.polars_version,
        projection.statuses,
        dict(Counter(source.status for item in comparisons for source in item.sources)),
        dict(Counter(item.status for item in comparisons)),
        comparisons,
    )


def main() -> None:
    """Write a new private, address-level comparison receipt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--historical", type=Path, required=True)
    parser.add_argument("--formulas", type=Path, default=Path("data/formulas.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--all",
        action="store_true",
        help="Compare five-year ALL aggregates",
    )
    args = parser.parse_args()
    report = (
        audit_all_projection(args.workbook, args.historical, args.formulas)
        if args.all
        else audit_projection(args.workbook, args.historical, args.formulas)
    )
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(asdict(report), stream, indent=2, allow_nan=False)
        stream.write("\n")
    statuses = set(report.statuses)
    if isinstance(report, AllProjectionAudit):
        statuses |= set(report.projection_statuses) | set(report.state_statuses)
    if statuses - {"exact", "within_tolerance"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
