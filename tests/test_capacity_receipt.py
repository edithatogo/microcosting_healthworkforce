# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Bind the existing capacity CLI calculation to its exact input evidence."""

import json
from decimal import Decimal
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from microcosting_healthworkforce.capacity_costing import CapacityScenarioResult
from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions_cli import CapacityReceipt, main
from tests.checks import assert_that
from tests.test_roster_costing import release

_REQUEST = (
    b'{"as_of":"2026-06-01","losses":[{"loss_id":"leave","hours":"200"}],'
    b'"cover_hours":"100","cover_hourly_cost":"60","losses_disjoint":true}'
)


def test_capacity_receipt_reuses_result_and_binds_release_and_request(
    tmp_path: Path,
) -> None:
    """A separate receipt retains exact inputs without altering the existing mode."""
    conditions = release()
    source = tmp_path / "release.json"
    source.write_text(conditions.model_dump_json())
    request = tmp_path / "request.json"
    request.write_bytes(_REQUEST)
    ordinary = tmp_path / "ordinary.json"
    receipt_file = tmp_path / "receipt.json"
    common = ["--release", str(source)]
    ordinary_args = [*common, "--capacity", str(request), "--output", str(ordinary)]
    receipt_args = [
        *common,
        "--capacity-receipt",
        str(request),
        "--output",
        str(receipt_file),
    ]
    assert_that(main(ordinary_args) == 0)
    assert_that(main(receipt_args) == 0)
    result = CapacityScenarioResult.model_validate_json(ordinary.read_bytes())
    receipt = TypeAdapter(CapacityReceipt).validate_json(receipt_file.read_bytes())
    assert_that(receipt.schema_version == 1)
    assert_that(receipt.request_sha256 == sha256(_REQUEST).hexdigest())
    assert_that(receipt.release_sha256 == release_sha256(conditions))
    assert_that(receipt.release == conditions)
    assert_that(receipt.result == result)
    assert_that(receipt.result.total_cost == Decimal(106000))
    citation = conditions.conditions[0].citation
    assert_that(receipt.release.conditions[0].citation == citation)
    with pytest.raises(FileExistsError):
        main(receipt_args)


def test_capacity_receipt_detects_changed_content_with_same_release_id(
    tmp_path: Path,
) -> None:
    """A reused name does not conceal a changed accepted salary or its result."""
    original = release()
    changed = original.model_copy(
        update={
            "conditions": (
                original.conditions[0].model_copy(update={"value": Decimal(120000)}),
                *original.conditions[1:],
            ),
        },
    )
    request = tmp_path / "request.json"
    request.write_bytes(_REQUEST)
    receipts: list[CapacityReceipt] = []
    for index, selected in enumerate((original, changed)):
        source = tmp_path / f"release-{index}.json"
        source.write_text(selected.model_dump_json())
        output = tmp_path / f"receipt-{index}.json"
        assert_that(
            main(
                [
                    "--release",
                    str(source),
                    "--capacity-receipt",
                    str(request),
                    "--output",
                    str(output),
                ],
            )
            == 0,
        )
        receipts.append(TypeAdapter(CapacityReceipt).validate_json(output.read_bytes()))
    first, second = receipts
    assert_that(first.release.release_id == second.release.release_id)
    assert_that(first.release_sha256 != second.release_sha256)
    assert_that(first.result.total_cost != second.result.total_cost)


def test_capacity_receipt_includes_resolved_workbook_origin_and_rejects_modes(
    tmp_path: Path,
) -> None:
    """Hash the resolved release and reject invalid combinations before writing."""
    source = tmp_path / "release.json"
    source.write_text(release().model_dump_json())
    request = tmp_path / "request.json"
    request.write_bytes(_REQUEST)
    origin = tmp_path / "origins.json"
    origin.write_text(
        json.dumps(
            {
                "salary": {
                    "workbook_sha256": "b" * 64,
                    "sheet": "Synthetic worksheet",
                    "coordinate": "V16",
                    "applicability": "verified",
                    "review_evidence": "Synthetic workbook review",
                },
            },
        ),
    )
    output = tmp_path / "receipt.json"
    args = [
        "--release",
        str(source),
        "--capacity-receipt",
        str(request),
        "--workbook-origins",
        str(origin),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    receipt = TypeAdapter(CapacityReceipt).validate_json(output.read_bytes())
    assert_that(receipt.release.conditions[0].workbook_origin is not None)
    assert_that(receipt.release_sha256 == release_sha256(receipt.release))
    assert_that(receipt.release_sha256 != release_sha256(release()))
    invalid = tmp_path / "invalid.json"
    invalid_args = [
        "--release",
        str(source),
        "--capacity-receipt",
        str(request),
        "--capacity",
        str(request),
        "--output",
        str(invalid),
    ]
    with pytest.raises(SystemExit):
        main(invalid_args)
    assert_that(not invalid.exists())

    timezone_args = [
        "--release",
        str(source),
        "--capacity-receipt",
        str(request),
        "--timezone",
        "UTC",
        "--output",
        str(invalid),
    ]
    with pytest.raises(SystemExit):
        main(timezone_args)
    assert_that(not invalid.exists())

    request.write_bytes(_REQUEST.replace(b'"cover_hours":"100"', b'"cover_hours":"-1"'))
    invalid_request_args = [
        "--release",
        str(source),
        "--capacity-receipt",
        str(request),
        "--output",
        str(invalid),
    ]
    with pytest.raises(ValidationError, match="cover_hours"):
        main(invalid_request_args)
    assert_that(not invalid.exists())
