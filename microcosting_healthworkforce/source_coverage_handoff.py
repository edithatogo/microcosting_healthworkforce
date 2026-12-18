# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Freeze the reviewed screening decisions and declared source batches."""

import argparse
import csv
import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scope_batches,
)
from microcosting_healthworkforce.source_follow_up import build_source_follow_up
from microcosting_healthworkforce.source_gaps import load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.source_scope_report import summarize_scope_review
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
lazy from microcosting_healthworkforce.config import LABOUR_PRICES_SHEET
lazy from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
lazy from microcosting_healthworkforce.workbook_salaries import (
    HISTORICAL_WAGES,
    HISTORICAL_WAGES_SHA256,
    review_salaries,
)

if TYPE_CHECKING:
    from collections.abc import Collection

    from microcosting_healthworkforce.source_fine_scopes import FineScopePortfolio
    from microcosting_healthworkforce.source_gaps import GapTarget, ScopeDecision
    from microcosting_healthworkforce.source_scope_report import ScopeSummary
    from microcosting_healthworkforce.workbook_salaries import SalaryRow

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

    def verify_files(
        self,
        index: Path,
        *,
        follow_up_root: Path | None = None,
    ) -> dict[str, object]:
        """Check each held digest once without accepting any costing scope."""
        portfolio = self.portfolio
        groups = portfolio.held_fingerprints
        status = verify_source_files(index, portfolio.sources, groups.keys())
        missing = {
            identity
            for digest, identities in groups.items()
            if status[digest] != "matched"
            for identity in identities
        }
        chains = {
            scope_id: portfolio.related_source_chain(scope_id)
            for scope_id in portfolio.review.scope_ids
        }
        report: dict[str, object] = {
            "schema_version": 1,
            "input_sha256": self.input_sha256,
            "held_fingerprints": groups,
        }
        if follow_up_root is not None:
            report = build_source_follow_up(
                self,
                follow_up_root,
                file_checks=self._file_checks(chains, status),
            )
            report["file_recovery"] = {
                digest: {
                    "source_ids": tuple(sorted(groups[digest])),
                    "owner_role": "evidence_custodian",
                    "next_action": _FILE_ACTIONS[result],
                }
                for digest, result in status.items()
                if result != "matched"
            }
        return {
            **report,
            "status": "incomplete_held_files" if missing else "all_held_files_matched",
            "file_status": status,
            "affected_scopes": {
                scope_id: tuple(sorted(gaps))
                for scope_id, chain in chains.items()
                if (gaps := missing.intersection(chain))
            },
        }

    def _file_checks(
        self,
        chains: dict[str, tuple[str, ...]],
        status: dict[str, str],
    ) -> dict[GapTarget, dict[str, object]]:
        """Count distinct held files per cell, including supersession ancestors."""
        linked: dict[GapTarget, set[str]] = {target: set() for target in self.decisions}
        for link in self.portfolio.inventory.links:
            linked[link.broad].update(chains[link.scope_id])
        digests = {
            source_id: digest
            for digest, ids in self.portfolio.held_fingerprints.items()
            for source_id in ids
        }
        checks: dict[GapTarget, dict[str, object]] = {}
        for target, ids in linked.items():
            held = ids.intersection(digests)
            files = {digests[i] for i in held}
            checks[target] = {
                "held_files": len(files),
                "matched_files": sum(status[d] == "matched" for d in files),
                "unmatched_sources": sorted(
                    i for i in held if status[digests[i]] != "matched"
                ),
                "unheld_sources": sorted(ids - held),
            }
        return checks


_FILE_ACTIONS = {
    "not_supplied": "Locate the registered edition and supply its verified path.",
    "unreadable": "Check the supplied path and authorised read access.",
    "mismatch": "Preserve the differing file and recover the exact registered edition.",
}


def verify_source_files(
    index: Path,
    registry: SourceRegistry,
    required: Collection[str],
) -> dict[str, str]:
    """Validate the whole index but read each selected edition only once."""
    editions = {s.sha256: s for s in registry.records if s.sha256 is not None}
    selected = set(required)
    if not selected:
        msg = "No held editions to check"
        raise ValueError(msg)
    if not selected <= editions.keys():
        msg = "Unregistered source digest"
        raise ValueError(msg)
    paths = _source_paths(index, editions.keys())
    status: dict[str, str] = {}
    for digest in sorted(selected):
        path = paths.get(digest)
        if path is None:
            status[digest] = "not_supplied"
            continue
        try:
            if not path.is_file():
                status[digest] = "unreadable"
                continue
            editions[digest].verify_bytes(path)
        except OSError:
            status[digest] = "unreadable"
        except ValueError:
            status[digest] = "mismatch"
        else:
            status[digest] = "matched"
    return status


