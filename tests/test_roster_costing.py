# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Overtime examples use synthetic conditions, history and rule assertions."""

from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal, localcontext
from fractions import Fraction
from zoneinfo import ZoneInfo

import pytest

from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.roster_costing import (
    OvertimeRule,
    PayPeriod,
    RosterCostRow,
    cost_overtime_period,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_conditions import condition
from tests.test_source_registry import source


def release() -> ConditionRelease:
    """Return synthetic source-backed conditions."""
    return ConditionRelease(
        release_id="synthetic",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            condition("salary", "salary", "100000", "AUD/year"),
            condition("hours", "paid_hours", "2000", "hours/year"),
        ),
    )


def period() -> PayPeriod:
    """Return a synthetic period with prior hours."""
    return PayPeriod(
        starts_at=datetime(2026, 5, 31, tzinfo=UTC),
        ends_at=datetime(2026, 6, 8, tzinfo=UTC),
        prior_hours=Decimal(39),
        history_through=datetime(2026, 6, 2, 9, tzinfo=UTC),
        history_complete=True,
    )


def rule() -> OvertimeRule:
    """Return a synthetic overtime rule."""
    return OvertimeRule(
        rule_id="synthetic-overtime",
        threshold_hours=Decimal(40),
        multiplier=Decimal("1.5"),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="synthetic clause",
        effective_from=date(2026, 1, 1),
        effective_to=date(2027, 1, 1),
        reviewed=True,
    )


def test_prior_hours_and_threshold_determine_overtime() -> None:
    """One ordinary and one overtime hour at $50/hour cost $125."""
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 11, tzinfo=UTC),
        resources=Decimal(1),
    )
    result = cost_overtime_period(release(), period(), rule(), (activity,), "UTC")
    assert_that(result.total == Decimal(125))
    assert_that(result.overtime_hours == Decimal(1))
    assert_that(result.rows[0].condition_ids == ("salary", "hours"))
    assert_that(result.rows[0].rule_id == "synthetic-overtime")


def award_fortnight_example() -> tuple[
    ConditionRelease,
    PayPeriod,
    OvertimeRule,
    Activity,
]:
    """Assemble a hypothetical Level 1 roster using the 2025 award references."""
    effective = date(2025, 7, 1)
    case_end = date(2025, 7, 15)
    classification = "Support Services Level 1"
    scope = {
        "effective_from": effective,
        "effective_to": case_end,
        "verified_through": case_end,
        "classifications": (classification,),
    }
    wages = source(
        source_id="ma000027-pr786565",
        title="Fair Work Commission determination PR786565",
        uri="https://www.fwc.gov.au/documents/awardsandorders/pdf/pr786565.pdf",
        edition="PR786565",
        kind="published_wage_reference",
        sha256="6fae4947f2711c1035f1a2a700a817b18ace9518f843a83a2144636a0b865a17",
        retrieved_at=datetime(2026, 11, 29, 9, 7, 1, tzinfo=UTC),
        **scope,
    )
    terms = source(
        source_id="ma000027-ordinary-and-overtime",
        title="Health Professionals and Support Services Award 2020",
        uri="https://awards.fairwork.gov.au/MA000027.html",
        edition="consolidation accessed 2026-11-29",
        kind="award",
        sha256="0c597105268d7f8575a6721d3bcc33b0f701845ed6569e8dd541b855529c90e9",
        retrieved_at=datetime(2026, 11, 29, 11, 9, 16, tzinfo=UTC),
        **scope,
    )
    conditions = tuple(
        item.model_copy(
            update={
                "effective_from": effective,
                "effective_to": case_end,
                "source_id": evidence.source_id,
                "source_sha256": evidence.sha256,
                "citation": citation,
            },
        )
        for item, evidence, citation in (
            (
                condition("salary", "salary", "50862.24", "AUD/year"),
                wages,
                "Part A item 1, clause 16.2, AUD 25.74/hour at 38 hours x 52 weeks",
            ),
            (
                condition("hours", "paid_hours", "1976", "hours/year"),
                terms,
                "Clause 13.1(a), annualized on a 52-week basis",
            ),
        )
    )
    conditions_release = ConditionRelease(
        release_id="ma000027-fortnight-example",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification=classification,
        sources=SourceRegistry(records=(wages, terms)),
        conditions=conditions,
    )
    zone = ZoneInfo("Australia/Brisbane")
    start = datetime(2025, 7, 11, 14, tzinfo=zone)
    finish = start + timedelta(minutes=90)
    pay_period = PayPeriod(
        starts_at=datetime(2025, 7, 1, tzinfo=zone),
        ends_at=datetime(2025, 7, 15, tzinfo=zone),
        prior_hours=Decimal("75.5"),
        history_through=start,
        history_complete=True,
    )
    overtime_rule = OvertimeRule(
        rule_id="first-weekday-overtime",
        threshold_hours=Decimal(76),
        multiplier=Decimal("1.5"),
        source_id=terms.source_id,
        source_sha256=terms.sha256 or "",
        citation="Clauses 13.1(a), 25.1(a)(i) and 25.2(a)(i)",
        effective_from=effective,
        effective_to=case_end,
        reviewed=True,
    )
    activity = Activity(
        activity_id="last-weekday-activity",
        resource_id="example-worker",
        starts_at=start,
        ends_at=finish,
        resources=Decimal(1),
    )
    return conditions_release, pay_period, overtime_rule, activity


