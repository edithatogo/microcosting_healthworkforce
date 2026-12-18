# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Import privately held, source-linked wage columns as review candidates."""

import argparse
import csv
import json
from hashlib import sha256
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from pydantic import BaseModel, ConfigDict, Field

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.source_registry import SourceRegistry

_REQUIRED = {"candidate_id", "classification", "citation", "trigger_on", "date_basis"}
_UNITS = ("year", "fortnight", "week", "hour")
_OPTIONAL = {*_UNITS, "last_published_day"}


class _HoursReview(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    source_sha256: str
    csv_sha256: str
    ordinary_hours: tuple[dict[str, object], ...] = Field(min_length=1)

    def check_inputs(self, content: bytes, source_sha256: str) -> None:
        """Check the review envelope before the batch validates its terms."""
        if (
            self.source_sha256 != source_sha256
            or self.csv_sha256 != sha256(content).hexdigest()
        ):
            msg = "Ordinary hours must match the reviewed source and wage CSV"
            raise ValueError(msg)
        for term in self.ordinary_hours:
            share = term.get("fortnightly_share")
            if share is not None and not isinstance(share, str):
                msg = "Provide the fortnightly share as an exact string"
                raise ValueError(msg)


def import_wages(
    content: bytes,
    sources: SourceRegistry,
    source_id: str,
    source_file: Path,
    *,
    ordinary_hours: bytes | None = None,
) -> PublishedWageCandidates:
    """Validate one held source and retain each supplied price column exactly.

    The caller reviews the extraction, dates and applicability. Matching source
    bytes bind an edition; they do not establish that the CSV was transcribed
    correctly or that a rate applies to a particular worker.
    """
    sources = SourceRegistry.model_validate(sources.model_dump())
    source = next(
        (item for item in sources.records if item.source_id == source_id),
        None,
    )
    if source is None or source.sha256 is None:
        msg = "A held source identity and hash are required"
        raise ValueError(msg)
    source.verify_bytes(source_file)

    try:
        reader = csv.reader(
            StringIO(content.decode("utf-8-sig"), newline=""),
            strict=True,
        )
        header = next(reader, None)
        if (
            not header
            or len(header) != len(set(header))
            or not set(header) >= _REQUIRED
            or set(header) - _REQUIRED - _OPTIONAL
            or not set(header).intersection(_UNITS)
        ):
            msg = "Wage CSV requires unique known headers and at least one unit"
            raise ValueError(msg)
        records: list[dict[str, object]] = []
        for values in reader:
            if not values:
                continue
            if len(values) != len(header) or any(
                value != value.strip() for value in values
            ):
                msg = "Wage CSV rows require the declared columns without padding"
                raise ValueError(msg)
            row = dict(zip(header, values, strict=True))
            record: dict[str, object] = {name: row[name] for name in _REQUIRED}
            record.update(
                source_id=source.source_id,
                source_sha256=source.sha256,
                amounts_aud={unit: row[unit] for unit in _UNITS if row.get(unit)},
            )
            if row.get("last_published_day"):
                record["last_published_day"] = row["last_published_day"]
            records.append(record)
    except csv.Error as error:
        msg = "Invalid wage CSV"
        raise ValueError(msg) from error

    payload: dict[str, object] = {"records": records}
    if ordinary_hours is not None:
        review = _HoursReview.model_validate_json(ordinary_hours)
        review.check_inputs(content, source.sha256)
        payload["ordinary_hours"] = review.ordinary_hours
    batch = PublishedWageCandidates.model_validate_json(json.dumps(payload))
    batch.check_sources(sources)
    return batch


def main(argv: list[str] | None = None) -> None:
    """Write a new candidate file without replacing an existing output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--source-file", type=Path, required=True)
    parser.add_argument(
        "--ordinary-hours",
        type=Path,
        help="Reviewed hours JSON bound to the source and CSV hashes",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    sources = SourceRegistry.model_validate_json(args.sources.read_bytes())
    batch = import_wages(
        args.input.read_bytes(),
        sources,
        args.source_id,
        args.source_file,
        ordinary_hours=args.ordinary_hours.read_bytes()
        if args.ordinary_hours
        else None,
    )
    with TemporaryDirectory(dir=args.output.parent) as directory:
        complete = Path(directory) / "candidates.json"
        complete.write_text(batch.model_dump_json(indent=2) + "\n", encoding="utf-8")
        args.output.hardlink_to(complete)


if __name__ == "__main__":
    main()
