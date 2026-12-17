# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Cost reviewed, unaggregated daytime QAS qualified ACP ordinary fortnights."""

from dataclasses import dataclass
from datetime import date, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import Field

from microcosting_healthworkforce.started_units import TimedExposure
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_ZONE = ZoneInfo("Australia/Brisbane")
_FORTNIGHT = timedelta(weeks=2)
_BASE_HOURS = 76
_MINIMUM = 2
_SATURDAY = 5
_SUNDAY = 6
_WAGE_SHA = "ac20c39fbb9e8a9ee4316b18e1da940e6cdcc2362c457b0056257c587fe47395"
_AGREEMENT_SHA = "67506d2418caca2315b63cd9d0f1b535fe30d03667213208f1578a994808e21a"
_AWARD_SHA = "976b7f2dbfc295c5bcd1eccc84fd1016743db91b9d7c1c558a7b80836bce44b1"
# Updated Schedule 1, page 1, 1 September 2026 fortnight column only.
_RATES = {
    f"ACP Level 2 Band 2 Increment {i} (published reference only)": rate
    for i, rate in enumerate((3582, 3673, 3762, 3854, 3941, 4031, 4121), 1)
}

type Pattern = Literal["full_time_40", "requested_38", "part_time", "casual"]


class QasEngagement(TimedExposure):
    """Separate continuous attendance, with reviewed local holiday status."""

    public_holiday: bool
    written_additional: bool = False


class QasFortnight(QuoteModel):
    """One complete ordinary fortnight with no excluded absences or substitutions."""

    starts_on: date
    pattern: Pattern
    engagements: tuple[QasEngagement, ...] = Field(min_length=1)


class QasOrdinaryRequest(QuoteModel):
    """One analyst-reviewed hypothetical appointment and its ordered periods."""

    mode: Literal["qas_ordinary"]
    review: Literal["complete_day_rosters_no_aggregation"]
    basis: str
    quote_id: str
    periods: tuple[QasFortnight, ...] = Field(min_length=1)


@dataclass(frozen=True)
class QasPeriod:
    """Cash components in ordinary-rate hours, with separate noncash accrual."""

    starts_on: date
    ends_on: date
    pattern: Pattern
    worked_hours: Fraction
    additional_hours: Fraction
    paid_hours: Fraction
    accrued_hours: Fraction
    loading_equivalent_hours: Fraction
    penalty_equivalent_hours: Fraction


@dataclass(frozen=True)
class QasOrdinaryResult:
    """Condition editions and hours alongside the wage ledger, in period order."""

    rule_id: str
    agreement_sha256: str
    award_sha256: str
    classification: str
    periods: tuple[QasPeriod, ...]
    ledger: UnitQuoteResult


def _reference(release: UnitQuoteRelease, quote_id: str) -> UnitQuote:
    quote = next((q for q in release.quotes if q.quote_id == quote_id), None)
    if (
        release.currency != "AUD"
        or release.jurisdiction != "QLD"
        or release.employer != "Queensland Ambulance Service"
        or release.as_known_on < date(2026, 12, 1)
        or quote is None
        or quote.known_from < date(2026, 12, 1)
        or quote.component != "base_salary"
        or quote.unit != "fortnight"
        or quote.source_id != "qas-2026-cpi-updated-wage-schedule"
        or quote.source_sha256 != _WAGE_SHA
        or quote.amount != _RATES.get(release.classification)
        or quote.starts_on < date(2026, 9, 1)
        or quote.ends_on > date(2026, 12, 2)
    ):
        msg = "Expected a held September 2026 QAS qualified ACP fortnight reference"
        raise ValueError(msg)
    return quote


