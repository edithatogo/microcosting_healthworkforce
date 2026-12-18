# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Explicit assignment requests share pricing and preserve serialized lineage."""

import json
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from microcosting_healthworkforce.assignment_costing import (
    AssignmentCost,
    AssignmentTimeline,
    cost_assignment_activities,
    cost_assignment_snapshot,
)
from microcosting_healthworkforce.assignment_requests import (
    AssignmentActivitiesRequest,
    AssignmentCostWithReimbursements,
    AssignmentRequest,
    AssignmentSnapshotRequest,
    compare_assignment_requests,
    cost_assignment_with_reimbursements,
    run_assignment_request,
)
from microcosting_healthworkforce.conditions_cli import main
from microcosting_healthworkforce.leave_pricing import (
    nsw_online_study_leave_hours,
    vic_hama_historical_study_leave_hours,
    vic_scientist_development_credit_balance,
    vic_scientist_ungranted_development_leave_credit,
)
from microcosting_healthworkforce.reimbursement import (
    ReimbursementClaim,
    ReimbursementPeriod,
    ReimbursementSubcap,
    build_reimbursement_ledger,
)
from tests.checks import assert_that
from tests.test_assignment_costing import CHANGE, activity, timeline
from tests.test_reimbursement import directed_expense, sa_expense
from tests.test_source_registry import source


def files(tmp_path: Path, mode: str) -> tuple[list[str], Path]:
    """Only fictional assignments and resource quantities enter CLI fixtures."""
    path = tmp_path / "timeline.json"
    request = tmp_path / "request.json"
    output = tmp_path / "result.json"
    path.write_text(timeline().model_dump_json())
    data = (
        {"mode": "snapshot", "when": CHANGE.isoformat(), "hours": "2"}
        if mode == "snapshot"
        else {"mode": "activities", "activities": [activity().model_dump(mode="json")]}
    )
    request.write_text(json.dumps(data))
    return [
        "--timeline",
        str(path),
        "--assignment-request",
        str(request),
        "--output",
        str(output),
    ], output


@pytest.mark.parametrize("mode", ["snapshot", "activities"])
def test_assignment_request_cli_matches_shared_api(tmp_path: Path, mode: str) -> None:
    """Request adapter, CLI and direct functions produce identical full ledgers."""
    args, output = files(tmp_path, mode)
    request = TypeAdapter(AssignmentRequest).validate_json(Path(args[3]).read_bytes())
    expected = (
        cost_assignment_snapshot(timeline(), CHANGE, Decimal(2))
        if mode == "snapshot"
        else cost_assignment_activities(timeline(), (activity(),))
    )
    assert_that(run_assignment_request(timeline(), request) == expected)
    assert_that(main(args) == 0)
    data = json.loads(output.read_text())
    assert_that(data == json.loads(TypeAdapter(AssignmentCost).dump_json(expected)))
    assert_that(data["timeline_sha256"] == expected.timeline_sha256)
    assert_that(Fraction(data["total"]) == expected.total)
    assert_that(
        data["timeline"]["states"][1]["decision_id"] == "fictional-decision-two",
    )
    assert_that(data["rows"][0]["release_sha256"] == expected.rows[0].release_sha256)
    assert_that(data["method_id"] == "declared_assignment_path_v1")
    original = output.read_bytes()
    with pytest.raises(FileExistsError):
        main(args)
    assert_that(output.read_bytes() == original)


@pytest.mark.parametrize(
    "extra",
    [
        ["--release", "unused.json"],
        ["--snapshot", "unused.json"],
        ["--activity", "unused.json"],
        ["--timezone", "UTC"],
    ],
)
def test_assignment_cli_rejects_conflicting_routes(
    tmp_path: Path,
    extra: list[str],
) -> None:
    """Each request has one source route and its own explicit mode/timezone."""
    args, output = files(tmp_path, "snapshot")
    with pytest.raises(SystemExit):
        main([*args, *extra])
    assert_that(not output.exists())


