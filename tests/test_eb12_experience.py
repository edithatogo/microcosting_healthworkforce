# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise the EB12 clause 13.1 threshold and pricing path."""

from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.advancement_effective import (
    Eb12ExperienceCase,
    Eb12ExperienceRule,
    price_eb12_experience,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    Eb12ExperienceRun,
    QuoteEb12ExperienceRequest,
    main,
)
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote
from tests.test_unit_quotes_cli import inputs


def setup_experience(basis: str) -> tuple[UnitQuoteRelease, Eb12ExperienceRule]:
    """Use one fictional appointment and declared point quote components."""
    held = source(source_id="qld-eb12", classifications=("OO2",))
    scope = {
        "jurisdiction": held.jurisdiction,
        "employer": held.employers[0],
        "classification": held.classifications[0],
        "as_known_on": date(2026, 10, 1),
    }
    rule = Eb12ExperienceRule.model_validate(
        scope
        | {
            "source_id": held.source_id,
            "source_sha256": held.sha256,
            "citation": "Clause 13.1, synthetic review",
            "reviewed": True,
            "work_pattern": basis,
        },
    )
    rates = UnitQuoteRelease.model_validate(
        scope
        | {
            "release_id": "fictional-eb12-appointment",
            "currency": "AUD",
            "sources": SourceRegistry(records=(held,)),
            "quotes": tuple(
                quote(
                    quote_id=point,
                    component=point,
                    source_id=held.source_id,
                    amount=Decimal(amount),
                )
                for point, amount in (
                    ("OO2.3", "2629.80"),
                    ("OO2.4", "2683.90"),
                    ("OO2.4E", "2712.40"),
                )
            ),
        },
    )
    return rates, rule


def assessed_case(**changes: object) -> Eb12ExperienceCase:
    """Use complete reviewed facts for the valuation date."""
    values: dict[str, object] = {
        "quantity_id": "fortnight-1",
        "quantity": Decimal(1),
        "unit": "fortnight",
        "valued_on": date(2026, 9, 1),
        "quantity_kind": "analyst_assumption",
        "current_pay_point": 4,
        "salary_months_at_point": 24,
        "known_on": date(2026, 10, 1),
        "evidence_id": "fictional-payroll-review",
        "evidence_sha256": "b" * 64,
        "reviewed": True,
        "history_complete": True,
    }
    return Eb12ExperienceCase.model_validate(values | changes)


@pytest.mark.parametrize(
    ("basis", "facts", "point"),
    [
        ("full_time", {"salary_months_at_point": 23}, "OO2.4"),
        ("full_time", {}, "OO2.4E"),
        ("part_time", {"current_pay_point": 3}, "OO2.3"),
        ("part_time", {}, "OO2.4E"),
        (
            "casual",
            {
                "current_pay_point": 3,
                "casual": {
                    "continuous_months": 24,
                    "ordinary_hours_in_classification": Decimal(2400),
                },
            },
            "OO2.4E",
        ),
        (
            "casual",
            {
                "salary_months_at_point": 23,
                "casual": {
                    "continuous_months": 24,
                    "ordinary_hours_in_classification": Decimal(2400),
                },
            },
            "OO2.4",
        ),
        (
            "casual",
            {
                "casual": {
                    "continuous_months": 23,
                    "ordinary_hours_in_classification": Decimal(2400),
                },
            },
            "OO2.4",
        ),
        (
            "casual",
            {
                "casual": {
                    "continuous_months": 24,
                    "ordinary_hours_in_classification": Decimal("2399.99"),
                },
            },
            "OO2.4",
        ),
    ],
)
def test_experience_requires_each_applicable_threshold(
    basis: str,
    facts: dict[str, object],
    point: str,
) -> None:
    """Keep a verified unmet threshold at the ordinary point."""
    release, rule = setup_experience(basis)
    case = assessed_case(**facts)
    result = price_eb12_experience(release, rule, (case,))
    expected_quote = next(rate for rate in release.quotes if rate.component == point)
    assert_that(result.selections[0].case == case)
    assert_that(result.selections[0].pay_point == point)
    assert_that(result.selections[0].source.sha256 == rule.source_sha256)
    assert_that(result.prices.rows[0].quote == expected_quote)
    assert_that(result.prices.total == Fraction(expected_quote.amount))


def test_experience_requires_current_source_and_complete_case() -> None:
    """An unavailable price or unreviewed service cannot become an ordinary fallback."""
    release, rule = setup_experience("casual")
    with pytest.raises(ValueError, match="reviewed continuous service"):
        price_eb12_experience(release, rule, (assessed_case(),))
    release, rule = setup_experience("full_time")
    case = assessed_case()
    with pytest.raises(ValueError, match="history_complete"):
        price_eb12_experience(
            release,
            rule,
            (case.model_copy(update={"history_complete": False}),),
        )
    with pytest.raises(ValueError, match="knowledge horizon"):
        price_eb12_experience(
            release,
            rule,
            (case.model_copy(update={"known_on": date(2026, 10, 2)}),),
        )
    with pytest.raises(ValueError, match="held and known"):
        price_eb12_experience(
            release,
            rule.model_copy(update={"source_sha256": "c" * 64}),
            (case,),
        )
    with pytest.raises(
        ValueError,
        match=r"Missing applicable fortnight quote for OO2\.4E",
    ):
        price_eb12_experience(
            release.model_copy(update={"quotes": release.quotes[:-1]}),
            rule,
            (case,),
        )


def test_experience_cli_prices_an_explicit_dated_transition(tmp_path: Path) -> None:
    """An assessed progression changes the selected quote between two quantities."""
    release, rule = setup_experience("part_time")
    cases = (
        assessed_case(quantity=Decimal("0.5"), salary_months_at_point=23),
        assessed_case(
            quantity_id="fortnight-2",
            valued_on=date(2026, 9, 15),
            quantity=Decimal("0.5"),
        ),
    )
    request = QuoteEb12ExperienceRequest(
        mode="eb12_experience",
        rule=rule,
        cases=cases,
    ).model_dump_json()
    args, output = inputs(tmp_path, request, release)
    assert_that(main(args) == 0)
    receipt = TypeAdapter(Eb12ExperienceRun).validate_json(output.read_bytes())
    assert_that(receipt.request_sha256 == sha256(request.encode()).hexdigest())
    assert_that(
        [item.pay_point for item in receipt.result.selections] == ["OO2.4", "OO2.4E"],
    )
    assert_that(receipt.result.prices.total == Fraction(53963, 20))
