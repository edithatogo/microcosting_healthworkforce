# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Knowledge-dated costing cannot use source captures from the future."""

from datetime import UTC, date, datetime
from decimal import Decimal
from fractions import Fraction

import pytest

from microcosting_healthworkforce.availability_fee import (
    AvailabilityWork,
    price_hourly_availability,
)
from microcosting_healthworkforce.capped_overtime import (
    DailyHistory,
    cost_capped_daily_overtime,
)
from microcosting_healthworkforce.condition_history import (
    ConditionHistory,
    ReleaseEdition,
)
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    cost_condition_snapshot,
)
from microcosting_healthworkforce.derived_components import cost_derived_snapshot
from microcosting_healthworkforce.minimum_engagement import cost_minimum_engagement
from microcosting_healthworkforce.pay_period_effective import (
    RetrospectiveAuthority,
    first_full_period,
)
from microcosting_healthworkforce.roster_costing import cost_overtime_period
from microcosting_healthworkforce.rule_interaction import (
    InteractionRules,
    cost_minimum_with_overtime,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_capped_overtime import rule as capped_rule
from tests.test_derived_components import rule as derived_rule
from tests.test_minimum_engagement import example_release
from tests.test_minimum_engagement import rule as minimum_rule
from tests.test_overtime_payroll_divisor import shift
from tests.test_pay_period_effective import calendar
from tests.test_pay_period_effective import rule as period_rule
from tests.test_retrospective_conditions import retrospective_release
from tests.test_roster_costing import period, release
from tests.test_roster_costing import rule as overtime_rule
from tests.test_source_registry import source
from tests.test_unit_quotes import quantity, quote
from tests.test_unit_quotes import release as quote_release

HOURLY_SALARY = Decimal(50)


def test_direct_release_requires_captured_source_at_its_cutoff() -> None:
    """Later capture cannot support a frozen earlier release or snapshot."""
    late = source(retrieved_at=datetime(2026, 3, 1, tzinfo=UTC))
    draft = release().model_copy(update={"sources": SourceRegistry(records=(late,))})
    early = draft.model_copy(update={"as_known_at": date(2026, 2, 1)})
    with pytest.raises(ValueError, match="retriev"):
        ConditionRelease.model_validate_json(early.model_dump_json())
    with pytest.raises(ValueError, match="retriev"):
        cost_condition_snapshot(early, date(2026, 2, 1), Decimal(1))
    later = draft.model_copy(update={"as_known_at": date(2026, 3, 1)})
    assert_that(
        cost_condition_snapshot(later, date(2026, 2, 1), Decimal(1)).total
        == HOURLY_SALARY,
    )
    assert_that(
        cost_condition_snapshot(draft, date(2026, 2, 1), Decimal(1)).total
        == HOURLY_SALARY,
    )


def test_history_checks_capture_on_the_edition_date_not_the_work_date() -> None:
    """An unversioned legacy release cannot be backdated through a history."""
    late = source(retrieved_at=datetime(2026, 3, 1, tzinfo=UTC))
    draft = release().model_copy(update={"sources": SourceRegistry(records=(late,))})
    with pytest.raises(ValueError, match="retriev"):
        ConditionHistory(
            editions=(ReleaseEdition(release=draft, known_from=date(2026, 2, 1)),),
        )
    history = ConditionHistory(
        editions=(ReleaseEdition(release=draft, known_from=date(2026, 3, 1)),),
    )
    selected, pin = history.select(date(2026, 3, 1))
    assert_that(
        cost_condition_snapshot(selected, date(2026, 2, 1), Decimal(1)).total
        == HOURLY_SALARY,
    )
    assert_that(history.replay(pin).release_id == draft.release_id)


@pytest.mark.parametrize("late_kind", ["retrieval", "publication"])
def test_history_rejects_later_rule_only_sources(late_kind: str) -> None:
    """A frozen undated release cannot acquire a later rule through its registry."""
    changes: dict[str, object] = {
        "source_id": "late-rule",
        "sha256": "b" * 64,
    }
    if late_kind == "retrieval":
        changes["retrieved_at"] = datetime(2026, 7, 1, tzinfo=UTC)
    else:
        changes["published_on"] = date(2026, 7, 1)
    late = source(**changes)
    base = release()
    draft = base.model_copy(
        update={"sources": SourceRegistry(records=(*base.sources.records, late))},
    )
    with pytest.raises(ValueError, match=r"retriev|publication"):
        ConditionHistory(
            editions=(ReleaseEdition(release=draft, known_from=date(2026, 2, 1)),),
        )
    history = ConditionHistory(
        editions=(ReleaseEdition(release=draft, known_from=date(2026, 7, 1)),),
    )
    selected, _ = history.select(date(2026, 7, 1))
    assert_that(_rule_result("overtime", selected) is not None)


@pytest.mark.parametrize("status", ["different_scope", "unresolved"])
def test_history_retains_unusable_later_leads(status: str) -> None:
    """A later lead that cannot be selected for this scope is not an active rule."""
    changes: dict[str, object] = {
        "source_id": "unusable-lead",
        "retrieved_at": datetime(2026, 7, 1, tzinfo=UTC),
        "published_on": date(2026, 7, 1),
    }
    if status == "different_scope":
        changes["employers"] = ("Another employer",)
    else:
        changes["applicability"] = "unresolved"
    other = source(**changes)
    base = release()
    draft = base.model_copy(
        update={"sources": SourceRegistry(records=(*base.sources.records, other))},
    )
    history = ConditionHistory(
        editions=(ReleaseEdition(release=draft, known_from=date(2026, 2, 1)),),
    )
    assert_that(history.select(date(2026, 2, 1))[0].release_id == draft.release_id)


def test_unused_late_source_does_not_block_a_condition_release() -> None:
    """A registry can hold future leads without admitting them to a release."""
    late = source(source_id="unrelated", retrieved_at=datetime(2026, 7, 1, tzinfo=UTC))
    base = release()
    draft = base.model_copy(
        update={
            "as_known_at": date(2026, 6, 1),
            "sources": SourceRegistry(records=(*base.sources.records, late)),
        },
    )
    assert_that(
        cost_condition_snapshot(draft, date(2026, 6, 2), Decimal(1)).total
        == HOURLY_SALARY,
    )


def _rule_result(kind: str, current: ConditionRelease) -> object:
    """Exercise a separately sourced rule against the release cutoff."""
    binding = {"source_id": "late-rule", "source_sha256": "b" * 64}
    if kind == "overtime":
        return cost_overtime_period(
            current,
            period(),
            overtime_rule().model_copy(update=binding),
            (shift(2),),
            "UTC",
        )
    if kind == "minimum":
        return cost_minimum_engagement(
            current,
            minimum_rule().model_copy(update=binding),
            shift(2),
            "UTC",
        )
    if kind == "capped":
        return cost_capped_daily_overtime(
            current,
            capped_rule().model_copy(update=binding),
            shift(2),
            "UTC",
            DailyHistory(prior_hours=Decimal(0), complete=True),
        )
    if kind == "derived":
        rule = derived_rule("a", "allowance", ("salary",), "0.05").model_copy(
            update=binding,
        )
        return cost_derived_snapshot(current, date(2026, 6, 2), Decimal(1), (rule,))
    if kind == "interaction":
        rules = InteractionRules(
            method="worked_overtime_ordinary_minimum_v1",
            minimum=minimum_rule(),
            overtime=overtime_rule(),
            rule_id="interaction",
            source_id="late-rule",
            source_sha256="b" * 64,
            citation="synthetic interaction",
            effective_from=date(2026, 1, 1),
            effective_to=date(2027, 1, 1),
            reviewed=True,
        )
        return cost_minimum_with_overtime(current, period(), rules, shift(2), "UTC")
    msg = "Unknown test rule"
    raise ValueError(msg)


@pytest.mark.parametrize(
    "kind",
    ["overtime", "minimum", "capped", "derived", "interaction"],
)
def test_separate_rule_requires_capture_by_release_cutoff(kind: str) -> None:
    """A rule-only source cannot bypass the condition release's cutoff."""
    late = source(
        source_id="late-rule",
        sha256="b" * 64,
        retrieved_at=datetime(2026, 7, 1, tzinfo=UTC),
    )
    base = release()
    earlier = base.model_copy(
        update={
            "as_known_at": date(2026, 6, 1),
            "sources": SourceRegistry(records=(*base.sources.records, late)),
        },
    )
    with pytest.raises(ValueError, match="retriev"):
        _rule_result(kind, earlier)
    later = earlier.model_copy(update={"as_known_at": date(2026, 7, 1)})
    assert_that(_rule_result(kind, later) is not None)


def test_combined_availability_checks_ordinary_source_capture() -> None:
    """An undated ordinary release cannot bypass the quote knowledge cutoff."""
    hourly = quote_release(quote(unit="hour", amount=Decimal(3)))
    event = quantity(unit="hour", quantity=Decimal(2))
    ordinary = example_release()
    late = source(retrieved_at=datetime(2026, 3, 1, tzinfo=UTC))
    ordinary = ordinary.model_copy(update={"sources": SourceRegistry(records=(late,))})
    work = AvailabilityWork(
        groups=(Fraction(1),),
        ordinary_components=("salary",),
        rounding_ties="half_up",
        basis="Synthetic work group",
    )
    with pytest.raises(ValueError, match="retriev"):
        price_hourly_availability(hourly, ordinary, event, work)
    later = hourly.model_copy(update={"as_known_on": date(2026, 3, 1)})
    assert_that(
        price_hourly_availability(later, ordinary, event, work).total == Fraction(56),
    )


def test_retrospective_source_capture_is_bounded_by_review_not_first_known() -> None:
    """An earlier published authority may be captured after its first-known date."""
    current = retrospective_release()
    later = source(
        retrieved_at=datetime(2026, 1, 15, tzinfo=UTC),
        published_on=date(2025, 12, 31),
    )
    changed = current.model_copy(update={"sources": SourceRegistry(records=(later,))})
    assert_that(
        cost_condition_snapshot(changed, date(2025, 7, 1), Decimal(1)).total
        == HOURLY_SALARY,
    )
    too_late = later.model_copy(
        update={"retrieved_at": datetime(2026, 2, 2, tzinfo=UTC)},
    )
    changed = current.model_copy(
        update={"sources": SourceRegistry(records=(too_late,))},
    )
    with pytest.raises(ValueError, match="retriev"):
        cost_condition_snapshot(changed, date(2025, 7, 1), Decimal(1))


def test_retrospective_pay_period_checks_capture_by_review_date() -> None:
    """A pay-period authority cannot use a source captured after its review."""
    authority = RetrospectiveAuthority(
        entitlement_from=date(2026, 6, 1),
        entitlement_to=date(2026, 7, 1),
        known_from=date(2026, 6, 10),
        as_known_at=date(2026, 6, 20),
        citation="Synthetic retrospective clause",
        reviewed=True,
    )
    rule = period_rule(datetime(2026, 6, 3, tzinfo=UTC)).model_copy(
        update={"retrospective": authority},
    )
    known = source(
        published_on=date(2026, 6, 10),
        retrieved_at=datetime(2026, 6, 15, tzinfo=UTC),
    )
    assert_that(
        first_full_period(rule, calendar(), SourceRegistry(records=(known,))).starts_at
        == calendar().boundaries[1],
    )
    late = known.model_copy(update={"retrieved_at": datetime(2026, 6, 21, tzinfo=UTC)})
    with pytest.raises(ValueError, match="retriev"):
        first_full_period(rule, calendar(), SourceRegistry(records=(late,)))
