# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Map and compare the original workbook's archived sensitivity results."""

import json
import sys
from argparse import ArgumentParser
from dataclasses import asdict, dataclass
from math import isfinite
from pathlib import Path
from typing import TYPE_CHECKING

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_profile import load_candidate_profile
from microcosting_healthworkforce.workbook_tables import (
    ColumnMeaning,
    TableDefinition,
    extract_tables,
)

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_catalog import CellRecord
    from microcosting_healthworkforce.workbook_tables import ExtractedTable

WORKBOOK_SHA256 = "c72a5f9d8a232ee559516978537a7efdd1aea6df55738e9d851840fff837ddca"
HISTORICAL_WORKBOOK_SHA256 = (
    "4f72fa10fdee05c166994e8dcfa7644c6b15e3d6ccb616ba91244d55876a1e4e"
)
_PUBLICATION = "Labour - Prices (DSA, Pub)"
_DSA = "Labour - Prices (DSA)"
_PRIMARY = "Labour - Prices"
_DSA_VALUES = "Labour - Prices (DSA, Values)"
_HOURLY_ARCHIVE = "Labour - Prices (DSA,Val,Lo (2)"
_BASELINE = "Labour - Pr (PSA,Val,Hr)"
_BOUND_ROW_COLUMNS = 6
_BOUNDS = ("lower", "midpoint", "upper")
_DSA_INPUT_ROWS = range(4, 39)
_STATE_ROLE_ROWS = 25
_PERSONNEL_TYPES = 5
_MIDPOINT_INPUTS = (
    ("superannuation", "J", "K"),
    ("weekly_hours", "K", "N"),
    ("productive_fraction", "L", "Q"),
    ("average_penalties", "M", "T"),
    ("public_holiday_penalty", "N", "W"),
    ("private_practice", "O", "Z"),
    ("attraction_and_retention", "P", "AC"),
    ("sick_leave", "Q", "AF"),
    ("professional_development", "R", "AI"),
    ("annual_leave", "S", "AL"),
    ("annual_leave_loading", "T", "AO"),
    ("salary", "W", "AS"),
)
_ARCHIVE_MIDPOINTS = (
    ("Superannuation Rate", "I", "J", "BB"),
    ("Hours worked per week", "O", "P", "BH"),
    ("Average Penalties", "U", "V", "BN"),
    ("Public Holiday Penalty", "AA", "AB", "BT"),
    ("Private Practice Loading", "AG", "AH", "BZ"),
    ("Attraction and Retention Allowance", "AM", "AN", "CF"),
    ("Sick Leave", "AS", "AT", "CL"),
    ("Professional Development Allowance", "AY", "AZ", "CR"),
    ("Annual Leave", "BE", "BF", "CX"),
    ("Leave Loading (%)", "BK", "BL", "DD"),
)
_SCENARIO_LABELS = {
    "hours worked": "hours worked per week",
    "superannuation": "superannuation rate",
}
_BASE_COLUMNS = {
    "superannuation": "K",
    "average_penalties": "T",
    "public_holiday_penalty": "W",
    "private_practice_loading": "Z",
    "attraction_and_retention": "AC",
    "sick_leave": "AF",
    "professional_development": "AI",
    "annual_leave_weeks": "AL",
    "annual_leave_loading": "AO",
    "productive_fraction": "Q",
    "weekly_hours": "N",
}
_PUBLICATION_VARIATIONS = {
    "superannuation rate": ("superannuation", ("J", "K", "L")),
    "average penalties": ("average_penalties", ("S", "T", "U")),
    "public holiday penalty": ("public_holiday_penalty", ("V", "W", "X")),
    "hours worked per week": ("weekly_hours", ("O", "N", "M")),
}


