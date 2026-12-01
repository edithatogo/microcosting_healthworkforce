# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify payroll-divisor evidence independently from the salary source."""

from datetime import UTC, date, datetime
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256

import pytest
from pydantic import ValidationError

from microcosting_healthworkforce.capacity_costing import (
    CapacityScenarioInputs,
    capacity_scenario,
)
from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    PayrollDivisorEvidence,
    PayrollSalaryDivisor,
    cost_condition_snapshot,
)
from microcosting_healthworkforce.source_registry import SourceRecord, SourceRegistry
from tests.checks import assert_that
from tests.test_overtime_payroll_divisor import payroll_release
from tests.test_retrospective_conditions import retrospective_release
from tests.test_roster_costing import release
from tests.test_source_registry import source


def evidence() -> PayrollDivisorEvidence:
    """Refer to a second fictional primary source for the divisor."""
    return PayrollDivisorEvidence(
        source_id="synthetic-divisor-award",
        source_sha256="b" * 64,
        citation="synthetic divisor clause",
    )


def with_divisor(
    reference: PayrollDivisorEvidence,
    record: SourceRecord | None,
) -> ConditionRelease:
    """Attach the selected evidence to an independently priced salary."""
    base = release()
    salary = base.conditions[0].model_copy(
        update={
            "payroll_salary_divisor": PayrollSalaryDivisor(
                numerator=99139283,
                denominator=50000,
                sources=(reference,),
            ),
        },
    )
    records = (source(), record) if record is not None else (source(),)
    return ConditionRelease.model_validate(
        {
            **base.model_dump(),
            "as_known_at": date(2026, 6, 1),
            "sources": SourceRegistry(records=records),
            "conditions": (salary, *base.conditions[1:]),
        },
    )


def test_legacy_divisor_serialization_and_fingerprint_are_unchanged() -> None:
    """Previously frozen release pins and JSON must survive the extension."""
    divisor = PayrollSalaryDivisor(numerator=5947, denominator=3)
    legacy = ConditionRelease.model_validate(payroll_release(divisor).model_dump())
    assert_that("sources" not in divisor.model_dump())
    assert_that(
        release_sha256(legacy)
        == "3c279217b21651b58db2b1dacb5a56cd47bb10750d41a32fe06a5f0cf3502622",
    )
    encoded = sha256(legacy.model_dump_json().encode()).hexdigest()
    expected_json_hash = (
        "b879d130c77055d6af0123fa94eacb5f20cca3061b3d1914b986e3551c8389ba"
    )
    assert_that(encoded == expected_json_hash)


def test_separate_divisor_source_is_retained_and_prices_exactly() -> None:
    """The salary and divisor each retain their independently scoped evidence."""
    ref = evidence()
    record = source(source_id=ref.source_id, sha256=ref.source_sha256)
    accepted = with_divisor(ref, record)
    snapshot = cost_condition_snapshot(accepted, date(2026, 6, 1), Decimal(38))
    assert_that(
        Fraction(snapshot.exact_total_numerator, snapshot.exact_total_denominator)
        == Fraction(100000 * 38 * 50000, 99139283),
    )
    assert_that(snapshot.conditions[0].payroll_salary_divisor is not None)
    divisor = snapshot.conditions[0].payroll_salary_divisor
    if divisor is None:
        msg = "The snapshot must retain its divisor"
        raise AssertionError(msg)
    assert_that(divisor.sources == (ref,))
    capacity = capacity_scenario(
        accepted,
        date(2026, 6, 1),
        CapacityScenarioInputs(
            losses=(),
            cover_hours=Decimal(0),
            cover_hourly_cost=Decimal(0),
            losses_disjoint=True,
        ),
    )
    assert_that(capacity.paid_cost == Decimal(100000))
    changed = ref.model_copy(update={"citation": "changed synthetic clause"})
    changed_hash = release_sha256(with_divisor(changed, record))
    assert_that(changed_hash != release_sha256(accepted))


_DEFECTS = ("missing", "hash", "scope", "horizon", "published", "retrieved")


