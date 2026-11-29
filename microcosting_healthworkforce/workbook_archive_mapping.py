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
_PUBLICATION = "Labour - Prices (DSA, Pub)"
_HOURLY_ARCHIVE = "Labour - Prices (DSA,Val,Lo (2)"
_BASELINE = "Labour - Pr (PSA,Val,Hr)"
_BOUND_ROW_COLUMNS = 6
_SCENARIO_LABELS = {
    "hours worked": "hours worked per week",
    "superannuation": "superannuation rate",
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
            ("lower", "midpoint", "upper"),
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


def main() -> None:
    """Write the exact comparisons as JSON for a private replay."""
    parser = ArgumentParser(description="Compare pinned workbook publication bounds.")
    parser.add_argument("workbook", type=Path)
    args = parser.parse_args()
    comparisons = compare_publication_bounds(args.workbook)
    payload = {
        "workbook_sha256": WORKBOOK_SHA256,
        "comparisons": [asdict(row) for row in comparisons],
    }
    sys.stdout.write(json.dumps(payload, indent=2) + "\n")


if __name__ == "__main__":
    main()
