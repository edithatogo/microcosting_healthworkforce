# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay a synthetic WA on-call and recall allocation against held source bytes."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

from pydantic import TypeAdapter

from microcosting_healthworkforce.dapane_adapter import strict_json_object
from microcosting_healthworkforce.exclusive_quotes import (
    ExclusiveQuoteAllocation,
    ExclusiveQuoteResult,
    ExclusiveQuoteRule,
    price_exclusive_quotes,
)
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease

SCENARIO = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "unit_quotes"
    / "wa_consultant_oncall_recall.json"
)


def load_synthetic_case(
    scenario: Path,
    agreement: Path,
) -> tuple[ExclusiveQuoteRule, UnitQuoteRelease, tuple[ExclusiveQuoteAllocation, ...]]:
    """Read and verify the shared source, quote release and scenario inputs."""
    data = strict_json_object(scenario.read_text(encoding="utf-8"))
    release = UnitQuoteRelease.model_validate_json(json.dumps(data["release"]))
    rule = ExclusiveQuoteRule.model_validate_json(json.dumps(data["rule"]))
    allocations = TypeAdapter(tuple[ExclusiveQuoteAllocation, ...]).validate_json(
        json.dumps(data["allocations"]),
    )
    evidence = data["case_evidence"]
    if not isinstance(evidence, str) or not evidence.strip():
        msg = "Synthetic case evidence must be a nonblank description"
        raise ValueError(msg)
    digest = sha256(evidence.encode("utf-8")).hexdigest()
    if any(item.evidence_sha256 != digest for item in allocations):
        msg = "Synthetic case evidence does not match the allocation fingerprint"
        raise ValueError(msg)
    if len(release.sources.records) != 1:
        msg = "The example requires one held agreement"
        raise ValueError(msg)
    source = release.sources.records[0]
    if source.kind != "synthetic" or any(
        item.input_kind != "analyst_assumption" for item in allocations
    ):
        msg = "This example only accepts synthetic scenario inputs"
        raise ValueError(msg)
    source.verify_bytes(agreement)
    return rule, release, allocations


def replay(scenario: Path, agreement: Path) -> ExclusiveQuoteResult:
    """Price the explicitly selected, non-overlapping allocations."""
    return price_exclusive_quotes(*load_synthetic_case(scenario, agreement))


def main() -> None:
    """Write a new receipt without copying the source or replacing an old result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agreement", type=Path, required=True)
    parser.add_argument("--scenario", type=Path, default=SCENARIO)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = replay(args.scenario, args.agreement)
    receipt = {
        "scope": "Synthetic scenario, not an individual payroll calculation",
        "scenario": result.scenario,
        "source_sha256": result.rule.source_sha256,
        "rule_id": result.rule.rule_id,
        "rule_citation": result.rule.citation,
        "release_id": result.prices.release_id,
        "currency": result.prices.currency,
        "exact_total": str(result.prices.total),
        "allocations": [
            {
                "allocation_id": item.allocation_id,
                "starts_at": item.starts_at.isoformat(),
                "ends_at": item.ends_at.isoformat(),
                "evidence_sha256": item.evidence_sha256,
            }
            for item in result.allocations
        ],
        "rows": [
            {
                "allocation_id": row.quantity.quantity_id,
                "quote_id": row.quote.quote_id,
                "quantity": str(row.quantity.quantity),
                "exact_cost": str(row.cost),
            }
            for row in result.prices.rows
        ],
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