def test_fortnight_threshold_matches_published_first_overtime_rate() -> None:
    """Price 0.5 ordinary hours and one overtime hour using exact component costs."""
    rates, history, overtime, activity = award_fortnight_example()
    result = cost_overtime_period(
        rates,
        history,
        overtime,
        (activity,),
        "Australia/Brisbane",
    )
    assert_that(result.ordinary_hours == Decimal("0.5"))
    assert_that(result.overtime_hours == Decimal(1))
    assert_that(result.rows[0].components == {"salary": Decimal("38.61")})
    assert_that(result.rows[0].overtime_increment == Decimal("12.87"))
    assert_that(result.rows[0].source_sha256 == rates.sources.records[1].sha256)
    assert_that(result.total == Decimal("51.48"))


def test_pay_period_start_requires_zero_prior_hours() -> None:
    """Equivalent timestamps cannot carry hours from a previous period."""
    current = period()
    boundary = current.starts_at.astimezone(timezone(timedelta(hours=10)))
    fields = current.model_dump() | {"history_through": boundary}
    with pytest.raises(ValueError, match="Prior hours must be zero"):
        PayPeriod.model_validate(fields)
    PayPeriod.model_validate(fields | {"prior_hours": Decimal(0)})


def test_prior_work_history_cannot_exceed_elapsed_time() -> None:
    """A single worker cannot accumulate two work hours in one elapsed hour."""
    start = datetime(2026, 6, 1, tzinfo=UTC)
    fields = {
        "starts_at": start,
        "ends_at": start + timedelta(days=7),
        "history_through": start + timedelta(hours=1),
        "history_complete": True,
    }
    PayPeriod.model_validate(fields | {"prior_hours": Decimal(1)})
    with pytest.raises(ValueError, match="history exceeds elapsed"):
        PayPeriod.model_validate(fields | {"prior_hours": Decimal(2)})
    with localcontext() as context:
        context.prec = 2
        with pytest.raises(ValueError, match="history exceeds elapsed"):
            PayPeriod.model_validate(fields | {"prior_hours": Decimal("1.0000000001")})


def test_prior_work_history_uses_elapsed_time_across_sydney_dst() -> None:
    """The spring transition contains one actual hour, not two wall hours."""
    zone = ZoneInfo("Australia/Sydney")
    start = datetime(2026, 10, 4, 1, 30, tzinfo=zone)
    history = datetime(2026, 10, 4, 3, 30, tzinfo=zone)
    fields = {
        "starts_at": start,
        "ends_at": datetime(2026, 10, 5, tzinfo=zone),
        "history_through": history,
        "history_complete": True,
    }
    PayPeriod.model_validate(fields | {"prior_hours": Decimal(1)})
    with pytest.raises(ValueError, match="history exceeds elapsed"):
        PayPeriod.model_validate(fields | {"prior_hours": Decimal(2)})

    autumn = fields | {
        "starts_at": datetime(2026, 4, 5, 1, 30, tzinfo=zone),
        "history_through": datetime(2026, 4, 5, 3, 30, tzinfo=zone),
        "ends_at": datetime(2026, 4, 6, tzinfo=zone),
    }
    PayPeriod.model_validate(autumn | {"prior_hours": Decimal(3)})
    with pytest.raises(ValueError, match="history exceeds elapsed"):
        PayPeriod.model_validate(autumn | {"prior_hours": Decimal("3.1")})


def test_incomplete_history_and_overlapping_shifts_are_rejected() -> None:
    """No guessed history or duplicate worker allocation enters overtime."""
    activity = Activity(
        activity_id="a",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 11, tzinfo=UTC),
        resources=Decimal(1),
    )
    with pytest.raises(ValueError, match="history"):
        cost_overtime_period(
            release(),
            period().model_copy(update={"history_complete": False}),
            rule(),
            (activity,),
            "UTC",
        )
    with pytest.raises(ValueError, match="overlap"):
        cost_overtime_period(
            release(),
            period(),
            rule(),
            (activity, activity.model_copy(update={"activity_id": "b"})),
            "UTC",
        )


