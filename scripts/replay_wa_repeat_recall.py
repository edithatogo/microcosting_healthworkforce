# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay fictional WA workplace recall cases against a held source."""

import argparse
import json
from datetime import datetime, time, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import TypeAdapter

from microcosting_healthworkforce.costing import (
    Activity,
    CostRelease,
    CostResult,
    RatePeriod,
    cost_dynamic,
)
from microcosting_healthworkforce.dapane_adapter import strict_json_object
from microcosting_healthworkforce.exclusive_quotes import (
    OnCallRollingRecallResult,
    price_on_call_and_rolling_recall,
)
from microcosting_healthworkforce.recall_costing import (
    RecallCost,
    RollingRecallCost,
    WaWorkplaceRecallCost,
    cost_recall_windows,
    cost_rolling_recall_payments,
    cost_wa_workplace_recall_payments,
)
from microcosting_healthworkforce.recall_windows import (
    RecallEvent,
    RollingRecallPlan,
    WaWorkplaceRecall,
    plan_rolling_recall_payments,
    plan_wa_workplace_recall_payments,
)
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from scripts.replay_wa_oncall_recall import SCENARIO, load_synthetic_case


def _prices(
    scenario: Path,
    agreement: Path,
    *,
    suffix: str = "repeat-recall",
) -> CostRelease:
    """Verify the held edition and reuse its explicitly selected recall rate."""
    data = strict_json_object(scenario.read_text(encoding="utf-8"))
    release = UnitQuoteRelease.model_validate_json(json.dumps(data["release"]))
    if (
        len(release.sources.records) != 1
        or release.sources.records[0].kind != "synthetic"
    ):
        msg = "This example requires one synthetic source scope"
        raise ValueError(msg)
    release.sources.records[0].verify_bytes(agreement)
    selected = [
        quote
        for quote in release.quotes
        if quote.quote_id == "wa-consultant-recall-day"
    ]
    if len(selected) != 1 or (selected[0].component, selected[0].unit) != (
        "recall",
        "hour",
    ):
        msg = "This example requires the selected hourly recall quote"
        raise ValueError(msg)
    quote = selected[0]
    zone = ZoneInfo("Australia/Perth")
    rate = RatePeriod(
        rate_id=quote.quote_id,
        resource_id="hypothetical-consultant",
        jurisdiction=release.jurisdiction,
        employer=release.employer,
        classification=release.classification,
        starts_at=datetime.combine(quote.starts_on, time.min, tzinfo=zone),
        ends_at=datetime.combine(quote.ends_on, time.min, tzinfo=zone),
        local_timezone="Australia/Perth",
        components={"recall": quote.amount},
        source_id=quote.source_id,
        source_sha256=quote.source_sha256,
        citation=quote.citation,
        reviewed=True,
    )
    return CostRelease(
        release_id=f"{release.release_id}-{suffix}",
        method_id="flat_hourly_v1",
        currency=release.currency,
        sources=release.sources,
        rates=(rate,),
    )


def replay(scenario: Path, agreement: Path) -> RecallCost:
    """Price two assumed eligible calls inside one explicitly selected guarantee."""
    prices = _prices(scenario, agreement)
    start = datetime(2026, 11, 30, 18, tzinfo=ZoneInfo("Australia/Perth"))
    events = (
        RecallEvent("first", "fictional-worker", start, start + timedelta(minutes=15)),
        RecallEvent(
            "second",
            "fictional-worker",
            start + timedelta(hours=1),
            start + timedelta(hours=1, minutes=10),
        ),
    )
    return cost_recall_windows(
        prices,
        "hypothetical-consultant",
        events,
        timedelta(hours=3),
        "anchored_first_recall_v1",
    )


def _rolling_plan() -> RollingRecallPlan:
    """Plan the three calls used by the selected WA examples."""
    start = datetime(2026, 11, 30, 18, tzinfo=ZoneInfo("Australia/Perth"))
    events = (
        RecallEvent("first", "fictional-worker", start, start + timedelta(minutes=5)),
        RecallEvent(
            "second",
            "fictional-worker",
            start + timedelta(hours=2),
            start + timedelta(hours=2, minutes=10),
        ),
        RecallEvent(
            "third",
            "fictional-worker",
            start + timedelta(hours=4),
            start + timedelta(hours=4, minutes=10),
        ),
    )
    return plan_rolling_recall_payments(
        events,
        timedelta(hours=3),
        "previous_start_half_open_v1",
        complete_history=True,
    )


def replay_rolling(scenario: Path, agreement: Path) -> RollingRecallCost:
    """Compare three fictional calls using an explicit previous-start convention."""
    prices = _prices(scenario, agreement)
    return cost_rolling_recall_payments(
        prices,
        "hypothetical-consultant",
        _rolling_plan(),
    )


def replay_rolling_with_on_call(
    scenario: Path,
    agreement: Path,
) -> OnCallRollingRecallResult:
    """Settle the selected recall plan within one fictional WA on-call roster."""
    rule, release, (recall, on_call) = load_synthetic_case(scenario, agreement)
    plan = _rolling_plan()
    first = plan.decisions[0].event
    evidence = (
        "Fictional consultant roster 18:00 to 23:10 Perth on 30 November 2026. "
        "All qualifying recall starts are 18:00, 20:00 and 22:00 for 5, 10 and "
        "10 minutes, with the previous-start three-hour minimum and contiguous "
        "paid minimum placement. Both wage quotes apply for the whole case."
    )
    roster = on_call.model_copy(
        update={
            "allocation_id": "synthetic-rolling-roster",
            "resource_id": first.allocation_id,
            "starts_at": first.starts_at,
            "ends_at": first.starts_at + timedelta(hours=5, minutes=10),
            "quantity": Fraction(31, 6),
            "selection_basis": evidence,
            "evidence_id": "wa-rolling-on-call-scenario",
            "evidence_sha256": sha256(evidence.encode()).hexdigest(),
        },
    )
    return price_on_call_and_rolling_recall(
        rule,
        release,
        roster,
        plan,
        recall.quote_id,
    )


