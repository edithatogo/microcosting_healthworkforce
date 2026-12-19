# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Run single-release, knowledge-dated or assignment-path costing from JSON."""

import argparse
import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Literal
lazy from datetime import date

from pydantic import TypeAdapter

from microcosting_healthworkforce.assignment_costing import (
    AssignmentCost,
    AssignmentTimeline,
)
from microcosting_healthworkforce.assignment_overtime import (
    AssignmentOvertimeCost,
    AssignmentOvertimeRequest,
    AssignmentTieredOvertimeCost,
    AssignmentTieredOvertimeRequest,
    cost_assignment_overtime,
    cost_assignment_tiered_overtime,
)
from microcosting_healthworkforce.assignment_requests import (
    AssignmentCostWithReimbursements,
    AssignmentRequest,
    AssignmentScenarioComparison,
    compare_assignment_requests,
    cost_assignment_with_reimbursements,
    run_assignment_request,
)
from microcosting_healthworkforce.capacity_costing import (
    CapacityScenarioInputs,
    CapacityScenarioResult,
    capacity_scenario,
)
from microcosting_healthworkforce.condition_history import (
    ConditionHistory,
    ReleasePin,
    release_sha256,
)
from microcosting_healthworkforce.conditions import (
    ConditionCostResult,
    ConditionRelease,
    ConditionSnapshotResult,
    SnapshotQuantity,
    WorkbookConditionOrigin,
    cost_condition_activity,
    cost_condition_snapshot,
)
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.minimum_engagement import (
    MinimumEngagementResult,
    MinimumEngagementRule,
    cost_minimum_engagement,
)
from microcosting_healthworkforce.periodic_allowance import (
    AllowancePeriod,
    PeriodicAllowanceCost,
    cost_periodic_allowance,
)
from microcosting_healthworkforce.roster_costing import (
    OvertimeRule,
    PayPeriod,
    RosterHolidayPolicy,
    cost_overtime_period,
)
from microcosting_healthworkforce.rule_interaction import (
    TieredInteractionResult,
    TieredInteractionRules,
    cost_minimum_with_tiered_overtime,
)
from microcosting_healthworkforce.sa_medical_allowances import (
    SAMedicalCost,
    SAMedicalRequest,
    cost_sa_medical,
)
from microcosting_healthworkforce.sa_scientist_allowances import (
    SaScientistDayOff,
    SaScientistDayOffCost,
    cost_sa_scientist_day_off,
)
from microcosting_healthworkforce.sa_scientist_duty import (
    SaScientistDuty,
    SaScientistDutyCost,
    cost_sa_scientist_duty,
)
from microcosting_healthworkforce.sa_scientist_overtime import (
    SaScientistCost,
    SaScientistDay,
    cost_sa_scientist_overtime,
)
from microcosting_healthworkforce.sa_scientist_recall import (
    SaScientistRecall,
    SaScientistRecallCost,
    cost_sa_scientist_recall,
)
from microcosting_healthworkforce.tiered_overtime import (
    TieredOvertimeResult,
    TieredOvertimeRule,
    cost_tiered_overtime,
)
from microcosting_healthworkforce.unit_quotes import QuoteModel
lazy from microcosting_healthworkforce.reimbursement import ReimbursementPeriod


class AssignmentReimbursementRequest(QuoteModel):
    """Reviewed claim period explicitly bound to the assignment subject."""

    reviewed_subject_id: str
    period: ReimbursementPeriod


class RosterRequest(QuoteModel):
    """Explicit roster history and overtime rule for a single worker."""

    period: PayPeriod
    rule: (
        OvertimeRule
        | tuple[OvertimeRule, ...]
        | TieredOvertimeRule
        | RosterHolidayPolicy
    )
    activities: tuple[Activity, ...]
    timezone: str


class PeriodicAllowanceRequest(QuoteModel):
    """An allowance component and the reviewed portions of a payroll period."""

    component: str
    period: AllowancePeriod


class MinimumEngagementRequest(QuoteModel):
    """One actual start with a separately reviewed minimum rule."""

    rule: MinimumEngagementRule
    activity: Activity
    timezone: str


