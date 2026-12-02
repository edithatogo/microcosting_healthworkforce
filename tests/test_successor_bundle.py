# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""The successor candidate preserves its bound data and is published once."""

import json
from datetime import date
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce.condition_candidates import (
    PublishedWageCandidate,
    PublishedWageCandidates,
)
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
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


def test_successor_bundle_binds_selected_calendar_and_pay_period_wages(
    tmp_path: Path,
) -> None:
    """A reviewed mixed input retains its units, date bases and exact bytes."""
    root = Path(__file__).resolve().parents[1]
    extracted = tmp_path / "archive"
    handoff = load_coverage_handoff(root)
    default_path = "conductor/reviews/workforce-national-award-source-rates.json"
    for name in (
        *handoff.input_sha256,
        default_path,
        "data/formulas.json",
        "data/dsa_scenarios.json",
        "data/psa_scenarios.json",
    ):
        destination = extracted / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((root / name).read_bytes())
    national = PublishedWageCandidates.model_validate_json(
        (extracted / default_path).read_bytes(),
    )
    source = next(
        item
        for item in handoff.portfolio.sources.records
        if item.source_id == "qld-general-employees-award-20220901"
    )
    source_hash = source.sha256
    if source_hash is None:
        pytest.fail("The selected table must have a retained source hash.")
    comparison = PublishedWageCandidate(
        candidate_id="test-calendar-fortnight",
        classification="Synthetic reference",
        source_id=source.source_id,
        source_sha256=source_hash,
        citation="Synthetic comparison for preserving distinct published units",
        trigger_on=date(2022, 9, 1),
        date_basis="calendar",
        amounts_aud={"fortnight": "1250.07", "year": "30000.00"},
    )
    mixed = national.model_copy(update={"records": (*national.records, comparison)})
    selected = "mixed-source-wages.json"
    raw = mixed.model_dump_json(indent=2).encode("utf-8")
    (extracted / selected).write_bytes(raw)
    output = tmp_path / "mixed-candidate.json"
    main(
        [
            "--root",
            str(extracted),
            "--workbook",
            str(root / "data" / "Labour Model - v3, 20240328.xlsx"),
            "--wage-candidates",
            selected,
            "--output",
            str(output),
        ],
    )
    bundle = _OBJECT.validate_json(output.read_bytes())
    published = _OBJECT.validate_python(
        _OBJECT.validate_python(bundle["data"])["published_wages"],
    )
    assert_that(
        published
        == {**mixed.model_dump(mode="json"), "input_sha256": sha256(raw).hexdigest()},
    )
    assert_that(bundle["status"] == published["status"] == "candidate")
    changes = TypeAdapter(list[str]).validate_python(bundle["change_log"])
    assert_that(
        changes[1:3]
        == [
            "Bind published wage candidates and their pay-period triggers.",
            "Bind published wage candidates and their stated calendar dates.",
        ],
    )


def test_successor_bundle_rejects_unavailable_explicit_input(tmp_path: Path) -> None:
    """An invalid explicit wage file cannot silently select the default."""
    root = tmp_path / "root"
    root.mkdir()
    path = tmp_path / "outside.json"
    path.write_text("{}", encoding="utf-8")
    output = tmp_path / "candidate.json"
    args = [
        "--root",
        str(root),
        "--workbook",
        str(tmp_path / "unused-workbook.xlsx"),
        "--output",
        str(output),
        "--wage-candidates",
    ]
    with pytest.raises(ValueError, match="within the source root"):
        main([*args, str(path)])
    with pytest.raises(FileNotFoundError, match=r"missing\.json"):
        main([*args, "missing.json"])
    assert_that(not output.exists())
