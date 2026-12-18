# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Import synthetic wage columns while retaining their source and review state."""

import json
from hashlib import sha256
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.wage_csv import import_wages, main
from tests.checks import assert_that
from tests.test_source_registry import source

WEEKLY_MINUTES = 2280
CSV = (
    b"candidate_id,classification,citation,trigger_on,date_basis,year,fortnight,hour\n"
    b"salary-1,Synthetic grade,Synthetic table row 1,2026-01-01,calendar,"
    b"2700,100.0100,\n"
    b"casual-1,Synthetic casual grade,Synthetic table row 2,2026-01-01,calendar,"
    b",,20.0050\n"
)


def test_import_preserves_exact_columns_and_never_accepts_a_candidate(
    tmp_path: Path,
) -> None:
    """The CLI validates held bytes, preserves decimal strings and writes once."""
    original = b"fictional wage instrument"
    held = tmp_path / "source.bin"
    held.write_bytes(original)
    registry = SourceRegistry(records=(source(sha256=sha256(original).hexdigest()),))
    sources = tmp_path / "sources.json"
    sources.write_text(registry.model_dump_json())
    csv_path = tmp_path / "wages.csv"
    csv_path.write_bytes(CSV)
    output = tmp_path / "candidates.json"
    args = [
        "--input",
        str(csv_path),
        "--sources",
        str(sources),
        "--source-id",
        "synthetic-award-1",
        "--source-file",
        str(held),
        "--output",
        str(output),
    ]
    main(args)
    original_output = output.read_bytes()
    batch = PublishedWageCandidates.model_validate_json(original_output)
    batch.check_sources(registry)
    assert_that(batch.status == "candidate")
    assert_that(
        tuple(row.candidate_id for row in batch.records) == ("salary-1", "casual-1"),
    )
    assert_that(
        batch.records[0].amounts_aud == {"year": "2700", "fortnight": "100.0100"},
    )
    assert_that(batch.records[1].amounts_aud == {"hour": "20.0050"})
    assert_that(batch.records[0].source_sha256 == sha256(original).hexdigest())
    with pytest.raises(FileExistsError):
        main(args)
    assert_that(output.read_bytes() == original_output)
    held.write_bytes(b"different source")
    with pytest.raises(ValueError, match="held edition"):
        main([*args[:-1], str(tmp_path / "rejected.json")])
    assert_that(not (tmp_path / "rejected.json").exists())


def test_import_rejects_ambiguous_or_unqualified_rows(tmp_path: Path) -> None:
    """Duplicated identities, malformed fields and source mismatches fail closed."""
    held = tmp_path / "source.bin"
    held.write_bytes(b"fictional wage instrument")
    registry = SourceRegistry(
        records=(source(sha256=sha256(held.read_bytes()).hexdigest()),),
    )
    for invalid, expected in (
        (
            CSV + CSV.splitlines(keepends=True)[1].replace(b"salary-1", b"SALARY-1"),
            "identities",
        ),
        (CSV.replace(b"100.0100", b"1e2"), "pattern"),
        (CSV.replace(b"date_basis", b"unknown_field"), "headers"),
        (CSV.replace(b",calendar,2700,", b",calendar,2700,extra,", 1), "columns"),
    ):
        with pytest.raises(ValueError, match=expected):
            import_wages(invalid, registry, "synthetic-award-1", held)
    with pytest.raises(ValueError, match="source"):
        import_wages(CSV, registry, "unknown", held)
    secondary = SourceRegistry(
        records=(
            source(
                sha256=sha256(held.read_bytes()).hexdigest(),
                authority="secondary",
                applicability="unresolved",
            ),
        ),
    )
    with pytest.raises(ValueError, match="primary source"):
        import_wages(CSV, secondary, "synthetic-award-1", held)


def test_import_keeps_first_pay_period_distinct(tmp_path: Path) -> None:
    """Import source wording without silently turning it into a full period."""
    held = tmp_path / "source.bin"
    held.write_bytes(b"fictional wage instrument")
    registry = SourceRegistry(
        records=(source(sha256=sha256(held.read_bytes()).hexdigest()),),
    )
    raw = CSV.replace(b",calendar,2700,", b",first_pay_period,2700,", 1)
    batch = import_wages(raw, registry, "synthetic-award-1", held)
    assert_that(batch.records[0].date_basis == "first_pay_period")
    assert_that(batch.records[1].date_basis == "calendar")
    assert_that(
        PublishedWageCandidates.model_validate_json(batch.model_dump_json()) == batch,
    )