class TieredMinimumRequest(QuoteModel):
    """One actual engagement with an explicitly reviewed tiered interaction."""

    period: PayPeriod
    rules: TieredInteractionRules
    activity: Activity
    timezone: str


@dataclass(frozen=True)
class TieredMinimumRun:
    """Bind the selected interaction to the exact request and release."""

    schema_version: Literal[1]
    request_sha256: str
    release_sha256: str
    request: TieredMinimumRequest
    result: TieredInteractionResult


@dataclass(frozen=True)
class TieredRosterRun:
    """Bind a tiered result to the exact input and reviewed release."""

    schema_version: Literal[1]
    request_sha256: str
    release_sha256: str
    request: RosterRequest
    result: TieredOvertimeResult


@dataclass(frozen=True)
class SAMedicalRun:
    """Bind the award calculation to the submitted request bytes."""

    schema_version: Literal[1]
    request_sha256: str
    calculation: SAMedicalCost


@dataclass(frozen=True)
class SaScientistRun:
    """Bind the submitted day to the selected condition release."""

    schema_version: Literal[1]
    request_sha256: str
    release_sha256: str
    result: SaScientistCost


@dataclass(frozen=True)
class SaScientistDayOffRun:
    """Bind the day-off election to the submitted request and release."""

    schema_version: Literal[1]
    request_sha256: str
    release_sha256: str
    result: SaScientistDayOffCost


@dataclass(frozen=True)
class SaScientistDutyRun:
    """Bind one reviewed mixed duty to the selected release and submitted bytes."""

    schema_version: Literal[1]
    request_sha256: str
    release_sha256: str
    result: SaScientistDutyCost


@dataclass(frozen=True)
class SaScientistRecallRun:
    """Keep recall history and recovery bound to the selected edition."""

    schema_version: Literal[1]
    request_sha256: str
    release_sha256: str
    result: SaScientistRecallCost


class SnapshotRequest(SnapshotQuantity):
    """Explicit nominal paid hours and valuation date for a snapshot."""

    as_of: date


@dataclass(frozen=True)
class _SingleReleaseReceipt:
    """Bind a calculation to the submitted bytes and the resolved release."""

    schema_version: Literal[1]
    request_sha256: str
    release_sha256: str
    release: ConditionRelease


@dataclass(frozen=True)
class SnapshotReceipt(_SingleReleaseReceipt):
    """Retain the inputs and result of an existing static snapshot."""

    request: SnapshotRequest
    result: ConditionSnapshotResult


@dataclass(frozen=True)
class ActivityReceipt(_SingleReleaseReceipt):
    """Retain the inputs, timezone and result of an existing dated activity."""

    request: Activity
    timezone: str
    result: ConditionCostResult


@dataclass(frozen=True)
class MinimumEngagementReceipt(_SingleReleaseReceipt):
    """Retain the source-linked minimum, original work and exact result."""

    request: MinimumEngagementRequest
    result: MinimumEngagementResult


class CapacityRequest(CapacityScenarioInputs):
    """Explicit annual capacity assumptions and valuation date."""

    as_of: date


@dataclass(frozen=True)
class CapacityReceipt:
    """Bind a capacity result to the submitted request and resolved release."""

    schema_version: Literal[1]
    request_sha256: str
    release_sha256: str
    release: ConditionRelease
    request: CapacityRequest
    result: CapacityScenarioResult


def _load_release(release_path: Path, origin_path: Path | None) -> ConditionRelease:
    """Bind an explicit origin mapping before accepting the release for costing."""
    release = ConditionRelease.model_validate_json(release_path.read_bytes())
    if origin_path is not None:
        origins = TypeAdapter(dict[str, WorkbookConditionOrigin]).validate_json(
            origin_path.read_bytes(),
        )
        if not origins.keys() <= {item.condition_id for item in release.conditions}:
            msg = "Workbook origins reference unknown condition IDs"
            raise ValueError(msg)
        for item in release.conditions:
            origin = origins.get(item.condition_id)
            if origin is not None and item.workbook_origin not in (None, origin):
                msg = "Workbook origin conflicts with existing release evidence"
                raise ValueError(msg)
        updated = release.model_copy(
            update={
                "conditions": tuple(
                    item.model_copy(
                        update={
                            "workbook_origin": origins.get(
                                item.condition_id,
                                item.workbook_origin,
                            ),
                        },
                    )
                    for item in release.conditions
                ),
            },
        )
        release = ConditionRelease.model_validate(updated.model_dump())

    return release


