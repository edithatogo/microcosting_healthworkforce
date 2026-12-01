# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare synthetic archived component cells with explicit model output."""

import json
from dataclasses import replace
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.workbook_catalog import CellRecord
from microcosting_healthworkforce.workbook_component_mapping import (
    ComponentRecord,
    ComponentRecords,
)
from microcosting_healthworkforce.workbook_component_shares import (
    compare_component_shares,
    main,
)
from microcosting_healthworkforce.workbook_tables import TableCell, TableDefinition
from tests.checks import assert_that

_BASE = b"Jurisdiction,Personnel type,Calculated_Cost_Mid_Y0\nNSW,Role,100\n"


def cell(
    coordinate: str,
    value: str | float,
    table: str,
    meaning: tuple[str, str | None, str],
) -> TableCell:
    """Build one synthetic source cell without accessing a real workbook."""
    source = CellRecord(
        coordinate=coordinate,
        row=3 if table == "component_dollars" else 35,
        column=ord(coordinate[0]) - ord("A") + 1,
        value=value,
        cached=value,
        excel_type="s" if isinstance(value, str) else "n",
        cached_type="s" if isinstance(value, str) else "n",
        number_format="General",
        hyperlink=None,
    )
    return TableCell(source, table, *meaning)


def records() -> ComponentRecords:
    """Return one fictional matched amount/share row with two components."""

    def row(table: str, values: tuple[float, float]) -> ComponentRecord:
        number = 3 if table == "component_dollars" else 35
        is_amount = table == "component_dollars"
        unit = "AUD/year" if is_amount else "fraction"
        role = "historical_component" if is_amount else "historical_share"
        identity = (
            cell(f"A{number}", "NSW", table, ("jurisdiction", None, "identity")),
            cell(f"B{number}", "Role", table, ("personnel", None, "identity")),
        )
        components = (
            cell(f"C{number}", values[0], table, ("salary", unit, role)),
            cell(f"D{number}", values[1], table, ("allowance", unit, role)),
        )
        return ComponentRecord(
            TableDefinition(
                table,
                "Synthetic",
                f"A{number}:D{number}",
                "archive",
                "test",
            ),
            identity,
            components,
        )

    return ComponentRecords(
        "a" * 64,
        {
            ("component_dollars", "NSW", "Role"): row(
                "component_dollars",
                (10.0, 20.0),
            ),
            ("component_shares", "NSW", "Role"): row(
                "component_shares",
                (0.1, 0.2000000001),
            ),
        },
    )


def test_share_audit_binds_inputs_and_preserves_cell_addresses() -> None:
    """Exact and small floating differences remain separately visible."""
    report = compare_component_shares(records(), _BASE)
    assert_that(report.workbook_sha256 == "a" * 64)
    assert_that(report.base_case_sha256 == sha256(_BASE).hexdigest())
    assert_that(report.statuses == {"exact": 1, "within_tolerance": 1})
    assert_that(report.passed)
    first, second = report.comparisons
    assert_that(
        first.amount_cell == "Synthetic!C3" and first.share_cell == "Synthetic!C35",
    )
    assert_that(Fraction(first.expected_share) == Fraction(1, 10))
    assert_that(second.component == "allowance")


def test_mismatched_share_is_reported_at_its_original_address() -> None:
    """A discrepancy fails the audit rather than changing the archived cell."""
    original = records()
    key = ("component_shares", "NSW", "Role")
    row = original.records[key]
    first = row.components[0]
    changed = replace(first, source=replace(first.source, value=0.11))
    modified = ComponentRecords(
        original.workbook_sha256,
        dict(original.records)
        | {key: replace(row, components=(changed, row.components[1]))},
    )
    report = compare_component_shares(modified, _BASE)
    assert_that(not report.passed)
    assert_that(report.comparisons[0].status == "different")
    assert_that(report.comparisons[0].share_cell == "Synthetic!C35")


def test_missing_duplicate_zero_and_excel_error_fail_closed() -> None:
    """Invalid inputs cannot silently become zero, an inferred identity or a price."""
    with pytest.raises(ValueError, match="duplicate identity"):
        compare_component_shares(records(), _BASE + b"NSW,Role,100\n")
    with pytest.raises(ValueError, match="positive"):
        compare_component_shares(records(), _BASE.replace(b",100", b",0"))
    with pytest.raises(ValueError, match="finite"):
        compare_component_shares(records(), _BASE.replace(b",100", b",NaN"))
    with pytest.raises(ValueError, match="identities"):
        compare_component_shares(records(), _BASE.replace(b"NSW,Role", b"VIC,Role"))
    original = records()
    key = ("component_shares", "NSW", "Role")
    row = original.records[key]
    first = row.components[0]
    error = replace(
        first,
        source=replace(first.source, value="#DIV/0!", excel_type="e"),
    )
    modified = ComponentRecords(
        original.workbook_sha256,
        dict(original.records)
        | {key: replace(row, components=(error, row.components[1]))},
    )
    with pytest.raises(ValueError, match="C35"):
        compare_component_shares(modified, _BASE)

    empty = ComponentRecords(
        original.workbook_sha256,
        dict(original.records) | {key: replace(row, components=())},
    )
    with pytest.raises(ValueError, match="paired"):
        compare_component_shares(empty, _BASE)


def test_cli_writes_new_output_and_refuses_overwrite(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI output retains the fingerprint-bound report and is never overwritten."""

    def fake_catalog(_path: Path) -> None:
        return None

    def fake_records(_catalog: object) -> ComponentRecords:
        return records()

    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_component_shares.read_workbook_catalog",
        fake_catalog,
    )
    monkeypatch.setattr(
        "microcosting_healthworkforce.workbook_component_shares.extract_component_records",
        fake_records,
    )
    base = tmp_path / "base.csv"
    base.write_bytes(_BASE)
    output = tmp_path / "audit.json"
    args = [
        "--workbook",
        "synthetic.xlsx",
        "--base-case",
        str(base),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    result = json.loads(output.read_text())
    assert_that(result["base_case_sha256"] == sha256(_BASE).hexdigest())
    with pytest.raises(FileExistsError):
        main(args)