@pytest.mark.parametrize(
    "payload",
    [
        '{"mode":"projection","when":"2026-06-01T12:00:00Z","hours":"2"}',
        '{"mode":"snapshot","when":"2026-06-01T12:00:00","hours":"2"}',
        '{"mode":"snapshot","when":"2026-06-01T12:00:00Z","hours":"NaN"}',
        '{"mode":"activities","activities":[]}',
        '{"mode":"snapshot","when":"2026-06-01T12:00:00Z","hours":"2","default_rate":"50"}',
    ],
)
def test_assignment_cli_rejects_invalid_requests(tmp_path: Path, payload: str) -> None:
    """Unknown modes, naive dates, invalid quantities and legacy defaults fail."""
    args, output = files(tmp_path, "snapshot")
    Path(args[3]).write_text(payload)
    with pytest.raises(ValidationError):
        main(args)
    assert_that(not output.exists())


def test_assignment_adapter_revalidates_unchecked_request_copy(tmp_path: Path) -> None:
    """Unchecked model copies cannot introduce negative nominal quantities."""
    args, _ = files(tmp_path, "snapshot")
    request = TypeAdapter(AssignmentRequest).validate_json(Path(args[3]).read_bytes())
    bad = request.model_copy(update={"hours": Decimal(-1)})
    with pytest.raises(ValueError, match="greater than or equal"):
        run_assignment_request(timeline(), bad)
    unparsed = request.model_copy(update={"hours": "1/3"})
    with pytest.raises(ValidationError, match="Input should be an instance"):
        run_assignment_request(timeline(), unparsed)


def test_assignment_request_cannot_be_used_as_single_release(tmp_path: Path) -> None:
    """The explicit assignment route cannot silently fall back to legacy flags."""
    args, output = files(tmp_path, "snapshot")
    args[0] = "--release"
    with pytest.raises(SystemExit):
        main(args)
    assert_that(not output.exists())


def test_explicit_assignment_sensitivity_retains_both_ledgers(tmp_path: Path) -> None:
    """Price the declared comparison using the same static valuation function."""
    args, _ = files(tmp_path, "snapshot")
    baseline = TypeAdapter(AssignmentRequest).validate_json(Path(args[3]).read_bytes())
    alternative = TypeAdapter(AssignmentRequest).validate_python(
        {**baseline.model_dump(), "hours": Decimal(3)},
    )
    path = timeline()
    result = compare_assignment_requests(path, baseline, path, alternative)
    assert_that(result.baseline == cost_assignment_snapshot(path, CHANGE, Decimal(2)))
    assert_that(
        result.alternative == cost_assignment_snapshot(path, CHANGE, Decimal(3)),
    )
    assert_that(result.difference * 2 == result.baseline.total)


def test_dynamic_assignment_sensitivity_prices_both_sides_of_change() -> None:
    """The alternative increases utilisation across both effective wage periods."""
    path = timeline()
    original = activity()
    half = original.model_copy(update={"resources": Decimal("0.5")})
    adapter = TypeAdapter(AssignmentRequest)
    baseline = adapter.validate_python(
        {"mode": "activities", "activities": (half,)},
    )
    alternative = adapter.validate_python(
        {"mode": "activities", "activities": (original,)},
    )
    result = compare_assignment_requests(path, baseline, path, alternative)
    assert_that(result.baseline == cost_assignment_activities(path, (half,)))
    assert_that(result.alternative == cost_assignment_activities(path, (original,)))
    assert_that(result.difference == Fraction(55))
    assert_that(
        [row.state_id for row in result.alternative.rows] == ["first", "second"],
    )


