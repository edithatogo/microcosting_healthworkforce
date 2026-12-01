# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Version-specific candidate mapping of the legacy component worksheet."""

from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType
from typing import TYPE_CHECKING

from openpyxl.utils.cell import column_index_from_string, range_boundaries

from microcosting_healthworkforce.workbook_tables import (
    ColumnMeaning,
    TableCell,
    TableDefinition,
    extract_tables,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog

WORKBOOK_SHA256 = "c72a5f9d8a232ee559516978537a7efdd1aea6df55738e9d851840fff837ddca"


@dataclass(frozen=True)
class ComponentRecord:
    """One archived row with its original identity and component cells."""

    definition: TableDefinition
    identity_cells: tuple[TableCell, TableCell]
    components: tuple[TableCell, ...]


@dataclass(frozen=True)
class ComponentRecords:
    """Identity-keyed rows bound to the source workbook's fingerprint."""

    workbook_sha256: str
    records: Mapping[tuple[str, str, str], ComponentRecord]

    def __post_init__(self) -> None:
        """Freeze a copy so callers cannot change the archived record set."""
        object.__setattr__(self, "records", MappingProxyType(dict(self.records)))


def component_table_definitions(workbook_sha256: str) -> tuple[TableDefinition, ...]:
    """Describe legacy component values without promoting them to entitlements.

    The five ALL rows contain formatted ranges, not numeric observations. This
    mapping is specific to the examined workbook bytes; a revised workbook must
    be reviewed before reusing its cell positions or meanings.
    """
    if workbook_sha256 != WORKBOOK_SHA256:
        msg = "Component mapping requires the reviewed workbook SHA-256"
        raise ValueError(msg)
    fields = (
        "superannuation",
        "average_penalties",
        "public_holiday_penalty",
        "private_practice_loading",
        "retention_allowance",
        "sick_leave",
        "professional_development",
        "annual_leave",
        "leave_loading",
        "salary_lower",
        "salary_midpoint",
        "salary_upper",
    )
    identity = (
        ColumnMeaning("A", "jurisdiction", None, "identity"),
        ColumnMeaning("B", "personnel_type", None, "identity"),
    )

    def columns(unit: str | None, role: str) -> tuple[ColumnMeaning, ...]:
        return identity + tuple(
            ColumnMeaning(chr(ord("C") + index), field, unit, role)
            for index, field in enumerate(fields)
        )

    return (
        TableDefinition(
            "component_dollars",
            "Components $ and %",
            "A1:N27",
            "archived_candidate",
            "Jurisdiction annual components",
            columns("AUD/year", "historical_component"),
            (1, 2),
        ),
        TableDefinition(
            "component_dollar_display",
            "Components $ and %",
            "A28:N32",
            "archived_candidate",
            "ALL formatted dollar ranges",
            columns(None, "display_text"),
        ),
        TableDefinition(
            "component_shares",
            "Components $ and %",
            "A33:N59",
            "archived_candidate",
            "Jurisdiction component shares",
            columns("fraction", "historical_share"),
            (33, 34),
        ),
        TableDefinition(
            "component_share_display",
            "Components $ and %",
            "A60:N64",
            "archived_candidate",
            "ALL formatted share ranges",
            columns(None, "display_text"),
        ),
    )


def _component_identity(
    definition: TableDefinition,
    row: int,
    identity: tuple[TableCell, TableCell],
) -> tuple[str, str, str]:
    jurisdiction = identity[0].source.value
    personnel = identity[1].source.value
    if (
        not isinstance(jurisdiction, str)
        or not jurisdiction
        or jurisdiction != jurisdiction.strip()
        or not isinstance(personnel, str)
        or not personnel
        or personnel != personnel.strip()
        or any(cell.source.excel_type != "s" for cell in identity)
    ):
        msg = f"Invalid component row identity: {definition.table_id} row {row}"
        raise ValueError(msg)
    return definition.table_id, jurisdiction, personnel


def _component_columns(
    definition: TableDefinition,
) -> tuple[tuple[int, int], tuple[int, ...]]:
    identities = tuple(
        column for column in definition.columns if column.role == "identity"
    )
    components = tuple(
        column for column in definition.columns if column.role != "identity"
    )
    if (
        tuple(column.name for column in identities)
        != (
            "jurisdiction",
            "personnel_type",
        )
        or not components
    ):
        msg = f"Invalid component table schema: {definition.table_id}"
        raise ValueError(msg)
    return (
        (
            column_index_from_string(identities[0].column),
            column_index_from_string(identities[1].column),
        ),
        tuple(column_index_from_string(column.column) for column in components),
    )


def _validate_component(cell: TableCell) -> None:
    value = cell.source.value
    if cell.role == "display_text":
        valid = isinstance(value, str) and bool(value.strip())
        valid = valid and cell.source.excel_type == "s"
    else:
        valid = (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and isfinite(value)
            and cell.source.excel_type == "n"
        )
    if not valid:
        msg = f"Invalid component value: {cell.table_id} {cell.coordinate}"
        raise ValueError(msg)


def extract_component_records(catalog: WorkbookCatalog) -> ComponentRecords:
    """Preserve complete reviewed rows without interpreting display text as numbers."""
    tables = extract_tables(catalog, component_table_definitions(catalog.sha256))
    records: dict[tuple[str, str, str], ComponentRecord] = {}
    seen: set[tuple[str, str, str]] = set()
    for table in tables.tables:
        definition = table.definition
        _, first_row, _, last_row = range_boundaries(definition.area)
        if first_row is None or last_row is None:
            msg = "Component table requires explicit row bounds"
            raise ValueError(msg)
        identity_columns, component_columns = _component_columns(definition)
        expected = {*identity_columns, *component_columns}
        rows: dict[int, dict[int, TableCell]] = {}
        for cell in table.cells:
            if cell.source.row not in definition.header_rows:
                rows.setdefault(cell.source.row, {})[cell.source.column] = cell
        for row in range(first_row, last_row + 1):
            if row in definition.header_rows:
                continue
            cells = rows.get(row, {})
            if cells.keys() != expected:
                msg = f"Incomplete component row: {definition.table_id} row {row}"
                raise ValueError(msg)
            identity = (cells[identity_columns[0]], cells[identity_columns[1]])
            key = _component_identity(definition, row, identity)
            normalized = (key[0], key[1].casefold(), key[2].casefold())
            if normalized in seen:
                msg = f"Duplicate component row identity: {key}"
                raise ValueError(msg)
            seen.add(normalized)
            components = tuple(cells[column] for column in component_columns)
            for cell in components:
                _validate_component(cell)
            records[key] = ComponentRecord(definition, identity, components)
    return ComponentRecords(catalog.sha256, records)
