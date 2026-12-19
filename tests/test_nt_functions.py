# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Fictional Schedule 3 days with independently selected PH2 and PH3 points."""

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from microcosting_healthworkforce.nt_functions import (
    NTFunctionsRequest,
    NTHealthShiftsRequest,
    NTRosterRequest,
    NTSeparateRequest,
    price_nt_functions,
    price_nt_health_shifts,
    price_nt_roster,
    price_nt_separate,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    NTFunctionsRun,
    NTHealthShiftsRun,
    NTRosterRun,
    NTSeparateRun,
    main,
)
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote
from tests.test_unit_quotes_cli import ARGUMENT_ERROR, inputs

_ONE: dict[str, object] = {
    "day": "2026-08-13",
    "base_point": 2,
    "target_point": 1,
    "placement_evidence": "Fictional point decisions and interaction review",
    "ceo_assessment": "Fictional competence decision and direction",
    "mixed_duty_evidence": None,
    "ordinary": [
        {"duty": "usual", "minutes": 300},
        {"duty": "special", "minutes": 90},
        {"duty": "training", "minutes": 60},
    ],
    "overtime": None,
}
_OT: dict[str, object] = {
    "rule": "general_day",
    "public_holiday": False,
    "approval": "prior_direction",
    "continuous_cash_verified": True,
    "rate_evidence": "Fictional roster and applicable tier decision",
    "blocks": [{"duty": "usual", "minutes": 90}, {"duty": "special", "minutes": 60}],
}


def _payload(*days: dict[str, object], **updates: object) -> str:
    return json.dumps(
        {
            "mode": "nt_special_functions",
            "role": "orderly",
            "area": "theatre",
            "weekly_minutes": 2280,
            "full_time_verified": True,
            "no_agency_override": True,
            "health_and_union_coverage_verified": True,
            "commencement_eligibility_verified": True,
            "other_salary_inclusions_excluded": True,
            "quantity_kind": "analyst_assumption",
            "calendar": {
                "calendar_id": "NT",
                "complete": True,
                "boundaries": [
                    "2026-07-30T00:00:00+09:30",
                    "2026-08-13T00:00:00+09:30",
                    "2026-08-27T00:00:00+09:30",
                ],
            },
            "days": days,
            **updates,
        },
    )


def _request(*days: dict[str, object], **updates: object) -> NTFunctionsRequest:
    return NTFunctionsRequest.model_validate_json(_payload(*days, **updates))


def _release(*, target: bool = True) -> UnitQuoteRelease:
    path = (
        Path(__file__).resolve().parents[1]
        / "conductor/reviews/workforce-nt-public-role-sources.json"
    )
    catalogue = SourceRegistry.model_validate_json(path.read_bytes())
    record = next(
        s
        for s in catalogue.records
        if s.source_id == "nt-general-2025-2029-schedule-11"
    )
    assert_that(record.applicability == "unresolved")
    reviewed = record.model_copy(
        update={
            "employers": ("Synthetic",),
            "classifications": ("PH2", "PH3") if target else ("PH2",),
            "applicability": "verified",
            "verified_through": date(2027, 1, 1),
        },
    )
    known = date(2026, 12, 19)
    change = date(2026, 8, 13)
    return UnitQuoteRelease(
        release_id="fictional",
        currency="AUD",
        jurisdiction="NT",
        employer="Synthetic",
        classification="PH2",
        as_known_on=known,
        sources=SourceRegistry(records=(reviewed,)),
        quotes=tuple(
            quote(
                quote_id=f"{grade}-{amount}",
                component=grade,
                amount=Decimal(amount),
                unit="year",
                source_id=record.source_id,
                source_sha256=record.sha256,
                known_from=known,
                starts_on=left,
                ends_on=right,
            )
            for grade, before, after in (
                ("PH2.2", 63561, 65468),
                ("PH3.1", 65966, 67945),
            )
            for amount, left, right in (
                (before, date(2026, 2, 6), change),
                (after, change, date(2027, 1, 1)),
            )
        ),
    )


def test_special_functions_cli(tmp_path: Path) -> None:
    """Reprice at August and apply the overtime threshold once to the whole day."""
    first = dict(_ONE, day="2026-08-12")
    second = dict(_ONE, overtime=_OT)
    release = _release()
    args, out = inputs(tmp_path, _payload(first, second), release)
    assert_that(main(args) == 0)
    run = TypeAdapter(NTFunctionsRun).validate_json(out.read_bytes())
    result = price_nt_functions(release, _request(first, second))
    assert_that(run.result == result)
    rate = Fraction(6, 313 * 2280)
    old, new = result.rows
    assert_that(old.adjustment == (65966 - 63561) * 90 * rate)
    assert_that(new.ordinary_adjustment == 2477 * 90 * rate)
    assert_that(new.overtime_adjustment == 2477 * 105 * rate)
    assert_that(new.base_cost == 65468 * (450 + 240) * rate)
    assert_that(result.adjustment == old.adjustment + new.adjustment)
    assert_that(
        result.total == rate * (63561 * 360 + 65966 * 90 + 65468 * 495 + 67945 * 195),
    )


def test_mixed_day_and_training_exclusion() -> None:
    """Use the higher day once, or the PH2 baseline for training alone."""
    release = _release()
    mixed = dict(
        _ONE,
        ordinary=[
            {"duty": "higher_class", "minutes": 15},
            {"duty": "special", "minutes": 435},
        ],
        overtime=_OT,
        mixed_duty_evidence="Fictional separate competent assignment",
    )
    row = price_nt_functions(release, _request(mixed)).rows[0]
    assert_that(row.adjustment == Fraction(2477 * 690, 313 * 380))
    assert_that(row.total == Fraction(67945 * 690, 313 * 380))
    training = dict(
        _ONE,
        ordinary=[{"duty": "training", "minutes": 60}],
        target_point=None,
        ceo_assessment=None,
    )
    result = price_nt_functions(_release(target=False), _request(training))
    assert_that(result.adjustment == 0 and result.rows[0].target is None)
    assert_that(result.total == Fraction(65468, 313) * Fraction(6, 38))


