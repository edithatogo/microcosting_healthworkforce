# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reproduce one source-backed NT allowance reference for synthetic cases."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from hashlib import sha256
from typing import TYPE_CHECKING

import pytest

from microcosting_healthworkforce.unit_quotes import (
    QuoteQuantity,
    UnitQuoteRelease,
    price_units,
)
from scripts import replay_nt_ahp_reference as reference
from tests.checks import assert_that

if TYPE_CHECKING:
    from fractions import Fraction
    from pathlib import Path


@pytest.fixture
def reference_releases(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> dict[str, UnitQuoteRelease]:
    """Exercise the local contract using placeholder bytes, never a real worker."""
    path = tmp_path / "placeholder.pdf"
    path.write_bytes(b"synthetic source bytes")
    source_hash = sha256(path.read_bytes()).hexdigest()
    monkeypatch.setattr(reference, "SOURCE_SHA256", source_hash)
    return reference.build_references(path)


def test_published_annual_quotes_price_exact_synthetic_quantities(
    reference_releases: dict[str, UnitQuoteRelease],
) -> None:
    """The three published AHP2/AHP3 annual amounts retain their exact units."""
    expected = {"ahp2_ep1": 4745, "ahp3_ep1": 5802, "ahp3_ep2": 12570}
    seen: dict[str, Fraction] = {}
    for release in reference_releases.values():
        for quote in release.quotes:
            quantity = QuoteQuantity(
                quantity_id=quote.quote_id,
                quote_id=quote.quote_id,
                unit="annum",
                quantity=Decimal(1),
                valued_on=date(2026, 8, 13),
                quantity_kind="analyst_assumption",
                basis="One hypothetical annual-equivalent unit at the reference date",
            )
            result = price_units(release, (quantity,))
            seen[quote.quote_id] = result.total
    assert_that(seen == expected)


def test_reference_explicitly_limits_the_evidence_horizon(
    reference_releases: dict[str, UnitQuoteRelease],
) -> None:
    """A dated reference must not be extended by assuming an unreviewed period."""
    release = reference_releases["AHP Class 2"]
    quantity = QuoteQuantity(
        quantity_id="outside",
        quote_id="ahp2_ep1",
        unit="annum",
        quantity=Decimal(1),
        valued_on=date(2026, 8, 14),
        quantity_kind="analyst_assumption",
        basis="Synthetic uncovered date",
    )
    with pytest.raises(ValueError, match="outside"):
        price_units(release, (quantity,))


def test_replay_rejects_a_different_source_edition(tmp_path: Path) -> None:
    """No differently hashed file can be attributed to the reviewed agreement."""
    source = tmp_path / "different.pdf"
    source.write_bytes(b"not the reviewed source")
    with pytest.raises(ValueError, match="source hash"):
        reference.build_references(source)


def test_synthetic_exclusive_alternatives_cannot_overlap(
    reference_releases: dict[str, UnitQuoteRelease],
) -> None:
    """AHP3 EP1 and EP2 are priced separately and cannot overlap for one case."""
    result = reference.replay_synthetic(reference_releases)
    assert_that(result["ahp2_ep1_annual"] == "4745")
    assert_that(result["ahp3_ep1_half_annual"] == "2901")
    assert_that(result["ahp3_ep2_half_annual"] == "6285")
    assert_that(result["overlap_rejected"] is True)
