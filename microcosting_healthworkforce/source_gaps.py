# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep occupation/sector gap targets separate from source discovery leads."""

import csv
from dataclasses import dataclass, replace
from typing import Literal, cast
lazy from pathlib import Path

lazy from microcosting_healthworkforce.source_registry import SourceRegistry

SCOPE_KEYS = ("jurisdiction", "profession_family", "sector")
REVIEW_FIELDS = (
    "system_route",
    "source_route",
    "default_costing",
    "exclusion_reason",
    "scoped_reference",
    "required_scope",
)


def _nonblank(value: object) -> bool:
    """Check user-supplied text without coercing another type to a label."""
    return isinstance(value, str) and bool(value.strip())


def _canonical_identity(value: object) -> bool:
    """Require an explicit identity without silently changing its spelling."""
    return isinstance(value, str) and bool(value) and value == value.strip()


def _canonical_families(value: object) -> bool:
    """Require a nonempty tuple of distinct canonical profession families."""
    if not isinstance(value, tuple) or not value:
        return False
    seen: set[str] = set()
    for item in cast("tuple[object, ...]", value):
        if not isinstance(item, str) or not _canonical_identity(item):
            return False
        key = item.casefold()
        if key in seen:
            return False
        seen.add(key)
    return True


@dataclass(frozen=True)
class GapTarget:
    """A screening denominator, not a complete employer or occupation census."""

    jurisdiction: str
    profession_family: str
    sector: str

    def __post_init__(self) -> None:
        """Keep blank or padded scope labels out of a screening denominator."""
        if not all(
            _canonical_identity(value)
            for value in (self.jurisdiction, self.profession_family, self.sector)
        ):
            msg = "Gap target identities must be nonblank and canonical"
            raise ValueError(msg)


def _target_key(target: GapTarget) -> tuple[str, str, str]:
    """Detect case-only duplicate scopes without changing their stored labels."""
    return (
        target.jurisdiction.casefold(),
        target.profession_family.casefold(),
        target.sector.casefold(),
    )


@dataclass(frozen=True)
class ScopeDecision:
    """Retain a reviewed source route and the remaining applicability evidence."""

    system_route: str
    source_route: str
    exclusion_reason: str
    scoped_reference: str | None
    required_scope: str
    default_costing: Literal["excluded"] = "excluded"
    legacy_reference_cells: tuple[str, ...] = ()


def _scope_rows(path: Path, required: tuple[str, ...]) -> list[dict[str, str]]:
    """Read the declared CSV fields without allowing ragged or duplicate headers."""
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream)
        headings = next(reader, None)
        if (
            headings is None
            or len(headings) != len(set(headings))
            or not set(required).issubset(headings)
        ):
            message = f"Invalid coverage register headers in {path.name}"
            raise ValueError(message)
        rows: list[dict[str, str]] = []
        for values in reader:
            if not values:
                continue
            if len(values) != len(headings):
                message = f"Invalid coverage row in {path.name}:{reader.line_num}"
                raise ValueError(message)
            rows.append(dict(zip(headings, values, strict=True)))
    return rows


def _gap_target(row: dict[str, str]) -> GapTarget:
    """Resolve the same three-part identity in the screening and review files."""
    if not all(row[key].strip() for key in SCOPE_KEYS):
        message = "Coverage targets require jurisdiction, profession family and sector"
        raise ValueError(message)
    return GapTarget(row["jurisdiction"], row["profession_family"], row["sector"])


def load_scope_review(
    screening_file: Path,
    review_file: Path,
) -> dict[GapTarget, ScopeDecision]:
    """Require one reviewed decision for each target in the screening denominator."""
    screened = _scope_rows(screening_file, SCOPE_KEYS)
    expected = {
        _gap_target(row): tuple(
            ref for ref in row.get("legacy_reference_cells", "").split(";") if ref
        )
        for row in screened
    }
    if (
        not expected
        or len(expected) != len(screened)
        or len({_target_key(target) for target in expected}) != len(expected)
    ):
        message = "Screening register must contain distinct targets"
        raise ValueError(message)
    decisions: dict[GapTarget, ScopeDecision] = {}
    for row in _scope_rows(review_file, SCOPE_KEYS + REVIEW_FIELDS):
        target = _gap_target(row)
        if target not in expected:
            message = f"Unexpected reviewed target: {target}"
            raise ValueError(message)
        if target in decisions:
            message = f"Duplicate reviewed target: {target}"
            raise ValueError(message)
        if row["default_costing"] != "excluded":
            message = f"Review must explicitly exclude default costing for {target}"
            raise ValueError(message)
        if not all(
            row[field].strip()
            for field in (
                "system_route",
                "source_route",
                "exclusion_reason",
                "required_scope",
            )
        ):
            message = (
                f"Reviewed target is missing route, reason or required scope: {target}"
            )
            raise ValueError(message)
        decisions[target] = ScopeDecision(
            system_route=row["system_route"],
            source_route=row["source_route"],
            exclusion_reason=row["exclusion_reason"],
            scoped_reference=row["scoped_reference"].strip() or None,
            required_scope=row["required_scope"],
            legacy_reference_cells=expected[target],
        )
    missing = expected.keys() - decisions.keys()
    if missing:
        message = f"Missing reviewed targets: {len(missing)} of {len(expected)}"
        raise ValueError(message)
    return decisions


