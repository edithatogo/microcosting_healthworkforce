# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""A screening breakdown counts targets, not inferred entitlements."""

import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import pytest

from microcosting_healthworkforce.source_gaps import (
    GapTarget,
    ScopeDecision,
    load_scope_review,
)
from microcosting_healthworkforce.source_scope_report import (
    ScopeCounts,
    main,
    summarize_scope_review,
)
from tests.checks import assert_that
from tests.test_source_gaps import SCOPED_REFERENCES, SCREENED_TARGETS


def _decision(reference: str | None) -> ScopeDecision:
    return ScopeDecision("route", "source", "reason", reference, "scope required")


def test_breakdown_counts_each_target_and_filters_without_inventing_coverage() -> None:
    """A shared reference still belongs to two distinct screening targets."""
    decisions = {
        GapTarget("NSW", "nursing", "public"): _decision("shared reference"),
        GapTarget("VIC", "nursing", "private"): _decision("shared reference"),
        GapTarget("NSW", "medical", "public"): _decision(None),
        GapTarget("VIC", "medical", "public"): _decision(None),
    }
    summary = summarize_scope_review(decisions)
    assert_that(summary.total == ScopeCounts(4, 2, 2, 4))
    assert_that(summary.by_sector["public"] == ScopeCounts(3, 1, 2, 3))

    selected = summarize_scope_review(decisions, jurisdiction="NSW")
    assert_that(selected.total == ScopeCounts(2, 1, 1, 2))
    assert_that(set(selected.by_jurisdiction) == {"NSW"})
    with pytest.raises(ValueError, match="No screening targets"):
        summarize_scope_review(decisions, jurisdiction="unknown")


def test_real_register_reconciles_each_dimension() -> None:
    """All grouped totals reconcile to the existing reviewed denominator."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    summary = summarize_scope_review(decisions)
    unreferenced = SCREENED_TARGETS - SCOPED_REFERENCES
    assert_that(
        summary.total
        == ScopeCounts(
            SCREENED_TARGETS,
            SCOPED_REFERENCES,
            unreferenced,
            SCREENED_TARGETS,
        ),
    )
    for attribute, groups in (
        ("jurisdiction", summary.by_jurisdiction),
        ("profession_family", summary.by_profession_family),
        ("sector", summary.by_sector),
    ):
        expected = Counter(getattr(target, attribute) for target in decisions)
        assert_that({name: group.targets for name, group in groups.items()} == expected)
        expected_references = Counter(
            getattr(target, attribute)
            for target, decision in decisions.items()
            if decision.scoped_reference is not None
        )
        assert_that(
            {name: group.with_reference for name, group in groups.items()}
            == {name: expected_references[name] for name in groups},
        )


def test_case_equivalent_target_identities_are_rejected() -> None:
    """Padded or case-only duplicate targets must not inflate the denominator."""
    decisions = {
        GapTarget("NSW", "nursing", "public"): _decision(None),
        GapTarget("nsw", "NURSING", "public"): _decision(None),
    }
    with pytest.raises(ValueError, match="Duplicate"):
        summarize_scope_review(decisions)
    variants = {
        GapTarget("NSW", "nursing", "public"): _decision(None),
        GapTarget("nsw", "medical", "public"): _decision(None),
    }
    with pytest.raises(ValueError, match="Ambiguous"):
        summarize_scope_review(variants)
    with pytest.raises(ValueError, match="nonblank references"):
        summarize_scope_review({GapTarget("NSW", "medical", "public"): _decision(" ")})


def test_command_records_scope_and_input_fingerprints(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The command writes a new, input-identified report for an exact filter."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    screening = reviews / "workforce-source-gap-screening-20261106.csv"
    review = reviews / "workforce-costing-scope-20261130.csv"
    output = tmp_path / "report.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "source_scope_report",
            "--screening",
            str(screening),
            "--review",
            str(review),
            "--jurisdiction",
            "VIC",
            "--sector",
            "public",
            "--output",
            str(output),
        ],
    )
    main()
    receipt = json.loads(output.read_text(encoding="utf-8"))
    screening_sha = sha256(screening.read_bytes()).hexdigest()
    assert_that(receipt["input_sha256"]["screening"] == screening_sha)
    assert_that(
        receipt["input_sha256"]["review"] == sha256(review.read_bytes()).hexdigest(),
    )
    assert_that(
        receipt["summary"]["filters"] == {"jurisdiction": "VIC", "sector": "public"},
    )
    assert_that(
        receipt["summary"]["total"]
        == {
            "targets": 12,
            "with_reference": 12,
            "without_reference": 0,
            "excluded_default": 12,
        },
    )
    with pytest.raises(FileExistsError):
        main()
