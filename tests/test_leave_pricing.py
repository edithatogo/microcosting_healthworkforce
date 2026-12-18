# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compose leave exposure with exact selected hours and dated source prices."""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from typing import Literal
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.leave_cli import LeaveCostRequest, LeaveCostRun
from microcosting_healthworkforce.leave_cli import main as leave_main
from microcosting_healthworkforce.leave_pricing import (
    AdvanceLeaveTermination,
    AdvanceLoadingPrices,
    AdvanceLoadingTiming,
    LeaveLoadingComparison,
    LeaveLoadingMoneyCap,
    LeavePriceSelection,
    SeparationLoadingEligibility,
    VictorianLeaveLoadingComparison,
    WeekendLeaveShift,
    allocate_leave_loading_hours,
    combined_leave_hours,
    nsw_examination_leave_days,
    nsw_face_to_face_study_leave_guide,
    nsw_general_shift_leave_credit,
    nsw_online_study_leave_hours,
    nsw_research_study_leave_guide,
    price_advance_loading,
    price_leave_loading,
    price_paid_leave,
    price_separation_loading,
    price_vic_scientist_development_time_in_lieu,
    qualifying_shift_leave_credit,
    sa_development_leave_balance,
    sa_development_travel_balance,
    sa_part_time_study_block_days,
    sa_part_time_study_paid_hours,
    select_leave_loading_alternative,
    vic_hama_historical_study_leave_hours,
    vic_scientist_development_credit_balance,
    vic_scientist_development_time_in_lieu_value,
    vic_scientist_ungranted_development_leave_credit,
    victorian_hama_additional_leave_weeks,
    victorian_hama_leave_loading,
    victorian_hama_weekend_termination_pay,
    victorian_medical_scientist_leave_loading,
    victorian_medical_scientist_weekend_leave_credit,
    wa_pacts_development_balance,
)
from microcosting_healthworkforce.paid_leave import PaidLeaveSchedule, build_paid_leave
from tests.checks import assert_that
from tests.test_normal_pay import allowance, exposure, prices, selection
from tests.test_paid_leave import policy, request
from tests.test_unit_quotes import quantity, quote, release
lazy from microcosting_healthworkforce.leave_pricing import PricedLeave
lazy from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease

START = date(2026, 11, 7)
MID = START + timedelta(weeks=1)
END = START + timedelta(weeks=2)


def schedule(mode: str = "half") -> PaidLeaveSchedule:
    """One full-pay-equivalent week over two approved calendar weeks."""
    return build_paid_leave(
        policy(full_pay_weeks=1, paid_accrual_limit_weeks=1),
        request(
            starts_on=START,
            approved_ends_on=END,
            payment_mode=mode,
            split_on=(MID,),
            advance_payment_on=START - timedelta(days=1) if mode == "advance" else None,
        ),
    )


def choices(
    leave: PaidLeaveSchedule,
    *,
    second_quote: str = "salary",
    mode: Literal["dated_row_start", "explicit_snapshot"] = "dated_row_start",
) -> tuple[LeavePriceSelection, ...]:
    """Select exact row exposures and a declared snapshot/dated method."""
    return tuple(
        LeavePriceSelection(
            starts_on=row.starts_on,
            ends_on=row.ends_on,
            valuation_method=mode,
            valuation_basis="Synthetic explicit valuation scenario",
            pricing=exposure(
                quantity_id=f"row-{i}",
                quote_id="salary" if i == 0 else second_quote,
                week_quantity=row.salary_equivalent_weeks,
                valued_on=row.starts_on if mode == "dated_row_start" else START,
            ),
            allowances=(),
        )
        for i, row in enumerate(leave.rows)
    )


def dated_prices() -> UnitQuoteRelease:
    """Declare an hourly price change without inferring allowance proration."""
    old = quote(
        quote_id="salary",
        component="salary",
        unit="hour",
        amount=Decimal(30),
        ends_on=MID,
    )
    new = quote(
        quote_id="salary-new",
        component="salary",
        unit="hour",
        amount=Decimal(40),
        starts_on=MID,
    )
    return prices().model_copy(update={"quotes": (old, new)})


def test_dated_half_pay_retains_exact_cost_and_independent_state() -> None:
    """Half-week exposures at30/40 cost73500/73, unaffected by Decimal precision."""
    leave = schedule()
    with localcontext() as context:
        context.prec = 3
        result = price_paid_leave(
            dated_prices(),
            selection(),
            leave,
            choices(leave, second_quote="salary-new"),
        )
    assert_that(result.total == Fraction(73500, 73))
    assert_that(result.schedule == leave)
    assert_that(result.schedule.paid_entitlement_debit_weeks is None)
    assert_that(result.schedule.accrual_exposure_weeks == Fraction(1))
    assert_that(
        [r.pricing.pricing.rows[0].quantity.quantity for r in result.rows]
        == [Fraction(1050, 73)] * 2,
    )


def test_full_half_and_advance_share_constant_price_exposure() -> None:
    """An advance instruction adds no extra salary; unpaid exposure remains zero."""
    results: list[PricedLeave] = []
    for mode in ("full", "half", "advance"):
        leave = schedule(mode)
        results.append(price_paid_leave(prices(), selection(), leave, choices(leave)))
    assert_that([r.total for r in results] == [Fraction(63000, 73)] * 3)
    assert_that(results[0].schedule.accrual_exposure_weeks is None)
    assert_that(results[2].schedule.advance_instruction is not None)
    assert_that(results[0].rows[1].pricing.pricing.total == 0)


def test_snapshot_prices_can_explicitly_hold_prices_fixed() -> None:
    """A declared counterfactual differs from using a price outside its dated row."""
    leave = schedule()
    result = price_paid_leave(
        dated_prices(),
        selection(),
        leave,
        choices(leave, mode="explicit_snapshot"),
    )
    assert_that(result.total == Fraction(63000, 73))
    with pytest.raises(ValueError, match="cover"):
        price_paid_leave(dated_prices(), selection(), leave, choices(leave))


