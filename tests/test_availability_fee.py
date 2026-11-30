# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Verify exact allocation and reviewed payment factors."""

from datetime import timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Literal

import pytest

from microcosting_healthworkforce.availability_fee import (
    AvailabilityInstalment,
    AvailabilityWork,
    price_availability_instalment,
    price_hourly_availability,
)
from tests.checks import assert_that
from tests.test_minimum_engagement import example_release
from tests.test_unit_quotes import quantity, quote, release


@pytest.mark.parametrize("payable", [Fraction(0), Fraction(1, 2), Fraction(1)])
def test_reviewed_availability_instalment(payable: Fraction) -> None:
    """Apply the explicit annual share and roster divisor even at zero payment."""
    annual = release(quote(unit="annum"))
    event = quantity(unit="annum")
    instalment = AvailabilityInstalment(
        participant_count=3,
        annual_fraction=Fraction(1, 25),
        payable_fraction=payable,
    )
    result = price_availability_instalment(annual, event, instalment)
    assert_that(result.total == Fraction("100.01") * payable / 75)


def test_hourly_availability_keeps_ordinary_payment_separate() -> None:
    """Charge the whole available period and price grouped work separately."""
    hourly = release(quote(unit="hour", amount=Decimal("4.32")))
    event = quantity(unit="hour", quantity=Decimal(6))
    work = AvailabilityWork(
        groups=(Fraction(1, 4), Fraction(5, 4), Fraction(7, 4)),
        ordinary_components=("salary",),
        rounding_ties="half_up",
        basis="Three separately reviewed payments for work while available",
    )
    result = price_hourly_availability(hourly, example_release(), event, work)
    assert_that(result.allowance.total == Fraction("25.92"))
    assert_that(result.work.groups == (Fraction(1, 4), Fraction(5, 4), Fraction(7, 4)))
    assert_that(result.payable_hours == (1, 1, 2))
    assert_that(result.ordinary_hourly == Fraction(50))
    assert_that(result.ordinary_cost == Fraction(200))
    assert_that(result.total == Fraction("225.92"))


@pytest.mark.parametrize(
    ("groups", "ties", "paid"),
    [
        ((), "half_even", ()),
        ((Fraction(5, 2),), "half_up", (3,)),
        ((Fraction(5, 2),), "half_even", (2,)),
    ],
)
def test_hourly_availability_reviewed_ties_and_no_work(
    groups: tuple[Fraction, ...],
    ties: Literal["half_up", "half_even"],
    paid: tuple[int, ...],
) -> None:
    """Keep zero work explicit and apply the selected treatment of ties."""
    hourly = release(quote(unit="hour", amount=Decimal(3)))
    event = quantity(unit="hour", quantity=Decimal(3))
    work = AvailabilityWork(
        groups=groups,
        ordinary_components=("salary",),
        rounding_ties=ties,
        basis="Declared work groups and review",
    )
    result = price_hourly_availability(hourly, example_release(), event, work)
    assert_that(result.payable_hours == paid)
    assert_that(result.total == 9 + 50 * sum(paid))


def test_hourly_availability_rejects_uncovered_work_and_scope() -> None:
    """Reject impossible worked time and use of a different appointment."""
    hourly = release(quote(unit="hour"))
    event = quantity(unit="hour")
    work = AvailabilityWork(
        groups=(Fraction(3, 2),),
        ordinary_components=("salary",),
        rounding_ties="half_even",
        basis="Declared work group",
    )
    with pytest.raises(ValueError, match="available hours"):
        price_hourly_availability(hourly, example_release(), event, work)
    other = example_release().model_copy(update={"employer": "Different employer"})
    with pytest.raises(ValueError, match="scope"):
        price_hourly_availability(hourly, other, event, work)


def test_hourly_availability_requires_matching_prices() -> None:
    """Reject the wrong denomination, missing rate and later evidence."""
    hourly = release(quote(unit="hour"))
    event = quantity(unit="hour", quantity=Decimal(2))
    ordinary = example_release()
    work = AvailabilityWork(
        groups=(Fraction(1),),
        ordinary_components=("salary",),
        rounding_ties="half_up",
        basis="One reviewed eligible group",
    )
    with pytest.raises(ValueError, match="AUD hourly"):
        price_hourly_availability(
            release(quote()),
            ordinary,
            quantity(),
            work,
        )
    with pytest.raises(ValueError, match="unknown ordinary component"):
        price_hourly_availability(
            hourly,
            ordinary,
            event,
            work.model_copy(update={"ordinary_components": ("unknown",)}),
        )
    later = ordinary.model_copy(
        update={"as_known_at": hourly.as_known_on + timedelta(days=1)},
    )
    with pytest.raises(ValueError, match="knowledge date"):
        price_hourly_availability(hourly, later, event, work)
