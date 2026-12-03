# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Source publication dates remain separate from effective work dates."""

from datetime import UTC, date, datetime
from decimal import Decimal
from fractions import Fraction

import pytest

from microcosting_healthworkforce.availability_fee import (
    AvailabilityWork,
    price_hourly_availability,
)
from microcosting_healthworkforce.conditions import cost_condition_snapshot
from microcosting_healthworkforce.paid_leave import build_paid_leave
from microcosting_healthworkforce.pay_period_effective import (
    RetrospectiveAuthority,
    first_full_period,
)
from microcosting_healthworkforce.roster_costing import cost_overtime_period
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import price_units
from tests.checks import assert_that
from tests.test_minimum_engagement import example_release
from tests.test_overtime_payroll_divisor import shift
from tests.test_paid_leave import policy, request
from tests.test_pay_period_effective import calendar
from tests.test_pay_period_effective import rule as period_rule
from tests.test_retrospective_conditions import retrospective_release
from tests.test_roster_costing import period
from tests.test_roster_costing import release as condition_release
from tests.test_roster_costing import rule as overtime_rule
from tests.test_source_registry import source
from tests.test_unit_quotes import quantity, quote
from tests.test_unit_quotes import release as quote_release


def test_registry_checks_publication_only_when_knowledge_is_explicit() -> None:
    """A later source may cover work before publication when known later."""
    record = source(published_on=date(2026, 3, 1))
    registry = SourceRegistry(records=(record,))
    args = (
        record.source_id,
        date(2026, 2, 1),
        "QLD",
        "Synthetic employer",
        "Synthetic grade",
    )
    with pytest.raises(ValueError, match="publication postdates"):
        registry.require_applicable(*args).require_published_by(date(2026, 2, 1))
    assert_that(registry.require_applicable(*args) == record)
    assert_that(
        registry.require_applicable(*args).require_published_by(date(2026, 3, 1))
        == record,
    )


def test_approval_commencement_pay_effect_and_review_are_separate() -> None:
    """Keep a dated approval distinct from effect and known evidence."""
    review_date = date(2026, 6, 10)
    approval_date = date(2026, 6, 9)
    publication_date = date(2026, 6, 7)
    source_start = date(2026, 1, 1)
    record = source(
        approved_on=approval_date,
        published_on=publication_date,
        effective_from=source_start,
        retrieved_at=datetime(2026, 6, 7, tzinfo=UTC),
    )
    sources = SourceRegistry.model_validate_json(
        SourceRegistry(records=(record,)).model_dump_json(),
    )
    (held,) = sources.records
    assert_that(held.approved_on == approval_date)
    assert_that(held.published_on == publication_date)
    assert_that(held.effective_from == source_start)
    authority = RetrospectiveAuthority(
        entitlement_from=date(2026, 6, 1),
        entitlement_to=date(2026, 7, 1),
        known_from=approval_date,
        as_known_at=review_date,
        citation="Synthetic retrospective authority",
        reviewed=True,
    )
    rule = period_rule(datetime(2026, 6, 3, tzinfo=UTC)).model_copy(
        update={"retrospective": authority},
    )
    pay_date = first_full_period(rule, calendar(), sources).effective_date
    assert_that(pay_date == date(2026, 6, 15))
    original = condition_release()
    conditions = tuple(
        item.model_copy(update={"effective_from": pay_date})
        for item in original.conditions
    )
    changed = original.model_copy(update={"sources": sources, "conditions": conditions})
    before_approval = changed.model_copy(update={"as_known_at": date(2026, 6, 8)})
    with pytest.raises(ValueError, match="approval postdates"):
        cost_condition_snapshot(before_approval, pay_date, Decimal(1))
    reviewed = changed.model_copy(update={"as_known_at": review_date})
    assert_that(
        cost_condition_snapshot(reviewed, pay_date, Decimal(1)).total == Decimal(50),
    )


def test_unit_quote_cannot_use_a_later_published_source() -> None:
    """A quote release rejects later publication even if retrieval was earlier."""
    current = quote_release()
    later_source = source(published_on=date(2026, 3, 1))
    changed = current.model_copy(
        update={"sources": SourceRegistry(records=(later_source,))},
    )
    with pytest.raises(ValueError, match="publication postdates"):
        price_units(changed, (quantity(),))
    later = changed.model_copy(update={"as_known_on": date(2026, 3, 1)})
    result = price_units(later, (quantity(),))
    assert_that(result.total == Fraction(10001, 100))
    assert_that(result.rows[0].quote.known_from == date(2026, 1, 1))
    assert_that(result.rows[0].quantity.valued_on == date(2026, 2, 1))
    assert_that(later_source.published_on == date(2026, 3, 1))
    retrieved_later = source(
        published_on=date(2026, 3, 1),
        retrieved_at=datetime(2026, 3, 1, tzinfo=UTC),
    )
    later_copy = later.model_copy(
        update={"sources": SourceRegistry(records=(retrieved_later,))},
    )
    assert_that(price_units(later_copy, (quantity(),)).total == result.total)


