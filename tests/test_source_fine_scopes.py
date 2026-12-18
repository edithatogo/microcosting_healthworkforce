# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Finer source targets retain unknowns and do not multiply across sectors."""

from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from microcosting_healthworkforce.source_fine_scopes import (
    AdvertisedSalary,
    FineScope,
    FineScopeInventory,
    FineScopeLink,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import (
    GapTarget,
    ScopeDecision,
    load_scope_review,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_source_registry import source


def _decision() -> ScopeDecision:
    return ScopeDecision("route", "source", "reason", None, "scope needed")


def test_shared_scope_is_counted_once_and_unknowns_remain_unknown() -> None:
    """Two sector links can describe one target without accepting a price."""
    public = GapTarget("QLD", "nursing", "public")
    private = GapTarget("QLD", "nursing", "private")
    other = GapTarget("QLD", "medical", "public")
    item = FineScope(
        scope_id="example",
        jurisdiction="QLD",
        occupation="nurse",
        source_ids=("synthetic-award-1",),
    )
    manifest = FineScopeInventory(
        targets=(item,),
        links=(
            FineScopeLink(scope_id="example", broad=public),
            FineScopeLink(scope_id="example", broad=private),
        ),
    )
    restored = FineScopeInventory.model_validate_json(manifest.model_dump_json())
    review = review_fine_scopes(
        {public: _decision(), private: _decision(), other: _decision()},
        restored,
        SourceRegistry(records=(source(),)),
    )
    assert_that(review.scope_ids == ("example",))
    assert_that(review.link_count == len(manifest.links))
    assert_that(review.unlinked_broad == (other,))
    assert_that("employer" in review.missing_dimensions["example"])
    assert_that("effective_from" in review.missing_dimensions["example"])
    assert_that(review.source_ids == ("synthetic-award-1",))
    assert_that(restored.targets[0].classification is None)


def test_invalid_links_and_unknown_sources_fail_closed() -> None:
    """A link needs a known broad target, a known finer target and a source record."""
    broad = GapTarget("QLD", "nursing", "public")
    item = FineScope(scope_id="example", jurisdiction="QLD", source_ids=("missing",))
    manifest = FineScopeInventory(
        targets=(item,),
        links=(FineScopeLink(scope_id="example", broad=broad),),
    )
    with pytest.raises(ValueError, match="source"):
        review_fine_scopes({broad: _decision()}, manifest, SourceRegistry(records=()))
    with pytest.raises(ValueError, match="broad"):
        review_fine_scopes({}, manifest, SourceRegistry(records=()))
    with pytest.raises(ValidationError, match="scope"):
        FineScopeInventory(
            targets=(item,),
            links=(FineScopeLink(scope_id="unknown", broad=broad),),
        )
    with pytest.raises(ValidationError, match="jurisdiction"):
        FineScopeInventory(
            targets=(item,),
            links=(
                FineScopeLink(
                    scope_id="example",
                    broad=GapTarget("VIC", "nursing", "public"),
                ),
            ),
        )
    with pytest.raises(ValidationError, match="Duplicate"):
        FineScopeInventory(
            targets=(item,),
            links=(FineScopeLink(scope_id="example", broad=broad),) * 2,
        )


def test_dates_and_complete_duplicate_scopes_are_checked() -> None:
    """A known end is exclusive and identical complete targets cannot be doubled."""
    first = FineScope(
        scope_id="first",
        jurisdiction="QLD",
        industrial_system="state",
        employer_class="public employer",
        employer="Example employer",
        occupation="nurse",
        classification="grade 1",
        pay_point="point 1",
        employment_type="ongoing",
        work_pattern="full time",
        instrument_family="example agreement",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
    )
    second = first.model_copy(update={"scope_id": "second"})
    with pytest.raises(ValidationError, match="Duplicate"):
        FineScopeInventory(targets=(first, second), links=())
    with pytest.raises(ValidationError, match="interval"):
        FineScope(
            scope_id="bad",
            jurisdiction="QLD",
            effective_from=date(2026, 1, 1),
            effective_to=date(2026, 1, 1),
        )


def test_published_victorian_review_keeps_study_scopes_unresolved() -> None:
    """Related roles and a published bound do not establish the model's sources."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-victorian-fine-scopes.json").read_text(),
    )
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-victorian-scope-sources.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    result = review_fine_scopes(decisions, inventory, sources)
    ads = {t.scope_id: t for t in inventory.targets if t.advertised_salary}
    assert_that(
        set(ads)
        == {
            "vic-mcri-project-officer",
            "vic-mcri-finance-analyst",
            "vic-mcri-bioinformatician",
            "vic-mcri-research-assistant",
            "vic-vcgs-communications",
            "vic-vcgs-scientist",
            "vic-vcgs-technician",
            "vic-vcgs-software-lead",
            "vic-vcgs-senior-bioinformatics",
        },
    )
    study = {
        t.scope_id
        for t in inventory.targets
        if "victorian-workforce-study-table-s2" in t.source_ids
    }
    assert_that(
        study
        == {
            "victorian-study-administration",
            "victorian-study-bioinformatics",
            "victorian-study-laboratory-technician",
            "victorian-study-medical-scientist",
            "victorian-study-pathologist",
        },
    )
    assert_that(all(record.applicability == "unresolved" for record in sources.records))
    assert_that(
        {
            source_id
            for target in inventory.targets
            if target.scope_id in study
            for source_id in target.source_ids
        }
        == {
            "mcri-athena-swan-2023",
            "vcgs-2021-bioinformatics-comparator",
            "vcgs-2022-technician-comparator",
            "vic-health-allied-admin-agreement-2021-2025",
            "vic-medical-scientists-agreement-2021-2025",
            "vic-medical-specialists-agreement-2022-2026",
            "victorian-workforce-study-table-s2",
        },
    )
    assert_that(
        all(
            {"employer", "classification", "pay_point", "effective_from"}.issubset(
                missing,
            )
            for key, missing in result.missing_dimensions.items()
            if key in study
        ),
    )
    assert_that(
        len(result.unlinked_broad)
        == len(decisions) - len({link.broad for link in inventory.links}),
    )

    assert_that(all(record.holding == "held" for record in sources.records))
    assert_that(
        all(
            {"effective_from", "pay_point"}.issubset(result.missing_dimensions[key])
            for key in ads
        ),
    )
    assert_that({item.source_id for item in sources.records} == set(result.source_ids))
    assert_that(
        {
            k
            for k, t in ads.items()
            if t.advertised_salary and t.advertised_salary.period == "unstated"
        }
        == {
            "vic-vcgs-software-lead",
            "vic-vcgs-senior-bioinformatics",
            "vic-mcri-research-assistant",
        },
    )
    assert_that(
        {
            k
            for k, t in ads.items()
            if t.advertised_salary and t.advertised_salary.pro_rata
        }
        == {"vic-mcri-project-officer"},
    )
    assert_that(
        {k for k, t in ads.items() if not t.classification}
        == {"vic-mcri-project-officer", "vic-mcri-finance-analyst"},
    )


def test_advertised_salary_requires_exact_held_posting() -> None:
    """Reject ambiguous money and a substituted, unrelated or undated posting."""
    ad = AdvertisedSalary(
        source_id="ad",
        source_sha256="a" * 64,
        lower_aud="100.00",
        upper_aud="200.00",
        period="year",
        pro_rata=False,
    )
    for value in ("99.99", "100.001", "100", "0.00"):
        with pytest.raises(ValidationError):
            AdvertisedSalary.model_validate(ad.model_dump() | {"upper_aud": value})
    broad = GapTarget("QLD", "medical", "private")
    target = FineScope(
        scope_id="role",
        jurisdiction="QLD",
        source_ids=("ad",),
        advertised_salary=ad,
    )
    inventory = FineScopeInventory(
        targets=(target,),
        links=(FineScopeLink(scope_id="role", broad=broad),),
    )
    posting = source(
        source_id="ad",
        kind="employer advertisement",
        published_on=date(2025, 12, 1),
        applicability="unresolved",
    )
    for change in (
        {"sha256": "b" * 64},
        {"jurisdiction": "VIC"},
        {"kind": "agreement"},
        {"published_on": None},
        {"authority": "secondary"},
        {"applicability": "verified"},
    ):
        registry = SourceRegistry(records=(posting.model_copy(update=change),))
        with pytest.raises(ValueError, match="advertisement"):
            review_fine_scopes({broad: _decision()}, inventory, registry)
    with pytest.raises(ValidationError, match="linked"):
        FineScope(
            scope_id="role",
            jurisdiction="QLD",
            source_ids=("different",),
            advertised_salary=ad,
        )
