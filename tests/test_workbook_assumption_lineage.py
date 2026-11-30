# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep capacity-loss assumptions linked to explicit historical origins."""

import json
from dataclasses import asdict, replace
from decimal import Decimal
from fractions import Fraction
from typing import TYPE_CHECKING

import pytest

from microcosting_healthworkforce.capacity_costing import (
    CapacityLoss,
    CapacityScenarioInputs,
)
from microcosting_healthworkforce.workbook_assumption_lineage import (
    LossWorkbookOrigin,
    link_capacity_loss_origins,
)
from microcosting_healthworkforce.workbook_input_lineage import CellLink, FieldReview
from tests.checks import assert_that
from tests.test_workbook_candidate_lineage import lineage

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_input_lineage import WorkbookInputLineage

_HASH = "b" * 64


def inputs() -> CapacityScenarioInputs:
    """Use a rational loss and one independently assumed loss."""
    return CapacityScenarioInputs(
        losses=(
            CapacityLoss(loss_id="leave", hours=Fraction(20, 3)),
            CapacityLoss(loss_id="training", hours=Decimal(4)),
        ),
        cover_hours=Decimal(0),
        cover_hourly_cost=Decimal(0),
        losses_disjoint=True,
    )


def origin(**changes: str) -> LossWorkbookOrigin:
    """Declare a synthetic conversion without asking the library to infer it."""
    values = {
        "loss_id": "leave",
        "workbook_sha256": _HASH,
        "sheet": "Synthetic inputs",
        "coordinate": "Q4",
        "basis": "Analyst documented the separate weeks-to-hours conversion",
    }
    values.update(changes)
    return LossWorkbookOrigin.model_validate(values)


def scenario_lineage() -> WorkbookInputLineage:
    """Adapt the small workbook crosswalk to one historical assumption."""
    current = lineage()
    field = replace(
        current.fields[0],
        column="Q",
        name="leave_assumption",
        unit="weeks/year",
        review=FieldReview("scenario_only", "CapacityScenarioInputs", "Observed leave"),
        cells=(CellLink("Synthetic inputs", "Q4", "literal"),),
    )
    return replace(current, fields=(field,))


def test_loss_origin_preserves_units_basis_and_unlinked_inputs() -> None:
    """The receipt binds records but neither computes nor approves the loss."""
    scenario = inputs()
    report = link_capacity_loss_origins(scenario_lineage(), scenario, (origin(),))
    assert_that(report.workbook_sha256 == _HASH)
    assert_that(report.unlinked_loss_ids == ("training",))
    link = report.links[0]
    assert_that(link.loss_id == "leave" and link.cell.coordinate == "Q4")
    assert_that(link.unit == "weeks/year" and link.cell.state == "literal")
    assert_that(link.review.disposition == "scenario_only")
    assert_that("weeks-to-hours" in link.basis)
    assert_that(scenario.losses[0].hours == Fraction(20, 3))
    restored = json.loads(json.dumps(asdict(report)))
    assert_that(restored["links"][0]["loss_id"] == "leave")


def test_loss_origin_rejects_stale_or_unknown_identity() -> None:
    """A different workbook, unreviewed address or missing loss is not linked."""
    for invalid, message in (
        (origin(workbook_sha256="c" * 64), "workbook"),
        (origin(coordinate="Z99"), "crosswalk"),
        (origin(loss_id="missing"), "loss"),
    ):
        with pytest.raises(ValueError, match=message):
            link_capacity_loss_origins(scenario_lineage(), inputs(), (invalid,))


def test_duplicate_origins_and_loss_ids_are_rejected() -> None:
    """A single source address cannot silently be recorded twice for one loss."""
    with pytest.raises(ValueError, match="Duplicate"):
        link_capacity_loss_origins(scenario_lineage(), inputs(), (origin(), origin()))
    scenario = inputs()
    duplicated = scenario.model_copy(update={"losses": (scenario.losses[0],) * 2})
    with pytest.raises(ValueError, match="Duplicate"):
        link_capacity_loss_origins(scenario_lineage(), duplicated, ())


def test_loss_may_cite_distinct_inputs_but_requires_a_basis() -> None:
    """A declared conversion can depend on more than one historical cell."""
    current = scenario_lineage()
    with_second = replace(current, fields=(*current.fields, lineage().fields[1]))
    report = link_capacity_loss_origins(
        with_second,
        inputs(),
        (origin(), origin(coordinate="W4")),
    )
    assert_that(tuple(link.cell.coordinate for link in report.links) == ("Q4", "W4"))
    assert_that(report.links[1].cell.state == "uncached_formula")
    with pytest.raises(ValueError, match="pattern"):
        origin(basis="   ")


def test_scenario_fingerprint_changes_with_the_assumed_hours() -> None:
    """Changing an assumption invalidates the scenario fingerprint."""
    before = inputs()
    changed_loss = before.losses[0].model_copy(update={"hours": Fraction(7)})
    after = before.model_copy(update={"losses": (changed_loss, before.losses[1])})
    first = link_capacity_loss_origins(scenario_lineage(), before, (origin(),))
    second = link_capacity_loss_origins(scenario_lineage(), after, (origin(),))
    assert_that(first.scenario_sha256 != second.scenario_sha256)
    assert_that(first.lineage_sha256 == second.lineage_sha256)
