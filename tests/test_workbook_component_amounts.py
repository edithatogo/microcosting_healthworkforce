# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise the three fictional archived component proxy patterns."""

import csv
import json
from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
from io import StringIO
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.workbook_component_mapping import ComponentRecords
from microcosting_healthworkforce.workbook_component_shares import (
    compare_component_amounts,
    main,
)
from tests.checks import assert_that
from tests.test_workbook_component_shares import cell, records


def base_case() -> bytes:
    """Supply fictional inputs for all three proxy families."""
    row = {
        "Jurisdiction": "NSW",
        "Personnel type": "Role",
        "Calculated_Cost_Mid_Y0": "200",
        "Base Salary_LL": "80",
        "Base Salary_Mid-point": "100",
        "Base Salary_UL": "120",
        "Grade(s)_Superannuation Rate (%)": "0.1",
        "Grade(s)_Average Penalties %": "0.05",
        "Grade(s)_Public Holiday Penalty %": "0.02",
        "Grade(s)_Private Practice Loading %": "0.03",
        "Grade(s)_Attraction and Retention Allowance %": "0.04",
        "Grade(s)_Sick Leave %": "0.06",
        "Grade(s)_Professional Development Allowance ($)": "50",
        "Grade(s)_Annual Leave Entitlement (Weeks)": "4",
        "Grade(s)_Annual Leave Loading (%)": "0.125",
    }
    with StringIO(newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
        return output.getvalue().encode()


def amount_records() -> ComponentRecords:
    """Build one row spanning rates, direct inputs and annual-leave scaling."""
    original = records()
    key = ("component_dollars", "NSW", "Role")
    row = original.records[key]
    values = (
        ("superannuation", 10.0),
        ("average_penalties", 5.0),
        ("public_holiday_penalty", 2.0),
        ("private_practice_loading", 3.0),
        ("retention_allowance", 4.0),
        ("sick_leave", 6.0),
        ("professional_development", 50.0),
        ("annual_leave", 7.692307692307692),
        ("leave_loading", 12.5),
        ("salary_lower", 80.0),
        ("salary_midpoint", 100.0),
        ("salary_upper", 120.0),
    )
    components = tuple(
        cell(
            f"{chr(ord('C') + index)}3",
            value,
            "component_dollars",
            (name, "AUD/year", "historical_component"),
        )
        for index, (name, value) in enumerate(values)
    )
    return ComponentRecords(
        original.workbook_sha256,
        dict(original.records) | {key: replace(row, components=components)},
    )


def test_amount_proxy_families_and_loading_remain_distinct() -> None:
    """Twelve proxies match; the loading proxy is not the full-model term."""
    data = base_case()
    report = compare_component_amounts(amount_records(), data)
    expected_count = 12
    assert_that(report.passed and len(report.comparisons) == expected_count)
    assert_that(report.base_case_sha256 == sha256(data).hexdigest())
    assert_that(report.statuses == {"exact": 11, "within_tolerance": 1})
    by_name = {item.component: item for item in report.comparisons}
    assert_that(by_name["annual_leave"].amount_cell == "Synthetic!J3")
    assert_that(Fraction(by_name["leave_loading"].expected_amount) == Fraction(25, 2))
    full_loading = Fraction(100) * (1 + Fraction(4, 52)) * Fraction(1, 8)
    assert_that(Fraction(by_name["leave_loading"].expected_amount) != full_loading)
    assert_that(Fraction(by_name["salary_lower"].expected_amount) == Fraction(80))
    assert_that(Fraction(by_name["salary_upper"].expected_amount) == Fraction(120))


def test_amount_mismatch_and_missing_inputs_are_explicit() -> None:
    """A changed cell is reported and a missing rate cannot be inferred."""
    original = amount_records()
    key = ("component_dollars", "NSW", "Role")
    row = original.records[key]
    first = row.components[0]
    changed = replace(first, source=replace(first.source, value=11.0))
    modified = ComponentRecords(
        original.workbook_sha256,
        dict(original.records)
        | {key: replace(row, components=(changed, *row.components[1:]))},
    )
    report = compare_component_amounts(modified, base_case())
    assert_that(
        not report.passed and report.comparisons[0].amount_cell == "Synthetic!C3",
    )
    assert_that(report.comparisons[0].status == "different")
    invalid = base_case().replace(b"Grade(s)_Superannuation Rate (%)", b"unknown")
    with pytest.raises(ValueError, match="present and finite"):
        compare_component_amounts(original, invalid)

    zero_midpoint = base_case().replace(b"NSW,Role,200,", b"NSW,Role,0,")
    assert_that(compare_component_amounts(original, zero_midpoint).passed)
    no_identity = base_case().replace(b"Jurisdiction", b"unknown")
    with pytest.raises(ValueError, match="identity columns"):
        compare_component_amounts(original, no_identity)


def test_cli_amount_mode_retains_request_fingerprint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The opt-in mode writes a separate report without overwriting."""

    def fake_catalog(_path: Path) -> None:
        return None

    def fake_records(_catalog: object) -> ComponentRecords:
        return amount_records()

    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_component_shares.read_workbook_catalog",
        fake_catalog,
    )
    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_component_shares.extract_component_records",
        fake_records,
    )
    base = tmp_path / "base.csv"
    base.write_bytes(base_case())
    output = tmp_path / "amounts.json"
    args = [
        "--workbook",
        "synthetic.xlsx",
        "--base-case",
        str(base),
        "--amounts",
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    result = json.loads(output.read_text())
    assert_that(result["base_case_sha256"] == sha256(base_case()).hexdigest())
    with pytest.raises(FileExistsError):
        main(args)
