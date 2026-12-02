# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Verify the SA contact thresholds and exact CLI additions."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from typing import Literal
from zoneinfo import ZoneInfo
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.sa_remote_contact import (
    SaRemoteContactRequest,
    TelephoneCall,
    price_sa_remote_contacts,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.started_units import ExposureInterval
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import SaRemoteContactRun, main
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote
from tests.test_unit_quotes_cli import inputs

_DAY = date(2022, 8, 15)
_AGREEMENT_SHA256 = "13912dc0b0198c72e8a91420ca058abac4dd547a608b220b0417ecea65b8c530"


def _rates(
    amount: str = "19.24",
    ends_on: date = date(2022, 9, 1),
) -> UnitQuoteRelease:
    agreement_id = "sa-health-salaried-medical-officers-agreement-2022"
    scope = {
        "jurisdiction": "SA",
        "effective_from": date(2022, 2, 2),
        "verified_through": date(2022, 9, 1),
    }
    agreement = source(source_id=agreement_id, sha256=_AGREEMENT_SHA256, **scope)
    return UnitQuoteRelease(
        release_id="sa-remote-contact-case",
        currency="AUD",
        as_known_on=date(2026, 2, 1),
        jurisdiction="SA",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(**scope), agreement)),
        quotes=(
            quote(
                quote_id="hourly-basis",
                component="consultant-hourly-basis",
                unit="hour",
                amount=Decimal(120),
                starts_on=_DAY,
                ends_on=ends_on,
                citation="Fictional reviewed rate",
            ),
            quote(
                quote_id="schedule-4.1",
                component="schedule-4.1",
                unit="hour",
                amount=Decimal(amount),
                starts_on=_DAY,
                ends_on=ends_on,
                source_id=agreement_id,
                source_sha256=_AGREEMENT_SHA256,
                citation="Schedule 4.1, Consultant step 1 to 4 or Senior step 5 to 9",
            ),
        ),
    )


def _request(
    roster_kind: Literal["remote_call", "immediate_call"] = "remote_call",
) -> SaRemoteContactRequest:
    start = datetime(2022, 8, 15, 18, tzinfo=ZoneInfo("Australia/Adelaide"))
    first = start + timedelta(hours=2)
    second = start + timedelta(hours=7)
    return SaRemoteContactRequest(
        period_id="fictional-overnight-roster",
        starts_at=start,
        ends_at=start + timedelta(hours=8),
        roster_kind=roster_kind,
        eligibility_verified=True,
        history_complete=True,
        hourly_basis_quote_id="hourly-basis",
        schedule_4_1_quote_id="schedule-4.1",
        quantity_kind="analyst_assumption",
        basis="Declared eligible contacts and separate at-home work intervals",
        calls=tuple(
            TelephoneCall(
                call_id=f"call-{index}",
                received_at=start + timedelta(minutes=15 * index),
                led_to_recall=index == 1,
            )
            for index in range(5)
        ),
        telemedicine=(
            ExposureInterval(
                interval_id="first",
                starts_at=first,
                ends_at=first + timedelta(minutes=10),
            ),
            ExposureInterval(
                interval_id="second",
                starts_at=second,
                ends_at=second + timedelta(minutes=20),
            ),
        ),
    )


@pytest.mark.parametrize(
    ("roster_kind", "supplement", "expected"),
    [
        ("remote_call", "19.24", Fraction("59.43")),
        ("immediate_call", "32.07", Fraction("69.0525")),
    ],
)
def test_contact_cli_prices_all_eligible_telemedicine_and_the_fourth_call(
    tmp_path: Path,
    roster_kind: Literal["remote_call", "immediate_call"],
    supplement: str,
    expected: Fraction,
) -> None:
    """Preserve actual and payable time, both hourly quotes and input identity."""
    case = _request(roster_kind)
    rates = _rates(supplement)
    request = case.model_dump_json()
    argv, output = inputs(tmp_path, request, rates)
    assert_that(main(argv) == 0)
    run = TypeAdapter(SaRemoteContactRun).validate_json(output.read_bytes())
    assert_that(run.mode == "sa_remote_contact")
    assert_that(run.request_sha256 == sha256(request.encode()).hexdigest())
    result = run.result
    assert_that(result.request == case)
    assert_that(result.rule_id == "sa_smoea_2022_clause_40_v1")
    assert_that((result.qualifying_calls, result.payable_calls) == (4, 1))
    assert_that(result.worked_telemedicine_hours == Fraction(1, 2))
    assert_that(result.payable_telemedicine_hours == Fraction(1, 2))
    assert_that(result.additions.total == expected)
    assert_that(
        tuple(row.quantity.quantity for row in result.additions.rows)
        == (Fraction(1, 8), Fraction(1, 4), Fraction(1, 4), Fraction(1, 2)),
    )


def test_subthreshold_contacts_price_zero_with_observed_time_retained() -> None:
    """A recall-leading call does not use one of the three free contacts."""
    case = _request()
    result = price_sa_remote_contacts(
        _rates(),
        case.model_copy(
            update={"calls": case.calls[:4], "telemedicine": case.telemedicine[:1]},
        ),
    )
    assert_that((result.qualifying_calls, result.payable_calls) == (3, 0))
    assert_that(result.worked_telemedicine_hours == Fraction(1, 6))
    assert_that(result.payable_telemedicine_hours == result.additions.total == 0)


def test_contact_scope_rejects_incomplete_or_overlapping_work() -> None:
    """Incomplete records and duplicate durations cannot be priced."""
    case = _request()
    with pytest.raises(ValueError, match="complete history"):
        price_sa_remote_contacts(
            _rates(),
            case.model_copy(update={"history_complete": False}),
        )
    overlapping = case.telemedicine[0].model_copy(update={"interval_id": "other"})
    with pytest.raises(ValueError, match="disjoint intervals"):
        price_sa_remote_contacts(
            _rates(),
            case.model_copy(update={"telemedicine": (*case.telemedicine, overlapping)}),
        )


def test_contact_pricing_requires_a_qualified_paid_band_and_rate_span() -> None:
    """Reject implicit rounding, a different schedule row and a crossed rate."""
    case = _request()
    first, second = case.telemedicine
    later = second.model_copy(update={"ends_at": second.ends_at + timedelta(minutes=1)})
    with pytest.raises(ValueError, match="reviewed allocation"):
        price_sa_remote_contacts(
            _rates(),
            case.model_copy(update={"telemedicine": (first, later)}),
        )
    with pytest.raises(ValueError, match=r"applicable Schedule 4\.1 rate"):
        price_sa_remote_contacts(_rates("25.65"), case)
    with pytest.raises(ValueError, match="quote changes during the roster"):
        price_sa_remote_contacts(_rates(ends_on=date(2022, 8, 16)), case)