def test_overtime_is_invariant_to_adjacent_activity_segmentation() -> None:
    """A threshold crossing produces the same total when a shift is split."""
    first = Activity(
        activity_id="first",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 10, tzinfo=UTC),
        resources=Decimal(1),
    )
    second = Activity(
        activity_id="second",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 10, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 11, tzinfo=UTC),
        resources=Decimal(1),
    )
    combined = first.model_copy(update={"ends_at": second.ends_at})
    whole = cost_overtime_period(release(), period(), rule(), (combined,), "UTC")
    split = cost_overtime_period(release(), period(), rule(), (first, second), "UTC")
    assert_that(whole.total == split.total == Decimal(125))
    assert_that(whole.overtime_hours == split.overtime_hours == Decimal(1))


def test_overtime_rule_rejects_missing_source_or_unbounded_activity() -> None:
    """A source mismatch and pay-period crossing fail instead of extrapolating."""
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 11, tzinfo=UTC),
        resources=Decimal(1),
    )
    with pytest.raises(ValueError, match="hash"):
        cost_overtime_period(
            release(),
            period(),
            rule().model_copy(update={"source_sha256": "b" * 64}),
            (activity,),
            "UTC",
        )
    with pytest.raises(ValueError, match="outside"):
        cost_overtime_period(
            release(),
            period(),
            rule(),
            (
                activity.model_copy(
                    update={"ends_at": datetime(2026, 6, 9, tzinfo=UTC)},
                ),
            ),
            "UTC",
        )


def test_overtime_exact_total_is_invariant_for_fractional_hour_splits() -> None:
    """A one-hour shift and three 20-minute shifts agree exactly across a threshold."""
    current_rule = rule().model_copy(update={"threshold_hours": Decimal("39.5")})
    starts = datetime(2026, 6, 2, 9, tzinfo=UTC)
    end = starts + timedelta(hours=1)
    whole = Activity(
        activity_id="whole",
        resource_id="worker",
        starts_at=starts,
        ends_at=end,
        resources=Decimal(1),
    )
    parts = tuple(
        Activity(
            activity_id=str(i),
            resource_id="worker",
            starts_at=starts + timedelta(minutes=i),
            ends_at=starts + timedelta(minutes=i + 20),
            resources=Decimal(1),
        )
        for i in (0, 20, 40)
    )
    a = cost_overtime_period(release(), period(), current_rule, (whole,), "UTC")
    b = cost_overtime_period(release(), period(), current_rule, parts, "UTC")
    with localcontext() as context:
        context.prec = 2
        low_precision = cost_overtime_period(
            release(),
            period(),
            current_rule,
            parts,
            "UTC",
        )
        all_ordinary = cost_overtime_period(release(), period(), rule(), parts, "UTC")
        all_overtime = cost_overtime_period(
            release(),
            period(),
            rule().model_copy(update={"threshold_hours": Decimal(39)}),
            parts,
            "UTC",
        )
    assert_that(all_ordinary.ordinary_hours == Decimal(1))
    assert_that(all_overtime.overtime_hours == Decimal(1))
    assert_that(low_precision.total == Decimal(62))
    assert_that(low_precision.rows[1].ordinary_hours == Decimal("0.17"))
    assert_that(low_precision.rows[1].overtime_hours == Decimal("0.17"))
    expected = Fraction(125, 2)
    assert_that(
        Fraction(a.exact_total_numerator, a.exact_total_denominator) == expected,
    )
    assert_that(
        Fraction(a.exact_total_numerator, a.exact_total_denominator)
        == Fraction(b.exact_total_numerator, b.exact_total_denominator),
    )

    resumed_period = period().model_copy(
        update={"history_through": parts[0].ends_at, "prior_hours": Fraction(118, 3)},
    )
    early = cost_overtime_period(release(), period(), current_rule, parts[:1], "UTC")
    resumed = cost_overtime_period(
        release(),
        resumed_period,
        current_rule,
        parts[1:],
        "UTC",
    )
    assert_that(resumed.prior_hours == Fraction(118, 3))
    assert_that(
        Fraction(early.exact_total_numerator, early.exact_total_denominator)
        + Fraction(resumed.exact_total_numerator, resumed.exact_total_denominator)
        == expected,
    )


