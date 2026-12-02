# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Freeze the reviewed workbook and source metadata as a successor candidate."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_input_lineage import trace_workbook_inputs


def _canonical_json(value: object) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def main(argv: list[str] | None = None) -> None:
    """Write one complete candidate without replacing an existing file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    lineage = trace_workbook_inputs(
        read_workbook_catalog(args.workbook),
        args.root / "data",
    )
    # Reject ambiguous cell addresses before freezing the crosswalk.
    lineage.cells_by_address()
    data = {
        "v1_to_v2": asdict(lineage),
        "source_coverage": load_coverage_handoff(args.root).payload(),
    }
    bundle = {
        "schema_version": 1,
        "status": "candidate",
        "condition_method_id": "annual_salary_components_v1",
        "data_release_sha256": sha256(_canonical_json(data)).hexdigest(),
        "workbook_lineage_sha256": lineage.sha256(),
        "change_log": [
            "Bind the historical field dispositions and reviewed source handoff.",
        ],
        "data": data,
    }
    output: Path = args.output
    with TemporaryDirectory(dir=output.parent) as directory:
        complete = Path(directory) / "candidate.json"
        complete.write_bytes(_canonical_json(bundle) + b"\n")
        output.hardlink_to(complete)


if __name__ == "__main__":
    main()
