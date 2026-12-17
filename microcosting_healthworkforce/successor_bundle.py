# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Freeze the reviewed workbook and source metadata as a successor candidate."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from microcosting_healthworkforce.condition_candidates import (
    PublishedAllowanceCandidates,
    PublishedFundingCandidate,
    PublishedWageCandidates,
)
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_development import review_development
from microcosting_healthworkforce.workbook_input_lineage import trace_workbook_inputs
from microcosting_healthworkforce.workbook_superannuation import review_superannuation
lazy from microcosting_healthworkforce.source_registry import SourceRegistry

_DEFAULT_WAGE_CANDIDATES = Path(
    "conductor/reviews/workforce-national-award-source-rates.json",
)


def _canonical_json(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _read_candidates(
    root: Path,
    selected: list[Path],
    default: Path | None = None,
) -> list[bytes]:
    """Read explicitly selected candidates or the optional default in the root."""
    root = root.resolve()
    paths = selected
    if not paths and default is not None and (root / default).exists():
        paths = [default]
    contents: list[bytes] = []
    for relative in paths:
        path = (root / relative).resolve()
        if not path.is_relative_to(root):
            msg = "Published candidates must be within the source root"
            raise ValueError(msg)
        contents.append(path.read_bytes())
    return contents


def _wage_changes(wage_candidates: PublishedWageCandidates) -> list[str]:
    """Describe the wage and condition data bound to the candidate."""
    changes: list[str] = []
    date_bases = {row.date_basis for row in wage_candidates.records}
    if "first_full_pay_period" in date_bases:
        changes.append(
            "Bind published wage candidates and their pay-period triggers.",
        )
    if "first_pay_period" in date_bases:
        changes.append(
            "Bind published wage candidates with pay-period wording awaiting review.",
        )
    if "calendar" in date_bases:
        changes.append(
            "Bind published wage candidates and their stated calendar dates.",
        )
    if wage_candidates.ordinary_hours:
        changes.append("Bind published ordinary-hours bases to their wage rows.")
    if wage_candidates.leave_loading:
        changes.append("Bind published annual leave loading to its wage rows.")
    if wage_candidates.superannuation is not None:
        changes.append("Bind the national awards and dated general superannuation.")
    if wage_candidates.overtime is not None:
        changes.append("Bind published overtime rate profiles to their wage rows.")
    if wage_candidates.on_call:
        changes.append("Bind source-scoped on-call terms and their rate bases.")
    if wage_candidates.progression:
        changes.append("Bind published progression thresholds and next pay points.")
    return changes


def _wage_batches(
    inputs: list[bytes],
    sources: SourceRegistry,
) -> tuple[list[dict[str, object]], list[str]]:
    """Bind each wage batch to its held sources and reject repeated rows."""
    batches: list[dict[str, object]] = []
    identities: set[tuple[str, str]] = set()
    changes: list[str] = []
    for raw in inputs:
        wage_candidates = PublishedWageCandidates.model_validate_json(raw)
        wage_candidates.check_sources(sources)
        batch_ids = {
            (row.source_id.casefold(), row.candidate_id.casefold())
            for row in wage_candidates.records
        }
        if identities.intersection(batch_ids):
            msg = "Wage identities must be unique across batches for each source"
            raise ValueError(msg)
        identities.update(batch_ids)
        batches.append(
            {
                **wage_candidates.model_dump(mode="json"),
                "input_sha256": sha256(raw).hexdigest(),
            },
        )
        for change in _wage_changes(wage_candidates):
            if change not in changes:
                changes.append(change)
    return batches, changes


def _allowance_batches(
    inputs: list[bytes],
    sources: SourceRegistry,
) -> list[dict[str, object]]:
    """Bind allowance batches without repeated rate or gap identities."""
    allowance_batches: list[dict[str, object]] = []
    allowance_ids: set[tuple[str, str]] = set()
    for raw in inputs:
        allowance_candidates = PublishedAllowanceCandidates.model_validate_json(raw)
        allowance_candidates.check_sources(sources)
        batch_ids = {
            (allowance_candidates.source_id.casefold(), item.allowance_id.casefold())
            for schedule in allowance_candidates.schedules
            for item in schedule.rates
        }
        batch_ids.update(
            (allowance_candidates.source_id.casefold(), gap.condition_id.casefold())
            for gap in allowance_candidates.gaps
        )
        if allowance_ids.intersection(batch_ids):
            msg = "Published allowance identities must be unique across batches"
            raise ValueError(msg)
        allowance_ids.update(batch_ids)
        allowance_batches.append(
            {
                **allowance_candidates.model_dump(mode="json"),
                "input_sha256": sha256(raw).hexdigest(),
            },
        )
    return allowance_batches


def _funding_batches(
    inputs: list[bytes],
    sources: SourceRegistry,
) -> list[dict[str, object]]:
    """Bind funding allocations without treating them as paid allowances."""
    batches: list[dict[str, object]] = []
    identities: set[tuple[str, str]] = set()
    for raw in inputs:
        funding = PublishedFundingCandidate.model_validate_json(raw)
        funding.check_sources(sources)
        identity = (funding.source_id.casefold(), funding.candidate_id.casefold())
        if identity in identities:
            msg = "Published funding identities must be unique across batches"
            raise ValueError(msg)
        identities.add(identity)
        batches.append(
            {
                **funding.model_dump(mode="json"),
                "input_sha256": sha256(raw).hexdigest(),
            },
        )
    return batches


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    for kind in ("wage", "allowance", "funding"):
        parser.add_argument(
            f"--{kind}-candidates",
            type=Path,
            action="append",
            default=[],
            help=f"reviewed {kind} candidate JSON within the source root (repeatable)",
        )
    parser.add_argument(
        "--development-crosswalk",
        action="store_true",
        help="review historical development inputs without pricing",
    )
    parser.add_argument(
        "--superannuation-crosswalk",
        action="store_true",
        help="compare historical contribution rates without assigning eligibility",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """Write one complete candidate without replacing an existing file."""
    args = _parse_args(argv)
    raw_wages = _read_candidates(
        args.root,
        args.wage_candidates,
        _DEFAULT_WAGE_CANDIDATES,
    )
    raw_allowances = _read_candidates(args.root, args.allowance_candidates)
    raw_funding = _read_candidates(args.root, args.funding_candidates)
    catalog = read_workbook_catalog(args.workbook)
    lineage = trace_workbook_inputs(catalog, args.root / "data")
    # Reject ambiguous cell addresses before freezing the crosswalk.
    lineage.cells_by_address()
    coverage = load_coverage_handoff(args.root)
    data: dict[str, object] = {
        "v1_to_v2": asdict(lineage),
        "source_coverage": coverage.payload(),
    }
    changes = ["Bind the historical field dispositions and reviewed source handoff."]
    if args.superannuation_crosswalk:
        registry = Path("conductor/reviews/workforce-historical-super-sources.json")
        (sources,) = _read_candidates(args.root, [registry])
        data["superannuation_crosswalk"] = review_superannuation(catalog, sources)
        changes.append(
            "Compare historical contribution rates on separate earnings bases.",
        )
    if args.development_crosswalk:
        data["development_crosswalk"] = review_development(
            catalog,
            coverage.portfolio.sources,
        )
        changes.append("Review the development column and distinguish unmatched zeros.")
    wage_batches, wage_changes = _wage_batches(
        raw_wages,
        coverage.portfolio.sources,
    )
    changes.extend(wage_changes)
    if len(wage_batches) == 1:
        data["published_wages"] = wage_batches[0]
    elif wage_batches:
        data["published_wage_batches"] = wage_batches

    allowance_batches = _allowance_batches(raw_allowances, coverage.portfolio.sources)
    if len(allowance_batches) == 1:
        data["published_allowances"] = allowance_batches[0]
    elif allowance_batches:
        data["published_allowance_batches"] = allowance_batches
    if allowance_batches:
        changes.append("Bind published allowance grids and unresolved rate references.")
    funding_batches = _funding_batches(raw_funding, coverage.portfolio.sources)
    if funding_batches:
        data["published_funding_candidates"] = funding_batches
        changes.append("Bind published funding allocations and balance ceilings.")
    bundle = {
        "schema_version": 1,
        "status": "candidate",
        "condition_method_id": "annual_salary_components_v1",
        "data_release_sha256": sha256(_canonical_json(data)).hexdigest(),
        "workbook_lineage_sha256": lineage.sha256(),
        "change_log": changes,
        "data": data,
    }
    output: Path = args.output
    with TemporaryDirectory(dir=output.parent) as directory:
        complete = Path(directory) / "candidate.json"
        complete.write_bytes(_canonical_json(bundle) + b"\n")
        output.hardlink_to(complete)


if __name__ == "__main__":
    main()