@pytest.mark.parametrize(
    ("day", "rule", "holiday", "weighted", "divisor"),
    [
        ("2026-08-13", "general_day", False, 360, 2280),
        ("2026-08-13", "five_day", False, 315, 2280),
        ("2026-08-15", "five_day", False, 330, 2280),
        ("2026-08-16", "general_day", False, 420, 2205),
        ("2026-08-13", "general_day", True, 525, 2205),
        ("2026-08-13", "shift", False, 420, 2280),
        ("2026-08-13", "shift", True, 525, 2205),
        ("2026-08-13", "unrelieved", False, 315, 2280),
    ],
)
def test_continuous_overtime(
    day: str,
    rule: str,
    *,
    holiday: bool,
    weighted: int,
    divisor: int,
) -> None:
    """Keep the overtime formula distinct from the ordinary weekly divisor."""
    overtime = dict(
        _OT,
        rule=rule,
        unrelieved_exclusions_verified=True if rule == "unrelieved" else None,
        public_holiday=holiday,
        blocks=[{"duty": "special", "minutes": 210}],
    )
    result = price_nt_functions(
        _release(),
        _request(dict(_ONE, day=day, overtime=overtime), weekly_minutes=2205),
    )
    row = result.rows[0]
    assert_that(row.overtime_adjustment == Fraction(2477 * weighted * 6, 313 * divisor))
    assert_that(row.ordinary_adjustment == Fraction(2477 * 90 * 6, 313 * 2205))


def test_missing_placement_and_interactions() -> None:
    """Reject missing evidence and incompatible review windows."""
    for change in (
        {"target_point": None},
        {"target_point": 4},
        {"base_point": True},
        {"ceo_assessment": " "},
        {"mixed_duty_evidence": "unrelated"},
        {"day": "2026-02-05"},
        {"overtime": dict(_OT, continuous_cash_verified=False)},
        {"overtime": dict(_OT, rule="five_day", public_holiday=True)},
        {"overtime": dict(_OT, blocks=[{"duty": "special", "minutes": 1000}])},
    ):
        with pytest.raises(ValidationError):
            _request(_ONE | change)
    with pytest.raises(ValidationError):
        _request(_ONE, _ONE)
    with pytest.raises(ValidationError):
        _request(_ONE, other_salary_inclusions_excluded=1)
    with pytest.raises(ValueError, match="verified source"):
        price_nt_functions(_release(target=False), _request(_ONE))
    release = _release()
    for update in (
        {"amount": Decimal(65966)},
        {"unit": "hour"},
        {"starts_on": date(2026, 8, 12)},
    ):
        altered = release.quotes[-1].model_copy(update=update)
        with pytest.raises(ValueError, match="salary quote"):
            price_nt_functions(
                release.model_copy(update={"quotes": (*release.quotes[:2], altered)}),
                _request(_ONE),
            )


def test_unrelieved_limit_and_invalid_rosters() -> None:
    """The eight-hour limit includes preceding usual work in the same extension."""
    overtime = dict(
        _OT,
        rule="unrelieved",
        unrelieved_exclusions_verified=True,
        blocks=[{"duty": "usual", "minutes": 479}, {"duty": "special", "minutes": 2}],
    )
    row = price_nt_functions(_release(), _request(dict(_ONE, overtime=overtime))).rows[
        0
    ]
    assert_that(row.overtime_adjustment == Fraction(2477 * 7, 313 * 760))
    for invalid in (dict(_OT, rule="unrelieved"), dict(_OT, rule="five_day")):
        with pytest.raises(ValidationError):
            _request(dict(_ONE, day="2026-08-16", overtime=invalid))
    for week in (2250, 2160):
        with pytest.raises(ValidationError):
            _request(dict(_ONE, overtime=overtime), weekly_minutes=week)
    with pytest.raises(ValidationError):
        _request(dict(_ONE, ceo_assessment=None))
    release = _release()
    with pytest.raises(ValueError, match="PH2"):
        price_nt_functions(
            release.model_copy(update={"classification": "PH3"}),
            _request(_ONE),
        )


def test_rejected_day_does_not_write_a_partial_result(tmp_path: Path) -> None:
    """Do not retain a priced first day when the second point is missing."""
    args, out = inputs(
        tmp_path,
        _payload(dict(_ONE, day="2026-08-12"), dict(_ONE, target_point=3)),
        _release(),
    )
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert_that(exc.value.code == ARGUMENT_ERROR and not out.exists())


def _visit(start: str, end: str, duty: str = "separate") -> dict[str, str]:
    return {
        "attendance_id": start,
        "starts_at": f"2026-08-13T{start}:00+09:30",
        "ends_at": f"2026-08-13T{end}:00+09:30",
        "duty": duty,
    }


def _separate(*visits: dict[str, str], **changes: object) -> str:
    raw: dict[str, object] = json.loads(_payload())
    for key in ("role", "area", "days"):
        del raw[key]
    raw.update(
        mode="nt_separate_overtime",
        day="2026-08-13",
        base_point=2,
        placement_evidence="Fictional PH2 placement",
        separate_series_verified=True,
        eligibility_evidence="Fictional eligibility, continuity and exclusions review",
        continuous_comparator="actual_time",
        comparator_evidence="Fictional overtime decision",
        restrictive_evidence=None,
        attendances=visits,
        rate={
            "rule": "shift",
            "public_holiday": False,
            "approval": "prior_direction",
            "rate_evidence": "Fictional shift",
        },
    )
    return json.dumps(raw | changes)


def test_nt_repeat_attendance_limits(tmp_path: Path) -> None:
    """Do not double-count the same gap when putting three returns together."""
    req = _separate(
        _visit("08:00", "08:30"),
        _visit("09:00", "09:30"),
        _visit("10:00", "10:30"),
    )
    release = _release()
    args, out = inputs(tmp_path, req, release)
    assert_that(main(args) == 0)
    result = TypeAdapter(NTSeparateRun).validate_json(out.read_bytes()).result
    assert_that(
        result
        == price_nt_separate(release, NTSeparateRequest.model_validate_json(req)),
    )
    hourly = Fraction(65468 * 12, 313 * 38)
    assert_that(result.actual == hourly * Fraction(3, 2))
    assert_that(result.before_ceilings == 12 * hourly)
    assert_that(result.payable == hourly * Fraction(5, 2))
    assert_that(
        [c.ceiling for c in result.ceilings]
        == [hourly * Fraction(3, 2), hourly * Fraction(5, 2), hourly * Fraction(3, 2)],
    )
    assert_that(
        all(
            v.work.prices.rows[0].quote.component == "PH2.2" for v in result.attendances
        ),
    )


