# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Fictional salary protection cases under one historical SA edition."""

from datetime import date, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
from zoneinfo import ZoneInfo
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.pay_period_effective import PeriodCalendar
from microcosting_healthworkforce.sa_pegged_salary import (
    SaPeggedSalaryRequest,
    price_sa_pegged_salary,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import SaPeggedSalaryRun, main
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quantity, quote, release
from tests.test_unit_quotes_cli import inputs

_ID = "sa-public-salaried-agreement-2021"
_SHA = "a9f6609303ee5591868a7203894d735a969375dcbee748662989ac9aa4eb1b32"
_STARTS = (date(2022, 7, 1), date(2022, 8, 1), date(2023, 8, 14), date(2024, 8, 12))
_END = date(2024, 12, 31)


def _release(digest: str = _SHA) -> UnitQuoteRelease:
    held = source(
        source_id=_ID,
        sha256=digest,
        jurisdiction="SA",
        effective_from=_STARTS[0],
    )
    prices = tuple(
        quote(
            quote_id=str(i),
            component="salary",
            unit="year",
            amount=Decimal(amount),
            starts_on=start,
            ends_on=end,
            source_id=_ID,
            source_sha256=digest,
        )
        for i, (start, end, amount) in enumerate(
            zip(_STARTS, (*_STARTS[1:], _END), (90, 95, 100, 108), strict=True),
        )
    )
    return UnitQuoteRelease.model_validate(
        dict(
            release(),
            quotes=prices[::-1],
            jurisdiction="SA",
            sources=SourceRegistry(records=(held,)),
        ),
    )


def _case(*indices: int, peg: str = "100") -> SaPeggedSalaryRequest:
    anchor = datetime(2022, 8, 1, tzinfo=ZoneInfo("Australia/Adelaide"))
    calendar = PeriodCalendar(
        calendar_id="synthetic",
        complete=True,
        boundaries=tuple(anchor + timedelta(weeks=i * 2) for i in range(55)),
    )
    return SaPeggedSalaryRequest(
        calendar=calendar,
        opening_on=_STARTS[0],
        pegged_rate=Decimal(peg),
        review_basis="Synthetic opening peg, eligibility and unchanged grade.",
        quantities=tuple(
            quantity(
                quote_id=str(i),
                quantity_id=f"q{i}",
                unit="year",
                valued_on=_STARTS[i],
                quantity=Fraction(1, 3),
            )
            for i in indices
        ),
    )


def test_equality_releases_protection_before_the_next_raise(tmp_path: Path) -> None:
    """Keep the ordered salary path even for missing and unordered usage dates."""
    case = _case(3, 0, 1)
    data = case.model_dump_json()
    args, out = inputs(tmp_path, data, _release())
    assert_that(main(args) == 0)
    run = TypeAdapter(SaPeggedSalaryRun).validate_json(out.read_bytes())
    assert_that(run.request_sha256 == sha256(data.encode()).hexdigest())
    result = run.result
    assert_that(result == price_sa_pegged_salary(_release(), case))
    assert_that([s.pegged for s in result.history] == [True, True, False, False])
    assert_that([s.increase for s in result.history] == [0, 0, 0, 8])
    assert_that([s.payable_rate for s in result.history] == [100, 100, 100, 108])
    assert_that(result.scheduled.total == Fraction(293, 3))
    assert_that(
        [r.supplement for r in result.adjustments]
        == [0, Fraction(10, 3), Fraction(5, 3)],
    )
    assert_that(result.total == Fraction(308, 3))


def test_crossing_pays_only_the_difference_at_a_late_snapshot() -> None:
    """A small difference must survive a low precision decimal context."""
    case = _case(2, peg="99.99")
    with localcontext() as context:
        context.prec = 2
        result = price_sa_pegged_salary(_release(), case)
    assert_that(result.history[2].increase == Fraction(1, 100))
    assert_that(not result.history[2].pegged)
    assert_that(result.total == result.scheduled.total == Fraction(100, 3))


def test_no_catch_up_or_stacking() -> None:
    """The last salary increase still leaves a protected balance."""
    result = price_sa_pegged_salary(_release(), _case(3, peg="110"))
    assert_that(all(s.pegged and s.increase == 0 for s in result.history))
    assert_that(result.total == Fraction(110, 3))


@pytest.mark.parametrize("peg", ["90", "89.99"])
def test_requires_an_existing_peg(peg: str) -> None:
    """An opening rate at or below the grade is outside the rule."""
    with pytest.raises(ValueError, match="above"):
        price_sa_pegged_salary(_release(), _case(1, peg=peg))


def test_reject_wrong_edition_or_currency() -> None:
    """Matching labels do not establish the reviewed historical scope."""
    for rates in (
        _release("b" * 64),
        _release().model_copy(update={"currency": "USD"}),
    ):
        with pytest.raises(ValueError, match="SA"):
            price_sa_pegged_salary(rates, _case(1))


def test_reject_missing_or_mistimed_history_even_for_a_late_snapshot() -> None:
    """Dropping, stretching or moving a prior rate must fail before charging."""
    rates = _release()
    last, third, second, first = rates.quotes
    for earlier in (
        (first,),
        (first.model_copy(update={"ends_on": third.starts_on}),),
        (
            first.model_copy(update={"ends_on": date(2022, 8, 2)}),
            second.model_copy(update={"starts_on": date(2022, 8, 2)}),
        ),
        (first, second.model_copy(update={"amount": Decimal(80)})),
        (first, second.model_copy(update={"component": "allowance"})),
    ):
        with pytest.raises(ValueError, match="salary"):
            price_sa_pegged_salary(
                rates.model_copy(update={"quotes": (last, third, *earlier)}),
                _case(3),
            )


def test_revalidate_review_and_usage() -> None:
    """Reject blank provenance and out-of-period quantities on the Python path."""
    case = _case(1)
    with pytest.raises(ValueError, match="blank"):
        price_sa_pegged_salary(
            _release(),
            case.model_copy(update={"review_basis": " "}),
        )
    wrong = case.quantities[0].model_copy(update={"valued_on": _STARTS[2]})
    with pytest.raises(ValueError, match="outside"):
        price_sa_pegged_salary(
            _release(),
            case.model_copy(update={"quantities": (wrong,)}),
        )


def test_respect_a_partial_final_period_and_the_calendar() -> None:
    """An exclusive horizon before the next full period needs no future quote."""
    rates = _release()
    _, _, second, first = rates.quotes
    cut = second.model_copy(update={"ends_on": date(2023, 8, 14)})
    case = _case(1)
    partial = rates.model_copy(update={"quotes": (first, cut)})
    assert_that(price_sa_pegged_salary(partial, case).total == Fraction(100, 3))
    midday = tuple(d + timedelta(hours=1) for d in case.calendar.boundaries)
    calendar = case.calendar.model_copy(
        update={"boundaries": (midday[0] - timedelta(weeks=2), *midday)},
    )
    with pytest.raises(ValueError, match="midnight"):
        price_sa_pegged_salary(partial, case.model_copy(update={"calendar": calendar}))
