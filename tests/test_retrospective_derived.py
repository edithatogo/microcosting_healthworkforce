# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Synthetic interaction of retrospective conditions and derived rules."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction

import pytest

from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.derived_components import (
    cost_derived_activity,
    cost_derived_snapshot,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_derived_components import rule
from tests.test_retrospective_conditions import retrospective_release
from tests.test_source_registry import source


def test_reviewed_retrospective_derived_component_static_dynamic() -> None:
    """A reviewed five-percent allowance uses the separately reviewed salary."""
    release = retrospective_release()
    authority = release.conditions[0].retrospective
    if authority is None:
        msg = "Test requires retrospective authority"
        raise ValueError(msg)
    allowance = rule("allowance", "allowance", ("salary",), "0.05").model_copy(
        update={"effective_from": date(2025, 6, 1), "retrospective": authority},
    )
    start = datetime(2025, 7, 1, 9, tzinfo=UTC)
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=2),
        resources=Decimal(1),
    )
    static = cost_derived_snapshot(release, start.date(), Decimal(2), (allowance,))
    dynamic = cost_derived_activity(release, activity, "UTC", (allowance,))
    assert_that(static.exact_total == dynamic.exact_total == Fraction(105))
    assert_that(static.rows[0].amount == Fraction(5))
    for changes, match in (
        ({"retrospective": None}, "scope"),
        ({"source_sha256": "b" * 64}, "hash"),
        (
            {
                "retrospective": authority.model_copy(
                    update={"as_known_at": date(2026, 3, 1)},
                ),
            },
            "knowledge date",
        ),
        (
            {
                "retrospective": authority.model_copy(
                    update={"entitlement_from": date(2025, 8, 1)},
                ),
            },
            "interval",
        ),
    ):
        with pytest.raises(ValueError, match=match):
            cost_derived_snapshot(
                release,
                start.date(),
                Decimal(1),
                (allowance.model_copy(update=changes),),
            )


def test_historical_derived_source_allows_later_review() -> None:
    """The rule's historical authority need not remain in force at review."""
    original = retrospective_release()
    authority = original.conditions[0].retrospective
    if authority is None:
        msg = "Test requires retrospective authority"
        raise ValueError(msg)
    authority = authority.model_copy(update={"as_known_at": date(2026, 12, 4)})
    expired = source(
        source_id="synthetic-derived-award",
        sha256="b" * 64,
        effective_to=date(2026, 6, 1),
        verified_through=date(2026, 6, 1),
    )
    release = ConditionRelease.model_validate(
        original.model_dump()
        | {
            "as_known_at": authority.as_known_at,
            "sources": SourceRegistry(records=(source(), expired)),
            "conditions": tuple(
                item.model_copy(update={"retrospective": authority})
                for item in original.conditions
            ),
        },
    )
    allowance = rule("allowance", "allowance", ("salary",), "0.05").model_copy(
        update={
            "effective_from": date(2025, 6, 1),
            "source_id": expired.source_id,
            "source_sha256": expired.sha256,
            "retrospective": authority,
        },
    )
    start = datetime(2025, 7, 1, 9, tzinfo=UTC)
    activity = Activity(
        activity_id="shift",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=2),
        resources=Decimal(1),
    )
    static = cost_derived_snapshot(release, start.date(), Decimal(2), (allowance,))
    dynamic = cost_derived_activity(release, activity, "UTC", (allowance,))
    assert_that(static.exact_total == dynamic.exact_total == Fraction(105))
    late_source = expired.model_copy(
        update={"retrieved_at": datetime(2026, 12, 5, tzinfo=UTC)},
    )
    late_release = ConditionRelease.model_validate(
        release.model_dump()
        | {"sources": SourceRegistry(records=(source(), late_source))},
    )
    with pytest.raises(ValueError, match="retrieval"):
        cost_derived_snapshot(late_release, start.date(), Decimal(2), (allowance,))
    with pytest.raises(ValueError, match="hash"):
        cost_derived_snapshot(
            release,
            start.date(),
            Decimal(2),
            (allowance.model_copy(update={"source_sha256": "c" * 64}),),
        )
    with pytest.raises(ValueError, match="coverage"):
        cost_derived_snapshot(release, date(2026, 7, 1), Decimal(2), (allowance,))
