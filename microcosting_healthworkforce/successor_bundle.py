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
    PublishedWageCandidates,
)
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_input_lineage import trace_workbook_inputs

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


def _read_candidate(
    root: Path,
    selected: Path | None,
    default: Path | None = None,
) -> bytes | None:
    """Read an explicit candidate or an existing optional default in the root."""
    relative = selected or default
    if relative is None:
        return None
    root = root.resolve()
    path = (root / relative).resolve()
    if selected is None and not path.exists():
        return None
    if not path.is_relative_to(root):
        msg = "Published candidates must be within the source root"
        raise ValueError(msg)
    return path.read_bytes()


def _wage_changes(wage_candidates: PublishedWageCandidates) -> list[str]:
    """Describe the wage and condition data bound to the candidate."""
    changes: list[str] = []
    date_bases = {row.date_basis for row in wage_candidates.records}
    if "first_full_pay_period" in date_bases:
        changes.append(
            "Bind published wage candidates and their pay-period triggers.",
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


def main(argv: list[str] | None = None) -> None:
    """Write one complete candidate without replacing an existing file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--wage-candidates",
        type=Path,
        help="reviewed wage candidate JSON within the source root",
    )
    parser.add_argument(
        "--allowance-candidates",
        type=Path,
        help="reviewed allowance schedule JSON within the source root",
    )
    args = parser.parse_args(argv)
    raw_wages = _read_candidate(
        args.root,
        args.wage_candidates,
        _DEFAULT_WAGE_CANDIDATES,
    )
    raw_allowances = _read_candidate(args.root, args.allowance_candidates)
    lineage = trace_workbook_inputs(
        read_workbook_catalog(args.workbook),
        args.root / "data",
    )
    # Reject ambiguous cell addresses before freezing the crosswalk.
    lineage.cells_by_address()
    coverage = load_coverage_handoff(args.root)
    data = {
        "v1_to_v2": asdict(lineage),
        "source_coverage": coverage.payload(),
    }
    changes = ["Bind the historical field dispositions and reviewed source handoff."]
    if raw_wages is not None:
        wage_candidates = PublishedWageCandidates.model_validate_json(raw_wages)
        wage_candidates.check_sources(coverage.portfolio.sources)
        data["published_wages"] = {
            **wage_candidates.model_dump(mode="json"),
            "input_sha256": sha256(raw_wages).hexdigest(),
        }
        changes.extend(_wage_changes(wage_candidates))
    if raw_allowances is not None:
        allowance_candidates = PublishedAllowanceCandidates.model_validate_json(
            raw_allowances,
        )
        allowance_candidates.check_sources(coverage.portfolio.sources)
        data["published_allowances"] = {
            **allowance_candidates.model_dump(mode="json"),
            "input_sha256": sha256(raw_allowances).hexdigest(),
        }
        changes.append("Bind published allowance grids and unresolved rate references.")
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