def archive_table_definitions(workbook_sha256: str) -> tuple[TableDefinition, ...]:
    """Keep archived deterministic bounds separate from probabilistic outputs."""
    if workbook_sha256 != WORKBOOK_SHA256:
        msg = "Archive mapping requires the reviewed workbook SHA-256"
        raise ValueError(msg)
    identity = (
        ColumnMeaning("A", "personnel_type", None, "identity"),
        ColumnMeaning("B", "jurisdiction", None, "identity"),
        ColumnMeaning("C", "sensitivity_variable", None, "identity"),
    )
    annual = (
        ColumnMeaning("D", "annual_lower", "AUD/year", "archived_bound"),
        ColumnMeaning("E", "annual_midpoint", "AUD/year", "archived_bound"),
        ColumnMeaning("F", "annual_upper", "AUD/year", "archived_bound"),
    )
    hourly = (
        ColumnMeaning("D", "hourly_lower", "AUD/hour", "archived_bound"),
        ColumnMeaning("E", "hourly_midpoint", "AUD/hour", "archived_bound"),
        ColumnMeaning("F", "hourly_upper", "AUD/hour", "archived_bound"),
    )
    paired_hourly = (
        ColumnMeaning("G", "hourly_lower", "AUD/hour", "archived_bound"),
        ColumnMeaning("H", "hourly_midpoint", "AUD/hour", "archived_bound"),
        ColumnMeaning("I", "hourly_upper", "AUD/hour", "archived_bound"),
    )
    return (
        TableDefinition(
            "dsa_annual_hourly_long",
            "Labour - Prices (DSA,Val,Long)",
            "A1:I332",
            "archived_candidate",
            "Historical deterministic sensitivity outputs",
            (*identity, *annual, *paired_hourly),
            (1, 2),
        ),
        TableDefinition(
            "dsa_hourly_long",
            _HOURLY_ARCHIVE,
            "A1:F331",
            "archived_candidate",
            "Separate historical hourly sensitivity archive",
            (*identity, *hourly),
            (1,),
        ),
        TableDefinition(
            "psa_labelled_annual_long",
            "Labour - Pr (PSA,Val,Long,Tot)",
            "A1:F331",
            "archived_candidate",
            "PSA-labelled historical sensitivity bounds, not PSA draws",
            (*identity, *annual),
            (1,),
        ),
        TableDefinition(
            "psa_labelled_hourly_baseline",
            _BASELINE,
            "A1:F31",
            "archived_candidate",
            "PSA-labelled baseline bounds, not PSA draws",
            (*identity, *hourly),
            (1,),
        ),
    )


@dataclass(frozen=True)
class PublicationComparison:
    """Compare one numeric literal against the corresponding archived bounds."""

    personnel_type: str
    jurisdiction: str
    scenario: str
    bound: str
    publication_cell: str
    archive_cell: str
    baseline_cell: str
    published: str
    archived: str
    baseline: str
    matches_archive: bool
    matches_baseline: bool


@dataclass(frozen=True)
class SensitivityInputComparison:
    """Retain both original cells and their available numeric comparison."""

    jurisdiction: str
    personnel_type: str
    parameter: str
    primary_cell: CellRecord
    dsa_cell: CellRecord
    matches: bool | None


@dataclass(frozen=True)
class SensitivityArchiveComparison:
    """Compare an archived scenario midpoint to the archived base midpoint."""

    jurisdiction: str
    personnel_type: str
    scenario: str
    baseline_cell: CellRecord
    scenario_cell: CellRecord
    dsa_baseline_formula: CellRecord
    dsa_scenario_formula: CellRecord
    matches: bool


@dataclass(frozen=True)
class SensitivityBaselineAudit:
    """A workbook-bound diagnostic, not a scenario or scientific oracle."""

    workbook_sha256: str
    primary_sheet: str
    dsa_sheet: str
    archive_sheet: str
    input_comparisons: tuple[SensitivityInputComparison, ...]
    archive_comparisons: tuple[SensitivityArchiveComparison, ...]


def _label(cell: CellRecord) -> str:
    value = cell.value
    if not isinstance(value, str) or not value.strip() or cell.excel_type != "s":
        msg = f"Missing or invalid identity at {cell.coordinate}"
        raise ValueError(msg)
    return value.strip().casefold()


def _number(cell: CellRecord) -> int | float:
    value = cell.value
    if (
        cell.excel_type != "n"
        or not isinstance(value, (int, float))
        or not isfinite(value)
    ):
        msg = f"Expected a finite numeric literal at {cell.coordinate}"
        raise ValueError(msg)
    return value


def _available_number(cell: CellRecord) -> int | float | None:
    value = cell.value if cell.excel_type == "n" else cell.cached
    usable = cell.excel_type == "n" or (
        cell.excel_type == "f" and cell.cached_type == "n"
    )
    if not usable or isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if isfinite(value) else None


def _sensitivity_rows(
    cells: dict[str, CellRecord],
    rows: range,
) -> dict[tuple[str, str], int]:
    result: dict[tuple[str, str], int] = {}
    for row in rows:
        jurisdiction, personnel = cells.get(f"A{row}"), cells.get(f"B{row}")
        if jurisdiction is None and personnel is None:
            continue
        if jurisdiction is None or personnel is None:
            msg = f"Incomplete sensitivity identity at row {row}"
            raise ValueError(msg)
        key = (_label(jurisdiction), _label(personnel))
        if key in result:
            msg = f"Duplicate sensitivity identity at row {row}"
            raise ValueError(msg)
        result[key] = row
    return result


