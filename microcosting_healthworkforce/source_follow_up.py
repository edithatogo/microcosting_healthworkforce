# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Derive acquisition and applicability actions from the reviewed source register."""

from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field

if TYPE_CHECKING:
    from pathlib import Path

    from microcosting_healthworkforce.source_coverage_handoff import (
        SourceCoverageHandoff,
    )
    from microcosting_healthworkforce.source_gaps import GapTarget, ScopeDecision
    from microcosting_healthworkforce.source_registry import SourceRecord

HISTORICAL_REGISTER = "conductor/reviews/source-candidate-register-20261106.json"
type _Priority = Literal["historical", "public", "later"]
_PRIORITY = {"historical": 0, "public": 1, "later": 2}
_STUDY_SOURCE_ACTION = (
    "Recover the study's original source, classification and date basis."
)
_HOLDING_ACTIONS = {
    "restricted": ("evidence_custodian", "Check authorized access and reuse terms."),
    "unavailable": ("source_reviewer", "Keep the failure and check an official route."),
    "referenced_only": (
        "source_reviewer",
        "Recover and fingerprint the exact edition.",
    ),
}


class _HeldSourceLink(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    source_id: str = Field(pattern=r"\S")
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    relation: str = Field(pattern=r"\S")
    historical_copy_byte_identity: Literal["unknown"]


class _HistoricalReference(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True, frozen=True)

    candidate_id: str = Field(pattern=r"\S")
    document_class: str = Field(pattern=r"\S")
    holding_status: str = Field(pattern=r"\S")
    applicability_status: str = Field(pattern=r"\S")
    official_identifier_source: str | None
    related_held_sources: tuple[_HeldSourceLink, ...] = ()


class _HistoricalRegister(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True, frozen=True)

    candidate_entries: int
    records: tuple[_HistoricalReference, ...]


def _historical_instruments(
    data: bytes,
    sources: tuple[SourceRecord, ...],
) -> list[dict[str, object]]:
    register = _HistoricalRegister.model_validate_json(data)
    if register.candidate_entries != len(register.records) or len(
        {item.candidate_id.casefold() for item in register.records},
    ) != len(register.records):
        msg = "Historical register count and unique candidate identities must agree"
        raise ValueError(msg)
    rows: list[dict[str, object]] = []
    sources_by_id = {source.source_id: source for source in sources}
    for item in register.records:
        checked_links: list[dict[str, object]] = []
        for link in item.related_held_sources:
            source = sources_by_id.get(link.source_id)
            if source is not None and (
                source.holding != "held" or source.sha256 != link.sha256
            ):
                msg = "Historical links require a matching held source and fingerprint"
                raise ValueError(msg)
            status = "matched" if source is not None else "not_in_handoff"
            checked_links.append(
                {
                    "source_id": link.source_id,
                    "sha256": link.sha256,
                    "relation": link.relation,
                    "historical_copy_byte_identity": link.historical_copy_byte_identity,
                    "handoff_status": status,
                },
            )
        row = item.model_dump(mode="json", exclude_unset=True)
        if item.related_held_sources:
            row["related_held_sources"] = checked_links
        owner = "source_reviewer"
        if item.document_class == "private_correspondence_reference":
            owner = "evidence_custodian"
            action = "Check the authorized retained correspondence with its custodian."
        elif item.document_class == "unidentified_document":
            action = (
                "Resolve the original document identity from the retained source map."
            )
        else:
            action = "Identify and recover the exact edition cited in the source map."
        rows.append(
            {
                **row,
                "priority": "historical",
                "owner_role": owner,
                "next_action": action,
                "depends_on": (item.official_identifier_source,)
                if item.official_identifier_source
                else (),
            },
        )
    return rows


_SERVICE_ACTION = (
    "Confirm the provider, purchased unit, eligibility, dated fee terms and "
    "employment status. Review what the price includes."
)
_TAX_QUESTION = (
    "Does the invoice include GST, fees or employer on-costs? Who bears any "
    "payroll tax, superannuation and insurance, and which costs are already covered?"
)


def _broad_scope(
    target: GapTarget,
    decision: ScopeDecision,
    scope_ids: list[str],
) -> dict[str, object]:
    questions: dict[str, str] = {}
    if (
        target.sector == "contracted_service"
        or decision.source_route == "service_contract_and_employment_status"
    ):
        owner = "service_cost_reviewer"
        action = _SERVICE_ACTION
        questions = {
            "provider_terms": (
                "Which contract or tariff, item, quantity, date and eligibility "
                "evidence support the provider's fee?"
            ),
            "employment_status": (
                "Who supplies the service and what evidence establishes the "
                "employment or contracting relationship?"
            ),
            "tax_and_on_costs": _TAX_QUESTION,
        }
    elif target.sector == "agency_on_hire":
        owner = "applicability_reviewer"
        action = "Review employee entitlements and the host's agency charge separately."
        questions = {
            "employee_entitlement": (
                "Which employer, placement dates, instrument, classification and "
                "applicable pay order determine the worker's entitlements?"
            ),
            "agency_charge": (
                "Which dated agency schedule, billed units, margins and inclusions "
                "determine the host's invoice?"
            ),
            "tax_and_on_costs": _TAX_QUESTION,
        }
    elif decision.scoped_reference is not None:
        owner = "applicability_reviewer"
        action = (
            "Verify the candidate source against the required scope of the appointment."
        )
    else:
        owner = "source_reviewer"
        action = "Define finer scopes and identify the governing source."
    return {
        **asdict(target),
        **asdict(decision),
        "priority": "public" if target.sector == "public" else "later",
        "owner_role": owner,
        "next_action": action,
        "depends_on": scope_ids,
        **({"open_cost_questions": questions} if questions else {}),
    }


def _source_action(record: SourceRecord) -> tuple[str | None, str | None]:
    if record.applicability in {"verified", "not_applicable"}:
        return None, None
    if record.holding != "held":
        return _HOLDING_ACTIONS[record.holding]
    if record.applicability == "conflicting":
        return "source_reviewer", "Resolve conflicting evidence for the dated scope."
    if record.authority != "primary":
        return (
            "source_reviewer",
            "Verify authority against the primary issuer's edition.",
        )
    return (
        "applicability_reviewer",
        "Check employer, classification, and effective or pay dates.",
    )


def _scope_action(sectors: set[str]) -> tuple[str, str]:
    if sectors == {"contracted_service"}:
        return "service_cost_reviewer", _SERVICE_ACTION
    action = "Resolve missing scope and verify the instrument and wage basis."
    if "agency_on_hire" in sectors:
        action += " For on-hire work, verify the agency charge separately."
    if "contracted_service" in sectors:
        action += " For purchased services, review the provider terms separately."
    return "applicability_reviewer", action


def _fine_scopes(
    handoff: SourceCoverageHandoff,
    links: dict[str, list[GapTarget]],
) -> tuple[list[dict[str, object]], dict[str, _Priority]]:
    portfolio = handoff.portfolio
    study_supplements = {
        record.source_id
        for record in portfolio.sources.records
        if record.kind == "study supplement"
    }
    priorities: dict[str, _Priority] = {}
    rows: list[dict[str, object]] = []
    for scope in portfolio.inventory.targets:
        broad = links[scope.scope_id]
        chain = portfolio.related_source_chain(scope.scope_id)
        if study_supplements.intersection(scope.source_ids):
            priority: _Priority = "historical"
            owner = "study_evidence_custodian"
            action = _STUDY_SOURCE_ACTION
        else:
            sectors = {item.sector for item in broad}
            priority = "public" if "public" in sectors else "later"
            owner, action = _scope_action(sectors)
        for source_id in chain:
            if _PRIORITY[priority] < _PRIORITY[priorities.get(source_id, "later")]:
                priorities[source_id] = priority
        rows.append(
            {
                **scope.model_dump(mode="json"),
                "priority": priority,
                "owner_role": owner,
                "next_action": action,
                "depends_on": chain,
                "linked_broad_scopes": [asdict(target) for target in broad],
                "missing_dimensions": portfolio.review.missing_dimensions.get(
                    scope.scope_id,
                    (),
                ),
            },
        )
    return rows, priorities


def _source_editions(
    handoff: SourceCoverageHandoff,
    priorities: dict[str, _Priority],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for record in handoff.portfolio.sources.records:
        owner, action = _source_action(record)
        rows.append(
            {
                **record.model_dump(mode="json"),
                "priority": priorities.get(record.source_id, "later"),
                "owner_role": owner,
                "next_action": action,
                "depends_on": record.supersedes,
            },
        )
    return rows


def build_source_follow_up(
    handoff: SourceCoverageHandoff,
    root: Path,
    *,
    file_checks: dict[GapTarget, dict[str, object]] | None = None,
) -> dict[str, object]:
    """Return next actions alongside the existing source decisions."""
    historical = (root / HISTORICAL_REGISTER).resolve()
    if not historical.is_relative_to(root.resolve()):
        msg = "Historical source register must be within the coverage root"
        raise ValueError(msg)
    historical_data = historical.read_bytes()
    by_scope: defaultdict[str, list[GapTarget]] = defaultdict(list)
    by_broad: defaultdict[GapTarget, list[str]] = defaultdict(list)
    for link in handoff.portfolio.inventory.links:
        by_scope[link.scope_id].append(link.broad)
        by_broad[link.broad].append(link.scope_id)
    references: defaultdict[str, list[GapTarget]] = defaultdict(list)
    for target, decision in handoff.decisions.items():
        for address in decision.legacy_reference_cells:
            references[address].append(target)
    broad: list[dict[str, object]] = []
    for target, decision in handoff.decisions.items():
        row = _broad_scope(target, decision, by_broad[target])
        if file_checks is not None:
            row["file_check"] = file_checks[target]
        broad.append(row)
    fine, priorities = _fine_scopes(handoff, by_scope)
    return {
        "schema_version": 1,
        "status": "review_follow_up",
        "input_sha256": handoff.input_sha256
        | {HISTORICAL_REGISTER: sha256(historical_data).hexdigest()},
        "summary": asdict(handoff.summary),
        "broad_scopes": broad,
        "fine_scopes": fine,
        "source_editions": _source_editions(handoff, priorities),
        "held_fingerprints": handoff.portfolio.held_fingerprints,
        "historical_instruments": _historical_instruments(
            historical_data,
            handoff.portfolio.sources.records,
        ),
        "workbook_references": [
            {
                "cell": address,
                "priority": "historical",
                "owner_role": "study_evidence_custodian",
                "next_action": _STUDY_SOURCE_ACTION,
                "depends_on": [],
                "linked_broad_scopes": [asdict(target) for target in targets],
            }
            for address, targets in references.items()
        ],
    }
