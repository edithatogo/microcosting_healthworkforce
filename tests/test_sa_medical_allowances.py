# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""SA medical award calculation boundaries for fictional full-time appointments."""

import json
from datetime import date
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.conditions import ConditionRelease, EmploymentBasis
from microcosting_healthworkforce.conditions_cli import main
from microcosting_healthworkforce.sa_medical_allowances import (
    HigherQualification,
    Management,
    SAMedicalRequest,
    cost_sa_medical,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_conditions import condition
from tests.test_source_registry import source

_SOURCE = "sa-medical-officers-award-2026-consolidation"
_SHA = "098241eadee2fc62b660d2e3a2694348ccccc8870037c02ae9c289a5f199e667"
_SENIOR = "Senior Consultant Level 5"
_RESIDENT = "Resident Medical Officer year 6"
_START = date(2026, 7, 6)
_END = date(2026, 7, 20)
_MANAGEMENT = {
    "kind": "management",
    "band": "small-unit",
    "appointed_on": "2021-07-20",
    "clinical_and_management_evidence": "Fictional clinical and unit duties",
}
_HIGHER = {
    "kind": "qualification",
    "passed_on": "2026-06-01",
    "certified_from": "2026-07-06",
    "recognition": "pending_practical_time",
    "recognition_on": "2027-07-06",
}
_DUTY: dict[str, object] = {
    "basis": "night_and_weekend",
    "joint_decision_on": "2026-07-05",
    "service_and_review_evidence": "Fictional clinical duty review",
    "on_call_or_recall": False,
}
_REQUEST: dict[str, object] = {
    "first_period": "2026-07-06",
    "period_evidence": "Fictional Monday cycle",
    "appointment_evidence": "Fictional full-time appointment, salary and award review",
    "allowance": _MANAGEMENT,
    "continuous_duty": _DUTY,
    "work": {"as_of": "2026-07-06", "hours": "8"},
}


def _release(
    role: str = _SENIOR,
    fixed: str = "management",
    price: str = "8008",
    pay: str = "155379",
    digest: str = _SHA,
) -> ConditionRelease:
    facts = {
        "source_id": _SOURCE,
        "source_sha256": digest,
        "effective_from": _START,
        "effective_to": _END,
    }
    terms = [
        condition("salary", "salary", pay, "AUD/year"),
        condition("hours", "paid_hours", "1976", "hours/year"),
    ]
    if fixed:
        terms.append(condition(fixed, "fixed_annual", price, "AUD/year"))
    held = source(
        source_id=_SOURCE,
        sha256=digest,
        jurisdiction="SA",
        classifications=(role,),
    )
    return ConditionRelease(
        release_id="reviewed",
        jurisdiction="SA",
        employer="Synthetic employer",
        classification=role,
        as_known_at=date(2026, 12, 18),
        employment_basis=EmploymentBasis(kind="full_time", fte=Fraction(1)),
        sources=SourceRegistry(records=(held,)),
        conditions=tuple(c.model_copy(update=facts) for c in terms),
    )


def test_duty_cli(tmp_path: Path) -> None:
    """The separate fortnightly reference must not be added to exposure."""
    rates, request, output = (
        tmp_path / name for name in ("edition.json", "request.json", "result.json")
    )
    rates.write_text(_release().model_dump_json())
    request.write_text(json.dumps(_REQUEST))
    assert_that(
        main(
            [
                "--release",
                str(rates),
                "--sa-medical",
                str(request),
                "--output",
                str(output),
            ],
        )
        == 0,
    )
    data = json.loads(output.read_bytes())
    assert_that(data["request_sha256"] == sha256(request.read_bytes()).hexdigest())
    data = data["calculation"]
    assert_that(Fraction(data["result"]["exact_total"]) == Fraction(3431127, 4940))
    assert_that(Fraction(data["duty_fortnight"]) == Fraction(490161, 1565))
    assert_that(data["result"]["rows"][0]["rule"]["bases"] == ["salary", "management"])


def _case(**changes: object) -> SAMedicalRequest:
    return SAMedicalRequest.model_validate_json(json.dumps({**_REQUEST, **changes}))


def test_midnight_and_salary_only_duty() -> None:
    """Keep two local segments and only one duty instalment."""
    activity = {
        "activity_id": "night",
        "resource_id": "fictional",
        "resources": "1",
        "starts_at": "2026-07-06T20:00:00+09:30",
        "ends_at": "2026-07-07T04:00:00+09:30",
    }
    timed = cost_sa_medical(_release(), _case(work=activity))
    static = cost_sa_medical(_release(), _case())
    assert_that(timed.result.exact_total == static.result.exact_total)
    assert_that(timed.duty_fortnight == static.duty_fortnight)
    assert_that([r.day for r in timed.result.rows] == [_START, date(2026, 7, 7)])
    consultant = _release("Consultant Level 1", fixed="", pay="134255")
    alone = cost_sa_medical(consultant, _case(allowance=None))
    assert_that(alone.duty_fortnight == Fraction(134255 * 3, 1565))
    assert_that(alone.result.rows[0].rule.bases == ("salary",))
    with pytest.raises(ValueError, match="one medical appointment"):
        cost_sa_medical(_release(), _case(work=dict(activity, resources="2")))
    with pytest.raises(ValueError, match="cover the date"):
        cost_sa_medical(
            _release(),
            _case(work=dict(activity, ends_at="2026-07-20T01:00:00+09:30")),
        )


def test_qualification_dates_and_thresholds() -> None:
    """Check both qualifying salary categories, recognition and certified work."""
    resident = _release(_RESIDENT, "qualification", "5014", "96592")
    case = _case(allowance=_HIGHER, continuous_duty=None)
    outcome = cost_sa_medical(resident, case)
    assert_that(outcome.result.exact_total == Fraction(96592 + 5014, 247))
    assert_that(outcome.duty_fortnight is None and not outcome.result.rows)
    granted = dict(_HIGHER, recognition="granted", recognition_on="2026-06-30")
    registrar = _release("Registrar year 3", "qualification", "5014", "99788")
    result = cost_sa_medical(registrar, _case(allowance=granted, continuous_duty=None))
    assert_that(result.result.exact_total == Fraction(99788 + 5014, 247))
    for role, price in (
        (_RESIDENT, "96591.99"),
        ("Registrar year 3", "99787"),
        ("Senior Registrar first year after specialist qualification", "110353"),
    ):
        with pytest.raises(ValueError, match="Classification"):
            cost_sa_medical(_release(role, "qualification", "5014", price), case)
    for invalid in (
        dict(_HIGHER, passed_on="2026-07-07"),
        dict(_HIGHER, certified_from="2026-07-07"),
        dict(_HIGHER, recognition_on="2027-07-07"),
        dict(_HIGHER, recognition_on="2026-07-19"),
        dict(granted, recognition_on="2026-07-07"),
    ):
        with pytest.raises(ValueError, match="recognition"):
            cost_sa_medical(resident, _case(allowance=invalid, continuous_duty=None))
    with pytest.raises(ValueError, match="Classification"):
        cost_sa_medical(resident, _case(allowance=_HIGHER))


def test_declined_appointments_and_payment_overlap() -> None:
    """Refuse expired terms, on-call work, stale editions and missing approval."""
    role = _release()
    with pytest.raises(ValueError, match="five-year"):
        cost_sa_medical(
            role,
            _case(allowance=dict(_MANAGEMENT, appointed_on="2021-07-19")),
        )
    with pytest.raises(ValueError, match="Classification"):
        cost_sa_medical(_release("Consultant Level 4"), _case())
    for duty in (
        dict(_DUTY, on_call_or_recall=True),
        dict(_DUTY, joint_decision_on="2026-07-06"),
    ):
        with pytest.raises(ValueError, match="advance"):
            cost_sa_medical(role, _case(continuous_duty=duty))
    with pytest.raises(ValueError, match="on_call_or_recall"):
        _case(continuous_duty=dict(_DUTY, on_call_or_recall=0))
    for day in ("2026-06-30", "2026-07-07", "2026-07-15"):
        with pytest.raises(ValueError, match="period"):
            cost_sa_medical(role, _case(first_period=day))
    with pytest.raises(ValueError, match="Schedule 1"):
        cost_sa_medical(_release(price="18766"), _case())
    with pytest.raises(ValueError, match="edition"):
        cost_sa_medical(_release(digest="0" * 64), _case())
    with pytest.raises(ValueError, match="full-time"):
        cost_sa_medical(role.model_copy(update={"employment_basis": None}), _case())
    with pytest.raises(ValueError, match="selected annual"):
        cost_sa_medical(role, _case(allowance=None))
    with pytest.raises(ValueError, match="retrieval"):
        cost_sa_medical(
            role.model_copy(update={"as_known_at": date(2025, 12, 30)}),
            _case(),
        )


def test_grade_minimum_and_director_evidence() -> None:
    """One salary above the entry minimum may still underprice a later step."""
    with pytest.raises(ValueError, match="Classification"):
        cost_sa_medical(_release(role="Senior Consultant Level 9"), _case())
    director = dict(_MANAGEMENT, band="clinical-director")
    with pytest.raises(ValueError, match="Director"):
        _case(allowance=director)
    criteria = {
        "indexed_minimum_aud": "185000000",
        "operating_budget_aud": "185000000",
        "budgeted_fte": "1000",
        "strategy_and_reporting_evidence": "Fictional review",
    }
    accepted = _case(allowance=dict(director, director=criteria), continuous_duty=None)
    outcome = cost_sa_medical(_release(price="80943"), accepted)
    assert_that(outcome.result.exact_total == Fraction(155379 + 80943, 247))
    assert_that(outcome.duty_fortnight is None)
    for change in (
        {"operating_budget_aud": "184999999.99"},
        {"budgeted_fte": "999.9"},
        {"indexed_minimum_aud": "179999999"},
    ):
        with pytest.raises(ValueError, match="director"):
            _case(allowance=dict(director, director={**criteria, **change}))
    with pytest.raises(ValueError, match="Director"):
        _case(allowance=dict(_MANAGEMENT, director=criteria))


def test_leap_day_appointment_and_exclusive_end() -> None:
    """Use February's last day for the exclusive end of the five-year term."""
    case = _case(allowance=dict(_MANAGEMENT, appointed_on="2024-02-29"))
    release = _release()
    assert_that(
        cost_sa_medical(release, case).result.exact_total == Fraction(3431127, 4940),
    )
    if not isinstance(case.allowance, Management):
        pytest.fail("Expected a management appointment")
    salary = release.conditions[0]
    case.allowance.check(salary.model_copy(update={"effective_to": date(2029, 2, 28)}))
    with pytest.raises(ValueError, match="five-year"):
        case.allowance.check(
            salary.model_copy(update={"effective_to": date(2029, 3, 1)}),
        )


def test_leap_day_pending_recognition() -> None:
    """Use February's last day for the inclusive twelve-month threshold."""
    term = condition("qualification", "fixed_annual", "4458", "AUD/year").model_copy(
        update={"effective_from": date(2024, 2, 29), "effective_to": date(2024, 3, 14)},
    )
    qualification = HigherQualification.model_validate_json(
        json.dumps(
            dict(
                _HIGHER,
                passed_on="2024-02-28",
                certified_from="2024-02-29",
                recognition_on="2025-02-28",
            ),
        ),
    )
    qualification.check(term)
    with pytest.raises(ValueError, match="recognition"):
        qualification.model_copy(update={"recognition_on": date(2025, 3, 1)}).check(
            term,
        )