def audit_sensitivity_baselines(path: Path) -> SensitivityBaselineAudit:
    """Compare original inputs and archived midpoints without inferring caches.

    The fixed addresses apply only to the reviewed workbook. An unavailable
    formula cache or Excel error has no numeric match outcome; the original
    cell record remains available to the caller.
    """
    catalog = read_workbook_catalog(path, sheet_names=(_PRIMARY, _DSA, _DSA_VALUES))
    if catalog.sha256 != WORKBOOK_SHA256:
        msg = "Sensitivity baseline audit requires the reviewed workbook SHA-256"
        raise ValueError(msg)
    sheets = {
        sheet.name: {cell.coordinate: cell for cell in sheet.cells}
        for sheet in catalog.sheets
    }
    primary, dsa, archive = (sheets[name] for name in (_PRIMARY, _DSA, _DSA_VALUES))
    primary_rows = _sensitivity_rows(primary, range(4, 33))
    dsa_rows = _sensitivity_rows(dsa, _DSA_INPUT_ROWS)
    archive_rows = _sensitivity_rows(archive, range(4, 34))
    states = {key for key in dsa_rows if key[0] != "all"}
    all_roles = {("all", role) for _, role in states}
    if (
        len(primary_rows) != _STATE_ROLE_ROWS
        or len(all_roles) != _PERSONNEL_TYPES
        or set(primary_rows) != states
        or set(dsa_rows) != states | all_roles
        or set(archive_rows) != states | all_roles
    ):
        msg = "Sensitivity baseline identities disagree"
        raise ValueError(msg)

    inputs: list[SensitivityInputComparison] = []
    for jurisdiction, personnel in primary_rows:
        key = (jurisdiction, personnel)
        for parameter, primary_column, dsa_column in _MIDPOINT_INPUTS:
            first = primary[f"{primary_column}{primary_rows[key]}"]
            second = dsa[f"{dsa_column}{dsa_rows[key]}"]
            first_value, second_value = (
                _available_number(first),
                _available_number(second),
            )
            matches = (
                None
                if first_value is None or second_value is None
                else first_value == second_value
            )
            inputs.append(
                SensitivityInputComparison(
                    jurisdiction,
                    personnel,
                    parameter,
                    first,
                    second,
                    matches,
                ),
            )

    archived: list[SensitivityArchiveComparison] = []
    if _label(archive["C1"]) != "base case" or _label(archive["D3"]) != "mp":
        msg = "Archived base midpoint header disagrees"
        raise ValueError(msg)
    for scenario, heading_column, value_column, dsa_column in _ARCHIVE_MIDPOINTS:
        if (
            _label(archive[f"{heading_column}1"]) != scenario.casefold()
            or _label(archive[f"{value_column}3"]) != "mp"
        ):
            msg = "Archived sensitivity midpoint header disagrees"
            raise ValueError(msg)
        for (jurisdiction, personnel), row in archive_rows.items():
            baseline = archive[f"D{row}"]
            value = archive[f"{value_column}{row}"]
            dsa_row = dsa_rows[jurisdiction, personnel]
            archived.append(
                SensitivityArchiveComparison(
                    jurisdiction,
                    personnel,
                    scenario,
                    baseline,
                    value,
                    dsa[f"AV{dsa_row}"],
                    dsa[f"{dsa_column}{dsa_row}"],
                    _number(baseline) == _number(value),
                ),
            )
    return SensitivityBaselineAudit(
        catalog.sha256,
        _PRIMARY,
        _DSA,
        _DSA_VALUES,
        tuple(inputs),
        tuple(archived),
    )


