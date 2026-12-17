# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check qualification boundaries before pay-point selection."""

from datetime import date
from fractions import Fraction

import pytest

from microcosting_healthworkforce.qualification_progression import (
    ProgressionBarrier,
    ProgressionRequest,
    WeeklyQualificationAllowance,
    assess_progression,
    price_progression_week,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote, release


def example_rule_and_request(
    first_gated_year: int,
) -> tuple[ProgressionBarrier, ProgressionRequest]:
    """Use distinct progression and allowance credentials."""
    held = source()
    day = date(2026, 6, 1)
    barrier = ProgressionBarrier(
        source_id=held.source_id,
        source_sha256="a" * 64,
        citation="Synthetic qualification rule",
        jurisdiction=held.jurisdiction,
        employer=held.employers[0],
        classification=held.classifications[0],
        as_known_on=day,
        reviewed=True,
        first_gated_year=first_gated_year,
        accepted_codes=frozenset({"degree", "membership"}),
    )
    request = ProgressionRequest(
        valued_on=day,
        proposed_year=first_gated_year,
        qualification_codes=frozenset({"allowance-only"}),
        known_on=day,
        evidence_id="synthetic-case",
        reviewed=True,
    )
    return barrier, request


@pytest.mark.parametrize("first_gated_year", [4, 5])
def test_progression_checks_the_proposed_year_and_reviewed_qualification(
    first_gated_year: int,
) -> None:
    """The boundary and exact alternatives are explicit inputs."""
    barrier, request = example_rule_and_request(first_gated_year)
    day = barrier.as_known_on
    held = source()
    registry = SourceRegistry(records=(held,))
    assert_that(not assess_progression(barrier, request, registry).permitted)
    below = request.model_copy(update={"proposed_year": first_gated_year - 1})
    assert_that(assess_progression(barrier, below, registry).permitted)
    qualified = request.model_copy(
        update={"qualification_codes": frozenset({"membership"})},
    )
    decision = assess_progression(barrier, qualified, registry)
    assert_that(decision.permitted and decision.source == held)
    later = qualified.model_copy(update={"known_on": date(2026, 6, 2)})
    with pytest.raises(ValueError, match="knowledge horizon"):
        assess_progression(barrier, later, registry)
    with pytest.raises(ValueError, match="held and known"):
        assess_progression(
            barrier.model_copy(update={"source_sha256": "b" * 64}),
            qualified,
            registry,
        )

    prices = release(quote(quote_id="wage", unit="week")).model_copy(
        update={"as_known_on": day},
    )
    mapping = {first_gated_year: "wage"}
    with pytest.raises(ValueError, match="qualifying credential"):
        price_progression_week(prices, barrier, request, mapping)
    with pytest.raises(ValueError, match="mapped weekly wage"):
        price_progression_week(prices, barrier, qualified, {})
    priced_decision, cost = price_progression_week(prices, barrier, qualified, mapping)
    assert_that(priced_decision == decision)
    assert_that(cost.total == Fraction("100.01"))

    assert_that(priced_decision.allowance is None)
    assert_that(priced_decision.allowance_qualification_met is None)
    assert_that(priced_decision.allowance_year_met is None)


@pytest.mark.parametrize("first_gated_year", [4, 5])
def test_allowance_checks_receipt_and_qualification_separately(
    first_gated_year: int,
) -> None:
    """Do not add another pay point as a qualification allowance."""
    barrier, request = example_rule_and_request(first_gated_year)
    day = barrier.as_known_on
    below = request.model_copy(update={"proposed_year": first_gated_year - 1})
    qualified = request.model_copy(
        update={"qualification_codes": frozenset({"membership"})},
    )
    mapping = {first_gated_year: "wage"}
    allowance = WeeklyQualificationAllowance(
        quote_id="credential",
        accepted_codes=frozenset({"allowance-only"}),
        minimum_year_in_receipt=first_gated_year,
        year_in_receipt=first_gated_year - 1,
    )
    prices = release(
        quote(quote_id="wage", unit="week"),
        quote(quote_id="credential", component="allowance", unit="week"),
    ).model_copy(update={"as_known_on": day})
    both = qualified.model_copy(
        update={"qualification_codes": frozenset({"membership", "allowance-only"})},
    )
    other_wage = quote(quote_id="next", component="next salary", unit="week")
    two_steps = release(*prices.quotes, other_wage).model_copy(
        update={"as_known_on": day},
    )
    with pytest.raises(ValueError, match="distinct"):
        price_progression_week(
            two_steps,
            barrier,
            both,
            {**mapping, first_gated_year + 1: "next"},
            allowance=allowance.model_copy(
                update={"quote_id": "next", "year_in_receipt": first_gated_year},
            ),
        )
    waiting, below_allowance = price_progression_week(
        prices,
        barrier,
        both,
        mapping,
        allowance=allowance,
    )
    assert_that(below_allowance.total == Fraction("100.01"))
    eligible = allowance.model_copy(update={"year_in_receipt": first_gated_year})
    paid, combined = price_progression_week(
        prices,
        barrier,
        both,
        mapping,
        allowance=eligible,
    )
    assert_that(combined.total == Fraction("200.02"))
    assert_that(
        tuple(row.quote.quote_id for row in combined.rows) == ("wage", "credential"),
    )
    missing, progression_only = price_progression_week(
        prices,
        barrier,
        qualified,
        mapping,
        allowance=eligible,
    )
    assert_that(progression_only.total == Fraction("100.01"))

    assert_that(waiting.allowance == allowance)
    assert_that(waiting.allowance_year_met is False)
    assert_that(waiting.allowance_qualification_met is True)
    assert_that(paid.allowance == eligible and paid.allowance_year_met is True)
    assert_that(paid.allowance_qualification_met is True)
    assert_that(missing.allowance_year_met is True)
    assert_that(missing.allowance_qualification_met is False)
    unrestricted = WeeklyQualificationAllowance(
        quote_id="credential",
        accepted_codes=allowance.accepted_codes,
    )
    no_threshold, priced = price_progression_week(
        prices,
        barrier,
        below,
        mapping | {first_gated_year - 1: "wage"},
        allowance=unrestricted,
    )
    assert_that(no_threshold.allowance_year_met is True)
    assert_that(priced.total == combined.total)
    with pytest.raises(ValueError, match="year in receipt"):
        price_progression_week(
            prices,
            barrier,
            both,
            mapping,
            allowance=eligible.model_copy(update={"year_in_receipt": None}),
        )