def test_allowances_keep_their_units_and_are_not_scaled_by_half_pay() -> None:
    """An explicitly supplied half-fortnight costs100.01/2 once on each row."""
    leave = schedule()
    selected = choices(leave)
    selected = tuple(
        c.model_copy(
            update={
                "allowances": (
                    allowance().model_copy(
                        update={
                            "quantity_id": f"allowance-{i}",
                            "valued_on": c.starts_on,
                        },
                    ),
                ),
            },
        )
        for i, c in enumerate(selected)
    )
    result = price_paid_leave(
        prices(quote(quote_id="development", component="development")),
        selection(),
        leave,
        selected,
    )
    assert_that(result.total == Fraction(63000, 73) + Fraction(10001, 100))
    duplicate = selected[1].model_copy(update={"allowances": selected[0].allowances})
    with pytest.raises(ValueError, match="quantity identity"):
        price_paid_leave(prices(), selection(), leave, (selected[0], duplicate))


def test_forged_totals_are_rebuilt_before_pricing() -> None:
    """Dataclass totals and rows never replace original policy/history evidence."""
    leave = schedule()
    forged = replace(leave, salary_equivalent_weeks=Fraction(999), rows=())
    result = price_paid_leave(prices(), selection(), forged, choices(leave))
    assert_that(result.schedule == leave)
    assert_that(result.total == Fraction(63000, 73))


@pytest.mark.parametrize("case", ["missing", "duplicate", "wrong_weeks", "wrong_date"])
def test_incomplete_or_mismatched_price_selections_fail(case: str) -> None:
    """No schedule segment can disappear or be priced with another exposure."""
    leave = schedule()
    selected = choices(leave)
    if case == "missing":
        selected = selected[:1]
    elif case == "duplicate":
        selected = (selected[0], selected[0])
    elif case == "wrong_weeks":
        selected = (
            selected[0].model_copy(
                update={
                    "pricing": selected[0].pricing.model_copy(
                        update={"week_quantity": Fraction(1)},
                    ),
                },
            ),
            selected[1],
        )
    else:
        selected = (
            selected[0].model_copy(
                update={
                    "pricing": selected[0].pricing.model_copy(
                        update={"valued_on": MID},
                    ),
                },
            ),
            selected[1],
        )
    with pytest.raises(ValueError, match=r"interval|equivalent|valuation"):
        price_paid_leave(prices(), selection(), leave, selected)


@pytest.mark.parametrize("case", ["scope", "knowledge", "commencement"])
def test_source_scope_knowledge_and_leave_start_must_match(case: str) -> None:
    """Individually valid inputs from different contexts cannot be combined."""
    leave = schedule()
    if case == "scope":
        changed = leave.policy.model_copy(update={"classification": "Different"})
        leave = replace(leave, policy=changed)
    elif case == "knowledge":
        leave = replace(
            leave,
            policy=leave.policy.model_copy(
                update={
                    "as_known_on": date(2026, 11, 8),
                },
            ),
        )
    else:
        leave = build_paid_leave(
            leave.policy,
            leave.request.model_copy(
                update={
                    "starts_on": START + timedelta(days=1),
                    "split_on": (),
                },
            ),
        )
    with pytest.raises(ValueError, match=r"scope|commencement"):
        price_paid_leave(prices(), selection(), leave, choices(leave))


def test_dated_price_boundary_requires_an_explicit_schedule_split() -> None:
    """A snapshot at the first day cannot hide a price change inside a row."""
    leave = build_paid_leave(
        schedule().policy.model_copy(update={"paid_accrual_limit_weeks": 2}),
        schedule().request.model_copy(
            update={"split_on": ()},
        ),
    )
    assert_that(len(leave.rows) == 1)
    with pytest.raises(ValueError, match="cover"):
        price_paid_leave(dated_prices(), selection(), leave, choices(leave))


def test_constant_price_segmentation_preserves_total() -> None:
    """Splitting a half-pay interval changes neither exact hours nor total cost."""
    split = build_paid_leave(
        schedule().policy.model_copy(update={"paid_accrual_limit_weeks": 2}),
        schedule().request,
    )
    whole = build_paid_leave(
        split.policy,
        split.request.model_copy(
            update={"split_on": ()},
        ),
    )
    assert_that(
        [(r.starts_on, r.ends_on) for r in split.rows] == [(START, MID), (MID, END)],
    )
    assert_that(len(whole.rows) == 1)
    left = price_paid_leave(prices(), selection(), split, choices(split))
    right = price_paid_leave(prices(), selection(), whole, choices(whole))
    assert_that(left.total == right.total == Fraction(63000, 73))


def test_base_inclusions_still_reject_an_added_allowance() -> None:
    """The bridge preserves the existing normal-pay double-counting guard."""
    leave = schedule()
    selected = choices(leave)
    first = selected[0].model_copy(
        update={
            "pricing": selected[0].pricing.model_copy(
                update={
                    "base_included_components": ("development",),
                },
            ),
            "allowances": (allowance(),),
        },
    )
    with pytest.raises(ValueError, match="included"):
        price_paid_leave(
            prices(quote(quote_id="development", component="development")),
            selection(),
            leave,
            (first, selected[1]),
        )


def test_choice_json_roundtrip_preserves_rational_exposure() -> None:
    """Strict JSON fractions survive nested request validation without coercion."""
    leave = schedule()
    selected = tuple(
        LeavePriceSelection.model_validate_json(c.model_dump_json())
        for c in choices(leave)
    )
    result = price_paid_leave(prices(), selection(), leave, selected)
    assert_that(result.total == Fraction(63000, 73))


