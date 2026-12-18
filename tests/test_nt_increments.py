# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise the NTPS service clock independently of paid hours and salary dates."""

from datetime import date
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.nt_dental import price_nt_dental
from microcosting_healthworkforce.nt_increments import (
    NTIncrementHistory,
    NTIncrementRequest,
    NTShiftSalaryRequest,
    price_nt_increments,
    price_nt_shift_salary,
)
from microcosting_healthworkforce.unit_quotes_cli import (
    NTIncrementRun,
    NTShiftSalaryRun,
    main,
)
from tests.checks import assert_that
from tests.test_nt_dental import dental_case, dental_rates, dental_request
from tests.test_unit_quotes_cli import inputs
lazy from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease

_SECOND, _THIRD, _FIFTH, _SEVENTH = 2, 3, 5, 7
_START = date(2025, 9, 1)
_DUE = date(2026, 9, 1)
_DAY_BEFORE = date(2026, 8, 31)
_END = date(2026, 11, 1)


def _history(**changes: object) -> NTIncrementHistory:
    return NTIncrementHistory.model_validate(
        {
            "grade": "T1",
            "employment": "full_time",
            "opening_point": 1,
            "service": ({"starts_on": _START},),
            "deferrals": (),
            "review": "Fictional service and schedule review",
            "reviewed": True,
            "month_rule": "clamp_last_day",
            **changes,
        },
    )


def _defer(**changes: object) -> dict[str, object]:
    return {
        "due_on": _DUE,
        "until": _END,
        "evidence": "Fictional reviewed written decision",
        **changes,
    }


def test_elapsed_service_and_limits() -> None:
    """Neither part-time hours nor a technical promotion can substitute for service."""
    for employment in ("full_time", "part_time"):
        h = _history(employment=employment)
        assert_that(h.point_on(_DAY_BEFORE) == 1)
        assert_that(h.point_on(_DUE) == _SECOND)
        assert_that(h.point_on(date(2027, 9, 1)) == _THIRD)
    assert_that(
        _history(grade="AO2", opening_point=4).point_on(date(2028, 10, 1)) == _FIFTH,
    )
    assert_that(_history(opening_point=7).point_on(_DUE) == _SEVENTH)
    for change in (
        {"employment": "casual"},
        {"grade": "SAO1"},
        {"grade": "EO2"},
        {"grade": "AO1"},
        {"grade": "T2", "opening_point": 7},
        {"reviewed": False},
        {"review": " "},
        {"month_rule": "guessed"},
    ):
        with pytest.raises(ValueError, match=r"grade|employment|review|month_rule"):
            _history(**change).point_on(_DUE)


def test_broken_service_uses_the_rolling_window() -> None:
    """At precisely 24 months the oldest of twelve credits still counts."""
    old = {"starts_on": date(2024, 9, 1), "ends_before": date(2025, 3, 1)}
    current = {"starts_on": date(2026, 3, 1)}
    h = _history(service=(old, current))
    assert_that(h.point_on(_DAY_BEFORE) == 1)
    assert_that(h.point_on(_DUE) == _SECOND)
    late = _history(service=(old, {"starts_on": date(2026, 3, 2)}))
    assert_that(late.point_on(date(2026, 9, 2)) == 1)
    assert_that(late.point_on(date(2027, 3, 2)) == _SECOND)
    for bad in (
        (),
        (old,),
        (current, current),
        (old, {"starts_on": date(2025, 2, 28)}),
        (old | {"ends_before": date(2025, 3, 2)}, current),
        (old | {"ends_before": date(2024, 9, 1)}, current),
    ):
        with pytest.raises(ValueError, match=r"service|month"):
            _history(service=bad).point_on(_DUE)
    with pytest.raises(ValueError, match="service"):
        h.point_on(date(2026, 2, 28))


def test_deferral_changes_next_anniversary() -> None:
    """Two decisions have individual limits. The later date restarts the clock."""
    h = _history(deferrals=(_defer(),))
    assert_that(h.point_on(_DUE) == 1)
    assert_that(h.point_on(_END) == _SECOND)
    assert_that(h.point_on(date(2027, 10, 31)) == _SECOND)
    assert_that(h.point_on(date(2027, 11, 1)) == _THIRD)
    extension = _defer(
        until=date(2027, 3, 1),
        extension_until=date(2027, 9, 1),
        extension_evidence="Second written decision",
    )
    h = _history(deferrals=(extension,))
    assert_that(h.point_on(date(2027, 8, 31)) == 1)
    assert_that(h.point_on(date(2027, 9, 1)) == _SECOND)
    for bad in (
        (_defer(until=_DUE),),
        (_defer(until=date(2027, 3, 2)),),
        (_defer(), _defer()),
        (_defer(due_on=date(2026, 9, 2)),),
        (_defer(extension_evidence="Only"),),
        (extension | {"until": _END},),
        (extension | {"extension_until": date(2027, 9, 2)},),
        (extension | {"extension_evidence": None},),
        (extension | {"extension_until": date(2027, 3, 1)},),
    ):
        with pytest.raises(ValueError, match=r"deferral|Deferral|decision"):
            _history(deferrals=bad).point_on(date(2027, 11, 1))


