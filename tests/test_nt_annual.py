# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise NT annual rules with fictional scope and independently quoted prices."""

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from pydantic import TypeAdapter, ValidationError

from microcosting_healthworkforce.nt_annual import NTAnnualRequest, price_nt_annual
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import NTAnnualRun, main
from tests.checks import assert_that
from tests.test_unit_quotes import quote

if TYPE_CHECKING:
    from microcosting_healthworkforce.source_registry import SourceRecord

_RULE = "nt-general-2025-2029-schedule-11"
_PRICES = "nt-allowances-determination-reissued-held"
_DAY = date(2026, 12, 18)
_POWER = "electricity-basic-special"
_UPPER = "development-upper"
_TRAINING: dict[str, object] = {
    "kind": "development",
    "service_months_at_january_1": 36,
    "contracted_share": "1/2",
    "other_approved": "110",
    "conference_airfare": "900",
    "sole_claim": True,
    "approval_evidence": "One approved claim with attendance and receipts",
}
_DWELLING: dict[str, object] = {
    "kind": "electricity",
    "category": "special",
    "basis": "basic",
    "meter_and_charges_verified": True,
    "contracted_hours": "38",
    "full_time_hours": "76",
    "nonservice_unpaid_hours": "19",
    "periods_per_year": "313/12",
    "divisor_evidence": "Fictional divisor",
}
_PRESERVED: dict[str, object] = {
    "kind": "preserved",
    "commenced_on": "1987-08-01",
    "continuous_receipt_since_2018_05_29": True,
    "recognised_dependant": True,
    "annual_review_evidence": "Fictional annual assessment",
}


def _request(case: dict[str, object], **updates: object) -> NTAnnualRequest:
    payload = {
        "mode": "nt_annual",
        "as_of": "2026-11-15",
        "eligibility_evidence": "Fictional reviewed case",
        "no_agency_override": True,
        "case": case,
        **updates,
    }
    return NTAnnualRequest.model_validate_json(json.dumps(payload))


def _release(*keys: str, **changes: object) -> UnitQuoteRelease:
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    records: list[SourceRecord] = []
    for name, identity in (("nt-public-role", _RULE), ("public-sector", _PRICES)):
        catalogue = SourceRegistry.model_validate_json(
            (root / f"workforce-{name}-sources.json").read_bytes(),
        )
        held = next(s for s in catalogue.records if s.source_id == identity)
        records.append(
            held.model_copy(
                update={
                    "employers": ("Synthetic",),
                    "classifications": ("Fictional role",),
                    "applicability": "verified",
                    "verified_through": date(2027, 1, 1),
                    **(changes if identity == _RULE else {}),
                },
            ),
        )
    prices = {
        _POWER: 863,
        "electricity-dependant-after-hours-special": 1079,
        "development-lower": 1000,
        _UPPER: 2000,
        "preserved-nta": 960,
    }
    return UnitQuoteRelease(
        release_id="example",
        currency="AUD",
        as_known_on=_DAY,
        jurisdiction="NT",
        employer="Synthetic",
        classification="Fictional role",
        sources=SourceRegistry(records=tuple(records)),
        quotes=tuple(
            quote(
                quote_id=k,
                component=f"nt-2026-{k}",
                unit="year",
                amount=Decimal(prices[k]),
                source_id=_PRICES,
                source_sha256=records[-1].sha256,
                starts_on=date(2026, 4, 9),
                known_from=_DAY,
            )
            for k in keys
        ),
    )