def test_loading_cap_preserves_prior_consumption_and_partial_portion() -> None:
    """Only the remaining eligible hours receive the loading."""
    loaded = allocate_leave_loading_hours(
        (Fraction(38), Fraction(38), Fraction(38)),
        Fraction(152),
        Fraction(181, 2),
    )
    assert_that(loaded == (Fraction(38), Fraction(47, 2), Fraction(0)))
    with pytest.raises(ValueError, match="prior cap consumption"):
        allocate_leave_loading_hours((Fraction(38),), Fraction(152), Fraction(153))


def test_capped_loading_prices_separately_across_dated_quotes() -> None:
    """Compose reviewed loading-hour assumptions with dated leave prices."""
    leave = schedule()
    selected = choices(leave, second_quote="salary-new")
    release = dated_prices()
    loading_quotes = (
        quote(
            quote_id="loading-old",
            component="leave_loading",
            unit="hour",
            amount=Decimal("5.25"),
            ends_on=MID,
        ),
        quote(
            quote_id="loading-new",
            component="leave_loading",
            unit="hour",
            amount=Decimal(7),
            starts_on=MID,
        ),
    )
    release = release.model_copy(update={"quotes": (*release.quotes, *loading_quotes)})
    hours = allocate_leave_loading_hours(
        (Fraction(10), Fraction(10)),
        Fraction(20),
        Fraction(5),
    )
    with_loading = tuple(
        choice.model_copy(
            update={
                "allowances": (
                    allowance().model_copy(
                        update={
                            "quantity_id": price.quote_id,
                            "quote_id": price.quote_id,
                            "unit": "hour",
                            "quantity": quantity,
                            "valued_on": choice.starts_on,
                        },
                    ),
                ),
            },
        )
        for choice, price, quantity in zip(selected, loading_quotes, hours, strict=True)
    )
    result = price_paid_leave(release, selection(), leave, with_loading)
    assert_that(
        [row.pricing.pricing.rows[1].cost for row in result.rows]
        == [Fraction("52.5"), Fraction(35)],
    )
    assert_that(result.total == Fraction(73500, 73) + Fraction("87.5"))
    cap = LeaveLoadingMoneyCap(
        starts_on=date(2026, 1, 1),
        ends_on=date(2027, 1, 1),
        maximum=Decimal(80),
        prior_paid=Decimal(20),
        evidence="Synthetic reviewed cap",
    )
    accrued = tuple(
        choice.model_copy(update={"loading_accrued_on": cap.starts_on})
        for choice in with_loading
    )
    capped = price_paid_leave(release, selection(), leave, accrued, loading_cap=cap)
    with pytest.raises(ValueError, match="accrual date within"):
        price_paid_leave(release, selection(), leave, with_loading, loading_cap=cap)
    outside = accrued[1].model_copy(update={"loading_accrued_on": cap.ends_on})
    with pytest.raises(ValueError, match="accrual date within"):
        price_paid_leave(
            release,
            selection(),
            leave,
            (accrued[0], outside),
            loading_cap=cap,
        )
    assert_that(capped.loading_cap == cap)
    assert_that([row.loading_reduction for row in capped.rows] == [0, Fraction("27.5")])
    assert_that(capped.total == Fraction(73500, 73) + 60)
    with pytest.raises(ValueError, match="separately priced hourly"):
        price_paid_leave(release, selection(), leave, selected, loading_cap=cap)

    older = cap.model_copy(update={"ends_on": MID, "maximum": Decimal(50)})
    newer = cap.model_copy(
        update={"starts_on": MID, "maximum": Decimal(40), "prior_paid": Decimal(10)},
    )
    split = (
        accrued[0],
        accrued[1].model_copy(update={"loading_accrued_on": MID}),
    )
    dated = price_paid_leave(
        release,
        selection(),
        leave,
        split,
        loading_cap=(older, newer),
    )
    assert_that(dated.loading_caps == (older, newer))
    assert_that([row.loading_reduction for row in dated.rows] == [Fraction("22.5"), 5])
    assert_that(dated.total == Fraction(73500, 73) + 60)
    with pytest.raises(ValueError, match="nonoverlapping"):
        price_paid_leave(
            release,
            selection(),
            leave,
            split,
            loading_cap=(cap, newer),
        )


def test_loading_applies_hours_and_money_caps_independently() -> None:
    """A monetary cap can bind even while eligible hours remain."""
    hours = allocate_leave_loading_hours(
        (Fraction(10), Fraction(10), Fraction(5)),
        Fraction(20),
        Fraction(5),
    )
    rates = (Fraction("5.25"), Fraction(7), Fraction(8))
    result = price_leave_loading(hours, rates, Fraction(80), Fraction(20))
    assert_that(hours == (Fraction(10), Fraction(5), Fraction(0)))
    assert_that(result == (Fraction("52.50"), Fraction("7.50"), Fraction(0)))
    with pytest.raises(ValueError, match="prior payments"):
        price_leave_loading(hours, rates, Fraction(80), Fraction(81))


@pytest.mark.parametrize(("penalties", "expected"), [(0, 200), (200, 200), (250, 250)])
def test_cash_loading_selects_the_higher_amount(penalties: int, expected: int) -> None:
    """Compare two amounts from the same leave exposure without adding them."""
    result = select_leave_loading_alternative(
        Fraction(1000),
        Fraction("0.20"),
        Fraction(penalties),
    )
    assert_that(result.cash == expected and result.additional_days == 0)


def test_leave_election_replaces_cash_and_preserves_days() -> None:
    """A reviewed election needs no cash comparator, unlike the default route."""
    base, rate = Fraction(1000), Fraction("0.20")
    days = Fraction(4)
    result = select_leave_loading_alternative(base, rate, None, elected_days=days)
    assert_that(result.cash == 0 and result.additional_days == days)
    with pytest.raises(ValueError, match="reviewed forgone penalties"):
        select_leave_loading_alternative(base, rate, None)


