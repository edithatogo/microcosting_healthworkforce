# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise the WA on-call and recall example with fictional source bytes."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from typing import TYPE_CHECKING, cast

import pytest

from microcosting_healthworkforce import exclusive_quotes, recall_windows
from microcosting_healthworkforce.dapane_adapter import (
    DapaneQuoteBinding,
    evaluate_dapane,
    export_dapane_quotes,
)
from microcosting_healthworkforce.exclusive_quotes import price_on_call_and_recall
from microcosting_healthworkforce.recall_windows import plan_rolling_recall_payments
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


@pytest.mark.parametrize(
    ("start_minutes", "end_minutes", "recall_hours", "on_call_hours"),
    [
        (30, 210, Fraction(3), Fraction(1)),
        (-10, 10, Fraction(1, 3), Fraction(23, 6)),
        (0, 240, Fraction(4), Fraction(0)),
    ],
)
def test_paid_recall_excludes_only_overlapping_on_call(
    scenario: tuple[Path, Path],
    start_minutes: int,
    end_minutes: int,
    recall_hours: Fraction,
    on_call_hours: Fraction,
) -> None:
    """Price the supplied recall and exclude it from one eligible hourly roster."""
    selected = reference.replay(*scenario)
    release = UnitQuoteRelease.model_validate_json(
        json.dumps(json.loads(scenario[0].read_bytes())["release"]),
    )
    recall, on_call = selected.allocations
    start = recall.starts_at
    roster = on_call.model_copy(update={"starts_at": start, "quantity": Fraction(4)})
    paid = recall.model_copy(
        update={
            "starts_at": start + timedelta(minutes=start_minutes),
            "ends_at": start + timedelta(minutes=end_minutes),
            "quantity": recall_hours,
        },
    )
    combined = price_on_call_and_recall(selected.rule, release, roster, (paid,))
    assert_that(combined.roster == roster)
    assert_that(paid in combined.result.allocations)
    on_call_rows = [
        row for row in combined.result.prices.rows if row.quote.component == "on_call"
    ]
    assert_that(
        sum((row.quantity.quantity for row in on_call_rows), Fraction(0))
        == on_call_hours,
    )
    assert_that(
        combined.result.prices.total
        == Fraction(495, 2) * recall_hours + Fraction(1301, 50) * on_call_hours,
    )


def test_on_call_and_recall_rejects_nonhourly_quantities_and_overlaps(
    scenario: tuple[Path, Path],
) -> None:
    """Paid windows require exact durations and a disjoint recall ledger."""
    selected = reference.replay(*scenario)
    release = UnitQuoteRelease.model_validate_json(
        json.dumps(json.loads(scenario[0].read_bytes())["release"]),
    )
    recall, on_call = selected.allocations
    with pytest.raises(ValueError, match="elapsed hours"):
        price_on_call_and_recall(
            selected.rule,
            release,
            on_call,
            (recall.model_copy(update={"quantity": Fraction(2)}),),
        )
    with pytest.raises(ValueError, match="windows overlap"):
        price_on_call_and_recall(
            selected.rule,
            release,
            on_call,
            (recall, recall.model_copy(update={"allocation_id": "duplicate-time"})),
        )
    only_on_call = price_on_call_and_recall(selected.rule, release, on_call, ())
    assert_that(only_on_call.result.prices.total == Fraction(1301, 50))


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


def test_rolling_recall_and_on_call_price_disjoint_intervals(
    scenario: tuple[Path, Path],
) -> None:
    """Keep the 25 work minutes and settle both resulting payment streams."""
    combined = repeat_reference.replay_rolling_with_on_call(*scenario)
    assert_that(combined.plan.worked_microseconds == 25 * 60_000_000)
    assert_that(combined.plan.payable_microseconds == 190 * 60_000_000)
    rows = combined.ledger.result.prices.rows
    assert_that(
        [(row.quote.component, row.quantity.quantity) for row in rows]
        == [
            ("recall", Fraction(3)),
            ("on_call", Fraction(1)),
            ("recall", Fraction(1, 6)),
            ("on_call", Fraction(1)),
        ],
    )
    assert_that(combined.ledger.result.prices.total == Fraction(83579, 100))
    assert_that(combined.ledger.result.scenario)


def test_on_call_requires_the_same_worker_and_original_recall_plan(
    scenario: tuple[Path, Path],
) -> None:
    """Reject another worker's roster and changed paid interval evidence."""
    combined = repeat_reference.replay_rolling_with_on_call(*scenario)
    rule, release, _ = reference.load_synthetic_case(*scenario)
    roster = combined.ledger.roster
    quote_id = "wa-consultant-recall-day"
    different = roster.model_copy(update={"resource_id": "other-worker"})
    with pytest.raises(ValueError, match="same worker"):
        exclusive_quotes.price_on_call_and_rolling_recall(
            rule,
            release,
            different,
            combined.plan,
            quote_id,
        )
    changed = replace(combined.plan, paid_intervals=())
    with pytest.raises(ValueError, match="does not match its original events"):
        exclusive_quotes.price_on_call_and_rolling_recall(
            rule,
            release,
            roster,
            changed,
            quote_id,
        )


