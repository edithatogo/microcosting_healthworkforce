# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay a narrow, source-checked NT exemplary-practice reference.

The selected quantity and eligibility declarations are synthetic. A published
annual quote is not a payroll payment, an individual entitlement or a forecast.
"""

import argparse
import json
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo

from microcosting_healthworkforce.exclusive_quotes import (
    ExclusiveQuoteAllocation,
    ExclusiveQuoteRule,
    price_exclusive_quotes,
)
from microcosting_healthworkforce.source_registry import SourceRecord, SourceRegistry
from microcosting_healthworkforce.unit_quotes import (
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    price_units,
)

SOURCE_SHA256 = "17b61be4eb2ff28f6484c22a40fbbc74d843de9e817754fbf22da5faa3a726e3"
SOURCE_URI = (
    "https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1604663/"
    "northern-territory-public-sector-aboriginal-health-practitioner-2025-2029-"
    "enterprise-agreement.PDF"
)
SOURCE_ID = "nt-ahp-ae532390"
EMPLOYER = "Northern Territory Commissioner for Public Employment"
REFERENCE_DAY = date(2026, 8, 13)
REFERENCE_END = date(2026, 8, 14)
KNOWN_ON = date(2026, 12, 1)
SOURCE_CAPTURED = datetime.fromisoformat("2026-12-01T00:19:20+10:00")
SYNTHETIC_EVIDENCE = sha256(b"synthetic AHP allowance scenario").hexdigest()


def build_references(agreement: Path) -> dict[str, UnitQuoteRelease]:
    """Check held bytes and construct one-day, source-scoped annual quotes."""
    if sha256(agreement.read_bytes()).hexdigest() != SOURCE_SHA256:
        msg = "Agreement source hash does not match the reviewed edition"
        raise ValueError(msg)
    source = SourceRecord(
        source_id=SOURCE_ID,
        title="NTPS Aboriginal Health Practitioner 2025-2029 approval bundle",
        uri=SOURCE_URI,
        edition="AE532390; [2026] FWCA 749; Schedule D",
        jurisdiction="NT",
        kind="published_allowance_reference",
        holding="held",
        authority="primary",
        applicability="verified",
        sha256=SOURCE_SHA256,
        retrieved_at=SOURCE_CAPTURED,
        effective_from=date(2026, 3, 31),
        verified_through=REFERENCE_END,
        employers=(EMPLOYER,),
        classifications=("AHP Class 2", "AHP Class 3"),
        reason=(
            "Reviewed source reference; individual eligibility remains caller supplied"
        ),
    )
    tables = {
        "AHP Class 2": (("ahp2_ep1", "exemplary_ep1", "4745"),),
        "AHP Class 3": (
            ("ahp3_ep1", "exemplary_ep1", "5802"),
            ("ahp3_ep2", "exemplary_ep2", "12570"),
        ),
    }
    result: dict[str, UnitQuoteRelease] = {}
    for classification, rows in tables.items():
        quotes = tuple(
            UnitQuote(
                quote_id=identity,
                component=component,
                unit="annum",
                amount=Decimal(amount),
                starts_on=REFERENCE_DAY,
                ends_on=REFERENCE_END,
                known_from=KNOWN_ON,
                source_id=SOURCE_ID,
                source_sha256=SOURCE_SHA256,
                citation=(
                    "Agreement clause 46; Schedule D, PDF page 123, "
                    "13 August 2026 column"
                ),
                status="accepted",
            )
            for identity, component, amount in rows
        )
        result[classification] = UnitQuoteRelease(
            release_id=f"nt-ahp-2026-reference/{classification}",
            currency="AUD",
            as_known_on=KNOWN_ON,
            jurisdiction="NT",
            employer=EMPLOYER,
            classification=classification,
            sources=SourceRegistry(records=(source,)),
            quotes=quotes,
        )
    return result


def _allocation(identity: str, quote_id: str) -> ExclusiveQuoteAllocation:
    zone = ZoneInfo("Australia/Darwin")
    return ExclusiveQuoteAllocation(
        allocation_id=identity,
        resource_id="synthetic-ahp3",
        starts_at=datetime(2026, 8, 13, 8, tzinfo=zone),
        ends_at=datetime(2026, 8, 13, 16, tzinfo=zone),
        valued_on=REFERENCE_DAY,
        quote_id=quote_id,
        quantity=Fraction(1, 2),
        eligibility_verified=True,
        history_complete=True,
        selection_basis=(
            "Synthetic half annual-equivalent quantity; no payroll inference"
        ),
        input_kind="analyst_assumption",
        evidence_id="synthetic-scenario",
        evidence_sha256=SYNTHETIC_EVIDENCE,
        known_on=KNOWN_ON,
    )


def replay_synthetic(releases: dict[str, UnitQuoteRelease]) -> dict[str, str | bool]:
    """Price illustrative annual equivalents and reject concurrent alternatives."""
    quantity = QuoteQuantity(
        quantity_id="synthetic-ahp2",
        quote_id="ahp2_ep1",
        unit="annum",
        quantity=Decimal(1),
        valued_on=REFERENCE_DAY,
        quantity_kind="analyst_assumption",
        basis="Synthetic one annual-equivalent reference quantity",
    )
    ahp2 = price_units(releases["AHP Class 2"], (quantity,))
    release = releases["AHP Class 3"]
    rule = ExclusiveQuoteRule(
        rule_id="nt-ahp3-ep-alternatives",
        components=("exemplary_ep1", "exemplary_ep2"),
        unit="annum",
        local_timezone="Australia/Darwin",
        source_id=SOURCE_ID,
        source_sha256=SOURCE_SHA256,
        citation="Agreement clause 46.13; PDF page 42",
        reviewed=True,
        interpretation_kind="source_reviewed",
        interpretation_basis="EP1 and EP2 must not be paid concurrently for AHP3",
        effective_from=REFERENCE_DAY,
        effective_to=REFERENCE_END,
        as_known_on=KNOWN_ON,
        jurisdiction="NT",
        employer=EMPLOYER,
        classification="AHP Class 3",
    )
    first = _allocation("synthetic-ep1", "ahp3_ep1")
    second = _allocation("synthetic-ep2", "ahp3_ep2")
    ep1 = price_exclusive_quotes(rule, release, (first,))
    ep2 = price_exclusive_quotes(rule, release, (second,))
    try:
        price_exclusive_quotes(rule, release, (first, second))
    except ValueError as error:
        if "overlap" not in str(error):
            raise
    else:
        msg = "Concurrent EP1 and EP2 were not rejected"
        raise ValueError(msg)
    return {
        "ahp2_ep1_annual": str(ahp2.total),
        "ahp3_ep1_half_annual": str(ep1.prices.total),
        "ahp3_ep2_half_annual": str(ep2.prices.total),
        "overlap_rejected": True,
    }


def main() -> None:
    """Write a new synthetic replay receipt without copying the source document."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agreement", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    releases = build_references(args.agreement)
    receipt = {
        "source_sha256": SOURCE_SHA256,
        "reference_day": REFERENCE_DAY.isoformat(),
        "known_on": KNOWN_ON.isoformat(),
        "scope": "Synthetic annual-equivalent scenarios; not individual payroll",
        "results": replay_synthetic(releases),
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
