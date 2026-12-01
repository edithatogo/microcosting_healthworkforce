# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Summarize reviewed screening targets without inferring applicability."""

import argparse
import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

from microcosting_healthworkforce.source_gaps import load_scope_review

if TYPE_CHECKING:
    from collections.abc import Mapping

    from microcosting_healthworkforce.source_gaps import GapTarget, ScopeDecision


@dataclass(frozen=True)
class ScopeCounts:
    """Count broad targets, not source editions or accepted conditions."""

    targets: int
    with_reference: int
    without_reference: int
    excluded_default: int


@dataclass(frozen=True)
class ScopeSummary:
    """Retain the selected scope and independent single-dimension breakdowns."""

    filters: dict[str, str]
    total: ScopeCounts
    by_jurisdiction: dict[str, ScopeCounts]
    by_profession_family: dict[str, ScopeCounts]
    by_sector: dict[str, ScopeCounts]


def _counts(decisions: tuple[ScopeDecision, ...]) -> ScopeCounts:
    references = sum(item.scoped_reference is not None for item in decisions)
    return ScopeCounts(
        targets=len(decisions),
        with_reference=references,
        without_reference=len(decisions) - references,
        excluded_default=sum(item.default_costing == "excluded" for item in decisions),
    )


def summarize_scope_review(
    decisions: Mapping[GapTarget, ScopeDecision],
    *,
    jurisdiction: str | None = None,
    profession_family: str | None = None,
    sector: str | None = None,
) -> ScopeSummary:
    """Summarize an explicitly selected subset of reviewed screening targets.

    Filters use the register's exact labels. A reference is a conditional lead,
    not evidence of individual applicability, an accepted cost or an acquisition.
    """
    filters = {
        name: value
        for name, value in (
            ("jurisdiction", jurisdiction),
            ("profession_family", profession_family),
            ("sector", sector),
        )
        if value is not None
    }
    if any(not value or value != value.strip() for value in filters.values()):
        msg = "Scope filters require nonblank, unpadded labels"
        raise ValueError(msg)
    identities = {
        (
            target.jurisdiction.casefold(),
            target.profession_family.casefold(),
            target.sector.casefold(),
        )
        for target in decisions
    }
    if len(identities) != len(decisions):
        msg = "Duplicate screening target identities"
        raise ValueError(msg)
    for attribute in ("jurisdiction", "profession_family", "sector"):
        labels = {getattr(target, attribute) for target in decisions}
        if len(labels) != len({label.casefold() for label in labels}):
            msg = f"Ambiguous case variants in {attribute} labels"
            raise ValueError(msg)
    if any(
        item.default_costing != "excluded"
        or (item.scoped_reference is not None and not item.scoped_reference.strip())
        for item in decisions.values()
    ):
        msg = "Screening decisions require excluded defaults and nonblank references"
        raise ValueError(msg)
    selected = {
        target: decision
        for target, decision in decisions.items()
        if all(getattr(target, name) == value for name, value in filters.items())
    }
    if not selected:
        msg = "No screening targets match the selected scope"
        raise ValueError(msg)

    def groups(attribute: str) -> dict[str, ScopeCounts]:
        labels = sorted({getattr(target, attribute) for target in selected})
        return {
            label: _counts(
                tuple(
                    decision
                    for target, decision in selected.items()
                    if getattr(target, attribute) == label
                ),
            )
            for label in labels
        }

    return ScopeSummary(
        filters=filters,
        total=_counts(tuple(selected.values())),
        by_jurisdiction=groups("jurisdiction"),
        by_profession_family=groups("profession_family"),
        by_sector=groups("sector"),
    )


def main() -> None:
    """Write a new JSON report from the selected screening and review files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screening", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--jurisdiction")
    parser.add_argument("--profession-family")
    parser.add_argument("--sector")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    paths = {"screening": args.screening, "review": args.review}
    hashes = {
        name: sha256(path.read_bytes()).hexdigest() for name, path in paths.items()
    }
    decisions = load_scope_review(args.screening, args.review)
    if any(
        sha256(path.read_bytes()).hexdigest() != hashes[name]
        for name, path in paths.items()
    ):
        msg = "A scope register changed during report generation"
        raise ValueError(msg)
    summary = summarize_scope_review(
        decisions,
        jurisdiction=args.jurisdiction,
        profession_family=args.profession_family,
        sector=args.sector,
    )
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(
            {"input_sha256": hashes, "summary": asdict(summary)},
            stream,
            indent=2,
        )
        stream.write("\n")


if __name__ == "__main__":
    main()
