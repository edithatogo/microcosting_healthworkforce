# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile reviewed source batches without inferring worker coverage."""

from pathlib import Path

import pytest

from microcosting_healthworkforce.source_fine_scopes import (
    FineScope,
    FineScopeInventory,
    FineScopeLink,
    review_fine_scope_batches,
)
from microcosting_healthworkforce.source_gaps import (
    GapTarget,
    ScopeDecision,
    load_scope_review,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from tests.checks import assert_that
from tests.test_source_registry import source

_BASELINE_COUNTS = (94, 104, 81, 91, 83)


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
    reviews = root / "conductor" / "reviews"
    examples = root / "examples" / "dapane"

    def inventory(name: str) -> FineScopeInventory:
        return FineScopeInventory.model_validate_json((reviews / name).read_text())

    def sources(name: str) -> SourceRegistry:
        return SourceRegistry.model_validate_json((reviews / name).read_text())

    def release(name: str) -> UnitQuoteRelease:
        return UnitQuoteRelease.model_validate_json((examples / name).read_text())

    qld = sources("workforce-qld-hpdo-award-source.json").records + tuple(
        record
        for point in (1, 2)
        for record in release(f"qld-hp3p{point}-release.json").sources.records
    )
    qas = (
        sources("workforce-qas-instruments.json").records
        + release(
            "qas-acp-qualified-release.json",
        ).sources.records
    )
    batches = {
        "victorian-study": (
            inventory("workforce-victorian-fine-scopes.json"),
            sources("workforce-victorian-scope-sources.json"),
        ),
        "qld-hpdo": (
            inventory("workforce-qld-hpdo-fine-scopes.json"),
            SourceRegistry(records=qld),
        ),
        "qld-ambulance": (
            inventory("workforce-qas-acp-qualified-fine-scope.json"),
            SourceRegistry(records=qas),
        ),
        "qld-support": (
            inventory("workforce-qld-support-fine-scopes.json"),
            sources("workforce-qld-support-sources.json"),
        ),
        "sa-ancillary": (
            inventory("workforce-sa-ancillary-fine-scopes.json"),
            sources("workforce-sa-ancillary-source.json"),
        ),
        "sa-aboriginal": (
            inventory("workforce-sa-aboriginal-fine-scopes.json"),
            sources("workforce-sa-aboriginal-sources.json"),
        ),
        "act-health": (
            inventory("workforce-act-role-fine-scopes.json"),
            sources("workforce-act-role-sources.json"),
        ),
        "tas-health": (
            inventory("workforce-tas-role-fine-scopes.json"),
            sources("workforce-tas-role-sources.json"),
        ),
        "anu-psychology": (
            inventory("workforce-anu-psychology-fine-scopes.json"),
            sources("workforce-anu-psychology-sources.json"),
        ),
        "sa-wa-allied": (
            inventory("workforce-sa-wa-allied-fine-scopes.json"),
            sources("workforce-sa-wa-allied-sources.json"),
        ),
        "nt-allied": (
            inventory("workforce-nt-allied-fine-scopes.json"),
            sources("workforce-nt-allied-sources.json"),
        ),
        "nt-public": (
            inventory("workforce-nt-public-role-fine-scopes.json"),
            sources("workforce-nt-public-role-sources.json"),
        ),
        "nsw-public": (
            inventory("workforce-nsw-public-fine-scopes.json"),
            sources("workforce-nsw-public-sources.json"),
        ),
        "vic-public": (
            inventory("workforce-vic-public-role-fine-scopes.json"),
            sources("workforce-vic-public-role-sources.json"),
        ),
        "broader-public": (
            inventory("workforce-public-sector-fine-scopes.json"),
            sources("workforce-public-sector-sources.json"),
        ),
        "research-appointments": (
            inventory("workforce-research-appointments-fine-scopes.json"),
            sources("workforce-research-appointments-sources.json"),
        ),
    }
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    portfolio = review_fine_scope_batches(decisions, batches)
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
