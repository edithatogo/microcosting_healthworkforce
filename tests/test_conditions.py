# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Synthetic versioned condition and explicit salary-loading rule contracts."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction

import pytest

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    Condition,
    ConditionRelease,
    EmploymentBasis,
    WorkbookConditionOrigin,
    cost_condition_activity,
    cost_condition_snapshot,
    exact_hourly_components,
    hourly_components,
)
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_source_registry import source


def test_employment_basis_preserves_exact_fte_and_checks_work_pattern() -> None:
    """Use exact ordinary-hours fractions and keep an unstated casual FTE unknown."""
    part_time = EmploymentBasis.model_validate_json('{"kind":"part_time","fte":"5/19"}')
    assert_that(part_time.fte == Fraction(5, 19))
    assert_that(EmploymentBasis.model_validate(part_time.model_dump()) == part_time)
    assert_that(EmploymentBasis(kind="casual").fte is None)
    with pytest.raises(ValueError, match="Full-time"):
        EmploymentBasis(kind="full_time", fte=Fraction(1, 2))
    with pytest.raises(ValueError, match="Part-time"):
        EmploymentBasis(kind="part_time")


def condition(identity: str, kind: str, value: str, unit: str) -> Condition:
    """Construct an explicitly reviewed synthetic condition."""
    return Condition.model_validate(
        {
            "condition_id": identity,
            "kind": kind,
            "value": Decimal(value),
            "unit": unit,
            "effective_from": date(2026, 1, 1),
            "effective_to": date(2027, 1, 1),
            "source_id": "synthetic-award-1",
            "source_sha256": "a" * 64,
            "citation": "synthetic clause 1",
            "status": "accepted",
            "component": identity,
        },
    )


def test_versioned_conditions_create_explicit_hourly_breakdown() -> None:
    """Salary, annual allowance and salary-only loading have transparent bases."""
    release = ConditionRelease(
        release_id="example-v2",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", "100000", "AUD/year"),
            condition("hours", "paid_hours", "2000", "hours/year"),
            condition("allowance", "fixed_annual", "2000", "AUD/year"),
            condition("super", "salary_fraction", "0.1", "fraction"),
        ),
    )
    assert_that(
        hourly_components(release, date(2026, 6, 1))
        == {
            "salary": Decimal(50),
            "allowance": Decimal(1),
            "super": Decimal(5),
        },
    )


def test_unaccepted_or_uncovered_condition_fails_closed() -> None:
    """Candidate values and dates beyond their evidence cannot become rates."""
    baseline = condition("salary", "salary", "100000", "AUD/year")
    candidate = baseline.model_copy(update={"status": "candidate"})
    with pytest.raises(ValueError, match="accepted"):
        ConditionRelease(
            release_id="bad",
            jurisdiction="QLD",
            employer="Synthetic employer",
            classification="Synthetic grade",
            sources=SourceRegistry(records=(source(),)),
            conditions=(candidate,),
        )
    with pytest.raises(ValueError, match="unit"):
        condition("salary", "salary", "100000", "fraction")


def test_condition_costing_follows_effective_dates_and_preserves_lineage() -> None:
    """A multi-day activity uses the reviewed conditions applicable on each day."""
    salary = condition("salary", "salary", "100000", "AUD/year")
    paid = condition("hours", "paid_hours", "2000", "hours/year")
    first = condition("allowance-first", "fixed_annual", "2000", "AUD/year").model_copy(
        update={"component": "allowance", "effective_to": date(2026, 6, 2)},
    )
    second = condition(
        "allowance-second",
        "fixed_annual",
        "4000",
        "AUD/year",
    ).model_copy(
        update={"component": "allowance", "effective_from": date(2026, 6, 2)},
    )
    release = ConditionRelease(
        release_id="version-1",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(salary, paid, first, second),
    )
    activity = Activity(
        activity_id="shift",
        resource_id="nurse",
        starts_at=datetime(2026, 6, 1, 23, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 1, tzinfo=UTC),
        resources=Decimal(1),
    )
    result = cost_condition_activity(release, activity, "UTC")
    assert_that(result.total == Decimal(103))
    expected_segments = 2
    assert_that(len(result.segments) == expected_segments)
    assert_that(
        result.segments[0].condition_ids == ("salary", "hours", "allowance-first"),
    )
    assert_that(
        result.segments[1].condition_ids == ("salary", "hours", "allowance-second"),
    )