def test_dental_barrier_and_structured_service() -> None:
    """The dental floor and ceiling still apply after ordinary progression."""
    h = _history(opening_point=5)
    a = dental_case(valued_on=_DUE, baseline_point=h)
    b = dental_case(
        valued_on=_DUE,
        baseline_point=h,
        credential="certificate",
        quantity_id="two",
    )
    c = dental_case(
        valued_on=_DUE,
        baseline_point=_history(),
        credential="certificate",
        quantity_id="three",
    )
    result = price_nt_dental(dental_rates(), dental_request(a, b, c))
    assert_that(
        [r.quote.component for r in result.prices.rows] == ["T1.5", "T1.6", "T1.3"],
    )
    for invalid in (
        _history(grade="AO2"),
        _history(employment="part_time"),
        _history(opening_point=6),
    ):
        with pytest.raises(ValueError, match=r"history|qualification"):
            price_nt_dental(
                dental_rates(),
                dental_request(dental_case(baseline_point=invalid)),
            )


def _technical() -> UnitQuoteRelease:
    rates = dental_rates()
    source = rates.sources.records[0].model_copy(update={"classifications": ("T1",)})
    return rates.model_copy(
        update={
            "classification": "T1",
            "sources": rates.sources.model_copy(update={"records": (source,)}),
        },
    )


def _events() -> NTIncrementRequest:
    return NTIncrementRequest.model_validate(
        {
            "mode": "nt_increments",
            "history": _history(employment="part_time"),
            "events": tuple(
                {
                    "quantity_id": str(i),
                    "valued_on": day,
                    "fortnight_share": Fraction(1, 4),
                    "quantity_kind": "analyst_assumption",
                    "basis": "Fictional half of half-time fortnight",
                }
                for i, day in enumerate((_DAY_BEFORE, _DUE))
            ),
        },
    )


def test_cli_matches_dated_ordinary_pay(tmp_path: Path) -> None:
    """Selected salaries change even when the employee works very few hours."""
    req = _events()
    body = req.model_dump_json()
    args, path = inputs(tmp_path, body, _technical())
    main(args)
    run = TypeAdapter(NTIncrementRun).validate_json(path.read_bytes())
    assert_that(run.request_sha256 == sha256(body.encode()).hexdigest())
    assert_that(run.result == price_nt_increments(_technical(), req))
    assert_that(run.result.prices.total == Fraction((63957 + 65258) * 3, 313))
    assert_that([r.quote.component for r in run.result.prices.rows] == ["T1.1", "T1.2"])


def test_unreviewed_or_mismatched_event_fails() -> None:
    """Never invent a tariff when the point or scope does not match."""
    req = _events()
    rates = _technical()
    for bad in (
        dental_rates(),
        rates.model_copy(update={"quotes": rates.quotes[:1]}),
        rates.model_copy(update={"currency": "USD"}),
    ):
        with pytest.raises(ValueError, match=r"grade|salary|Schedule 11"):
            price_nt_increments(bad, req)
    for patch in (
        {"fortnight_share": Fraction(3, 2)},
        {"valued_on": date(2027, 1, 1)},
        {"basis": " "},
    ):
        with pytest.raises(ValueError, match=r"release|fortnight_share|basis"):
            price_nt_increments(
                rates,
                req.model_copy(
                    update={"events": (req.events[0].model_copy(update=patch),)},
                ),
            )


def test_anniversary_clamps_without_drifting_across_short_months() -> None:
    """Service from August 31 must not qualify on August 28."""
    base = _history(service=({"starts_on": date(2025, 8, 31)},))
    assert_that(base.point_on(date(2026, 8, 30)) == 1)
    assert_that(base.point_on(date(2026, 8, 31)) == _SECOND)
    leap = _history(service=({"starts_on": date(2028, 2, 29)},))
    assert_that(leap.point_on(date(2029, 2, 27)) == 1)
    assert_that(leap.point_on(date(2029, 2, 28)) == _SECOND)


def test_due_before_agreement_or_during_a_gap_needs_review() -> None:
    """Rebase earlier decisions rather than applying the new rule retrospectively."""
    with pytest.raises(ValueError, match="active service"):
        _history(service=({"starts_on": date(2024, 12, 1)},)).point_on(_DUE)
    h = _history(
        service=({"starts_on": _START, "ends_before": _DUE}, {"starts_on": _END}),
    )
    with pytest.raises(ValueError, match="active service"):
        h.point_on(_END)


def test_deferred_point_in_dated_events() -> None:
    """Keep the first payment on the prior point and the next on the deferred point."""
    req = _events()
    history = _history(deferrals=(_defer(),))
    late = req.events[1].model_copy(update={"valued_on": _END})
    early = req.events[0].model_copy(update={"valued_on": _DUE})
    result = price_nt_increments(
        _technical(),
        req.model_copy(update={"history": history, "events": (early, late)}),
    )
    (step,) = result.increments
    assert_that((step.due_on, step.effective_on) == (_DUE, _END))
    assert_that([r.quote.component for r in result.prices.rows] == ["T1.1", "T1.2"])