@pytest.mark.parametrize(
    ("duty", "floor"),
    [("separate", 4), ("restricted_workplace", 3), ("restricted_remote", 1)],
)
def test_nt_separate_minimum(duty: str, floor: int) -> None:
    """Use one reviewed comparator and preserve actual work over a guarantee."""
    evidence = None if duty == "separate" else "Fictional restriction review"
    req = NTSeparateRequest.model_validate_json(
        _separate(
            _visit("06:00", "06:30", duty),
            _visit("07:00", "07:30", duty),
            continuous_comparator="one_minimum",
            restrictive_evidence=evidence,
        ),
    )
    result = price_nt_separate(_release(), req)
    hourly = Fraction(65468 * 12, 313 * 38)
    assert_that(result.payable == hourly * max(Fraction(3, 2), Fraction(floor)))
    assert_that(result.before_ceilings == 2 * floor * hourly)
    long = NTSeparateRequest.model_validate_json(
        _separate(_visit("05:00", "10:00", duty), restrictive_evidence=evidence),
    )
    assert_that(price_nt_separate(_release(), long).payable == 5 * hourly)


def test_nt_restricted_and_rates() -> None:
    """Check both restriction minima, the holiday divisor and the five-day basis."""
    data = _separate(
        _visit("10:00", "10:30", "restricted_workplace"),
        _visit("20:00", "20:45", "restricted_remote"),
        restrictive_evidence="Fictional restriction decision",
    )
    item: dict[str, object] = json.loads(data)
    for rule, holiday, multiplier, week in [
        ("shift", True, Fraction(5, 2), 2205),
        ("five_day", False, Fraction(3, 2), 2280),
    ]:
        item.update(
            weekly_minutes=2205,
            rate={
                "rule": rule,
                "public_holiday": holiday,
                "approval": "subsequent_written",
                "rate_evidence": "Fictional schedule",
            },
        )
        request = NTSeparateRequest.model_validate_json(json.dumps(item))
        result = price_nt_separate(_release(), request)
        assert_that(
            result.payable == 4 * multiplier * Fraction(65468 * 360, 313 * week),
        )


def test_nt_separate_guards(tmp_path: Path) -> None:
    """Refuse tiers, unverified controls, mixed scope and non-separate intervals."""
    v = _visit("08:00", "08:30")
    r = _visit("09:00", "09:30", "restricted_remote")
    for seq in [
        (v, v),
        (v, dict(_visit("09:00", "09:30"), attendance_id=v["attendance_id"])),
        (v, dict(_visit("09:00", "09:30"), attendance_id="gap-0")),
        (v, _visit("08:30", "09:00")),
        (v, _visit("08:15", "09:00")),
        (v, r),
        (r,),
        (_visit("08:00", "08:00"),),
    ]:
        with pytest.raises(ValidationError):
            NTSeparateRequest.model_validate_json(_separate(*seq))
    for change in [
        {"continuous_comparator": None},
        {"restrictive_evidence": "unneeded"},
        {"separate_series_verified": False},
        {"day": "2026-08-14"},
        {"weekly_minutes": 2250},
        {"weekly_minutes": 2280.0},
        {
            "rate": {
                "rule": "general_day",
                "public_holiday": False,
                "approval": "prior_direction",
                "rate_evidence": "Fictional weekday",
            },
        },
    ]:
        with pytest.raises(ValidationError):
            NTSeparateRequest.model_validate_json(_separate(v, **change))
    args, out = inputs(tmp_path, _separate(v, base_point=3), _release())
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert_that(exc.value.code == ARGUMENT_ERROR and not out.exists())


def test_nt_separate_local_date_and_fraction() -> None:
    """UTC inputs may end exactly at midnight, never after the local day."""
    v = {
        "attendance_id": "end",
        "duty": "separate",
        "starts_at": "2026-08-13T14:29:59.500000Z",
        "ends_at": "2026-08-13T14:30:00Z",
    }
    request = NTSeparateRequest.model_validate_json(_separate(v))
    result = price_nt_separate(_release(), request)
    assert_that(result.actual == Fraction(65468 * 12, 313 * 38 * 7200))
    assert_that(result.payable == Fraction(65468 * 48, 313 * 38))
    with pytest.raises(ValidationError):
        NTSeparateRequest.model_validate_json(
            _separate(dict(v, ends_at="2026-08-13T14:30:00.000001Z")),
        )


_DAY_RATE = {
    "rule": "general_day",
    "public_holiday": False,
    "approval": "prior_direction",
    "rate_evidence": "Fictional review of tier per attendance",
}
_PH = dict(_DAY_RATE, public_holiday=True)
_HOURLY = Fraction(65468 * 6, 313 * 38)


def _next(day: str, start: str, end: str) -> dict[str, str]:
    return {k: v.replace("2026-08-13", day) for k, v in _visit(start, end).items()}


def test_tiered_continuous_cap(tmp_path: Path) -> None:
    """Only one first tier applies to the hypothetical uninterrupted attendance."""
    req = _separate(
        _visit("08:00", "09:30"),
        _visit("10:00", "11:30"),
        rate=_DAY_RATE,
        tier_basis="per_attendance",
    )
    args, out = inputs(tmp_path, req, _release())
    assert_that(main(args) == 0)
    result = TypeAdapter(NTSeparateRun).validate_json(out.read_bytes()).result
    assert_that(result.actual == _HOURLY * Fraction(9, 2))
    assert_that(result.before_ceilings == _HOURLY * 14)
    assert_that(result.gaps[0].prices.total == _HOURLY * Fraction(3, 4))
    assert_that(result.ceilings[0].continuous_work_cost == _HOURLY * 6)
    assert_that(result.payable == _HOURLY * 6)
    other = NTSeparateRequest.model_validate_json(
        json.dumps(dict(json.loads(req), continuous_comparator="one_minimum")),
    )
    assert_that(price_nt_separate(_release(), other).payable == _HOURLY * 7)


