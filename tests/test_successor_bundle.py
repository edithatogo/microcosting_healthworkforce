# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""The successor candidate preserves its bound data and is published once."""

import json
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.successor_bundle import main
from microcosting_healthworkforce.workbook_input_lineage import WorkbookInputLineage
from tests.checks import assert_that

_OBJECT = TypeAdapter(dict[str, JsonValue])


def test_successor_bundle_binds_reviewed_data_and_preserves_existing_file(
    tmp_path: Path,
) -> None:
    """Exercise the full historical crosswalk and the current metadata handoff."""
    root = Path(__file__).resolve().parents[1]
    output = tmp_path / "candidate.json"
    args = [
        "--root",
        str(root),
        "--workbook",
        str(root / "data" / "Labour Model - v3, 20240328.xlsx"),
        "--output",
        str(output),
    ]
    main(args)
    original = output.read_bytes()
    bundle = _OBJECT.validate_json(original)
    data = _OBJECT.validate_python(bundle["data"])
    lineage = TypeAdapter(WorkbookInputLineage).validate_python(data["v1_to_v2"])
    coverage = _OBJECT.validate_python(data["source_coverage"])
    published = _OBJECT.validate_python(data["published_wages"])
    source_bytes = (
        root / "conductor/reviews/workforce-national-award-source-rates.json"
    ).read_bytes()
    assert_that(
        published
        == {
            **PublishedWageCandidates.model_validate_json(source_bytes).model_dump(
                mode="json",
            ),
            "input_sha256": sha256(source_bytes).hexdigest(),
        },
    )
    expected_addresses = 2516
    expected_pointers = 69
    assert_that(bundle["schema_version"] == 1)
    assert_that(bundle["status"] == coverage["status"] == "candidate")
    assert_that(bundle["condition_method_id"] == "annual_salary_components_v1")
    assert_that(bundle["workbook_lineage_sha256"] == lineage.sha256())
    assert_that(len(lineage.cells_by_address()) == expected_addresses)
    assert_that(
        sum(len(item.links) for item in lineage.configurations) == expected_pointers,
    )
    encoded = json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    assert_that(bundle["data_release_sha256"] == sha256(encoded).hexdigest())
    with pytest.raises(FileExistsError):
        main(args)
    assert_that(output.read_bytes() == original)
    assert_that(set(tmp_path.iterdir()) == {output})
