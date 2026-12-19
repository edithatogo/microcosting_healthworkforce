# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Select a synthetic Level 1 wage without assigning an appointment."""

from datetime import date
from decimal import Decimal

import pytest

from microcosting_healthworkforce.condition_candidates import (
    PublishedWageCandidate,
    PublishedWageCandidates,
    ReviewedWageStart,
    published_wage_quotes,
)
from microcosting_healthworkforce.health_overtime import (
    HEALTH_AWARD_ID,
    HEALTH_AWARD_SHA256,
)
from microcosting_healthworkforce.health_wages import HealthProfessionalLevelOne
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_source_registry import source

_SOURCES = SourceRegistry(
    records=(
        source(source_id=HEALTH_AWARD_ID, sha256=HEALTH_AWARD_SHA256, kind="synthetic"),
    ),
)
_TRIGGER = date(2026, 10, 1)
_REVIEW = HealthProfessionalLevelOne(
    applicable_aqf=7,
    completed_level_one_years=3,
    classified_on_30_september_2026=False,
    evidence="Fictional Schedule B and experience review",
)


def _row(key: str, label: str) -> PublishedWageCandidate:
    return PublishedWageCandidate(
        candidate_id=f"ma000027-17-1{key}-20261001",
        classification=f"AQF Level {label}",
        source_id=HEALTH_AWARD_ID,
        source_sha256=HEALTH_AWARD_SHA256,
        trigger_on=_TRIGGER,
        date_basis="first_full_pay_period",
        amounts_aud={"hour": "40.00", "week": "1520.00"},
        citation="Synthetic table",
    )


def test_completed_years_select_reviewed_level_one_bands() -> None:
    """Select by completed years and qualification, independent of table order."""
    rows = (
        _row("c-04", "7—7th year+"),
        _row("c-03", "7—4th \u2013 6th year"),
        _row("c-02", "7—2nd \u2013 3rd year"),
        _row("c-01", "7—1st year"),
        _row("a-03", "5—4th \u2013 6th year"),
        _row("e-03", "9—4th \u2013 6th year"),
    )
    batch = PublishedWageCandidates(records=rows)
    for years, index in enumerate((3, 2, 2, 1, 1, 1, 0, 0)):
        review = _REVIEW.model_copy(update={"completed_level_one_years": years})
        assert_that(review.select_wage(batch, _SOURCES) == rows[index])
    for aqf, index in ((5, 4), (9, 5)):
        review = _REVIEW.model_copy(update={"applicable_aqf": aqf})
        assert_that(review.select_wage(batch, _SOURCES) == rows[index])


def test_reviewed_payroll_start_still_required() -> None:
    """Keep a first-full-period review separate from experience and row choice."""
    batch = PublishedWageCandidates(records=(_row("c-03", "7—4th \u2013 6th year"),))
    row = _REVIEW.select_wage(batch, _SOURCES)
    first = date(2026, 10, 5)
    known = date(2026, 12, 4)

    def quote(*reviews: ReviewedWageStart) -> None:
        (price,) = published_wage_quotes(
            batch,
            "hour",
            classification=row.classification,
            source_id=row.source_id,
            sources=_SOURCES,
            period=(first, known),
            known_from=known,
            component="hourly",
            pay_period_reviews=reviews,
        )
        assert_that(
            price.amount == Decimal(row.amounts_aud["hour"])
            and price.starts_on == first,
        )

    with pytest.raises(ValueError, match="one review"):
        quote()
    quote(
        ReviewedWageStart(
            candidate_id=row.candidate_id,
            candidate_sha256=row.sha256(),
            reviewed_on=known,
            effective_on=first,
            evidence="Synthetic calendar",
            reviewed=True,
        ),
    )


def test_level_one_rejects_unknown_or_transitional_appointments() -> None:
    """Do not infer experience, switch to hours or bypass Schedule J.4."""
    batch = PublishedWageCandidates(records=(_row("c-03", "7—4th \u2013 6th year"),))
    with pytest.raises(ValueError, match=r"J\.4"):
        _REVIEW.model_copy(
            update={"classified_on_30_september_2026": True},
        ).select_wage(batch, _SOURCES)
    for update in (
        {"applicable_aqf": 4},
        {"applicable_aqf": 10},
        {"completed_level_one_years": -1},
        {"completed_level_one_years": True},
        {"classified_on_30_september_2026": 0},
        {"evidence": "  "},
    ):
        with pytest.raises(ValueError, match="validation error"):
            _REVIEW.model_copy(update=update).select_wage(batch, _SOURCES)
    raw = _REVIEW.model_dump(exclude={"completed_level_one_years"})
    with pytest.raises(ValueError, match="credited_hours"):
        HealthProfessionalLevelOne.model_validate({**raw, "credited_hours": 1824})


def test_level_one_rejects_unmatched_or_ambiguous_evidence() -> None:
    """Refuse a missing, duplicated, mislabelled or re-dated source row."""
    row = _row("c-03", "7—4th \u2013 6th year")
    other = _row("c-02", "7—2nd \u2013 3rd year")
    for records in (
        (other,),
        (row, row.model_copy(update={"candidate_id": "another"})),
        (row.model_copy(update={"candidate_id": other.candidate_id}),),
        (row.model_copy(update={"trigger_on": date(2026, 7, 1)}),),
        (row.model_copy(update={"date_basis": "calendar"}),),
        (row.model_copy(update={"amounts_aud": {"hour": "40.00"}}),),
    ):
        with pytest.raises(ValueError, match=r"17\.1"):
            _REVIEW.select_wage(PublishedWageCandidates(records=records), _SOURCES)
    with pytest.raises(ValueError, match="held primary"):
        _REVIEW.select_wage(
            PublishedWageCandidates(records=(row,)),
            SourceRegistry(records=(source(),)),
        )
    different = SourceRegistry(records=(source(source_id=HEALTH_AWARD_ID),))
    altered = row.model_copy(update={"source_sha256": "a" * 64})
    with pytest.raises(ValueError, match=r"17\.1"):
        _REVIEW.select_wage(PublishedWageCandidates(records=(altered,)), different)