def test_cash_loading_caps_only_the_percentage_amount() -> None:
    """A standard ceiling leaves the shift penalty alternative uncapped."""
    base = Fraction(1000)
    rate = Fraction(7, 40)
    cap = Fraction(140)
    larger = select_leave_loading_alternative(
        base,
        rate,
        Fraction(160),
        remaining_standard_cap=cap,
    )
    smaller = select_leave_loading_alternative(
        base,
        rate,
        Fraction(110),
        remaining_standard_cap=cap,
    )
    assert_that(larger.cash == Fraction(160))
    assert_that(smaller.cash == cap)


def test_paid_leave_ledger_retains_cash_and_allocated_election() -> None:
    """Cash enters the row total while elected days remain a quantity."""
    leave = schedule()
    first, second = choices(leave, second_quote="salary-new")
    rate = Decimal("0.20")
    cash = LeaveLoadingComparison(
        rate=rate,
        forgone_penalties=Decimal(250),
        evidence="Reviewed synthetic roster",
    )
    election = LeaveLoadingComparison(
        rate=rate,
        elected_days=Decimal(4),
        evidence="Reviewed synthetic election allocated once",
    )
    result = price_paid_leave(
        dated_prices(),
        selection(),
        leave,
        (
            first.model_copy(update={"loading_comparison": cash}),
            second.model_copy(update={"loading_comparison": election}),
        ),
    )
    assert_that(result.total == Fraction(73500, 73) + 250)
    cash_result, election_result = (row.loading_alternative for row in result.rows)
    if cash_result is None or election_result is None:
        pytest.fail("Expected both loading decisions")
    assert_that(cash_result.cash == Fraction(250))
    assert_that(election_result.additional_days == Fraction(4))


def test_grouped_loading_compares_once_across_a_rate_change() -> None:
    """A pricing split does not select the higher cash basis twice."""
    leave = schedule()
    selected = choices(leave, second_quote="salary-new")
    grouped = tuple(
        row.model_copy(
            update={
                "loading_comparison": LeaveLoadingComparison(
                    rate=Decimal("0.20"),
                    forgone_penalties=Decimal(penalties),
                    evidence="Synthetic reviewed comparison period",
                    comparison_id="approved-leave",
                ),
            },
        )
        for row, penalties in zip(selected, (0, 190), strict=True)
    )
    result = price_paid_leave(dated_prices(), selection(), leave, grouped)
    base = Fraction(73500, 73)
    assert_that(result.total == base * Fraction(6, 5))
    assert_that(
        all(
            row.total == row.pricing.pricing.total * Fraction(6, 5)
            for row in result.rows
        ),
    )


@pytest.mark.parametrize(
    ("cap", "cash_by_row"),
    [
        (175, (Fraction(0), Fraction(190))),
        (195, (Fraction(6300, 73), Fraction(195) - Fraction(6300, 73))),
    ],
)
def test_grouped_loading_caps_the_percentage_branch_once(
    cap: int,
    cash_by_row: tuple[Fraction, Fraction],
) -> None:
    """One reviewed cap spans both dated rows and leaves penalties intact."""
    leave = schedule()
    selected = choices(leave, second_quote="salary-new")
    grouped = tuple(
        row.model_copy(
            update={
                "loading_comparison": LeaveLoadingComparison(
                    rate=Fraction(1, 5),
                    forgone_penalties=Fraction(penalties),
                    remaining_standard_cap=Fraction(cap),
                    evidence="Synthetic cap and penalties for one leave period",
                    comparison_id="capped-leave",
                ),
            },
        )
        for row, penalties in zip(selected, (0, 190), strict=True)
    )
    result = price_paid_leave(dated_prices(), selection(), leave, grouped)
    assert_that(result.total == Fraction(73500, 73) + sum(cash_by_row))
    assert_that(
        tuple(row.total - row.pricing.pricing.total for row in result.rows)
        == cash_by_row,
    )


@pytest.mark.parametrize(
    ("eligible", "base_only", "expected"),
    [
        ("15.2", "7.6", ("22.8", "15.2", "15.2")),
        ("30.4", "22.8", ("38", "15.2", "30.4")),
    ],
)
def test_combined_leave_cap_preserves_loading_allocation_range(
    eligible: str,
    base_only: str,
    expected: tuple[str, str, str],
) -> None:
    """The cap fixes total accrual while the loading basis may remain unresolved."""
    result = combined_leave_hours(Fraction(eligible), Fraction(base_only), Fraction(38))
    assert_that(
        (result.total, result.minimum_loaded, result.maximum_loaded)
        == tuple(map(Fraction, expected)),
    )


@pytest.mark.parametrize(
    ("worked", "required", "share", "expected"),
    [
        (3, 4, "1", "0"),
        (4, 4, "1", "2.92"),
        (8, 4, "1", "2.92"),
        (1, 1, "0.25", "0.73"),
    ],
)
def test_shift_credit_applies_once_per_qualifying_period(
    worked: int,
    required: int,
    share: str,
    expected: str,
) -> None:
    """Extra shifts do not generate additional credits within a period."""
    credit = qualifying_shift_leave_credit(
        worked,
        required,
        Fraction("2.92"),
        Fraction(share),
    )
    assert_that(credit == Fraction(expected))


def test_advance_loading_requires_continued_employment_without_prior_penalties() -> (
    None
):
    """The deferred loading is valued at entitlement after continued service."""
    entitled = date(2026, 12, 1)
    timing = AdvanceLoadingTiming(
        leave_taken_on=START,
        entitled_on=entitled,
        employment_confirmed_through=entitled,
        as_known_on=entitled,
        ordinary_penalties_already_paid=False,
        evidence="Synthetic reviewed employment confirmation",
    )
    assert_that(timing.payable_on() == entitled)
    assert_that(
        timing.model_copy(update={"employment_confirmed_through": START}).payable_on()
        is None,
    )
    assert_that(
        timing.model_copy(update={"ordinary_penalties_already_paid": True}).payable_on()
        is None,
    )
    with pytest.raises(ValueError, match="evidence dates"):
        timing.model_copy(update={"as_known_on": START}).payable_on()