def test_complete_zero_recall_history_prices_the_roster(
    scenario: tuple[Path, Path],
) -> None:
    """An explicit empty history is a valid on-call-only case."""
    rule, release, (recall, roster) = reference.load_synthetic_case(*scenario)
    plan = plan_rolling_recall_payments(
        (),
        timedelta(hours=3),
        "previous_start_half_open_v1",
        complete_history=True,
    )
    combined = exclusive_quotes.price_on_call_and_rolling_recall(
        rule,
        release,
        roster,
        plan,
        recall.quote_id,
    )
    assert_that(combined.plan == plan)
    assert_that(combined.ledger.result.allocations == (roster,))
    assert_that(combined.ledger.result.prices.total == Fraction(1301, 50))
    with pytest.raises(ValueError, match="complete qualifying history"):
        exclusive_quotes.price_on_call_and_rolling_recall(
            rule,
            release,
            roster,
            replace(plan, complete_history=False),
            recall.quote_id,
        )


def test_wa_workplace_recall_uses_work_and_payment_clocks(
    scenario: tuple[Path, Path],
) -> None:
    """Pay qualifying travel and stop actual recall pay at normal duty."""
    result = repeat_reference.replay_workplace_recall(*scenario)
    plan = result.plan
    assert_that(
        [decision.minimum_applies for decision in plan.decisions] == [True, False],
    )
    assert_that(plan.observed_work_microseconds == 55 * 60_000_000)
    assert_that(plan.payable_microseconds == 210 * 60_000_000)
    assert_that(
        [item.kind for item in plan.paid_intervals] == ["minimum", "actual"],
    )
    second = plan.recalls[1]
    paid = plan.paid_intervals[1]
    assert_that(paid.starts_at == second.event.starts_at)
    assert_that(paid.ends_at == second.normal_duty_starts_at)
    assert_that(
        Fraction(
            result.ledger.exact_total_numerator,
            result.ledger.exact_total_denominator,
        )
        == Fraction(3465, 4),
    )


def test_exact_two_hour_travel_treatment_must_be_selected(
    scenario: tuple[Path, Path],
) -> None:
    """Retain caller-selected treatment at the precise source boundary."""
    first, second = repeat_reference.replay_workplace_recall(*scenario).plan.recalls
    duty = second.normal_duty_starts_at
    if duty is None:
        pytest.fail("The example needs a normal-duty boundary")
    boundary = replace(second, recalled_at=duty - timedelta(hours=2))
    with pytest.raises(ValueError, match="exact two-hour"):
        recall_windows.plan_wa_workplace_recall_payments(
            (first, boundary),
            "wa_previous_start_contiguous_v1",
            complete_history=True,
        )
    include = recall_windows.plan_wa_workplace_recall_payments(
        (first, boundary),
        "wa_previous_start_contiguous_v1",
        complete_history=True,
        travel_at_two_hours="include",
    )
    exclude = recall_windows.plan_wa_workplace_recall_payments(
        (first, boundary),
        "wa_previous_start_contiguous_v1",
        complete_history=True,
        travel_at_two_hours="exclude",
    )
    assert_that(
        include.payable_microseconds - exclude.payable_microseconds == 7 * 60_000_000,
    )


def test_wa_on_call_departure_and_conflicting_minimum_placement(
    scenario: tuple[Path, Path],
) -> None:
    """Keep on-call travel out and reject two overlapping minimum windows."""
    first, second = repeat_reference.replay_workplace_recall(*scenario).plan.recalls
    first = replace(first, on_call=True)
    selected = recall_windows.plan_wa_workplace_recall_payments(
        (first, second),
        "wa_previous_start_contiguous_v1",
        complete_history=True,
    )
    assert_that(selected.eligible_intervals[0].starts_at == first.event.starts_at)
    delayed = replace(
        second,
        event=replace(
            second.event,
            starts_at=second.event.starts_at + timedelta(minutes=30),
            ends_at=second.event.ends_at + timedelta(minutes=30),
        ),
        normal_duty_starts_at=None,
    )
    with pytest.raises(ValueError, match="Overlapping WA minimum placements"):
        recall_windows.plan_wa_workplace_recall_payments(
            (first, delayed),
            "wa_previous_start_contiguous_v1",
            complete_history=True,
        )


def test_actual_senior_extension_splits_at_six_am(
    scenario: tuple[Path, Path],
) -> None:
    """An authorised 24-minute extension pays the two actual-time rates."""
    result = repeat_reference.replay_senior_extension(*scenario)
    hours = [
        Fraction(row.exact_hours_numerator, row.exact_hours_denominator)
        for row in result.rows
    ]
    assert_that(hours == [Fraction(1, 5), Fraction(1, 5)])
    assert_that(
        [row.components["recall"] for row in result.rows]
        == [Decimal(66), Decimal("49.50")],
    )
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(231, 2),
    )
    digest = sha256(scenario[1].read_bytes()).hexdigest()
    assert_that(all(row.source_sha256 == digest for row in result.rows))
    scenario[1].write_bytes(b"different agreement")
    with pytest.raises(ValueError, match="Source bytes"):
        repeat_reference.replay_senior_extension(*scenario)


def test_actual_senior_extension_requires_day_rate_coverage(
    scenario: tuple[Path, Path],
) -> None:
    """A daytime quote from an earlier period cannot cover this activity."""
    path, agreement = scenario
    data = json.loads(path.read_bytes())
    day = next(
        quote
        for quote in data["release"]["quotes"]
        if quote["quote_id"] == "wa-consultant-recall-day"
    )
    day["starts_on"], day["ends_on"] = "2026-11-29", "2026-11-30"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="Rate interval must be nonempty"):
        repeat_reference.replay_senior_extension(path, agreement)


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
