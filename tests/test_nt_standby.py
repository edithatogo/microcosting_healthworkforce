# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check the two NT standby authorities with fictional appointments and prices."""

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from microcosting_healthworkforce.nt_standby import NTStandbyRequest, price_nt_standby
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import NTStandbyRun, main
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote

_GENERAL = "nt-general-2025-2029-schedule-3-health"
_AHP = "nt-ahp-2025-2029-approved-agreement"
_DAY = date(2026, 11, 16)
_NEXT = date(2026, 11, 17)


def _prices(authority: str = _GENERAL, **changes: object) -> UnitQuoteRelease:
    directory = Path(__file__).resolve().parents[1] / "conductor/reviews"
    records = SourceRegistry.model_validate_json(
        (directory / "workforce-public-sector-sources.json").read_bytes(),
    )
    agreement = next(r for r in records.records if r.source_id == authority)
    hypothetical = agreement.model_copy(
        update={
            "applicability": "verified",
            "employers": ("Synthetic employer",),
            "classifications": ("Synthetic grade",),
            "verified_through": date(2027, 1, 1),
            **changes,
        },
    )
    hourly = quote(
        quote_id="first",
        component="nt-standby-ordinary",
        unit="hour",
        amount=Decimal(40),
        starts_on=_DAY,
        ends_on=_NEXT,
    )
    return UnitQuoteRelease(
        release_id="synthetic-standby",
        currency="AUD",
        as_known_on=date(2026, 12, 1),
        jurisdiction="NT",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(jurisdiction="NT"), hypothetical)),
        quotes=(
            hourly,
            hourly.model_copy(
                update={
                    "quote_id": "second",
                    "starts_on": _NEXT,
                    "ends_on": date(2026, 11, 18),
                    "amount": Decimal(48),
                },
            ),
        ),
    )


def _period(start: str, end: str) -> dict[str, str]:
    return {"starts_at": f"2026-11-{start}+09:30", "ends_at": f"2026-11-{end}+09:30"}


def _request(**changes: object) -> NTStandbyRequest:
    return NTStandbyRequest.model_validate_json(
        json.dumps(
            {
                "mode": "nt_health_standby",
                "source_id": _GENERAL,
                "normal_start": "2026-11-16T07:00:00+09:30",
                "last_start": "2026-11-16T00:00:00Z",
                "standby": _period("16T21:00", "17T01:30"),
                "eligibility_verified": True,
                "paid_history_complete": True,
                "other_paid_periods": [],
                "quantity_kind": "analyst_assumption",
                "basis": "Fictional authorised roster with full readiness",
                "ceiling_evidence": "Fictional By-law 38 hourly review",
                **changes,
            },
        ),
    )


@pytest.mark.parametrize("authority", [_GENERAL, _AHP])
def test_nt_standby_dated_weights_and_cli(tmp_path: Path, authority: str) -> None:
    """Union other paid time before splitting hours at the window and price changes."""
    prices = _prices(authority)
    request = _request(
        source_id=authority,
        other_paid_periods=[
            _period("16T23:15", "16T23:45") | {"interval_id": "travel"},
            _period("16T21:00", "16T21:30") | {"interval_id": "overtime"},
            _period("16T20:30", "16T21:15") | {"interval_id": "overlap"},
        ],
    )
    result = price_nt_standby(prices, request)
    assert_that(
        [r.quantity.quantity for r in result.prices.rows]
        == [Fraction(21, 32), Fraction(1, 32), Fraction(3, 16)],
    )
    assert_that(
        [r.quantity.valued_on for r in result.prices.rows] == [_DAY, _DAY, _NEXT],
    )
    assert_that(result.prices.total == Fraction(73, 2))
    assert_that(result.periods[0].starts_at.isoformat() == "2026-11-16T12:00:00+00:00")
    release_path, request_path, output_path = (
        tmp_path / name for name in ("release.json", "request.json", "output.json")
    )
    release_path.write_text(prices.model_dump_json(), encoding="utf-8")
    request_path.write_text(request.model_dump_json(), encoding="utf-8")
    assert_that(
        main(
            [
                "--release",
                str(release_path),
                "--request",
                str(request_path),
                "--output",
                str(output_path),
            ],
        )
        == 0,
    )
    run = TypeAdapter(NTStandbyRun).validate_json(output_path.read_bytes())
    assert_that(run.request_sha256 == sha256(request_path.read_bytes()).hexdigest())
    assert_that(run.result == result)


def test_nt_standby_exact_boundary_and_normal_start() -> None:
    """A later normal start moves the cut and the end is exclusive."""
    case = _request(
        normal_start="2026-11-16T10:00:00+09:30",
        standby=_period("16T23:59:59.999999", "17T00:00:00.000001"),
    )
    result = price_nt_standby(_prices(), case)
    assert_that(
        [r.cost for r in result.prices.rows]
        == [Fraction(15, 3600000000), Fraction(6, 3600000000)],
    )


def test_nt_standby_fully_paid_still_checks_authority_and_coverage() -> None:
    """A zero cannot hide a missing rate, expired agreement or substituted edition."""
    case = _request(
        other_paid_periods=[_period("16T20:00", "17T02:00") | {"interval_id": "all"}],
    )
    prices = _prices()
    net = price_nt_standby(prices, case)
    assert_that(net.prices.total == 0 and net.periods == ())
    with pytest.raises(ValueError, match="edition"):
        price_nt_standby(_prices(sha256="b" * 64), case)
    with pytest.raises(ValueError, match="verified source"):
        price_nt_standby(_prices(verified_through=_NEXT), case)
    with pytest.raises(ValueError, match="verified source"):
        price_nt_standby(_prices(_AHP), case)
    with pytest.raises(ValueError, match="hourly"):
        price_nt_standby(prices.model_copy(update={"quotes": prices.quotes[:1]}), case)
    with pytest.raises(ValueError, match="AUD"):
        price_nt_standby(prices.model_copy(update={"currency": "USD"}), case)


def test_nt_standby_requires_one_reviewed_window() -> None:
    """Refuse ambiguous histories, ineligible duties and periods outside the anchor."""
    paid = _period("16T21:30", "16T22:00") | {"interval_id": "travel"}
    for changes in (
        {"normal_start": "2026-11-16T08:00"},
        {"standby": _period("16T09:29", "16T12:00")},
        {"standby": _period("16T22:00", "17T09:31")},
        {"eligibility_verified": False},
        {"paid_history_complete": False},
        {"eligibility_verified": 1},
        {"paid_history_complete": 1},
        {"ceiling_evidence": " "},
        {"other_paid_periods": [paid, paid]},
    ):
        with pytest.raises(ValidationError):
            _request(**changes)
    request = _request()
    with pytest.raises(ValidationError):
        price_nt_standby(
            _prices(),
            request.model_copy(update={"eligibility_verified": False}),
        )


def test_nt_standby_ends_at_midnight_without_next_day_rate() -> None:
    """Split at 23:30 and charge no time on the exclusive end date."""
    prices = _prices(verified_through=_NEXT)
    same_day = prices.model_copy(update={"quotes": prices.quotes[:1]})
    case = _request(standby=_period("16T22:30", "17T00:00"))
    result = price_nt_standby(same_day, case)
    assert_that([row.cost for row in result.prices.rows] == [15, Fraction(5, 2)])
    wrong = prices.quotes[0].model_copy(update={"component": "on-call"})
    with pytest.raises(ValueError, match="hourly"):
        price_nt_standby(same_day.model_copy(update={"quotes": (wrong,)}), case)
    with pytest.raises(ValueError, match="verified source"):
        price_nt_standby(_prices(applicability="unresolved"), case)
