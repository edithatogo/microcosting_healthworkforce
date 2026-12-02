# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Freeze the reviewed screening decisions and declared source batches."""

import argparse
import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scope_batches,
)
from microcosting_healthworkforce.source_follow_up import build_source_follow_up
from microcosting_healthworkforce.source_gaps import load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.source_scope_report import summarize_scope_review
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease

if TYPE_CHECKING:
    from microcosting_healthworkforce.source_fine_scopes import FineScopePortfolio
    from microcosting_healthworkforce.source_gaps import GapTarget, ScopeDecision
    from microcosting_healthworkforce.source_scope_report import ScopeSummary

MANIFEST = "conductor/reviews/workforce-coverage-source-batches.json"


class _BatchDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    inventory: str
    registry: str
    quote_releases: tuple[str, ...] = ()


class _CoverageManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    schema_version: Literal[1]
    screening: str
    review: str
    batches: dict[str, _BatchDefinition] = Field(min_length=1)


@dataclass(frozen=True)
class SourceCoverageHandoff:
    """Keep the reviewed denominator, batches and exact metadata inputs together."""

    input_sha256: dict[str, str]
    decisions: dict[GapTarget, ScopeDecision]
    summary: ScopeSummary
    portfolio: FineScopePortfolio

    def payload(self) -> dict[str, object]:
        """Return a candidate handoff with preserved applicability and exclusions."""
        portfolio = self.portfolio
        return {
            "schema_version": 1,
            "status": "candidate",
            "input_sha256": self.input_sha256,
            "summary": asdict(self.summary),
            "decisions": [
                {"target": asdict(target), "review": asdict(decision)}
                for target, decision in self.decisions.items()
            ],
            "portfolio": {
                "inventory": portfolio.inventory.model_dump(mode="json"),
                "sources": portfolio.sources.model_dump(mode="json"),
                "review": asdict(portfolio.review),
                "scope_batches": portfolio.scope_batches,
                "source_batches": portfolio.source_batches,
                "held_fingerprints": portfolio.held_fingerprints,
            },
        }


def load_coverage_handoff(root: Path) -> SourceCoverageHandoff:
    """Read the canonical manifest from a checkout or extracted source archive."""
    root = root.resolve()
    hashes: dict[str, str] = {}

    def read(relative: str) -> tuple[Path, bytes]:
        path = (root / relative).resolve()
        if Path(relative).is_absolute() or not path.is_relative_to(root):
            msg = "Coverage manifest inputs must be relative paths within the root"
            raise ValueError(msg)
        data = path.read_bytes()
        digest = sha256(data).hexdigest()
        if hashes.setdefault(relative, digest) != digest:
            msg = f"Coverage input changed during generation: {relative}"
            raise ValueError(msg)
        return path, data

    manifest = _CoverageManifest.model_validate_json(read(MANIFEST)[1])
    screening, _ = read(manifest.screening)
    review, _ = read(manifest.review)
    decisions = load_scope_review(screening, review)
    read(manifest.screening)
    read(manifest.review)

    batches: dict[str, tuple[FineScopeInventory, SourceRegistry]] = {}
    for name, batch in manifest.batches.items():
        inventory = FineScopeInventory.model_validate_json(read(batch.inventory)[1])
        sources = SourceRegistry.model_validate_json(read(batch.registry)[1])
        released_records = tuple(
            record
            for path in batch.quote_releases
            for record in UnitQuoteRelease.model_validate_json(
                read(path)[1],
            ).sources.records
        )
        batches[name] = (
            inventory,
            SourceRegistry(records=sources.records + released_records),
        )
    return SourceCoverageHandoff(
        hashes,
        decisions,
        summarize_scope_review(decisions),
        review_fine_scope_batches(decisions, batches),
    )


def main() -> None:
    """Write a new report from the manifest and its declared metadata inputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--follow-up",
        action="store_true",
        help="write source and applicability follow-up actions",
    )
    args = parser.parse_args()
    handoff = load_coverage_handoff(args.root)
    payload = (
        build_source_follow_up(handoff, args.root)
        if args.follow_up
        else handoff.payload()
    )
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