def test_midnight_tier_and_dated_salary() -> None:
    """Join one and two hours over the August pay change without a tier reset."""
    visit = dict(_visit("23:00", "02:00"), starts_at="2026-08-12T23:00:00+09:30")
    req = NTSeparateRequest.model_validate_json(
        _separate(
            visit,
            day="2026-08-12",
            rate=_DAY_RATE,
            following_rate=_DAY_RATE,
            tier_basis="per_attendance",
        ),
    )
    release = _release()
    result = price_nt_separate(release, req)
    first, second = result.attendances[0].work.prices.rows
    assert_that(first.cost == Fraction(63561 * 9, 313 * 38))
    assert_that(second.cost == _HOURLY * Fraction(7, 2))
    assert_that(result.actual == first.cost + second.cost)
    assert_that(result.payable == _HOURLY * 7)
    assert_that(result.attendances[0].work.highest_hourly == 2 * _HOURLY)
    partial = release.model_copy(
        update={
            "quotes": tuple(
                q for q in release.quotes if q.starts_on < date(2026, 8, 13)
            ),
        },
    )
    with pytest.raises(ValueError, match="salary quote"):
        price_nt_separate(partial, req)


@pytest.mark.parametrize("first_holiday", [False, True])
def test_holiday_return(*, first_holiday: bool) -> None:
    """Carry a higher initial multiplier or apply a higher incoming rate."""
    visit = dict(_visit("23:00", "01:00"), ends_at="2026-08-14T01:00:00+09:30")
    req = NTSeparateRequest.model_validate_json(
        _separate(
            visit,
            rate=_PH if first_holiday else _DAY_RATE,
            following_rate=_DAY_RATE if first_holiday else _PH,
            tier_basis="per_attendance",
            weekly_minutes=2205,
        ),
    )
    result = price_nt_separate(_release(), req)
    holiday = Fraction(65468 * 900, 313 * 2205)
    assert_that(
        result.actual == holiday + _HOURLY * Fraction(5 if first_holiday else 3, 2),
    )
    assert_that(result.payable == holiday * 4)


def test_overnight_gap_reprices_without_inventing_hours() -> None:
    """A hypothetical holiday extension does not extend the second real visit."""
    req = NTSeparateRequest.model_validate_json(
        _separate(
            _visit("23:30", "23:45"),
            _next("2026-08-14", "00:15", "00:30"),
            rate=_PH,
            following_rate=_DAY_RATE,
            tier_basis="per_attendance",
        ),
    )
    result = price_nt_separate(_release(), req)
    assert_that(result.actual == _HOURLY)
    assert_that(result.payable == _HOURLY * Fraction(5, 2))
    assert_that(
        [row.quantity.valued_on for row in result.gaps[0].prices.rows]
        == [date(2026, 8, 13), date(2026, 8, 14)],
    )


def test_nt_separate_schedule_and_guards() -> None:
    """Keep the five-day Saturday tier and reject unreviewed adjacent dates."""
    rate = dict(_DAY_RATE, rule="five_day")
    visit = _next("2026-08-15", "18:00", "21:30")
    req = NTSeparateRequest.model_validate_json(
        _separate(visit, day="2026-08-15", rate=rate, tier_basis="per_attendance"),
    )
    result = price_nt_separate(_release(), req)
    assert_that(result.actual == _HOURLY * Fraction(11, 2))
    assert_that(result.payable == _HOURLY * Fraction(13, 2))
    first = _visit("23:00", "23:15")
    after = _next("2026-08-14", "02:00", "03:00")
    for visits, changes in (
        ([first], {"following_rate": _PH}),
        ([after], {"following_rate": _PH}),
        ([first, after], {"following_rate": _DAY_RATE}),
        (
            [first],
            {
                "rate": dict(_DAY_RATE, rule="unrelieved"),
                "tier_basis": "per_attendance",
            },
        ),
        ([first, _next("2026-08-15", "01:00", "02:00")], {"following_rate": _PH}),
        (
            [
                _next("2026-12-31", "23:00", "23:15"),
                _next("2027-01-01", "02:00", "03:00"),
            ],
            {"day": "2026-12-31", "following_rate": _PH},
        ),
    ):
        with pytest.raises(ValidationError):
            NTSeparateRequest.model_validate_json(_separate(*visits, **changes))


def test_short_restricted_series_prices_each_subspan() -> None:
    """A single remote minimum cannot fill both gaps around that visit."""
    req = NTSeparateRequest.model_validate_json(
        _separate(
            _visit("08:00", "08:30", "restricted_workplace"),
            _visit("09:00", "09:30", "restricted_remote"),
            _visit("10:00", "10:30", "restricted_workplace"),
            restrictive_evidence="Fictional restrictions on each return",
            rate=_DAY_RATE,
            tier_basis="per_attendance",
        ),
    )
    result = price_nt_separate(_release(), req)
    assert_that(result.actual == _HOURLY * Fraction(9, 4))
    assert_that(result.before_ceilings == _HOURLY * Fraction(23, 2))
    # The two adjacent caps constrain the outer top-ups more than the whole span.
    assert_that(result.ceilings[1].ceiling == _HOURLY * 4)
    assert_that(result.payable == _HOURLY * Fraction(15, 4))


def test_fractional_tier_across_midnight() -> None:
    """A single microsecond over two hours belongs to the second tier."""
    visit = dict(
        _visit("22:00", "00:00"),
        ends_at="2026-08-13T14:30:00.000001Z",
    )
    req = NTSeparateRequest.model_validate_json(
        _separate(
            visit,
            rate=_DAY_RATE,
            following_rate=_DAY_RATE,
            tier_basis="per_attendance",
        ),
    )
    result = price_nt_separate(_release(), req)
    assert_that(result.actual == _HOURLY * (3 + Fraction(1, 1_800_000_000)))
    assert_that(result.payable == 7 * _HOURLY)