def test_overtime_rejects_multiple_or_incomplete_allocation_identities() -> None:
    """One pay period cannot combine separate or unidentified workers."""
    first = Activity(
        activity_id="first",
        resource_id="worker",
        allocation_id="person-1",
        starts_at=datetime(2026, 6, 2, 9, tzinfo=UTC),
        ends_at=datetime(2026, 6, 2, 10, tzinfo=UTC),
        resources=Decimal(1),
    )
    later = first.model_copy(
        update={
            "activity_id": "later",
            "starts_at": first.ends_at,
            "ends_at": datetime(2026, 6, 2, 11, tzinfo=UTC),
            "allocation_id": "person-2",
        },
    )
    with pytest.raises(ValueError, match="allocation"):
        cost_overtime_period(release(), period(), rule(), (first, later), "UTC")
    with pytest.raises(ValueError, match="allocation"):
        cost_overtime_period(
            release(),
            period(),
            rule(),
            (first, later.model_copy(update={"allocation_id": None})),
            "UTC",
        )
    same = later.model_copy(update={"allocation_id": "person-1"})
    assert_that(
        cost_overtime_period(release(), period(), rule(), (first, same), "UTC").total
        == Decimal(125),
    )


def test_overtime_rejects_premium_on_composite_salary() -> None:
    """A bundled salary is not a verified ordinary overtime base."""
    base = release()
    salary, hours = base.conditions
    bundled = salary.model_copy(update={"included_components": ("overtime",)})
    composite = base.model_copy(update={"conditions": (bundled, hours)})
    start = period().history_through
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=2),
        resources=Decimal(1),
    )
    with pytest.raises(ValueError, match="salary without bundled components"):
        cost_overtime_period(composite, period(), rule(), (activity,), "UTC")


def test_overtime_uses_salary_effective_when_threshold_is_crossed() -> None:
    """Carry eligible hours across a wage change and price the later premium."""
    base = release()
    salary, hours = base.conditions
    boundary = date(2026, 6, 3)
    dated = base.model_copy(
        update={
            "conditions": (
                salary.model_copy(update={"effective_to": boundary}),
                salary.model_copy(
                    update={
                        "effective_from": boundary,
                        "condition_id": "salary-later",
                        "value": Decimal(120000),
                    },
                ),
                hours,
            ),
        },
    )
    start = datetime(2026, 6, 2, 23, tzinfo=UTC)
    activity = Activity(
        activity_id="overnight",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=2),
        resources=Decimal(1),
    )
    history = period().model_copy(update={"history_through": start})
    result = cost_overtime_period(dated, history, rule(), (activity,), "UTC")
    assert_that(result.total == Decimal(140))
    assert_that(result.overtime_hours == Decimal(1))
    assert_that(result.rows[1].condition_ids == ("salary-later", "hours"))


def test_overtime_rule_expires_at_local_midnight() -> None:
    """An exclusive end admits a shift up to midnight but no time after it."""
    midnight = datetime(2026, 6, 2, 14, tzinfo=UTC)
    start = midnight - timedelta(hours=1)
    shift = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=start,
        ends_at=midnight,
        resources=Decimal(1),
    )
    history = period().model_copy(update={"history_through": start})
    expiring = rule().model_copy(update={"effective_to": date(2026, 6, 3)})
    result = cost_overtime_period(
        release(),
        history,
        expiring,
        (shift,),
        "Australia/Brisbane",
    )
    assert_that(result.total == Decimal(50))
    later = shift.model_copy(update={"ends_at": midnight + timedelta(microseconds=1)})
    with pytest.raises(ValueError, match="does not cover activity date"):
        cost_overtime_period(
            release(),
            history,
            expiring,
            (later,),
            "Australia/Brisbane",
        )

    successor = expiring.model_copy(
        update={
            "effective_from": date(2026, 6, 3),
            "effective_to": date(2027, 1, 1),
            "rule_id": "successor",
            "multiplier": Decimal(2),
        },
    )
    overnight = shift.model_copy(update={"ends_at": midnight + timedelta(hours=1)})
    result = cost_overtime_period(
        release(),
        history,
        (successor, expiring),
        (overnight,),
        "Australia/Brisbane",
    )
    assert_that(result.total == Decimal(150))
    assert_that(result.overtime_hours == Decimal(1))
    assert_that(
        [row.rule_id for row in result.rows] == ["synthetic-overtime", "successor"],
    )
    assert_that([row.multiplier for row in result.rows] == [Decimal("1.5"), Decimal(2)])
    assert_that(all(row.threshold_hours == Decimal(40) for row in result.rows))
    old_row = result.rows[0].model_dump_json(exclude={"threshold_hours", "multiplier"})
    restored = RosterCostRow.model_validate_json(old_row)
    assert_that(restored.threshold_hours is None and restored.multiplier is None)
    with pytest.raises(ValueError, match="overlapping effective dates"):
        cost_overtime_period(
            release(),
            history,
            (rule(), successor),
            (overnight,),
            "Australia/Brisbane",
        )
