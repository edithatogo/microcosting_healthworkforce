# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay one fictional WA workplace repeat-recall case against a held source."""

import argparse
import json
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from microcosting_healthworkforce.costing import CostRelease, RatePeriod
from microcosting_healthworkforce.dapane_adapter import strict_json_object
from microcosting_healthworkforce.recall_costing import (
    RecallCost,
    RollingRecallCost,
    cost_recall_windows,
    cost_rolling_recall_payments,
)
from microcosting_healthworkforce.recall_windows import (
    RecallEvent,
    plan_rolling_recall_payments,
)
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from scripts.replay_wa_oncall_recall import SCENARIO


def _prices(scenario: Path, agreement: Path) -> CostRelease:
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
        release_id=release.release_id + "-repeat-recall",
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


def replay_rolling(scenario: Path, agreement: Path) -> RollingRecallCost:
    """Compare three fictional calls using an explicit previous-start convention."""
    prices = _prices(scenario, agreement)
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
    plan = plan_rolling_recall_payments(
        events,
        timedelta(hours=3),
        "previous_start_half_open_v1",
        complete_history=True,
    )
    return cost_rolling_recall_payments(prices, "hypothetical-consultant", plan)


def main() -> None:
    """Write a new private receipt for the fixed synthetic example."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agreement", type=Path, required=True)
    parser.add_argument("--scenario", type=Path, default=SCENARIO)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = replay(args.scenario, args.agreement)
    receipt = {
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
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
