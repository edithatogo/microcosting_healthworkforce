# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price explicitly planned recall windows through the effective-dated ledger."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal
lazy from datetime import timedelta

from microcosting_healthworkforce.costing import (
    Activity,
    CostRelease,
    CostResult,
    cost_dynamic,
)
from microcosting_healthworkforce.recall_windows import (
    RecallEvent,
    RecallPaidInterval,
    RecallWindow,
    RollingRecallPlan,
    WaWorkplaceRecallPlan,
    plan_recall_windows,
    plan_wa_workplace_recall_payments,
    validate_rolling_recall_plan,
)


@dataclass(frozen=True)
class RecallCost:
    """Keep actual-event planning and paid-window pricing evidence together."""

    method_id: str
    windows: tuple[RecallWindow, ...]
    ledger: CostResult


@dataclass(frozen=True)
class RollingRecallCost:
    """Keep previous-start decisions and their effective-dated ledger together."""

    method_id: str
    plan: RollingRecallPlan
    ledger: CostResult


@dataclass(frozen=True)
class WaWorkplaceRecallCost:
    """Retain the WA planning evidence with its precomputed-rate ledger."""

    plan: WaWorkplaceRecallPlan
    ledger: CostResult


def cost_recall_windows(
    release: CostRelease,
    resource_id: str,
    events: tuple[RecallEvent, ...],
    minimum: timedelta,
    grouping_method: Literal["anchored_first_recall_v1"],
) -> RecallCost:
    """Price guaranteed intervals with caller-qualified precomputed rates.

    Rate composition, eligibility and the selected grouping convention must be
    established by the caller. Worked event time is not used as overtime history;
    guarantee time and actual work remain separate in the returned evidence.
    """
    windows = plan_recall_windows(events, minimum, grouping_method)
    activities = tuple(
        Activity(
            activity_id="recall-window:" + window.events[0].event_id,
            resource_id=resource_id,
            allocation_id=window.allocation_id,
            starts_at=window.starts_at,
            ends_at=window.paid_ends_at,
            resources=Decimal(1),
        )
        for window in windows
    )
    return RecallCost(
        "anchored_window_flat_rate_v1",
        windows,
        cost_dynamic(release, activities),
    )


def cost_rolling_recall_payments(
    release: CostRelease,
    resource_id: str,
    plan: RollingRecallPlan,
) -> RollingRecallCost:
    """Price disjoint planned intervals with explicit, precomputed rates.

    The caller qualifies the convention, eligibility and rate composition.
    No travel, rounding, on-call interaction or overtime history is inferred.
    """
    if not resource_id.strip():
        msg = "Recall pricing requires a resource identity"
        raise ValueError(msg)
    validate_rolling_recall_plan(plan)
    return RollingRecallCost(
        "previous_start_flat_rate_v1",
        plan,
        _price_paid_intervals(release, resource_id, plan.paid_intervals),
    )


def _price_paid_intervals(
    release: CostRelease,
    resource_id: str,
    intervals: tuple[RecallPaidInterval, ...],
) -> CostResult:
    activities = tuple(
        Activity(
            activity_id=f"recall-payment:{index}",
            resource_id=resource_id,
            allocation_id=interval.allocation_id,
            starts_at=interval.starts_at,
            ends_at=interval.ends_at,
            resources=Decimal(1),
        )
        for index, interval in enumerate(intervals)
    )
    return cost_dynamic(release, activities)


def cost_wa_workplace_recall_payments(
    release: CostRelease,
    resource_id: str,
    plan: WaWorkplaceRecallPlan,
) -> WaWorkplaceRecallCost:
    """Price a checked WA payment plan using explicit, reviewed interval rates."""
    if not resource_id.strip():
        msg = "Recall pricing requires a resource identity"
        raise ValueError(msg)
    checked = plan_wa_workplace_recall_payments(
        plan.recalls,
        plan.method,
        complete_history=plan.complete_history,
        travel_at_two_hours=plan.travel_at_two_hours,
    )
    if checked != plan:
        msg = "WA recall payment plan does not match its original evidence"
        raise ValueError(msg)
    return WaWorkplaceRecallCost(
        plan,
        _price_paid_intervals(release, resource_id, plan.paid_intervals),
    )
