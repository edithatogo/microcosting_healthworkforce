# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Link declared candidate origins without admitting historical values."""

import json
from dataclasses import asdict, replace

import pytest

from microcosting_healthworkforce.condition_candidates import (
    CandidateGap,
    ConditionCandidateSet,
)
from microcosting_healthworkforce.conditions import WorkbookConditionOrigin
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.workbook_candidate_lineage import (
    link_candidate_origins,
)
from microcosting_healthworkforce.workbook_input_lineage import (
    CellLink,
    FieldReview,
    WorkbookField,
    WorkbookInputLineage,
)
from tests.checks import assert_that
from tests.test_condition_candidates import pending
from tests.test_source_registry import source

_HASH = "b" * 64


def origin(coordinate: str, *, digest: str = _HASH) -> WorkbookConditionOrigin:
    """Declare a synthetic, still-unresolved workbook reference."""
    return WorkbookConditionOrigin(
        workbook_sha256=digest,
        sheet="Synthetic inputs",
        coordinate=coordinate,
        applicability="unresolved",
        review_evidence="Synthetic review still needs source evidence",
    )


def lineage() -> WorkbookInputLineage:
    """Provide one salary literal and one uncached formula as distinct fields."""
    return WorkbookInputLineage(
        workbook_sha256=_HASH,
        fields=(
            WorkbookField(
                "V",
                "salary_lower",
                "source_input",
                "AUD/year",
                FieldReview(
                    "source_required",
                    "Condition.salary",
                    "Verified pay point",
                ),
                (CellLink("Synthetic inputs", "V4", "literal"),),
                (),
            ),
            WorkbookField(
                "W",
                "salary_midpoint",
                "historical_formula",
                "AUD/year",
                FieldReview("historical_only", "Legacy midpoint", "Review basis"),
                (CellLink("Synthetic inputs", "W4", "uncached_formula"),),
                (),
            ),
        ),
        variants=(),
        configurations=(),
    )


def candidates() -> ConditionCandidateSet:
    """Create a source-linked salary, unlinked hours and a historical gap."""
    salary = pending("salary", "salary", "100000", "AUD/year").model_copy(
        update={"workbook_origin": origin("V4")},
    )
    return ConditionCandidateSet(
        candidate_id="synthetic-intake",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(salary, pending("hours", "paid_hours", "2000", "hours/year")),
        gaps=(
            CandidateGap(
                condition_id="midpoint",
                component="salary",
                evidence="Synthetic unresolved calculation",
                reason="Historical formula is not an accepted rate",
                workbook_origin=origin("W4"),
            ),
        ),
    )


def test_candidate_and_gap_origins_are_linked_without_acceptance() -> None:
    """Keep source identity, cell state, review disposition and missing origins."""
    draft = candidates()
    report = link_candidate_origins(lineage(), draft)
    assert_that(report.workbook_sha256 == _HASH)
    assert_that(report.candidate_sha256 == draft.sha256())
    assert_that(report.unlinked_ids == ("hours",))
    salary, gap = report.links
    assert_that((salary.condition_id, salary.kind) == ("salary", "condition"))
    assert_that(
        (salary.cell.state, salary.field_name, salary.unit)
        == ("literal", "salary_lower", "AUD/year"),
    )
    assert_that(salary.review.disposition == "source_required")
    assert_that(salary.field_role == "source_input")
    assert_that(salary.origin_applicability == "unresolved")
    assert_that(salary.source_id == "synthetic-award-1")
    assert_that(salary.source_sha256 == "a" * 64)
    assert_that((gap.condition_id, gap.kind) == ("midpoint", "gap"))
    assert_that(gap.cell.state == "uncached_formula")
    assert_that(gap.review.disposition == "historical_only")
    assert_that(gap.source_id is None and gap.source_sha256 is None)
    assert_that(all(item.status == "candidate" for item in draft.conditions))
    restored = json.loads(json.dumps(asdict(report)))
    assert_that(restored["links"][0]["cell"]["coordinate"] == "V4")


def test_origin_must_match_the_workbook_and_reviewed_field() -> None:
    """Reject stale editions and references outside the reviewed crosswalk."""
    draft = candidates()
    for invalid, message in (
        (origin("V4", digest="c" * 64), "workbook"),
        (origin("Z99"), "crosswalk"),
    ):
        salary = draft.conditions[0].model_copy(update={"workbook_origin": invalid})
        changed = draft.model_copy(update={"conditions": (salary, draft.conditions[1])})
        with pytest.raises(ValueError, match=message):
            link_candidate_origins(lineage(), changed)


def test_ambiguous_crosswalk_cells_are_rejected() -> None:
    """A cell cannot silently select between different field interpretations."""
    current = lineage()
    duplicate = replace(current, variants=(current.fields[0],))
    with pytest.raises(ValueError, match="Duplicate"):
        link_candidate_origins(duplicate, candidates())


def test_fingerprint_changes_when_field_review_changes() -> None:
    """A changed interpretation cannot reuse the same crosswalk fingerprint."""
    current = lineage()
    field = current.fields[0]
    revised = replace(
        field,
        review=replace(field.review, evidence_needed="New evidence"),
    )
    changed = replace(current, fields=(revised, *current.fields[1:]))
    first = link_candidate_origins(current, candidates())
    second = link_candidate_origins(changed, candidates())
    assert_that(first.workbook_sha256 == second.workbook_sha256)
    assert_that(first.candidate_sha256 == second.candidate_sha256)
    assert_that(first.lineage_sha256 != second.lineage_sha256)