def test_assignment_comparison_cli_emits_exact_difference(tmp_path: Path) -> None:
    """The optional comparison retains both ledgers in the CLI output."""
    args, output = files(tmp_path, "snapshot")
    alternative = tmp_path / "alternative.json"
    request = json.loads(Path(args[3]).read_bytes())
    request["hours"] = "7/3"
    alternative.write_text(json.dumps(request))
    assert_that(main([*args, "--compare-assignment-request", str(alternative)]) == 0)
    data = json.loads(output.read_bytes())
    assert_that(Fraction(data["difference"]) == Fraction(20))
    assert_that(Fraction(data["baseline"]["total"]) == Fraction(120))
    assert_that(Fraction(data["alternative"]["total"]) == Fraction(140))


@pytest.mark.parametrize("reused_id", [None, "timeline", "release"])
def test_dated_assignment_comparison_validates_both_timelines(
    tmp_path: Path,
    reused_id: str | None,
) -> None:
    """A price change needs distinct identities while shared editions stay pinned."""
    args, output = files(tmp_path, "activities")
    alternative = json.loads(Path(args[1]).read_bytes())
    if reused_id != "timeline":
        alternative["timeline_id"] = "synthetic-path-repriced"
    first_release = alternative["states"][0]["release"]
    if reused_id != "release":
        first_release["release_id"] = "step-one-repriced"
    first_release["conditions"][0]["value"] = "110000"
    path = tmp_path / "alternative-timeline.json"
    path.write_text(json.dumps(alternative))
    args += [
        "--compare-assignment-request",
        args[3],
        "--alternative-timeline",
        str(path),
    ]
    if reused_id is None:
        assert_that(main(args) == 0)
        data = json.loads(output.read_bytes())
        assert_that(Fraction(data["baseline"]["total"]) == Fraction(110))
        assert_that(Fraction(data["alternative"]["total"]) == Fraction(115))
        assert_that(Fraction(data["difference"]) == Fraction(5))
    else:
        with pytest.raises(ValueError, match=f"{reused_id.title()} identity reused"):
            main(args)
        assert_that(not output.exists())


@pytest.mark.parametrize(("mode", "labour"), [("snapshot", 120), ("activities", 110)])
@pytest.mark.parametrize("approved_expenses", [True, False])
def test_assignment_and_reviewed_expenses_keep_separate_ledgers(
    tmp_path: Path,
    mode: str,
    labour: int,
    *,
    approved_expenses: bool,
) -> None:
    """The same expense accompanies either a fixed price or a change of rate."""
    path = timeline()
    args, output = files(tmp_path, mode)
    request = TypeAdapter(AssignmentRequest).validate_json(Path(args[3]).read_bytes())
    period = ReimbursementPeriod(
        currency="AUD",
        starts_on=date(2026, 6, 1),
        ends_on=date(2026, 7, 1),
        cap=None,
        prior_use=Decimal(0),
        applicability_evidence="Synthetic reviewed covered development program",
        claims=(
            ReimbursementClaim(
                claim_id="synthetic-expense",
                charged_on=date(2026, 6, 2),
                eligible_amount=Decimal("75.25"),
                approval_evidence="Synthetic approved expense",
            ),
        )
        if approved_expenses
        else (),
    )
    expected_expenses = Fraction("75.25") if approved_expenses else Fraction(0)
    result = cost_assignment_with_reimbursements(
        path,
        request,
        period,
        reviewed_subject_id=path.subject_id,
    )
    assert_that(result.assignment.total == labour)
    assert_that(result.reimbursements.total == expected_expenses)
    assert_that(result.total == labour + expected_expenses)
    with pytest.raises(ValueError, match="reviewed assignment subject"):
        cost_assignment_with_reimbursements(
            path,
            request,
            period,
            reviewed_subject_id="another-subject",
        )
    later_period = period.model_copy(
        update={"starts_on": date(2026, 6, 2)},
    )
    with pytest.raises(ValueError, match="outside the reimbursement reporting period"):
        cost_assignment_with_reimbursements(
            path,
            request,
            later_period,
            reviewed_subject_id=path.subject_id,
        )
    with pytest.raises(ValueError, match="same currency"):
        cost_assignment_with_reimbursements(
            path,
            request,
            period.model_copy(update={"currency": "NZD"}),
            reviewed_subject_id=path.subject_id,
        )
    claims_path = tmp_path / "claims.json"
    claims_path.write_text(
        json.dumps(
            {
                "reviewed_subject_id": path.subject_id,
                "period": period.model_dump(mode="json"),
            },
        ),
    )
    assert_that(main([*args, "--reimbursements", str(claims_path)]) == 0)
    ledger = json.loads(output.read_bytes())
    assert_that(
        ledger
        == json.loads(TypeAdapter(AssignmentCostWithReimbursements).dump_json(result)),
    )
    assert_that("sa_salaried_2021" not in claims_path.read_text())
    assert_that("health_2026" not in output.read_text())