@pytest.mark.parametrize("defect", _DEFECTS)
def test_divisor_source_requires_its_own_scope_and_knowledge(defect: str) -> None:
    """A valid salary source cannot validate a different unqualified divisor."""
    ref = evidence()
    changes: dict[str, object] = {
        "source_id": ref.source_id,
        "sha256": ref.source_sha256,
    }
    if defect == "hash":
        changes["sha256"] = "c" * 64
    elif defect == "scope":
        changes["classifications"] = ("Other classification",)
    elif defect == "horizon":
        changes["verified_through"] = date(2026, 6, 1)
    elif defect == "published":
        changes["published_on"] = date(2026, 6, 2)
    elif defect == "retrieved":
        changes["retrieved_at"] = datetime(2026, 6, 2, tzinfo=UTC)
    record = None if defect == "missing" else source(**changes)
    with pytest.raises(ValueError, match=r"scope|hash|publication|retrieval"):
        with_divisor(ref, record)


def test_retrospective_salary_authority_is_not_borrowed_for_divisor() -> None:
    """An earlier divisor needs its own reviewed retrospective authority."""
    base = retrospective_release()
    salary = base.conditions[0]
    authority = salary.retrospective
    if authority is None:
        msg = "The fixture needs retrospective salary authority"
        raise AssertionError(msg)
    ref = evidence()
    record = source(source_id=ref.source_id, sha256=ref.source_sha256)

    def candidate(selected: PayrollDivisorEvidence) -> dict[str, object]:
        divisor = PayrollSalaryDivisor(
            numerator=2000,
            denominator=1,
            sources=(selected,),
        )
        updated = salary.model_copy(update={"payroll_salary_divisor": divisor})
        data: dict[str, object] = base.model_dump()
        data.update(
            sources=SourceRegistry(records=(source(), record)),
            conditions=(updated, *base.conditions[1:]),
        )
        return data

    with pytest.raises(ValueError, match="scope"):
        ConditionRelease.model_validate(candidate(ref))
    reviewed = ref.model_copy(update={"retrospective": authority})
    accepted = ConditionRelease.model_validate(candidate(reviewed))
    result = cost_condition_snapshot(accepted, date(2025, 7, 1), Decimal(1))
    assert_that(result.total == Decimal(50))


def test_divisor_evidence_rejects_blank_citation() -> None:
    """A source identity without an actual pinpoint citation is incomplete."""
    with pytest.raises(ValidationError, match="citation"):
        PayrollDivisorEvidence(source_id="s", source_sha256="a" * 64, citation=" ")
    invalid = evidence().model_copy(update={"citation": " "})
    with pytest.raises(ValidationError, match="citation"):
        with_divisor(
            invalid,
            source(source_id=invalid.source_id, sha256=invalid.source_sha256),
        )


def test_every_divisor_source_must_be_valid() -> None:
    """A second source is independently validated and retained in the release."""
    first = evidence()
    second = first.model_copy(
        update={"source_id": "second-award", "source_sha256": "c" * 64},
    )
    first_record = source(source_id=first.source_id, sha256=first.source_sha256)
    base = with_divisor(first, first_record)
    salary = base.conditions[0]
    divisor = PayrollSalaryDivisor(
        numerator=99139283,
        denominator=50000,
        sources=(first, second),
    )
    salary = salary.model_copy(update={"payroll_salary_divisor": divisor})
    payload = base.model_dump() | {"conditions": (salary, *base.conditions[1:])}
    wrong = source(source_id=second.source_id, sha256="d" * 64)
    payload["sources"] = SourceRegistry(records=(*base.sources.records, wrong))
    with pytest.raises(ValueError, match="Payroll divisor source hash mismatch"):
        ConditionRelease.model_validate(payload)
    correct = source(source_id=second.source_id, sha256=second.source_sha256)
    payload["sources"] = SourceRegistry(records=(*base.sources.records, correct))
    accepted = ConditionRelease.model_validate(payload)
    assert_that(accepted.conditions[0].payroll_salary_divisor == divisor)
