# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Validate the two Grade I bases for the MA000157 pharmacy percentages."""

from datetime import date
from decimal import Decimal, localcontext
from pathlib import Path

import pytest

from microcosting_healthworkforce.condition_candidates import (
    PublishedWageCandidate,
    PublishedWageCandidates,
    ReviewedWageStart,
)
from microcosting_healthworkforce.vic_pharmacy import pharmacy_weekly_candidate
from tests.checks import assert_that
lazy from microcosting_healthworkforce.unit_quotes import UnitQuote

_TABLE = (
    Path(__file__).resolve().parents[1]
    / "conductor/reviews/workforce-vic-pharmacy-wage-source-rates.json"
)
_KNOWN = date(2026, 12, 19)
_START = date(2026, 7, 6)


def _review(row: PublishedWageCandidate) -> ReviewedWageStart:
    return ReviewedWageStart(
        candidate_id=row.candidate_id,
        candidate_sha256=row.sha256(),
        effective_on=_START,
        reviewed_on=_KNOWN,
        evidence="Fictional fortnight beginning on Monday 6 July",
        reviewed=True,
    )


def _quote(
    row: PublishedWageCandidate,
    term: str,
    review: ReviewedWageStart | None,
    start: date = _START,
) -> UnitQuote:
    return pharmacy_weekly_candidate(
        row,
        term,
        period=(start, date(2026, 12, 26)),
        known_from=_KNOWN,
        pay_period_review=review,
    )


@pytest.mark.parametrize(
    ("index", "term", "amount", "clause"),
    [
        (0, "student", "320.70", "C.5.1"),
        (0, "intern", "950.30", "C.5.2"),
        (1, "certificate", "49.648", "C.5.10(a)(i)"),
        (1, "diploma", "80.678", "C.5.10(a)(ii)"),
        (1, "masters", "93.09", "C.5.10(a)(iii)"),
        (1, "doctorate", "124.12", "C.5.10(a)(iv)"),
    ],
)
def test_weekly_percentage_candidates(
    index: int,
    term: str,
    amount: str,
    clause: str,
) -> None:
    """Limit ten-cent rounding to training and preserve a common allowance component."""
    rows = PublishedWageCandidates.model_validate_json(_TABLE.read_bytes()).records
    row = rows[index]
    with localcontext() as context:
        context.prec = 3
        quote = _quote(row, term, _review(row))
    assert_that(quote.unit == "week" and quote.status == "candidate")
    assert_that(quote.amount == Decimal(amount))
    assert_that(
        quote.component == ("base_salary" if index == 0 else "higher_qualification"),
    )
    assert_that(
        quote.source_sha256 == row.source_sha256 and quote.source_id == row.source_id,
    )
    assert_that(clause in quote.citation and quote.quote_id.endswith(f":{term}"))
    other = rows[1 - index]
    with pytest.raises(ValueError, match="Grade I reference"):
        _quote(other, term, _review(other))


def test_term_requires_the_exact_row_and_reviewed_boundary() -> None:
    """A new review cannot make a modified reference into a published row."""
    first, second, *_ = PublishedWageCandidates.model_validate_json(
        _TABLE.read_bytes(),
    ).records
    edited = first.model_copy(update={"amounts_aud": {"week": "1188.00"}})
    with pytest.raises(ValueError, match="Grade I reference"):
        _quote(edited, "student", _review(edited))
    with pytest.raises(ValueError, match="Grade I reference"):
        _quote(first, "student", None)
    with pytest.raises(ValueError, match="Select one"):
        _quote(second, "certificate+masters", _review(second))
    with pytest.raises(ValueError, match="boundary"):
        _quote(first, "intern", _review(second))
    with pytest.raises(ValueError, match="boundary"):
        _quote(first, "student", _review(first), date(2026, 7, 5))