def _source_paths(
    index: Path,
    groups: Collection[str],
) -> dict[str, Path | None]:
    """Read a trusted private inventory before opening any selected artifact."""
    paths: dict[str, Path | None] = {}
    with index.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, list[str]())
        if header.count("expected_sha256") != 1 or header.count("verified_path") != 1:
            msg = "Source file index requires expected_sha256 and verified_path"
            raise ValueError(msg)
        key, value = header.index("expected_sha256"), header.index("verified_path")
        for row in reader:
            if len(row) != len(header) or row[key] not in groups or row[key] in paths:
                msg = (
                    "Source file index requires one well-formed row per supplied digest"
                )
                raise ValueError(msg)
            paths[row[key]] = index.parent / row[value] if row[value] else None
    return paths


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


def _advertised_matches(
    salaries: dict[str, SalaryRow],
    portfolio: FineScopePortfolio,
) -> list[dict[str, str]]:
    """Match annual quotations by state and exact cents, separately from selections."""
    by_amount: dict[tuple[str, str], list[str]] = {}
    for salary in salaries.values():
        for endpoint in (salary.lower, salary.upper):
            by_amount.setdefault(
                (salary.jurisdiction, endpoint.workbook_aud),
                [],
            ).append(endpoint.cell)
    matches: list[dict[str, str]] = []
    for target in portfolio.inventory.targets:
        ad = target.advertised_salary
        if ad is None or ad.period != "year":
            continue
        for bound, value in (("lower", ad.lower_aud), ("upper", ad.upper_aud)):
            matches.extend(
                {
                    "scope_id": target.scope_id,
                    "source_id": ad.source_id,
                    "bound": bound,
                    "cell": cell,
                }
                for cell in by_amount.get((target.jurisdiction, value), ())
            )
    return matches


def _link_salaries(
    report: dict[str, object],
    portfolio: FineScopePortfolio,
    root: Path,
    workbook: Path,
) -> None:
    """Join by cell identity, keeping the historical actions and file statuses."""
    path = (root / HISTORICAL_WAGES).resolve()
    if not path.is_relative_to(root.resolve()):
        msg = "Historical wages must be within the coverage root"
        raise ValueError(msg)
    catalog = read_workbook_catalog(workbook, sheet_names=(LABOUR_PRICES_SHEET,))
    salaries = review_salaries(catalog, path.read_bytes(), portfolio.sources)
    rows = TypeAdapter(list[dict[str, object]]).validate_python(
        report["workbook_references"],
    )
    if {row["cell"] for row in rows} != salaries.keys():
        msg = "Historical salary references must match the screening register"
        raise ValueError(msg)
    families = {
        "Lab technician": "technical_assistant",
        "Medical scientist": "health_science_pathology",
        "Admin staff": "administrative_managerial",
        "Bioinformatics staff": "health_science_pathology",
        "Pathologists": "medical",
    }
    target_rows = TypeAdapter(list[dict[str, str]])
    for row in rows:
        salary = salaries[str(row["cell"])]
        targets = target_rows.validate_python(row["linked_broad_scopes"])
        if not targets or any(
            target["jurisdiction"] != salary.jurisdiction
            or target["profession_family"] != families[salary.personnel]
            for target in targets
        ):
            msg = "Salary reference jurisdiction or profession differs from screening"
            raise ValueError(msg)
        row["salary"] = asdict(salary)
        row["depends_on"] = salary.source_ids
    report["workbook_references"] = rows
    report["advertised_salary_matches"] = _advertised_matches(salaries, portfolio)
    report["salary_workbook_sha256"] = catalog.sha256
    inputs = TypeAdapter(dict[str, str]).validate_python(report["input_sha256"])
    report["input_sha256"] = inputs | {HISTORICAL_WAGES: HISTORICAL_WAGES_SHA256}


def main() -> None:
    """Write a new report from the manifest and its declared metadata inputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--verify-files",
        type=Path,
        metavar="CSV",
        help="check held files from a private CSV and exit 1 if incomplete",
    )
    parser.add_argument(
        "--follow-up",
        action="store_true",
        help="write follow-up actions, optionally with --verify-files",
    )
    parser.add_argument(
        "--salary-workbook",
        type=Path,
        help="compare historical pay points with the retained workbook in --follow-up",
    )
    args = parser.parse_args()
    if args.salary_workbook is not None and not args.follow_up:
        parser.error("--salary-workbook requires --follow-up")
    handoff = load_coverage_handoff(args.root)
    if args.verify_files is not None:
        payload = handoff.verify_files(
            args.verify_files,
            follow_up_root=args.root if args.follow_up else None,
        )
    elif args.follow_up:
        payload = build_source_follow_up(handoff, args.root)
    else:
        payload = handoff.payload()
    if args.salary_workbook is not None:
        _link_salaries(
            payload,
            handoff.portfolio,
            args.root,
            args.salary_workbook,
        )
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    if payload["status"] == "incomplete_held_files":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