def test_deferred_loading_prices_both_quotes_on_entitlement_date() -> None:
    """A stale salary quote cannot price the delayed loading."""
    timing = AdvanceLoadingTiming(
        leave_taken_on=START,
        entitled_on=MID,
        employment_confirmed_through=MID,
        as_known_on=MID,
        ordinary_penalties_already_paid=False,
        evidence="Synthetic reviewed deferred loading",
    )
    release = prices().model_copy(
        update={
            "as_known_on": MID,
            "quotes": (
                quote(quote_id="old", component="salary", unit="week", ends_on=MID),
                quote(
                    quote_id="new",
                    component="salary",
                    unit="week",
                    starts_on=MID,
                    amount=Decimal(2000),
                ),
                quote(
                    quote_id="cap",
                    component="benchmark",
                    unit="week",
                    starts_on=MID,
                    amount=Decimal(1600),
                ),
            ),
        },
    )
    selected = AdvanceLoadingPrices(
        salary_quote_id="new",
        benchmark_quote_id="cap",
        eligible_weeks=Fraction(1, 2),
        loading_rate=Decimal("0.175"),
    )
    result = price_advance_loading(release, timing, selected)
    if result is None:
        pytest.fail("Expected deferred loading after entitlement")
    assert_that(result.amount == Fraction(140))
    assert_that(all(row.quantity.valued_on == MID for row in result.ledger.rows))
    with pytest.raises(ValueError, match="date"):
        price_advance_loading(
            release,
            timing,
            selected.model_copy(update={"salary_quote_id": "old"}),
        )
    with pytest.raises(ValueError, match="salary quote and a benchmark quote"):
        price_advance_loading(
            release,
            timing,
            selected.model_copy(update={"benchmark_quote_id": "new"}),
        )

    separation = SeparationLoadingEligibility(
        separated_on=MID,
        as_known_on=MID,
        reason="retirement",
        entitled_loading_weeks=Fraction(1, 2),
        evidence="Synthetic retirement record",
    )
    priced = price_separation_loading(
        release,
        separation,
        selected,
        valued_on=MID,
        valuation_evidence="Synthetic reviewed rate date",
    )
    if priced is None:
        pytest.fail("Expected loading on eligible separation")
    ledger, amount = priced
    assert_that(amount == Fraction(140))
    assert_that(all(row.quantity.valued_on == MID for row in ledger.rows))
    with pytest.raises(ValueError, match="eligible separation weeks"):
        price_separation_loading(
            release,
            separation,
            selected.model_copy(update={"eligible_weeks": Fraction(1)}),
            valued_on=MID,
            valuation_evidence="Synthetic reviewed rate date",
        )


def test_advance_ordinary_pay_excess_only_before_service_year_completion() -> None:
    """The recovery basis excludes non-excess and completed service years."""
    settlement = AdvanceLeaveTermination(
        terminated_on=START,
        service_year_completed_on=MID,
        as_known_on=MID,
        advance_ordinary_pay=Decimal("900.01"),
        ordinary_pay_due=Decimal(650),
        evidence="Synthetic reviewed ordinary-pay amounts",
    )
    assert_that(settlement.excess_ordinary_pay() == Fraction(25001, 100))
    assert_that(
        settlement.model_copy(update={"terminated_on": MID}).excess_ordinary_pay() == 0,
    )
    assert_that(
        settlement.model_copy(
            update={"ordinary_pay_due": Decimal(950)},
        ).excess_ordinary_pay()
        == 0,
    )
    with pytest.raises(ValueError, match="valuation cutoff"):
        settlement.model_copy(update={"terminated_on": END}).excess_ordinary_pay()


def test_separation_loading_uses_reason_and_reviewed_exposure() -> None:
    """Only retirement and covered employer termination admit the exposure."""
    facts = SeparationLoadingEligibility(
        separated_on=START,
        as_known_on=MID,
        reason="retirement",
        entitled_loading_weeks=Fraction(3, 2),
        evidence="Synthetic reviewed loading eligibility",
    )
    for reason in ("retirement", "employer_termination"):
        assert_that(
            facts.model_copy(update={"reason": reason}).eligible_weeks()
            == Fraction(3, 2),
        )
    for reason in ("resignation", "misconduct"):
        assert_that(facts.model_copy(update={"reason": reason}).eligible_weeks() == 0)
    with pytest.raises(ValueError, match="outside"):
        facts.model_copy(update={"reason": "other"}).eligible_weeks()
    with pytest.raises(ValueError, match="valuation cutoff"):
        facts.model_copy(update={"separated_on": END}).eligible_weeks()


def test_nsw_general_shift_credit_prorates_and_rounds_below_threshold() -> None:
    """Keep the 35-shift credit distinct from the Staff Specialists rule."""
    assert_that(nsw_general_shift_leave_credit(0, Fraction(19)) == 0)
    assert_that(nsw_general_shift_leave_credit(36, Fraction(19)) == Fraction(19))
    assert_that(nsw_general_shift_leave_credit(34, Fraction(38)) == Fraction(1292, 35))
    assert_that(nsw_general_shift_leave_credit(35, Fraction(38)) == Fraction(38))
    assert_that(
        nsw_general_shift_leave_credit(
            7,
            Fraction(35, 2),
            rounding_increment_hours=Fraction(1),
        )
        == Fraction(4),
    )
    with pytest.raises(ValueError, match="rounding increment"):
        nsw_general_shift_leave_credit(7, Fraction(35, 2))