def test_assignment_cli_uses_the_shared_reimbursement_subcap(tmp_path: Path) -> None:
    """Interleaved approved claims retain the same cap balances in API and CLI."""
    path = timeline()
    day = date(2026, 6, 2)
    claims = tuple(
        ReimbursementClaim(
            claim_id=identity,
            charged_on=day,
            eligible_amount=Decimal(amount),
            approval_evidence="Fictional approved expense",
        )
        for identity, amount in (
            ("course-before", "400"),
            ("device", "500"),
            ("course-after", "400"),
        )
    )
    period = ReimbursementPeriod(
        currency="AUD",
        starts_on=date(2026, 6, 1),
        ends_on=date(2026, 7, 1),
        cap=Decimal(1000),
        prior_use=Decimal(100),
        applicability_evidence="Fictional reviewed program",
        claims=claims,
        subcaps=(
            ReimbursementSubcap(
                subcap_id="device",
                cap=Decimal(300),
                prior_use=Decimal(50),
                claim_ids=("device",),
                applicability_evidence="Fictional reviewed subcap",
            ),
        ),
    )
    request = AssignmentActivitiesRequest(mode="activities", activities=(activity(),))
    direct = cost_assignment_with_reimbursements(
        path,
        request,
        period,
        reviewed_subject_id=path.subject_id,
    )
    args, output = files(tmp_path, "activities")
    claims_path = tmp_path / "claims.json"
    claims_path.write_text(
        json.dumps(
            {
                "reviewed_subject_id": path.subject_id,
                "period": period.model_dump(mode="json"),
            },
        ),
    )
    assert_that(main([*args, "--reimbursements", str(claims_path)]) == 0)
    actual = json.loads(output.read_bytes())
    assert_that(
        [Fraction(row["cost"]) for row in actual["reimbursements"]["rows"]]
        == [400, 250, 250],
    )
    assert_that(actual["reimbursements"]["subcaps_remaining"][0]["remaining"] == "0")
    assert_that(Fraction(actual["total"]) == direct.total)
    assert_that(
        Fraction(actual["reimbursements"]["total"]) == direct.reimbursements.total,
    )


@pytest.mark.parametrize("study_rule", ["nsw-online", "vic-hama-historical"])
def test_approved_study_hours_price_across_dated_wage_change(study_rule: str) -> None:
    """One approved study interval retains its identity across two wage slices."""
    requested_hours = Fraction(3, 2)
    if study_rule == "nsw-online":
        approved = nsw_online_study_leave_hours(
            requested_hours,
            equivalent_compulsory_hours=Fraction(3),
        )
    else:
        approved = vic_hama_historical_study_leave_hours(
            requested_hours,
            Fraction(101, 2),
            employment_fraction=Fraction(1, 2),
        )
    original = activity()
    study = original.model_copy(
        update={
            "activity_id": "approved-study",
            "ends_at": original.starts_at + timedelta(minutes=int(approved * 60)),
        },
    )
    request = AssignmentActivitiesRequest(mode="activities", activities=(study,))
    result = run_assignment_request(timeline(), request)
    assert_that(
        [row.exact_hours for row in result.rows] == [Fraction(1), Fraction(1, 2)],
    )
    assert_that({row.activity_id for row in result.rows} == {"approved-study"})
    assert_that(result.total == Fraction(80))


