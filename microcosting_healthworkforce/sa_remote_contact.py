# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Calculate the signed 2022 SA Consultant remote-call contact additions."""

from dataclasses import dataclass
from datetime import UTC, timedelta
from decimal import Decimal
from fractions import Fraction
from itertools import pairwise
from typing import Literal, Self
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, model_validator

from microcosting_healthworkforce.started_units import ExposureInterval, TimedExposure
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_AGREEMENT_SHA256 = "13912dc0b0198c72e8a91420ca058abac4dd547a608b220b0417ecea65b8c530"
_SCHEDULE_4_1_AMOUNTS = (Decimal("19.24"), Decimal("32.07"))
_QUARTER_HOUR = timedelta(minutes=15)
_TELEMEDICINE_THRESHOLD = timedelta(minutes=30)
_FREE_CALLS = 3


class TelephoneCall(QuoteModel):
    """One call in the qualifying roster, with its reviewed recall outcome."""

    call_id: str
    received_at: AwareDatetime
    led_to_recall: bool


class SaRemoteContactRequest(TimedExposure):
    """A complete reviewed on-call period and its explicit hourly quote choices."""

    mode: Literal["sa_remote_contact"] = "sa_remote_contact"
    period_id: str
    roster_kind: Literal["remote_call", "immediate_call"]
    eligibility_verified: bool
    history_complete: bool
    hourly_basis_quote_id: str
    schedule_4_1_quote_id: str
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    basis: str
    calls: tuple[TelephoneCall, ...]
    telemedicine: tuple[ExposureInterval, ...]

    @model_validator(mode="after")
    def valid_roster(self) -> Self:
        """Require eligible, complete and nonduplicated inputs for one roster."""
        if not self.eligibility_verified or not self.history_complete:
            msg = "Contact costing requires verified eligibility and complete history"
            raise ValueError(msg)
        if self.hourly_basis_quote_id == self.schedule_4_1_quote_id:
            msg = "Supply distinct hourly basis and Schedule 4.1 quotes"
            raise ValueError(msg)
        identities = [call.call_id for call in self.calls]
        identities.extend(work.interval_id for work in self.telemedicine)
        if len(set(identities)) != len(identities):
            msg = "Remote contact and work identities must be unique"
            raise ValueError(msg)
        if any(
            not self.starts_at <= call.received_at.astimezone(UTC) < self.ends_at
            for call in self.calls
        ):
            msg = "Telephone calls must fall inside the on-call roster"
            raise ValueError(msg)
        ordered = sorted(self.telemedicine, key=lambda work: work.starts_at)
        if any(
            work.starts_at < self.starts_at or work.ends_at > self.ends_at
            for work in ordered
        ) or any(left.ends_at > right.starts_at for left, right in pairwise(ordered)):
            msg = "Telemedicine work must be inside the roster with disjoint intervals"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class SaRemoteContactResult:
    """Retain original contact evidence, quantities and both price components."""

    request: SaRemoteContactRequest
    qualifying_calls: int
    payable_calls: int
    worked_telemedicine_hours: Fraction
    payable_telemedicine_hours: Fraction
    additions: UnitQuoteResult
    rule_id: Literal["sa_smoea_2022_clause_40_v1"] = "sa_smoea_2022_clause_40_v1"


def price_sa_remote_contacts(
    release: UnitQuoteRelease,
    request: SaRemoteContactRequest,
) -> SaRemoteContactResult:
    """Price clause 40 additions using the supplied applicable hourly basis."""
    request = SaRemoteContactRequest.model_validate(request.model_dump())
    if release.jurisdiction != "SA" or release.currency != "AUD":
        msg = "Remote contact additions require a South Australian AUD release"
        raise ValueError(msg)
    zone = ZoneInfo("Australia/Adelaide")
    valued_on = request.starts_at.astimezone(zone).date()
    last_date = (request.ends_at - timedelta.resolution).astimezone(zone).date()

    qualifying_calls = sum(not call.led_to_recall for call in request.calls)
    payable_calls = max(qualifying_calls - _FREE_CALLS, 0)
    worked = sum(
        (work.ends_at - work.starts_at for work in request.telemedicine),
        timedelta(),
    )
    worked_hours = Fraction(worked // timedelta.resolution, 3_600_000_000)
    eligible_work = worked >= _TELEMEDICINE_THRESHOLD
    if eligible_work and worked % _QUARTER_HOUR:
        msg = "Non-quarter-hour eligible work requires a separately reviewed allocation"
        raise ValueError(msg)
    payable_hours = worked_hours if eligible_work else Fraction(0)

    quantities = tuple(
        QuoteQuantity(
            quantity_id=f"{group}-{basis}",
            quote_id=quote_id,
            unit="hour",
            quantity=quantity,
            valued_on=valued_on,
            quantity_kind=request.quantity_kind,
            basis=request.basis,
        )
        for group, hours in (
            ("telephone", Fraction(payable_calls, 4)),
            ("telemedicine", payable_hours),
        )
        for basis, quote_id, quantity in (
            ("hourly-basis", request.hourly_basis_quote_id, hours / 2),
            ("schedule-4.1", request.schedule_4_1_quote_id, hours),
        )
    )
    priced = price_units(release, quantities)
    if any(row.quote.ends_on <= last_date for row in priced.rows):
        msg = "Use reviewed dated allocations when a quote changes during the roster"
        raise ValueError(msg)
    schedule_4_1 = next(
        row.quote
        for row in priced.rows
        if row.quote.quote_id == request.schedule_4_1_quote_id
    )
    if (
        schedule_4_1.source_sha256 != _AGREEMENT_SHA256
        or schedule_4_1.amount not in _SCHEDULE_4_1_AMOUNTS
    ):
        msg = "Use the held 2022 agreement and an applicable Schedule 4.1 rate"
        raise ValueError(msg)
    return SaRemoteContactResult(
        request,
        qualifying_calls,
        payable_calls,
        worked_hours,
        payable_hours,
        priced,
    )
