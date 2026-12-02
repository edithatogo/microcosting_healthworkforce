# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile reviewed source batches without inferring worker coverage."""

from datetime import date
from pathlib import Path

import pytest

from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.source_fine_scopes import (
    FineScope,
    FineScopeInventory,
    FineScopeLink,
    review_fine_scope_batches,
)
from microcosting_healthworkforce.source_gaps import (
    GapTarget,
    ScopeDecision,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_source_gaps import SCOPED_REFERENCES, SCREENED_TARGETS
from tests.test_source_registry import source

_BASELINE_COUNTS = (153, 165, 137, 152, 144)


def test_shared_scopes_sources_and_lineage_remain_distinct_from_coverage() -> None:
    """Multiple links and source IDs do not multiply targets or acquired bytes."""
    public = GapTarget("QLD", "nursing", "public")
    private = GapTarget("QLD", "nursing", "private")
    other = GapTarget("QLD", "medical", "public")
    decision = ScopeDecision("route", "source", "reason", None, "scope needed")
    shared = FineScope(
        scope_id="example",
        jurisdiction="QLD",
        occupation="nurse",
        source_ids=("successor",),
    )
    earlier = source(source_id="earlier")
    later = source(source_id="successor", supersedes=("earlier",))
    registry = SourceRegistry(records=(earlier, later))
    first = FineScopeInventory(
        targets=(shared,),
        links=(FineScopeLink(scope_id="example", broad=public),),
    )
    second = FineScopeInventory(
        targets=(shared,),
        links=(FineScopeLink(scope_id="example", broad=private),),
    )
    portfolio = review_fine_scope_batches(
        {public: decision, private: decision, other: decision},
        {"first": (first, registry), "second": (second, registry)},
    )
    assert_that(portfolio.review.scope_ids == ("example",))
    assert_that(portfolio.review.link_count == len(first.links) + len(second.links))
    assert_that(portfolio.review.unlinked_broad == (other,))
    assert_that(portfolio.scope_batches["example"] == ("first", "second"))
    assert_that(portfolio.source_batches["earlier"] == ("first", "second"))
    assert_that(portfolio.related_source_chain("example") == ("earlier", "successor"))
    assert_that(portfolio.held_fingerprints == {"a" * 64: ("earlier", "successor")})
    assert_that(portfolio.targets_for(public) == (shared,))
    assert_that(portfolio.targets_for(other) == ())
    assert_that("employer" in portfolio.review.missing_dimensions["example"])
    with pytest.raises(ValueError, match="broad"):
        portfolio.targets_for(GapTarget("VIC", "nursing", "public"))
    with pytest.raises(ValueError, match="scope"):
        portfolio.related_source_chain("missing")


def test_conflicting_cross_batch_identities_are_rejected() -> None:
    """A reused ID cannot silently refer to different evidence or targets."""
    broad = GapTarget("QLD", "nursing", "public")
    decision = ScopeDecision("route", "source", "reason", None, "scope needed")
    record = source()
    target = FineScope(
        scope_id="example",
        jurisdiction="QLD",
        source_ids=(record.source_id,),
    )
    link = FineScopeLink(scope_id="example", broad=broad)
    inventory = FineScopeInventory(targets=(target,), links=(link,))
    registry = SourceRegistry(records=(record,))
    different_target = FineScopeInventory(
        targets=(target.model_copy(update={"occupation": "nurse"}),),
        links=(link,),
    )
    different_source = SourceRegistry(
        records=(source(source_id=record.source_id, title="Different source"),),
    )
    for other in ((different_target, registry), (inventory, different_source)):
        with pytest.raises(ValueError, match="Conflicting"):
            review_fine_scope_batches(
                {broad: decision},
                {"one": (inventory, registry), "two": other},
            )
    with pytest.raises(ValueError, match="batch"):
        review_fine_scope_batches(
            {broad: decision},
            {"one": (inventory, registry), "One": (inventory, registry)},
        )
    missing_ancestor = registry.model_copy(
        update={
            "records": (record.model_copy(update={"supersedes": ("missing",)}),),
        },
    )
    with pytest.raises(ValueError, match="unknown source supersession"):
        review_fine_scope_batches(
            {broad: decision},
            {"one": (inventory, missing_ancestor)},
        )


def test_current_batches_reconcile_with_original_decisions() -> None:
    """Exercise the actual reviewed inventories and their source dependencies."""
    root = Path(__file__).resolve().parents[1]
    handoff = load_coverage_handoff(root)
    decisions = handoff.decisions
    portfolio = handoff.portfolio
    assert_that(handoff.summary.total.targets == SCREENED_TARGETS)
    assert_that(handoff.summary.total.with_reference == SCOPED_REFERENCES)
    assert_that(handoff.payload()["status"] == "candidate")
    assert_that(
        (
            len(portfolio.inventory.targets),
            len(portfolio.inventory.links),
            len({link.broad for link in portfolio.inventory.links}),
            len(portfolio.sources.records),
            len(portfolio.held_fingerprints),
        )
        == _BASELINE_COUNTS,
    )
    assert_that(
        all(decision.default_costing == "excluded" for decision in decisions.values()),
    )
    assert_that(
        all(
            decision.scoped_reference is not None
            for target, decision in decisions.items()
            if target.sector == "public"
        ),
    )
    sources = {record.source_id: record for record in portfolio.sources.records}
    rural_sources = ("tas-rural-medical-2025", "tas-rural-medical-2025-decision")
    rural_scope = "tas-rural-medical-2025-employer-approved-recall"
    assert_that(portfolio.related_source_chain(rural_scope) == rural_sources)
    assert_that(
        all(
            sources[source_id].holding == "held"
            and sources[source_id].applicability == "unresolved"
            for source_id in rural_sources
        ),
    )
    previous = sources["wa-pacts-2020-agreement"]
    historical = sources["wa-pacts-2022-agreement"]
    successor = sources["wa-pacts-2024-agreement"]
    assert_that(
        previous.effective_to == historical.effective_from == date(2022, 12, 16),
    )
    assert_that(
        historical.effective_to == successor.effective_from == date(2025, 3, 19),
    )
    assert_that(
        portfolio.related_source_chain("wa-pacts-2022-workbook-medical-scientist")
        == (previous.source_id, historical.source_id),
    )
    assert_that(
        portfolio.related_source_chain("wa-pacts-medical-scientist")
        == (previous.source_id, historical.source_id, successor.source_id),
    )
    nt_research_nurse = portfolio.targets_for(
        GapTarget("NT", "nursing_midwifery", "research_academic"),
    )
    assert_that(len(nt_research_nurse) == 1)
    assert_that(
        nt_research_nurse
        == portfolio.targets_for(GapTarget("NT", "research_academic", "public")),
    )
    assert_that(all(portfolio.review.missing_dimensions.values()))
    assert_that(
        "employer"
        in portfolio.review.missing_dimensions["victorian-study-laboratory-technician"],
    )
    assert_that(
        "classification"
        in portfolio.review.missing_dimensions["victorian-study-bioinformatics"],
    )