def test_power_period_and_band() -> None:
    """Use one alternative and exclude non-service leave from the paid share."""
    other = "electricity-dependant-after-hours-special"
    release = _release(_POWER, other)
    result = price_nt_annual(release, _request(_DWELLING))
    assert_that(result.quote.quote_id == _POWER)
    assert_that(result.payment == Fraction(863 * 3, 313))
    for basis in ("dependant", "shiftworker", "after_hours"):
        changed = price_nt_annual(release, _request(dict(_DWELLING, basis=basis)))
        assert_that(changed.quote.quote_id == other)
    zero = price_nt_annual(
        release,
        _request(dict(_DWELLING, nonservice_unpaid_hours="38")),
    )
    assert_that(zero.payment == 0)
    with pytest.raises(ValueError, match="annual quote"):
        price_nt_annual(_release(other), _request(_DWELLING))
    with pytest.raises(ValueError, match="verified source"):
        price_nt_annual(
            _release(_POWER, verified_through=date(2026, 11, 28)),
            _request(_DWELLING),
        )


@pytest.mark.parametrize(
    ("months", "band", "ceiling"),
    [
        (6, "lower", 250),
        (11, "lower", 250),
        (12, "lower", 500),
        (35, "lower", 500),
        (36, "upper", 1000),
    ],
)
def test_one_development_claim(months: int, band: str, ceiling: int) -> None:
    """Service at 1 January and reviewed part-time hours both affect the cap."""
    candidate = _request(dict(_TRAINING, service_months_at_january_1=months))
    result = price_nt_annual(_release(f"development-{band}"), candidate)
    if result.claim is None or result.payment is None:
        pytest.fail("Missing annual reimbursement ledger")
    assert_that(result.claim.period.cap == ceiling)
    assert_that(result.payment == 110 + Fraction(ceiling, 2))
    assert_that(result.claim.rows[1].remaining == ceiling - result.payment)


def test_preserved_is_a_reference_only() -> None:
    """Cannot restart eligibility or assign a payroll period automatically."""
    result = price_nt_annual(_release("preserved-nta"), _request(_PRESERVED))
    assert_that(result.quote.amount == Decimal(960) and result.payment is None)
    assert_that(result.claim is None)


@pytest.mark.parametrize(
    "case",
    [
        dict(_PRESERVED, commenced_on="1987-07-31"),
        dict(_PRESERVED, commenced_on="2018-05-30"),
        dict(_PRESERVED, continuous_receipt_since_2018_05_29=False),
        dict(_PRESERVED, recognised_dependant=False),
        dict(_TRAINING, service_months_at_january_1=5),
        dict(_TRAINING, sole_claim=False),
        dict(_TRAINING, sole_claim=1),
        dict(_TRAINING, contracted_share="5/4"),
        dict(_DWELLING, nonservice_unpaid_hours="39"),
        dict(_DWELLING, full_time_hours="30"),
        dict(_DWELLING, meter_and_charges_verified=False),
        dict(_DWELLING, periods_per_year="0"),
    ],
)
def test_inapplicable_annual_case(case: dict[str, object]) -> None:
    """Do not infer missing eligibility or guess a payroll basis."""
    with pytest.raises(ValidationError):
        _request(case)


def test_two_edition_scope_and_dates() -> None:
    """Guard even edited inputs, dates and separate agreement scope."""
    release = _release(_UPPER)
    req = _request(_TRAINING)
    for invalid in (
        {"applicability": "unresolved"},
        {"sha256": "f" * 64},
        {"authority": "secondary"},
    ):
        with pytest.raises(ValueError, match=r"source|edition"):
            price_nt_annual(_release(_UPPER, **invalid), req)
    with pytest.raises(ValidationError, match="no_agency_override"):
        price_nt_annual(release, req.model_copy(update={"no_agency_override": False}))
    for day in ("2026-04-08", "2027-01-01"):
        with pytest.raises(ValueError, match="reissue window"):
            price_nt_annual(release, _request(_TRAINING, as_of=day))
    with pytest.raises(ValueError, match="reissue window"):
        price_nt_annual(release, _request(_DWELLING, as_of="2026-12-25"))
    with pytest.raises(ValueError, match="annual quote"):
        price_nt_annual(release, _request(_PRESERVED))


