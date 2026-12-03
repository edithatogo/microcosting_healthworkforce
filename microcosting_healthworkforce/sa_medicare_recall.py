# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price reviewed procedural item terms for an SA immediate-recall election."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal, cast
lazy from datetime import date

from pydantic import Field

from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)
lazy from microcosting_healthworkforce.source_registry import SourceRecord

_AGREEMENT_SHA256 = "13912dc0b0198c72e8a91420ca058abac4dd547a608b220b0417ecea65b8c530"
_ITEM_FACTORS = (Fraction(13, 10), Fraction(39, 40), Fraction(39, 40))


class SaMedicareItem(QuoteModel):
    """One explicitly ordered, reviewed item and its selected payment quote."""

    item_id: str
    quote_id: str


class SaMedicareRecallRequest(QuoteModel):
    """One reviewed procedural recall with at most three specified items."""

    mode: Literal["sa_medicare_recall"] = "sa_medicare_recall"
    agreement_source_id: str
    recall_id: str
    valued_on: date
    evidence_known_on: date
    immediate_call_verified: bool
    recall_authorised: bool
    medicare_election_verified: bool
    items_and_order_verified: bool
    items: tuple[SaMedicareItem, ...] = Field(min_length=1, max_length=3)
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    basis: str


@dataclass(frozen=True)
class SaMedicareRecallResult:
    """Keep actual item quantities separate from the agreement's factors."""

    request: SaMedicareRecallRequest
    agreement: SourceRecord
    base_prices: UnitQuoteResult
    item_factors: tuple[Fraction, ...]
    item_amounts: tuple[Fraction, ...]
    item_terms_total: Fraction
    rule_id: Literal["sa_smoea_2022_clause_38_4_1_v1"] = (
        "sa_smoea_2022_clause_38_4_1_v1"
    )


def price_sa_medicare_recall(
    release: UnitQuoteRelease,
    request: SaMedicareRecallRequest,
) -> SaMedicareRecallResult:
    """Apply the three specified item terms, without inferring total payroll."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    values = dict(request)
    items = values.get("items")
    if isinstance(items, tuple):
        validated_items = cast("tuple[object, ...]", items)
        values["items"] = tuple(
            dict(item) if isinstance(item, SaMedicareItem) else item
            for item in validated_items
        )
    request = SaMedicareRecallRequest.model_validate(values)
    if release.jurisdiction != "SA" or release.currency != "AUD":
        msg = "SA procedural recall terms require a South Australian AUD release"
        raise ValueError(msg)
    if not all(
        (
            request.immediate_call_verified,
            request.recall_authorised,
            request.medicare_election_verified,
            request.items_and_order_verified,
        ),
    ):
        msg = "Procedural recall requires reviewed designation, election and items"
        raise ValueError(msg)
    if request.evidence_known_on > release.as_known_on:
        msg = "Recall evidence exceeds the release knowledge cutoff"
        raise ValueError(msg)
    if (
        request.quantity_kind == "observed_use"
        and request.evidence_known_on < request.valued_on
    ):
        msg = "Recall evidence predates the observed use"
        raise ValueError(msg)
    if len({item.item_id for item in request.items}) != len(request.items):
        msg = "Procedural recall item identities must be unique"
        raise ValueError(msg)

    agreement = release.sources.require_applicable(
        request.agreement_source_id,
        request.valued_on,
        release.jurisdiction,
        release.employer,
        release.classification,
    ).require_published_by(release.as_known_on)
    agreement.require_retrieved_by(release.as_known_on)
    if agreement.sha256 != _AGREEMENT_SHA256:
        msg = "Use the held 2022 SA medical agreement for this recall rule"
        raise ValueError(msg)

    quantities = tuple(
        QuoteQuantity(
            quantity_id=item.item_id,
            quote_id=item.quote_id,
            unit="item",
            quantity=Fraction(1),
            valued_on=request.valued_on,
            quantity_kind=request.quantity_kind,
            basis=request.basis,
        )
        for item in request.items
    )
    prices = price_units(release, quantities)
    factors = _ITEM_FACTORS[: len(prices.rows)]
    amounts = tuple(
        row.cost * factor for row, factor in zip(prices.rows, factors, strict=True)
    )
    return SaMedicareRecallResult(
        request,
        agreement,
        prices,
        factors,
        amounts,
        sum(amounts, Fraction(0)),
    )
