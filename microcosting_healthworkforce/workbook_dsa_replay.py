# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay historical DSA cost formulas against a separately saved workbook cache."""

import argparse
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from math import isfinite
from pathlib import Path
from typing import TYPE_CHECKING

from openpyxl.utils.cell import column_index_from_string

from microcosting_healthworkforce.formula_parser import evaluate_expression
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_profile import load_candidate_profile
from microcosting_healthworkforce.workbook_projection_audit import (
    DELIVERED_SHA256,
    HISTORICAL_SHA256,
    compare_numeric_cache,
    same_worksheet_source,
)
from microcosting_healthworkforce.workbook_tables import extract_tables

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_catalog import (
        CellRecord,
        WorkbookCatalog,
    )
    from microcosting_healthworkforce.workbook_projection_audit import ProjectionStatus
    from microcosting_healthworkforce.workbook_tables import TableDefinition

SHEET = "Labour - Prices (DSA)"
_OUTPUT_ROLES = {"archived_sensitivity_bound", "archived_sensitivity_scenario"}
_FIRST_COST_COLUMN = column_index_from_string("BA")
_LAST_COST_COLUMN = column_index_from_string("DH")
_CELL_REFERENCE = re.compile(r"\$?([A-Z]{1,3})\$?([1-9][0-9]*)")
_EXPECTED_OUTPUTS = 1800


@dataclass(frozen=True)
class DsaCostComparison:
    """Retain the original formula, dependencies and independent cache outcome."""

    coordinate: str
    jurisdiction: str
    personnel: str
    measure: str
    unit: str
    formula: str
    input_cells: tuple[str, ...]
    blank_inputs: tuple[str, ...]
    model_value: float
    historical_value: str | None
    historical_type: str
    status: ProjectionStatus


@dataclass(frozen=True)
class DsaCostAudit:
    """Bind the historical comparisons to the two original workbook editions."""

    sheet: str
    delivered_sha256: str
    historical_sha256: str
    source_cells_compared: int
    delivered_missing_caches: int
    expression_count: int
    statuses: dict[str, int]
    comparisons: tuple[DsaCostComparison, ...]


def _formula_binding(cell: CellRecord) -> tuple[str, dict[str, str]]:
    """Bind only reviewed same-row references to the shared arithmetic compiler."""
    formula = cell.value
    if (
        cell.excel_type != "f"
        or not isinstance(formula, str)
        or not formula.startswith("=")
    ):
        msg = f"DSA cost at {cell.coordinate} requires an arithmetic formula"
        raise ValueError(msg)
    references = _CELL_REFERENCE.findall(formula)
    if not references or any(int(row) != cell.row for _, row in references):
        msg = f"DSA cost at {cell.coordinate} requires same-row input references"
        raise ValueError(msg)
    return _CELL_REFERENCE.sub(r"\1", formula[1:]), {
        column: f"{column}{row}" for column, row in references
    }


def _number(
    address: str,
    output: str,
    saved: dict[str, CellRecord],
    selected_outputs: set[str],
    calculated: dict[str, float],
) -> float:
    if address in selected_outputs:
        if address in calculated:
            return calculated[address]
        msg = f"Calculated DSA dependency is unavailable at {address}"
        raise ValueError(msg)
    cell = saved.get(address)
    if cell is None and (address, output) == ("AK34", "CW34"):
        # Preserve Excel's arithmetic treatment of the reviewed blank operand.
        return 0.0
    if cell is not None:
        value = cell.cached if cell.excel_type == "f" else cell.value
        kind = cell.cached_type if cell.excel_type == "f" else cell.excel_type
        if (
            kind == "n"
            and isinstance(value, (int, float))
            and not isinstance(value, bool)
            and isfinite(value)
        ):
            return float(value)
    msg = f"Missing numeric DSA input at {address}"
    raise ValueError(msg)


def _label(cells: dict[str, CellRecord], address: str) -> str:
    cell = cells.get(address)
    if (
        cell is not None
        and cell.excel_type == "s"
        and isinstance(cell.value, str)
        and cell.value.strip()
    ):
        return cell.value
    msg = f"DSA source is missing a literal identity at {address}"
    raise ValueError(msg)


