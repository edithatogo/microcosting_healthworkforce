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

from microcosting_healthworkforce.capped_overtime import PayrollBasisReview
from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    EmploymentBasis,
    PayrollSalaryDivisor,
)
from microcosting_healthworkforce.conditions_cli import SaScientistRun, main
from microcosting_healthworkforce.roster_costing import HolidayCalendar, PartDayHoliday
from microcosting_healthworkforce.sa_scientist_overtime import (
    SaScientistDay,
    cost_sa_scientist_overtime,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.started_units import ExposureInterval
from tests.checks import assert_that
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
