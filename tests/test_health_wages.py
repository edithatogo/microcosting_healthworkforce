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
from microcosting_healthworkforce.health_wages import (
    HealthProfessionalLevelOne,
    HealthProfessionalTransition,
)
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


def _start(row: PublishedWageCandidate) -> ReviewedWageStart:
    return ReviewedWageStart(
        candidate_id=row.candidate_id,
        candidate_sha256=row.sha256(),
        effective_on=date(2026, 10, 5),
        reviewed_on=date(2026, 12, 2),
        reviewed=True,
        evidence="Fictional first full fortnight",
    )


def _floor(level: int = 2, point: int = 4) -> PublishedWageCandidate:
    return _row("c-01", "7—1st year").model_copy(
        update={
            "candidate_id": f"ma000027-j4-3-{level}-{point}-20261001",
            "classification": f"J.4.3 Level {level} pay point {point}",
            "citation": "Synthetic J.4.3 rate",
            "amounts_aud": {"hour": "41.01", "week": "1519.99"},
        },
    )


def _transition(
    new: PublishedWageCandidate,
    old: PublishedWageCandidate,
    **updates: object,
) -> HealthProfessionalTransition:
    data: dict[str, object] = {
        "previous_level": 2,
        "previous_pay_point": 4,
        "translated_classification": new.classification,
        "employment_type": "full_time",
        "continuing_annualised_arrangement": False,
        "translated_start": _start(new),
        "retained_start": _start(old),
        "evidence": "Fictional September classification and translated duties",
        "reviewed_on": date(2026, 12, 3),
        "known_from": date(2026, 12, 4),
        "period": (date(2026, 10, 6), date(2026, 10, 18)),
        "unit": "hour",
    }
    return HealthProfessionalTransition.model_validate(data | updates)


def _batch(*rows: PublishedWageCandidate) -> PublishedWageCandidates:
    return PublishedWageCandidates(records=rows)


def test_transition_compares_the_printed_unit_and_keeps_both_candidates() -> None:
    """One old point can have different translations and different winning units."""
    sixth = _row("e-03", "9—4th \u2013 6th year")
    seventh = _row("e-04", "9—7th year+").model_copy(
        update={"amounts_aud": {"hour": "46.25", "week": "1700.01"}},
    )
    current = _batch(seventh, sixth)
    floor = _floor()
    retained = _batch(floor, _floor(1, 2))
    request = _transition(sixth, floor)
    hourly = request.compare(current, retained, _SOURCES)
    assert_that(hourly.selected == hourly.retained and not hourly.tied)
    assert_that(hourly.selected.amount == Decimal("41.01") and hourly.review == request)
    assert_that(hourly.selected.citation == floor.citation)
    assert_that(hourly.retained.status == hourly.translated.status == "candidate")
    assert_that(
        hourly.retained.starts_on == hourly.translated.starts_on == request.period[0],
    )
    weekly = _transition(sixth, floor, unit="week").compare(current, retained, _SOURCES)
    assert_that(weekly.selected == weekly.translated and not weekly.tied)
    assert_that(
        weekly.selected.amount == Decimal("1520.00") and weekly.selected.unit == "week",
    )
    later = _transition(seventh, floor).compare(current, retained, _SOURCES)
    assert_that(
        later.selected.amount == Decimal("46.25")
        and later.selected == later.translated,
    )