def test_victorian_weekend_credit_applies_grouping_cap_and_nes_substitution() -> None:
    """Part-time picks the longer shift, and NES credit replaces lower credit."""
    credit = victorian_medical_scientist_weekend_leave_credit
    weekends = (
        (WeekendLeaveShift(Fraction(4), Fraction(4)),),
        (
            WeekendLeaveShift(Fraction(6), Fraction(6)),
            WeekendLeaveShift(Fraction(8), Fraction(8)),
        ),
    )
    assert_that(
        credit(weekends, part_time=True, nes_credit_hours=Fraction(0)) == Fraction(4),
    )
    assert_that(
        credit(weekends, part_time=False, nes_credit_hours=Fraction(0)) == Fraction(7),
    )
    assert_that(
        credit(weekends * 10, part_time=False, nes_credit_hours=Fraction(0))
        == Fraction(38),
    )
    assert_that(
        credit(weekends, part_time=True, nes_credit_hours=Fraction(5)) == Fraction(5),
    )
    crossing = ((WeekendLeaveShift(Fraction(8), Fraction(2)),),)
    assert_that(
        credit(crossing, part_time=False, nes_credit_hours=Fraction(0)) == Fraction(1),
    )
    ambiguous = (crossing[0] + (WeekendLeaveShift(Fraction(8), Fraction(8)),),)
    with pytest.raises(ValueError, match="reviewed weekend credit selection"):
        credit(ambiguous, part_time=True, nes_credit_hours=Fraction(0))


def test_victorian_leave_loading_caps_only_the_standard_alternative() -> None:
    """Compare the capped standard loading with the incremental premium."""
    loading = victorian_medical_scientist_leave_loading
    base = Fraction(1000)
    assert_that(loading(base, Fraction(1100), Fraction(200)) == Fraction(175))
    assert_that(loading(base, Fraction(1100), Fraction(120)) == Fraction(120))
    assert_that(loading(base, Fraction(1140), Fraction(120)) == Fraction(140))
    assert_that(loading(base, Fraction(950), Fraction(0)) == 0)


def test_victorian_loading_enters_dated_leave_ledger_once() -> None:
    """A reviewed interval adds the winning cash increment to the base ledger."""
    leave = schedule()
    first, second = choices(leave, second_quote="salary-new")
    reviewed = VictorianLeaveLoadingComparison(
        premium_inclusive_pay=Decimal(0),
        remaining_loading_cap=Decimal(12),
        evidence="Synthetic reviewed cap balance and premium comparator",
    )
    result = price_paid_leave(
        dated_prices(),
        selection(),
        leave,
        (first.model_copy(update={"victorian_loading": reviewed}), second),
    )
    assert_that(result.total == Fraction(73500, 73) + 12)


def test_victorian_loading_compares_once_across_a_wage_change() -> None:
    """Repeat identical whole-period inputs on the contiguous wage rows."""
    leave = schedule()
    first, second = choices(leave, second_quote="salary-new")
    reviewed = VictorianLeaveLoadingComparison(
        premium_inclusive_pay=Decimal(1200),
        remaining_loading_cap=Decimal(100),
        comparison_id="complete-leave-period",
        evidence="Synthetic reviewed whole-period inputs",
    )
    selected = tuple(
        LeavePriceSelection.model_validate_json(
            choice.model_copy(update={"victorian_loading": reviewed}).model_dump_json(),
        )
        for choice in (first, second)
    )
    result = price_paid_leave(dated_prices(), selection(), leave, selected)
    assert_that(result.total == Fraction(1200))

    inconsistent = reviewed.model_copy(update={"remaining_loading_cap": Decimal(99)})
    with pytest.raises(ValueError, match="identical period inputs"):
        price_paid_leave(
            dated_prices(),
            selection(),
            leave,
            (
                selected[0],
                second.model_copy(update={"victorian_loading": inconsistent}),
            ),
        )


@pytest.mark.parametrize("hama_loading", [False, True])
def test_paid_leave_cli_prices_original_declarations(
    tmp_path: Path,
    *,
    hama_loading: bool,
) -> None:
    """The CLI reconstructs the dated schedule and writes the exact total."""
    leave = schedule()
    hours = selection()
    selected = choices(leave, second_quote="salary-new")
    if hama_loading:
        comparison = LeaveLoadingComparison(
            rate=Decimal("0.175"),
            loading_basis_pay=Decimal(400),
            forgone_penalties=Decimal(65),
            comparison_id="reviewed-hama-period",
            evidence="Synthetic reviewed HAMA wage and supplement amounts",
        )
        selected = tuple(
            row.model_copy(update={"loading_comparison": comparison})
            for row in selected
        )
    request = LeaveCostRequest(
        policy=leave.policy,
        leave=leave.request,
        hours_rule=hours.rule,
        hours_request=hours.request,
        hours_history=hours.rows,
        choices=selected,
    )
    release_path = tmp_path / "release.json"
    request_path = tmp_path / "request.json"
    output = tmp_path / "ledger.json"
    release_path.write_text(dated_prices().model_dump_json())
    request_path.write_text(request.model_dump_json())
    argv = [
        "--release",
        str(release_path),
        "--request",
        str(request_path),
        "--output",
        str(output),
    ]
    assert_that(leave_main(argv) == 0)
    run = TypeAdapter(LeaveCostRun).validate_json(output.read_bytes())
    assert_that(run.result.total == Fraction(73500, 73) + (140 if hama_loading else 0))
    with pytest.raises(FileExistsError):
        leave_main(argv)


def test_hama_additional_week_requires_ten_qualifying_weekends_or_nes() -> None:
    """Exactly four hours is excluded and both routes yield only one week."""
    credit = victorian_hama_additional_leave_weeks
    nine = (Fraction(5),) * 9
    assert_that(credit((*nine, Fraction(4)), nes_shiftworker=False) == 0)
    ten = (*nine, Fraction("4.01"))
    assert_that(credit(ten, nes_shiftworker=False) == 1)
    assert_that(credit(ten, nes_shiftworker=True) == 1)
    assert_that(credit((), nes_shiftworker=True) == 1)
    with pytest.raises(ValueError, match="nonnegative"):
        credit((Fraction(-1),), nes_shiftworker=False)


def test_hama_weekend_termination_uses_period_pay() -> None:
    """The eligible termination increment is exactly one forty-eighth."""
    price = victorian_hama_weekend_termination_pay
    assert_that(price(Fraction("24000.24")) == Fraction("500.005"))
    assert_that(price(Fraction(0)) == 0)
    with pytest.raises(ValueError, match="nonnegative"):
        price(Fraction(-1))