def _roster_release() -> UnitQuoteRelease:
    base = _release()
    path = (
        Path(__file__).resolve().parents[1]
        / "conductor/reviews/workforce-public-sector-sources.json"
    )
    record = next(
        r
        for r in SourceRegistry.model_validate_json(path.read_bytes()).records
        if r.source_id == _HEALTH
    )
    reviewed = record.model_copy(
        update={
            "applicability": "verified",
            "employers": ("Synthetic",),
            "classifications": ("PH2",),
            "verified_through": date(2027, 1, 1),
        },
    )
    hourly = quote(
        quote_id="fictional-hour",
        component="nt-standby-ordinary",
        unit="hour",
        amount=Decimal(40),
        starts_on=date(2026, 8, 13),
        ends_on=date(2026, 8, 15),
        source_id=record.source_id,
        source_sha256=record.sha256,
        known_from=base.as_known_on,
    )
    return base.model_copy(
        update={
            "sources": SourceRegistry(records=(*base.sources.records, reviewed)),
            "quotes": (*base.quotes, hourly),
        },
    )


_HEALTH = "nt-general-2025-2029-schedule-3-health"
_NEXT = "2026-08-14T"
_OVERNIGHT_GAP = 9
_HOUR = Fraction(65468 * 6, 313 * 38)


def _period(start: str, end: str) -> dict[str, str]:
    return {
        "starts_at": f"2026-08-{start}:00+09:30",
        "ends_at": f"2026-08-{end}:00+09:30",
    }


def _roster(*visits: dict[str, str], **changes: object) -> str:
    return json.dumps(
        {
            "mode": "nt_health_roster",
            "overtime": json.loads(
                _separate(
                    *(visits or (_visit("20:00", "23:00", "restricted_workplace"),)),
                    restrictive_evidence="Fictional restriction",
                ),
            ),
            "standby": {
                "mode": "nt_health_standby",
                "source_id": _HEALTH,
                "normal_start": "2026-08-13T08:00:00+09:30",
                "last_start": "2026-08-13T07:30:00+09:30",
                "standby": _period("13T18:00", "14T06:00"),
                "other_paid_periods": [
                    dict(_period("13T22:30", "13T23:30"), interval_id="travel"),
                ],
                "eligibility_verified": True,
                "paid_history_complete": True,
                "ceiling_evidence": "Fictional reviewed hourly ceiling",
                "quantity_kind": "analyst_assumption",
                "basis": "Fictional paid history",
            },
            "rest": {
                "previous_end": "2026-08-13T16:00:00+09:30",
                "intervals": [
                    _period("14T08:00", "14T12:00"),
                    _period("14T12:30", "14T16:30"),
                ],
                "rule": "standard",
                "action": "released",
                "review": "Fictional eligibility and roster decision",
                "history_complete": True,
                "plain_ordinary_rate_verified": True,
                **changes,
            },
        },
    )


def test_roster_run(tmp_path: Path) -> None:
    """Remove overlapping travel only once and preserve pay across an unpaid meal."""
    release = _roster_release()
    raw = _roster()
    args, out = inputs(tmp_path, raw, release)
    assert_that(main(args) == 0)
    result = TypeAdapter(NTRosterRun).validate_json(out.read_bytes()).result
    assert_that(
        result == price_nt_roster(release, NTRosterRequest.model_validate_json(raw)),
    )
    assert_that(
        result.standby is not None and result.standby.prices.total == Fraction(125, 2),
    )
    assert_that(result.rest is not None and result.rest.protected_hours == 1)
    assert_that(result.overtime.payable == 6 * _HOUR)
    assert_that(result.total == 14 * _HOUR + Fraction(125, 2))


@pytest.mark.parametrize(
    ("worked", "crib", "meal"),
    [
        (119, 0, 0),
        (120, 0, 20),
        (240, 0, 20),
        (241, 20, 20),
        (480, 20, 20),
        (481, 40, 20),
    ],
)
def test_continuous_breaks(worked: int, crib: int, meal: int) -> None:
    """Tier paid minutes once and keep the meal outside overtime."""
    review = {
        "worked_minutes": worked,
        "standard_verified": True,
        "evidence": "Fictional ordinary extension",
    }
    paid = worked + crib
    ot = dict(_OT, break_review=review, blocks=[{"duty": "usual", "minutes": paid}])
    result = price_nt_functions(_release(), _request(dict(_ONE, overtime=ot)))
    row = result.rows[0]
    assert_that(
        row.breaks is not None
        and (row.breaks.crib_minutes, row.breaks.meal_minutes) == (crib, meal),
    )
    assert_that(
        row.base_cost
        == _HOUR * Fraction(450 + meal + 2 * paid, 60)
        - _HOUR * Fraction(min(120, paid), 120),
    )
    with pytest.raises(ValidationError, match="crib"):
        _request(
            dict(
                _ONE,
                overtime=dict(ot, blocks=[{"duty": "usual", "minutes": paid + 1}]),
            ),
        )


@pytest.mark.parametrize(
    ("rule", "action", "end", "protected", "double"),
    [
        ("standard", "directed", "09:00", 7, 1),
        ("standard", "directed", "13:30", 3, 5),
        ("rotating_change", "normal", None, 0, 0),
        ("rotating_absence", "normal", None, 0, 0),
        ("employee_arrangement", "normal", None, 0, 0),
    ],
)
def test_roster_exceptions(
    rule: str,
    action: str,
    end: str | None,
    protected: int,
    double: int,
) -> None:
    """Count only rostered time before and after a directed release."""
    until = f"{_NEXT}{end}:00+09:30" if end else None
    request = NTRosterRequest.model_validate_json(
        _roster(rule=rule, action=action, directed_until=until),
    )
    result = price_nt_roster(_roster_release(), request).rest
    assert_that(result is not None and result.longest_gap_hours == _OVERNIGHT_GAP)
    assert_that(
        result is not None
        and (result.protected_hours, result.double_hours, result.prices.total)
        == (protected, double, (8 + double) * _HOUR),
    )