def _assignment_output(
    timeline: AssignmentTimeline,
    request: AssignmentRequest,
    comparison_path: Path | None,
    alternative_path: Path | None,
    reimbursement_path: Path | None,
) -> str:
    if reimbursement_path is not None:
        reviewed = AssignmentReimbursementRequest.model_validate_json(
            reimbursement_path.read_bytes(),
        )
        combined = cost_assignment_with_reimbursements(
            timeline,
            request,
            reviewed.period,
            reviewed_subject_id=reviewed.reviewed_subject_id,
        )
        return (
            TypeAdapter(AssignmentCostWithReimbursements).dump_json(combined).decode()
        )
    if comparison_path is None:
        result = run_assignment_request(timeline, request)
        return TypeAdapter(AssignmentCost).dump_json(result).decode("utf-8")
    alternative = TypeAdapter(AssignmentRequest).validate_json(
        comparison_path.read_bytes(),
    )
    alternative_timeline = (
        timeline
        if alternative_path is None
        else AssignmentTimeline.model_validate_json(alternative_path.read_bytes())
    )
    comparison = compare_assignment_requests(
        timeline,
        request,
        alternative_timeline,
        alternative,
    )
    return (
        TypeAdapter(AssignmentScenarioComparison).dump_json(comparison).decode("utf-8")
    )


def _validate_comparison_options(
    parser: argparse.ArgumentParser,
    args: argparse.Namespace,
) -> None:
    if (
        args.assignment_overtime is not None
        or args.assignment_tiered_overtime is not None
    ) and (
        args.compare_assignment_request is not None
        or args.alternative_timeline is not None
        or args.reimbursements is not None
    ):
        parser.error(
            "Assignment overtime cannot be combined with comparison or reimbursements",
        )
    if args.reimbursements is not None and (
        args.timeline is None or args.compare_assignment_request is not None
    ):
        parser.error(
            "--reimbursements requires --timeline and a single assignment request",
        )
    if args.compare_assignment_request is not None and args.timeline is None:
        parser.error("--compare-assignment-request requires --timeline")
    if (
        args.alternative_timeline is not None
        and args.compare_assignment_request is None
    ):
        parser.error("--alternative-timeline requires --compare-assignment-request")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--release", type=Path)
    sources.add_argument("--history", type=Path, help="Reviewed condition history JSON")
    sources.add_argument("--timeline", type=Path)
    history_selection = parser.add_mutually_exclusive_group()
    history_selection.add_argument(
        "--knowledge-date",
        type=date.fromisoformat,
        help="Select the latest history edition known by this date (YYYY-MM-DD)",
    )
    history_selection.add_argument(
        "--replay-pin",
        type=Path,
        help="Replay the exact edition in a saved release pin JSON",
    )
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--activity", type=Path)
    inputs.add_argument("--activity-receipt", type=Path)
    inputs.add_argument("--roster", type=Path)
    inputs.add_argument("--periodic-allowance", type=Path)
    inputs.add_argument("--sa-medical", type=Path)
    inputs.add_argument("--sa-scientist-overtime", type=Path)
    inputs.add_argument("--sa-scientist-day-off", type=Path)
    inputs.add_argument("--sa-scientist-duty", type=Path)
    inputs.add_argument("--sa-scientist-recall", type=Path)
    inputs.add_argument("--minimum-engagement", type=Path)
    inputs.add_argument("--minimum-tiered", type=Path)
    inputs.add_argument("--snapshot", type=Path)
    inputs.add_argument("--snapshot-receipt", type=Path)
    inputs.add_argument("--capacity", type=Path)
    inputs.add_argument("--capacity-receipt", type=Path)
    inputs.add_argument("--assignment-request", type=Path)
    inputs.add_argument("--assignment-overtime", type=Path)
    inputs.add_argument("--assignment-tiered-overtime", type=Path)
    parser.add_argument("--compare-assignment-request", type=Path)
    parser.add_argument("--alternative-timeline", type=Path)
    parser.add_argument("--reimbursements", type=Path)
    parser.add_argument("--workbook-origins", type=Path)
    parser.add_argument("--timezone")
    parser.add_argument("--output", type=Path, required=True)
    return parser