@pytest.mark.parametrize(("weekend", "expected"), [(10, 175), (100, 190)])
def test_hama_loading_compares_the_complete_supplement_bundle(
    weekend: int,
    expected: int,
) -> None:
    """Each supplement can contribute to the alternative that beats the floor."""
    assert_that(
        victorian_hama_leave_loading(
            Fraction(1000),
            over_agreement_pay=Fraction(20),
            shift_premiums=Fraction(30),
            weekend_premiums=Fraction(weekend),
            in_charge_allowances=Fraction(40),
        )
        == Fraction(expected),
    )


def test_hama_grouped_loading_uses_reviewed_ordinary_rate_basis() -> None:
    """The grouped floor uses reviewed wages, independent of ledger base pay."""
    leave = schedule()
    first, second = choices(leave, second_quote="salary-new")
    comparison = LeaveLoadingComparison(
        rate=Decimal("0.175"),
        loading_basis_pay=Decimal(400),
        forgone_penalties=Decimal(65),
        comparison_id="reviewed-hama-period",
        evidence="Synthetic ordinary-rate wages and eligible supplement bundle",
    )
    result = price_paid_leave(
        dated_prices(),
        selection(),
        leave,
        (
            first.model_copy(update={"loading_comparison": comparison}),
            second.model_copy(update={"loading_comparison": comparison}),
        ),
    )
    assert_that(result.total == Fraction(73500, 73) + 140)


def test_sa_study_travel_and_additional_approval_are_separate() -> None:
    """Travel and separately approved study can exceed the standard study limit."""
    price = sa_part_time_study_paid_hours
    assert_that(price(Fraction(5), Fraction("1.25")) == Fraction("6.25"))
    assert_that(
        price(Fraction(5), Fraction(1), approved_additional_study_hours=Fraction(2))
        == Fraction(8),
    )
    with pytest.raises(ValueError, match="separate approval"):
        price(Fraction("5.01"), Fraction(0))


def test_sa_study_block_days_keep_delegate_approval_separate() -> None:
    """The standard cap applies to days before any approved excess."""
    price = sa_part_time_study_block_days
    assert_that(price(Fraction(20)) == Fraction(20))
    assert_that(
        price(Fraction(20), approved_additional_block_days=Fraction("0.5"))
        == Fraction("20.5"),
    )
    with pytest.raises(ValueError, match="separate approval"):
        price(Fraction("20.5"))


def test_nsw_face_to_face_study_guide_halves_and_caps_attendance() -> None:
    """The guide preserves fractional hours and caps the weekly figure."""
    guide = nsw_face_to_face_study_leave_guide
    assert_that(guide(Fraction("5.5")) == Fraction("2.75"))
    assert_that(guide(Fraction(8)) == Fraction(4))
    assert_that(guide(Fraction(10)) == Fraction(4))
    with pytest.raises(ValueError, match="nonnegative"):
        guide(Fraction(-1))


def test_nsw_research_study_guide_uses_institution_weeks_and_study_fraction() -> None:
    """Research leave uses the declared academic year rather than 52 weeks."""
    guide = nsw_research_study_leave_guide
    assert_that(guide(Fraction(39), Fraction(1)) == Fraction(156))
    assert_that(guide(Fraction(39), Fraction(1, 3)) == Fraction(52))
    with pytest.raises(ValueError, match="study fraction"):
        guide(Fraction(39), Fraction(2))


def test_nsw_exam_leave_respects_prior_calendar_year_use() -> None:
    """An approved fractional grant can use the remaining annual balance."""
    price = nsw_examination_leave_days
    assert_that(price(Fraction("0.5"), Fraction("4.5")) == Fraction("0.5"))
    with pytest.raises(ValueError, match="calendar-year limit"):
        price(Fraction("0.51"), Fraction("4.5"))
    with pytest.raises(ValueError, match="calendar-year limit"):
        price(Fraction(0), Fraction(-1))


def test_nsw_online_study_uses_reviewed_equivalence_or_discretionary_limit() -> None:
    """Known equivalence can limit the grant below the discretionary ceiling."""
    price = nsw_online_study_leave_hours
    assert_that(price(Fraction(4), equivalent_compulsory_hours=None) == Fraction(4))
    assert_that(
        price(Fraction("2.5"), equivalent_compulsory_hours=Fraction(5))
        == Fraction("2.5"),
    )
    with pytest.raises(ValueError, match="weekly limit"):
        price(Fraction(3), equivalent_compulsory_hours=Fraction(5))
    with pytest.raises(ValueError, match="weekly limit"):
        price(Fraction("4.01"), equivalent_compulsory_hours=None)


def test_vic_hama_historical_study_leave_checks_prorated_cumulative_hours() -> None:
    """Allow exact annual limits and preserve fractional approved hours."""
    validate = vic_hama_historical_study_leave_hours
    assert_that(
        validate(Fraction(38), Fraction(66), employment_fraction=Fraction(1))
        == Fraction(38),
    )
    assert_that(
        validate(Fraction(5, 2), Fraction(99, 2), employment_fraction=Fraction(1, 2))
        == Fraction(5, 2),
    )
    with pytest.raises(ValueError, match="prorated annual limit"):
        validate(Fraction(3), Fraction(50), employment_fraction=Fraction(1, 2))
    with pytest.raises(ValueError, match="prorated annual limit"):
        validate(Fraction(1), Fraction(-1), employment_fraction=Fraction(1))
    with pytest.raises(ValueError, match="Employment fraction"):
        validate(Fraction(0), Fraction(0), employment_fraction=Fraction(0))


