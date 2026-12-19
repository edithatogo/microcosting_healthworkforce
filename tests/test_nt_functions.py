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
    NTSeparateRequest,
    price_nt_functions,
    price_nt_separate,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    NTFunctionsRun,
    NTSeparateRun,
    main,
)
from tests.checks import assert_that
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