def test_separate_overtime_rule_source_obeys_release_cutoff() -> None:
    """A rule-only source cannot bypass a condition release's knowledge date."""
    current = condition_release()
    later_source = source(
        source_id="overtime-rule",
        sha256="b" * 64,
        published_on=date(2026, 7, 1),
    )
    changed = current.model_copy(
        update={
            "as_known_at": date(2026, 6, 1),
            "sources": SourceRegistry(records=(*current.sources.records, later_source)),
        },
    )
    rule = overtime_rule().model_copy(
        update={
            "source_id": later_source.source_id,
            "source_sha256": later_source.sha256,
        },
    )
    with pytest.raises(ValueError, match="publication postdates"):
        cost_overtime_period(changed, period(), rule, (shift(2),), "UTC")
    later = changed.model_copy(update={"as_known_at": date(2026, 7, 1)})
    assert_that(
        cost_overtime_period(later, period(), rule, (shift(2),), "UTC").total
        == Decimal(125),
    )


def test_paid_leave_rule_source_obeys_policy_cutoff() -> None:
    """A standalone policy checks its own source and declared knowledge date."""
    later_source = source(
        published_on=date(2026, 11, 8),
        verified_through=date(2028, 1, 1),
    )
    current = policy(sources=SourceRegistry(records=(later_source,)))
    with pytest.raises(ValueError, match="publication postdates"):
        build_paid_leave(current, request())
    later = current.model_copy(update={"as_known_on": date(2026, 11, 8)})
    assert_that(
        build_paid_leave(later, request()).salary_equivalent_weeks == Fraction(18),
    )


def test_combined_availability_uses_the_quotation_cutoff() -> None:
    """A release without its own cutoff cannot hide later-known ordinary rates."""
    hourly = quote_release(quote(unit="hour", amount=Decimal(3)))
    event = quantity(unit="hour", quantity=Decimal(2))
    ordinary = example_release()
    later_source = ordinary.sources.records[0].model_copy(
        update={"published_on": date(2026, 3, 1)},
    )
    ordinary = ordinary.model_copy(
        update={"sources": SourceRegistry(records=(later_source,))},
    )
    work = AvailabilityWork(
        groups=(Fraction(1),),
        ordinary_components=("salary",),
        rounding_ties="half_up",
        basis="Synthetic work group",
    )
    with pytest.raises(ValueError, match="publication postdates"):
        price_hourly_availability(hourly, ordinary, event, work)
    later = hourly.model_copy(update={"as_known_on": date(2026, 3, 1)})
    assert_that(
        price_hourly_availability(later, ordinary, event, work).total == Fraction(56),
    )


def test_retrospective_authority_cannot_predate_source_publication() -> None:
    """A source cannot be asserted known before its recorded publication."""
    authority = RetrospectiveAuthority(
        entitlement_from=date(2026, 6, 1),
        entitlement_to=date(2026, 7, 1),
        known_from=date(2026, 6, 10),
        as_known_at=date(2026, 6, 20),
        citation="Synthetic retrospective authority",
        reviewed=True,
    )
    rule = period_rule(datetime(2026, 6, 3, tzinfo=UTC)).model_copy(
        update={"retrospective": authority},
    )
    later = SourceRegistry(records=(source(published_on=date(2026, 6, 11)),))
    with pytest.raises(ValueError, match="publication postdates"):
        first_full_period(rule, calendar(), later)
    available = SourceRegistry(records=(source(published_on=date(2026, 6, 10)),))
    assert_that(
        first_full_period(rule, calendar(), available).starts_at
        == calendar().boundaries[1],
    )


def test_retrospective_condition_uses_authority_known_from_date() -> None:
    """A release's later cutoff cannot backdate the authority's knowledge."""
    current = retrospective_release()
    later = current.sources.records[0].model_copy(
        update={"published_on": date(2026, 1, 2)},
    )
    changed = current.model_copy(update={"sources": SourceRegistry(records=(later,))})
    with pytest.raises(ValueError, match="publication postdates"):
        cost_condition_snapshot(changed, date(2025, 7, 1), Decimal(1))
    available = later.model_copy(update={"published_on": date(2026, 1, 1)})
    changed = current.model_copy(
        update={"sources": SourceRegistry(records=(available,))},
    )
    assert_that(
        cost_condition_snapshot(changed, date(2025, 7, 1), Decimal(1)).total
        == Decimal(50),
    )
