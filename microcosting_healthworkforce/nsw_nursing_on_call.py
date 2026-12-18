# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NSW public nurses C10152 clauses 4(xvi), 12(ii) and 12(vii)."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from itertools import pairwise
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import Field, model_validator

from microcosting_healthworkforce.started_units import TimedExposure, started_unit_count
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_SYDNEY = ZoneInfo("Australia/Sydney")
_AWARD = "nsw-public-nurses-midwives-award-2025"
_DIGEST = "d90be88ba1f122e61025d56552be62ba4572295ee9c3482108d68c6bf8aeefc4"
_HOUR = timedelta(hours=1)
_MINIMUM = 8
_JULY = 7
_BAND = timedelta(hours=8)
_COMPONENTS = {
    "ordinary": ("nsw-nursing-on-call-ordinary", "hour"),
    "rostered_day_off": ("nsw-nursing-on-call-rdo", "hour"),
    "meal_break": ("nsw-nursing-on-call-meal", "break"),
}


class EmergencyCounselling(QuoteModel):
    """Approved roster outside ordinary hours and completed qualifying calls."""

    roster_evidence: str
    calls: int = Field(ge=0)
    ordinary_hour_quote_id: str | None = None
    boundary_hours: int | None = None

    def additional_hours(self, duration: timedelta) -> int:
        """Require an explicit interpretation where the printed bands overlap."""
        if duration > 3 * _BAND or bool(self.calls) != (
            self.ordinary_hour_quote_id is not None
        ):
            msg = "Limit counselling to 24 hours and supply a base quote only for calls"
            raise ValueError(msg)
        bands, remainder = divmod(duration, _BAND)
        if self.calls and not remainder and bands in (1, 2):
            if self.boundary_hours is None or self.boundary_hours not in (
                bands,
                bands + 1,
            ):
                msg = "Choose the counselling band at 8 or 16 hours"
                raise ValueError(msg)
            return self.boundary_hours
        if self.boundary_hours is not None:
            msg = "Unexpected counselling boundary choice"
            raise ValueError(msg)
        return bands + bool(remainder) if self.calls else 0


class NswOnCallPeriod(TimedExposure):
    """One complete reviewed on-call period or one directed meal break."""

    period_id: str
    kind: Literal["ordinary", "rostered_day_off", "meal_break"]
    quote_id: str
    rdo_agreement: str | None = None
    counselling: EmergencyCounselling | None = None

    @model_validator(mode="after")
    def check_alternatives(self) -> Self:
        """Keep the exception review and alternative payment explicit."""
        if (self.kind == "rostered_day_off") != (self.rdo_agreement is not None):
            msg = "Require an exception agreement only for a rostered day off"
            raise ValueError(msg)
        if self.kind == "meal_break" and self.counselling is not None:
            msg = "A directed meal break cannot carry a counselling roster"
            raise ValueError(msg)
        return self


class NswNursingOnCallRequest(QuoteModel):
    """One worker's reviewed Sydney calendar, leave exclusions and grouping."""

    mode: Literal["nsw_nursing_on_call"] = "nsw_nursing_on_call"
    periods: tuple[NswOnCallPeriod, ...] = Field(min_length=1)
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    roster_review: str
    eligibility_verified: bool
    history_complete: bool

    @model_validator(mode="after")
    def check_history(self) -> Self:
        """Prevent overlapping charges and repeated evidence identities."""
        if not self.history_complete or not self.eligibility_verified:
            msg = "Require complete reviewed history and eligibility"
            raise ValueError(msg)
        ordered = sorted(self.periods, key=lambda p: p.starts_at)
        if len({p.period_id.strip() for p in ordered}) != len(ordered) or any(
            b.starts_at < a.ends_at for a, b in pairwise(ordered)
        ):
            msg = "Require unique on-call periods without overlap"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NswNursingOnCallResult:
    """Retain the complete reviewed inputs beside separate exact charges."""

    request: NswNursingOnCallRequest
    prices: UnitQuoteResult


def _rate_year(day: date) -> int:
    return day.year - (day.month < _JULY)


def _charges(period: NswOnCallPeriod) -> list[tuple[str, str, str, int]]:
    duration = period.ends_at - period.starts_at
    component, unit = _COMPONENTS[period.kind]
    units = (
        1
        if unit == "break"
        else max(
            _MINIMUM,
            started_unit_count(
                duration // timedelta.resolution,
                _HOUR // timedelta.resolution,
            ),
        )
    )
    charges = [(period.quote_id, component, unit, units)]
    if period.counselling is not None:
        hours = period.counselling.additional_hours(duration)
        base = period.counselling.ordinary_hour_quote_id
        if base is not None:
            charges.append((base, "nsw-nursing-ordinary-hour", "hour", hours))
    return charges


def _quantities(
    request: NswNursingOnCallRequest,
    period: NswOnCallPeriod,
    quotes: dict[str, UnitQuote],
    known: date,
) -> list[QuoteQuantity]:
    first = period.starts_at.astimezone(_SYDNEY).date()
    last = (period.ends_at - timedelta.resolution).astimezone(_SYDNEY).date()
    if request.quantity_kind == "observed_use" and last > known:
        msg = "Observed availability exceeds the knowledge date"
        raise ValueError(msg)
    if _rate_year(first) != _rate_year(last) or _rate_year(first) not in (
        2025,
        2026,
        2027,
    ):
        msg = "Require one C10152 rate year for the whole period"
        raise ValueError(msg)
    rows: list[QuoteQuantity] = []
    for quote_id, component, unit, units in _charges(period):
        q = quotes.get(quote_id)
        if (
            q is None
            or (q.source_id, q.source_sha256, q.component, q.unit)
            != (_AWARD, _DIGEST, component, unit)
            or not q.starts_on <= first <= last < q.ends_on
            or _rate_year(q.starts_on) != _rate_year(q.ends_on - timedelta(days=1))
        ):
            msg = f"Require a single dated C10152 {component} quote per {unit}"
            raise ValueError(msg)
        rows.append(
            QuoteQuantity(
                quantity_id=f"{period.period_id}:{component}",
                quote_id=quote_id,
                unit=unit,
                quantity=Decimal(units),
                valued_on=first,
                quantity_kind=request.quantity_kind,
                basis=request.roster_review,
            ),
        )
    return rows


def price_nsw_nursing_on_call(
    release: UnitQuoteRelease,
    request: NswNursingOnCallRequest,
) -> NswNursingOnCallResult:
    """Price availability and counselling once, excluding actual call-outs."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NswNursingOnCallRequest.model_validate(request.model_dump())
    if release.jurisdiction != "NSW" or release.currency != "AUD":
        msg = "Require NSW prices in AUD"
        raise ValueError(msg)
    quotes = {q.quote_id: q for q in release.quotes}
    quantities = tuple(
        row
        for p in sorted(request.periods, key=lambda p: p.starts_at)
        for row in _quantities(request, p, quotes, release.as_known_on)
    )
    return NswNursingOnCallResult(request, price_units(release, quantities))