def test_service_break_cannot_erase_a_post_deferral_partial_month() -> None:
    """Resolve credit around interruptions before advancing to the next point."""
    service = (
        {"starts_on": _START, "ends_before": date(2026, 12, 1)},
        {"starts_on": date(2027, 3, 1)},
    )
    for postponed in (date(2026, 10, 15), date(2027, 3, 1)):
        h = _history(service=service, deferrals=(_defer(until=postponed),))
        with pytest.raises(ValueError, match=r"broken service|interrupted"):
            h.point_on(date(2027, 5, 1))


def test_point_lookup_rechecks_copied_history() -> None:
    """A modified model must not bypass review."""
    with pytest.raises(ValueError, match="review"):
        _history().model_copy(update={"reviewed": False}).point_on(_DUE)


def test_different_edition_cannot_supply_the_salary() -> None:
    """Reject a release whose sources and rates agree on a different edition."""
    rates = _technical()
    wrong = "1" * 64
    source = rates.sources.records[0].model_copy(update={"sha256": wrong})
    other = rates.model_copy(
        update={
            "sources": rates.sources.model_copy(update={"records": (source,)}),
            "quotes": tuple(
                q.model_copy(update={"source_sha256": wrong}) for q in rates.quotes
            ),
        },
    )
    with pytest.raises(ValueError, match="Schedule 11"):
        price_nt_increments(other, _events())


def _shift(**changes: object) -> NTShiftSalaryRequest:
    return NTShiftSalaryRequest.model_validate(
        {
            "mode": "nt_shift_salary",
            "ordinary": _events(),
            "roster": {
                "starts_on": _DAY_BEFORE,
                "weekly_role_minutes": 2280,
                "contracted_minutes": 2280,
                "shiftworker": True,
                "salary_basis": "schedule_11_only",
                "evidence": "Fictional reviewed roster and salary basis",
                **changes,
            },
        },
    )


def test_shift_salary_split_at_increment(tmp_path: Path) -> None:
    """A half-time appointment splits across two salaries without another FTE factor."""
    request = _shift()
    body = request.model_dump_json()
    args, path = inputs(tmp_path, body, _technical())
    main(args)
    run = TypeAdapter(NTShiftSalaryRun).validate_json(path.read_bytes())
    assert_that(run.request_sha256 == sha256(body.encode()).hexdigest())
    assert_that(run.result == price_nt_shift_salary(_technical(), request))
    expected = Fraction((63957 + 65258) * 3, 313)
    assert_that(run.result.ordinary.prices.total == expected)
    assert_that(run.result.allowance == expected * Fraction(34, 1000))
    assert_that(run.result.total == expected * Fraction(1034, 1000))


def test_shift_salary_full_time_and_partial_cost() -> None:
    """Use only the allocated salary even for a full-time appointment."""
    req = _shift()
    partial = req.ordinary.model_copy(update={"history": _history()})
    roster = req.roster.model_copy(update={"contracted_minutes": 4560})
    full = req.model_copy(update={"ordinary": partial, "roster": roster})
    result = price_nt_shift_salary(_technical(), full)
    assert_that(
        result.allowance == price_nt_shift_salary(_technical(), _shift()).allowance,
    )
    event = partial.events[0].model_copy(update={"fortnight_share": Fraction(1)})
    whole = partial.model_copy(update={"events": (event,)})
    result = price_nt_shift_salary(
        _technical(),
        full.model_copy(update={"ordinary": whole}),
    )
    assert_that(result.allowance == Fraction(63957 * 12 * 34, 313 * 1000))


@pytest.mark.parametrize(
    "change",
    [
        {"shiftworker": False},
        {"weekly_role_minutes": 2205},
        {"weekly_role_minutes": 2250},
        {"contracted_minutes": 2279},
        {"contracted_minutes": 4560},
        {"contracted_minutes": 0},
        {"contracted_minutes": 4561},
        {"salary_basis": "loaded"},
        {"evidence": " "},
        {"starts_on": _DUE},
        {"starts_on": date(2026, 8, 18)},
    ],
)
def test_shift_salary_requires_reviewed_fortnight(change: dict[str, object]) -> None:
    """Reject a wrong role, excess share, unsafe base or out-of-period allocation."""
    with pytest.raises(
        ValueError,
        match=r"shift|roster|review|salary|fortnight|minutes|blank|employment",
    ):
        price_nt_shift_salary(_technical(), _shift(**change))


def test_shift_salary_rechecks_copied_roster() -> None:
    """A copied roster cannot bypass the rule or the contract cap."""
    req = _shift()
    for change in (
        {"weekly_role_minutes": 2205},
        {"shiftworker": False},
        {"evidence": " "},
    ):
        edited = req.model_copy(update={"roster": req.roster.model_copy(update=change)})
        with pytest.raises(ValueError, match=r"shift|roster|blank|minutes"):
            price_nt_shift_salary(_technical(), edited)
