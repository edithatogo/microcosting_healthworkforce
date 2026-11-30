# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""The historical input crosswalk preserves units and explicit evidence gaps."""

import shutil
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_input_lineage import trace_workbook_inputs
from tests.checks import assert_that

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog

_SOURCE = Path("data")


@pytest.fixture(scope="module")
def historical_catalog() -> WorkbookCatalog:
    """Read the workbook edition already bound to the shipped profile."""
    return read_workbook_catalog(_SOURCE / "Labour Model - v3, 20240328.xlsx")


def test_historical_workbook_and_configuration_links(
    historical_catalog: WorkbookCatalog,
) -> None:
    """Account for every primary binding, assumption and scenario operation."""
    lineage = trace_workbook_inputs(historical_catalog, _SOURCE)
    assert_that(lineage.workbook_sha256 == historical_catalog.sha256)
    expected_primary_fields = 21
    expected_primary_rows = 25
    expected_bindings = 12
    workbook_fields = {field.column: field for field in lineage.fields}
    assert_that(len(workbook_fields) == expected_primary_fields)
    assert_that(
        all(
            len(field.cells) == expected_primary_rows
            for field in workbook_fields.values()
        ),
    )
    assert_that(
        sum(field.review.parameter is not None for field in workbook_fields.values())
        == expected_bindings,
    )
    assert_that(
        {
            (cell.coordinate, cell.state)
            for cell in workbook_fields["D"].cells
            if cell.state == "blank"
        }
        == {("D18", "blank")},
    )
    assert_that(
        {cell.state for cell in workbook_fields["W"].cells} == {"uncached_formula"},
    )
    assert_that(workbook_fields["W"].unit == "AUD/year")
    assert_that(workbook_fields["W"].review.disposition == "historical_only")
    assert_that(workbook_fields["J"].review.successor == "ContributionRule")
    assert_that(workbook_fields["K"].unit == "hours/week")
    assert_that(workbook_fields["Q"].review.disposition == "scenario_only")
    assert_that(
        {
            column: tuple((note.sheet, note.coordinate) for note in field.rationale)
            for column, field in workbook_fields.items()
            if field.rationale
        }
        == {
            column: (("Assumptions", f"A{row}"), ("Assumptions", f"B{row}"))
            for column, row in {"N": 2, "Q": 3, "U": 4, "S": 5, "R": 6}.items()
        },
    )
    fixed_indexation = next(
        field
        for field in lineage.variants
        if field.name == "indexation"
        and field.cells[0].sheet == "Labour - Prices (Fixed header)"
    )
    assert_that(workbook_fields["U"].unit == "fraction/year")
    assert_that(fixed_indexation.unit == "percent/year")
    assert_that(fixed_indexation.review.disposition == "historical_only")
    assert_that(
        {
            (cell.sheet, cell.coordinate)
            for field in lineage.variants
            if field.review.disposition == "unresolved"
            for cell in field.cells
        }
        == {("Labour - Prices (DSA)", "AK39"), ("PSA - Validation", "A2")},
    )

    formula, dsa, psa = lineage.configurations
    expected_formula_links = 18
    expected_dsa_links = 41
    expected_psa_links = 10
    assert_that(len(formula.links) == expected_formula_links)
    assert_that(len(dsa.links) == expected_dsa_links)
    assert_that(len(psa.links) == expected_psa_links)
    scenario_links = {link.pointer: link for link in dsa.links}
    first = scenario_links["/0/variations/0/value"]
    second = scenario_links["/0/variations/1/value"]
    assert_that(
        (first.parameter, second.parameter) == ("super_rate", "productive_time_factor"),
    )
    assert_that(
        {link.unit for link in dsa.links if link.use == "absolute"}
        == {"AUD/year", "weeks/year"},
    )
    distribution_links = {link.pointer: link for link in psa.links}
    assert_that(distribution_links["/1/distribution/max"].unit == "fraction")
    assert_that(distribution_links["/2/distribution/mode"].unit == "AUD/year")


def test_replaced_parameter_binding_is_rejected(
    historical_catalog: WorkbookCatalog,
    tmp_path: Path,
) -> None:
    """The input name and the reviewed source column must agree."""
    formulas = (_SOURCE / "formulas.json").read_bytes()
    (tmp_path / "formulas.json").write_bytes(
        formulas.replace(
            b"Grade(s)_Hours per week",
            b"Grade(s)_Superannuation Rate (%)",
        ),
    )
    for name in ("dsa_scenarios.json", "psa_scenarios.json"):
        shutil.copyfile(_SOURCE / name, tmp_path / name)

    with pytest.raises(ValueError, match="bindings do not match"):
        trace_workbook_inputs(historical_catalog, tmp_path)