def test_translated_roles_preserve_ties_and_reject_other_destinations() -> None:
    """Keep both candidates for a tie and guard the J.4.2 role groups."""
    for n, label in enumerate(
        ("Level 2.1", "Level 2.2", "Level 3", "Level 4"),
        start=1,
    ):
        new = _row("c-01", "7—1st year").model_copy(
            update={
                "candidate_id": f"ma000027-17-2-{n:02d}-20261001",
                "classification": label,
                "amounts_aud": {"hour": "41.01", "week": "1520.00"},
            },
        )
        for level, point, allowed in (
            (3, 5, {"Level 2.1", "Level 2.2", "Level 3"}),
            (4, 4, {"Level 4"}),
        ):
            old = _floor(level, point)
            if label in allowed:
                case = _transition(
                    new,
                    old,
                    previous_level=level,
                    previous_pay_point=point,
                )
                result = case.compare(_batch(new), _batch(old), _SOURCES)
                assert_that(result.tied and result.selected == result.translated)
                assert_that(result.retained.quote_id != result.translated.quote_id)
            else:
                with pytest.raises(ValueError, match="translation"):
                    _transition(
                        new,
                        old,
                        previous_level=level,
                        previous_pay_point=point,
                    )


def test_transition_guards_pay_period_review_and_knowledge() -> None:
    """Both rows need their own matching review for the same payroll boundary."""
    new = _row("a-01", "5—1st year")
    old = _floor()
    for updates, match in (
        ({"retained_start": _start(new)}, "boundary"),
        ({"translated_start": _start(old)}, "boundary"),
        (
            {
                "translated_start": _start(new).model_copy(
                    update={"effective_on": date(2026, 10, 6)},
                ),
            },
            "same",
        ),
        ({"period": (_TRIGGER, date(2026, 10, 7))}, "boundary"),
        ({"known_from": date(2026, 12, 2)}, "knowledge"),
        (
            {
                "retained_start": _start(old).model_copy(
                    update={"reviewed_on": date(2026, 12, 5)},
                ),
            },
            "boundary",
        ),
        ({"period": (_TRIGGER, _TRIGGER)}, "period"),
        ({"evidence": "   "}, "blank"),
    ):
        with pytest.raises(ValueError, match=match):
            _transition(new, old, **updates).compare(_batch(new), _batch(old), _SOURCES)
    copied = _transition(new, old).model_copy(update={"unit": "year"})
    with pytest.raises(ValueError, match="unit"):
        copied.compare(_batch(new), _batch(old), _SOURCES)
    altered = new.model_copy(update={"amounts_aud": {"hour": "42", "week": "1600"}})
    with pytest.raises(ValueError, match="boundary"):
        _transition(new, old).compare(_batch(altered), _batch(old), _SOURCES)
    with pytest.raises(ValueError, match="held primary"):
        _transition(new, old).compare(
            _batch(new),
            _batch(old),
            SourceRegistry(records=(source(),)),
        )


def test_transition_rejects_unqualified_prior_points_units_and_arrangements() -> None:
    """Refuse unsupported pairs, continuation agreements and unknown or wrong units."""
    new = _row("c-01", "7—1st year")
    old = _floor()
    for updates, match in (
        ({"previous_level": 1, "previous_pay_point": 7}, "pay point"),
        ({"previous_level": 2, "previous_pay_point": 5}, "pay point"),
        ({"previous_level": 3, "previous_pay_point": 4}, "pay point"),
        ({"previous_level": 4, "previous_pay_point": 1}, "pay point"),
        ({"previous_level": 1, "previous_pay_point": 1}, r"J\.4\.3"),
        ({"continuing_annualised_arrangement": True}, r"J\.4\.4"),
        ({"employment_type": "casual", "unit": "week"}, "full-time"),
        ({"employment_type": "part_time", "unit": "week"}, "full-time"),
        ({"unit": "year"}, "unit"),
        ({"translated_classification": "Level 9"}, "translation"),
    ):
        with pytest.raises(ValueError, match=match):
            _transition(new, old, **updates).compare(_batch(new), _batch(old), _SOURCES)
    for update in (
        {"candidate_id": new.candidate_id},
        {"date_basis": "calendar"},
        {"trigger_on": date(2026, 7, 1)},
        {"amounts_aud": {"hour": "41.01"}},
    ):
        bad = old.model_copy(update=update)
        with pytest.raises(ValueError, match=r"J\.4\.3"):
            _transition(new, bad).compare(_batch(new), _batch(bad), _SOURCES)
