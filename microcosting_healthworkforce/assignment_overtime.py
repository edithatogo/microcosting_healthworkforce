# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit cumulative overtime across reviewed assignment changes."""

from dataclasses import dataclass
from datetime import UTC, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import Field

from microcosting_healthworkforce.assignment_costing import (
    AssignmentCost,
    AssignmentCostRow,
    AssignmentTimeline,
    cost_assignment_activities,
)
from microcosting_healthworkforce.roster_costing import (
    OvertimeRule,
    PayPeriod,
    exact_overtime_segment,
    require_overtime_rule_source,
    require_single_overtime_worker,
    review_overtime_rules,
    select_overtime_rule,
)
from microcosting_healthworkforce.tiered_overtime import (
    OvertimeTier,
    TieredOvertimeRule,
    incremental_tier_rules,
)
from microcosting_healthworkforce.unit_quotes import QuoteModel
lazy from microcosting_healthworkforce.costing import Activity


class AssignmentOvertimeRequest(QuoteModel):
    """Complete worked history and an explicitly reviewed continuity assertion."""

    period: PayPeriod
    rules: tuple[OvertimeRule, ...] = Field(min_length=1)
    activities: tuple[Activity, ...] = Field(min_length=1)
    continuity_reviewed: Literal[True]
    continuity_basis: str


@dataclass(frozen=True)
class AssignmentOvertimeRow:
    """A priced assignment slice and its exact threshold treatment."""

    assignment: AssignmentCostRow
    rule: OvertimeRule
    cumulative_before: Fraction
    ordinary_hours: Fraction
    overtime_hours: Fraction
    premium: Fraction


@dataclass(frozen=True)
class AssignmentOvertimeCost:
    """Keep all input, assignment, rule and exact output evidence together."""

    method_id: Literal["assignment_cumulative_salary_overtime_v1"]
    request: AssignmentOvertimeRequest
    assignment: AssignmentCost
    rows: tuple[AssignmentOvertimeRow, ...]
    premium: Fraction
    total: Fraction


def cost_assignment_overtime(
    timeline: AssignmentTimeline,
    request: AssignmentOvertimeRequest,
) -> AssignmentOvertimeCost:
    """Apply reviewed salary-only overtime to worked hours across assignments.

    The caller must establish that the same period's eligible worked hours carry
    through each assignment change. Rates and rule sources are checked separately
    for every state and local date; no eligibility or other premium is inferred.
    """
    request = AssignmentOvertimeRequest.model_validate(
        request.model_dump(exclude={"period"}) | {"period": dict(request.period)},
    )
    rules = review_overtime_rules(request.rules)
    assignment = cost_assignment_activities(timeline, request.activities)
    ordered = list(assignment.activities)
    require_single_overtime_worker(ordered)
    period = request.period
    if ordered[0].starts_at.astimezone(UTC) != period.history_through.astimezone(UTC):
        msg = "History must be stated through the first activity start"
        raise ValueError(msg)
    for activity in ordered:
        if activity.resources != Decimal(1):
            msg = "Overtime requires exactly one resource"
            raise ValueError(msg)
        if activity.starts_at.astimezone(UTC) < period.starts_at.astimezone(
            UTC,
        ) or activity.ends_at.astimezone(UTC) > period.ends_at.astimezone(UTC):
            msg = "Activity falls outside the explicit pay period"
            raise ValueError(msg)

    states = {state.state_id: state for state in assignment.timeline.states}
    cumulative = Fraction(period.prior_hours)
    rows: list[AssignmentOvertimeRow] = []
    for row in assignment.rows:
        state = states[row.state_id]
        if row.ends_at is None:
            msg = "Assignment overtime requires dated activity slices"
            raise ValueError(msg)
        zone = ZoneInfo(state.timezone)
        day = row.starts_at.astimezone(zone).date()
        final_day = (row.ends_at - timedelta(microseconds=1)).astimezone(zone).date()
        rule = select_overtime_rule(rules, day, final_day)
        require_overtime_rule_source(state.release, rule, day, final_day)
        hours, ordinary, premium = exact_overtime_segment(
            state.release,
            rule,
            (row.starts_at, row.ends_at),
            day,
            cumulative,
        )
        rows.append(
            AssignmentOvertimeRow(
                assignment=row,
                rule=rule,
                cumulative_before=cumulative,
                ordinary_hours=ordinary,
                overtime_hours=hours - ordinary,
                premium=premium,
            ),
        )
        cumulative += hours
    premium_total = sum((row.premium for row in rows), Fraction(0))
    return AssignmentOvertimeCost(
        method_id="assignment_cumulative_salary_overtime_v1",
        request=request,
        assignment=assignment,
        rows=tuple(rows),
        premium=premium_total,
        total=assignment.total + premium_total,
    )


class AssignmentTieredOvertimeRequest(QuoteModel):
    """Reviewed continuous work, assignment history and cumulative tiers."""

    period: PayPeriod
    rule: TieredOvertimeRule
    activities: tuple[Activity, ...] = Field(min_length=1)
    continuity_reviewed: Literal[True]
    continuity_basis: str


@dataclass(frozen=True)
class AssignmentTierPremium:
    """One incremental tier and its exact assignment-slice evidence."""

    tier: OvertimeTier
    incremental_multiplier: Decimal
    rows: tuple[AssignmentOvertimeRow, ...]
    premium: Fraction


@dataclass(frozen=True)
class AssignmentTieredOvertimeCost:
    """An assignment ledger with base counted once and additive tier premiums."""

    method_id: Literal["assignment_tiered_salary_overtime_v1"]
    request: AssignmentTieredOvertimeRequest
    assignment: AssignmentCost
    tiers: tuple[AssignmentTierPremium, ...]
    premium: Fraction
    total: Fraction


def cost_assignment_tiered_overtime(
    timeline: AssignmentTimeline,
    request: AssignmentTieredOvertimeRequest,
) -> AssignmentTieredOvertimeCost:
    """Compose existing reviewed single-threshold costs without duplicating base."""
    request = AssignmentTieredOvertimeRequest.model_validate(
        request.model_dump(exclude={"period"}) | {"period": dict(request.period)},
    )
    assignment: AssignmentCost | None = None
    tiers: list[AssignmentTierPremium] = []
    for tier, incremental, rule in incremental_tier_rules(request.rule):
        single = AssignmentOvertimeRequest(
            period=request.period,
            rules=(rule,),
            activities=request.activities,
            continuity_reviewed=request.continuity_reviewed,
            continuity_basis=request.continuity_basis,
        )
        priced = cost_assignment_overtime(timeline, single)
        if assignment is None:
            assignment = priced.assignment
        tiers.append(
            AssignmentTierPremium(tier, incremental, priced.rows, priced.premium),
        )
    if assignment is None:
        msg = "At least one overtime tier is required"
        raise ValueError(msg)
    premium = sum((tier.premium for tier in tiers), Fraction(0))
    return AssignmentTieredOvertimeCost(
        "assignment_tiered_salary_overtime_v1",
        request,
        assignment,
        tuple(tiers),
        premium,
        assignment.total + premium,
    )