def test_vic_scientist_development_credit_uses_exact_ordinary_pay() -> None:
    """Value only approved off-roster time at the supplied ordinary rate."""
    value = vic_scientist_development_time_in_lieu_value
    assert_that(value(Fraction(3, 2), Fraction("50.25")) == Fraction("75.375"))
    assert_that(value(Fraction(0), Fraction(50)) == Fraction(0))
    with pytest.raises(ValueError, match="nonnegative"):
        value(Fraction(-1), Fraction(50))
    with pytest.raises(ValueError, match="nonnegative"):
        value(Fraction(1), Fraction(-50))


def test_vic_scientist_development_credit_prices_dated_slices() -> None:
    """Retain two ordinary salary quotes across a change and reject allowances."""
    rates = release(
        quote(
            quote_id="before",
            component="salary",
            unit="hour",
            amount=Decimal(50),
            ends_on=date(2026, 2, 1),
        ),
        quote(
            quote_id="after",
            component="salary",
            unit="hour",
            amount=Decimal(60),
            starts_on=date(2026, 2, 1),
        ),
        quote(quote_id="premium", component="penalty", unit="hour"),
    )
    before = quantity(
        quote_id="before",
        unit="hour",
        valued_on=date(2026, 1, 31),
    )
    after = quantity(
        quantity_id="event-2",
        quote_id="after",
        unit="hour",
        quantity=Fraction(1, 2),
    )
    result = price_vic_scientist_development_time_in_lieu(rates, (before, after))
    assert_that(result.total == Fraction(80))
    assert_that([row.quote.quote_id for row in result.rows] == ["before", "after"])
    with pytest.raises(ValueError, match="ordinary hourly salary"):
        price_vic_scientist_development_time_in_lieu(
            rates,
            (quantity(quote_id="premium", unit="hour"),),
        )


def test_vic_scientist_development_credit_reconciles_redeemed_time() -> None:
    """Partial redemption preserves exact hours and cannot overdraw the credit."""
    balance = vic_scientist_development_credit_balance
    assert_that(balance(Fraction(3, 2), Fraction(1, 4)) == Fraction(5, 4))
    assert_that(balance(Fraction(3, 2), Fraction(3, 2)) == Fraction(0))
    with pytest.raises(ValueError, match="earned development credit"):
        balance(Fraction(3, 2), Fraction(2))
    with pytest.raises(ValueError, match="earned development credit"):
        balance(Fraction(3, 2), Fraction(-1))


@pytest.mark.parametrize(
    ("valid_application", "granted", "expected"),
    [
        (True, False, Fraction(15, 2)),
        (True, True, Fraction(0)),
        (False, False, Fraction(0)),
    ],
)
def test_vic_scientist_ungranted_development_remedy(
    *,
    valid_application: bool,
    granted: bool,
    expected: Fraction,
) -> None:
    """Only a valid application yielding no leave creates the one-day remedy."""
    assert_that(
        vic_scientist_ungranted_development_leave_credit(
            Fraction(15, 2),
            valid_application=valid_application,
            leave_granted_in_calendar_year=granted,
        )
        == expected,
    )


def test_wa_pacts_development_balance_caps_before_use() -> None:
    """Credit once at opening, then deduct use, including fractional hours."""
    full = Fraction(1)
    for carry, used, fraction, expected in (
        (0, Fraction(0), full, Fraction(16)),
        (24, Fraction(5), full, Fraction(27)),
        (12, Fraction(1, 2), Fraction(1, 2), Fraction(31, 2)),
        (0, Fraction(16, 3), Fraction(1, 3), Fraction(0)),
    ):
        assert_that(
            wa_pacts_development_balance(
                Fraction(carry),
                used,
                employment_fraction=fraction,
            )
            == expected,
        )
    for prior, taken, fraction in (
        (-1, 0, full),
        (0, -1, full),
        (0, 17, full),
        (33, 0, full),
        (17, 0, Fraction(1, 2)),
        (0, 0, Fraction(0)),
        (0, 0, Fraction(2)),
    ):
        with pytest.raises(ValueError, match="development"):
            wa_pacts_development_balance(
                Fraction(prior),
                Fraction(taken),
                employment_fraction=fraction,
            )


def test_sa_development_leave_uses_the_reviewed_two_year_period() -> None:
    """Discretionary leave is outside this balance, even in a new travel year."""
    assert_that(sa_development_leave_balance(Fraction(17, 4)) == Fraction(3, 4))
    assert_that(sa_development_leave_balance(Fraction(5)) == 0)
    for used in (Fraction(-1, 4), Fraction(21, 4)):
        with pytest.raises(ValueError, match="development leave"):
            sa_development_leave_balance(used)


@pytest.mark.parametrize(
    ("hq", "direct", "safest", "expected"),
    [
        (100, 220, 220, 0),
        (101, 100, 130, 0),
        (101, 101, 101, 1),
        (200, 210, 210, 1),
        (201, 210, 200, 1),
        (201, 210, 201, 2),
        (250, 250, 250, 2),
    ],
)
def test_sa_development_travel_is_one_annual_balance(
    hq: int,
    direct: int,
    safest: int,
    expected: int,
) -> None:
    """Both distances must exceed the threshold for that route, without stacking."""
    for used in (Fraction(0), Fraction(1, 2), Fraction(2)):
        remaining = sa_development_travel_balance(
            used,
            headquarters_km=Fraction(hq),
            safest_direct_km=Fraction(direct),
            safest_km=Fraction(safest),
        )
        assert_that(remaining == max(0, expected - used))


def test_sa_development_travel_rejects_invalid_history_or_distances() -> None:
    """A short trip after an earlier long one is valid, but overuse is not."""
    for history, hq, direct, safest in (
        (-1, 0, 0, 0),
        (3, 0, 0, 0),
        (0, -1, 0, 0),
        (0, 0, -1, 0),
        (0, 0, 0, -1),
    ):
        with pytest.raises(ValueError, match="travel"):
            sa_development_travel_balance(
                Fraction(history),
                headquarters_km=Fraction(hq),
                safest_direct_km=Fraction(direct),
                safest_km=Fraction(safest),
            )