def test_development_credit_redemption_reconciles_dated_roster_hours() -> None:
    """Reconcile one approved redemption against its time credit."""
    path = timeline()
    original = activity()
    redemption = original.model_copy(
        update={
            "activity_id": "development-credit-redemption",
            "ends_at": original.starts_at + timedelta(minutes=90),
        },
    )
    request = AssignmentActivitiesRequest(mode="activities", activities=(redemption,))
    result = run_assignment_request(path, request)
    redeemed = sum((row.exact_hours for row in result.rows), Fraction(0))
    assert_that(redeemed == Fraction(3, 2))
    assert_that(
        vic_scientist_development_credit_balance(Fraction(2), redeemed)
        == Fraction(1, 2),
    )
    assert_that(result.total == Fraction(80))


def test_ungranted_development_credit_snapshot_and_dated_cost() -> None:
    """Value one reviewed credit on a snapshot and across a roster rate change."""
    hours = vic_scientist_ungranted_development_leave_credit(
        Fraction(15, 2),
        valid_application=True,
        leave_granted_in_calendar_year=False,
    )
    path = timeline()
    snapshot = AssignmentSnapshotRequest(
        mode="snapshot",
        when=CHANGE,
        hours=Decimal(hours.numerator) / Decimal(hours.denominator),
    )
    original = activity()
    scheduled = original.model_copy(
        update={
            "activity_id": "approved-development-remedy",
            "ends_at": original.starts_at + timedelta(minutes=int(hours * 60)),
        },
    )
    dated = AssignmentActivitiesRequest(mode="activities", activities=(scheduled,))
    assert_that(run_assignment_request(path, snapshot).total == Fraction(450))
    assert_that(run_assignment_request(path, dated).total == Fraction(440))


def test_sa_expense_at_local_midnight_with_no_worked_hours(tmp_path: Path) -> None:
    """A cancelled trip can cost money even when approved attendance is zero."""
    args, output = files(tmp_path, "snapshot")
    instant = CHANGE + timedelta(hours=2, minutes=30)
    request = AssignmentSnapshotRequest(mode="snapshot", when=instant, hours=Decimal(0))
    Path(args[3]).write_text(request.model_dump_json())
    claims_path = tmp_path / "claims.json"
    claims_path.write_text(
        json.dumps(
            {
                "reviewed_subject_id": timeline().subject_id,
                "period": sa_expense(
                    directed_expense("travel"),
                    date(2026, 6, 2),
                ).model_dump(mode="json"),
            },
        ),
    )
    args.extend(["--reimbursements", str(claims_path)])
    with pytest.raises(ValueError, match="South Australian assignment"):
        main(args)
    assert_that(not output.exists())
    path = Path(args[1])
    data = json.loads(path.read_text())
    for state in data["states"]:
        state["timezone"] = "Australia/Adelaide"
        state["release"]["jurisdiction"] = "SA"
        state["release"]["sources"]["records"][0]["jurisdiction"] = "SA"
    path.write_text(json.dumps(data))
    before = request.model_copy(update={"when": instant - timedelta(microseconds=1)})
    Path(args[3]).write_text(before.model_dump_json())
    with pytest.raises(ValueError, match="outside the reimbursement reporting period"):
        main(args)
    assert_that(not output.exists())
    Path(args[3]).write_text(request.model_dump_json())
    assert_that(main(args) == 0)
    result = json.loads(output.read_bytes())
    assert_that(Fraction(result["assignment"]["total"]) == 0)
    assert_that(Fraction(result["total"]) == Fraction("70.25"))
    review = result["reimbursements"]["rows"][0]["claim"]["sa_salaried_2021"]
    assert_that(review["item"] == "travel")


