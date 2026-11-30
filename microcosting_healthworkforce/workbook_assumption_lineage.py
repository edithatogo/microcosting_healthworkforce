# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Link explicit capacity-loss assumptions to historical workbook inputs."""

import json
from dataclasses import dataclass
from hashlib import sha256
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from microcosting_healthworkforce.capacity_costing import CapacityScenarioInputs

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_input_lineage import (
        CellLink,
        FieldReview,
        WorkbookInputLineage,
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

    A loss may cite multiple cells. A missing link stays visible, and matching
    a cell does not validate an assumption, its basis or the resulting hours.
    """
    scenario = CapacityScenarioInputs.model_validate_json(scenario.model_dump_json())
    loss_ids = tuple(loss.loss_id for loss in scenario.losses)
    if len(set(loss_ids)) != len(loss_ids):
        msg = "Duplicate capacity loss identity"
        raise ValueError(msg)
    cells = lineage.cells_by_address()
    seen: set[tuple[str, str, str]] = set()
    links: list[LossOriginLink] = []
    for raw in origins:
        origin = LossWorkbookOrigin.model_validate(raw.model_dump())
        if origin.loss_id not in loss_ids:
            msg = "Workbook origin names an absent capacity loss"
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
        tuple(loss_id for loss_id in loss_ids if loss_id not in linked),
    )