def _timeline_output(parser: argparse.ArgumentParser, args: argparse.Namespace) -> str:
    """Validate and dispatch the selected assignment path without guessing a mode."""
    if (
        (
            args.assignment_request is None
            and args.assignment_overtime is None
            and args.assignment_tiered_overtime is None
        )
        or args.timezone is not None
        or args.workbook_origins is not None
    ):
        parser.error("--timeline requires an assignment request and state timezones")
    timeline = AssignmentTimeline.model_validate_json(args.timeline.read_bytes())
    if args.assignment_tiered_overtime is not None:
        tiered = AssignmentTieredOvertimeRequest.model_validate_json(
            args.assignment_tiered_overtime.read_bytes(),
        )
        result = cost_assignment_tiered_overtime(timeline, tiered)
        return TypeAdapter(AssignmentTieredOvertimeCost).dump_json(result).decode()
    if args.assignment_overtime is not None:
        overtime = AssignmentOvertimeRequest.model_validate_json(
            args.assignment_overtime.read_bytes(),
        )
        result = cost_assignment_overtime(timeline, overtime)
        return TypeAdapter(AssignmentOvertimeCost).dump_json(result).decode()
    if args.assignment_request is None:
        parser.error("--timeline requires an assignment request")
    request = TypeAdapter(AssignmentRequest).validate_json(
        args.assignment_request.read_bytes(),
    )
    return _assignment_output(
        timeline,
        request,
        args.compare_assignment_request,
        args.alternative_timeline,
        args.reimbursements,
    )


def _validate_single_release_options(
    parser: argparse.ArgumentParser,
    args: argparse.Namespace,
) -> None:
    """Reject assignment-only and misplaced timezone options."""
    if (
        args.assignment_request is not None
        or args.assignment_overtime is not None
        or args.assignment_tiered_overtime is not None
    ):
        parser.error("Assignment requests require --timeline")
    activity_selected = args.activity is not None or args.activity_receipt is not None
    if activity_selected and args.timezone is None:
        parser.error("Activity input requires --timezone")
    if not activity_selected and args.timezone is not None:
        parser.error("--timezone applies only to activity input")


def _snapshot_output(release: ConditionRelease, path: Path, *, receipt: bool) -> str:
    """Serialize the existing snapshot, optionally with its resolved inputs."""
    request_bytes = path.read_bytes()
    request = SnapshotRequest.model_validate_json(request_bytes)
    result = cost_condition_snapshot(release, request.as_of, request.hours)
    if not receipt:
        return result.model_dump_json()
    recorded = SnapshotReceipt(
        1,
        sha256(request_bytes).hexdigest(),
        release_sha256(release),
        release,
        request,
        result,
    )
    return TypeAdapter(SnapshotReceipt).dump_json(recorded).decode()


def _activity_output(
    release: ConditionRelease,
    path: Path,
    timezone: str,
    *,
    receipt: bool,
) -> str:
    """Serialize the existing activity, optionally with its resolved inputs."""
    request_bytes = path.read_bytes()
    request = Activity.model_validate_json(request_bytes)
    result = cost_condition_activity(release, request, timezone)
    if not receipt:
        return result.model_dump_json()
    recorded = ActivityReceipt(
        1,
        sha256(request_bytes).hexdigest(),
        release_sha256(release),
        release,
        request,
        timezone,
        result,
    )
    return TypeAdapter(ActivityReceipt).dump_json(recorded).decode()


