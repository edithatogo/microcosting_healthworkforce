# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Bind reviewed candidate conditions to an accepted costing release."""

import json
from hashlib import sha256
from typing import Annotated, Literal, Self
lazy from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator

from microcosting_healthworkforce.condition_history import ReleasePin, release_sha256
from microcosting_healthworkforce.conditions import (
    Condition,
    ConditionRelease,
    OptionalEmploymentBasis,
    WorkbookConditionOrigin,
)
lazy from microcosting_healthworkforce.source_registry import SourceRegistry


class PublishedWageCandidate(BaseModel):
    """One published salary row awaiting appointment and pay-period review."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    candidate_id: str = Field(pattern=r"\S")
    classification: str = Field(pattern=r"\S")
    source_id: str = Field(pattern=r"\S")
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    citation: str = Field(pattern=r"\S")
    trigger_on: date
    date_basis: Literal["first_full_pay_period"]
    last_published_day: date | None = None
    amounts_aud: dict[
        Literal["year", "week", "hour"],
        Annotated[str, Field(pattern=r"^[0-9]+(?:\.[0-9]+)?$")],
    ] = Field(min_length=1)

    @model_validator(mode="after")
    def valid_published_dates(self) -> Self:
        """Require a stated last day to follow or equal the schedule trigger."""
        if (
            self.last_published_day is not None
            and self.last_published_day < self.trigger_on
        ):
            msg = "Published wage table ends before its trigger"
            raise ValueError(msg)
        return self


class PublishedOrdinaryHours(BaseModel):
    """One published weekly-hours basis shared by scoped wage rows."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    source_id: str = Field(pattern=r"\S")
    wage_candidate_ids: tuple[str, ...] = Field(min_length=1)
    minutes_per_week: int = Field(gt=0)
    basis: Literal["full_time_ordinary", "nes_reference"]
    citation: str = Field(pattern=r"\S")
    scope: str = Field(pattern=r"\S")


class PublishedWageCandidates(BaseModel):
    """Exact amounts, pay-period triggers and any published ordinary-hours bases."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    status: Literal["candidate"] = "candidate"
    records: tuple[PublishedWageCandidate, ...] = Field(min_length=1)
    ordinary_hours: tuple[PublishedOrdinaryHours, ...] = Field(
        default=(),
        exclude_if=lambda hours: not hours,
    )

    @model_validator(mode="after")
    def check_hours_links(self) -> Self:
        """Keep each hours observation tied to wage rows from the same edition."""
        row_sources = {item.candidate_id: item.source_id for item in self.records}
        linked: set[str] = set()
        for hours in self.ordinary_hours:
            for wage_id in hours.wage_candidate_ids:
                if wage_id in linked or row_sources.get(wage_id) != hours.source_id:
                    msg = "Expected a distinct wage row with its own source"
                    raise ValueError(msg)
                linked.add(wage_id)
        return self

    def check_sources(self, sources: SourceRegistry) -> None:
        """Verify distinct row identities and each held primary edition."""
        identities = {item.candidate_id.casefold() for item in self.records}
        if len(identities) != len(self.records):
            msg = "Published wage candidate identities must be unique"
            raise ValueError(msg)
        registry = {record.source_id: record for record in sources.records}
        for item in self.records:
            source = registry.get(item.source_id)
            if (
                source is None
                or source.holding != "held"
                or source.authority != "primary"
                or source.sha256 != item.source_sha256
            ):
                msg = "Published wage candidate requires its held primary source"
                raise ValueError(msg)


class CandidateGap(BaseModel):
    """Retain a condition that still lacks a scoped and typed value."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    condition_id: str = Field(pattern=r"\S")
    component: str = Field(pattern=r"\S")
    evidence: str = Field(pattern=r"\S")
    reason: str = Field(pattern=r"\S")
    workbook_origin: WorkbookConditionOrigin | None = None