def test_short_returns_and_partial_requests() -> None:
    """Minimum pay and summed hours cannot turn two short recalls into one long one."""
    request = NTRosterRequest.model_validate_json(
        _roster(
            _visit("18:00", "20:30", "restricted_workplace"),
            _visit("21:00", "23:30", "restricted_workplace"),
            action="normal",
        ),
    )
    release = _roster_release()
    roster = price_nt_roster(release, request.model_copy(update={"standby": None}))
    assert_that(roster.rest is not None and roster.rest.protected_until is None)
    assert_that(roster.total == roster.overtime.payable + 8 * _HOUR)
    restricted = price_nt_roster(release, request.model_copy(update={"rest": None}))
    assert_that(
        restricted.standby is not None
        and restricted.total
        == restricted.overtime.payable + restricted.standby.prices.total,
    )
    with pytest.raises(ValidationError, match="assessment"):
        price_nt_roster(
            release,
            request.model_copy(update={"rest": None, "standby": None}),
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"action": "normal"},
        {"action": "directed"},
        {"directed_until": _NEXT + "09:00:00+09:30"},
        {"action": "directed", "directed_until": _NEXT + "12:10:00+09:30"},
        {"history_complete": False},
        {"plain_ordinary_rate_verified": False},
        {"previous_end": "2026-08-13T18:30:00+09:30"},
        {
            "intervals": [
                _period("14T08:00", "14T12:00"),
                _period("14T11:00", "14T16:00"),
            ],
        },
        {"intervals": [_period("15T08:00", "15T12:00")]},
    ],
)
def test_reject_inconsistent_roster(changes: dict[str, object]) -> None:
    """Reject overlapping time, missing evidence and incompatible actions."""
    with pytest.raises(
        ValueError,
        match=r"roster action|release within|True|between ordinary|ordered paid",
    ):
        price_nt_roster(
            _roster_release(),
            NTRosterRequest.model_validate_json(_roster(**changes)),
        )


@pytest.mark.parametrize(
    "changes",
    [
        {"source_id": "nt-ahp-2025-2029-approved-agreement"},
        {"full_time_minutes_per_week": 2250},
        {"quantity_kind": "observed_use"},
        {"standby": _period("13T21:00", "14T06:00")},
        {"paid_history_complete": False},
        {
            "other_paid_periods": [
                dict(_period("13T19:00", "13T19:30"), interval_id="return-0"),
            ],
        },
    ],
)
def test_reject_inconsistent_standby(changes: dict[str, object]) -> None:
    """Reject an incompatible standby review or a collision with generated IDs."""
    raw = json.loads(_roster())
    raw["standby"].update(changes)
    with pytest.raises(ValidationError):
        price_nt_roster(
            _roster_release(),
            NTRosterRequest.model_validate_json(json.dumps(raw)),
        )


def test_mixed_meal_and_day_limit() -> None:
    """Pay the meal at the mixed-day rate and include it in the day limit."""
    ot = dict(
        _OT,
        break_review={
            "worked_minutes": 150,
            "standard_verified": True,
            "evidence": "Fictional standard terms",
        },
    )
    day = dict(
        _ONE,
        mixed_duty_evidence="Fictional assignment",
        ordinary=[{"duty": "higher_class", "minutes": 450}],
        overtime=ot,
    )
    row = price_nt_functions(_release(), _request(day)).rows[0]
    assert_that(
        row.breaks is not None
        and row.breaks.meal_cost == Fraction(67945 * 2, 313 * 38),
    )
    with pytest.raises(ValidationError, match="Darwin"):
        _request(dict(day, ordinary=[{"duty": "higher_class", "minutes": 1290}]))


def _shift_release() -> UnitQuoteRelease:
    release = _release()
    calendar = source(
        jurisdiction="NT",
        employers=("Synthetic",),
        classifications=("PH2",),
    )
    return release.model_copy(
        update={
            "sources": SourceRegistry(records=(*release.sources.records, calendar)),
        },
    )


def _shift(start: str, end: str, **changes: object) -> dict[str, object]:
    return {"shift_id": start, **_period(start, end), **changes}


def _shifts(*shifts: dict[str, object], **updates: object) -> str:
    raw = json.loads(_payload())
    for key in ("role", "area", "days"):
        del raw[key]
    return json.dumps(
        {
            **raw,
            "mode": "nt_health_shifts",
            "base_point": 2,
            "holidays": {
                "calendar_id": "example",
                "jurisdiction": "NT",
                "locality": "Synthetic",
                "timezone": "Australia/Darwin",
                "effective_from": "2026-08-01",
                "effective_to": "2026-09-01",
                "holidays": ["2026-08-18"],
                "source_id": "synthetic-award-1",
                "source_sha256": "a" * 64,
                "citation": "Fictional dates only",
                "complete": True,
            },
            "shifts": shifts,
            "history_complete": True,
            "premium_basis": "substitution_holiday_first",
            "roster_review": "Fictional point, roster, meal and night review",
            **updates,
        },
    )


def test_shift_sequence(tmp_path: Path) -> None:
    """Pay one premium at a time, splitting the night of a salary change."""
    raw = _shifts(
        _shift("12T22:00", "13T06:00", night_basis="ordinary"),
        _shift("14T16:00", "15T00:00", night_basis="ordinary"),
        _shift("15T20:00", "16T04:00", night_basis="ordinary"),
        _shift("17T19:00", "18T03:00", night_basis="ordinary"),
    )
    release = _shift_release()
    args, out = inputs(tmp_path, raw, release)
    assert_that(main(args) == 0)
    result = TypeAdapter(NTHealthShiftsRun).validate_json(out.read_bytes()).result
    assert_that(
        result
        == price_nt_health_shifts(
            release,
            NTHealthShiftsRequest.model_validate_json(raw),
        ),
    )
    assert_that(
        [s.premium for s in result.segments]
        == ["night", "night", "night", "sunday", "sunday", "night", "holiday"],
    )
    assert_that(result.segments[-1].top_up_hours == 1)
    before = Fraction(63561 * 6, 313 * 38)
    assert_that(
        result.prices.total
        == before / 2 + _HOUR * (Fraction(3, 2) + 2 + 8 + Fraction(5, 4) + 6),
    )


def _premium(*shifts: dict[str, object], **updates: object) -> Fraction:
    request = NTHealthShiftsRequest.model_validate_json(_shifts(*shifts, **updates))
    return price_nt_health_shifts(_shift_release(), request).prices.total


