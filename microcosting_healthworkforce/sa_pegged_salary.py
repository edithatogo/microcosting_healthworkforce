# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""SA Salaried 2021, clauses 7.2 to 7.4.2, unchanged grade in the study window."""

from dataclasses import dataclass
from datetime import date, datetime, time
from fractions import Fraction
from itertools import pairwise
from typing import Literal
from zoneinfo import ZoneInfo
lazy from decimal import Decimal

from pydantic import Field

from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    first_full_period,
)
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_SOURCE = "sa-public-salaried-agreement-2021"
_DIGEST = "a9f6609303ee5591868a7203894d735a969375dcbee748662989ac9aa4eb1b32"
_ZONE = ZoneInfo("Australia/Adelaide")


class SaPeggedSalaryRequest(QuoteModel):
    """Reviewed opening protection, unchanged pay point and explicit year shares."""

    mode: Literal["sa_pegged_salary"] = "sa_pegged_salary"
    opening_on: date = Field(ge=date(2022, 1, 1), lt=date(2022, 8, 1))
    pegged_rate: Decimal = Field(gt=0, allow_inf_nan=False)
    review_basis: str
    calendar: PeriodCalendar
    quantities: tuple[QuoteQuantity, ...] = Field(min_length=1)


@dataclass(frozen=True)
class SalaryStep:
    """Annual salary state at the opening or a first full pay period."""

    quote: UnitQuote
    payable_rate: Fraction
    increase: Fraction
    pegged: bool


@dataclass(frozen=True)
class SalaryAdjustment:
    """Only the extra cost above the corresponding schedule row."""

    quantity_id: str
    supplement: Fraction


@dataclass(frozen=True)
class SaPeggedSalaryResult:
    """Scheduled prices stay intact. The total includes each supplement once."""

    request: SaPeggedSalaryRequest
    history: tuple[SalaryStep, ...]
    scheduled: UnitQuoteResult
    adjustments: tuple[SalaryAdjustment, ...]
    total: Fraction


def _starts(
    release: UnitQuoteRelease,
    request: SaPeggedSalaryRequest,
    end: date,
) -> list[date]:
    starts = [request.opening_on]
    for year in (2022, 2023, 2024):
        trigger = date(year, 8, 1)
        if trigger >= end:
            break
        rule = FirstFullPeriodRule(
            rule_id=f"sa-salaried-7.2-{year}",
            jurisdiction="SA",
            employer=release.employer,
            classification=release.classification,
            timezone=_ZONE.key,
            trigger_at=datetime.combine(trigger, time.min, tzinfo=_ZONE),
            source_id=_SOURCE,
            source_sha256=_DIGEST,
            citation="ET-21-05787 clause 7.2, PDF p. 11",
            reviewed=True,
        )
        period = first_full_period(rule, request.calendar, release.sources)
        if period.starts_at.astimezone(_ZONE).time() != time.min:
            msg = "Annual salary quotes require local midnight boundaries"
            raise ValueError(msg)
        if period.effective_date < end:
            starts.append(period.effective_date)
    return starts


def _history(
    release: UnitQuoteRelease,
    request: SaPeggedSalaryRequest,
) -> tuple[SalaryStep, ...]:
    quotes = sorted(release.quotes, key=lambda q: q.starts_on)
    if (
        release.jurisdiction != "SA"
        or release.currency != "AUD"
        or any(
            q.source_id != _SOURCE
            or q.source_sha256 != _DIGEST
            or q.component != "salary"
            or q.unit != "year"
            or q.amount <= 0
            for q in quotes
        )
    ):
        msg = "Supply only SA Salaried 2021 annual salary quotes in AUD"
        raise ValueError(msg)
    end = quotes[-1].ends_on
    if (
        end > date(2025, 1, 1)
        or any(
            a.ends_on != b.starts_on or a.amount > b.amount for a, b in pairwise(quotes)
        )
        or [q.starts_on for q in quotes] != _starts(release, request, end)
    ):
        msg = "Check 2022-24 salary continuity, nondecrease and first full periods"
        raise ValueError(msg)
    if request.pegged_rate <= quotes[0].amount:
        msg = "The opening peg must be above the scheduled salary"
        raise ValueError(msg)

    previous = Fraction(request.pegged_rate)
    steps: list[SalaryStep] = []
    for quote in quotes:
        scheduled = Fraction(quote.amount)
        payable = max(scheduled, previous)
        steps.append(
            SalaryStep(quote, payable, payable - previous, scheduled < payable),
        )
        previous = payable
    return tuple(steps)


def price_sa_pegged_salary(
    release: UnitQuoteRelease,
    request: SaPeggedSalaryRequest,
) -> SaPeggedSalaryResult:
    """Price a snapshot or dated series without promoting a personal rate to a quote."""
    request = SaPeggedSalaryRequest.model_validate(dict(request))
    scheduled = price_units(release, request.quantities)
    history = _history(release, request)
    extra = {
        s.quote.quote_id: s.payable_rate - Fraction(s.quote.amount) for s in history
    }
    adjustments = tuple(
        SalaryAdjustment(
            row.quantity.quantity_id,
            extra[row.quote.quote_id] * Fraction(row.quantity.quantity),
        )
        for row in scheduled.rows
    )
    total = sum((a.supplement for a in adjustments), scheduled.total)
    return SaPeggedSalaryResult(request, history, scheduled, adjustments, total)