def compare_dsa_costs(
    delivered: WorkbookCatalog,
    historical: WorkbookCatalog,
    definitions: tuple[TableDefinition, ...],
) -> DsaCostAudit:
    """Recompute the declared cost cells using original numeric inputs."""
    if (
        not same_worksheet_source(delivered, historical)
        or delivered.sheets[0].name != SHEET
    ):
        msg = "The DSA worksheet source differs between workbook editions"
        raise ValueError(msg)
    extraction = extract_tables(delivered, definitions)
    outputs = sorted(
        (
            cell
            for table in extraction.tables
            for cell in table.cells
            if cell.role in _OUTPUT_ROLES
            and _FIRST_COST_COLUMN <= cell.source.column <= _LAST_COST_COLUMN
        ),
        key=lambda cell: (cell.source.row, cell.source.column),
    )
    if not outputs:
        msg = "DSA replay requires declared cost outputs"
        raise ValueError(msg)
    selected = {cell.coordinate for cell in outputs}
    saved = {cell.coordinate: cell for cell in historical.sheets[0].cells}
    calculated: dict[str, float] = {}
    expressions: set[str] = set()
    comparisons: list[DsaCostComparison] = []
    for output in outputs:
        cell = output.source
        coordinate = cell.coordinate
        if output.column_name is None or output.unit not in ("AUD/year", "AUD/hour"):
            msg = f"DSA cost at {coordinate} requires a declared measure and unit"
            raise ValueError(msg)
        expression, binding = _formula_binding(cell)
        expressions.add(expression)
        values = {
            parameter: _number(address, coordinate, saved, selected, calculated)
            for parameter, address in binding.items()
        }
        value = evaluate_expression(expression, values)
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            msg = f"DSA calculation at {coordinate} did not return a number"
            raise TypeError(msg)
        calculated[coordinate] = float(value)
        prior = saved[coordinate]
        comparisons.append(
            DsaCostComparison(
                coordinate,
                _label(saved, f"A{cell.row}"),
                _label(saved, f"B{cell.row}"),
                output.column_name,
                output.unit,
                str(cell.value),
                tuple(binding.values()),
                tuple(address for address in binding.values() if address not in saved),
                float(value),
                None if prior.cached is None else str(prior.cached),
                prior.cached_type,
                compare_numeric_cache(prior.cached, prior.cached_type, float(value)),
            ),
        )
    return DsaCostAudit(
        SHEET,
        delivered.sha256,
        historical.sha256,
        len(delivered.sheets[0].cells),
        sum(output.source.cached is None for output in outputs),
        len(expressions),
        dict(Counter(item.status for item in comparisons)),
        tuple(comparisons),
    )


def audit_dsa_costs(delivered_path: Path, historical_path: Path) -> DsaCostAudit:
    """Qualify the selected DSA costs for the two pinned workbook editions."""
    delivered = read_workbook_catalog(delivered_path, sheet_names=(SHEET,))
    historical = read_workbook_catalog(historical_path, sheet_names=(SHEET,))
    if (delivered.sha256, historical.sha256) != (DELIVERED_SHA256, HISTORICAL_SHA256):
        msg = (
            "DSA replay requires the reviewed delivered and historical workbook hashes"
        )
        raise ValueError(msg)
    definitions = tuple(
        table
        for table in load_candidate_profile().table_definitions(delivered.sha256)
        if table.sheet == SHEET
    )
    report = compare_dsa_costs(delivered, historical, definitions)
    if len(report.comparisons) != _EXPECTED_OUTPUTS:
        msg = "DSA replay did not resolve all reviewed cost coordinates"
        raise ValueError(msg)
    return report


def main() -> None:
    """Write a private address-level comparison and fail if a cost differs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--historical", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    audit = audit_dsa_costs(args.workbook, args.historical)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(asdict(audit), stream, indent=2, allow_nan=False)
        stream.write("\n")
    if set(audit.statuses) - {"exact", "within_tolerance"}:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