@pytest.mark.parametrize(
    ("start", "end", "basis", "additional"),
    [
        ("13T06:00", "13T14:00", None, Fraction()),
        ("13T10:00", "13T18:00", None, Fraction(6, 5)),
        ("13T14:00", "13T22:00", None, Fraction(6, 5)),
        ("13T14:01", "13T22:01", "ordinary", Fraction(2)),
        ("13T18:00", "14T02:00", "over_four_weeks", Fraction(12, 5)),
        ("14T22:00", "15T06:00", "ordinary", Fraction(7, 2)),
        ("15T19:00", "16T03:00", "ordinary", Fraction(11, 2)),
        ("15T20:00", "16T04:00", "ordinary", Fraction(8)),
        ("16T21:00", "17T05:00", "ordinary", Fraction(17, 4)),
        ("17T20:00", "18T04:00", "ordinary", Fraction(12)),
    ],
)
def test_shift_thresholds(
    start: str,
    end: str,
    basis: str | None,
    additional: Fraction,
) -> None:
    """Distinguish a strict night majority from inclusive Sunday and holiday halves."""
    shift = _shift(start, end, night_basis=basis)
    assert_that(_premium(shift) == _HOUR * additional)


def test_two_sunday_shifts() -> None:
    """Only the explicitly selected shift receives whole-shift treatment."""
    early = _shift("15T20:00", "16T04:00", night_basis="ordinary")
    late = _shift("16T19:00", "17T03:00", night_basis="ordinary")
    with pytest.raises(ValueError, match="Select one"):
        _premium(early, late)
    with pytest.raises(ValueError, match="more than two"):
        _premium(early, _shift("16T07:00", "16T15:00"), late)
    with pytest.raises(ValueError, match="Select one"):
        _premium(early, late, whole_shift_ids=["15T20:00", "16T19:00"])
    assert_that(
        _premium(early, late, whole_shift_ids=["15T20:00"]) == _HOUR * Fraction(55, 4),
    )
    assert_that(_premium(early, late, whole_shift_ids=["16T19:00"]) == _HOUR * 14)


def test_holiday_meal_and_floor() -> None:
    """Keep a single premium minimum after splitting at an agreed unpaid gap."""
    shift = _shift(
        "18T08:00",
        "18T11:30",
        variation_evidence="Fictional shorter duty",
        unpaid_breaks=[_period("18T09:00", "18T09:30")],
    )
    assert_that(_premium(shift) == 6 * _HOUR)
    # End a part-day holiday during an additional unpaid break.
    calendar = json.loads(_shifts())["holidays"]
    calendar["part_day_holidays"] = [_period("13T06:00", "13T09:15")]
    duty = _shift(
        "13T06:00",
        "13T14:30",
        variation_evidence="Fictional extra gap",
        unpaid_breaks=[_period("13T09:00", "13T09:30")],
    )
    assert_that(_premium(duty, holidays=calendar) == 6 * _HOUR)
    calendar.update(holidays=["2026-08-16"])
    assert_that(
        _premium(_shift("16T06:00", "16T14:00"), holidays=calendar) == 12 * _HOUR,
    )


def test_invalid_shift_histories() -> None:
    """Reject gaps in coverage, unresolved bands, invented choices and overlap."""
    standard = _shift("13T08:00", "13T16:00")
    overnight = _shift("13T18:00", "14T02:00")
    with pytest.raises(ValueError, match="night history"):
        _premium(overnight)
    with pytest.raises(ValueError, match="night history"):
        _premium(dict(standard, night_basis="ordinary"))
    with pytest.raises(ValueError, match="establish"):
        _premium(_shift("13T05:00", "13T13:00"))
    with pytest.raises(ValueError, match="only to resolve"):
        _premium(standard, whole_shift_ids=["13T08:00"])
    with pytest.raises(ValueError, match="competing Sunday"):
        _premium(
            _shift("16T22:00", "17T06:00", night_basis="ordinary"),
            holidays=dict(json.loads(_shifts())["holidays"], holidays=["2026-08-17"]),
        )
    calendar = json.loads(_shifts())["holidays"]
    with pytest.raises(ValueError, match="hash mismatch"):
        _premium(standard, holidays=dict(calendar, source_sha256="f" * 64))
    with pytest.raises(ValueError, match="exceeds"):
        _premium(standard, holidays=dict(calendar, effective_from="2026-08-15"))
    with pytest.raises(ValidationError, match="Darwin"):
        _premium(standard, holidays=dict(calendar, timezone="UTC"))
    with pytest.raises(ValidationError, match="2026 health"):
        _premium(
            dict(
                standard,
                starts_at="2026-01-01T06:00:00Z",
                ends_at="2026-01-01T14:00:00Z",
            ),
        )
    with pytest.raises(ValidationError, match="ordered"):
        _premium(standard, _shift("13T15:00", "13T23:00"))
    with pytest.raises(ValidationError, match="shorter"):
        _premium(_shift("13T08:00", "14T08:00"))
    with pytest.raises(ValidationError, match="eight"):
        _premium(_shift("13T08:00", "13T09:00"))
    with pytest.raises(ValidationError, match="unpaid breaks"):
        _premium(
            dict(
                standard,
                variation_evidence="Fictional",
                unpaid_breaks=[_period("13T12:00", "13T17:00")],
            ),
        )
    for key in (
        "history_complete",
        "no_agency_override",
        "other_salary_inclusions_excluded",
    ):
        with pytest.raises(ValidationError):
            _premium(standard, **{key: False})


def _changed(day: str = "13", **updates: object) -> dict[str, object]:
    shift = _shift(f"{day}T09:00", f"{day}T17:00")
    shift["change"] = {
        "original": _shift(f"{day}T12:00", f"{day}T20:00", shift_id=shift["shift_id"]),
        "notified_at": "2026-08-06T09:00:00.000001+09:30",
        "reason": "essential",
        "approval": "prior_direction",
        "usual_band": "original",
        "review": "Fictional directed change and notice review",
        **updates,
    }
    return shift


