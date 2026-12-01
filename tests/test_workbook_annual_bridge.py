# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile fictional component proxies with the historical annual formula."""

import csv
import json
from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
from io import StringIO
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.workbook_annual_bridge import (
    compare_annual_bridge,
    main,
)
from microcosting_healthworkforce.workbook_component_mapping import ComponentRecords
from tests.checks import assert_that
from tests.test_workbook_component_amounts import amount_records, base_case

_FORMULAS = b"synthetic reviewed formula edition"


def example_base(*, productivity: str = "1", cost: str = "301.1538461538462") -> bytes:
    """Bind one fictional raw cost to the existing archived component fixture."""
    source = StringIO(base_case().decode(), newline="")
    row = next(csv.DictReader(source))
    row["Calculated_Cost_Mid_Y0"] = cost
    row["Grade(s)_Average productive time (%)"] = productivity
    with StringIO(newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
        return output.getvalue().encode()


@pytest.fixture
def reviewed_formula(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use an explicitly synthetic edition in the isolated unit examples."""
    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_annual_bridge.REVIEWED_FORMULAS_SHA256",
        sha256(_FORMULAS).hexdigest(),
    )


@pytest.mark.usefixtures("reviewed_formula")
def test_annual_bridge_explains_the_unarchived_terms() -> None:
    """Salary and leave-loading interaction explain the difference, once each."""
    base = example_base()
    report = compare_annual_bridge(amount_records(), base, _FORMULAS)
    assert_that(report.passed and report.statuses == {"within_tolerance": 1})
    assert_that(report.base_case_sha256 == sha256(base).hexdigest())
    assert_that(report.formulas_sha256 == sha256(_FORMULAS).hexdigest())
    row = report.comparisons[0]
    salary = 100
    component_count = 10
    assert_that(Fraction(row.extra_salary) == salary)
    assert_that(Fraction(row.extra_leave_loading) == Fraction(25, 26))
    assert_that(len(row.component_cells) == component_count)
    assert_that("salary_lower" not in row.component_cells)
    assert_that("salary_upper" not in row.component_cells)
    assert_that(row.component_cells["leave_loading"] == "Synthetic!K3")

    # A productive-time adjustment changes the displayed cost, not the raw bridge.
    adjusted = compare_annual_bridge(
        amount_records(),
        example_base(productivity="0.8", cost="376.4423076923077"),
        _FORMULAS,
    )
    assert_that(adjusted.passed)
    assert_that(adjusted.comparisons[0].expected_extra == row.expected_extra)


@pytest.mark.usefixtures("reviewed_formula")
def test_annual_bridge_rejects_unbound_or_invalid_inputs() -> None:
    """Changed editions and missing productivity do not silently use defaults."""
    with pytest.raises(ValueError, match="formula edition"):
        compare_annual_bridge(amount_records(), example_base(), b"changed")
    zero_productivity = example_base(productivity="0")
    with pytest.raises(ValueError, match="productive"):
        compare_annual_bridge(amount_records(), zero_productivity, _FORMULAS)
    productivity_field = b"Grade(s)_Average productive time (%)"
    missing = example_base().replace(productivity_field, b"unknown")
    with pytest.raises(ValueError, match="productive"):
        compare_annual_bridge(amount_records(), missing, _FORMULAS)
    altered_cost = example_base(cost="100")
    report = compare_annual_bridge(amount_records(), altered_cost, _FORMULAS)
    assert_that(not report.passed and report.statuses == {"different": 1})


@pytest.mark.usefixtures("reviewed_formula")
def test_component_mismatches_cannot_cancel_or_disappear() -> None:
    """Equal and opposite source-cell changes do not pass an aggregate check."""
    original = amount_records()
    key = ("component_dollars", "NSW", "Role")
    row = original.records[key]
    first, second = row.components[:2]
    changed = (
        replace(first, source=replace(first.source, value=11.0)),
        replace(second, source=replace(second.source, value=4.0)),
        *row.components[2:],
    )
    modified = ComponentRecords(
        original.workbook_sha256,
        dict(original.records) | {key: replace(row, components=changed)},
    )
    report = compare_annual_bridge(modified, example_base(), _FORMULAS)
    assert_that(not report.passed and report.statuses == {"different": 1})

    incomplete = ComponentRecords(
        original.workbook_sha256,
        dict(original.records) | {key: replace(row, components=row.components[:-1])},
    )
    with pytest.raises(ValueError, match="all reviewed component columns"):
        compare_annual_bridge(incomplete, example_base(), _FORMULAS)


@pytest.mark.usefixtures("reviewed_formula")
def test_annual_bridge_cli_writes_a_new_bound_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Keep the supplied bytes and do not overwrite an earlier private receipt."""

    def fake_catalog(_path: Path) -> None:
        return None

    def fake_records(_catalog: object) -> ComponentRecords:
        return amount_records()

    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_annual_bridge.read_workbook_catalog",
        fake_catalog,
    )
    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_annual_bridge.extract_component_records",
        fake_records,
    )
    base = tmp_path / "base.csv"
    base.write_bytes(example_base())
    formulas = tmp_path / "formulas.json"
    formulas.write_bytes(_FORMULAS)
    output = tmp_path / "annual.json"
    args = [
        "--workbook",
        "synthetic.xlsx",
        "--base-case",
        str(base),
        "--formulas",
        str(formulas),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    result = json.loads(output.read_text())
    assert_that(result["formulas_sha256"] == sha256(_FORMULAS).hexdigest())
    with pytest.raises(FileExistsError):
        main(args)