def replay_workplace_recall(scenario: Path, agreement: Path) -> WaWorkplaceRecallCost:
    """Replay two fictional WA off-call journeys with the next normal shift."""
    prices = _prices(scenario, agreement, suffix="workplace-travel")
    start = datetime(2026, 11, 30, 17, tzinfo=ZoneInfo("Australia/Perth"))
    first_work = start + timedelta(minutes=40)
    second_work = start + timedelta(hours=3, minutes=15)
    duty = start + timedelta(hours=3, minutes=45)
    worker = "fictional-worker"
    first = WaWorkplaceRecall(
        event=RecallEvent(
            "first",
            worker,
            first_work,
            first_work + timedelta(minutes=10),
        ),
        recalled_at=start - timedelta(minutes=10),
        on_call=False,
        journey_starts_at=start,
        normal_duty_starts_at=duty,
    )
    second = WaWorkplaceRecall(
        event=RecallEvent(
            "second",
            worker,
            second_work,
            second_work + timedelta(minutes=45),
        ),
        recalled_at=start + timedelta(hours=3, minutes=5),
        on_call=False,
        journey_starts_at=start + timedelta(hours=3, minutes=8),
        normal_duty_starts_at=duty,
    )
    plan = plan_wa_workplace_recall_payments(
        (first, second),
        "wa_previous_start_contiguous_v1",
        complete_history=True,
    )
    return cost_wa_workplace_recall_payments(prices, "hypothetical-consultant", plan)


def replay_senior_extension(scenario: Path, agreement: Path) -> CostResult:
    """Price an assumed authorised extension under clause 33(2)(a)(ii) and (e)."""
    prices = _prices(scenario, agreement, suffix="senior-extension")
    (day_rate,) = prices.rates
    change_at = datetime(2026, 11, 30, 6, tzinfo=ZoneInfo(day_rate.local_timezone))
    starts_at = change_at - timedelta(minutes=12)
    ends_at = change_at + timedelta(minutes=12)
    overnight = day_rate.model_copy(
        update={
            "rate_id": "wa-consultant-recall-overnight",
            "starts_at": starts_at,
            "ends_at": change_at,
            "components": {"recall": Decimal(330)},
            "citation": (
                "Clause 33(2)(c)(iii) and (v), printed pages 40 and 41. "
                "200% of Consultant Year 1 recall rate AUD 165 per hour, "
                "on and from 3 September 2026."
            ),
        },
    )
    daytime = day_rate.model_copy(
        update={"starts_at": max(change_at, day_rate.starts_at)},
    )
    selected = prices.model_copy(update={"rates": (overnight, daytime)})
    activity = Activity(
        activity_id="authorised-duty-extension",
        resource_id=day_rate.resource_id,
        allocation_id="fictional-worker",
        starts_at=starts_at,
        ends_at=ends_at,
        resources=Decimal(1),
    )
    return cost_dynamic(selected, (activity,))


def _repeat_receipt(result: RecallCost) -> dict[str, object]:
    return {
        "scope": "Synthetic scenario, not an individual payroll calculation",
        "method_id": result.method_id,
        "source_sha256": result.ledger.rows[0].source_sha256,
        "release_id": result.ledger.release_id,
        "currency": result.ledger.currency,
        "rate_id": result.ledger.rows[0].rate_id,
        "events": [
            {
                "event_id": event.event_id,
                "starts_at": event.starts_at.isoformat(),
                "ends_at": event.ends_at.isoformat(),
            }
            for event in result.windows[0].events
        ],
        "guarantee_starts_at": result.windows[0].starts_at.isoformat(),
        "guarantee_ends_at": result.windows[0].minimum_ends_at.isoformat(),
        "worked_microseconds": result.windows[0].worked_microseconds,
        "payable_microseconds": result.windows[0].payable_microseconds,
        "exact_total": {
            "numerator": result.ledger.exact_total_numerator,
            "denominator": result.ledger.exact_total_denominator,
        },
    }


def main() -> None:
    """Write a new private receipt for the selected synthetic example."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agreement", type=Path, required=True)
    parser.add_argument("--scenario", type=Path, default=SCENARIO)
    parser.add_argument("--output", type=Path, required=True)
    method = parser.add_mutually_exclusive_group()
    method.add_argument(
        "--senior-extension",
        action="store_true",
        help="Replay the authorised actual-time case across the 06:00 rate change",
    )
    method.add_argument(
        "--rolling-on-call",
        action="store_true",
        help="Price the previous-start recall plan and its on-call roster",
    )
    method.add_argument(
        "--workplace-travel",
        action="store_true",
        help="Replay WA eligible travel and normal-duty recall boundaries",
    )
    args = parser.parse_args()
    if args.workplace_travel:
        receipt = TypeAdapter(WaWorkplaceRecallCost).dump_python(
            replay_workplace_recall(args.scenario, args.agreement),
            mode="json",
        )
    elif args.rolling_on_call:
        receipt = TypeAdapter(OnCallRollingRecallResult).dump_python(
            replay_rolling_with_on_call(args.scenario, args.agreement),
            mode="json",
        )
    elif args.senior_extension:
        receipt = replay_senior_extension(args.scenario, args.agreement).model_dump(
            mode="json",
        )
    else:
        receipt = _repeat_receipt(replay(args.scenario, args.agreement))
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
