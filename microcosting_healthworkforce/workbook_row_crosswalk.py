# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reviewed structural row links for the pinned historical workbook."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from microcosting_healthworkforce.workbook_profile import load_candidate_profile
from microcosting_healthworkforce.workbook_tables import (
    index_direct_reference_rows,
    link_table_rows,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog
    from microcosting_healthworkforce.workbook_tables import (
        IndexedTableRow,
        LinkedTableRow,
        TableExtraction,
    )

type OtherSection = Literal["context", "headers", "formula", "unresolved_value"]

_OTHER: Mapping[str, tuple[str, str, OtherSection]] = MappingProxyType(
    {
        "WS03-R01": ("Medicare Enrolments", "A1:A3", "context"),
        "WS03-R02-method_notes": ("Medicare Enrolments", "A23:A28", "context"),
        "WS03-R02-footer_notes": ("Medicare Enrolments", "A38:A41", "context"),
        "WS04-R01-fraction-sum": ("Weightings", "H7:H7", "formula"),
        "WS06-R06-isolated": ("Labour - Prices (DSA)", "AK39:AK39", "unresolved_value"),
        "WS10-R01-jurisdiction_headers": (
            "Labour - Prices (DSA, Pub)",
            "T1:AG3",
            "headers",
        ),
        "WS19-R01": ("Assumptions", "A1:B6", "context"),
        "WS20-R01": ("PSA - Validation", "A1:A2", "unresolved_value"),
    },
)


@dataclass(frozen=True)
class WorkbookRowCrosswalk:
    """Keep every candidate section and its reviewed structural disposition."""

    extraction: TableExtraction
    indexed: Mapping[str, Mapping[tuple[str, ...], IndexedTableRow]]
    linked: Mapping[str, Mapping[tuple[str, ...], LinkedTableRow]]
    other: Mapping[str, OtherSection]


def _reviewed_pairs(names: set[str]) -> dict[str, str]:
    """Identify the already-reviewed Year, DSA and archive link families."""
    pairs: dict[str, str] = {}
    three_parts = 3
    for name in sorted(names):
        parts = name.split("-")
        if parts[0] in ("WS01", "WS02") and parts[-1].startswith("year"):
            identity = "-".join(parts[:-1]) + "-inputs"
        elif (
            parts[0] == "WS06"
            and len(parts) == three_parts
            and parts[1] in ("R01", "R02", "R03", "R04", "R05")
            and parts[2] != "inputs"
        ):
            identity = "-".join(parts[:2]) + "-inputs"
        elif (
            parts[0] == "WS07"
            and len(parts) == three_parts
            and parts[2] != "identities"
        ):
            identity = "-".join(parts[:2]) + "-identities"
        else:
            continue
        if identity not in names:
            msg = "Reviewed output section has no identity section"
            raise ValueError(msg)
        pairs[name] = identity
    return pairs


def build_row_crosswalk(catalog: WorkbookCatalog) -> WorkbookRowCrosswalk:
    """Bind all candidate sections to row identities or explicit other status.

    The bundled profile applies only to its pinned workbook. This is a
    structural map: it neither evaluates formulas nor accepts prices, units,
    source applicability or scientific assumptions.
    """
    extraction = load_candidate_profile().reconcile(catalog).extraction
    tables = {table.definition.table_id: table for table in extraction.tables}
    for name, (sheet, area, _) in _OTHER.items():
        if name not in tables or (
            tables[name].definition.sheet,
            tables[name].definition.area,
        ) != (sheet, area):
            msg = "Reviewed non-row workbook section layout has changed"
            raise ValueError(msg)
    pairs = _reviewed_pairs(set(tables))
    indexed = {
        name: index_direct_reference_rows(extraction, catalog, name)
        for name, table in tables.items()
        if any(column.role == "identity" for column in table.definition.columns)
    }
    linked = {
        name: link_table_rows(extraction, catalog, identity, name)
        for name, identity in pairs.items()
    }
    if (
        set(indexed) & (set(linked) | set(_OTHER))
        or set(linked) & set(_OTHER)
        or set(indexed) | set(linked) | set(_OTHER) != set(tables)
    ):
        msg = "Candidate workbook has overlapping or unclassified sections"
        raise ValueError(msg)
    return WorkbookRowCrosswalk(
        extraction,
        MappingProxyType(indexed),
        MappingProxyType(linked),
        MappingProxyType({name: values[2] for name, values in _OTHER.items()}),
    )
