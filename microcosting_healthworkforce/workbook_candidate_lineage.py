# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile declared candidate origins with a reviewed workbook crosswalk."""

import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from typing import TYPE_CHECKING, Literal

from microcosting_healthworkforce.condition_candidates import ConditionCandidateSet
from microcosting_healthworkforce.conditions import Condition

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_input_lineage import (
        CellLink,
        FieldReview,
        WorkbookField,
        WorkbookInputLineage,
    )


@dataclass(frozen=True)
class CandidateOriginLink:
    """A declared candidate origin and its historical field disposition."""

    condition_id: str
    kind: Literal["condition", "gap"]
    origin_applicability: Literal["verified", "unresolved", "conflicting"]
    origin_evidence: str
    cell: CellLink
    field_name: str
    field_role: str
    unit: str | None
    review: FieldReview
    source_id: str | None
    source_sha256: str | None


@dataclass(frozen=True)
class CandidateOriginReport:
    """A workbook-bound candidate fingerprint and explicit unlinked items."""

    workbook_sha256: str
    lineage_sha256: str
    candidate_id: str
    candidate_sha256: str
    links: tuple[CandidateOriginLink, ...]
    unlinked_ids: tuple[str, ...]


def link_candidate_origins(
    lineage: WorkbookInputLineage,
    candidates: ConditionCandidateSet,
) -> CandidateOriginReport:
    """Link declared origins without accepting their values or applicability.

    Use the crosswalk returned by ``trace_workbook_inputs`` for the retained
    workbook. Candidate origins are caller assertions; matching an address does
    not establish that its value is an entitlement or belongs to an appointment.
    """
    draft = ConditionCandidateSet.model_validate(candidates.model_dump())
    cells: dict[tuple[str, str], tuple[WorkbookField, CellLink]] = {}
    for field in (*lineage.fields, *lineage.variants):
        for cell in field.cells:
            key = (cell.sheet, cell.coordinate)
            if key in cells:
                msg = "Duplicate cell in workbook input crosswalk"
                raise ValueError(msg)
            cells[key] = (field, cell)

    links: list[CandidateOriginLink] = []
    unlinked: list[str] = []
    for item in (*draft.conditions, *draft.gaps):
        origin = item.workbook_origin
        if origin is None:
            unlinked.append(item.condition_id)
            continue
        if origin.workbook_sha256 != lineage.workbook_sha256:
            msg = "Candidate origin does not match the workbook fingerprint"
            raise ValueError(msg)
        match = cells.get((origin.sheet, origin.coordinate))
        if match is None:
            msg = "Candidate origin is absent from the workbook input crosswalk"
            raise ValueError(msg)
        field, cell = match
        is_condition = isinstance(item, Condition)
        links.append(
            CandidateOriginLink(
                item.condition_id,
                "condition" if is_condition else "gap",
                origin.applicability,
                origin.review_evidence,
                cell,
                field.name,
                field.role,
                field.unit,
                field.review,
                item.source_id if is_condition else None,
                item.source_sha256 if is_condition else None,
            ),
        )
    return CandidateOriginReport(
        lineage.workbook_sha256,
        sha256(
            json.dumps(
                asdict(lineage),
                sort_keys=True,
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8"),
        ).hexdigest(),
        draft.candidate_id,
        draft.sha256(),
        tuple(links),
        tuple(unlinked),
    )
