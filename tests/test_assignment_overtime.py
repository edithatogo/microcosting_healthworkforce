# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Synthetic cumulative overtime across explicit assignment changes."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.assignment_costing import (
    AssignmentState,
    AssignmentTimeline,
)
from microcosting_healthworkforce.assignment_overtime import (
    AssignmentOvertimeCost,
    AssignmentOvertimeRequest,
    cost_assignment_overtime,
)
from microcosting_healthworkforce.conditions_cli import main
from microcosting_healthworkforce.roster_costing import (
    OvertimeRule,
    PayPeriod,
    cost_overtime_period,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_assignment_costing import CHANGE, START, activity, timeline
from tests.test_roster_costing import award_fortnight_example
from tests.test_source_registry import source


def path_with_overtime_source() -> AssignmentTimeline:
    """Keep salary and overtime evidence separately scoped in each state."""
    current = timeline()
    evidence = source(
        source_id="fictional-overtime",
        sha256="b" * 64,
        classifications=("step-one", "step-two"),
    )
    states = tuple(
        state.model_copy(
            update={
                "release": state.release.model_copy(
                    update={
                        "sources": SourceRegistry(
                            records=(*state.release.sources.records, evidence),
                        ),
                    },
                ),
            },
        )
        for state in current.states
    )
    return current.model_copy(update={"states": states})


def request() -> AssignmentOvertimeRequest:
    """One ordinary $50 hour followed by one $60 hour at 1.5 times salary."""
    return AssignmentOvertimeRequest(
        period=PayPeriod(
            starts_at=START,
            ends_at=START + timedelta(days=1),
            history_through=CHANGE - timedelta(hours=1),
            prior_hours=Decimal(9),
            history_complete=True,
        ),
        rules=(
            OvertimeRule(
                rule_id="fictional-threshold",
                threshold_hours=Decimal(10),
                multiplier=Decimal("1.5"),
                source_id="fictional-overtime",
                source_sha256="b" * 64,
                citation="Fictional continuity and threshold clause",
                effective_from=date(2026, 1, 1),
                effective_to=date(2027, 1, 1),
                reviewed=True,
            ),
        ),
        activities=(activity(),),
        continuity_reviewed=True,
        continuity_basis="Fictional rule carries eligible worked hours across classes",
    )


def test_assignment_transition_preserves_accumulator_and_source_lineage() -> None:
    """The second class uses its $60 salary and the first class's worked hour."""
    result = cost_assignment_overtime(path_with_overtime_source(), request())
    assert_that(result.assignment.total == Fraction(110))
    assert_that(result.premium == Fraction(30))
    assert_that(result.total == Fraction(140))
    assert_that([row.assignment.state_id for row in result.rows] == ["first", "second"])
    assert_that(
        [row.ordinary_hours for row in result.rows] == [Fraction(1), Fraction(0)],
    )
    assert_that(
        [row.overtime_hours for row in result.rows] == [Fraction(0), Fraction(1)],
    )
    assert_that(all(row.rule.source_sha256 == "b" * 64 for row in result.rows))
    assert_that(result.rows[1].assignment.release_id == "step-two")


def test_single_assignment_agrees_with_existing_overtime_method() -> None:
    """A constant state reduces to the established single-release calculation."""
    current = path_with_overtime_source()
    event = activity().model_copy(update={"ends_at": CHANGE})
    spec = request().model_copy(update={"activities": (event,)})
    spec = spec.model_copy(
        update={"period": spec.period.model_copy(update={"prior_hours": Decimal(10)})},
    )
    composed = cost_assignment_overtime(current, spec)
    existing = cost_overtime_period(
        current.states[0].release,
        spec.period,
        spec.rules,
        (event,),
        "UTC",
    )
    assert_that(
        composed.total
        == Fraction(existing.exact_total_numerator, existing.exact_total_denominator),
    )
    assert_that(
        composed.premium
        == Fraction(
            existing.exact_premium_numerator,
            existing.exact_premium_denominator,
        ),
    )


def test_source_backed_fortnight_example_uses_existing_wage_and_rule() -> None:
    """A fictional worker at the sourced award rate costs AUD 51.48."""
    rates, history, overtime, event = award_fortnight_example()
    current = AssignmentTimeline(
        timeline_id="fictional-fortnight",
        subject_id=event.resource_id,
        as_known_on=date(2026, 11, 30),
        history_complete=True,
        states=(
            AssignmentState(
                state_id="fictional-award-assignment",
                starts_at=history.starts_at,
                ends_at=history.ends_at,
                release=rates,
                timezone="Australia/Brisbane",
                decision_id="fictional-award-decision",
                decision_made_on=date(2025, 7, 1),
                decision_known_on=date(2025, 7, 1),
                earlier_effect_reviewed=False,
                decision_kind="analyst_scenario",
                decision_basis="Fictional assignment for the documented award example",
                decision_reviewed=True,
            ),
        ),
    )
    spec = AssignmentOvertimeRequest(
        period=history,
        rules=(overtime,),
        activities=(event,),
        continuity_reviewed=True,
        continuity_basis="One declared synthetic assignment during the fortnight",
    )
    result = cost_assignment_overtime(current, spec)
    assert_that(result.total == Fraction("51.48"))
    assert_that(result.premium == Fraction("12.87"))
    assert_that(result.rows[0].rule.source_sha256 == rates.sources.records[1].sha256)


def test_exact_segmentation_does_not_reset_or_round_the_threshold() -> None:
    """Split 20/40-minute work at the class edge and within the second class."""
    current = path_with_overtime_source()
    event = activity().model_copy(
        update={
            "starts_at": CHANGE - timedelta(minutes=20),
            "ends_at": CHANGE + timedelta(minutes=40),
        },
    )
    spec = request()
    rule = spec.rules[0].model_copy(update={"threshold_hours": Decimal("0.5")})
    history = spec.period.model_copy(
        update={"prior_hours": Decimal(0), "history_through": event.starts_at},
    )
    unsplit = spec.model_copy(
        update={"activities": (event,), "period": history, "rules": (rule,)},
    )
    pieces = (
        event.model_copy(
            update={"activity_id": "part-a", "ends_at": CHANGE + timedelta(minutes=10)},
        ),
        event.model_copy(
            update={
                "activity_id": "part-b",
                "starts_at": CHANGE + timedelta(minutes=10),
            },
        ),
    )
    with localcontext() as context:
        context.prec = 3
        first = cost_assignment_overtime(current, unsplit)
        second = cost_assignment_overtime(
            current,
            unsplit.model_copy(update={"activities": pieces}),
        )
    assert_that(first.total == second.total == Fraction(215, 3))
    assert_that(first.premium == second.premium == Fraction(15))


def test_rule_changes_at_local_midnight_without_resetting_worked_hours() -> None:
    """A Brisbane midnight changes the selected rule inside a single activity."""
    current = path_with_overtime_source()
    second = current.states[1].model_copy(update={"timezone": "Australia/Brisbane"})
    current = current.model_copy(update={"states": (current.states[0], second)})
    start = datetime(2026, 6, 1, 13, 30, tzinfo=UTC)
    event = activity().model_copy(
        update={"starts_at": start, "ends_at": start + timedelta(hours=1)},
    )
    spec = request()
    before = spec.rules[0].model_copy(
        update={"threshold_hours": Decimal(0), "effective_to": date(2026, 6, 2)},
    )
    after = before.model_copy(
        update={
            "rule_id": "next-day",
            "effective_from": date(2026, 6, 2),
            "effective_to": date(2027, 1, 1),
            "multiplier": Decimal(2),
        },
    )
    history = spec.period.model_copy(
        update={"history_through": start, "prior_hours": Decimal(0)},
    )
    result = cost_assignment_overtime(
        current,
        spec.model_copy(
            update={
                "period": history,
                "activities": (event,),
                "rules": (before, after),
            },
        ),
    )
    assert_that(
        [row.rule.rule_id for row in result.rows]
        == ["fictional-threshold", "next-day"],
    )
    assert_that(
        [row.cumulative_before for row in result.rows] == [Fraction(0), Fraction(1, 2)],
    )
    assert_that(result.total == Fraction(105))


@pytest.mark.parametrize(
    ("invalid", "message"),
    [
        ("continuity", "Input should be True"),
        ("history", "History must be stated"),
        ("partial", "exactly one resource"),
        ("scope", "No verified source coverage"),
        ("hash", "Overtime rule source hash mismatch"),
        ("rule-date", "does not cover activity date"),
        ("period", "outside the explicit pay period"),
        ("allocation", "consistent allocation identity"),
    ],
)
def test_unreviewed_or_uncovered_overtime_fails_closed(
    invalid: str,
    message: str,
) -> None:
    """The accumulator is explicit and each state's source must cover its class."""
    current = path_with_overtime_source()
    spec = request()
    if invalid == "continuity":
        spec = spec.model_copy(update={"continuity_reviewed": False})
    elif invalid == "history":
        spec = spec.model_copy(
            update={
                "period": spec.period.model_copy(update={"history_through": CHANGE}),
            },
        )
    elif invalid == "partial":
        spec = spec.model_copy(
            update={
                "activities": (
                    activity().model_copy(update={"resources": Decimal("0.5")}),
                ),
            },
        )
    elif invalid == "hash":
        spec = spec.model_copy(
            update={
                "rules": (
                    spec.rules[0].model_copy(update={"source_sha256": "c" * 64}),
                ),
            },
        )
    elif invalid == "rule-date":
        spec = spec.model_copy(
            update={
                "rules": (
                    spec.rules[0].model_copy(update={"effective_to": date(2026, 6, 1)}),
                ),
            },
        )
    elif invalid == "period":
        spec = spec.model_copy(
            update={"period": spec.period.model_copy(update={"ends_at": CHANGE})},
        )
    elif invalid == "allocation":
        event = activity()
        spec = spec.model_copy(
            update={
                "activities": (
                    event.model_copy(
                        update={"ends_at": CHANGE, "allocation_id": "one"},
                    ),
                    event.model_copy(
                        update={
                            "activity_id": "second",
                            "starts_at": CHANGE,
                            "allocation_id": "two",
                        },
                    ),
                ),
            },
        )
    else:
        second = current.states[1]
        changed_source = second.release.sources.records[1].model_copy(
            update={"classifications": ("step-one",)},
        )
        changed_release = second.release.model_copy(
            update={
                "sources": SourceRegistry(
                    records=(second.release.sources.records[0], changed_source),
                ),
            },
        )
        current = current.model_copy(
            update={
                "states": (
                    current.states[0],
                    second.model_copy(update={"release": changed_release}),
                ),
            },
        )
    with pytest.raises(ValueError, match=message):
        cost_assignment_overtime(current, spec)


def test_assignment_overtime_cli_matches_api_and_rejects_overwrite(
    tmp_path: Path,
) -> None:
    """The explicit JSON route returns the same exact ledger and never overwrites."""
    current = path_with_overtime_source()
    spec = request()
    timeline_path = tmp_path / "timeline.json"
    request_path = tmp_path / "request.json"
    output_path = tmp_path / "result.json"
    timeline_path.write_text(current.model_dump_json())
    request_path.write_text(spec.model_dump_json())
    args = [
        "--timeline",
        str(timeline_path),
        "--assignment-overtime",
        str(request_path),
        "--output",
        str(output_path),
    ]
    assert_that(main(args) == 0)
    actual = json.loads(output_path.read_text())
    expected = cost_assignment_overtime(current, spec)
    assert_that(
        actual == json.loads(TypeAdapter(AssignmentOvertimeCost).dump_json(expected)),
    )
    assert_that(Fraction(actual["total"]) == Fraction(140))
    with pytest.raises(FileExistsError):
        main(args)


def test_assignment_overtime_cli_rejects_other_routes_before_writing(
    tmp_path: Path,
) -> None:
    """A combined overtime ledger cannot silently ignore comparison options."""
    current = path_with_overtime_source()
    timeline_path = tmp_path / "timeline.json"
    request_path = tmp_path / "request.json"
    output_path = tmp_path / "result.json"
    timeline_path.write_text(current.model_dump_json())
    request_path.write_text(request().model_dump_json())
    args = [
        "--timeline",
        str(timeline_path),
        "--assignment-overtime",
        str(request_path),
        "--output",
        str(output_path),
        "--compare-assignment-request",
        "unused.json",
    ]
    with pytest.raises(SystemExit):
        main(args)
    assert_that(not output_path.exists())
