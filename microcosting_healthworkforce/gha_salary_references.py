# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Export scoped salary references from the reviewed historical GHA snapshot."""

import json
import sys
from argparse import ArgumentParser
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from typing import Literal, NotRequired, TypedDict

from pydantic import TypeAdapter

from microcosting_healthworkforce.source_registry import SourceRecord, SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuote, UnitQuoteRelease

_MANIFEST = "2207538bb0ad171512bbf6d9ee6c826beafaf6d80053b729c60409d304245f8d"
_GHA_PATH = "outputs/workforce-entitlement-extension/20261105T235315019191Z"
_KNOWN_ON = date(2026, 11, 6)
_UNIT = {"annual": "year", "weekly": "week"}
# GHA public-evidence edition 23 recorded this retrieval before its reuse in v5.
_HPDO3_DIGEST = "4c75a431aa7b47f9f15ff99a8cecaae11824c7a03c6b63d1de4c4925266c62f0"
_REUSED_RETRIEVALS = {
    _HPDO3_DIGEST: "2026-11-05T21:51:44.046029+00:00",
}


class _Rate(TypedDict):
    rate_id: str
    jurisdiction: str
    instrument: str
    classification: str
    amount_aud: str
    basis: Literal["annual", "weekly"]
    effective_from: str
    qualified_through: str
    date_basis: Literal["calendar", "pay_period_start"]
    source_id: str
    source_file: str
    source_sha256: str
    pdf_page: int
    locator: str
    extraction: str
    additional_conditions: dict[str, str]
    potential_source_rows: tuple[int, ...]


class _Source(TypedDict):
    id: str
    status: str
    url: str
    retrieved_at: NotRequired[str]
    retrieved_utc: NotRequired[str]
    file: NotRequired[str]
    sha256: NotRequired[str]


class _Manifest(TypedDict):
    inputs: dict[str, str]


@dataclass(frozen=True)
class SalaryReference:
    """An exact published amount and the scope for its reference date."""

    release: UnitQuoteRelease
    date_basis: Literal["calendar", "pay_period_start"]
    conditions: dict[str, str]
    potential_workbook_rows: tuple[int, ...]


def _read_at_digest(path: Path, expected: str) -> bytes:
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        msg = f"Expected the reviewed bytes for {path.name}"
        raise ValueError(msg)
    return data


def _reference(rate: _Rate, source: _Source) -> SalaryReference:
    start = date.fromisoformat(rate["effective_from"])
    end = date.fromisoformat(rate["qualified_through"]) + timedelta(days=1)
    employer = f"Employer covered by {rate['instrument']}"
    classification = rate["classification"]
    conditions = {
        "employer_coverage": "confirmed for the declared scenario",
        "employment_basis": "ordinary_full_time",
        **rate["additional_conditions"],
    }
    retrieved_at = (
        source.get("retrieved_at")
        or source.get("retrieved_utc")
        or _REUSED_RETRIEVALS.get(rate["source_sha256"])
    )
    if retrieved_at is None:
        msg = f"No source retrieval date for {source['id']}"
        raise ValueError(msg)
    evidence = SourceRecord(
        source_id=source["id"],
        title=f"{rate['instrument']} published salary schedule",
        uri=source["url"],
        edition=f"{rate['instrument']} at {start.isoformat()}",
        jurisdiction=rate["jurisdiction"],
        kind="published_wage_reference",
        holding="held",
        authority="primary",
        applicability="verified",
        sha256=rate["source_sha256"],
        retrieved_at=datetime.fromisoformat(retrieved_at),
        effective_from=start,
        verified_through=end,
        employers=(employer,),
        classifications=(classification,),
        reason="The frozen GHA extraction verified this schedule and reference scope.",
    )
    scope = ", ".join(f"{key}={value}" for key, value in conditions.items())
    quote = UnitQuote(
        quote_id=rate["rate_id"],
        component="base_salary",
        unit=_UNIT[rate["basis"]],
        amount=Decimal(rate["amount_aud"]),
        starts_on=start,
        ends_on=end,
        known_from=_KNOWN_ON,
        source_id=evidence.source_id,
        source_sha256=rate["source_sha256"],
        citation=(
            f"PDF page {rate['pdf_page']}, {rate['locator']} ({rate['extraction']}). "
            f"Date basis {rate['date_basis']}. Scenario scope {scope}."
        ),
        status="accepted",
    )
    return SalaryReference(
        release=UnitQuoteRelease(
            release_id=f"gha-2026-11-06-v5/{quote.quote_id}",
            currency="AUD",
            as_known_on=_KNOWN_ON,
            jurisdiction=evidence.jurisdiction,
            employer=employer,
            classification=classification,
            sources=SourceRegistry(records=(evidence,)),
            quotes=(quote,),
        ),
        date_basis=rate["date_basis"],
        conditions=conditions,
        potential_workbook_rows=rate["potential_source_rows"],
    )


def load_salary_references(snapshot: Path) -> tuple[SalaryReference, ...]:
    """Read the frozen inputs and validate each referenced source document."""
    manifest = TypeAdapter(_Manifest).validate_json(
        _read_at_digest(snapshot / "manifest.json", _MANIFEST),
    )
    rate_file = "rates-input.json"
    source_file = "source-register.json"
    rates = TypeAdapter(tuple[_Rate, ...]).validate_json(
        _read_at_digest(
            snapshot / rate_file,
            manifest["inputs"][f"{_GHA_PATH}/{rate_file}"],
        ),
    )
    sources = {
        row["id"]: row
        for row in TypeAdapter(tuple[_Source, ...]).validate_json(
            _read_at_digest(
                snapshot / source_file,
                manifest["inputs"][f"{_GHA_PATH}/{source_file}"],
            ),
        )
    }
    held: set[str] = set()
    for rate in rates:
        source_id = rate["source_id"]
        source = sources[source_id]
        name = rate["source_file"]
        digest = rate["source_sha256"]
        if (
            source["status"] not in {"saved", "reused_saved"}
            or name != source.get("file")
            or name != Path(name).name
            or digest != source.get("sha256")
        ):
            msg = f"Missing or conflicting source for {rate['rate_id']}"
            raise ValueError(msg)
        if source_id not in held:
            _read_at_digest(snapshot / name, digest)
            held.add(source_id)
    return tuple(_reference(rate, sources[rate["source_id"]]) for rate in rates)


def main() -> None:
    """Emit the reviewed collection or a selected existing unit-quote release."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--rate-id", help="Emit one release by exact GHA rate ID")
    args = parser.parse_args()
    references = load_salary_references(args.snapshot)
    if args.rate_id is not None:
        for reference in references:
            if reference.release.quotes[0].quote_id == args.rate_id:
                sys.stdout.write(reference.release.model_dump_json(indent=2) + "\n")
                return
        parser.error(f"Unknown rate ID {args.rate_id}")
    payload = [
        {
            "release": reference.release.model_dump(mode="json"),
            "date_basis": reference.date_basis,
            "conditions": reference.conditions,
            "potential_workbook_rows": reference.potential_workbook_rows,
        }
        for reference in references
    ]
    sys.stdout.write(json.dumps(payload, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