_HEALTH_ITEMS: tuple[dict[str, object], ...] = (
    {
        "clause": "23.3(a)",
        "radiation_exposure": "Fictional hazard",
        "blood_count_necessary": True,
    },
    {
        "clause": "23.3(b)(v)",
        "item": "rubber_gloves",
        "required": True,
        "employer_supplied": False,
    },
    {
        "clause": "23.3(c)",
        "item": "other_personal_effects",
        "action": "cleaning",
        "work_incident": "Fictional soiling",
        "immediate_notice": True,
        "employee_negligence": False,
    },
    {
        "clause": "23.3(f)",
        "item": "rental",
        "on_call_requirement": "Fictional direction",
        "receipted": True,
    },
    {
        "clause": "23.3(h)(ii)-(iii)",
        "item": "fare",
        "on_duty": True,
        "transport_unavailable": True,
        "reasonable": True,
        "proof": "employer_accepted",
        "agreed_standard": "Fictional rail fare",
        "within_standard": True,
    },
)


def _health_claim(number: int, facts: dict[str, object]) -> dict[str, object]:
    return {
        "claim_id": f"claim-{number}",
        "charged_on": "2026-12-02",
        "eligible_amount": "11/3",
        "approval_evidence": "Fictional approval",
        "health_2026": {
            "expense_id": f"line-{number}",
            "incurred_at": "2026-12-01T22:00:00+10:00",
            "state_id": "second",
            "out_of_pocket": "11/3",
            **facts,
        },
    }


def _health_period(*items: dict[str, object]) -> ReimbursementPeriod:
    return ReimbursementPeriod.model_validate_json(
        json.dumps(
            {
                "currency": "AUD",
                "starts_on": "2026-12-01",
                "ends_on": "2026-12-11",
                "cap": None,
                "prior_use": "0",
                "applicability_evidence": "Fictional expenditure",
                "claims": [_health_claim(i, facts) for i, facts in enumerate(items)],
            },
        ),
    )


def _health_path(
    digest: str = "0a35755a0bd01020ff71218b29a7c10e6240a4b4cccfd53d0ae3c6967b5dff74",
) -> AssignmentTimeline:
    data = json.loads(timeline().model_dump_json())
    data["as_known_on"] = "2026-12-10"
    for state in data["states"]:
        for key in ("starts_at", "ends_at"):
            state[key] = state[key].replace("2026-06", "2026-12")
        state["timezone"] = "Australia/Brisbane"
    data["states"][1]["release"]["sources"]["records"].append(
        source(
            source_id="ma000027-official-award-source-20261201",
            sha256=digest,
            classifications=("step-two",),
            kind="synthetic",
            effective_from=date(2026, 12, 1),
        ).model_dump(mode="json"),
    )
    return AssignmentTimeline.model_validate_json(json.dumps(data))


@pytest.mark.parametrize(("mode", "labour"), [("snapshot", 120), ("activities", 110)])
def test_health_expenses_follow_the_dated_state(
    tmp_path: Path,
    mode: str,
    labour: int,
) -> None:
    """Only the second state covers the expense at the instant of the change."""
    args, output = files(tmp_path, mode)
    path = _health_path()
    Path(args[1]).write_text(path.model_dump_json())
    request_file = Path(args[3])
    request_file.write_text(request_file.read_text().replace("2026-06", "2026-12"))
    request = TypeAdapter(AssignmentRequest).validate_json(request_file.read_bytes())
    period = _health_period(*_HEALTH_ITEMS)
    combined = cost_assignment_with_reimbursements(
        path,
        request,
        period,
        reviewed_subject_id=path.subject_id,
    )
    assert_that(combined.assignment.total == labour)
    assert_that(combined.reimbursements.total == Fraction(55, 3))
    assert_that(combined.total == labour + Fraction(55, 3))
    claims = tmp_path / "expenses.json"
    claims.write_text(
        json.dumps(
            {
                "reviewed_subject_id": path.subject_id,
                "period": period.model_dump(mode="json"),
            },
        ),
    )
    args.extend(["--reimbursements", str(claims)])
    Path(args[1]).write_text(_health_path("a" * 64).model_dump_json())
    with pytest.raises(ValueError, match="MA000027"):
        main(args)
    assert_that(not output.exists())
    Path(args[1]).write_text(path.model_dump_json())
    assert_that(main(args) == 0)
    expected = TypeAdapter(AssignmentCostWithReimbursements).dump_json(combined)
    assert_that(json.loads(output.read_bytes()) == json.loads(expected))