def test_wrong_published_amount() -> None:
    """An accepted flag alone cannot validate an amount."""
    release = _release(_UPPER)
    wrong = release.quotes[0].model_copy(update={"amount": Decimal("1199.99")})
    with pytest.raises(ValueError, match="annual quote"):
        price_nt_annual(
            release.model_copy(update={"quotes": (wrong,)}),
            _request(_TRAINING),
        )


def test_cli_annual_outlay(tmp_path: Path) -> None:
    """Preserve the request and both source identities, charging only the expense."""
    release = _release(_UPPER)
    request = _request(dict(_TRAINING, conference_airfare="10"))
    data = tmp_path / "prices.json"
    case = tmp_path / "case.json"
    output = tmp_path / "result.json"
    data.write_text(release.model_dump_json())
    case.write_text(request.model_dump_json())
    assert_that(
        main(["--release", str(data), "--request", str(case), "--output", str(output)])
        == 0,
    )
    run = TypeAdapter(NTAnnualRun).validate_json(output.read_bytes())
    assert_that(run.result.request == request and run.result.payment == Fraction(120))
    assert_that(
        run.result.agreement.source_id == _RULE
        and run.result.quote.source_id == _PRICES,
    )


_RECREATION: dict[str, object] = {
    "kind": "recreation",
    "prior_leave_value": "4000",
    "accrual_evidence": "Fictional 2025 accrual including salary allowances",
    "shiftworker": False,
    "shift_penalties": None,
}


def _january_release() -> UnitQuoteRelease:
    path = (
        Path(__file__).resolve().parents[1]
        / "conductor/reviews/workforce-nt-recreation-sources.json"
    )
    register = SourceRegistry.model_validate_json(path.read_bytes())
    for entry in register.records:
        assert_that(entry.applicability == "unresolved")
    day = date(2026, 1, 1)
    end = date(2026, 1, 2)
    records = tuple(
        r.model_copy(
            update={
                "applicability": "verified",
                "employers": ("Synthetic",),
                "classifications": ("Fictional role",),
                "verified_through": end,
                "effective_from": r.effective_from or day,
            },
        )
        for r in register.records
    )
    ceiling = quote(
        component="nt-2026-recreation-loading",
        unit="year",
        amount=Decimal(1811),
        source_id=records[1].source_id,
        source_sha256=records[1].sha256,
        citation="A85005414W, May 2025",
        starts_on=day,
        ends_on=end,
        known_from=_DAY,
    )
    return UnitQuoteRelease(
        release_id="fictional-january",
        currency="AUD",
        as_known_on=_DAY,
        jurisdiction="NT",
        employer="Synthetic",
        classification="Fictional role",
        sources=SourceRegistry(records=records),
        quotes=(ceiling,),
    )


@pytest.mark.parametrize(
    ("value", "penalties", "expected"),
    [
        ("0", None, "0"),
        ("1/3", None, "7/120"),
        ("12000", None, "1811"),
        ("4000", "1800", "700"),
        ("4000", "1811", "700"),
        ("4000", "1811.01", "181101/100"),
    ],
)
def test_january_entitlement(value: str, penalties: str | None, expected: str) -> None:
    """Substitute shift penalties only above the maximum, never stack them."""
    case = dict(
        _RECREATION,
        prior_leave_value=value,
        shiftworker=penalties is not None,
        shift_penalties=penalties,
    )
    result = price_nt_annual(_january_release(), _request(case, as_of="2026-01-01"))
    assert_that(result.loading_entitlement == Fraction(expected))
    assert_that(result.payment is None and result.claim is None)
    assert_that(result.agreement.source_id == "nt-general-ae515498-loading")