@dataclass(frozen=True)
class DiscoveryLead:
    """A potentially relevant item; inclusion does not prove applicability."""

    lead_id: str
    jurisdiction: str
    profession_families: tuple[str, ...]
    sector: str
    title: str
    uri: str


@dataclass(frozen=True)
class ScreenedGap:
    """Link matching leads while preserving unassessed scope and status."""

    target: GapTarget
    lead_ids: tuple[str, ...]
    status: str = "applicability_unassessed"
    candidate_sources: tuple[CandidateSourceLink, ...] = ()


@dataclass(frozen=True)
class CandidateSourceLink:
    """A reasoned association with held bytes, not an applicability decision."""

    target: GapTarget
    source_id: str
    rationale: str


def screen_gaps(
    targets: tuple[GapTarget, ...],
    leads: tuple[DiscoveryLead, ...],
) -> tuple[ScreenedGap, ...]:
    """Associate only explicitly scoped leads without asserting coverage."""
    if len({_target_key(target) for target in targets}) != len(targets):
        msg = "Duplicate gap target"
        raise ValueError(msg)
    if any(
        not all(_nonblank(value) for value in (lead.lead_id, lead.title, lead.uri))
        for lead in leads
    ):
        msg = "Discovery leads require identity, title and URI"
        raise ValueError(msg)
    if any(
        not all(
            _canonical_identity(value)
            for value in (lead.lead_id, lead.jurisdiction, lead.sector)
        )
        or not _canonical_families(lead.profession_families)
        for lead in leads
    ):
        msg = "Discovery lead identity and scope must be nonblank and canonical"
        raise ValueError(msg)
    if len({lead.lead_id.casefold() for lead in leads}) != len(leads):
        msg = "Duplicate discovery lead identity"
        raise ValueError(msg)
    return tuple(
        ScreenedGap(
            target,
            tuple(
                lead.lead_id
                for lead in leads
                if lead.jurisdiction == target.jurisdiction
                and target.profession_family in lead.profession_families
                and lead.sector == target.sector
            ),
        )
        for target in targets
    )


def link_held_candidates(
    screened: tuple[ScreenedGap, ...],
    sources: SourceRegistry,
    links: tuple[CandidateSourceLink, ...],
) -> tuple[ScreenedGap, ...]:
    """Attach explicit held-source candidates without asserting coverage.

    The source jurisdiction must match. Profession, employer, sector,
    effective dates and instrument precedence still require separate review.
    """
    sources = SourceRegistry.model_validate(sources.model_dump())
    targets = {item.target for item in screened}
    if len({_target_key(item.target) for item in screened}) != len(screened):
        msg = "Duplicate screened gap target"
        raise ValueError(msg)
    if any(item.status != "applicability_unassessed" for item in screened):
        msg = "Candidate linking requires unassessed screening status"
        raise ValueError(msg)
    if any(
        link.target != item.target
        for item in screened
        for link in item.candidate_sources
    ):
        msg = "Existing candidate link does not match its screened target"
        raise ValueError(msg)
    all_links = (
        tuple(link for item in screened for link in item.candidate_sources) + links
    )
    by_source = {source.source_id: source for source in sources.records}
    seen: set[tuple[GapTarget, str]] = set()
    for link in all_links:
        key = (link.target, link.source_id)
        source = by_source.get(link.source_id)
        if key in seen:
            msg = "Duplicate candidate source link"
            raise ValueError(msg)
        seen.add(key)
        if (
            link.target not in targets
            or not link.rationale.strip()
            or source is None
            or source.holding != "held"
            or source.jurisdiction != link.target.jurisdiction
        ):
            msg = "Candidate link requires a held source, target, scope and rationale"
            raise ValueError(msg)
    return tuple(
        replace(
            item,
            candidate_sources=tuple(
                link for link in all_links if link.target == item.target
            ),
        )
        for item in screened
    )