def _minimum_engagement_output(release: ConditionRelease, path: Path) -> str:
    """Price one reviewed start and bind its inputs to the existing result."""
    request_bytes = path.read_bytes()
    request = MinimumEngagementRequest.model_validate_json(request_bytes)
    result = cost_minimum_engagement(
        release,
        request.rule,
        request.activity,
        request.timezone,
    )
    recorded = MinimumEngagementReceipt(
        1,
        sha256(request_bytes).hexdigest(),
        release_sha256(release),
        release,
        request,
        result,
    )
    return TypeAdapter(MinimumEngagementReceipt).dump_json(recorded).decode()


def _allowance_output(args: argparse.Namespace, release: ConditionRelease) -> str:
    """Separate medical exposure from the existing periodic payment ledger."""
    if args.sa_scientist_day_off is not None:
        payload = args.sa_scientist_day_off.read_bytes()
        day_off = SaScientistDayOff.model_validate_json(payload)
        run_day_off = SaScientistDayOffRun(
            1,
            sha256(payload).hexdigest(),
            release_sha256(release),
            cost_sa_scientist_day_off(release, day_off),
        )
        return TypeAdapter(SaScientistDayOffRun).dump_json(run_day_off).decode()
    if args.sa_scientist_duty is not None:
        payload = args.sa_scientist_duty.read_bytes()
        duty = SaScientistDuty.model_validate_json(payload)
        run_duty = SaScientistDutyRun(
            1,
            sha256(payload).hexdigest(),
            release_sha256(release),
            cost_sa_scientist_duty(release, duty),
        )
        return TypeAdapter(SaScientistDutyRun).dump_json(run_duty).decode()
    if args.sa_scientist_recall is not None:
        payload = args.sa_scientist_recall.read_bytes()
        recalls = SaScientistRecall.model_validate_json(payload)
        run_recall = SaScientistRecallRun(
            1,
            sha256(payload).hexdigest(),
            release_sha256(release),
            cost_sa_scientist_recall(release, recalls),
        )
        return TypeAdapter(SaScientistRecallRun).dump_json(run_recall).decode()
    if args.sa_scientist_overtime is not None:
        payload = args.sa_scientist_overtime.read_bytes()
        day = SaScientistDay.model_validate_json(payload)
        receipt = SaScientistRun(
            1,
            sha256(payload).hexdigest(),
            release_sha256(release),
            cost_sa_scientist_overtime(release, day),
        )
        return TypeAdapter(SaScientistRun).dump_json(receipt).decode()
    if args.sa_medical is not None:
        payload = args.sa_medical.read_bytes()
        medical = SAMedicalRequest.model_validate_json(payload)
        run = SAMedicalRun(
            1,
            sha256(payload).hexdigest(),
            cost_sa_medical(release, medical),
        )
        encoded = TypeAdapter(SAMedicalRun).dump_json(run).decode()
    else:
        allowance = PeriodicAllowanceRequest.model_validate_json(
            args.periodic_allowance.read_bytes(),
        )
        allowance_cost = cost_periodic_allowance(
            release,
            allowance.component,
            allowance.period,
        )
        encoded = TypeAdapter(PeriodicAllowanceCost).dump_json(allowance_cost).decode()
    return encoded


