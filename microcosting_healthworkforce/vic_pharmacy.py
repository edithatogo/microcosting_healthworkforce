# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Derive weekly MA000157 Schedule C.5 candidates from reviewed Grade I rows."""

from decimal import ROUND_HALF_DOWN, Context, Decimal
lazy from datetime import date

from microcosting_healthworkforce.condition_candidates import (
    PublishedWageCandidate,
    ReviewedWageStart,
    published_wage_quote,
)
from microcosting_healthworkforce.unit_quotes import UnitQuote

# Candidate digests bind the amount, classification, trigger and source edition.
_YEAR_ONE = "9dd925d72b6653c5f6b1f9e5a38d3bea820c53652d6af63a216153b0bfbc88dd"
_YEAR_TWO = "50b4bb73ae005b7a7d12facbf6e8ddb34cb14ef80a3d1e748fe8b61aee9e2b69"
_TERMS = {
    "student": (_YEAR_ONE, "0.27", "C.5.1"),
    "intern": (_YEAR_ONE, "0.80", "C.5.2"),
    "certificate": (_YEAR_TWO, "0.04", "C.5.10(a)(i)"),
    "diploma": (_YEAR_TWO, "0.065", "C.5.10(a)(ii)"),
    "masters": (_YEAR_TWO, "0.075", "C.5.10(a)(iii)"),
    "doctorate": (_YEAR_TWO, "0.10", "C.5.10(a)(iv)"),
}


def pharmacy_weekly_candidate(
    basis: PublishedWageCandidate,
    term: str,
    *,
    period: tuple[date, date],
    known_from: date,
    pay_period_review: ReviewedWageStart | None,
) -> UnitQuote:
    """Apply one reviewed student, intern or higher qualification term.

    Supply the applicable Grade I reference and one independently assessed
    term. The result still requires appointment and release review. Sharing
    a component prevents stacking qualifications within one release.
    """
    if term not in _TERMS:
        msg = "Select one MA000157 pharmacy term"
        raise ValueError(msg)
    digest, factor, clause = _TERMS[term]
    basis = PublishedWageCandidate.model_validate(basis.model_dump())
    if basis.sha256() != digest or pay_period_review is None:
        msg = "Expected the reviewed Grade I reference row for this term"
        raise ValueError(msg)
    training = digest == _YEAR_ONE
    reference = published_wage_quote(
        basis,
        "week",
        component="base_salary" if training else "higher_qualification",
        period=period,
        known_from=known_from,
        pay_period_review=pay_period_review,
    )
    # The published inputs fit exactly, independent of caller precision.
    context = Context(prec=16, rounding=ROUND_HALF_DOWN)
    amount = context.multiply(reference.amount, Decimal(factor))
    if training:
        amount = context.quantize(amount, Decimal("0.1"))
    note = (
        " Round to ten cents under C.5.2, ties down."
        if training
        else " Non-cumulative under C.5.10(b)-(c)."
    )
    return UnitQuote.model_validate(
        reference.model_dump()
        | {
            "quote_id": f"{reference.quote_id}:{term}",
            "citation": (
                f"{reference.citation} Schedule {clause}, factor {factor}.{note}"
            ),
            "amount": amount,
        },
    )