def test_condition_costing_uses_elapsed_hours_across_dst() -> None:
    """A repeated local hour is charged for actual elapsed time, without inference."""
    release = ConditionRelease(
        release_id="dst",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", "100000", "AUD/year"),
            condition("hours", "paid_hours", "2000", "hours/year"),
        ),
    )
    activity = Activity(
        activity_id="dst-shift",
        resource_id="staff",
        starts_at=datetime(2026, 4, 4, 15, tzinfo=UTC),
        ends_at=datetime(2026, 4, 4, 18, tzinfo=UTC),
        resources=Decimal(1),
    )
    result = cost_condition_activity(release, activity, "Australia/Sydney")
    assert_that(result.total == Decimal(150))
    assert_that(
        sum((segment.hours for segment in result.segments), Decimal(0)) == Decimal(3),
    )


def test_condition_release_rejects_overlap_and_source_horizon() -> None:
    """Conditions cannot overlap on a component or outlive verified source scope."""
    salary = condition("salary", "salary", "100000", "AUD/year")
    overlap = salary.model_copy(update={"condition_id": "salary-2"})
    with pytest.raises(ValueError, match="Overlapping"):
        ConditionRelease(
            release_id="overlap",
            jurisdiction="QLD",
            employer="Synthetic employer",
            classification="Synthetic grade",
            sources=SourceRegistry(records=(source(),)),
            conditions=(salary, overlap),
        )
    expired = salary.model_copy(update={"effective_to": date(2027, 1, 2)})
    with pytest.raises(ValueError, match="coverage"):
        ConditionRelease(
            release_id="expired",
            jurisdiction="QLD",
            employer="Synthetic employer",
            classification="Synthetic grade",
            sources=SourceRegistry(records=(source(),)),
            conditions=(expired,),
        )


def test_exact_activity_totals_remain_equal_under_fractional_hour_segmentation() -> (
    None
):
    """Three 20-minute pieces retain the exact same cost as a full hour."""
    current = ConditionRelease(
        release_id="exact",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", "100000", "AUD/year"),
            condition("hours", "paid_hours", "2000", "hours/year"),
        ),
    )

    def cost(start_minute: int, end_minute: int) -> Fraction:
        start = datetime(2026, 6, 2, 9, start_minute, tzinfo=UTC)
        end = datetime(2026, 6, 2, 9, tzinfo=UTC) + timedelta(minutes=end_minute)
        activity = Activity(
            activity_id=str(start_minute),
            resource_id="worker",
            starts_at=start,
            ends_at=end,
            resources=Decimal(1),
        )
        result = cost_condition_activity(current, activity, "UTC")
        return Fraction(result.exact_total_numerator, result.exact_total_denominator)

    assert_that(
        cost(0, 60)
        == sum((cost(a, b) for a, b in ((0, 20), (20, 40), (40, 60))), Fraction(0))
        == Fraction(50),
    )


def test_exact_total_preserves_nonterminating_annual_rate() -> None:
    """A nonterminating annual salary/hour ratio remains exact in the ledger."""
    current = ConditionRelease(
        release_id="fraction",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", "100", "AUD/year"),
            condition("hours", "paid_hours", "3", "hours/year"),
        ),
    )
    activity = Activity(
        activity_id="fraction",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 10, tzinfo=UTC),
        resources=Decimal(1),
    )
    result = cost_condition_activity(current, activity, "UTC")
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction(100, 3),
    )