@pytest.mark.parametrize(
    ("item", "change"),
    [
        (0, {"blood_count_necessary": False}),
        (0, {"blood_count_necessary": 1}),
        (1, {"employer_supplied": 0}),
        (1, {"employer_supplied": True}),
        (2, {"employee_negligence": True}),
        (2, {"immediate_notice": False}),
        (2, {"item": "female_hosiery"}),
        (3, {"receipted": False}),
        (4, {"within_standard": False}),
        (4, {"transport_unavailable": False}),
        (4, {"proof": "unverified"}),
        (4, {"agreed_standard": " "}),
        (4, {"out_of_pocket": "10/3"}),
    ],
)
def test_health_expense_requires_the_clause_evidence(
    item: int,
    change: dict[str, object],
) -> None:
    """Only reviewable covered costs may enter the ledger."""
    with pytest.raises(ValidationError):
        _health_period(_HEALTH_ITEMS[item] | change)


def test_health_expense_refuses_unbound_or_reduced_claims() -> None:
    """No scope substitution, prior reimbursement, truncation or future claims."""
    period = _health_period(_HEALTH_ITEMS[0])
    path = _health_path()
    with pytest.raises(ValueError, match="assignment"):
        build_reimbursement_ledger(period)
    with pytest.raises(ValueError, match="MA000027"):
        build_reimbursement_ledger(
            period.model_copy(update={"cap": Decimal(1)}),
            timeline=path,
        )
    with pytest.raises(ValueError, match="MA000027"):
        build_reimbursement_ledger(
            period.model_copy(update={"currency": "USD"}),
            timeline=path,
        )
    for change, error in (
        ({"state_id": "first"}, "MA000027"),
        ({"incurred_at": "2026-12-01T21:59:59+10:00"}, "verified source"),
        ({"incurred_at": "2026-12-02T10:00:00+10:00"}, "assignment coverage"),
    ):
        with pytest.raises(ValueError, match=error):
            build_reimbursement_ledger(
                _health_period(_HEALTH_ITEMS[0] | change),
                timeline=path,
            )
    with pytest.raises(ValueError, match="expense"):
        build_reimbursement_ledger(
            _health_period(
                _HEALTH_ITEMS[0],
                _HEALTH_ITEMS[1] | {"expense_id": " line-0 "},
            ),
            timeline=path,
        )
    claim = period.claims[0]
    future = claim.model_copy(update={"charged_on": date(2026, 12, 11)})
    with pytest.raises(ValueError, match="MA000027"):
        build_reimbursement_ledger(
            period.model_copy(
                update={"ends_on": date(2026, 12, 12), "claims": (future,)},
            ),
            timeline=path,
        )
    limit = ReimbursementSubcap(
        subcap_id="fictional",
        cap=Decimal(1),
        prior_use=Decimal(0),
        claim_ids=(claim.claim_id,),
        applicability_evidence="Unrelated program",
    )
    with pytest.raises(ValueError, match="uncapped"):
        build_reimbursement_ledger(
            period.model_copy(update={"subcaps": (limit,)}),
            timeline=path,
        )
    incompatible = claim.model_copy(
        update={
            "sa_salaried_2021": sa_expense(directed_expense("travel"), date(2026, 6, 2))
            .claims[0]
            .sa_salaried_2021,
        },
    )
    with pytest.raises(ValueError, match="MA000027"):
        build_reimbursement_ledger(
            period.model_copy(update={"claims": (incompatible,)}),
            timeline=path,
        )
