# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price reviewed SA Consultant private-vehicle recall travel."""

from dataclasses import dataclass
from typing import Literal
lazy from datetime import date

from pydantic import Field

from microcosting_healthworkforce.unit_quotes import (
    NonnegativeQuantity,
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)
lazy from microcosting_healthworkforce.source_registry import SourceRecord

_AGREEMENT_SHA256 = "13912dc0b0198c72e8a91420ca058abac4dd547a608b220b0417ecea65b8c530"


class SaDeemedRecallDistance(QuoteModel):
    """Reviewed election and its conditions for the mutually deemed round trip."""

    round_trip_km: NonnegativeQuantity
    employer_notified: bool
    mutually_agreed: bool
    worker_elected: bool
    vehicle_declared: bool
    left_site_when_recalled: bool


class SaRecallVehicleCase(QuoteModel):
    """One reviewed private-vehicle journey, with known actual or deemed distance."""

    case_id: str
    valued_on: date
    rate_quote_id: str
    actual_shortest_km: NonnegativeQuantity | None
    deemed: SaDeemedRecallDistance | None
    recall_eligibility_verified: bool
    private_vehicle_used: bool
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    evidence_known_on: date
    basis: str


class SaRecallVehicleRequest(QuoteModel):
    """A source-selected batch of private-vehicle recall journeys."""

    mode: Literal["sa_recall_vehicle"] = "sa_recall_vehicle"
    agreement_source_id: str
    cases: tuple[SaRecallVehicleCase, ...] = Field(min_length=1)


@dataclass(frozen=True)
class SaRecallVehicleResult:
    """Retain the decision inputs, applicable agreement and exact price ledger."""

    request: SaRecallVehicleRequest
    agreement: SourceRecord
    distance_bases: tuple[Literal["actual_shortest", "deemed"], ...]
    prices: UnitQuoteResult
    rule_id: Literal["sa_smoea_2022_clause_39_1_1_v1"] = (
        "sa_smoea_2022_clause_39_1_1_v1"
    )


def _case_input(case: SaRecallVehicleCase) -> dict[str, object]:
    """Revalidate copied cases without converting exact fractional quantities."""
    values = dict(case)
    deemed = values.get("deemed")
    if isinstance(deemed, SaDeemedRecallDistance):
        values["deemed"] = dict(deemed)
    return values


def price_sa_recall_vehicle(
    release: UnitQuoteRelease,
    request: SaRecallVehicleRequest,
) -> SaRecallVehicleResult:
    """Select reviewed distances and price them with explicit dated km quotes."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = SaRecallVehicleRequest.model_validate(
        dict(
            request,
            cases=tuple(_case_input(case) for case in request.cases),
        ),
    )
    if release.jurisdiction != "SA" or release.currency != "AUD":
        msg = "SA recall vehicle travel requires a South Australian AUD release"
        raise ValueError(msg)
    agreement = release.sources.require_applicable(
        request.agreement_source_id,
        request.cases[0].valued_on,
        release.jurisdiction,
        release.employer,
        release.classification,
    ).require_published_by(release.as_known_on)
    agreement.require_retrieved_by(release.as_known_on)
    if agreement.sha256 != _AGREEMENT_SHA256:
        msg = "Use the held 2022 SA medical agreement for this recall rule"
        raise ValueError(msg)

    bases: list[Literal["actual_shortest", "deemed"]] = []
    quantities: list[QuoteQuantity] = []
    for case in request.cases:
        if not case.recall_eligibility_verified or not case.private_vehicle_used:
            msg = "Each claim requires reviewed recall and private vehicle use"
            raise ValueError(msg)
        if case.evidence_known_on > release.as_known_on:
            msg = "Journey evidence exceeds the release knowledge cutoff"
            raise ValueError(msg)
        if (
            case.quantity_kind == "observed_use"
            and case.evidence_known_on < case.valued_on
        ):
            msg = "Journey evidence predates the observed journey"
            raise ValueError(msg)
        release.sources.require_applicable(
            request.agreement_source_id,
            case.valued_on,
            release.jurisdiction,
            release.employer,
            release.classification,
        )
        deemed = case.deemed
        applies = deemed is not None and all(
            (
                deemed.employer_notified,
                deemed.mutually_agreed,
                deemed.worker_elected,
                deemed.vehicle_declared,
                deemed.left_site_when_recalled,
            ),
        )
        if applies and deemed is not None:
            distance = deemed.round_trip_km
            selected: Literal["actual_shortest", "deemed"] = "deemed"
        else:
            if case.actual_shortest_km is None:
                msg = "An actual shortest practical distance is required"
                raise ValueError(msg)
            distance = case.actual_shortest_km
            selected = "actual_shortest"
        bases.append(selected)
        quantities.append(
            QuoteQuantity(
                quantity_id=case.case_id,
                quote_id=case.rate_quote_id,
                unit="km",
                quantity=distance,
                valued_on=case.valued_on,
                quantity_kind=case.quantity_kind,
                basis=case.basis,
            ),
        )
    return SaRecallVehicleResult(
        request,
        agreement,
        tuple(bases),
        price_units(release, tuple(quantities)),
    )