def _bound_rows(
    table: ExtractedTable,
    identity_columns: tuple[int, int, int],
) -> dict[tuple[str, str, str], tuple[CellRecord, CellRecord, CellRecord]]:
    by_row: dict[int, dict[int, CellRecord]] = {}
    for cell in table.cells:
        source = cell.source
        if (
            source.row not in table.definition.header_rows
            and source.column <= _BOUND_ROW_COLUMNS
        ):
            by_row.setdefault(source.row, {})[source.column] = source
    result: dict[tuple[str, str, str], tuple[CellRecord, CellRecord, CellRecord]] = {}
    for row, cells in by_row.items():
        if len(cells) != _BOUND_ROW_COLUMNS:
            msg = f"Incomplete bounds row at {table.definition.sheet}!{row}"
            raise ValueError(msg)
        role, jurisdiction, scenario = (_label(cells[col]) for col in identity_columns)
        key = (role, jurisdiction, _SCENARIO_LABELS.get(scenario, scenario))
        if key in result:
            msg = f"Duplicate bounds identity at {table.definition.sheet}!{row}"
            raise ValueError(msg)
        result[key] = cells[4], cells[5], cells[6]
    return result


def compare_publication_bounds(path: Path) -> tuple[PublicationComparison, ...]:
    """Trace all published hourly bounds on the pinned original workbook.

    Match by personnel, jurisdiction, sensitivity label and bound. The result
    records exact value equality, with no inferred source or statistical meaning.
    """
    catalog = read_workbook_catalog(
        path,
        sheet_names=(_PUBLICATION, _HOURLY_ARCHIVE, _BASELINE),
    )
    definitions = archive_table_definitions(catalog.sha256)
    published_definition = next(
        item
        for item in load_candidate_profile().table_definitions(catalog.sha256)
        if item.table_id == "WS10-R01-numeric"
    )
    archive_definitions = tuple(
        item for item in definitions if item.sheet in {_HOURLY_ARCHIVE, _BASELINE}
    )
    published_table, archive_table, baseline_table = extract_tables(
        catalog,
        (published_definition, *archive_definitions),
    ).tables
    published = _bound_rows(published_table, (1, 3, 2))
    archived = _bound_rows(archive_table, (1, 2, 3))
    baseline = _bound_rows(baseline_table, (1, 2, 3))
    baseline_keys = {
        (role, jurisdiction, "base case") for role, jurisdiction, _ in published
    }
    if (
        not published
        or baseline.keys() != baseline_keys
        or not published.keys().isdisjoint(baseline)
        or archived.keys() != published.keys() | baseline_keys
    ):
        msg = "Publication, archived sensitivities and baseline identities disagree"
        raise ValueError(msg)

    comparisons: list[PublicationComparison] = []
    for key, cells in published.items():
        role, jurisdiction, scenario = key
        for bound, pub, arc, base in zip(
            _BOUNDS,
            cells,
            archived[key],
            baseline[role, jurisdiction, "base case"],
            strict=True,
        ):
            value, archive_value, baseline_value = map(_number, (pub, arc, base))
            comparisons.append(
                PublicationComparison(
                    personnel_type=role,
                    jurisdiction=jurisdiction,
                    scenario=scenario,
                    bound=bound,
                    publication_cell=f"{_PUBLICATION}!{pub.coordinate}",
                    archive_cell=f"{_HOURLY_ARCHIVE}!{arc.coordinate}",
                    baseline_cell=f"{_BASELINE}!{base.coordinate}",
                    published=str(value),
                    archived=str(archive_value),
                    baseline=str(baseline_value),
                    matches_archive=value == archive_value,
                    matches_baseline=value == baseline_value,
                ),
            )
    return tuple(comparisons)


def _publication_columns(scenario: str, bound: str) -> dict[str, str]:
    index = _BOUNDS.index(bound)
    columns = {"salary": ("AR", "AS", "AT")[index], **_BASE_COLUMNS}
    variation = _PUBLICATION_VARIATIONS.get(scenario)
    if variation is not None:
        field, endpoints = variation
        columns[field] = endpoints[index]
    return columns


def _publication_hourly_cost(values: dict[str, float]) -> float:
    # Preserve the archived Excel expression's evaluation order.
    salary = values["salary"]
    annual_leave = (
        salary
        * ((52 + values["annual_leave_weeks"]) / 52)
        * (1 + values["annual_leave_loading"])
    )
    annual = (
        salary
        + salary * values["superannuation"]
        + salary * values["average_penalties"]
        + salary * values["public_holiday_penalty"]
        + salary * values["private_practice_loading"]
        + salary * values["attraction_and_retention"]
        + salary * values["sick_leave"]
        + values["professional_development"]
        + annual_leave
    )
    return annual / values["productive_fraction"] / 52 / values["weekly_hours"]


def _historical_number(cell: CellRecord) -> float:
    if cell.excel_type != "f":
        return float(_number(cell))
    value = cell.cached
    if (
        cell.cached_type != "n"
        or not isinstance(value, (float, int))
        or not isfinite(value)
    ):
        msg = f"Missing numeric formula cache at {_DSA}!{cell.coordinate}"
        raise ValueError(msg)
    return float(value)


