# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check exact settlement and rejection of overlapping payroll credits."""

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.adjustment_settlement import (
    AdjustmentLine,
    AdjustmentSettlement,
    RetrospectiveAdjustment,
    reconcile_adjustment,
    reconcile_retrospective_adjustment,
)
from microcosting_healthworkforce.capped_overtime import (
    DailyHistory,
    cost_capped_daily_overtime,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from tests.checks import assert_that
from tests.test_capped_overtime import activity, release, rule


def test_settlement_retains_signed_lines_and_separate_cash_date() -> None:
    """Reconcile reviewed credits without treating a future payment as observed."""
    line = AdjustmentLine(
        line_id="first",
        component="salary",
        starts_on=date(2026, 1, 1),
        ends_on=date(2026, 1, 15),
        entitled=Decimal("110.05"),
        credited=Decimal("108.01"),
        entitlement_evidence="synthetic entitlement",
        credit_evidence="synthetic credit",
    )
    next_line = line.model_copy(
        update={
            "line_id": "second",
            "starts_on": date(2026, 1, 15),
            "ends_on": date(2026, 1, 29),
            "credited": Decimal("111.05"),
        },
    )
    request = AdjustmentSettlement(
        case_id="synthetic",
        currency="AUD",
        crystallised_on=date(2026, 3, 1),
        reviewed_on=date(2026, 3, 2),
        as_known_on=date(2026, 3, 3),
        planned_payment_on=date(2026, 4, 1),
        review_evidence="synthetic review",
        lines=(line, next_line),
    )
    result = reconcile_adjustment(request)
    assert_that(result.differences == (Fraction(51, 25), Fraction(-1)))
    assert_that(result.net_difference == Fraction(26, 25))
    assert_that(result.request == request)
    duplicate = next_line.model_copy(update={"line_id": " first "})
    with pytest.raises(ValueError, match="Duplicate adjustment line identity"):
        reconcile_adjustment(
            request.model_copy(update={"lines": (line, duplicate)}),
        )
    overlapping = line.model_copy(update={"line_id": "copy", "component": " salary "})
    with pytest.raises(ValueError, match="Overlapping"):
        reconcile_adjustment(
            request.model_copy(update={"lines": (line, overlapping)}),
        )


def pharmacy_transition() -> tuple[RetrospectiveAdjustment, SourceRegistry]:
    """Load the shipped hypothetical comparison and its held source metadata."""
    root = Path(__file__).resolve().parents[1]
    case = root / "examples/dapane/nt-pharmacy-transition-synthetic.json"
    payload = TypeAdapter(dict[str, object]).validate_json(case.read_bytes())
    return (
        RetrospectiveAdjustment.model_validate_json(json.dumps(payload["request"])),
        SourceRegistry.model_validate_json(json.dumps(payload["sources"])),
    )


def test_pharmacy_transition_preserves_components_and_effective_boundary() -> None:
    """An earlier comparison is joined to the source effective at crystallisation."""
    request, sources = pharmacy_transition()
    result = reconcile_retrospective_adjustment(request, sources)
    assert_that(result.differences == (Fraction(900), Fraction(1000)))
    assert_that(result.net_difference == Fraction(1900))
    assert_that(result.request == request)
    assert_that(result.source.sha256 == request.source_sha256)
    assert_that(result.source.effective_from == date(2026, 5, 13))
    assert_that(result.request.authority.entitlement_from == date(2026, 2, 6))
    assert_that(result.request.settlement.planned_payment_on is None)


def test_retrospective_adjustment_rejects_dates_outside_the_review() -> None:
    """The authorised work interval and authority availability are both binding."""
    request, sources = pharmacy_transition()
    first, *other = request.settlement.lines
    after_transition = first.model_copy(update={"ends_on": date(2026, 5, 14)})
    invalid_window = request.settlement.model_copy(
        update={"lines": (after_transition, *other)},
    )
    with pytest.raises(ValueError, match="retrospective entitlement interval"):
        reconcile_retrospective_adjustment(
            request.model_copy(update={"settlement": invalid_window}),
            sources,
        )
    early_review = request.settlement.model_copy(
        update={"reviewed_on": date(2026, 5, 14)},
    )
    with pytest.raises(ValueError, match="knowledge"):
        reconcile_retrospective_adjustment(
            request.model_copy(update={"settlement": early_review}),
            sources,
        )


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"source_sha256": "0" * 64}, "source hash"),
        (
            {"classification": "Unmatched staff classification"},
            "verified source coverage",
        ),
    ],
)
def test_retrospective_source_binding(
    changes: dict[str, str],
    message: str,
) -> None:
    """An authority for a different scope or source edition cannot settle amounts."""
    request, sources = pharmacy_transition()
    with pytest.raises(ValueError, match=message):
        reconcile_retrospective_adjustment(
            request.model_copy(update=changes),
            sources,
        )


def test_settlement_accepts_exact_fractional_entitlement() -> None:
    """The settlement consumes an upstream rational result without decimal rounding."""
    request, _sources = pharmacy_transition()
    line = request.settlement.lines[0].model_copy(
        update={"entitled": Fraction(10000, 3)},
    )
    settlement = request.settlement.model_copy(update={"lines": (line,)})
    result = reconcile_adjustment(settlement)
    assert_that(result.net_difference == Fraction(4600, 3))
    replay = AdjustmentSettlement.model_validate_json(settlement.model_dump_json())
    assert_that(reconcile_adjustment(replay) == result)


def test_time_off_cash_settlement_uses_entitlement_not_base_adjustment() -> None:
    """Settle the cash credit while retaining the time-off hours separately."""
    shift = activity()
    overtime = cost_capped_daily_overtime(
        release(),
        rule().model_copy(update={"time_off_cash_multiplier": Decimal("1.5")}),
        shift,
        "UTC",
        DailyHistory(prior_hours=Decimal(0), complete=True),
    )
    entitled = Decimal(240)
    assert_that(overtime.time_off_cash == Fraction(entitled))
    assert_that(overtime.adjustments[0].adjustment == Fraction(40))
    assert_that(overtime.time_off_hours == Fraction(4))
    worked_on = shift.starts_at.date()
    result = reconcile_adjustment(
        AdjustmentSettlement(
            case_id="synthetic-holiday",
            currency="AUD",
            crystallised_on=worked_on,
            reviewed_on=worked_on,
            as_known_on=worked_on,
            planned_payment_on=None,
            review_evidence="synthetic payroll review",
            lines=(
                AdjustmentLine(
                    line_id="holiday-cash",
                    component="overtime cash",
                    starts_on=worked_on,
                    ends_on=date(2026, 6, 3),
                    entitled=entitled,
                    credited=Decimal(210),
                    entitlement_evidence="synthetic time-off cash entitlement",
                    credit_evidence="synthetic payroll posting",
                ),
            ),
        ),
    )
    assert_that(result.net_difference == Fraction(30))
