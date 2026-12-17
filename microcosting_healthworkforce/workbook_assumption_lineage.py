# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Link explicit capacity-loss assumptions to historical workbook inputs."""

import json
from dataclasses import dataclass
from hashlib import sha256
from types import MappingProxyType
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from microcosting_healthworkforce.capacity_costing import (
    CapacityLoss,
    CapacityScenarioInputs,
)
from microcosting_healthworkforce.workbook_input_lineage import ASSUMPTION_ROWS

if TYPE_CHECKING:
    from collections.abc import Mapping

    from microcosting_healthworkforce.workbook_input_lineage import (
        CellLink,
        FieldReview,
        WorkbookField,
        WorkbookInputLineage,
    )
    from microcosting_healthworkforce.workbook_row_crosswalk import WorkbookRowCrosswalk
    from microcosting_healthworkforce.workbook_tables import IndexedTableRow


@dataclass(frozen=True)
class WorkbookAssumptionLink:
    """One original assumption row and its independently reviewed input field."""

    row: IndexedTableRow
    field: WorkbookField


@dataclass(frozen=True)
class WorkbookAssumptionReport:
    """Bind original note cells and field dispositions to their workbook edition."""

    workbook_sha256: str
    lineage_sha256: str
    links: Mapping[str, WorkbookAssumptionLink]


def link_workbook_assumptions(
    crosswalk: WorkbookRowCrosswalk,
    lineage: WorkbookInputLineage,
) -> WorkbookAssumptionReport:
    """Reconcile reviewed input fields with their original assumption rows.

    The method checks the reviewed cell addresses and source text without
    accepting the assumptions as observed facts or applicable conditions.
    """
    if crosswalk.extraction.workbook_sha256 != lineage.workbook_sha256:
        msg = "Assumption crosswalk and input lineage have different workbooks"
        raise ValueError(msg)
    rows = crosswalk.indexed.get("WS19-R01")
    if rows is None:
        msg = "The workbook assumption identities are missing"
        raise ValueError(msg)
    by_row = {row.row: row for row in rows.values()}
    if len(by_row) != len(rows) or set(by_row) != set(ASSUMPTION_ROWS.values()):
        msg = "The workbook assumption rows have changed"
        raise ValueError(msg)
    fields = [field for field in lineage.fields if field.rationale]
    by_column = {field.column: field for field in fields}
    if len(by_column) != len(fields) or set(by_column) != set(ASSUMPTION_ROWS):
        msg = "The reviewed assumption fields are incomplete or duplicated"
        raise ValueError(msg)
    links: dict[str, WorkbookAssumptionLink] = {}
    for column, number in ASSUMPTION_ROWS.items():
        field = by_column[column]
        expected = (
            ("Assumptions", f"A{number}", "literal"),
            ("Assumptions", f"B{number}", "literal"),
        )
        if (
            tuple((cell.sheet, cell.coordinate, cell.state) for cell in field.rationale)
            != expected
        ):
            msg = "The reviewed assumption rationale binding has changed"
            raise ValueError(msg)
        row = by_row[number]
        cells = {cell.coordinate: cell for cell in row.cells}
        if (
            len(cells) != len(row.cells)
            or set(cells) != {f"A{number}", f"B{number}"}
            or len(row.identity_cells) != 1
            or row.identity_cells[0] != cells.get(f"A{number}")
            or any(
                cell.table_id != "WS19-R01"
                or cell.source.row != number
                or cell.source.excel_type != "s"
                or cell.source.cached_type == "e"
                or not isinstance(cell.source.value, str)
                or not cell.source.value.strip()
                for cell in cells.values()
            )
        ):
            msg = "Assumption labels and rationales must be nonblank source text"
            raise ValueError(msg)
        links[column] = WorkbookAssumptionLink(row, field)
    return WorkbookAssumptionReport(
        lineage.workbook_sha256,
        lineage.sha256(),
        MappingProxyType(links),
    )


class LossWorkbookOrigin(BaseModel):
    """A caller's explanation of one workbook input to an assumed loss."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    loss_id: str = Field(pattern=r"\S")
    workbook_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    sheet: str = Field(pattern=r"\S")
    coordinate: str = Field(pattern=r"^[A-Z]{1,3}[1-9][0-9]*$")
    basis: str = Field(pattern=r"\S")


@dataclass(frozen=True)
class LossOriginLink:
    """A loss identity, declared basis and original field disposition."""

    loss_id: str
    basis: str
    cell: CellLink
    field_name: str
    field_role: str
    unit: str | None
    review: FieldReview


@dataclass(frozen=True)
class LossOriginReport:
    """Bind a capacity scenario and its explicitly linked workbook inputs."""

    workbook_sha256: str
    lineage_sha256: str
    scenario_sha256: str
    links: tuple[LossOriginLink, ...]
    unlinked_loss_ids: tuple[str, ...]


def link_capacity_loss_origins(
    lineage: WorkbookInputLineage,
    scenario: CapacityScenarioInputs,
    origins: tuple[LossWorkbookOrigin, ...],
) -> LossOriginReport:
    """Reconcile caller-declared links without inferring a unit conversion.

    Only assumed hours may cite cells or appear as unlinked. Matching
    a cell does not validate an assumption, its basis or the resulting hours.
    """
    scenario = CapacityScenarioInputs.model_validate_json(scenario.model_dump_json())
    loss_ids = tuple(loss.loss_id for loss in scenario.losses)
    if len(set(loss_ids)) != len(loss_ids):
        msg = "Duplicate capacity loss identity"
        raise ValueError(msg)
    assumed_ids = tuple(
        loss.loss_id for loss in scenario.losses if isinstance(loss, CapacityLoss)
    )
    cells = lineage.cells_by_address()
    seen: set[tuple[str, str, str]] = set()
    links: list[LossOriginLink] = []
    for raw in origins:
        origin = LossWorkbookOrigin.model_validate(raw.model_dump())
        if origin.loss_id not in loss_ids:
            msg = "Workbook origin names an absent capacity loss"
            raise ValueError(msg)
        if origin.loss_id not in assumed_ids:
            msg = "Observed losses cannot be attributed to workbook assumptions"
            raise ValueError(msg)
        if origin.workbook_sha256 != lineage.workbook_sha256:
            msg = "Assumption origin does not match the workbook fingerprint"
            raise ValueError(msg)
        key = (origin.loss_id, origin.sheet, origin.coordinate)
        if key in seen:
            msg = "Duplicate workbook origin for capacity loss"
            raise ValueError(msg)
        seen.add(key)
        match = cells.get((origin.sheet, origin.coordinate))
        if match is None:
            msg = "Assumption origin is absent from the workbook input crosswalk"
            raise ValueError(msg)
        field, cell = match
        links.append(
            LossOriginLink(
                origin.loss_id,
                origin.basis,
                cell,
                field.name,
                field.role,
                field.unit,
                field.review,
            ),
        )
    encoded = json.dumps(
        json.loads(scenario.model_dump_json()),
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    linked = {link.loss_id for link in links}
    return LossOriginReport(
        lineage.workbook_sha256,
        lineage.sha256(),
        sha256(encoded).hexdigest(),
        tuple(links),
        tuple(loss_id for loss_id in assumed_ids if loss_id not in linked),
    )