def replay_publication_bounds(
    workbook: Path,
    historical_workbook: Path,
) -> dict[str, object]:
    """Recalculate the published bounds from the hash-pinned historical DSA inputs."""
    targets = compare_publication_bounds(workbook)
    historical = read_workbook_catalog(
        historical_workbook,
        sheet_names=(_DSA, _PUBLICATION),
    )
    if historical.sha256 != HISTORICAL_WORKBOOK_SHA256:
        msg = "Publication replay requires the historical cached workbook SHA-256"
        raise ValueError(msg)

    sheets = {
        sheet.name: {cell.coordinate: cell for cell in sheet.cells}
        for sheet in historical.sheets
    }
    dsa = sheets[_DSA]
    source_rows = {
        (_label(dsa[f"B{cell.row}"]), _label(cell)): cell.row
        for cell in dsa.values()
        if cell.column == 1 and cell.row in _DSA_INPUT_ROWS
    }
    comparisons: list[dict[str, object]] = []
    historical_matches = current_matches = previously_unmatched = recovered = 0
    for target in targets:
        row = source_rows[target.personnel_type, target.jurisdiction]
        columns = _publication_columns(target.scenario, target.bound)
        addresses = {field: f"{column}{row}" for field, column in columns.items()}
        values = {
            field: _historical_number(dsa[address])
            for field, address in addresses.items()
        }
        calculated = _publication_hourly_cost(values)
        target_address = target.publication_cell.removeprefix(f"{_PUBLICATION}!")
        stored = _number(sheets[_PUBLICATION][target_address])
        # The later workbook save serialised the literal with 16 significant digits.
        serialised = format(calculated, ".16g")
        historical_match = calculated == stored
        current_match = float(serialised) == float(target.published)
        unmatched = not (target.matches_archive or target.matches_baseline)
        historical_matches += historical_match
        current_matches += current_match
        previously_unmatched += unmatched
        recovered += unmatched and historical_match and current_match
        comparisons.append(
            {
                "publication_cell": target.publication_cell,
                "personnel_type": target.personnel_type,
                "jurisdiction": target.jurisdiction,
                "scenario": target.scenario,
                "bound": target.bound,
                "inputs": {
                    field: f"{_DSA}!{cell}" for field, cell in addresses.items()
                },
                "calculated": str(calculated),
                "historical_literal": str(stored),
                "serialised": serialised,
                "current_literal": target.published,
                "matches_historical": historical_match,
                "matches_current": current_match,
                "previously_unmatched": unmatched,
            },
        )
    return {
        "workbook_sha256": WORKBOOK_SHA256,
        "historical_workbook_sha256": historical.sha256,
        "historical_matches": historical_matches,
        "current_matches": current_matches,
        "previously_unmatched": previously_unmatched,
        "recovered": recovered,
        "passed": historical_matches == current_matches == len(targets),
        "comparisons": comparisons,
    }


def main() -> None:
    """Write the exact comparisons as JSON for a private replay."""
    parser = ArgumentParser(description="Compare pinned workbook publication bounds.")
    parser.add_argument("workbook", type=Path)
    parser.add_argument(
        "--audit-midpoints",
        action="store_true",
        help="Compare primary and archived sensitivity baselines by cell address.",
    )
    parser.add_argument(
        "--historical-workbook",
        type=Path,
        help="Replay the calculation using the original Excel workbook with caches.",
    )
    args = parser.parse_args()
    if args.audit_midpoints:
        if args.historical_workbook is not None:
            parser.error(
                "--audit-midpoints cannot be combined with --historical-workbook",
            )
        audit = audit_sensitivity_baselines(args.workbook)
        sys.stdout.write(json.dumps(asdict(audit), indent=2, default=str) + "\n")
        return
    if args.historical_workbook is not None:
        result = replay_publication_bounds(args.workbook, args.historical_workbook)
        sys.stdout.write(json.dumps(result, indent=2) + "\n")
        if not result["passed"]:
            raise SystemExit(1)
        return

    comparisons = compare_publication_bounds(args.workbook)
    payload = {
        "workbook_sha256": WORKBOOK_SHA256,
        "comparisons": [asdict(row) for row in comparisons],
    }
    sys.stdout.write(json.dumps(payload, indent=2) + "\n")


if __name__ == "__main__":
    main()
