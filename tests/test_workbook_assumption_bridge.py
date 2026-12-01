# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile original assumption notes with reviewed successor fields."""

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest

from microcosting_healthworkforce.workbook_assumption_lineage import (
    WorkbookAssumptionLink,
    link_workbook_assumptions,
)
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_input_lineage import trace_workbook_inputs
from microcosting_healthworkforce.workbook_row_crosswalk import build_row_crosswalk
from tests.checks import assert_that

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_input_lineage import WorkbookInputLineage
    from microcosting_healthworkforce.workbook_row_crosswalk import WorkbookRowCrosswalk


@pytest.fixture(scope="module")
def reviewed_inputs() -> tuple[WorkbookRowCrosswalk, WorkbookInputLineage]:
    """Read the pinned workbook and original configuration from the checkout."""
    data = Path("data")
    catalog = read_workbook_catalog(data / "Labour Model - v3, 20240328.xlsx")
    return build_row_crosswalk(catalog), trace_workbook_inputs(catalog, data)


def test_all_assumption_notes_link_to_reviewed_fields(
    reviewed_inputs: tuple[WorkbookRowCrosswalk, WorkbookInputLineage],
) -> None:
    """Retain the original note cells and the independent successor disposition."""
    crosswalk, lineage = reviewed_inputs
    report = link_workbook_assumptions(crosswalk, lineage)
    expected = {
        "N": (2, "scenario_only"),
        "Q": (3, "scenario_only"),
        "U": (4, "scenario_only"),
        "S": (5, "source_required"),
        "R": (6, "source_required"),
    }
    assert_that(report.workbook_sha256 == lineage.workbook_sha256)
    assert_that(report.lineage_sha256 == lineage.sha256())
    assert_that(set(report.links) == set(expected))
    for column, (row_number, disposition) in expected.items():
        link = report.links[column]
        assert_that(link.field.review.disposition == disposition)
        assert_that(link.row.identity_cells[0].coordinate == f"A{row_number}")
        assert_that(
            tuple(cell.coordinate for cell in link.row.cells)
            == (f"A{row_number}", f"B{row_number}"),
        )
        states = tuple(note.state for note in link.field.rationale)
        assert_that(states == ("literal", "literal"))
    with pytest.raises(TypeError):
        cast("dict[str, WorkbookAssumptionLink]", report.links)["forged"] = (
            report.links["N"]
        )


def test_stale_or_changed_rationale_bindings_fail(
    reviewed_inputs: tuple[WorkbookRowCrosswalk, WorkbookInputLineage],
) -> None:
    """Do not silently connect a different workbook or a different field's note."""
    crosswalk, lineage = reviewed_inputs
    with pytest.raises(ValueError, match="workbook"):
        link_workbook_assumptions(crosswalk, replace(lineage, workbook_sha256="0" * 64))
    n = next(field for field in lineage.fields if field.column == "N")
    q = next(field for field in lineage.fields if field.column == "Q")
    changed = tuple(
        replace(field, rationale=q.rationale) if field.column == "N" else field
        for field in lineage.fields
    )
    with pytest.raises(ValueError, match="rationale"):
        link_workbook_assumptions(crosswalk, replace(lineage, fields=changed))
    omitted = tuple(field for field in lineage.fields if field != n)
    with pytest.raises(ValueError, match="fields"):
        link_workbook_assumptions(crosswalk, replace(lineage, fields=omitted))
    indexed = dict(crosswalk.indexed)
    rows = dict(indexed["WS19-R01"])
    row = next(iter(rows.values()))
    rows[("duplicate synthetic identity",)] = row
    indexed["WS19-R01"] = rows
    with pytest.raises(ValueError, match="rows"):
        link_workbook_assumptions(
            crosswalk=replace(crosswalk, indexed=indexed),
            lineage=lineage,
        )
    rows = dict(crosswalk.indexed["WS19-R01"])
    first, second = tuple(rows)[:2]
    rows[first] = replace(rows[first], identity_cells=rows[second].identity_cells)
    indexed["WS19-R01"] = rows
    with pytest.raises(ValueError, match="source text"):
        link_workbook_assumptions(replace(crosswalk, indexed=indexed), lineage)
