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
