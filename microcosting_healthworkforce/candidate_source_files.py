# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Trace a successor selection to the exact editions used by its inputs."""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from microcosting_healthworkforce.source_coverage_handoff import verify_source_files
from microcosting_healthworkforce.source_registry import SourceRegistry

if TYPE_CHECKING:
    from pathlib import Path

    from microcosting_healthworkforce.condition_candidates import (
        PublishedWageCandidates,
    )
    from microcosting_healthworkforce.source_registry import SourceRecord


@dataclass
class CandidateSourceFiles:
    """Build the direct dependency list alongside the validated candidate rows."""

    registry: SourceRegistry
    uses: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    extra: list[SourceRecord] = field(default_factory=list)

    def link(self, source_id: str, kind: str, key: str) -> None:
        """Preserve the source namespace of each row or crosswalk reference."""
        self.uses.setdefault(source_id, {}).setdefault(kind, []).append(key)

    def include(self, source: SourceRecord, kind: str) -> None:
        """Include an independently registered superannuation edition."""
        self.extra.append(source)
        self.link(source.source_id, "superannuation", kind)

    def wages(self, batch: PublishedWageCandidates, batch_number: int) -> None:
        """Include independent on-call provisions and embedded federal terms."""
        for row in batch.records:
            self.link(row.source_id, "wages", row.candidate_id)
        for position, rule in enumerate(batch.on_call, start=1):
            self.link(rule.source_id, "on_call", f"{batch_number}/{position}")
        if batch.superannuation is not None:
            terms = batch.superannuation.commonwealth
            self.include(terms.rates_source, "rates")
            self.include(terms.qualifying_earnings_source, "qualifying_earnings")

    def report(self, index: Path) -> dict[str, object]:
        """Keep file status separate from candidate data and worker eligibility."""
        by_id = {record.source_id: record for record in self.registry.records}
        for source in self.extra:
            if by_id.setdefault(source.source_id, source) != source:
                msg = "Conflicting source editions in selected inputs"
                raise ValueError(msg)
        registry = SourceRegistry(records=tuple(by_id.values()))
        digests: dict[str, str] = {}
        for key in self.uses:
            record = by_id[key]
            if record.holding != "held" or record.sha256 is None:
                msg = "Candidate input requires a held source"
                raise ValueError(msg)
            digests[key] = record.sha256
        status = verify_source_files(index, registry, digests.values())
        complete = all(value == "matched" for value in status.values())
        return {
            "schema_version": 1,
            "status": "cost_sources_matched" if complete else "incomplete_cost_sources",
            "uses": self.uses,
            "source_sha256": digests,
            "file_status": status,
        }
