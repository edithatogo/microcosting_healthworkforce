# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Known source publication dates constrain every explicit knowledge cutoff."""

from datetime import date
from decimal import Decimal

import pytest

from microcosting_healthworkforce.assignment_costing import cost_assignment_snapshot
from microcosting_healthworkforce.condition_history import (
    ConditionHistory,
    ReleaseEdition,
)
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    cost_condition_snapshot,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_assignment_costing import CHANGE, timeline
from tests.test_roster_costing import release


def with_publication(current: ConditionRelease, published: date) -> ConditionRelease:
    """Keep the source scope and bytes while supplying its known publication date."""
    record = current.sources.records[0].model_copy(update={"published_on": published})
    return current.model_copy(update={"sources": SourceRegistry(records=(record,))})


def test_direct_release_rejects_future_source_at_explicit_cutoff() -> None:
    """A direct release cannot bypass the candidate builder's publication check."""
    current = with_publication(release(), date(2026, 7, 1))
    assert_that(
        ConditionRelease.model_validate(current.model_dump()).as_known_at is None,
    )
    with pytest.raises(ValueError, match="publication postdates"):
        ConditionRelease.model_validate(
            current.model_dump() | {"as_known_at": date(2026, 6, 1)},
        )
    admitted = ConditionRelease.model_validate(
        current.model_dump() | {"as_known_at": date(2026, 7, 1)},
    )
    # A later-known source can describe earlier work; neither date is inferred.
    assert_that(
        cost_condition_snapshot(admitted, date(2026, 2, 1), Decimal(1)).total
        == Decimal(50),
    )


def test_history_does_not_select_source_before_its_publication() -> None:
    """An older release without its own cutoff still obeys the edition cutoff."""
    current = with_publication(release(), date(2026, 7, 1))
    with pytest.raises(ValueError, match="publication postdates"):
        ConditionHistory(
            editions=(ReleaseEdition(release=current, known_from=date(2026, 1, 1)),),
        )
    history = ConditionHistory(
        editions=(ReleaseEdition(release=current, known_from=date(2026, 7, 1)),),
    )
    selected, pin = history.select(date(2026, 7, 1))
    assert_that(history.replay(pin) == selected)


def test_assignment_cutoff_applies_to_published_source() -> None:
    """A copied nested release cannot make a later publication known earlier."""
    current = timeline()
    first, second = current.states
    future = with_publication(second.release, date(2026, 7, 1))
    changed = current.model_copy(
        update={"states": (first, second.model_copy(update={"release": future}))},
    )
    with pytest.raises(ValueError, match="publication postdates"):
        cost_assignment_snapshot(changed, CHANGE, Decimal(1))
    allowed = changed.model_copy(update={"as_known_on": date(2026, 7, 1)})
    assert_that(
        cost_assignment_snapshot(allowed, CHANGE, Decimal(1)).total == Decimal(60),
    )


def test_unused_future_source_does_not_change_a_release_cutoff() -> None:
    """Publication checks apply to sources actually used by accepted conditions."""
    current = release()
    extra = current.sources.records[0].model_copy(
        update={"source_id": "unselected", "published_on": date(2026, 7, 1)},
    )
    admitted = ConditionRelease.model_validate(
        current.model_dump()
        | {
            "sources": SourceRegistry(records=(*current.sources.records, extra)),
            "as_known_at": date(2026, 6, 1),
        },
    )
    assert_that(
        cost_condition_snapshot(admitted, date(2026, 6, 1), Decimal(1)).total
        == Decimal(50),
    )