def test_import_hours_binds_one_review_to_exact_inputs(tmp_path: Path) -> None:
    """Import explicit links without changing printed rates or inferring hours."""
    held = tmp_path / "source.bin"
    held.write_bytes(b"fictional wage instrument")
    digest = sha256(held.read_bytes()).hexdigest()
    registry = SourceRegistry(records=(source(sha256=digest),))
    sources = tmp_path / "sources.json"
    sources.write_text(registry.model_dump_json())
    wages = tmp_path / "wages.csv"
    wages.write_bytes(CSV)
    hours = tmp_path / "hours.json"
    hours.write_bytes(_hours_review(digest))
    output = tmp_path / "candidates.json"
    args = [
        "--input",
        str(wages),
        "--sources",
        str(sources),
        "--source-id",
        "synthetic-award-1",
        "--source-file",
        str(held),
        "--ordinary-hours",
        str(hours),
        "--output",
        str(output),
    ]
    wages.write_bytes(CSV.replace(b"2700", b"2800"))
    with pytest.raises(ValueError, match="CSV"):
        main(args)
    assert_that(not output.exists())
    wages.write_bytes(CSV)
    main(args)
    batch = PublishedWageCandidates.model_validate_json(output.read_bytes())
    baseline = import_wages(CSV, registry, "synthetic-award-1", held)
    assert_that(not baseline.ordinary_hours)
    assert_that(batch.records == baseline.records)
    assert_that(batch.status == "candidate")
    (term,) = batch.ordinary_hours
    assert_that(term.wage_candidate_ids == ("salary-1",))
    assert_that(term.minutes_per_week == WEEKLY_MINUTES)
    assert_that(str(term.fortnightly_share) == "12/313")
    with pytest.raises(FileExistsError):
        main(args)


def _hours_review(digest: str, **changes: object) -> bytes:
    term = {
        "source_id": "synthetic-award-1",
        "wage_candidate_ids": ["salary-1"],
        "citation": "Synthetic hours and conversion clause",
        "scope": "Fictional ordinary hours",
        "basis": "full_time_ordinary",
        "minutes_per_week": WEEKLY_MINUTES,
        "fortnightly_share": "12/313",
        **changes,
    }
    return json.dumps(
        {
            "source_sha256": digest,
            "csv_sha256": sha256(CSV).hexdigest(),
            "ordinary_hours": [term],
        },
    ).encode()


def test_import_hours_rejects_mismatched_or_inexact_reviews(tmp_path: Path) -> None:
    """A shared condition is neither an approval nor a default for all rows."""
    held = tmp_path / "source.bin"
    held.write_bytes(b"fictional wage instrument")
    digest = sha256(held.read_bytes()).hexdigest()
    registry = SourceRegistry(records=(source(sha256=digest),))
    review = json.loads(_hours_review(digest))
    for invalid, expected in (
        (_hours_review("0" * 64), "source"),
        (_hours_review(digest, source_id="other"), "own source"),
        (_hours_review(digest, wage_candidate_ids=["missing"]), "distinct"),
        (_hours_review(digest, wage_candidate_ids=["casual-1"]), "annual salaries"),
        (_hours_review(digest, fortnightly_share=0.1), "string"),
        (_hours_review(digest, minutes_per_week=0), "greater than"),
        (json.dumps(review | {"status": "accepted"}).encode(), "extra"),
        (json.dumps(review | {"ordinary_hours": []}).encode(), "at least"),
        (
            json.dumps(
                review | {"ordinary_hours": review["ordinary_hours"] * 2},
            ).encode(),
            "distinct",
        ),
    ):
        with pytest.raises(ValueError, match=expected):
            import_wages(
                CSV,
                registry,
                "synthetic-award-1",
                held,
                ordinary_hours=invalid,
            )