def _day_hours(period: QasFortnight, shift: QasEngagement) -> Fraction:
    start = shift.starts_at.astimezone(_ZONE)
    end = shift.ends_at.astimezone(_ZONE)
    if (
        not period.starts_on <= start.date() < period.starts_on + _FORTNIGHT
        or start.date() != end.date()
        or start.time() < time(8)
        or end.time() > time(18)
    ):
        msg = "Expected a Brisbane daytime engagement within the fortnight"
        raise ValueError(msg)
    if shift.written_additional and period.pattern != "part_time":
        msg = "Only part-time ordinary hours permit a written additional election"
        raise ValueError(msg)
    return Fraction((end - start) // timedelta(microseconds=1), 3_600_000_000)


def _accrual(pattern: Pattern, worked: Fraction, additional: Fraction) -> Fraction:
    # QASCA 27.4-5, 28.1, 41.3-8. No averaged cycles or overlapping appointments.
    if pattern in {"full_time_40", "requested_38"}:
        expected = 80 if pattern == "full_time_40" else _BASE_HOURS
        if worked != expected:
            msg = "Complete full-time roster does not match the reviewed average"
            raise ValueError(msg)
        return worked - _BASE_HOURS
    if worked > _BASE_HOURS or (
        pattern == "part_time" and not 0 < worked - additional < _BASE_HOURS
    ):
        msg = "Check regular and additional ordinary hours against full-time limits"
        raise ValueError(msg)
    return Fraction(0)


def _period(period: QasFortnight, quote: UnitQuote) -> QasPeriod:
    if not quote.starts_on <= period.starts_on <= quote.ends_on - _FORTNIGHT:
        msg = "Whole fortnight must fall inside the selected reference"
        raise ValueError(msg)
    worked = additional = paid = loading = penalty = Fraction(0)
    previous = None
    for shift in period.engagements:
        hours = _day_hours(period, shift)
        day = shift.starts_at.astimezone(_ZONE).date()
        if previous is not None and shift.starts_at <= previous:
            msg = "Separate engagements must be ordered with a positive gap"
            raise ValueError(msg)
        previous = shift.ends_at
        # Keep agreement 42.2(c) and 51.3-8 for separate holiday review.
        if shift.public_holiday:
            msg = "Public holiday rates and minimums require separate review"
            raise ValueError(msg)
        worked += hours
        if shift.written_additional:
            additional += hours
        if period.pattern != "casual":
            if day.weekday() >= _SATURDAY or hours < _MINIMUM:
                msg = (
                    "Non-casual scope requires ordinary weekdays of at least two hours"
                )
                raise ValueError(msg)
            paid += hours
            continue
        # Agreement 4.2, 42.2(c) and 42.3. Saturday multiplies the loaded rate.
        base = max(Fraction(_MINIMUM), hours)
        paid += base
        if day.weekday() == _SUNDAY:
            penalty += base
        else:
            loading += base / 4
            if day.weekday() == _SATURDAY:
                penalty += (base + base / 4) / 2
    accrued = _accrual(period.pattern, worked, additional)
    return QasPeriod(
        period.starts_on,
        period.starts_on + _FORTNIGHT,
        period.pattern,
        worked,
        additional,
        paid - accrued,
        accrued,
        loading,
        penalty,
    )


def price_qas_ordinary(
    release: UnitQuoteRelease,
    request: QasOrdinaryRequest,
) -> QasOrdinaryResult:
    """Price only dated ordinary pay, without inferring entitlement or progression."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = QasOrdinaryRequest.model_validate(request.model_dump())
    quote = _reference(release, request.quote_id)
    periods = tuple(_period(p, quote) for p in request.periods)
    for earlier, later in pairwise(periods):
        if earlier.ends_on > later.starts_on:
            msg = "Fortnights must be ordered and disjoint"
            raise ValueError(msg)
        if earlier.pattern != later.pattern and {earlier.pattern, later.pattern} != {
            "full_time_40",
            "requested_38",
        }:
            msg = "Use separate requests for different employment bases"
            raise ValueError(msg)
    quantities = tuple(
        QuoteQuantity(
            quantity_id=f"qas-ordinary-{p.starts_on}",
            quote_id=quote.quote_id,
            unit=quote.unit,
            quantity=(
                p.paid_hours + p.loading_equivalent_hours + p.penalty_equivalent_hours
            )
            / _BASE_HOURS,
            valued_on=p.starts_on,
            quantity_kind="analyst_assumption",
            basis=request.basis,
        )
        for p in periods
    )
    return QasOrdinaryResult(
        "qas_acp_ordinary_20260901_v1",
        _AGREEMENT_SHA,
        _AWARD_SHA,
        release.classification,
        periods,
        price_units(release, quantities),
    )
