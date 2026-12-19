# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Freeze the reviewed workbook and source metadata as a successor candidate."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import TypeAdapter

from microcosting_healthworkforce.candidate_source_files import CandidateSourceFiles
from microcosting_healthworkforce.condition_candidates import (
    PublishedAllowanceCandidates,
    PublishedFundingCandidate,
    PublishedWageCandidates,
)
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_development import review_development
from microcosting_healthworkforce.workbook_input_lineage import trace_workbook_inputs
from microcosting_healthworkforce.workbook_salaries import (
    HISTORICAL_WAGES_SHA256,
    find_salary_matches,
    review_salaries,
    salary_match_weights,
)
from microcosting_healthworkforce.workbook_superannuation import review_superannuation
lazy from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog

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
    date_bases = {row.date_basis for row in wage_candidates.records}
    messages = {
        "first_full_pay_period": (
            "Bind published wage candidates and their pay-period triggers."
        ),
        "first_pay_period": (
            "Bind published wage candidates with pay-period wording awaiting review."
        ),
        "calendar": "Bind published wage candidates and their stated calendar dates.",
    }
    changes = [text for key, text in messages.items() if key in date_bases]
    if any(row.ordinary_rates for row in wage_candidates.records):
        changes.append("Bind printed ordinary hourly totals and penalty columns.")
    if wage_candidates.ordinary_hours:
        changes.append("Bind published ordinary-hours bases to their wage rows.")
    if any(row.fortnightly_share is not None for row in wage_candidates.ordinary_hours):
        changes.append("Bind published fortnightly shares to annual salary rows.")
    if wage_candidates.leave_loading:
        changes.append("Bind published annual leave loading to its wage rows.")
    if wage_candidates.superannuation is not None:
        changes.append("Bind the national awards and dated general superannuation.")
    if wage_candidates.overtime is not None:
        changes.append("Bind published overtime rate profiles to their wage rows.")
    if wage_candidates.on_call:
        changes.append("Bind source-scoped on-call terms and their rate bases.")
    if wage_candidates.engagements:
        changes.append("Bind engagement and payment minima and casual loading bases.")
    if wage_candidates.progression:
        changes.append("Bind published progression thresholds and next pay points.")
    return changes


def _wage_batches(
    inputs: list[bytes],
    files: CandidateSourceFiles,
) -> tuple[dict[str, PublishedWageCandidates], list[str]]:
    """Bind each wage batch to its held sources and reject repeated rows."""
    batches: dict[str, PublishedWageCandidates] = {}
    identities: set[tuple[str, str]] = set()
    changes: list[str] = []
    for batch_number, raw in enumerate(inputs, start=1):
        wage_candidates = PublishedWageCandidates.model_validate_json(raw)
        wage_candidates.check_sources(files.registry)
        batch_ids = {
            (row.source_id.casefold(), row.candidate_id.casefold())
            for row in wage_candidates.records
        }
        if identities.intersection(batch_ids):
            msg = "Wage identities must be unique across batches for each source"
            raise ValueError(msg)
        identities.update(batch_ids)
        files.wages(wage_candidates, batch_number)
        batches[sha256(raw).hexdigest()] = wage_candidates
        for change in _wage_changes(wage_candidates):
            if change not in changes:
                changes.append(change)
    return batches, changes


def _allowance_batches(
    inputs: list[bytes],
    files: CandidateSourceFiles,
) -> list[dict[str, object]]:
    """Bind allowance batches without repeated rate or gap identities."""
    allowance_batches: list[dict[str, object]] = []
    allowance_ids: set[tuple[str, str]] = set()
    for raw in inputs:
        allowance_candidates = PublishedAllowanceCandidates.model_validate_json(raw)
        allowance_candidates.check_sources(files.registry)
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
        for table in allowance_candidates.schedules:
            for rate in table.rates:
                files.link(
                    allowance_candidates.source_id,
                    "allowances",
                    rate.allowance_id,
                )
                if rate.annual_example is not None:
                    files.link(
                        rate.annual_example.source_id,
                        "allowance_examples",
                        rate.allowance_id,
                    )
        allowance_batches.append(
            {
                **allowance_candidates.model_dump(mode="json"),
                "input_sha256": sha256(raw).hexdigest(),
            },
        )
    return allowance_batches


def _funding_batches(
    inputs: list[bytes],
    files: CandidateSourceFiles,
) -> list[dict[str, object]]:
    """Bind funding allocations without treating them as paid allowances."""
    batches: list[dict[str, object]] = []
    identities: set[tuple[str, str]] = set()
    for raw in inputs:
        funding = PublishedFundingCandidate.model_validate_json(raw)
        funding.check_sources(files.registry)
        identity = (funding.source_id.casefold(), funding.candidate_id.casefold())
        if identity in identities:
            msg = "Published funding identities must be unique across batches"
            raise ValueError(msg)
        identities.add(identity)
        files.link(funding.source_id, "funding", funding.candidate_id)
        files.link(funding.policy_source_id, "funding_policy", funding.candidate_id)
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
    parser.add_argument(
        "--verify-files",
        type=Path,
        metavar="CSV",
        help="write a source file report and exit 1 on gaps",
    )
    parser.add_argument(
        "--include-candidate",
        action="store_true",
        help="embed the full candidate, including amounts, in the private file report",
    )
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
    parser.add_argument(
        "--salary-crosswalk",
        action="store_true",
        help="compare salary endpoints with the selected historical wage file",
    )
    parser.add_argument(
        "--salary-matches",
        nargs="?",
        const="unweighted",
        choices=("unweighted", "enrolment"),
        help="find same-state amounts, optionally grouped by Medicare counts",
    )
    args = parser.parse_args(argv)
    if args.include_candidate and args.verify_files is None:
        parser.error("--include-candidate requires --verify-files")
    if args.salary_matches and not args.salary_crosswalk:
        parser.error("--salary-matches requires --salary-crosswalk")
    return args