def test_january_scope() -> None:
    """No successor backfill, incomplete shift record or reissued flat rate."""
    for override in (
        {"shiftworker": True},
        {"shift_penalties": "1"},
        {"shiftworker": 0},
        {"prior_leave_value": "-1"},
        {"accrual_evidence": " "},
    ):
        with pytest.raises(ValidationError):
            _request({**_RECREATION, **override}, as_of="2026-01-01")
    request = _request(_RECREATION, as_of="2026-01-01")
    release = _january_release()
    for day in ("2025-01-01", "2026-01-02", "2026-04-09", "2027-01-01"):
        with pytest.raises(ValueError, match="1 January"):
            price_nt_annual(release, _request(_RECREATION, as_of=day))
    with pytest.raises(ValueError, match="source coverage"):
        price_nt_annual(_release(_UPPER), request)
    agreement, benchmark = release.sources.records
    for changes in (
        {"verified_through": date(2026, 1, 1)},
        {"sha256": "f" * 64},
        {"applicability": "unresolved"},
    ):
        records = (agreement.model_copy(update=changes), benchmark)
        altered = release.model_copy(
            update={"sources": SourceRegistry(records=records)},
        )
        with pytest.raises(ValueError, match=r"coverage|edition"):
            price_nt_annual(altered, request)
    bad = release.quotes[0].model_copy(update={"amount": Decimal("2200.70")})
    with pytest.raises(ValueError, match="annual quote"):
        price_nt_annual(release.model_copy(update={"quotes": (bad,)}), request)


_AHP = "nt-ahp-2025-2029-approved-agreement"
_LANGUAGE: dict[str, object] = {
    "kind": "community_language",
    "authority": "general_direction",
    "tier": "base",
    "service": "additional_communication",
    "eligible_from": "2026-04-10",
    "review_before": "2027-01-01",
    "competence_expires_before": "2026-12-31",
    "language_and_duties_verified": True,
    "commencement_eligibility_verified": True,
    "decision_evidence": "Fictional current direction, assessment and tier",
    "calendar": {
        "calendar_id": "NT",
        "complete": True,
        "boundaries": [
            "2026-07-30T00:00:00+09:30",
            "2026-08-13T00:00:00+09:30",
            "2026-08-27T00:00:00+09:30",
        ],
    },
}