def test_essential_roster_change(tmp_path: Path) -> None:
    """A single decision changes only the shifts still inside seven days."""
    raw = _shifts(_changed(), _changed("14"))
    args, out = inputs(tmp_path, raw, _shift_release())
    assert_that(main(args) == 0)
    result = TypeAdapter(NTHealthShiftsRun).validate_json(out.read_bytes()).result
    assert_that(result.prices.total == _HOUR * Fraction(15, 4))
    assert_that(
        [(s.premium, s.paid_hours) for s in result.segments]
        == [("roster_change", 3), ("afternoon", 5), ("day", 8)],
    )
    assert_that(
        [c.outcome for c in result.changes] == ["substitution", "sufficient_notice"],
    )
    assert_that(result.changes[0].substituted_hours == Fraction(3))
    assert_that(_premium(_changed(usual_band="worked")) == _HOUR * 3)
    assert_that(_premium(_changed(notified_at="2026-08-06T09:00:00+09:30")) == 0)


def test_sickness_or_absence_notice() -> None:
    """Distinguish the agency's knowledge from the employee's notice."""
    unknown = _changed(
        reason="absence",
        absence_known_at="2026-08-06T09:00:00.000001+09:30",
    )
    known = _changed(reason="absence", absence_known_at="2026-08-06T09:00:00+09:30")
    assert_that(_premium(unknown) == 0)
    assert_that(_premium(known) == _HOUR * Fraction(15, 4))
    with pytest.raises(ValidationError, match="absence"):
        _premium(_changed(reason="absence"))
    with pytest.raises(ValidationError, match="absence"):
        _premium(
            _changed(reason="absence", absence_known_at="2026-08-12T09:00:00+09:30"),
        )


def _move(
    start: str,
    end: str,
    original_start: str,
    original_end: str,
    **extra: object,
) -> dict[str, object]:
    return _shift(
        start,
        end,
        shift_id="a",
        change={
            "original": _shift(original_start, original_end, shift_id="a"),
            "notified_at": "2026-08-12T02:00:00Z",
            "reason": "essential",
            "approval": "prior_direction",
            "review": "Fictional prior direction and ordinary roster",
            "usual_band": "original",
            **extra,
        },
    )


def test_change_both_edges() -> None:
    """Keep the original band on the overlap, removing an unpaid gap only once."""
    duty = _move("13T08:00", "13T19:00", "13T10:00", "13T18:00")
    duty.update(
        variation_evidence="Fictional longer duty",
        unpaid_breaks=[_period("13T09:00", "13T09:30")],
    )
    assert_that(_premium(duty) == _HOUR * (Fraction(5, 2) + Fraction(6, 5)))
    assert_that(
        _premium(_move("15T08:00", "15T16:00", "15T10:00", "15T18:00")) == _HOUR * 5,
    )
    short = _move("13T09:00", "13T17:00", "13T10:00", "13T18:00")
    short.update(
        **_period("13T10:30", "13T15:00"),
        variation_evidence="Fictional shorter duty",
    )
    assert_that(_premium(short) == _HOUR * Fraction(27, 40))


def test_changed_overnight_divisor() -> None:
    """Carry the opening holiday rate, price salary and credit ordinary time by day."""
    duty = _move("18T20:00", "19T04:00", "18T10:00", "18T18:00")
    duty["night_basis"] = "ordinary"
    assert_that(_premium(duty) == _HOUR * 12)
    short_hour = Fraction(65468 * 360, 313 * 2205)
    assert_that(
        _premium(duty, weekly_minutes=2205)
        == 4 * (Fraction(3, 2) * short_hour + Fraction(5, 2) * _HOUR - short_hour),
    )
    change = _move("12T22:00", "13T06:00", "12T12:00", "12T20:00")
    change["night_basis"] = "ordinary"
    assert_that(_premium(change) == _HOUR * 6 + Fraction(63561 * 12, 313 * 38))


def test_mixed_holiday_floor() -> None:
    """Require the floor decision only when retained holiday time falls below four."""
    times = ("18T06:00", "18T14:00", "18T12:00", "18T20:00")
    with pytest.raises(ValueError, match="holiday floor"):
        _premium(_move(*times))
    assert_that(_premium(_move(*times, holiday_floor="retained_only")) == 15 * _HOUR)
    assert_that(_premium(_move(*times, holiday_floor="all_credited")) == 12 * _HOUR)
    with pytest.raises(ValueError, match="holiday floor"):
        _premium(_changed(holiday_floor="all_credited"))


def test_change_scope_and_chronology() -> None:
    """Reject conflicting identities, identical duties and retroactive notices."""
    with pytest.raises(ValidationError, match="approval"):
        _premium(_changed(approval="pending"))
    with pytest.raises(ValueError, match="night history"):
        _premium(dict(_changed(), night_basis="ordinary"))
    with pytest.raises(ValueError, match="night history"):
        _premium(
            _changed(
                usual_band="worked",
                original=_shift(
                    "13T12:00",
                    "13T20:00",
                    shift_id="13T09:00",
                    night_basis="ordinary",
                ),
            ),
        )
    with pytest.raises(ValidationError, match="same shift ID"):
        _premium(_changed(original=_shift("13T06:00", "13T14:00")))
    with pytest.raises(ValidationError, match="changed start"):
        _premium(_move("13T09:00", "13T17:00", "13T09:00", "13T17:00"))
    with pytest.raises(ValidationError, match="either shift start"):
        _premium(
            _move(
                "13T12:00",
                "13T20:00",
                "13T08:00",
                "13T16:00",
                notified_at="2026-08-13T09:00:00+09:30",
            ),
        )
    with pytest.raises(ValidationError, match="original roster"):
        _premium(
            _shift("13T06:00", "13T14:00"),
            _move("14T08:00", "14T16:00", "13T13:00", "13T21:00"),
        )


def test_changed_holiday_balance_uses_actual_date() -> None:
    """Value a short holiday balance on retained holiday duty after the raise."""
    duty = _move(
        "12T22:30",
        "13T01:30",
        "12T23:00",
        "13T07:00",
        original=_shift("12T23:00", "13T07:00", shift_id="a", night_basis="ordinary"),
        holiday_floor="retained_only",
    )
    duty.update(variation_evidence="Fictional shorter duty", night_basis="ordinary")
    calendar = dict(json.loads(_shifts())["holidays"], holidays=["2026-08-13"])
    before = Fraction(63561 * 6, 313 * 38)
    assert_that(
        _premium(duty, holidays=calendar) == before * 2 + _HOUR * Fraction(9, 2),
    )