def _single_release_output(
    parser: argparse.ArgumentParser,
    args: argparse.Namespace,
    release: ConditionRelease,
) -> str:
    """Dispatch the existing single-release calculation on a validated edition."""
    if args.minimum_engagement is not None:
        encoded = _minimum_engagement_output(release, args.minimum_engagement)
    elif args.minimum_tiered is not None:
        request_bytes = args.minimum_tiered.read_bytes()
        request = TieredMinimumRequest.model_validate_json(request_bytes)
        result = TieredMinimumRun(
            1,
            sha256(request_bytes).hexdigest(),
            release_sha256(release),
            request,
            cost_minimum_with_tiered_overtime(
                release,
                request.period,
                request.rules,
                request.activity,
                request.timezone,
            ),
        )
        encoded = TypeAdapter(TieredMinimumRun).dump_json(result).decode()
    elif args.roster is not None:
        roster_bytes = args.roster.read_bytes()
        roster = RosterRequest.model_validate_json(roster_bytes)
        if isinstance(roster.rule, TieredOvertimeRule):
            result = TieredRosterRun(
                1,
                sha256(roster_bytes).hexdigest(),
                release_sha256(release),
                roster,
                cost_tiered_overtime(
                    release,
                    roster.period,
                    roster.rule,
                    roster.activities,
                    roster.timezone,
                ),
            )
            encoded = TypeAdapter(TieredRosterRun).dump_json(result).decode()
        else:
            encoded = cost_overtime_period(
                release,
                roster.period,
                roster.rule,
                roster.activities,
                roster.timezone,
            ).model_dump_json()
    elif (
        args.sa_medical is not None
        or args.periodic_allowance is not None
        or args.sa_scientist_overtime is not None
        or args.sa_scientist_day_off is not None
        or args.sa_scientist_duty is not None
        or args.sa_scientist_recall is not None
    ):
        encoded = _allowance_output(args, release)
    elif args.capacity is not None or args.capacity_receipt is not None:
        path = args.capacity if args.capacity is not None else args.capacity_receipt
        request_bytes = path.read_bytes()
        capacity = CapacityRequest.model_validate_json(request_bytes)
        assumptions = CapacityScenarioInputs.model_validate_json(
            capacity.model_dump_json(exclude={"as_of"}),
        )
        result = capacity_scenario(
            release,
            capacity.as_of,
            assumptions,
        )
        if args.capacity_receipt is not None:
            receipt = CapacityReceipt(
                1,
                sha256(request_bytes).hexdigest(),
                release_sha256(release),
                release,
                capacity,
                result,
            )
            encoded = TypeAdapter(CapacityReceipt).dump_json(receipt).decode()
        else:
            encoded = result.model_dump_json()
    elif args.snapshot is not None or args.snapshot_receipt is not None:
        path = args.snapshot if args.snapshot is not None else args.snapshot_receipt
        encoded = _snapshot_output(
            release,
            path,
            receipt=args.snapshot_receipt is not None,
        )
    elif (args.activity is not None or args.activity_receipt is not None) and (
        args.timezone is not None
    ):
        path = args.activity if args.activity is not None else args.activity_receipt
        encoded = _activity_output(
            release,
            path,
            args.timezone,
            receipt=args.activity_receipt is not None,
        )
    else:
        parser.error(
            "An activity and timezone, a snapshot or a capacity request is required",
        )
    return encoded


def _history_output(parser: argparse.ArgumentParser, args: argparse.Namespace) -> str:
    """Apply the existing costing modes to a selected or replayed edition."""
    if args.workbook_origins is not None:
        parser.error("Include workbook origins in the reviewed history edition")
    selection: date | Path | None = args.knowledge_date or args.replay_pin
    if selection is None:
        parser.error("--history requires --knowledge-date or --replay-pin")
    history_bytes = args.history.read_bytes()
    history = ConditionHistory.model_validate_json(history_bytes)
    if isinstance(selection, date):
        release, pin = history.select(selection)
    else:
        pin = ReleasePin.model_validate_json(selection.read_bytes())
        release = history.replay(pin)
    output = _single_release_output(parser, args, release)
    metadata = json.dumps(
        {
            "schema_version": 1,
            "history_sha256": sha256(history_bytes).hexdigest(),
            "release_pin": pin.model_dump(mode="json"),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    # Embed the existing serializer's JSON without reparsing numeric fields.
    return metadata.removesuffix("}") + f',"output":{output}}}'


def main(argv: list[str] | None = None) -> int:
    """Validate both inputs, then create a new output without overwriting files."""
    parser = _parser()
    args = parser.parse_args(argv)
    _validate_comparison_options(parser, args)
    if args.history is None and (
        args.knowledge_date is not None or args.replay_pin is not None
    ):
        parser.error("--knowledge-date and --replay-pin require --history")
    if args.timeline is not None:
        encoded = _timeline_output(parser, args)
    else:
        _validate_single_release_options(parser, args)
        if args.history is not None:
            encoded = _history_output(parser, args)
        else:
            release = _load_release(args.release, args.workbook_origins)
            encoded = _single_release_output(parser, args, release)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(encoded)
        output.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
