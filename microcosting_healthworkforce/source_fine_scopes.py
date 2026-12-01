# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Link explicitly declared applicability targets to broad source screens.

This inventory is a review aid, not an entitlement or a source-selection
mechanism. A missing date is unknown; it does not mean an open interval.
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Self
lazy from collections.abc import Mapping
lazy from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from microcosting_healthworkforce.source_gaps import GapTarget  # noqa: TC001 - Pydantic resolves this type at runtime.
from microcosting_healthworkforce.source_registry import SourceRegistry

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
    source_ids = {source.source_id for source in sources.records}
    linked_sources = {
        identity for item in inventory.targets for identity in item.source_ids
    }
    if not linked_sources <= source_ids:
        msg = "Scope refers to an unknown source"
        raise ValueError(msg)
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