def test_condition_amounts_project_exact_product_only_once() -> None:
    """Three hours at 100/3 cost 100 rather than 99.9999 at precision six."""
    release = ConditionRelease(
        release_id="exact-projection",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", "100", "AUD/year"),
            condition("hours", "paid_hours", "3", "hours/year"),
        ),
    )
    start = datetime(2026, 6, 2, 9, tzinfo=UTC)
    activity = Activity(
        activity_id="three-hours",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=3),
        resources=Decimal(1),
    )
    with localcontext() as context:
        context.prec = 6
        snapshot = cost_condition_snapshot(release, start.date(), Decimal(3))
        dynamic = cost_condition_activity(release, activity, "UTC")
    assert_that(snapshot.total == dynamic.total == Decimal(100))
    assert_that(snapshot.components["salary"] == Decimal(100))
    assert_that(dynamic.segments[0].components["salary"] == Decimal(100))
    assert_that(
        Fraction(dynamic.exact_total_numerator, dynamic.exact_total_denominator)
        == Fraction(100),
    )


@pytest.mark.parametrize("applicability", ["conflicting", "unresolved"])
def test_costing_revalidates_source_applicability(applicability: str) -> None:
    """Static and dated pricing reject a release whose source lost verification."""
    release = ConditionRelease(
        release_id="reviewed",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", "100000", "AUD/year"),
            condition("hours", "paid_hours", "2000", "hours/year"),
        ),
    )
    held = source().model_copy(update={"applicability": applicability})
    revised = release.model_copy(update={"sources": SourceRegistry(records=(held,))})
    activity = Activity(
        activity_id="cross-midnight",
        resource_id="worker",
        starts_at=datetime(2026, 6, 1, 23, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 1, tzinfo=UTC),
        resources=Decimal(1),
    )
    with pytest.raises(ValueError, match="No verified source coverage"):
        cost_condition_snapshot(revised, date(2026, 6, 1), Decimal(1))
    with pytest.raises(ValueError, match="No verified source coverage"):
        cost_condition_activity(revised, activity, "UTC")


def test_workbook_origin_roundtrip_requires_reviewed_applicability() -> None:
    """A verified cell survives JSON loading and an unresolved cell fails."""
    origin = WorkbookConditionOrigin(
        workbook_sha256="b" * 64,
        sheet="Synthetic workbook",
        coordinate="V16",
        applicability="verified",
        review_evidence="Synthetic workbook source reconciliation",
    )
    salary = condition("salary", "salary", "100000", "AUD/year").model_copy(
        update={"workbook_origin": origin},
    )
    release = ConditionRelease(
        release_id="workbook-derived",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(salary, condition("hours", "paid_hours", "2000", "hours/year")),
    )
    restored = ConditionRelease.model_validate_json(release.model_dump_json())
    result = cost_condition_snapshot(restored, date(2026, 6, 1), Decimal(2))
    assert_that(result.total == Decimal(100))
    assert_that(result.conditions[0].workbook_origin == origin)

    changed_origin = origin.model_copy(update={"coordinate": "X16"})
    changed_salary = salary.model_copy(update={"workbook_origin": changed_origin})
    changed_release = restored.model_copy(
        update={"conditions": (changed_salary, *restored.conditions[1:])},
    )
    assert_that(release_sha256(restored) == release_sha256(release))
    assert_that(release_sha256(changed_release) != release_sha256(release))

    for status in ("conflicting", "unresolved"):
        revised_origin = origin.model_copy(update={"applicability": status})
        revised = salary.model_copy(
            update={"workbook_origin": revised_origin},
        )
        invalid = release.model_copy(update={"conditions": (revised,)})
        with pytest.raises(ValueError, match="verified cell applicability"):
            ConditionRelease.model_validate_json(invalid.model_dump_json())


