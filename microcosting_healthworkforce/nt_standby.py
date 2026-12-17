# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Shared standby calculation for NTPS Schedule 3 cl 14 and AHP cl 63."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from itertools import pairwise
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, model_validator

from microcosting_healthworkforce.recall_windows import uncovered_intervals
from microcosting_healthworkforce.started_units import ExposureInterval, TimedExposure
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_DARWIN = ZoneInfo("Australia/Darwin")
_HEALTH_SHA = "893ac4e32e5078581d40dca32bfa438efcedf2ebfb943c3e9f4fa24ec55616ec"
_AHP_SHA = "17b61be4eb2ff28f6484c22a40fbbc74d843de9e817754fbf22da5faa3a726e3"
_EDITIONS = {
    "nt-general-2025-2029-schedule-3-health": (_HEALTH_SHA, (2205, 2250, 2280)),
    "nt-ahp-2025-2029-approved-agreement": (_AHP_SHA, (2280,)),
}


class NTStandbyRequest(QuoteModel):
    """One fully eligible period with a reviewed hourly basis and payment history."""

    mode: Literal["nt_health_standby"]
    source_id: Literal[
        "nt-general-2025-2029-schedule-3-health",
        "nt-ahp-2025-2029-approved-agreement",
    ]
    normal_start: AwareDatetime
    last_start: AwareDatetime
    standby: TimedExposure
    other_paid_periods: tuple[ExposureInterval, ...]
    eligibility_verified: bool
    paid_history_complete: bool
    full_time_minutes_per_week: int | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    ceiling_evidence: str
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    basis: str

    @property
    def anchor(self) -> datetime:
        """Use the later normal or actual ordinary-duty commencement."""
        return max(self.normal_start.astimezone(UTC), self.last_start.astimezone(UTC))

    @property
    def price_unit(self) -> Literal["hour", "year"]:
        """Annual pricing requires an explicit full-time week."""
        return "hour" if self.full_time_minutes_per_week is None else "year"

    @model_validator(mode="after")
    def check_window(self) -> Self:
        """Do not extrapolate another day's ordinary-duty start."""
        minutes = self.full_time_minutes_per_week
        _, allowed = _EDITIONS[self.source_id]
        if minutes is not None and minutes not in allowed:
            msg = "Unsupported full-time week for the selected standby agreement"
            raise ValueError(msg)
        if not self.eligibility_verified or not self.paid_history_complete:
            msg = "Standby requires verified eligibility and complete payment history"
            raise ValueError(msg)
        if (
            self.standby.starts_at < self.anchor
            or self.standby.ends_at > self.anchor + timedelta(days=1)
        ):
            msg = "Standby must be within one reviewed 24-hour window"
            raise ValueError(msg)
        if len({p.interval_id.strip() for p in self.other_paid_periods}) != len(
            self.other_paid_periods,
        ):
            msg = "Duplicate paid period identity"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class NTStandbyResult:
    """Keep the original evidence and one eligible interval per price row."""

    request: NTStandbyRequest
    periods: tuple[TimedExposure, ...]
    prices: UnitQuoteResult


def _rate(release: UnitQuoteRelease, request: NTStandbyRequest, day: date) -> UnitQuote:
    rule = release.sources.require_applicable(
        request.source_id,
        day,
        release.jurisdiction,
        release.employer,
        release.classification,
    )
    rule.require_published_by(release.as_known_on).require_retrieved_by(
        release.as_known_on,
    )
    expected_hash, _ = _EDITIONS[request.source_id]
    if rule.sha256 != expected_hash:
        msg = "Standby requires the reviewed agreement edition"
        raise ValueError(msg)
    for quote in release.quotes:
        if (
            quote.component == "nt-standby-ordinary"
            and quote.unit == request.price_unit
            and quote.starts_on <= day < quote.ends_on
        ):
            return quote
    expected = "annual" if request.price_unit == "year" else "hourly"
    msg = f"Missing reviewed {expected} standby basis for the duty date"
    raise ValueError(msg)


def price_nt_standby(
    release: UnitQuoteRelease,
    request: NTStandbyRequest,
) -> NTStandbyResult:
    """Price net time using a reviewed ordinary basis adjusted for the ceiling."""
    request = NTStandbyRequest.model_validate(request.model_dump())
    release = UnitQuoteRelease.model_validate(release.model_dump())
    if release.jurisdiction != "NT" or release.currency != "AUD":
        msg = "Standby requires an NT release in AUD"
        raise ValueError(msg)
    start, end = request.standby.starts_at, request.standby.ends_at
    change = request.anchor + timedelta(hours=14)
    first = start.astimezone(_DARWIN).date()
    tomorrow = first + timedelta(days=1)
    midnight = datetime.combine(tomorrow, time.min, _DARWIN).astimezone(UTC)
    # Check both dates even when other payments cover the entire interval.
    rates = {first: _rate(release, request, first)}
    if end > midnight:
        rates[tomorrow] = _rate(release, request, tomorrow)

    # Both agreements use 12/313 of an annual rate per fortnight.
    minutes = request.full_time_minutes_per_week
    units_per_hour = (
        Fraction(1) if minutes is None else Fraction(12 * 60, 313 * 2 * minutes)
    )
    covered = sorted((p.starts_at, p.ends_at) for p in request.other_paid_periods)
    periods: list[TimedExposure] = []
    quantities: list[QuoteQuantity] = []
    for left, right in uncovered_intervals(start, end, covered):
        cuts = sorted(t for t in {change, midnight} if left < t < right)
        for a, b in pairwise((left, *cuts, right)):
            day = a.astimezone(_DARWIN).date()
            periods.append(TimedExposure(starts_at=a, ends_at=b))
            hours = Fraction((b - a) // timedelta(microseconds=1), 3_600_000_000)
            # Half ordinary pay on three quarters or one quarter of eligible time.
            quantities.append(
                QuoteQuantity(
                    quantity_id=f"standby-{len(periods)}",
                    quote_id=rates[day].quote_id,
                    unit=request.price_unit,
                    quantity=hours
                    * units_per_hour
                    * Fraction(3 if a < change else 1, 8),
                    valued_on=day,
                    quantity_kind=request.quantity_kind,
                    basis=request.basis,
                ),
            )
    return NTStandbyResult(
        request,
        tuple(periods),
        price_units(release, tuple(quantities)),
    )
