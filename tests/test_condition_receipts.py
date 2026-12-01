# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify snapshot and activity receipts against the existing calculations."""

import json
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.conditions_cli import (
    ActivityReceipt,
    SnapshotReceipt,
    main,
)
from tests.checks import assert_that
from tests.test_roster_costing import release

_SNAPSHOT = b'{"as_of":"2026-06-01","hours":"2"}'
_ACTIVITY = (
    b'{"activity_id":"synthetic","resource_id":"fictional",'
    b'"starts_at":"2026-06-01T09:00:00Z","ends_at":"2026-06-01T11:00:00Z",'
    b'"resources":"1"}'
)


@pytest.mark.parametrize(
    ("mode", "contents"),
    [("snapshot", _SNAPSHOT), ("activity", _ACTIVITY)],
)
def test_receipt_binds_inputs_and_reuses_existing_result(
    tmp_path: Path,
    mode: str,
    contents: bytes,
) -> None:
    """Both receipts retain the exact input bytes, resolved source and result."""
    source = tmp_path / "release.json"
    source.write_text(release().model_dump_json())
    request = tmp_path / "request.json"
    request.write_bytes(contents)
    original, receipt_path = tmp_path / "original.json", tmp_path / "receipt.json"
    timezone = ["--timezone", "Australia/Brisbane"] if mode == "activity" else []
    common = ["--release", str(source), *timezone]
    assert_that(
        main([*common, f"--{mode}", str(request), "--output", str(original)]) == 0,
    )
    args = [*common, f"--{mode}-receipt", str(request), "--output", str(receipt_path)]
    assert_that(main(args) == 0)
    value = json.loads(receipt_path.read_bytes())
    assert_that(value["schema_version"] == 1)
    assert_that(value["request_sha256"] == sha256(contents).hexdigest())
    assert_that(value["release_sha256"] == release_sha256(release()))
    assert_that(
        value["release"]["conditions"][0]["citation"]
        == release().conditions[0].citation,
    )
    assert_that(value["result"] == json.loads(original.read_bytes()))
    expected_numerator = 100
    assert_that(value["result"]["exact_total_numerator"] == expected_numerator)
    if mode == "activity":
        parsed_activity = TypeAdapter(ActivityReceipt).validate_json(
            receipt_path.read_bytes(),
        )
        assert_that(parsed_activity.timezone == "Australia/Brisbane")
        assert_that(value["timezone"] == "Australia/Brisbane")
        assert_that(value["request"]["activity_id"] == "synthetic")
    else:
        parsed_snapshot = TypeAdapter(SnapshotReceipt).validate_json(
            receipt_path.read_bytes(),
        )
        assert_that(parsed_snapshot.release == release())
        assert_that(value["request"]["as_of"] == "2026-06-01")
    with pytest.raises(FileExistsError):
        main(args)


def test_receipt_tracks_resolved_origins_and_exact_request_bytes(
    tmp_path: Path,
) -> None:
    """Equivalent JSON bytes and an independently resolved origin have distinct pins."""
    source = tmp_path / "release.json"
    source.write_text(release().model_dump_json())
    request = tmp_path / "request.json"
    request.write_bytes(_SNAPSHOT + b"\n")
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
    assert_that(
        main(
            [
                "--release",
                str(source),
                "--snapshot-receipt",
                str(request),
                "--workbook-origins",
                str(origin),
                "--output",
                str(output),
            ],
        )
        == 0,
    )
    value = json.loads(output.read_bytes())
    resolved = ConditionRelease.model_validate_json(json.dumps(value["release"]))
    assert_that(resolved.conditions[0].workbook_origin is not None)
    assert_that(value["release_sha256"] == release_sha256(resolved))
    assert_that(value["release_sha256"] != release_sha256(release()))
    assert_that(value["request_sha256"] == sha256(_SNAPSHOT + b"\n").hexdigest())
    assert_that(value["request_sha256"] != sha256(_SNAPSHOT).hexdigest())


def test_activity_receipt_requires_timezone_and_exclusive_mode(tmp_path: Path) -> None:
    """Invalid combinations do not create an output file."""
    source, request, output = (
        tmp_path / name for name in ("release.json", "input.json", "out.json")
    )
    source.write_text(release().model_dump_json())
    request.write_bytes(_ACTIVITY)
    args = [
        "--release",
        str(source),
        "--activity-receipt",
        str(request),
        "--output",
        str(output),
    ]
    with pytest.raises(SystemExit):
        main(args)
    assert_that(not output.exists())
    with pytest.raises(SystemExit):
        main([*args, "--timezone", "UTC", "--activity", str(request)])
    assert_that(not output.exists())
