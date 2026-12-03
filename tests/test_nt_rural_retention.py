# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify NT medical clause 32 selection and its exact unit-pricing path."""

import json
from datetime import date, datetime, timedelta
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_candidates import (
    PublishedAllowanceCandidates,
)
from microcosting_healthworkforce.nt_rural_retention import (
    NTRuralRetentionRequest,
    price_nt_rural_retention,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import NTRuralRetentionRun, main
from tests.checks import assert_that


@pytest.fixture
def release() -> UnitQuoteRelease:
    """Use published amounts with a fictional reviewed NT specialist scope."""
    reviews = Path(__file__).resolve().parents[1] / "conductor/reviews"
    table = PublishedAllowanceCandidates.model_validate_json(
        (reviews / "workforce-nt-medical-allowance-source-rates.json").read_bytes(),
    )
    registry = SourceRegistry.model_validate_json(
        (reviews / "workforce-public-sector-sources.json").read_bytes(),
    )
    table.check_sources(registry)
    source = next(row for row in registry.records if row.source_id == table.source_id)
    scope = source.model_dump(mode="json", exclude_none=True) | {
        "applicability": "verified",
        "classifications": ["SMO2.1"],
        "verified_through": "2027-01-14",
        "reason": "Fictional reviewed specialist and declared Darwin pay period.",
    }
    components = {
        "rural-attraction-level-1",
        "rural-combined-level-1",
        "rural-retention-level-1",
        "correctional-darwin",
    }
    return UnitQuoteRelease.model_validate_json(
        json.dumps(
            {
                "release_id": "fictional-nt-rural-medical",
                "currency": "AUD",
                "as_known_on": "2026-12-03",
                "jurisdiction": "NT",
                "employer": "NT Department of Health",
                "classification": "SMO2.1",
                "sources": {"records": [scope]},
                "quotes": [
                    {
                        "quote_id": row.allowance_id,
                        "component": row.allowance_id,
                        "unit": (
                            "earned_lump_sum"
                            if row.payment_basis == "lump_sum"
                            else row.unit
                        ),
                        "amount": amount,
                        "starts_on": "2026-10-20",
                        "ends_on": "2027-01-14",
                        "known_from": "2026-11-06",
                        "source_id": table.source_id,
                        "source_sha256": table.source_sha256,
                        "citation": row.citation,
                        "status": "accepted",
                    }
                    for schedule in table.schedules
                    for row in schedule.rates
                    if row.allowance_id in components
                    for column, amount in zip(
                        schedule.columns,
                        row.amounts_aud,
                        strict=True,
                    )
                    if column.trigger_on == date(2026, 3, 12)
                ],
            },
        ),
    )


@pytest.fixture
def assessment(release: UnitQuoteRelease) -> NTRuralRetentionRequest:
    """Supply a protected cycle with five days of correctional service."""
    return NTRuralRetentionRequest.model_validate_json(
        json.dumps(
            {
                "mode": "nt_rural_retention",
                "fortnight_starts_on": "2026-11-10",
                "retention_due_on": "2026-11-17",
                "protected_transition": True,
                "source_sha256": release.sources.records[0].sha256,
                "service": [
                    {
                        "starts_on": "2025-11-17",
                        "ends_on": "2026-11-12",
                        "category": "regional",
                    },
                    {
                        "starts_on": "2026-11-12",
                        "ends_on": "2026-11-17",
                        "category": "correctional",
                    },
                ],
                "portions": [
                    {
                        "portion_id": identity,
                        "starts_at": f"{start}T00:00:00+09:30",
                        "ends_at": f"{end}T00:00:00+09:30",
                        "full_time_share": share,
                        "activity": activity,
                        "level": level,
                    }
                    for identity, start, end, share, activity, level in (
                        (
                            "before",
                            "2026-11-10",
                            "2026-11-12",
                            "1/7",
                            "regional",
                            1,
                        ),
                        (
                            "correctional",
                            "2026-11-12",
                            "2026-11-17",
                            "5/14",
                            "darwin_corrections",
                            None,
                        ),
                        (
                            "after",
                            "2026-11-17",
                            "2026-11-24",
                            "1/2",
                            "regional",
                            1,
                        ),
                    )
                ],
                "retention": {
                    "level": 1,
                    "reviewed_share": "1",
                    "correctional_exclusion": "5/365",
                    "basis": "Reviewed five-day exclusion for the example",
                },
                "quantity_kind": "analyst_assumption",
                "basis": "Reviewed fictional Level 1 protected due date",
            },
        ),
    )


def test_nt_rural_retention_prices_the_protected_due_fortnight(
    tmp_path: Path,
    release: UnitQuoteRelease,
    assessment: NTRuralRetentionRequest,
) -> None:
    """One source-backed passage through ordinary, correctional and combined pay."""
    release_path = tmp_path / "release.json"
    request_path = tmp_path / "request.json"
    output_path = tmp_path / "output.json"
    release_path.write_text(release.model_dump_json(), encoding="utf-8")
    raw = assessment.model_dump_json().encode()
    request_path.write_bytes(raw)
    assert_that(
        main(
            [
                "--release",
                str(release_path),
                "--request",
                str(request_path),
                "--output",
                str(output_path),
            ],
        )
        == 0,
    )
    observed = TypeAdapter(NTRuralRetentionRun).validate_json(output_path.read_bytes())
    result = observed.result
    assert_that(observed.request_sha256 == sha256(raw).hexdigest())
    assert_that((result.service_days, result.correctional_service_days) == (365, 5))
    assert_that(
        [row.quote.component for row in result.prices.rows]
        == [
            "rural-attraction-level-1",
            "correctional-darwin",
            "rural-combined-level-1",
            "rural-retention-level-1",
        ],
    )
    expected = (
        Fraction(182844, 2191),
        Fraction(2020470, 2191),
        Fraction(228534, 313),
        Fraction(1645344, 73),
    )
    assert_that(tuple(row.cost for row in result.prices.rows) == expected)
    assert_that(result.prices.total == sum(expected))


def test_nt_rural_retention_preserves_excluded_portions(
    release: UnitQuoteRelease,
    assessment: NTRuralRetentionRequest,
) -> None:
    """Away leave and other duties at a correctional site retain separate exclusions."""
    first, correctional, last = assessment.portions
    request = assessment.model_copy(
        update={
            "protected_transition": False,
            "portions": (
                first.model_copy(
                    update={"activity": "study_or_sabbatical_away", "level": None},
                ),
                correctional.model_copy(update={"activity": "other_corrections"}),
                last,
            ),
        },
    )
    result = price_nt_rural_retention(release, request)
    correctional_days = 5
    assert_that(result.correctional_service_days == correctional_days)
    assert_that(
        [row.component for row in result.selections]
        == [
            None,
            None,
            "rural-combined-level-1",
        ],
    )
    payable_components = 2
    assert_that(len(result.prices.rows) == payable_components)


def test_later_nt_fortnight_contains_only_the_combined_allowance(
    release: UnitQuoteRelease,
    assessment: NTRuralRetentionRequest,
) -> None:
    """A later period must not repeat the retention payment."""
    previous = assessment.portions[-1]
    later = previous.model_copy(
        update={
            "starts_at": previous.ends_at,
            "ends_at": previous.ends_at + timedelta(days=14),
            "full_time_share": Fraction(1),
        },
    )
    updated = {
        "fortnight_starts_on": date(2026, 11, 24),
        "portions": (later,),
    }
    request = assessment.model_copy(update=updated | {"retention": None})
    result = price_nt_rural_retention(release, request)
    assert_that(
        [row.quote.component for row in result.prices.rows]
        == [
            "rural-combined-level-1",
        ],
    )
    assert_that(result.prices.total == Fraction(457068, 313))
    with pytest.raises(ValueError, match="requires one reviewed lump-sum decision"):
        price_nt_rural_retention(release, assessment.model_copy(update=updated))


def test_nt_rural_retention_rejects_unallocated_cutovers(
    release: UnitQuoteRelease,
    assessment: NTRuralRetentionRequest,
) -> None:
    """A mixed-stage regional portion needs a split and a reviewed lump outcome."""
    first, _, last = assessment.portions
    whole = first.model_copy(update={"ends_at": last.ends_at})
    with pytest.raises(ValueError, match="Split regional allowance portions"):
        price_nt_rural_retention(
            release,
            assessment.model_copy(update={"portions": (whole,)}),
        )
    with pytest.raises(ValueError, match="requires one reviewed lump-sum decision"):
        price_nt_rural_retention(
            release,
            assessment.model_copy(update={"retention": None}),
        )


def test_nt_rural_retention_requires_credited_correctional_time(
    release: UnitQuoteRelease,
    assessment: NTRuralRetentionRequest,
) -> None:
    """Reconcile paid-duty classifications with service through completion."""
    first, last = assessment.service
    with pytest.raises(ValueError, match="must appear in the credited service"):
        price_nt_rural_retention(
            release,
            assessment.model_copy(
                update={
                    "service": (
                        first,
                        last.model_copy(update={"category": "regional"}),
                    ),
                },
            ),
        )
    with pytest.raises(ValueError, match="Credited service must cover"):
        price_nt_rural_retention(
            release,
            assessment.model_copy(update={"service": (first,)}),
        )


def test_nt_rural_retention_requires_a_whole_portion_rate(
    release: UnitQuoteRelease,
    assessment: NTRuralRetentionRequest,
) -> None:
    """The date of a rate change cannot silently price a whole earlier allocation."""
    quotes = tuple(
        item.model_copy(update={"ends_on": date(2026, 11, 18)})
        if item.component == "rural-combined-level-1"
        else item
        for item in release.quotes
    )
    with pytest.raises(ValueError, match="quote covers the whole portion"):
        price_nt_rural_retention(
            release.model_copy(update={"quotes": quotes}),
            assessment,
        )


def test_nt_rural_retention_rejects_a_quote_from_another_agreement(
    release: UnitQuoteRelease,
    assessment: NTRuralRetentionRequest,
) -> None:
    """A matching component label cannot substitute another agreement's value."""
    other = release.sources.records[0].model_copy(
        update={"source_id": "other-held-agreement", "sha256": "d" * 64},
    )
    quotes = tuple(
        item.model_copy(
            update={
                "source_id": other.source_id,
                "source_sha256": other.sha256,
            },
        )
        if item.component == "rural-combined-level-1"
        else item
        for item in release.quotes
    )
    changed = release.model_copy(
        update={
            "quotes": quotes,
            "sources": SourceRegistry(
                records=(*release.sources.records, other),
            ),
        },
    )
    with pytest.raises(ValueError, match=r"Schedule 1\.2 year quote"):
        price_nt_rural_retention(changed, assessment)


def test_nt_rural_fortnight_compares_different_offsets(
    release: UnitQuoteRelease,
    assessment: NTRuralRetentionRequest,
) -> None:
    """Equivalent offsets keep the boundary and an early instant fails."""
    first = assessment.portions[0]
    on_boundary = first.model_copy(
        update={"starts_at": datetime.fromisoformat("2026-11-09T14:30:00+00:00")},
    )
    request = assessment.model_copy(
        update={"portions": (on_boundary, *assessment.portions[1:])},
    )
    reviewed_days = 365
    assert_that(
        price_nt_rural_retention(release, request).service_days == reviewed_days,
    )
    early = on_boundary.model_copy(
        update={"starts_at": on_boundary.starts_at - timedelta(seconds=1)},
    )
    with pytest.raises(ValueError, match="within the declared fortnight"):
        price_nt_rural_retention(
            release,
            request.model_copy(update={"portions": (early, *request.portions[1:])}),
        )
