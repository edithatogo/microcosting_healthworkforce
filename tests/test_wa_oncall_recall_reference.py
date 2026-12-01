# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise the WA on-call and recall example with fictional source bytes."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from typing import TYPE_CHECKING, cast

import pytest

from microcosting_healthworkforce.dapane_adapter import (
    DapaneQuoteBinding,
    evaluate_dapane,
    export_dapane_quotes,
)
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from scripts import replay_wa_oncall_recall as reference
from scripts import replay_wa_repeat_recall as repeat_reference
from tests.checks import assert_that

if TYPE_CHECKING:
    from pathlib import Path

    from microcosting_healthworkforce.dapane_adapter import JsonObject


@pytest.fixture
def scenario(tmp_path: Path) -> tuple[Path, Path]:
    """Replace the held source with placeholder bytes for this local test."""
    agreement = tmp_path / "fictional.pdf"
    agreement.write_bytes(b"synthetic agreement bytes")
    digest = sha256(agreement.read_bytes()).hexdigest()
    data = json.loads(reference.SCENARIO.read_text(encoding="utf-8"))
    data["release"]["sources"]["records"][0]["sha256"] = digest
    for quote in data["release"]["quotes"]:
        quote["source_sha256"] = digest
    data["rule"]["source_sha256"] = digest
    path = tmp_path / "scenario.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path, agreement


def test_separate_roster_periods_price_exactly(scenario: tuple[Path, Path]) -> None:
    """One on-call hour and three recall hours do not pay both alternatives."""
    result = reference.replay(*scenario)
    assert_that(result.scenario)
    assert_that(result.prices.total == Fraction(19213, 25))
    costs = [row.cost for row in result.prices.rows]
    assert_that(costs == [Fraction(1485, 2), Fraction(1301, 50)])
    prices = [row.quote.amount for row in result.prices.rows]
    assert_that(prices == [Decimal(165) * Decimal("1.5"), Decimal("26.02")])
    digest = sha256(scenario[1].read_bytes()).hexdigest()
    assert_that(result.rule.source_sha256 == digest)


def test_repeat_recall_preserves_work_and_one_guarantee(
    scenario: tuple[Path, Path],
) -> None:
    """Two fictional calls inside one three-hour window cost one guarantee."""
    result = repeat_reference.replay(*scenario)
    assert_that(len(result.windows) == 1)
    window = result.windows[0]
    minute = 60 * 1_000_000
    expected_calls = 2
    assert_that(len(window.events) == expected_calls)
    assert_that(window.worked_microseconds == 25 * minute)
    assert_that(window.payable_microseconds == 180 * minute)
    assert_that(
        Fraction(
            result.ledger.exact_total_numerator,
            result.ledger.exact_total_denominator,
        )
        == Fraction(1485, 2),
    )
    assert_that(
        result.ledger.rows[0].source_sha256
        == sha256(scenario[1].read_bytes()).hexdigest(),
    )


def test_repeat_recall_requires_the_held_source(scenario: tuple[Path, Path]) -> None:
    """The synthetic replay cannot substitute another agreement edition."""
    scenario[1].write_bytes(b"different agreement")
    with pytest.raises(ValueError, match="Source bytes"):
        repeat_reference.replay(*scenario)


def test_three_call_previous_start_replay_preserves_actual_work(
    scenario: tuple[Path, Path],
) -> None:
    """The selected convention prices a guarantee and ten later work minutes."""
    result = repeat_reference.replay_rolling(*scenario)
    assert_that(
        [d.minimum_applies for d in result.plan.decisions] == [True, False, False],
    )
    assert_that(result.plan.worked_microseconds == 25 * 60_000_000)
    assert_that(result.plan.payable_microseconds == 190 * 60_000_000)
    assert_that(
        Fraction(
            result.ledger.exact_total_numerator,
            result.ledger.exact_total_denominator,
        )
        == Fraction(3135, 4),
    )
    expected_rows = 2
    assert_that(len(result.ledger.rows) == expected_rows)
    scenario[1].write_bytes(b"different agreement")
    with pytest.raises(ValueError, match="Source bytes"):
        repeat_reference.replay_rolling(*scenario)


def test_selected_allocations_replay_in_dapane(scenario: tuple[Path, Path]) -> None:
    """The selected synthetic prices also reach the shared exact consumer."""
    pytest.importorskip("dapane", reason="Dapane is an optional installed consumer")
    result = reference.replay(*scenario)
    data = json.loads(scenario[0].read_text(encoding="utf-8"))
    release = UnitQuoteRelease.model_validate_json(json.dumps(data["release"]))
    bindings = tuple(
        DapaneQuoteBinding(
            provider_quote_id=quote.quote_id,
            quote_id=quote.quote_id,
            target="hypothetical-consultant",
            unit="hour",
            per_quantity="1",
            components=(quote.component,),
            component_basis="Synthetic selected on-call or recall price",
            price_year=2026,
        )
        for quote in release.quotes
    )
    artifact = export_dapane_quotes(release, bindings)
    report = evaluate_dapane(
        json.dumps(artifact, allow_nan=False),
        tuple(row.quantity for row in result.prices.rows),
        expected_sha256=str(artifact["artifact_sha256"]),
        run_id="synthetic-wa-consultant",
        knowledge_cutoff=date(2026, 12, 1),
    )
    totals = cast("JsonObject", report["totals"])
    assert_that(totals["exact"] == {"numerator": "19213", "denominator": "25"})
    quotes = cast("list[JsonObject]", artifact["quotes"])
    sources = [cast("JsonObject", quote["source"]) for quote in quotes]
    assert_that(
        all(
            source["evidence"] == "synthetic" and source["validation"] == "unvalidated"
            for source in sources
        ),
    )


def test_overlapping_recall_and_oncall_are_rejected(
    scenario: tuple[Path, Path],
) -> None:
    """Different quote identities cannot make one paid interval non-overlapping."""
    path, agreement = scenario
    data = json.loads(path.read_text(encoding="utf-8"))
    data["allocations"][1]["starts_at"] = "2026-11-30T20:00:00+08:00"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="overlap"):
        reference.replay(path, agreement)


def test_wrong_source_or_case_evidence_is_rejected(scenario: tuple[Path, Path]) -> None:
    """The source edition and fictional case description must match their pins."""
    path, agreement = scenario
    agreement.write_bytes(b"different agreement")
    with pytest.raises(ValueError, match="Source bytes"):
        reference.replay(path, agreement)
    agreement.write_bytes(b"synthetic agreement bytes")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["case_evidence"] += " changed"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="case evidence"):
        reference.replay(path, agreement)


def test_inexact_or_duplicate_json_is_rejected(scenario: tuple[Path, Path]) -> None:
    """Do not silently round input numbers or accept duplicate keys."""
    path, agreement = scenario
    original = path.read_text(encoding="utf-8")
    data = json.loads(original)
    data["release"]["quotes"][1]["amount"] = 247.5
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="floating"):
        reference.replay(path, agreement)
    path.write_text('{"case_evidence":"duplicate",' + original[1:], encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        reference.replay(path, agreement)


@pytest.mark.parametrize("changed", ["source", "allocation"])
def test_real_case_claims_are_rejected(
    scenario: tuple[Path, Path],
    changed: str,
) -> None:
    """The example cannot label observed case evidence as synthetic output."""
    path, agreement = scenario
    data = json.loads(path.read_text(encoding="utf-8"))
    if changed == "source":
        data["release"]["sources"]["records"][0]["kind"] = "published"
    else:
        data["allocations"][0]["input_kind"] = "observed_case_evidence"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="only accepts synthetic"):
        reference.replay(path, agreement)
