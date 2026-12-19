# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Synthetic SA scientist days. No employee, appointment or payroll decision."""

from datetime import date, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
from zoneinfo import ZoneInfo
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.assignment_costing import AssignmentTimeline
from microcosting_healthworkforce.assignment_requests import (
    AssignmentActivitiesRequest,
    AssignmentSnapshotRequest,
    cost_assignment_with_reimbursements,
)
from microcosting_healthworkforce.capped_overtime import PayrollBasisReview
from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    EmploymentBasis,
    PayrollSalaryDivisor,
)
from microcosting_healthworkforce.conditions_cli import (
    SaScientistDayOffRun,
    SaScientistDutyRun,
    SaScientistRecallRun,
    SaScientistRun,
    main,
)
from microcosting_healthworkforce.reimbursement import (
    ReimbursementPeriod,
    build_reimbursement_ledger,
)
from microcosting_healthworkforce.roster_costing import HolidayCalendar, PartDayHoliday
from microcosting_healthworkforce.sa_scientist_allowances import (
    SaScientistDayOff,
    ScientistMeal,
    cost_sa_scientist_day_off,
)
from microcosting_healthworkforce.sa_scientist_duty import (
    SaScientistDuty,
    cost_sa_scientist_duty,
)
from microcosting_healthworkforce.sa_scientist_overtime import (
    SaScientistDay,
    cost_sa_scientist_overtime,
)
from microcosting_healthworkforce.sa_scientist_recall import (
    SaScientistRecall,
    cost_sa_scientist_recall,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.started_units import ExposureInterval
from tests.checks import assert_that
from tests.test_assignment_costing import CHANGE, activity, timeline
from tests.test_conditions import condition
from tests.test_source_registry import source
from tests.test_started_units import window

_AWARD = "sa-medical-scientists-nov-2025"
_SHA = "faa30cedf6dd3f95dee4ae2dba54b02c51c7aa88d47242a44448f163b32c7624"
_ZONE = ZoneInfo("Australia/Adelaide")
_MON = date(2026, 6, 1)
_SAT = date(2026, 6, 6)
_SUN = date(2026, 6, 7)


def _release(*, junior: bool = False) -> ConditionRelease:
    grade = "MS1 increment 2" if junior else "MS2 increment 1"
    held = source(
        jurisdiction="SA",
        classifications=(grade,),
        source_id=_AWARD,
        sha256=_SHA,
    )
    holidays = source(jurisdiction="SA", classifications=(grade,))
    # Fictional salaries and divisor give 36 or 50 per hour, maximum MS1 at 40.
    salary = condition("salary", "salary", "69940.8" if junior else "97140", "AUD/year")
    return ConditionRelease(
        release_id="fictional",
        jurisdiction="SA",
        classification=grade,
        employer="Synthetic employer",
        sources=SourceRegistry(records=(held, holidays)),
        as_known_at=date(2026, 12, 15),
        employment_basis=EmploymentBasis(kind="full_time", fte=Fraction(1)),
        conditions=(
            salary.model_copy(update={"source_id": _AWARD, "source_sha256": _SHA}),
            condition("hours", "paid_hours", "1942.8", "hours/year"),
            condition("extra", "fixed_annual", "1942.8", "AUD/year"),
        ),
    )


def _day(day: date, *bouts: tuple[int, int], **changes: object) -> SaScientistDay:
    start = datetime.combine(day, datetime.min.time(), _ZONE)
    holiday = HolidayCalendar(
        calendar_id="synthetic",
        jurisdiction="SA",
        locality="Test",
        timezone=_ZONE.key,
        effective_from=day,
        effective_to=day + timedelta(days=1),
        holidays=(),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic calendar",
        complete=True,
    )
    spans = tuple(
        ExposureInterval(
            interval_id=str(i),
            starts_at=start + timedelta(minutes=m),
            ends_at=start + timedelta(minutes=m + n),
        )
        for i, (m, n) in enumerate(bouts)
    )
    review = window(
        quote_id="salary",
        valued_on=day,
        starts_at=start,
        ends_at=start + timedelta(days=1),
        intervals=spans,
        input_kind="analyst_assumption",
    )
    values: dict[str, object] = {
        "window": review,
        "calendar": holiday,
        "scope": "authorised_full_time_no_recall_or_rest_override",
        "settlement": "daily_cash",
    }
    values.update(changes)
    return SaScientistDay.model_validate(values)


def test_split_bouts_round_once_and_keep_actual_base(tmp_path: Path) -> None:
    """Unordered pieces share one clock and one adjustment to counted salary."""
    day = _day(_MON, (900, 128), (600, 120), rounding_multiplier=Decimal(2))
    release = _release()
    rates = tmp_path / "rates.json"
    path = tmp_path / "day.json"
    out = tmp_path / "cost.json"
    rates.write_text(release.model_dump_json())
    path.write_text(day.model_dump_json())
    args = [
        "--release",
        str(rates),
        "--sa-scientist-overtime",
        str(path),
        "--output",
        str(out),
    ]
    assert_that(main(args) == 0)
    run = TypeAdapter(SaScientistRun).validate_json(out.read_bytes())
    assert_that(run.request_sha256 == sha256(path.read_bytes()).hexdigest())
    assert_that(run.release_sha256 == release_sha256(release))
    with localcontext() as ctx:
        ctx.prec = 2
        result = cost_sa_scientist_overtime(release, day)
    assert_that(result == run.result)
    assert_that(
        result.base_components
        == {"salary": Fraction(620, 3), "extra": Fraction(62, 15)},
    )
    assert_that(result.cash == Fraction(280))
    assert_that(result.salary_adjustment == Fraction(220, 3))
    assert_that(result.worked_hours == Fraction(62, 15))
    assert_that(result.total == Fraction(4262, 15))
    assert_that([r.payable_hours for r in result.tiers] == [3, Fraction(5, 4)])
    with pytest.raises(FileExistsError):
        main(args)


def test_minimum_before_rounding_and_midpoint() -> None:
    """Two brief bouts reach half an hour together. A smaller total cannot round up."""
    release = _release(junior=True)
    for n, expected in ((14, 0), (15, 27)):
        result = cost_sa_scientist_overtime(release, _day(_MON, (600, 15), (800, n)))
        assert_that(result.cash == Fraction(expected))
        assert_that(result.total == result.cash + Fraction(15 + n, 60))
    day = _day(_MON, (600, 37))
    (span,) = day.window.intervals
    late = span.model_copy(update={"ends_at": span.ends_at + timedelta(seconds=30)})
    with pytest.raises(ValueError, match="midpoint"):
        cost_sa_scientist_overtime(
            release,
            day.model_copy(
                update={"window": day.window.model_copy(update={"intervals": (late,)})},
            ),
        )


def test_saturday_noon_and_timed_holiday_override() -> None:
    """One hour before noon, half an hour double and half a holiday hour."""
    day = _day(_SAT, (660, 120))
    start = datetime(2026, 6, 6, 12, 30, tzinfo=_ZONE)
    part = PartDayHoliday(starts_at=start, ends_at=start + timedelta(minutes=60))
    calendar = day.calendar.model_copy(update={"part_day_holidays": (part,)})
    result = cost_sa_scientist_overtime(
        _release(),
        day.model_copy(update={"calendar": calendar}),
    )
    assert_that(result.cash == Fraction(150))
    assert_that(result.total == Fraction(152))
    assert_that(result.time_off_hours == 0)


def test_sunday_and_time_off_keep_distinct_cash_and_credits() -> None:
    """Credit actual time even when the separately reviewed holiday cash rounds."""
    day = _day(_SUN, (600, 68))
    release = _release()
    assert_that(cost_sa_scientist_overtime(release, day).cash == Fraction(100))
    agreed = day.model_copy(update={"settlement": "time_off_holiday_rounded"})
    ordinary = cost_sa_scientist_overtime(release, agreed)
    assert_that(ordinary.time_off_hours == Fraction(17, 15) and ordinary.cash == 0)
    holiday = day.calendar.model_copy(update={"holidays": (_SUN,)})
    for method, expected in (
        ("daily_cash", 125),
        ("time_off_holiday_rounded", 75),
        ("time_off_holiday_actual", 68),
    ):
        case = day.model_copy(update={"calendar": holiday, "settlement": method})
        result = cost_sa_scientist_overtime(release, case)
        assert_that(result.cash == Fraction(expected))
        assert_that(
            result.time_off_hours
            == (0 if method == "daily_cash" else Fraction(17, 15)),
        )


def test_reject_unreviewed_or_impossible_allocation() -> None:
    """Round-down cannot consume more than the time present at the selected rate."""
    release = _release()
    for rate in (None, Decimal("2.5")):
        with pytest.raises(ValueError, match="rounding"):
            cost_sa_scientist_overtime(
                release,
                _day(_SAT, (660, 68), rounding_multiplier=rate),
            )
    with pytest.raises(ValueError, match="rounding"):
        cost_sa_scientist_overtime(
            release,
            _day(_SAT, (717, 34), rounding_multiplier=Decimal("1.5")),
        )
    with pytest.raises(ValueError, match="rounding"):
        cost_sa_scientist_overtime(
            release,
            _day(_MON, (600, 60), rounding_multiplier=Decimal("1.5")),
        )


def test_reject_unqualified_dates_coverage_and_appointments() -> None:
    """Enforce one complete Adelaide day, award edition and eligible grade."""
    release = _release()
    day = _day(_MON, (600, 90))
    with pytest.raises(ValueError, match="overlap"):
        cost_sa_scientist_overtime(release, _day(_MON, (600, 90), (650, 15)))
    with pytest.raises(ValueError, match="containment"):
        cost_sa_scientist_overtime(release, _day(_MON, (1430, 30)))
    for update in (
        {"known_on": date(2027, 1, 1)},
        {"starts_at": day.window.starts_at + timedelta(hours=1)},
        {"quote_id": "other"},
    ):
        with pytest.raises(ValueError, match=r"day|salary"):
            cost_sa_scientist_overtime(
                release,
                day.model_copy(update={"window": day.window.model_copy(update=update)}),
            )
    with pytest.raises(ValueError, match="full-time"):
        cost_sa_scientist_overtime(
            release.model_copy(update={"employment_basis": None}),
            day,
        )
    with pytest.raises(ValueError, match="hash"):
        cost_sa_scientist_overtime(
            release,
            day.model_copy(
                update={
                    "calendar": day.calendar.model_copy(
                        update={"source_sha256": "d" * 64},
                    ),
                },
            ),
        )


def test_declared_divisor_requires_the_exact_reviewed_release() -> None:
    """Apply the payroll divisor only to the two salary rates."""
    day = _day(_MON, (600, 60))
    release = _release()
    salary, *other = release.conditions
    salary = salary.model_copy(
        update={
            "payroll_salary_divisor": PayrollSalaryDivisor(
                numerator=1950,
                denominator=1,
            ),
        },
    )
    rates = release.model_copy(update={"conditions": (salary, *other)})
    with pytest.raises(ValueError, match="reviewed payroll"):
        cost_sa_scientist_overtime(rates, day)
    review = PayrollBasisReview(
        release_sha256=release_sha256(rates),
        evidence="Fictional salary basis",
    )
    reviewed = day.model_copy(update={"payroll_basis_review": review})
    result = cost_sa_scientist_overtime(rates, reviewed)
    assert_that(result.hourly_basis == Fraction(77712, 1950))
    assert_that(result.total == Fraction(77712 * 3, 3900) + 1)
    with pytest.raises(ValueError, match="does not match"):
        cost_sa_scientist_overtime(
            rates.model_copy(update={"release_id": "other"}),
            reviewed,
        )


def test_invalid_mixed_rate_cli_leaves_no_output(tmp_path: Path) -> None:
    """A mixed-rate remainder requires an explicit decision before output."""
    rates = tmp_path / "release.json"
    path = tmp_path / "case.json"
    out = tmp_path / "cost.json"
    rates.write_text(_release().model_dump_json())
    path.write_text(_day(_SAT, (660, 68)).model_dump_json())
    with pytest.raises(ValueError, match="rounding"):
        main(
            [
                "--release",
                str(rates),
                "--sa-scientist-overtime",
                str(path),
                "--output",
                str(out),
            ],
        )
    assert_that(not out.exists())


_LAST = datetime(2026, 6, 1, 17, tzinfo=_ZONE)
_NEXT = datetime(2026, 6, 2, 8, tzinfo=_ZONE)


def _case(*calls: tuple[int, int], **options: object) -> SaScientistRecall:
    """Return times in minutes after the end of Monday's ordinary shift."""
    day = _day(_MON, (600, 30))
    intervals = tuple(
        ExposureInterval(
            interval_id=f"r{i}",
            starts_at=_LAST + timedelta(minutes=offset),
            ends_at=_LAST + timedelta(minutes=offset + duration),
        )
        for i, (offset, duration) in enumerate(calls)
    )
    gap = day.window.model_copy(
        update={"starts_at": _LAST, "ends_at": _NEXT, "intervals": intervals},
    )
    paid = tuple(
        ExposureInterval(
            interval_id=f"p{i}",
            starts_at=_NEXT + timedelta(minutes=a),
            ends_at=_NEXT + timedelta(minutes=b),
        )
        for i, (a, b) in enumerate(((0, 240), (270, 480)))
    )
    shift = day.window.model_copy(
        update={
            "window_id": "roster",
            "starts_at": _NEXT,
            "ends_at": paid[-1].ends_at,
            "valued_on": _NEXT.date(),
            "intervals": paid,
        },
    )
    calendar = day.calendar.model_copy(
        update={"effective_to": _NEXT.date() + timedelta(days=1)},
    )
    fields: dict[str, object] = {
        "gap": gap,
        "following": shift,
        "calendar": calendar,
        "scope": "authorised_full_time_workplace_recalls_only",
        "minimum": "elapsed_from_start_daily_tail_at_last_rate",
        "method": "previous_commencement_half_open_v1",
        "action": "normal",
    }
    fields.update(options)
    return SaScientistRecall.model_validate(fields)


def test_rolling_chain_and_anchor_keep_actual_work_and_one_base(tmp_path: Path) -> None:
    """Three ten-minute calls can yield one or two guarantees."""
    args = ((500, 10), (260, 10), (380, 10))
    case = _case(*args)
    release = _release()
    result = cost_sa_scientist_recall(release, case)
    assert_that(result.worked_hours == Fraction(1, 2))
    assert_that(result.cash == Fraction(180))
    assert_that(result.salary_adjustment == Fraction(155))
    assert_that(result.payment_hours == Fraction(3))
    assert_that(
        result.rest.ignored_for_rest and result.rest.longest_gap_hours < Fraction(8),
    )
    assert_that(result.roster_cost == Fraction(765, 2))
    assert_that(result.total == Fraction(563))
    anchored = cost_sa_scientist_recall(
        release,
        _case(*args, method="first_commencement_half_open_v1"),
    )
    assert_that(anchored.payment_hours == Fraction(6))
    assert_that(anchored.total - result.total == Fraction(180))
    assert_that(anchored.rest == result.rest)
    rates, request, output = (tmp_path / k for k in ("release", "case", "cost"))
    rates.write_text(release.model_dump_json())
    request.write_text(case.model_dump_json())
    assert_that(
        main(
            [
                "--release",
                str(rates),
                "--sa-scientist-recall",
                str(request),
                "--output",
                str(output),
            ],
        )
        == 0,
    )
    run = TypeAdapter(SaScientistRecallRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(request.read_bytes()).hexdigest())
    assert_that(run.result == result)


def test_previous_start_equality_and_partial_tail() -> None:
    """At the exact boundary a new guarantee starts. A repeat earns only its excess."""
    release = _release()
    boundary = cost_sa_scientist_recall(release, _case((60, 30), (240, 30)))
    assert_that(
        boundary.payment_hours == Fraction(6) and boundary.cash == Fraction(360),
    )
    tail = cost_sa_scientist_recall(release, _case((60, 30), (230, 18)))
    assert_that(tail.worked_hours == Fraction(4, 5))
    assert_that(tail.payment_hours == Fraction(13, 4))
    assert_that(tail.cash == Fraction(195))


def test_rest_threshold_counts_excluded_work_and_never_the_minimum() -> None:
    """Two recalls fill three actual hours. Morning release protects only paid time."""
    release = _release()
    below = cost_sa_scientist_recall(release, _case((340, 90), (450, 89)))
    assert_that(below.rest.ignored_for_rest)
    result = cost_sa_scientist_recall(
        release,
        _case((340, 90), (450, 90), action="released"),
    )
    assert_that(
        result.worked_hours == Fraction(3) and result.payment_hours == Fraction(13, 4),
    )
    assert_that(result.rest.longest_gap_hours == Fraction(6))
    assert_that(result.rest.protected_hours == Fraction(2))
    assert_that(result.rest.ordinary_hours == Fraction(11, 2))
    assert_that(result.roster_cost == Fraction(765, 2))
    assert_that(result.cash == Fraction(195))
    with pytest.raises(ValueError, match="rest"):
        cost_sa_scientist_recall(release, _case((340, 90), (450, 90)))


def test_earlier_eight_hour_gap_is_sufficient() -> None:
    """A late finish alone cannot establish a missed consecutive rest period."""
    result = cost_sa_scientist_recall(_release(), _case((480, 200)))
    assert_that(result.rest.longest_gap_hours == Fraction(8))
    assert_that(result.rest.protected_hours == 0)
    assert_that(result.cash == Fraction(200))


def test_directed_return_counts_protection_after_release_and_skips_breaks() -> None:
    """One directed hour replaces one straight-time salary, with 6.5 hours protected."""
    case = _case(
        (300, 240),
        action="directed",
        directed_until=_NEXT + timedelta(hours=1),
        directed_basis="ordinary_salary",
    )
    result = cost_sa_scientist_recall(_release(), case)
    assert_that(result.rest.directed_hours == 1)
    assert_that(result.rest.protected_hours == Fraction(13, 2))
    assert_that(result.rest.ordinary_hours == 0)
    assert_that(result.roster_cost == Fraction(865, 2))
    assert_that(result.cash == Fraction(240))
    assert_that(result.total == Fraction(1353, 2))


def test_only_actual_hours_advance_the_daily_tier() -> None:
    """The fourth hour of actual work pays double."""
    result = cost_sa_scientist_recall(_release(), _case((30, 240)))
    assert_that(result.cash == Fraction(260))
    assert_that(result.total == Fraction(1293, 2))


def test_incomplete_or_conflicting_evidence_fails_before_output() -> None:
    """Reject continuous duty, crossing a shift and an unsupported direction."""
    release = _release()
    for case in (
        _case((0, 20)),
        _case((800, 10)),
        _case((360, 45), (370, 35)),
        _case((60, 20), action="directed"),
        _case(
            (360, 180),
            action="directed",
            directed_until=_NEXT + timedelta(minutes=250),
            directed_basis="ordinary_salary",
        ),
    ):
        with pytest.raises(ValueError, match=r"continuous|overlap|rest|directed"):
            cost_sa_scientist_recall(release, case)
    case = _case((60, 20))
    other = case.following.model_copy(update={"resource_id": "other"})
    with pytest.raises(ValueError, match="roster"):
        cost_sa_scientist_recall(release, case.model_copy(update={"following": other}))


def test_minimum_reprices_at_midnight_with_dated_salary_and_holiday() -> None:
    """One actual hour before midnight, two guaranteed holiday hours after it."""
    release = _release()
    salary, *other = release.conditions
    first = salary.model_copy(update={"effective_to": _NEXT.date()})
    second = salary.model_copy(
        update={
            "effective_from": _NEXT.date(),
            "condition_id": "next-salary",
            "value": Decimal(116568),
        },
    )
    release = release.model_copy(update={"conditions": (first, second, *other)})
    case = _case((360, 60))
    with pytest.raises(ValueError, match="salary"):
        cost_sa_scientist_recall(release, case)
    midnight = _NEXT.replace(hour=0)
    part = PartDayHoliday(starts_at=midnight, ends_at=midnight + timedelta(hours=2))
    case = case.model_copy(
        update={
            "calendar": case.calendar.model_copy(update={"part_day_holidays": (part,)}),
            "following": case.following.model_copy(update={"quote_id": "next-salary"}),
        },
    )
    result = cost_sa_scientist_recall(release, case)
    before, after = result.days
    assert_that(before.worked_hours == 1 and before.cash == Fraction(60))
    assert_that(after.worked_hours == 0 and after.cash == Fraction(200))
    assert_that(result.roster_cost == Fraction(915, 2))
    assert_that(result.total == Fraction(1437, 2))


def _part_release(*, junior: bool = False) -> ConditionRelease:
    """Use full-time reference rates, with actual duty supplied separately."""
    return _release(junior=junior).model_copy(
        update={
            "employment_basis": EmploymentBasis(kind="part_time", fte=Fraction(3, 5)),
        },
    )


def _part_day(minutes: int, **terms: object) -> SaScientistDay:
    """Supply a reversed split day with a break and four contract hours."""
    policy = {
        "contract_minutes": 240,
        "overtime_from": "after_7h30_if_over_8h",
        "agreement_evidence": "Synthetic agreement for this day",
    }
    return _day(
        _MON,
        (750, minutes - 240),
        (480, 240),
        scope="authorised_part_time_full_rate_no_recall_or_rest_override",
        part_time=policy | terms,
    )


def test_part_time_ordinary_extension_and_strict_trigger() -> None:
    """Seven and a half hours and exactly eight both retain ordinary pay."""
    for minutes in (405, 450, 465, 480):
        result = cost_sa_scientist_overtime(
            _part_release(),
            _part_day(minutes, agreement_evidence=None),
        )
        split = result.part_time
        if split is None:
            pytest.fail("Expected part-time hours")
        assert_that(split.contract_hours == Fraction(4))
        assert_that(split.extension_hours == Fraction(min(450, minutes) - 240, 60))
        assert_that(
            split.ordinary_above_extension_hours == Fraction(max(0, minutes - 450), 60),
        )
        assert_that(split.overtime_hours == 0 and not result.tiers)
        assert_that(result.total == Fraction(minutes, 60) * 51)
        assert_that(result.cash == result.salary_adjustment == 0)


def test_part_time_policy_changes_only_the_overtime_interval() -> None:
    """Do not cap ordinary MS2 hours, charge the break or scale salary by FTE twice."""
    release = _part_release()
    early = cost_sa_scientist_overtime(release, _part_day(510))
    late = cost_sa_scientist_overtime(release, _part_day(510, overtime_from="after_8h"))
    if early.part_time is None or late.part_time is None:
        pytest.fail("Expected both part-time splits")
    assert_that(early.part_time.overtime_hours == 1)
    assert_that(late.part_time.overtime_hours == Fraction(1, 2))
    assert_that(
        early.base_components
        == late.base_components
        == {"salary": Fraction(425), "extra": Fraction(17, 2)},
    )
    assert_that(early.cash == Fraction(60) and early.total == Fraction(887, 2))
    assert_that(late.cash == Fraction(30) and late.total == Fraction(877, 2))


def test_part_time_short_cash_requires_a_pay_decision() -> None:
    """An excess under 30 minutes cannot silently erase a base salary amount."""
    release = _part_release()
    with pytest.raises(ValueError, match="minimum"):
        cost_sa_scientist_overtime(release, _part_day(481, overtime_from="after_8h"))
    for policy, paid in (("retain_salary", 481), ("no_cash", 480)):
        result = cost_sa_scientist_overtime(
            release,
            _part_day(481, overtime_from="after_8h", short_cash=policy),
        )
        assert_that(result.cash == 0)
        assert_that(result.total == Fraction(50 * paid + 481, 60))
    with pytest.raises(ValueError, match="minimum"):
        cost_sa_scientist_overtime(release, _part_day(510, short_cash="retain_salary"))


def test_part_time_mixed_calendar_and_time_off() -> None:
    """Only the final hour earns leave, half falling inside the declared holiday."""
    day = _part_day(510)
    start = datetime(2026, 6, 1, 16, 30, tzinfo=_ZONE)
    holiday = PartDayHoliday(starts_at=start, ends_at=start + timedelta(minutes=30))
    day = day.model_copy(
        update={
            "calendar": day.calendar.model_copy(
                update={"part_day_holidays": (holiday,)},
            ),
        },
    )
    release = _part_release(junior=True)
    cash = cost_sa_scientist_overtime(release, day)
    assert_that(cash.cash == Fraction(72))
    assert_that(cash.total == Fraction(701, 2))
    leave = cost_sa_scientist_overtime(
        release,
        day.model_copy(update={"settlement": "time_off_holiday_actual"}),
    )
    assert_that(leave.time_off_hours == 1 and leave.cash == Fraction(27))
    assert_that(leave.total == Fraction(611, 2))


def test_part_time_authority_contract_and_scope(tmp_path: Path) -> None:
    """No implicit consent, full-time fallback or invented contract hours."""
    release = _part_release()
    day = _part_day(510)
    for invalid in (
        _part_day(485, agreement_evidence=None),
        _part_day(405, contract_minutes=410),
        day.model_copy(update={"part_time": None}),
        day.model_copy(
            update={"scope": "authorised_full_time_no_recall_or_rest_override"},
        ),
        _day(_MON, (500, 60)),
    ):
        with pytest.raises(ValueError, match=r"agreement|contract|scope|full-time"):
            cost_sa_scientist_overtime(release, invalid)
    with pytest.raises(ValueError, match="part-time"):
        cost_sa_scientist_overtime(_release(), day)
    with pytest.raises(ValueError, match="full-time"):
        cost_sa_scientist_recall(release, _case((120, 60)))
    rates = tmp_path / "rates.json"
    request = tmp_path / "day.json"
    out = tmp_path / "cost.json"
    rates.write_text(release.model_dump_json())
    args = [
        "--release",
        str(rates),
        "--sa-scientist-overtime",
        str(request),
        "--output",
        str(out),
    ]
    request.write_text(_part_day(481, agreement_evidence=None).model_dump_json())
    with pytest.raises(ValueError, match="agreement"):
        main(args)
    assert_that(not out.exists())
    request.write_text(day.model_dump_json())
    assert_that(main(args) == 0)
    run = TypeAdapter(SaScientistRun).validate_json(out.read_bytes())
    assert_that(run.request_sha256 == sha256(request.read_bytes()).hexdigest())
    assert_that(run.result == cost_sa_scientist_overtime(release, day))


def test_part_time_three_hour_tier_counts_overtime_only() -> None:
    """Start the two cash tiers after the extension and round their combined tail."""
    release = _part_release()
    day = _part_day(698)
    with pytest.raises(ValueError, match="rounding"):
        cost_sa_scientist_overtime(release, day)
    result = cost_sa_scientist_overtime(
        release,
        day.model_copy(update={"rounding_multiplier": Decimal(2)}),
    )
    assert_that([r.worked_hours for r in result.tiers] == [3, Fraction(17, 15)])
    assert_that([r.payable_hours for r in result.tiers] == [3, Fraction(5, 4)])
    assert_that(result.cash == Fraction(280))
    assert_that(result.total == Fraction(375 + 280) + Fraction(698, 60))


def _duty(
    day: SaScientistDay,
    *ordinary: tuple[int, int],
    **options: object,
) -> SaScientistDuty:
    """Supply paid ordinary intervals relative to the first Adelaide midnight."""
    start = day.window.starts_at
    spans = tuple(
        ExposureInterval(
            interval_id=f"ordinary-{i}",
            starts_at=start + timedelta(minutes=a),
            ends_at=start + timedelta(minutes=a + n),
        )
        for i, (a, n) in enumerate(ordinary)
    )
    values: dict[str, object] = {
        "days": (day,),
        "ordinary": spans,
        "roster": "approved_shift",
        "gaps": "all_gaps_unpaid",
        "premium_method": "calendar_first",
        "review": "Synthetic complete shift with reviewed ordinary times and breaks",
    }
    values.update(options)
    return SaScientistDuty.model_validate(values)


def test_duty_combines_ordinary_and_overtime_once(tmp_path: Path) -> None:
    """Price the base day once, then add the separately capped overtime result."""
    duty = _duty(_day(_MON, (960, 60)), (750, 210), (480, 240), roster="standard")
    release = _release()
    result = cost_sa_scientist_duty(release, duty)
    assert_that(result.ordinary_hours == Fraction(15, 2))
    assert_that(result.worked_hours == Fraction(17, 2))
    assert_that(result.premium == 0 and result.total == Fraction(887, 2))
    rates = tmp_path / "release.json"
    payload = tmp_path / "duty.json"
    output = tmp_path / "cost.json"
    rates.write_text(release.model_dump_json())
    payload.write_text(duty.model_dump_json())
    args = [
        "--release",
        str(rates),
        "--sa-scientist-duty",
        str(payload),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    run = TypeAdapter(SaScientistDutyRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.read_bytes()).hexdigest())
    assert_that(run.release_sha256 == release_sha256(release) and run.result == result)


def test_weekend_break_clock_crosses_the_overtime_boundary() -> None:
    """Exactly five hours qualifies. One more minute needs a real unpaid gap."""
    release = _release()
    duty = _duty(_day(_SAT, (960, 90)), (480, 240), (750, 210))
    result = cost_sa_scientist_duty(release, duty)
    assert_that(result.longest_restricted_hours == Fraction(5))
    assert_that(result.premium == Fraction(375, 2))
    assert_that(result.total == Fraction(1383, 2))
    for delay in (0, 29):
        bad = _duty(_day(_SAT, (960 + delay, 91)), (480, 240), (750, 210))
        with pytest.raises(ValueError, match="break"):
            cost_sa_scientist_duty(release, bad)
    valid = _duty(_day(_SAT, (990, 91)), (480, 240), (750, 210))
    assert_that(
        cost_sa_scientist_duty(release, valid).longest_restricted_hours == Fraction(4),
    )


def test_duty_partial_holiday_and_weekend_credit() -> None:
    """Apply holiday precedence and credit leave only on ordinary holiday time."""
    day = _day(_SAT, (960, 60))
    start = datetime(2026, 6, 6, 15, tzinfo=_ZONE)
    part = PartDayHoliday(starts_at=start, ends_at=start + timedelta(minutes=90))
    cal = day.calendar.model_copy(update={"part_day_holidays": (part,)})
    duty = _duty(day.model_copy(update={"calendar": cal}), (480, 240), (750, 210))
    cash = cost_sa_scientist_duty(_release(), duty)
    leave = cost_sa_scientist_duty(
        _release(),
        duty.model_copy(
            update={"holiday_leave_agreement": "Synthetic request and agreement"},
        ),
    )
    assert_that(cash.premium == Fraction(475, 2) and cash.time_off_hours == 0)
    assert_that(leave.time_off_hours == 1 and leave.total == cash.total - Fraction(50))
    assert_that(cash.days[0].cash == leave.days[0].cash == Fraction(90))


def test_duty_part_time_reuses_base_and_checks_partial_holiday_breaks() -> None:
    """Count the ordinary prefix once even when it ends inside an interval."""
    day = _part_day(510)
    start = datetime(2026, 6, 1, 15, tzinfo=_ZONE)
    part = PartDayHoliday(starts_at=start, ends_at=start + timedelta(hours=2))
    calendar = day.calendar.model_copy(update={"part_day_holidays": (part,)})
    duty = _duty(day.model_copy(update={"calendar": calendar}))
    result = cost_sa_scientist_duty(_part_release(), duty)
    assert_that(result.ordinary_hours == Fraction(15, 2))
    assert_that(result.premium == Fraction(75))
    assert_that(result.total == Fraction(1117, 2))
    assert_that(result.longest_restricted_hours == Fraction(9, 2))
    late = _part_day(541).model_copy(update={"calendar": calendar})
    with pytest.raises(ValueError, match="break"):
        cost_sa_scientist_duty(_part_release(), _duty(late))


def test_duty_shift_overlap_and_night_boundaries() -> None:
    """Check the afternoon cutoff and permanent night alternatives."""
    first = _day(_SAT, (900, 60))
    afternoon = _duty(first, (960, 240), (1230, 210))
    stacked = afternoon.model_copy(update={"premium_method": "calendar_plus_shift"})
    release = _release()
    assert_that(cost_sa_scientist_duty(release, afternoon).premium == Fraction(375, 2))
    assert_that(cost_sa_scientist_duty(release, stacked).premium == Fraction(975, 4))
    second = _day(_SUN, (240, 60))
    cal = first.calendar.model_copy(
        update={"effective_to": second.calendar.effective_to},
    )
    first = first.model_copy(update={"calendar": cal})
    second = second.model_copy(
        update={
            "calendar": cal,
            "window": second.window.model_copy(update={"window_id": "next"}),
        },
    )
    night = _duty(
        first,
        (1200, 240),
        (1470, 210),
        days=(first, second),
        premium_method="calendar_plus_shift",
    )
    regular = cost_sa_scientist_duty(release, night)
    assert_that(regular.premium == Fraction(975, 4))
    for basis, expected in (
        ("night_only", 300),
        ("employee_request", Fraction(975, 4)),
    ):
        result = cost_sa_scientist_duty(
            release,
            night.model_copy(update={"permanent_night": basis}),
        )
        assert_that(result.premium == expected)
    with pytest.raises(ValueError, match="night"):
        cost_sa_scientist_duty(
            release,
            afternoon.model_copy(update={"permanent_night": "night_only"}),
        )


def test_duty_rejects_conflicting_evidence_and_false_breaks() -> None:
    """Keep standard meals, observed duty, calendars and agreements consistent."""
    release = _release()
    for duty, reason in (
        (_duty(_day(_MON, (950, 60)), (480, 240), (750, 210)), "overlap"),
        (_duty(_day(_MON, (960, 60)), (480, 450), roster="standard"), "meal"),
        (
            _duty(
                _day(_MON, (960, 60)),
                (480, 240),
                (750, 210),
                holiday_leave_agreement="Synthetic",
            ),
            "holiday",
        ),
        (_duty(_day(_SAT, (480, 180), (660, 121)), roster="overtime_only"), "break"),
        (_duty(_day(_MON, (960, 60)), (480, 240)), "ordinary"),
    ):
        with pytest.raises(ValueError, match=reason):
            cost_sa_scientist_duty(release, duty)
    with pytest.raises(ValueError, match="part-time"):
        cost_sa_scientist_duty(_part_release(), _duty(_part_day(510), (180, 45)))


def test_duty_overnight_reprices_and_preserves_break_clock() -> None:
    """A new price date changes both rates, never the consecutive work history."""
    release = _release()
    salary, *other = release.conditions
    change = _MON + timedelta(days=1)
    initial = salary.model_copy(update={"effective_to": change})
    following = salary.model_copy(
        update={
            "effective_from": change,
            "condition_id": "next",
            "value": Decimal(116568),
        },
    )
    release = release.model_copy(update={"conditions": (initial, following, *other)})
    first = _day(_MON, (1140, 60))
    second = _day(change, (240, 60))
    cal = first.calendar.model_copy(
        update={"effective_to": second.calendar.effective_to, "holidays": (change,)},
    )
    first = first.model_copy(update={"calendar": cal})
    second = second.model_copy(
        update={
            "calendar": cal,
            "window": second.window.model_copy(
                update={"quote_id": "next", "window_id": "second"},
            ),
        },
    )
    duty = _duty(first, (1200, 240), (1470, 210), days=(first, second))
    result = cost_sa_scientist_duty(release, duty)
    assert_that([p.salary_rate for p in result.portions] == [50, 60])
    assert_that(result.premium == Fraction(345))
    assert_that(result.total == Fraction(1849, 2))
    unbroken = _duty(first, (1200, 450), days=(first, second))
    with pytest.raises(ValueError, match="break"):
        cost_sa_scientist_duty(release, unbroken)
    other_worker = second.window.model_copy(update={"resource_id": "another"})
    bad = second.model_copy(update={"window": other_worker})
    with pytest.raises(ValueError, match="worker"):
        cost_sa_scientist_duty(release, duty.model_copy(update={"days": (first, bad)}))


def _meal(start: int, **options: object) -> ScientistMeal:
    """Review a fictional half-hour meal caused by directed additional work."""
    day = options.pop("day", _MON)
    if not isinstance(day, date):
        pytest.fail("Expected a local meal date")
    at = datetime.combine(day, datetime.min.time(), _ZONE) + timedelta(minutes=start)
    values: dict[str, object] = {
        "starts_at": at,
        "ends_at": at + timedelta(minutes=30),
        "interval_id": f"meal-{start}",
        "kind": "evening",
        "trigger": "directed_late",
        "employer_charge_cents": None,
        "necessary_away_evidence": "Fictional meal away due to extra duty",
    }
    return ScientistMeal.model_validate(values | options)


def test_two_directed_meals_are_additive_and_capped() -> None:
    """The two-hour threshold includes equality at either end of the roster."""
    duty = _duty(
        _day(_MON, (360, 90), (990, 90)),
        (480, 240),
        (750, 210),
        roster="standard",
    )
    early = _meal(450, kind="other", trigger="directed_early")
    late = _meal(960, employer_charge_cents=845)
    base = cost_sa_scientist_duty(_release(), duty)
    result = cost_sa_scientist_duty(
        _release(),
        duty.model_copy(update={"meals": (late, early)}),
    )
    assert_that(result.days == base.days)
    assert_that(
        [c.amount for c in result.meals] == [Fraction(133, 10), Fraction(169, 20)],
    )
    assert_that(result.total == base.total + Fraction(87, 4))
    for charge, amount in ((None, 19), (0, 0), (1999, 19)):
        meal = late.model_copy(update={"employer_charge_cents": charge})
        priced = cost_sa_scientist_duty(
            _release(),
            duty.model_copy(update={"meals": (meal,)}),
        )
        assert_that(priced.total == base.total + amount)


def test_meal_boundary_and_duplicate_evidence() -> None:
    """Reject 119 minutes and attempts to count a single occasion twice."""
    meal = _meal(960)
    for start, end, claim in (
        (361, 1080, _meal(420, trigger="directed_early")),
        (360, 1079, meal),
    ):
        day = _day(_MON, (start, 450 - start), (990, end - 990))
        duty = _duty(day, (480, 240), (750, 210), meals=(claim,))
        with pytest.raises(ValueError, match="two hours"):
            cost_sa_scientist_duty(_release(), duty)
    day = _day(_MON, (990, 90))
    for duplicate in (meal, meal.model_copy(update={"interval_id": "renamed"})):
        with pytest.raises(ValueError, match=r"duplicate|overlap"):
            cost_sa_scientist_duty(
                _release(),
                _duty(day, (480, 240), (750, 210), meals=(meal, duplicate)),
            )


def test_exceptional_meal_requires_work_on_both_sides_of_unpaid_gap() -> None:
    """Do not infer entitlement from a weekend date or an overtime payment."""
    meal = _meal(
        720,
        day=_SAT,
        kind="other",
        trigger="directed_exceptional",
        normal_special_duty=False,
    )
    duty = _duty(
        _day(_SAT, (480, 240), (750, 180)),
        roster="overtime_only",
        meals=(meal,),
    )
    result = cost_sa_scientist_duty(_release(), duty)
    assert_that(result.meals[0].amount == Fraction(133, 10))
    for invalid in (
        meal.model_copy(update={"normal_special_duty": True}),
        meal.model_copy(update={"normal_special_duty": None}),
        _meal(710, day=_SAT, trigger="directed_exceptional", normal_special_duty=False),
        _meal(930, day=_SAT, trigger="directed_exceptional", normal_special_duty=False),
    ):
        with pytest.raises(ValueError, match=r"meal|special|gap"):
            cost_sa_scientist_duty(
                _release(),
                duty.model_copy(update={"meals": (invalid,)}),
            )


def _off(**changes: object) -> SaScientistDayOff:
    """Declare a complete synthetic holiday with no paid duty and known usual hours."""
    day = _day(_MON, (480, 30))
    window_off = day.window.model_copy(
        update={"intervals": (), "no_exposure_confirmed": True},
    )
    fields: dict[str, object] = {
        "window": window_off,
        "calendar": day.calendar.model_copy(update={"holidays": (_MON,)}),
        "employment": "full_time",
        "scope": "seven_day_active_duty_rostered_off",
        "usual_minutes": 450,
        "pay_basis": "salary_only",
        "review": "Fictional seven-day service and usual Monday schedule",
    }
    return SaScientistDayOff.model_validate(fields | changes)


def test_day_off_uses_usual_hours_and_uncapped_pay(tmp_path: Path) -> None:
    """Keep the additional day separate from a worked holiday and its premiums."""
    release = _release()
    request = _off()
    result = cost_sa_scientist_day_off(release, request)
    assert_that(result.cash == Fraction(375) and result.alternative_days == 0)
    shorter = cost_sa_scientist_day_off(
        _part_release(),
        _off(
            employment="part_time",
            usual_minutes=240,
            pay_basis="ordinary_components",
        ),
    )
    assert_that(shorter.cash == Fraction(204))
    rate = tmp_path / "release.json"
    payload = tmp_path / "off.json"
    out = tmp_path / "result.json"
    rate.write_text(release.model_dump_json())
    payload.write_text(request.model_dump_json())
    assert_that(
        main(
            [
                "--release",
                str(rate),
                "--sa-scientist-day-off",
                str(payload),
                "--output",
                str(out),
            ],
        )
        == 0,
    )
    run = TypeAdapter(SaScientistDayOffRun).validate_json(out.read_bytes())
    assert_that(run.request_sha256 == sha256(payload.read_bytes()).hexdigest())
    assert_that(run.release_sha256 == release_sha256(release) and run.result == result)


def test_day_off_alternatives_require_agreement_and_timing() -> None:
    """Check previous, next and reviewed later workdays without paying twice."""
    previous = _MON - timedelta(days=3)
    following = _MON + timedelta(days=2)
    alternate = {
        "previous_workday": previous,
        "next_workday": following,
        "agreement": "Fictional mutual agreement",
    }
    later = following + timedelta(days=1)
    for day in (previous, following, later):
        choice = alternate | {
            "on": day,
            "delay_review": "First practicable date" if day == later else None,
        }
        result = cost_sa_scientist_day_off(
            _release(),
            _off(pay_basis=None, alternative=choice),
        )
        assert_that(result.alternative_days == 1 and result.cash == 0)
    for day in (_MON, later, previous + timedelta(days=1)):
        with pytest.raises(ValueError, match=r"workday|timing"):
            cost_sa_scientist_day_off(
                _release(),
                _off(pay_basis=None, alternative=alternate | {"on": day}),
            )
    with pytest.raises(ValueError, match="alternative"):
        cost_sa_scientist_day_off(
            _release(),
            _off(alternative=alternate | {"on": following}),
        )


def test_day_off_needs_a_full_weekday_holiday_and_no_work() -> None:
    """Refuse conflicting activity, unsupported dates and unqualified roles."""
    day = _day(_MON, (480, 60))
    saturday = _day(_SAT, (480, 60))
    part = PartDayHoliday(
        starts_at=day.window.starts_at,
        ends_at=day.window.starts_at + timedelta(hours=1),
    )
    for case in (
        _off(
            window=saturday.window.model_copy(
                update={"intervals": (), "no_exposure_confirmed": True},
            ),
            calendar=saturday.calendar.model_copy(update={"holidays": (_SAT,)}),
        ),
        _off(calendar=day.calendar.model_copy(update={"part_day_holidays": (part,)})),
        _off(window=day.window),
        _off(calendar=day.calendar),
        _off(pay_basis=None),
    ):
        with pytest.raises(ValueError, match=r"holiday|off|alternative"):
            cost_sa_scientist_day_off(_release(), case)
    with pytest.raises(ValueError, match="part-time"):
        cost_sa_scientist_day_off(_release(), _off(employment="part_time"))


def test_meal_requires_actual_special_duty_around_gap() -> None:
    """A timed holiday covering only the meal cannot establish exceptional duty."""
    day = _day(_MON, (480, 240), (750, 120))
    start = day.window.starts_at
    meal = _meal(
        720,
        kind="other",
        trigger="directed_exceptional",
        normal_special_duty=False,
    )

    def price(a: int, b: int) -> Fraction:
        holiday = PartDayHoliday(
            starts_at=start + timedelta(minutes=a),
            ends_at=start + timedelta(minutes=b),
        )
        calendar = day.calendar.model_copy(update={"part_day_holidays": (holiday,)})
        duty = _duty(
            day.model_copy(update={"calendar": calendar}),
            roster="overtime_only",
            meals=(meal,),
        )
        return cost_sa_scientist_duty(_release(), duty).meals[0].amount

    assert_that(price(690, 780) == Fraction(133, 10))
    with pytest.raises(ValueError, match="partial holiday"):
        price(735, 780)
    for a, b in ((720, 750), (690, 750), (720, 780)):
        with pytest.raises(ValueError, match="gap"):
            price(a, b)


def test_meal_overnight_duty_needs_one_reviewed_local_date() -> None:
    """Carry a weekend duty across midnight but reject a split-date meal."""
    first = _day(_SAT, (1200, 225))
    second = _day(_SUN, (30, 120))
    cal = first.calendar.model_copy(
        update={"effective_to": second.calendar.effective_to},
    )
    first = first.model_copy(update={"calendar": cal})
    second = second.model_copy(
        update={
            "calendar": cal,
            "window": second.window.model_copy(update={"window_id": "next"}),
        },
    )
    meal = _meal(0, day=_SUN, trigger="directed_exceptional", normal_special_duty=False)
    duty = _duty(first, days=(first, second), roster="overtime_only", meals=(meal,))
    assert_that(
        cost_sa_scientist_duty(_release(), duty).meals[0].amount == Fraction(19),
    )
    split = _meal(
        1425,
        day=_SAT,
        trigger="directed_exceptional",
        normal_special_duty=False,
    )
    with pytest.raises(ValueError, match="single local date"):
        cost_sa_scientist_duty(_release(), duty.model_copy(update={"meals": (split,)}))


def _course_path() -> AssignmentTimeline:
    """Declare a fictional Adelaide appointment across the expense and training."""
    path = timeline()
    state = path.states[0].model_copy(
        update={
            "timezone": _ZONE.key,
            "release": _release(),
            "ends_at": path.states[-1].ends_at,
        },
    )
    return AssignmentTimeline.model_validate(
        {**dict(path), "states": (state,), "as_known_on": date(2026, 12, 15)},
    )


def _course(**updates: object) -> ReimbursementPeriod:
    """One required course with the qualification gained after the instruction."""
    facts: dict[str, object] = {
        "clause": "5.3.2.1",
        "required_from": CHANGE - timedelta(hours=3),
        "attained_at": CHANGE,
        "incurred_at": CHANGE - timedelta(hours=2),
        "state_id": "first",
        "expense_id": "line-1",
        "out_of_pocket": Decimal("95.25"),
        "training_review": "Fictional course completed during paid hours",
    }
    return ReimbursementPeriod.model_validate(
        {
            "currency": "AUD",
            "starts_on": _MON,
            "ends_on": _MON + timedelta(days=2),
            "cap": None,
            "prior_use": Decimal(0),
            "applicability_evidence": "Fictional required certificate",
            "claims": (
                {
                    "claim_id": "test",
                    "charged_on": _MON,
                    "eligible_amount": Decimal("95.25"),
                    "approval_evidence": "Approved fictional expense",
                    "sa_first_aid": facts | updates,
                },
            ),
        },
    )


@pytest.mark.parametrize("renewal", [False, True])
def test_first_aid_course_adds_actual_cost_once(*, renewal: bool) -> None:
    """Compare paid training as two hours of labour and one separate invoice."""
    period = (
        _course(
            clause="5.3.2.2",
            required_from=None,
            renewal_agreement="Officer agreed to renew",
        )
        if renewal
        else _course()
    )
    path = _course_path()
    for request in (
        AssignmentSnapshotRequest(mode="snapshot", when=CHANGE, hours=Decimal(2)),
        AssignmentActivitiesRequest(mode="activities", activities=(activity(),)),
    ):
        result = cost_assignment_with_reimbursements(
            path,
            request,
            period,
            reviewed_subject_id=path.subject_id,
        )
        assert_that(result.assignment.total == Fraction(102))
        assert_that(result.reimbursements.total == Fraction(381, 4))
        assert_that(result.total == Fraction(789, 4))


def test_first_aid_refuses_existing_or_unreviewed_certificate() -> None:
    """Exclude prior qualifications, missing consent and incompatible evidence."""
    for patch in (
        {"required_from": CHANGE + timedelta(seconds=1)},
        {"required_from": None},
        {"clause": "5.3.2.2", "required_from": None},
        {"renewal_agreement": "Fictional"},
        {"training_review": " "},
        {"out_of_pocket": Decimal(101)},
    ):
        with pytest.raises(ValueError, match=r"first aid|blank"):
            _course(**patch)
    ledger = build_reimbursement_ledger(
        _course(required_from=CHANGE),
        timeline=_course_path(),
    )
    assert_that(ledger.total == Fraction(381, 4))


def test_first_aid_checks_incurring_state_and_timing() -> None:
    """Refuse future, foreign, duplicate, capped or unbound course claims."""
    path = _course_path()
    period = _course()
    with pytest.raises(ValueError, match="timeline"):
        build_reimbursement_ledger(period)
    claim = period.claims[0]
    duplicate = claim.model_copy(update={"claim_id": "other"})
    for case in (
        _course(state_id="other"),
        _course(incurred_at=CHANGE + timedelta(hours=3)),
        _course(attained_at=CHANGE + timedelta(hours=3)),
        period.model_copy(update={"cap": Decimal(100)}),
        period.model_copy(update={"claims": (claim, duplicate)}),
    ):
        with pytest.raises(ValueError, match=r"expense|first aid|uncapped"):
            build_reimbursement_ledger(case, timeline=path)
    with pytest.raises(ValueError, match="first aid"):
        build_reimbursement_ledger(period, timeline=timeline())
