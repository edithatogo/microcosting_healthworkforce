# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Link explicitly declared applicability targets to broad source screens.

This inventory is a review aid, not an entitlement or a source-selection
mechanism. A missing date is unknown; it does not mean an open interval.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING, Literal, Self
lazy from collections.abc import Mapping
lazy from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from microcosting_healthworkforce.source_gaps import GapTarget  # noqa: TC001 - Pydantic resolves this type at runtime.
from microcosting_healthworkforce.source_registry import SourceRecord, SourceRegistry

if TYPE_CHECKING:
    from microcosting_healthworkforce.source_gaps import ScopeDecision

_DIMENSIONS = (
    "industrial_system",
    "employer_class",
    "employer",
    "occupation",
    "classification",
    "pay_point",
    "employment_type",
    "work_pattern",
    "instrument_family",
    "effective_from",
    "effective_to",
)


class AdvertisedSalary(BaseModel):
    """Store quoted endpoints separately from an appointed pay point."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    source_id: str
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    lower_aud: str = Field(pattern=r"^(0|[1-9][0-9]*)\.[0-9]{2}$")
    upper_aud: str = Field(pattern=r"^(0|[1-9][0-9]*)\.[0-9]{2}$")
    period: Literal["year", "unstated"]
    pro_rata: bool

    @model_validator(mode="after")
    def valid_range(self) -> Self:
        """Reject reversed or nonpositive advertised ranges."""
        if not 0 < Decimal(self.lower_aud) <= Decimal(self.upper_aud):
            msg = "Expected a positive ordered advertised range"
            raise ValueError(msg)
        return self

    def check_source(self, record: SourceRecord, jurisdiction: str) -> None:
        """Require the same dated posting even if the registry is revised."""
        if (
            record.kind != "employer advertisement"
            or record.holding != "held"
            or record.authority != "primary"
            or record.applicability != "unresolved"
            or record.published_on is None
            or record.sha256 != self.source_sha256
            or record.jurisdiction != jurisdiction
        ):
            msg = "Expected a matching held employer advertisement"
            raise ValueError(msg)


class FineScope(BaseModel):
    """A declared target; null dimensions remain unresolved, not wildcards."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    scope_id: str = Field(min_length=1)
    jurisdiction: str = Field(min_length=1)
    industrial_system: str | None = None
    employer_class: str | None = None
    employer: str | None = None
    occupation: str | None = None
    classification: str | None = None
    pay_point: str | None = None
    employment_type: str | None = None
    work_pattern: str | None = None
    instrument_family: str | None = None
    effective_from: date | None = None
    effective_to: date | None = None
    source_ids: tuple[str, ...] = ()
    advertised_salary: AdvertisedSalary | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )

    @model_validator(mode="after")
    def linked_advertisement(self) -> Self:
        """Keep the posting in the scope's file verification chain."""
        if (
            self.advertised_salary
            and self.advertised_salary.source_id not in self.source_ids
        ):
            msg = "Salary advertisement must be linked to the scope"
            raise ValueError(msg)
        return self

    @field_validator(
        "scope_id",
        "jurisdiction",
        "industrial_system",
        "employer_class",
        "employer",
        "occupation",
        "classification",
        "pay_point",
        "employment_type",
        "work_pattern",
        "instrument_family",
    )
    @classmethod
    def canonical_label(cls, value: str | None) -> str | None:
        """Reject blank or padded labels without rewriting evidence."""
        if value is not None and (not value or value != value.strip()):
            msg = "Scope labels must be nonblank and unpadded"
            raise ValueError(msg)
        return value

    @field_validator("source_ids")
    @classmethod
    def unique_sources(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Avoid duplicate or ambiguous source references."""
        if any(not item or item != item.strip() for item in value) or len(
            {item.casefold() for item in value},
        ) != len(value):
            msg = "Source IDs must be distinct, nonblank and unpadded"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def valid_interval(self) -> Self:
        """When both ends are known, require a nonempty half-open interval."""
        if (
            self.effective_from is not None
            and self.effective_to is not None
            and self.effective_to <= self.effective_from
        ):
            msg = "Effective interval must be nonempty"
            raise ValueError(msg)
        return self


class FineScopeLink(BaseModel):
    """Associate a review target with a broad screen, not a confirmed role."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    scope_id: str
    broad: GapTarget


class FineScopeInventory(BaseModel):
    """A portable set of declared targets and their many-to-many links."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    schema_version: Literal[1] = 1
    targets: tuple[FineScope, ...]
    links: tuple[FineScopeLink, ...]

    @model_validator(mode="after")
    def validate_inventory(self) -> Self:
        """Reject ambiguous identities, invalid links and orphaned targets."""
        targets = {item.scope_id: item for item in self.targets}
        if len({item.scope_id.casefold() for item in self.targets}) != len(
            self.targets,
        ):
            msg = "Duplicate scope identity"
            raise ValueError(msg)

        complete: set[tuple[str, ...]] = set()
        for item in self.targets:
            values = tuple(getattr(item, name) for name in _DIMENSIONS)
            if all(value is not None for value in values):
                identity = (
                    item.jurisdiction.casefold(),
                    *(str(value).casefold() for value in values),
                )
                if identity in complete:
                    msg = "Duplicate complete scope"
                    raise ValueError(msg)
                complete.add(identity)

        seen: set[tuple[str, GapTarget]] = set()
        for link in self.links:
            target = targets.get(link.scope_id)
            if target is None:
                msg = "Link refers to an unknown scope"
                raise ValueError(msg)
            if target.jurisdiction != link.broad.jurisdiction:
                msg = "Link jurisdiction does not match scope jurisdiction"
                raise ValueError(msg)
            key = (link.scope_id, link.broad)
            if key in seen:
                msg = "Duplicate scope link"
                raise ValueError(msg)
            seen.add(key)
        if set(targets) != {link.scope_id for link in self.links}:
            msg = "Every scope needs a broad review link"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class FineScopeReview:
    """Describe declared targets and missing information, not accepted coverage."""

    scope_ids: tuple[str, ...]
    link_count: int
    unlinked_broad: tuple[GapTarget, ...]
    missing_dimensions: dict[str, tuple[str, ...]]
    source_ids: tuple[str, ...]


def review_fine_scopes(
    decisions: Mapping[GapTarget, ScopeDecision],
    inventory: FineScopeInventory,
    sources: SourceRegistry,
) -> FineScopeReview:
    """Check explicit links against reviewed screens and a source registry.

    Sources are related records only. Neither a link nor source-level
    applicability determines the target's eligibility, price or entitlement.
    """
    inventory = FineScopeInventory.model_validate_json(inventory.model_dump_json())
    sources = SourceRegistry.model_validate_json(sources.model_dump_json())
    if any(link.broad not in decisions for link in inventory.links):
        msg = "Link refers to an unknown broad target"
        raise ValueError(msg)
    by_id = {source.source_id: source for source in sources.records}
    linked_sources = {
        identity for item in inventory.targets for identity in item.source_ids
    }
    if not linked_sources <= by_id.keys():
        msg = "Scope refers to an unknown source"
        raise ValueError(msg)
    for target in inventory.targets:
        if ad := target.advertised_salary:
            ad.check_source(by_id[ad.source_id], target.jurisdiction)
    linked_broad = {link.broad for link in inventory.links}
    return FineScopeReview(
        scope_ids=tuple(sorted(item.scope_id for item in inventory.targets)),
        link_count=len(inventory.links),
        unlinked_broad=tuple(
            sorted(
                decisions.keys() - linked_broad,
                key=lambda item: (
                    item.jurisdiction,
                    item.profession_family,
                    item.sector,
                ),
            ),
        ),
        missing_dimensions={
            item.scope_id: tuple(
                name for name in _DIMENSIONS if getattr(item, name) is None
            )
            for item in sorted(inventory.targets, key=lambda value: value.scope_id)
        },
        source_ids=tuple(sorted(linked_sources)),
    )


@dataclass(frozen=True)
class FineScopePortfolio:
    """Reconciled declared targets, source records and their batch provenance."""

    inventory: FineScopeInventory
    sources: SourceRegistry
    review: FineScopeReview
    scope_batches: dict[str, tuple[str, ...]]
    source_batches: dict[str, tuple[str, ...]]

    def targets_for(self, broad: GapTarget) -> tuple[FineScope, ...]:
        """Return declared review targets for a known broad cell, not coverage."""
        linked = {link.broad for link in self.inventory.links}
        if broad not in linked and broad not in self.review.unlinked_broad:
            msg = "Unknown broad target"
            raise ValueError(msg)
        identities = {
            link.scope_id for link in self.inventory.links if link.broad == broad
        }
        return tuple(
            item for item in self.inventory.targets if item.scope_id in identities
        )

    def related_source_chain(self, scope_id: str) -> tuple[str, ...]:
        """Return directly related IDs and supersession ancestors, not eligibility."""
        target = next(
            (item for item in self.inventory.targets if item.scope_id == scope_id),
            None,
        )
        if target is None:
            msg = "Unknown fine scope"
            raise ValueError(msg)
        by_id = {record.source_id: record for record in self.sources.records}
        seen: set[str] = set()
        pending = list(target.source_ids)
        while pending:
            identity = pending.pop()
            if identity not in seen:
                seen.add(identity)
                pending.extend(by_id[identity].supersedes)
        return tuple(sorted(seen))

    @property
    def held_fingerprints(self) -> dict[str, tuple[str, ...]]:
        """Group held records by identical bytes, not by acquisition or coverage."""
        groups: dict[str, list[str]] = {}
        for record in self.sources.records:
            if record.sha256 is not None:
                groups.setdefault(record.sha256, []).append(record.source_id)
        return {
            digest: tuple(sorted(identities))
            for digest, identities in sorted(groups.items())
        }


def review_fine_scope_batches(
    decisions: Mapping[GapTarget, ScopeDecision],
    batches: Mapping[str, tuple[FineScopeInventory, SourceRegistry]],
) -> FineScopePortfolio:
    """Combine individually validated batches while retaining their provenance.

    Equal IDs must describe equal records; case variants or conflicting records
    fail closed. Different IDs with the same hash remain separate records. A
    shared target or source is counted once, regardless of the number of links.
    The resulting links and source chains are leads, not qualified coverage.
    """
    if (
        not batches
        or any(not name or name != name.strip() for name in batches)
        or len({name.casefold() for name in batches}) != len(batches)
    ):
        msg = "Source batches require distinct, nonblank, unpadded names"
        raise ValueError(msg)

    targets: dict[str, FineScope] = {}
    sources: dict[str, SourceRecord] = {}
    links: set[tuple[str, GapTarget]] = set()
    scope_names: dict[str, set[str]] = {}
    source_names: dict[str, set[str]] = {}
    for batch_name, (inventory, registry) in sorted(batches.items()):
        review_fine_scopes(decisions, inventory, registry)
        for item in inventory.targets:
            key = item.scope_id.casefold()
            if key in targets and targets[key] != item:
                msg = "Conflicting fine scope identity across batches"
                raise ValueError(msg)
            targets[key] = item
            scope_names.setdefault(item.scope_id, set()).add(batch_name)
        for record in registry.records:
            key = record.source_id.casefold()
            if key in sources and sources[key] != record:
                msg = "Conflicting source identity across batches"
                raise ValueError(msg)
            sources[key] = record
            source_names.setdefault(record.source_id, set()).add(batch_name)
        links.update((link.scope_id, link.broad) for link in inventory.links)

    combined_inventory = FineScopeInventory(
        targets=tuple(sorted(targets.values(), key=lambda item: item.scope_id)),
        links=tuple(
            FineScopeLink(scope_id=scope_id, broad=broad)
            for scope_id, broad in sorted(
                links,
                key=lambda pair: (
                    pair[0],
                    pair[1].jurisdiction,
                    pair[1].profession_family,
                    pair[1].sector,
                ),
            )
        ),
    )
    combined_sources = SourceRegistry(
        records=tuple(sources[key] for key in sorted(sources)),
    )
    return FineScopePortfolio(
        inventory=combined_inventory,
        sources=combined_sources,
        review=review_fine_scopes(decisions, combined_inventory, combined_sources),
        scope_batches={key: tuple(sorted(value)) for key, value in scope_names.items()},
        source_batches={
            key: tuple(sorted(value)) for key, value in source_names.items()
        },
    )