class ConditionCandidateSet(BaseModel):
    """One versioned intake with source-linked values and unresolved gaps."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    candidate_id: str = Field(pattern=r"\S")
    method_id: Literal["annual_salary_components_v1"] = "annual_salary_components_v1"
    jurisdiction: str = Field(pattern=r"\S")
    employer: str | None = Field(default=None, pattern=r"\S")
    classification: str | None = Field(default=None, pattern=r"\S")
    sources: SourceRegistry
    conditions: tuple[Condition, ...]
    gaps: tuple[CandidateGap, ...] = ()
    employment_basis: OptionalEmploymentBasis = None

    @model_validator(mode="after")
    def validate_intake(self) -> Self:
        """Keep source identity and unresolved gaps explicit in the draft."""
        identities = [item.condition_id for item in (*self.conditions, *self.gaps)]
        if len(set(identities)) != len(identities):
            msg = "Candidate condition identities must be unique"
            raise ValueError(msg)
        hashes = {record.source_id: record.sha256 for record in self.sources.records}
        for item in self.conditions:
            if item.status != "candidate":
                msg = "Condition intake requires candidate status"
                raise ValueError(msg)
            if hashes.get(item.source_id) != item.source_sha256:
                msg = "Candidate value requires its declared held source hash"
                raise ValueError(msg)
        return self

    def sha256(self) -> str:
        """Fingerprint values, gaps and intake metadata together."""
        content = json.dumps(
            self.model_dump(mode="json"),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        return sha256(content.encode("utf-8")).hexdigest()


class CandidateDecision(BaseModel):
    """An explicit disposition and its review evidence."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    condition_id: str = Field(pattern=r"\S")
    accepted: bool
    evidence: str = Field(pattern=r"\S")


class CandidateReview(BaseModel):
    """Bind all review decisions to a candidate fingerprint and release identity."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    schema_version: Literal[1] = 1
    candidate_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    release_id: str = Field(pattern=r"\S")
    knowledge_date: date
    decisions: tuple[CandidateDecision, ...]


def build_condition_subset(
    candidates: ConditionCandidateSet,
    review: CandidateReview,
) -> tuple[ConditionRelease, ReleasePin]:
    """Build a replayable release using the existing source and overlap checks."""
    candidates = ConditionCandidateSet.model_validate(candidates.model_dump())
    review = CandidateReview.model_validate(review.model_dump())
    if review.candidate_sha256 != candidates.sha256():
        msg = "Review candidate hash does not match the intake"
        raise ValueError(msg)
    by_id = {decision.condition_id: decision for decision in review.decisions}
    expected = {
        item.condition_id for item in (*candidates.conditions, *candidates.gaps)
    }
    if by_id.keys() != expected or len(by_id) != len(review.decisions):
        msg = "Each candidate and gap requires exactly one review decision"
        raise ValueError(msg)
    if any(by_id[gap.condition_id].accepted for gap in candidates.gaps):
        msg = "Cannot accept an unresolved condition gap"
        raise ValueError(msg)
    if candidates.employer is None or candidates.classification is None:
        msg = "An accepted release requires an explicit employer and classification"
        raise ValueError(msg)
    conditions = tuple(
        Condition.model_validate(item.model_dump() | {"status": "accepted"})
        for item in candidates.conditions
        if by_id[item.condition_id].accepted
    )
    if not conditions:
        msg = "A condition release requires at least one accepted record"
        raise ValueError(msg)
    release = ConditionRelease(
        release_id=review.release_id,
        method_id=candidates.method_id,
        jurisdiction=candidates.jurisdiction,
        employer=candidates.employer,
        classification=candidates.classification,
        as_known_at=review.knowledge_date,
        sources=candidates.sources,
        conditions=conditions,
        employment_basis=candidates.employment_basis,
    )
    return release, ReleasePin(
        release_id=release.release_id,
        release_sha256=release_sha256(release),
        knowledge_date=review.knowledge_date,
    )