def _add_crosswalks(
    args: argparse.Namespace,
    catalog: WorkbookCatalog,
    files: CandidateSourceFiles,
    data: dict[str, object],
    changes: list[str],
) -> None:
    """Retain the separate workbook comparisons and their direct sources."""
    if args.superannuation_crosswalk:
        registry = Path("conductor/reviews/workforce-historical-super-sources.json")
        (sources,) = _read_candidates(args.root, [registry])
        data["superannuation_crosswalk"] = review_superannuation(catalog, sources)
        if args.verify_files is not None:
            for record in SourceRegistry.model_validate_json(sources).records:
                files.include(record, "workbook")
        changes.append(
            "Compare historical contribution rates on separate earnings bases.",
        )
    if args.development_crosswalk:
        development = review_development(catalog, files.registry)
        data["development_crosswalk"] = development
        if args.verify_files is not None:
            editions = TypeAdapter(list[dict[str, str]])
            for row in development:
                for ref in editions.validate_python(row["sources"]):
                    files.link(ref["source_id"], "development", str(row["cell"]))
        changes.append("Review the development column and distinguish unmatched zeros.")


def _salary_crosswalk(
    raw_wages: list[bytes],
    batches: dict[str, PublishedWageCandidates],
    match_mode: str | None,
    catalog: WorkbookCatalog,
    files: CandidateSourceFiles,
) -> tuple[dict[str, object], list[str]]:
    """Use the same selected bytes for the crosswalk and the wage batch."""
    historical = next(
        (
            raw
            for raw in raw_wages
            if sha256(raw).hexdigest() == HISTORICAL_WAGES_SHA256
        ),
        None,
    )
    if historical is None:
        msg = "Select the reviewed historical wage file with --wage-candidates"
        raise ValueError(msg)
    salaries = review_salaries(catalog, historical, files.registry)
    for cell, row in salaries.items():
        for source_id in row.source_ids:
            files.link(source_id, "salary", cell)
    data: dict[str, object] = {
        "salary_crosswalk": {cell: asdict(row) for cell, row in salaries.items()},
    }
    changes = ["Compare historical salary endpoints without selecting wages."]
    if match_mode:
        changes.append(
            "Find same-state salary matches across the selected wage batches.",
        )
        matches = find_salary_matches(salaries, batches, files.registry)
        data["salary_matches"] = asdict(matches)
        if match_mode == "enrolment":
            data["salary_match_weights"] = salary_match_weights(
                catalog,
                salaries,
                matches,
            )
            changes.append("Group salary matches by historical Medicare enrolment.")
        for cell, found in matches.rows.items():
            ids = {m.column.source_id for m in (*found.lower, *found.upper)}
            for source_id in sorted(ids):
                files.link(source_id, "salary_matches", cell)
    return data, changes


def main(argv: list[str] | None = None) -> None:
    """Write the candidate, file report or both without replacing prior output."""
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
    files = CandidateSourceFiles(coverage.portfolio.sources)
    data: dict[str, object] = {
        "v1_to_v2": asdict(lineage),
        "source_coverage": coverage.payload(),
    }
    changes = ["Bind the historical field dispositions and reviewed source handoff."]
    _add_crosswalks(args, catalog, files, data, changes)
    validated, wage_changes = _wage_batches(raw_wages, files)
    if args.salary_crosswalk:
        crosswalk, salary_changes = _salary_crosswalk(
            raw_wages,
            validated,
            args.salary_matches,
            catalog,
            files,
        )
        data.update(crosswalk)
        changes.extend(salary_changes)
    wage_batches = [
        {**batch.model_dump(mode="json"), "input_sha256": digest}
        for digest, batch in validated.items()
    ]
    changes.extend(wage_changes)
    if len(wage_batches) == 1:
        data["published_wages"] = wage_batches[0]
    elif wage_batches:
        data["published_wage_batches"] = wage_batches

    allowance_batches = _allowance_batches(raw_allowances, files)
    if len(allowance_batches) == 1:
        data["published_allowances"] = allowance_batches[0]
    elif allowance_batches:
        data["published_allowance_batches"] = allowance_batches
    if allowance_batches:
        changes.append("Bind published allowance grids and unresolved rate references.")
    funding_batches = _funding_batches(raw_funding, files)
    if funding_batches:
        data["published_funding_candidates"] = funding_batches
        changes.append("Bind published funding allocations and balance ceilings.")
    bundle: dict[str, object] = {
        "schema_version": 1,
        "status": "candidate",
        "condition_method_id": "annual_salary_components_v1",
        "data_release_sha256": sha256(_canonical_json(data)).hexdigest(),
        "workbook_lineage_sha256": lineage.sha256(),
        "change_log": changes,
        "data": data,
    }
    if args.verify_files is not None:
        bundle = {
            **files.report(args.verify_files),
            **({"candidate": bundle} if args.include_candidate else {}),
            "data_release_sha256": bundle["data_release_sha256"],
            "workbook_lineage_sha256": bundle["workbook_lineage_sha256"],
        }
    output: Path = args.output
    with TemporaryDirectory(dir=output.parent) as directory:
        complete = Path(directory) / "candidate.json"
        complete.write_bytes(_canonical_json(bundle) + b"\n")
        output.hardlink_to(complete)
    if bundle["status"] == "incomplete_cost_sources":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
