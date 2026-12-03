# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price explicit quantities and reviewed unit-quote selections."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal, Self
lazy from datetime import date

from pydantic import Field, TypeAdapter, model_validator

from microcosting_healthworkforce.advancement_effective import (
    Eb12ExperienceCase,
    Eb12ExperienceResult,
    Eb12ExperienceRule,
    price_eb12_experience,
)
from microcosting_healthworkforce.highest_quotes import (
    HighestQuoteCase,
    HighestQuoteResult,
    HighestQuoteRule,
    price_highest_quotes,
)
from microcosting_healthworkforce.nt_rural_retention import (
    NTRuralRetentionRequest,
    NTRuralRetentionResult,
    price_nt_rural_retention,
)
from microcosting_healthworkforce.nt_specialist_callback import (
    NTCallbackRequest,
    NTCallbackResult,
    price_nt_specialist_callback,
)
from microcosting_healthworkforce.sa_remote_contact import (
    SaRemoteContactRequest,
    SaRemoteContactResult,
    price_sa_remote_contacts,
)
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)


class QuoteSnapshotRequest(QuoteModel):
    """An explicit common valuation date and nonempty unit-matched quantities."""

    mode: Literal["snapshot"]
    as_of: date
    quantities: tuple[QuoteQuantity, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def common_date(self) -> Self:
        """Snapshot quantities must all use the requested valuation date."""
        if any(q.valued_on != self.as_of for q in self.quantities):
            msg = "Every snapshot quantity must use the selected as_of date"
            raise ValueError(msg)
        return self


class QuoteEventsRequest(QuoteModel):
    """Already allocated dated quantities, with no inferred duration or split."""

    mode: Literal["events"]
    quantities: tuple[QuoteQuantity, ...] = Field(min_length=1)


class QuoteHighestRequest(QuoteModel):
    """Reviewed comparable alternatives for one or more explicit windows."""

    mode: Literal["highest"]
    rule: HighestQuoteRule
    cases: tuple[HighestQuoteCase, ...] = Field(min_length=1)


class QuoteEb12ExperienceRequest(QuoteModel):
    """Reviewed dated quantities and service for one EB12 appointment."""

    mode: Literal["eb12_experience"]
    rule: Eb12ExperienceRule
    cases: tuple[Eb12ExperienceCase, ...] = Field(min_length=1)


type QuoteRequest = Annotated[
    QuoteSnapshotRequest
    | QuoteEventsRequest
    | QuoteHighestRequest
    | QuoteEb12ExperienceRequest
    | SaRemoteContactRequest
    | NTRuralRetentionRequest
    | NTCallbackRequest,
    Field(discriminator="mode"),
]


@dataclass(frozen=True)
class UnitQuoteRun:
    """Explicit mode/date and exact request-byte hash beside the shared ledger."""

    schema_version: Literal[1]
    mode: Literal["snapshot", "events"]
    as_of: date | None
    request_sha256: str
    result: UnitQuoteResult


@dataclass(frozen=True)
class HighestQuoteRun:
    """The input-byte identity and complete highest-comparison result."""

    schema_version: Literal[1]
    mode: Literal["highest"]
    as_of: None
    request_sha256: str
    result: HighestQuoteResult


@dataclass(frozen=True)
class SaRemoteContactRun:
    """Keep the exact request-byte identity beside the contact addition ledger."""

    schema_version: Literal[1]
    mode: Literal["sa_remote_contact"]
    as_of: None
    request_sha256: str
    result: SaRemoteContactResult


@dataclass(frozen=True)
class Eb12ExperienceRun:
    """Retain the request-byte identity with the complete progression ledger."""

    schema_version: Literal[1]
    mode: Literal["eb12_experience"]
    as_of: None
    request_sha256: str
    result: Eb12ExperienceResult


@dataclass(frozen=True)
class NTRuralRetentionRun:
    """Keep the exact request identity with the assessed retention payments."""

    schema_version: Literal[1]
    mode: Literal["nt_rural_retention"]
    as_of: None
    request_sha256: str
    result: NTRuralRetentionResult


@dataclass(frozen=True)
class NTCallbackRun:
    """Keep the exact request identity and assessed callback payment."""

    schema_version: Literal[1]
    mode: Literal["nt_specialist_callback"]
    as_of: None
    request_sha256: str
    result: NTCallbackResult


def main(argv: list[str] | None = None) -> int:
    """Validate a request, call the selected calculator and create one new output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    release_bytes = args.release.read_bytes()
    request_bytes = args.request.read_bytes()
    try:
        release = UnitQuoteRelease.model_validate_json(release_bytes)
        request = TypeAdapter(QuoteRequest).validate_json(request_bytes)
        request_sha256 = sha256(request_bytes).hexdigest()
        if isinstance(request, QuoteHighestRequest):
            highest = HighestQuoteRun(
                1,
                request.mode,
                None,
                request_sha256,
                price_highest_quotes(request.rule, release, request.cases),
            )
            output_bytes = TypeAdapter(HighestQuoteRun).dump_json(highest, indent=2)
        elif isinstance(request, QuoteEb12ExperienceRequest):
            experience = Eb12ExperienceRun(
                1,
                request.mode,
                None,
                request_sha256,
                price_eb12_experience(release, request.rule, request.cases),
            )
            output_bytes = TypeAdapter(Eb12ExperienceRun).dump_json(
                experience,
                indent=2,
            )
        elif isinstance(request, NTCallbackRequest):
            callback = NTCallbackRun(
                1,
                request.mode,
                None,
                request_sha256,
                price_nt_specialist_callback(release, request),
            )
            output_bytes = TypeAdapter(NTCallbackRun).dump_json(callback, indent=2)
        elif isinstance(request, NTRuralRetentionRequest):
            retention = NTRuralRetentionRun(
                1,
                request.mode,
                None,
                request_sha256,
                price_nt_rural_retention(release, request),
            )
            output_bytes = TypeAdapter(NTRuralRetentionRun).dump_json(
                retention,
                indent=2,
            )
        elif isinstance(request, SaRemoteContactRequest):
            contacts = SaRemoteContactRun(
                1,
                request.mode,
                None,
                request_sha256,
                price_sa_remote_contacts(release, request),
            )
            output_bytes = TypeAdapter(SaRemoteContactRun).dump_json(contacts, indent=2)
        else:
            run = UnitQuoteRun(
                1,
                request.mode,
                request.as_of if isinstance(request, QuoteSnapshotRequest) else None,
                request_sha256,
                price_units(release, request.quantities),
            )
            output_bytes = TypeAdapter(UnitQuoteRun).dump_json(run, indent=2)
    except ValueError as error:
        parser.error(str(error))
    output_bytes += b"\n"
    with args.output.open("xb") as output:
        output.write(output_bytes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