def _scheduled_release(
    identity: str,
    component: str,
    prices: tuple[int, int],
    grade: str,
) -> UnitQuoteRelease:
    """Bind two synthetic accepted quotes to the selected primary source."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    name = "nt-public-role" if identity == _RULE else "public-sector"
    registry = SourceRegistry.model_validate_json(
        (root / f"workforce-{name}-sources.json").read_bytes(),
    )
    record = next(s for s in registry.records if s.source_id == identity)
    assert_that(record.applicability == "unresolved")
    reviewed = record.model_copy(
        update={
            "employers": ("Synthetic",),
            "classifications": (grade,),
            "applicability": "verified",
            "verified_through": date(2027, 1, 1),
        },
    )
    start = date(2026, 4, 10)
    change = date(2026, 8, 13)
    return UnitQuoteRelease(
        release_id="fictional-annual",
        currency="AUD",
        as_known_on=_DAY,
        jurisdiction="NT",
        employer="Synthetic",
        classification=grade,
        sources=SourceRegistry(records=(reviewed,)),
        quotes=tuple(
            quote(
                quote_id=str(amount),
                component=component,
                unit="year",
                amount=Decimal(amount),
                source_id=identity,
                source_sha256=record.sha256,
                starts_on=left,
                ends_on=right,
                known_from=_DAY,
            )
            for amount, left, right in [
                (prices[0], start, change),
                (prices[1], change, date(2027, 1, 1)),
            ]
        ),
    )


def _language_release(identity: str, tier: str) -> UnitQuoteRelease:
    prices = (1545, 1591) if tier == "base" else (2472, 2546)
    return _scheduled_release(
        identity,
        f"nt-2026-language-{tier}",
        prices,
        "Fictional role",
    )


@pytest.mark.parametrize(("identity", "tier"), [(_RULE, "base"), (_AHP, "high")])
def test_language_reference_at_change(identity: str, tier: str) -> None:
    """Retain the annual quote on both sides of the reviewed boundary."""
    case = dict(_LANGUAGE, tier=tier)
    if identity == _AHP:
        case.update(
            authority="practitioner_approval",
            calendar=None,
            service="paid_leave_would_receive",
        )
    release = _language_release(identity, tier)
    for i, day in enumerate(("2026-08-12", "2026-08-13")):
        result = price_nt_annual(release, _request(case, as_of=day))
        assert_that(result.quote == release.quotes[i] and result.payment is None)
        assert_that(result.agreement.source_id == identity and result.claim is None)


def test_language_requires_current_decision_and_correct_edition() -> None:
    """Expired, wrong-scope, conflicting and pending cases need review."""
    release = _language_release(_RULE, "base")
    for change in (
        {"review_before": "2026-11-15"},
        {"eligible_from": "2026-11-16"},
        {"competence_expires_before": "2026-11-15"},
    ):
        with pytest.raises(ValueError, match="current"):
            price_nt_annual(release, _request(_LANGUAGE | change))
    for change in (
        {"language_and_duties_verified": False},
        {"commencement_eligibility_verified": False},
        {"service": "required_skill"},
        {"decision_evidence": " "},
        {"calendar": None},
        {"authority": "practitioner_approval"},
    ):
        with pytest.raises(ValidationError):
            _request(_LANGUAGE | change)
    with pytest.raises(ValueError, match="verified source"):
        price_nt_annual(_language_release(_AHP, "base"), _request(_LANGUAGE))
    with pytest.raises(ValueError, match="annual quote"):
        price_nt_annual(_language_release(_RULE, "high"), _request(_LANGUAGE))
    conflict = dict(
        _LANGUAGE,
        calendar={
            "calendar_id": "different",
            "complete": True,
            "boundaries": ["2026-08-10T00:00:00+09:30", "2026-08-24T00:00:00+09:30"],
        },
    )
    with pytest.raises(ValueError, match="printed"):
        price_nt_annual(release, _request(conflict))
    combined = release.quotes[1].model_copy(
        update={"starts_on": release.quotes[0].starts_on},
    )
    with pytest.raises(ValueError, match="Split"):
        price_nt_annual(
            release.model_copy(update={"quotes": (combined,)}),
            _request(_LANGUAGE),
        )


_DUTY: dict[str, object] = {
    "calendar": _LANGUAGE["calendar"],
    "health_and_union_coverage_verified": True,
    "commencement_eligibility_verified": True,
    "full_time_duties_whole_period_verified": True,
}
_SONOGRAPHER = dict(
    _DUTY,
    kind="sonographer",
    point=5,
    minimum_p2_point=5,
    point_evidence="Fictional placement and reviewed reading of fifth increment",
)
_MORTUARY = dict(
    _DUTY,
    kind="post_mortem_assistant",
    qualification="specified_diploma",
    qualification_evidence="Fictional diploma check",
    non_lump_income_verified=True,
)


def _skills_release(grade: str = "P2") -> UnitQuoteRelease:
    skills = _scheduled_release(_RULE, "nt-2026-sonographer", (6966, 7175), grade)
    salary = _scheduled_release(_RULE, "P2.5", (106833, 110038), grade)
    return skills.model_copy(update={"quotes": skills.quotes + salary.quotes})


def test_sonographer_counts_skill_once() -> None:
    """Compare two whole payroll periods against independent annual totals."""
    release = _skills_release()
    for day, annual, increment in [
        ("2026-07-30", 113799, 6966),
        ("2026-08-13", 117213, 7175),
    ]:
        result = price_nt_annual(release, _request(_SONOGRAPHER, as_of=day))
        assert_that(result.payment == Fraction(increment * 12, 313))
        salary = result.salary
        if salary is None:
            pytest.fail("Missing salary including skills")
        assert_that(salary.base.component == "P2.5")
        assert_that(salary.annual == annual)
        assert_that(salary.fortnight == Fraction(annual * 12, 313))


def test_sonographer_requires_reviewed_placement_and_price() -> None:
    """Neither a high allowance nor an accepted quote can repair a wrong point."""
    release = _skills_release()
    request = _request(_SONOGRAPHER, as_of="2026-08-13")
    for change in ({"minimum_p2_point": 6}, {"point": 4}, {"point": 7}):
        with pytest.raises(ValueError, match="point"):
            price_nt_annual(
                release,
                _request(_SONOGRAPHER | change, as_of="2026-08-13"),
            )
    with pytest.raises(ValueError, match="point"):
        price_nt_annual(_skills_release("P1"), request)
    for change in (
        {"component": "P2.6"},
        {"amount": Decimal(106833)},
        {"ends_on": date(2026, 8, 26)},
        {"unit": "fortnight"},
    ):
        base = release.quotes[-1].model_copy(update=change)
        with pytest.raises(ValueError, match="annual quote"):
            price_nt_annual(
                release.model_copy(update={"quotes": (*release.quotes[:-1], base)}),
                request,
            )
    for change in (
        {"minimum_p2_point": 4},
        {"minimum_p2_point": 5.0},
        {"point_evidence": " "},
        {"health_and_union_coverage_verified": 1},
        {"commencement_eligibility_verified": False},
    ):
        with pytest.raises(ValidationError):
            _request(_SONOGRAPHER | change)


def test_mortuary_qualification_and_period() -> None:
    """Keep the annual diploma allowance separate from per-examination events."""
    release = _scheduled_release(
        _RULE,
        "nt-2026-post-mortem-assistant",
        (561, 578),
        "PH4",
    )
    for day, qualification, annual in [
        ("2026-07-30", "specified_diploma", 561),
        ("2026-08-13", "commissioner_equivalent", 578),
    ]:
        case = dict(_MORTUARY, qualification=qualification)
        result = price_nt_annual(release, _request(case, as_of=day))
        assert_that(result.payment == Fraction(annual * 12, 313))
        assert_that(result.salary is None and result.claim is None)
    for change in (
        {"qualification": "unreviewed"},
        {"qualification_evidence": " "},
        {"non_lump_income_verified": False},
        {"full_time_duties_whole_period_verified": False},
    ):
        with pytest.raises(ValidationError):
            _request(_MORTUARY | change)
    for day in ("2026-07-31", "2026-08-27", "2026-12-24"):
        with pytest.raises(ValueError, match="fortnight"):
            price_nt_annual(release, _request(_MORTUARY, as_of=day))
    with pytest.raises(ValueError, match="Schedule 3"):
        price_nt_annual(
            _scheduled_release(
                _RULE,
                "nt-2026-post-mortem-assistant",
                (561, 578),
                "AO3",
            ),
            _request(_MORTUARY, as_of="2026-08-13"),
        )


def test_sonographer_requires_complete_fortnights_and_split_prices() -> None:
    """The printed August change alone cannot validate a disconnected July date."""
    bad_calendar = {
        "calendar_id": "NT",
        "complete": True,
        "boundaries": [
            "2026-07-02T00:00:00+09:30",
            "2026-07-16T00:00:00+09:30",
            "2026-08-13T00:00:00+09:30",
            "2026-08-27T00:00:00+09:30",
        ],
    }
    release = _skills_release()
    with pytest.raises(ValueError, match="fortnight"):
        price_nt_annual(
            release,
            _request(dict(_SONOGRAPHER, calendar=bad_calendar), as_of="2026-07-02"),
        )
    allowance, base = release.quotes[1::2]
    for role in (allowance, base):
        spanning = role.model_copy(update={"starts_on": date(2026, 7, 30)})
        other = base if role == allowance else allowance
        with pytest.raises(ValueError, match="Split"):
            price_nt_annual(
                release.model_copy(update={"quotes": (spanning, other)}),
                _request(_SONOGRAPHER, as_of="2026-08-13"),
            )