@pytest.mark.parametrize(
    ("factor", "weekly_pay"),
    [("48.579", "2428.95"), ("52.196", "2609.80")],
)
def test_composite_roster_factor_prices_paid_hours(
    factor: str,
    weekly_pay: str,
) -> None:
    """Use award example factors with synthetic salary and eligibility."""
    annual_salary = Decimal(factor) * 50 * 52
    release = ConditionRelease(
        release_id="synthetic-composite",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", str(annual_salary), "AUD/year"),
            condition("hours", "paid_hours", "1976", "hours/year"),
        ),
    )
    start = datetime(2026, 6, 1, tzinfo=UTC)
    snapshot = cost_condition_snapshot(release, start.date(), Decimal(38))
    activity = Activity(
        activity_id="synthetic-window",
        resource_id="synthetic-worker",
        starts_at=start,
        ends_at=start + timedelta(hours=38),
        resources=Decimal(1),
    )
    dynamic = cost_condition_activity(release, activity, "UTC")
    for result in (snapshot, dynamic):
        assert_that(
            Fraction(result.exact_total_numerator, result.exact_total_denominator)
            == Fraction(weekly_pay),
        )


def test_payroll_divisor_keeps_payroll_and_capacity_bases_separate() -> None:
    """A repeating divisor remains exact without changing annual capacity."""
    salary = condition("salary", "salary", "100000", "AUD/year")
    salary = Condition.model_validate(
        salary.model_dump()
        | {"payroll_salary_divisor": {"numerator": 5947, "denominator": 3}},
    )
    release = ConditionRelease(
        release_id="synthetic-payroll",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(salary, condition("hours", "paid_hours", "1976", "hours/year")),
    )
    day = date(2026, 6, 1)
    payroll = exact_hourly_components(release, day)
    assert_that(payroll["salary"] == Fraction(300000, 5947))
    capacity = exact_hourly_components(release, day, use_payroll_basis=False)
    assert_that(capacity["salary"] * 1976 == salary.value)


def test_fixed_allowance_can_follow_the_dated_payroll_divisor() -> None:
    """Only the named allowance follows a change in the salary divisor."""
    salary = condition("first", "salary", "100000", "AUD/year")
    change = date(2026, 6, 2)
    first = Condition.model_validate(
        salary.model_dump()
        | {
            "effective_to": change,
            "payroll_salary_divisor": {"numerator": 5947, "denominator": 3},
        },
    )
    second = Condition.model_validate(
        salary.model_dump()
        | {
            "condition_id": "second",
            "effective_from": change,
            "payroll_salary_divisor": {"numerator": 2500, "denominator": 1},
        },
    )
    fixed = condition("fixed", "fixed_annual", "2000", "AUD/year")
    annual = condition("training", "fixed_annual", "4000", "AUD/year")
    selected = Condition.model_validate(
        annual.model_dump() | {"allowance_divisor": "payroll_salary"},
    )
    hours = condition("hours", "paid_hours", "2000", "hours/year")
    release = ConditionRelease(
        release_id="synthetic-allowance",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(first, second, hours, fixed, selected),
    )
    original = release.model_copy(
        update={"conditions": (first, second, hours, fixed, annual)},
    )
    assert_that("allowance_divisor" not in original.model_dump_json())
    assert_that(release_sha256(release) != release_sha256(original))
    start = datetime(2026, 6, 1, 23, tzinfo=UTC)
    shift = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=2),
        resources=Decimal(1),
    )
    snapshot = cost_condition_snapshot(release, start.date(), Decimal(1))
    dynamic = cost_condition_activity(release, shift, "UTC")
    before = Fraction(104000 * 3, 5947) + 1
    after = Fraction(104000, 2500) + 1
    for result, expected in ((snapshot, before), (dynamic, before + after)):
        assert_that(
            Fraction(result.exact_total_numerator, result.exact_total_denominator)
            == expected,
        )
    capacity = exact_hourly_components(release, change, use_payroll_basis=False)
    assert_that(capacity == {"first": 50, "fixed": 1, "training": 2})
    missing = second.model_copy(update={"payroll_salary_divisor": None})
    incomplete = release.model_copy(
        update={"conditions": (first, missing, hours, fixed, selected)},
    )
    with pytest.raises(ValueError, match="requires a payroll salary divisor"):
        cost_condition_activity(incomplete, shift, "UTC")
    with pytest.raises(ValueError, match="fixed annual"):
        Condition.model_validate(
            hours.model_dump() | {"allowance_divisor": "payroll_salary"},
        )
