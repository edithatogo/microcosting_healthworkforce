# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise Schedule 3 occurrence counts with fictional review records."""

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from microcosting_healthworkforce.nt_health import (
    NTHealthEventsRequest,
    price_nt_health_events,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import UnitQuoteRun, main
from tests.checks import assert_that
from tests.test_unit_quotes import quote
from tests.test_unit_quotes_cli import inputs

_BODY: dict[str, object] = {
    "kind": "body",
    "day": "2026-08-12",
    "body_key": "b1",
    "role": "post_mortem_assistant",
    "required_handling_verified": True,
    "pathologist_determination": "Fictional qualifying determination",
    "payment_approved": True,
}
_EXAM: dict[str, object] = {
    "kind": "post_mortem",
    "day": "2026-08-13",
    "examination_key": "x1",
    "preparation": "before_examination",
    "required_preparation_verified": True,
    "non_assistant_verified": True,
    "cross_reference_review": "Fictional rate 8.7(a), conditions 8.8(a)",
}
_SHIFT: dict[str, object] = {
    "kind": "security_shift",
    "day": "2026-08-13",
    "shift_key": "s1",
    "agency_orderly_verified": True,
    "required_security_unit_contact_verified": True,
}
_WINDOW: dict[str, object] = {
    "kind": "window_cleaning",
    "day": "2026-08-12",
    "exterior_multistorey_cleaner_verified": True,
    "access": "scaffold",
}
_RATES = (
    ("body", "body", "44.00", "45.30"),
    ("post-mortem", "post_mortem", "17.30", "17.80"),
    ("security-shift", "shift", "6.63", "6.83"),
    ("window-cleaning", "day", "7.70", "7.93"),
    ("leading-2-to-10", "week", "46.90", "48.30"),
    ("leading-over-10", "week", "70.00", "72.10"),
    ("toxic", "week", "10.40", "10.70"),
    ("high-cleaning", "hour", "0.56", "0.58"),
    ("high-cleaning-extra", "hour", "0.56", "0.58"),
    ("grease-trap", "hour", "0.80", "0.82"),
    ("confined-space", "hour", "1.13", "1.16"),
    ("dirty-work", "hour", "0.80", "0.82"),
)


def _request(*events: dict[str, object], **changes: object) -> str:
    payload: dict[str, object] = {
        "mode": "nt_health_events",
        "employee_key": "worker1",
        "calendar": {
            "calendar_id": "NT",
            "complete": True,
            "boundaries": [
                "2026-07-30T00:00:00+09:30",
                "2026-08-13T00:00:00+09:30",
                "2026-08-27T00:00:00+09:30",
            ],
        },
        "health_and_union_coverage_verified": True,
        "commencement_eligibility_verified": True,
        "no_agency_override": True,
        "prior_quantity_ids": [],
        "quantity_kind": "analyst_assumption",
        "eligibility_evidence": "Fictional duties and prior payment check",
        "events": events,
        **changes,
    }
    return json.dumps(payload)


def _release(grade: str = "PH2") -> UnitQuoteRelease:
    path = (
        Path(__file__).resolve().parents[1]
        / "conductor/reviews/workforce-nt-public-role-sources.json"
    )
    registry = SourceRegistry.model_validate_json(path.read_bytes())
    record = next(
        s for s in registry.records if s.source_id == "nt-general-2025-2029-schedule-11"
    )
    assert_that(record.applicability == "unresolved")
    source = record.model_copy(
        update={
            "employers": ("Synthetic",),
            "classifications": (grade,),
            "applicability": "verified",
            "verified_through": date(2027, 1, 1),
        },
    )
    known = date(2026, 12, 19)
    august = date(2026, 8, 13)
    return UnitQuoteRelease(
        release_id="fictional",
        currency="AUD",
        jurisdiction="NT",
        employer="Synthetic",
        classification=grade,
        as_known_on=known,
        sources=SourceRegistry(records=(source,)),
        quotes=tuple(
            quote(
                quote_id=f"{item}-{amount}",
                component=f"nt-2026-{item}",
                amount=Decimal(amount),
                unit=unit,
                source_id=record.source_id,
                source_sha256=record.sha256,
                known_from=known,
                starts_on=start,
                ends_on=end,
            )
            for item, unit, old, new in _RATES
            for amount, start, end in (
                (old, date(2026, 2, 6), august),
                (new, august, date(2027, 1, 1)),
            )
        ),
    )


def test_dated_units_cli(tmp_path: Path) -> None:
    """Price one employee's reviewed duties before and after the printed change."""
    payload = _request(dict(_BODY, role="orderly"), _SHIFT, _EXAM, _WINDOW)
    release = _release()
    args, out = inputs(tmp_path, payload, release)
    assert_that(main(args) == 0)
    run = TypeAdapter(UnitQuoteRun).validate_json(out.read_bytes())
    assert_that(run.mode == "nt_health_events" and run.as_of is None)
    result = price_nt_health_events(
        release,
        NTHealthEventsRequest.model_validate_json(payload),
    )
    assert_that(run.result == result)
    assert_that(
        [r.cost for r in result.rows]
        == [Fraction(n, 100) for n in (4400, 683, 1780, 770)],
    )
    assert_that(result.total == Fraction(7633, 100))
    assert_that(
        [r.quantity.quantity_id for r in result.rows]
        == [
            "worker1:body:b1",
            "worker1:shift:s1",
            "worker1:post_mortem:x1",
            "worker1:day:2026-08-12",
        ],
    )


@pytest.mark.parametrize("item", [_BODY, _SHIFT, _EXAM, _WINDOW])
def test_duplicate_or_previous_payment(item: dict[str, object]) -> None:
    """A new date, task or price does not give the same occurrence a fresh key."""
    release = _release()
    changed = dict(item)
    if item != _WINDOW:
        changed.update(day="2026-08-14")
    if item == _EXAM:
        changed.update(preparation="burial_after_examination")
    if item == _BODY:
        changed.update(role="clinical_photographer")
    one = price_nt_health_events(
        release,
        NTHealthEventsRequest.model_validate_json(_request(item)),
    )
    key = one.rows[0].quantity.quantity_id
    for raw in (_request(item, changed), _request(changed, prior_quantity_ids=[key])):
        with pytest.raises(ValueError, match="already counted"):
            price_nt_health_events(
                release,
                NTHealthEventsRequest.model_validate_json(raw),
            )


def test_review_and_unit_boundaries() -> None:
    """No assumed entitlement, general cleaning, per-year or prior-rate fallback."""
    for item in (
        dict(_BODY, role="unlisted"),
        dict(_BODY, pathologist_determination=" "),
        dict(_BODY, payment_approved=1),
        dict(_BODY, body_key=" b1"),
        dict(_EXAM, non_assistant_verified=False),
        dict(_EXAM, cross_reference_review=""),
        dict(_SHIFT, required_security_unit_contact_verified=False),
        dict(_WINDOW, access="inside"),
        dict(_WINDOW, day="2026-02-05"),
        dict(_WINDOW, day="2027-01-01"),
    ):
        with pytest.raises(ValidationError):
            NTHealthEventsRequest.model_validate_json(_request(item))
    request = NTHealthEventsRequest.model_validate_json(_request(_SHIFT))
    with pytest.raises(ValueError, match="PH2"):
        price_nt_health_events(_release("PH3"), request)
    release = _release()
    request = NTHealthEventsRequest.model_validate_json(_request(_BODY))
    for delta in (
        {"unit": "year"},
        {"amount": Decimal("45.30")},
        {"ends_on": date(2026, 8, 14)},
    ):
        altered = release.quotes[0].model_copy(update=delta)
        with pytest.raises(ValueError, match="event quote"):
            price_nt_health_events(
                release.model_copy(update={"quotes": (altered,)}),
                request,
            )


def test_reject_malformed_history_and_unreviewed_edition() -> None:
    """Refuse malformed prior keys, wrong currency and secondary evidence."""
    for key in ("worker2:body:b1", "worker1:day:2026-02-29", "worker1:body:"):
        with pytest.raises(ValidationError):
            NTHealthEventsRequest.model_validate_json(
                _request(_BODY, prior_quantity_ids=[key]),
            )
    release = _release()
    request = NTHealthEventsRequest.model_validate_json(_request(_BODY))
    source = release.sources.records[0].model_copy(update={"authority": "secondary"})
    with pytest.raises(ValueError, match="primary"):
        price_nt_health_events(
            release.model_copy(update={"sources": SourceRegistry(records=(source,))}),
            request,
        )
    with pytest.raises(ValueError, match="AUD"):
        price_nt_health_events(release.model_copy(update={"currency": "USD"}), request)


def test_keep_separate_units_and_review_label() -> None:
    """One key may identify a body and an examination without conflating units."""
    request = NTHealthEventsRequest.model_validate_json(
        _request(
            dict(_BODY, role="clinical_photographer"),
            dict(_EXAM, examination_key="b1", preparation="both"),
            prior_quantity_ids=["worker1:body:b2", "worker1:day:2026-08-12"],
        ),
    )
    result = price_nt_health_events(_release(), request)
    assert_that(result.total == Fraction(618, 10))
    assert_that(
        all(r.quantity.quantity_kind == "analyst_assumption" for r in result.rows),
    )


def _span(start: str, end: str) -> dict[str, str]:
    return {
        "starts_at": f"2026-08-13T{start}+09:30",
        "ends_at": f"2026-08-13T{end}+09:30",
    }


_GROUP: dict[str, object] = {
    "day": "2026-08-13",
    "intervals": [_span("11:00", "11:15"), _span("09:00", "09:15")],
    "grouping_evidence": "Fictional review of one complete day group",
    "single_day_group_verified": True,
}
_HEIGHT = dict(
    _GROUP,
    kind="high_cleaning",
    height_mm=9000,
    no_window_entitlement_verified=True,
)
_LEAD: dict[str, object] = {
    "day": "2026-08-13",
    "kind": "leading_hand",
    "employees": 10,
    "appointment_verified": True,
    "full_week_verified": True,
}
_TOXIC: dict[str, object] = {
    "day": "2026-08-13",
    "kind": "toxic",
    "full_week_verified": True,
    "agency_decision": "Fictional approval",
    "required_outside_normal_duties": True,
}


def _cost(*items: dict[str, object], **changes: object) -> list[Fraction]:
    request = NTHealthEventsRequest.model_validate_json(_request(*items, **changes))
    return [row.cost for row in price_nt_health_events(_release(), request).rows]


def test_reviewed_week_and_threshold() -> None:
    """Separate a reviewed PH2 leading hand week from toxic handling."""
    assert_that(_cost(_LEAD, _TOXIC) == [Fraction("48.30"), Fraction("10.70")])
    prior = dict(_LEAD, day="2026-08-06", employees=11)
    assert_that(_cost(prior, _LEAD) == [Fraction(70), Fraction("48.30")])
    with pytest.raises(ValueError, match="overlap"):
        _cost(_LEAD, dict(_LEAD, day="2026-08-19", employees=11))
    with pytest.raises(ValueError, match="overlap"):
        _cost(_TOXIC, prior_quantity_ids=["worker1:toxic:2026-08-14"])
    with pytest.raises(ValueError, match="PH2"):
        price_nt_health_events(
            _release("PH3"),
            NTHealthEventsRequest.model_validate_json(_request(_LEAD)),
        )
    for day in ("2026-08-07", "2026-12-26"):
        with pytest.raises(ValueError, match="week"):
            _cost(dict(_LEAD, day=day))
    for item in (
        dict(_LEAD, employees=1),
        dict(_LEAD, appointment_verified=False),
        dict(_TOXIC, full_week_verified=1),
        dict(_TOXIC, agency_decision=" "),
    ):
        with pytest.raises(ValidationError):
            _cost(item)


@pytest.mark.parametrize(
    ("height", "expected"),
    [(9000, [29]), (9001, [29, 29]), (18000, [29, 29]), (18001, [29, 58])],
)
def test_height_bands(height: int, expected: list[int]) -> None:
    """Round only the additional height bands, preserving the half hour."""
    assert_that(
        _cost(dict(_HEIGHT, height_mm=height)) == [Fraction(v, 100) for v in expected],
    )


def test_cleaning_exclusions() -> None:
    """Exclude a window day even when it was already billed in another run."""
    window = dict(_WINDOW, day="2026-08-13")
    for pair in [(_HEIGHT, window), (window, _HEIGHT)]:
        with pytest.raises(ValueError, match="window"):
            _cost(*pair)
    with pytest.raises(ValueError, match="window"):
        _cost(window, prior_quantity_ids=["worker1:high_cleaning:2026-08-13"])
    changes: tuple[dict[str, object], ...] = (
        {"height_mm": 8999},
        {"no_window_entitlement_verified": False},
        {"intervals": [_span("09:00", "10:00"), _span("09:59", "10:30")]},
        {"day": "2026-08-12"},
        {"intervals": []},
        {"single_day_group_verified": 0},
    )
    for change in changes:
        with pytest.raises(ValidationError):
            _cost(_HEIGHT | change)


def test_grouped_started_hours_and_exact_dirty_work() -> None:
    """Charge a started hour once per reviewed group, never per fragment."""
    grease = dict(_GROUP, kind="grease_trap", required_cleaning_verified=True)
    stove = dict(_GROUP, kind="confined_space", behind_stove_verified=True)
    dirty = dict(
        _GROUP,
        kind="dirty_work",
        agency_decision="Fictional review",
        outside_normal_duties_verified=True,
    )
    assert_that(_cost(grease) == [Fraction("0.82")])
    assert_that(_cost(stove) == [Fraction("1.16")])
    assert_that(_cost(dirty) == [Fraction("0.41")])
    assert_that(
        _cost(dict(grease, intervals=[_span("09:00", "10:00:00.000001")]))
        == [Fraction("1.64")],
    )
    with pytest.raises(ValueError, match="already counted"):
        _cost(grease, grease)


def test_week_price_and_prior_group_ids() -> None:
    """The correct start price alone cannot support an entire week."""
    release = _release()
    lead = next(q for q in release.quotes if q.amount == Decimal("48.30"))
    short = lead.model_copy(update={"ends_on": date(2026, 8, 19)})
    request = NTHealthEventsRequest.model_validate_json(_request(_LEAD))
    with pytest.raises(ValueError, match="event quote"):
        price_nt_health_events(release.model_copy(update={"quotes": (short,)}), request)
    with pytest.raises(ValueError, match="overlap"):
        _cost(
            dict(_LEAD, employees=11),
            prior_quantity_ids=["worker1:leading_hand:2026-08-13"],
        )
    with pytest.raises(ValidationError):
        _cost(_HEIGHT, prior_quantity_ids=["worker1:high_cleaning:20260813"])
    with pytest.raises(ValueError, match="already counted"):
        _cost(
            dict(_HEIGHT, height_mm=9001),
            prior_quantity_ids=["worker1:high_cleaning_extra:2026-08-13"],
        )
