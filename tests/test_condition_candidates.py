# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Review held candidate values and unresolved gaps into a pinned release."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from pathlib import Path
from typing import TYPE_CHECKING, Literal
from zoneinfo import ZoneInfo

import pytest

from microcosting_healthworkforce.advancement_effective import (
    CreditedHoursHistory,
    DailyServiceCredit,
)
from microcosting_healthworkforce.condition_candidates import (
    CalendarSalaryRule,
    CandidateDecision,
    CandidateGap,
    CandidateReview,
    ConditionCandidateSet,
    FortnightlySalaryBasis,
    OrdinaryHourSelection,
    PublishedAllowanceCandidates,
    PublishedAllowanceDate,
    PublishedAllowanceRate,
    PublishedAllowanceSchedule,
    PublishedLeaveLoading,
    PublishedOrdinaryHours,
    PublishedWageCandidate,
    PublishedWageCandidates,
    ReviewedAllowanceStart,
    ReviewedWageStart,
    build_condition_subset,
    calendar_allowance_candidate,
    check_credited_progression,
    first_full_allowance_candidate,
    fortnightly_salary_candidate,
    published_allowance_quote,
    published_wage_quote,
    published_wage_quotes,
    review_first_full_wage_start,
)
from microcosting_healthworkforce.condition_history import (
    ConditionHistory,
    ReleaseEdition,
)
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    PayrollDivisorEvidence,
    cost_condition_activity,
    cost_condition_snapshot,
)
from microcosting_healthworkforce.costing import Activity
from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    RetrospectiveAuthority,
    first_full_period,
)
from microcosting_healthworkforce.period_contributions import ContributionPeriod
from microcosting_healthworkforce.periodic_allowance import cost_periodic_allowance
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import (
    QuoteQuantity,
    UnitQuote,
    UnitQuoteRelease,
    price_units,
)
from tests.checks import assert_that
from tests.test_conditions import condition
from tests.test_periodic_allowance import period as allowance_period
from tests.test_periodic_allowance import portion
from tests.test_source_registry import source

if TYPE_CHECKING:
    from microcosting_healthworkforce.conditions import Condition


def test_published_allowance_quote() -> None:
    """Keep the priced duty, effective column and admission decision separate."""
    sources = SourceRegistry(records=(source(),))
    first = date(2026, 1, 1)
    change = date(2026, 2, 1)
    end = date(2026, 3, 1)
    rate = PublishedAllowanceRate(
        allowance_id="duty:one",
        label="Synthetic duty",
        scope="Reviewed roster",
        citation="Table 2",
        unit="hour",
        payment_basis="per_unit",
        amounts_aud=("1.125", "2.01"),
    )
    duty = rate.model_copy(
        update={
            "allowance_id": "extended",
            "unit": "day_and_night",
            "payment_basis": "per_duty",
            "amounts_aud": ("15", "16"),
        },
    )
    day = PublishedAllowanceDate(trigger_on=first, date_basis="calendar")
    later = PublishedAllowanceDate(trigger_on=change, date_basis="calendar")
    table = PublishedAllowanceSchedule(
        schedule_id="synthetic",
        columns=(day, later),
        rates=(rate, duty),
    )
    grid = PublishedAllowanceCandidates(
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        schedules=(table,),
    )

    def select(
        row: str = rate.allowance_id,
        period: tuple[date, date] = (first, change),
        batch: PublishedAllowanceCandidates = grid,
    ) -> UnitQuote:
        return published_allowance_quote(
            batch,
            row,
            period=period,
            known_from=end,
            sources=sources,
        )

    before = select(period=(date(2026, 1, 30), change))
    after = select(period=(change, end))
    full = select("extended")
    assert_that(before.status == "candidate" and after.component == rate.allowance_id)
    assert_that(before.amount == Decimal("1.125") and after.amount == Decimal("2.01"))
    assert_that(before.quote_id != after.quote_id and before.unit == "hour")
    assert_that(before.source_sha256 == grid.source_sha256)
    assert_that("Table 2" in before.citation and "2026-01-01" in before.citation)
    assert_that(full.unit == "day_and_night" and full.amount == Decimal(15))
    with pytest.raises(ValueError, match="calendar"):
        select(period=(first, end))
    with pytest.raises(ValueError, match="calendar"):
        select(period=(date(2025, 12, 31), first))
    with pytest.raises(ValueError, match="calendar"):
        select("unknown")
    with pytest.raises(ValueError, match="held primary"):
        select(batch=grid.model_copy(update={"source_sha256": "b" * 64}))
    for column in (
        later.model_copy(update={"comparison_only": True}),
        later.model_copy(update={"date_basis": "first_full_pay_period"}),
    ):
        edited = table.model_copy(update={"columns": (day, column)})
        with pytest.raises(ValueError, match="calendar"):
            select(
                period=(change, end),
                batch=grid.model_copy(update={"schedules": (edited,)}),
            )
    annual = rate.model_copy(update={"unit": "year", "payment_basis": "fortnightly"})
    edited = table.model_copy(update={"rates": (annual,)})
    with pytest.raises(ValueError, match="calendar"):
        select(batch=grid.model_copy(update={"schedules": (edited,)}))
    with pytest.raises(ValueError, match="payment basis"):
        PublishedAllowanceRate.model_validate(
            {**duty.model_dump(), "payment_basis": "per_unit"},
        )

    def release(*quotes: UnitQuote) -> UnitQuoteRelease:
        return UnitQuoteRelease(
            release_id="synthetic-prices",
            currency="AUD",
            as_known_on=end,
            jurisdiction="QLD",
            employer="Synthetic employer",
            classification="Synthetic grade",
            sources=sources,
            quotes=quotes,
        )

    with pytest.raises(ValueError, match="accepted"):
        release(before)
    reviewed = release(
        *(q.model_copy(update={"status": "accepted"}) for q in (before, after, full)),
    )
    quantities = tuple(
        QuoteQuantity(
            quantity_id=q.quote_id,
            quote_id=q.quote_id,
            unit=q.unit,
            quantity=Decimal(1),
            valued_on=q.starts_on,
            quantity_kind="analyst_assumption",
            basis="Synthetic example",
        )
        for q in reviewed.quotes
    )
    assert_that(price_units(reviewed, quantities).total == Fraction(18135, 1000))
    with pytest.raises(ValueError, match="denominator"):
        price_units(
            reviewed,
            (quantities[-1].model_copy(update={"unit": "day_or_night"}),),
        )


@pytest.mark.parametrize("duty_unit", ["night", "night_or_part_day"])
def test_allowance_first_pay_period_requires_the_reviewed_grid_and_column(
    duty_unit: Literal["night", "night_or_part_day"],
) -> None:
    """A reviewed start for a measured rate cannot be reused after a revision."""
    trigger = date(2022, 7, 1)
    start = date(2022, 7, 7)
    change = date(2023, 7, 1)
    known = date(2023, 7, 12)
    row = PublishedAllowanceRate(
        allowance_id="on-call",
        label="Fictional on-call",
        citation="Clause 5",
        scope="Rostered nights",
        unit=duty_unit,
        payment_basis="per_duty",
        amounts_aud=("12.30", "13.50"),
    )
    table = PublishedAllowanceSchedule(
        schedule_id="duties",
        columns=(
            PublishedAllowanceDate(trigger_on=trigger, date_basis="first_pay_period"),
            PublishedAllowanceDate(trigger_on=change, date_basis="first_pay_period"),
        ),
        rates=(row,),
    )
    grid = PublishedAllowanceCandidates(
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        schedules=(table,),
    )
    review = ReviewedAllowanceStart(
        candidate_id=row.allowance_id,
        candidate_sha256=grid.sha256(),
        trigger_on=trigger,
        effective_on=start,
        reviewed_on=known,
        reviewed=True,
        evidence="Fictional Thursday payroll",
    )

    def quote(
        boundary: ReviewedAllowanceStart | None,
        period: tuple[date, date] = (start, change),
        batch: PublishedAllowanceCandidates = grid,
    ) -> UnitQuote:
        return published_allowance_quote(
            batch,
            row.allowance_id,
            sources=SourceRegistry(records=(source(),)),
            period=period,
            known_from=known,
            pay_period_review=boundary,
        )

    actual = quote(review)
    assert_that(actual.status == "candidate" and actual.amount == Decimal("12.30"))
    assert_that(actual.starts_on == start and actual.unit == duty_unit)
    assert_that("2022-07-07" in actual.citation)
    later = (change + timedelta(days=5), known)
    current = review.model_copy(update={"trigger_on": change, "effective_on": later[0]})
    assert_that(quote(current, later).amount == Decimal("13.50"))
    with pytest.raises(ValueError, match="review"):
        quote(None)
    with pytest.raises(ValueError, match="column"):
        quote(review, (start, later[0]))
    with pytest.raises(ValueError, match="trigger"):
        quote(review, later)
    revised = row.model_copy(update={"amounts_aud": ("12.35", "13.50")})
    changed = table.model_copy(update={"rates": (revised,)})
    with pytest.raises(ValueError, match="boundary"):
        quote(review, batch=grid.model_copy(update={"schedules": (changed,)}))
    for column in (
        table.columns[0].model_copy(update={"comparison_only": True}),
        PublishedAllowanceDate(trigger_on=trigger, date_basis="calendar"),
        PublishedAllowanceDate(trigger_on=trigger, date_basis="first_full_pay_period"),
    ):
        other = table.model_copy(update={"columns": (column, table.columns[1])})
        blocked = grid.model_copy(update={"schedules": (other,)})
        bound = review.model_copy(update={"candidate_sha256": blocked.sha256()})
        with pytest.raises(ValueError, match="calendar"):
            quote(bound, batch=blocked)
    for update in (
        {"effective_on": start + timedelta(days=1)},
        {"effective_on": trigger - timedelta(days=1)},
        {"candidate_id": "another-duty"},
        {"reviewed_on": known + timedelta(days=1)},
        {"evidence": " "},
        {"reviewed": False},
    ):
        with pytest.raises(ValueError, match=r"boundary|evidence|reviewed"):
            quote(review.model_copy(update=update))


def _expense_grid(unit: str, basis: str) -> PublishedAllowanceCandidates:
    """Keep the published denominator and payment basis independent."""
    start = date(2026, 1, 1)
    row = {
        "allowance_id": "expense",
        "label": "Synthetic expense",
        "scope": "Reviewed quantities",
        "citation": "Table 4",
        "unit": unit,
        "payment_basis": basis,
        "amounts_aud": ("0.675",),
    }
    return PublishedAllowanceCandidates(
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        schedules=(
            PublishedAllowanceSchedule(
                schedule_id="rates",
                columns=(
                    PublishedAllowanceDate(trigger_on=start, date_basis="calendar"),
                ),
                rates=(PublishedAllowanceRate.model_validate(row),),
            ),
        ),
    )


@pytest.mark.parametrize("basis", ["minimum", "maximum", "deduction"])
def test_weekly_condition_is_not_a_direct_payment(basis: str) -> None:
    """Round-trip the rule without turning it into an extra payment."""
    with pytest.raises(ValueError, match="payment basis"):
        _expense_grid("shift", basis)
    grid = _expense_grid("week", basis)
    restored = PublishedAllowanceCandidates.model_validate_json(grid.model_dump_json())
    assert_that(restored.schedules[0].rates[0].payment_basis == basis)
    end = date(2026, 1, 8)
    with pytest.raises(ValueError, match="covering the allowance"):
        published_allowance_quote(
            restored,
            "expense",
            period=(date(2026, 1, 1), end),
            known_from=end,
            sources=SourceRegistry(records=(source(),)),
        )


@pytest.mark.parametrize(
    "unit",
    [
        "hour_or_part",
        "24_hours_or_part",
        "occasion",
        "accommodation_night",
        "meal",
        "day",
        "week",
        "fortnight",
        "km",
        "shift",
        "body",
        "post_mortem",
    ],
)
def test_measured_allowance_units(unit: str) -> None:
    """Keep each measured price separate from duty and annual payment bases."""
    start = date(2026, 1, 1)
    end = date(2026, 1, 2)
    grid = _expense_grid(unit, "per_unit")
    quote = published_allowance_quote(
        grid,
        "expense",
        period=(start, end),
        known_from=end,
        sources=SourceRegistry(records=(source(),)),
    )
    assert_that(quote.unit == unit and quote.amount == Decimal("0.675"))
    assert_that(quote.status == "candidate")
    for basis in ("per_duty", "fortnightly"):
        with pytest.raises(ValueError, match="payment basis"):
            _expense_grid(unit, basis)


def training_period() -> tuple[FirstFullPeriodRule, PeriodCalendar]:
    """Set the fictional trigger inside a fortnight."""
    zone = ZoneInfo("Australia/Brisbane")
    rule = FirstFullPeriodRule(
        rule_id="training-a",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        timezone=zone.key,
        trigger_at=datetime(2026, 5, 28, tzinfo=zone),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic reviewed grade and date",
        reviewed=True,
    )
    calendar = PeriodCalendar(
        calendar_id="payroll",
        boundaries=tuple(
            datetime(2026, m, d, tzinfo=zone) for m, d in ((5, 18), (6, 1), (6, 15))
        ),
        complete=True,
    )
    return rule, calendar


def test_unresolved_allowance_unit_cannot_be_priced() -> None:
    """A payment frequency cannot supply a missing price denominator."""
    row = PublishedAllowanceRate(
        allowance_id="training",
        label="Training",
        scope="Printed amount only",
        citation="Table 2",
        unit="unresolved",
        payment_basis="review_required",
        amounts_aud=("1234.50",),
    )
    for basis in ("fortnightly", "lump_sum", "per_unit", "per_duty"):
        with pytest.raises(ValueError, match="payment basis"):
            PublishedAllowanceRate.model_validate(
                {**row.model_dump(), "payment_basis": basis},
            )
    start, end = date(2026, 1, 1), date(2026, 1, 15)
    grid = PublishedAllowanceCandidates(
        source_id=source().source_id,
        source_sha256="a" * 64,
        schedules=(
            PublishedAllowanceSchedule(
                schedule_id="synthetic",
                columns=(
                    PublishedAllowanceDate(trigger_on=start, date_basis="calendar"),
                ),
                rates=(row,),
            ),
        ),
    )
    grid = PublishedAllowanceCandidates.model_validate_json(grid.model_dump_json())
    assert_that(grid.schedules[0].rates == (row,))
    registry = SourceRegistry(records=(source(),))
    with pytest.raises(ValueError, match="column"):
        published_allowance_quote(
            grid,
            row.allowance_id,
            period=(start, end),
            known_from=end,
            sources=registry,
        )
    with pytest.raises(ValueError, match="column"):
        calendar_allowance_candidate(
            grid,
            row.allowance_id,
            period=(start, end),
            scope=("QLD", "Synthetic employer", "Synthetic grade"),
            sources=registry,
        )


def test_calendar_allowance_candidate() -> None:
    """Bind a calendar rate to a reviewed period without treating it as cash."""
    period = allowance_period(portion("leave", "38", "1", "0.5"))
    start, end = period.starts_on, period.ends_on
    row = PublishedAllowanceRate(
        allowance_id="development",
        label="Development",
        scope="Fictional grade",
        citation="Table 3",
        unit="year",
        payment_basis="fortnightly",
        amounts_aud=("95", "1234.50", "1410"),
    )
    current = PublishedAllowanceDate(trigger_on=start, date_basis="calendar")
    earlier = current.model_copy(
        update={"trigger_on": date(2026, 1, 1), "comparison_only": True},
    )
    later = current.model_copy(update={"trigger_on": end})
    grid = PublishedAllowanceCandidates(
        source_id=source().source_id,
        source_sha256="a" * 64,
        schedules=(
            PublishedAllowanceSchedule(
                schedule_id="training",
                columns=(earlier, current, later),
                rates=(row,),
            ),
        ),
        gaps=(
            CandidateGap(
                condition_id="unknown",
                component="development",
                evidence="Table 3",
                reason="Other grades unresolved",
            ),
        ),
    )
    registry = SourceRegistry(records=(source(),))

    def select(
        dates: tuple[date, date] = (start, end),
        batch: PublishedAllowanceCandidates = grid,
        sources: SourceRegistry = registry,
    ) -> ConditionCandidateSet:
        return calendar_allowance_candidate(
            batch,
            row.allowance_id,
            period=dates,
            scope=("QLD", "Synthetic employer", "Synthetic grade"),
            sources=sources,
        )

    intake = select()
    (item,) = intake.conditions
    assert_that(intake.gaps == grid.gaps and intake.candidate_id == grid.sha256())
    assert_that(item.status == "candidate" and item.value == Decimal("1234.50"))
    assert_that(item.unit == "AUD/year" and item.component == row.allowance_id)
    assert_that(row.citation in item.citation and start.isoformat() in item.citation)
    assert_that(item.effective_from == start and item.effective_to == end)
    assert_that(
        select((end, end + timedelta(days=1))).conditions[0].value == Decimal(1410),
    )
    review = CandidateReview(
        candidate_sha256=intake.sha256(),
        release_id="calendar",
        knowledge_date=end,
        decisions=(
            CandidateDecision(
                condition_id=row.allowance_id,
                accepted=True,
                evidence="Fictional",
            ),
            CandidateDecision(
                condition_id="unknown",
                accepted=False,
                evidence="Unresolved",
            ),
        ),
    )
    release, _ = build_condition_subset(intake, review)
    cost = cost_periodic_allowance(release, row.allowance_id, period)
    assert_that(
        cost.accrued == Fraction("1234.50") / 52 and cost.payable == cost.accrued / 2,
    )
    with pytest.raises(ValueError, match="candidate hash"):
        build_condition_subset(select((start + timedelta(days=1), end)), review)
    with pytest.raises(ValueError, match="held primary"):
        select(batch=grid.model_copy(update={"source_sha256": "b" * 64}))
    with pytest.raises(ValueError, match="verified source"):
        select(
            sources=SourceRegistry(
                records=(source(verified_through=end - timedelta(days=1)),),
            ),
        )
    for dates in (
        (earlier.trigger_on, start),
        (start, end + timedelta(days=1)),
        (end, end),
    ):
        with pytest.raises(ValueError, match="column"):
            select(dates)
    (table,) = grid.schedules
    lump = row.model_copy(update={"payment_basis": "lump_sum"})
    deferred = current.model_copy(update={"date_basis": "first_full_pay_period"})
    for edited in (
        table.model_copy(update={"rates": (lump,)}),
        table.model_copy(update={"columns": (earlier, deferred, later)}),
    ):
        with pytest.raises(ValueError, match="calendar"):
            select(batch=grid.model_copy(update={"schedules": (edited,)}))


def test_first_full_allowance_candidate() -> None:
    """Select one printed rate without granting a payment or losing its gaps."""
    rule, calendar = training_period()
    zone = ZoneInfo(rule.timezone)
    rate = PublishedAllowanceRate(
        allowance_id="training-a",
        label="Training",
        scope="Eligible grade A",
        citation="Table 4",
        unit="year",
        payment_basis="fortnightly",
        amounts_aud=("1820", "1975.25"),
    )
    first = PublishedAllowanceDate(
        trigger_on=date(2026, 1, 1),
        date_basis="first_full_pay_period",
        comparison_only=True,
    )
    current = PublishedAllowanceDate(
        trigger_on=rule.trigger_at.date(),
        date_basis="first_full_pay_period",
    )
    schedule = PublishedAllowanceSchedule(
        schedule_id="training",
        columns=(first, current),
        rates=(
            rate.model_copy(
                update={"allowance_id": "training-b", "amounts_aud": ("10", "20")},
            ),
            rate,
        ),
    )
    grid = PublishedAllowanceCandidates(
        source_id=rule.source_id,
        source_sha256=rule.source_sha256,
        schedules=(schedule,),
        gaps=(
            CandidateGap(
                condition_id="other",
                component="Other grade",
                evidence="Table 4",
                reason="Grade unspecified",
            ),
        ),
    )
    registry = SourceRegistry(records=(source(),))

    def select(
        batch: PublishedAllowanceCandidates = grid,
        trigger: FirstFullPeriodRule = rule,
        dates: PeriodCalendar = calendar,
        sources: SourceRegistry = registry,
    ) -> ConditionCandidateSet:
        return first_full_allowance_candidate(
            batch,
            component="training",
            rule=trigger,
            calendar=dates,
            sources=sources,
        )

    candidate = select()
    (item,) = candidate.conditions
    assert_that(candidate.gaps == grid.gaps and item.status == "candidate")
    assert_that(
        item.condition_id == rate.allowance_id and item.value == Decimal("1975.25"),
    )
    assert_that(item.unit == "AUD/year" and item.kind == "fixed_annual")
    assert_that(
        item.effective_from == date(2026, 6, 1)
        and item.effective_to == date(2026, 6, 15),
    )
    assert_that(rate.scope in item.citation and rule.citation in item.citation)
    decisions = CandidateReview(
        candidate_sha256=candidate.sha256(),
        release_id="reviewed",
        knowledge_date=date(2026, 7, 1),
        decisions=(
            CandidateDecision(
                condition_id="training-a",
                accepted=True,
                evidence="Synthetic eligibility",
            ),
            CandidateDecision(
                condition_id="other",
                accepted=False,
                evidence="Unresolved",
            ),
        ),
    )
    release, _ = build_condition_subset(candidate, decisions)
    result = cost_periodic_allowance(
        release,
        "training",
        allowance_period(portion("ordinary", "38", "1", "1")),
    )
    assert_that(result.payable == Fraction("1975.25") / 52)
    changed = select(dates=calendar.model_copy(update={"calendar_id": "other"}))
    with pytest.raises(ValueError, match="candidate hash"):
        build_condition_subset(changed, decisions)

    for invalid in (
        {"rule_id": "missing"},
        {"source_id": "other"},
        {"source_sha256": "b" * 64},
        {"trigger_at": rule.trigger_at.replace(hour=1)},
        {"trigger_at": rule.trigger_at.replace(day=27)},
        {"trigger_at": datetime(2026, 1, 1, tzinfo=zone)},
    ):
        with pytest.raises(ValueError, match="allowance"):
            select(trigger=rule.model_copy(update=invalid))
    for rejected in (
        schedule.model_copy(
            update={
                "columns": (
                    first,
                    current.model_copy(update={"date_basis": "calendar"}),
                ),
            },
        ),
        schedule.model_copy(
            update={"rates": (rate.model_copy(update={"payment_basis": "lump_sum"}),)},
        ),
    ):
        with pytest.raises(ValueError, match="allowance"):
            select(batch=grid.model_copy(update={"schedules": (rejected,)}))
    with pytest.raises(ValueError, match="verified source"):
        select(trigger=rule.model_copy(update={"classification": "other"}))
    with pytest.raises(ValueError, match="held primary"):
        select(batch=grid.model_copy(update={"source_sha256": "b" * 64}))
    for end in (
        datetime(2026, 6, 8, tzinfo=zone),
        datetime(2026, 6, 15, 1, tzinfo=zone),
    ):
        with pytest.raises(ValueError, match="fortnight"):
            select(
                dates=calendar.model_copy(
                    update={"boundaries": (*calendar.boundaries[:-1], end)},
                ),
            )
    # A newer trigger can land on the same boundary or split a fortnight.
    for later in (
        PublishedAllowanceDate(
            trigger_on=date(2026, 6, 1),
            date_basis="first_full_pay_period",
        ),
        PublishedAllowanceDate(trigger_on=date(2026, 6, 14), date_basis="calendar"),
        PublishedAllowanceDate(
            trigger_on=date(2026, 6, 14),
            date_basis="first_pay_period",
        ),
    ):
        overlap = schedule.model_copy(update={"columns": (current, later)})
        with pytest.raises(ValueError, match="later column"):
            select(batch=grid.model_copy(update={"schedules": (overlap,)}))
    cut = SourceRegistry(records=(source(verified_through=date(2026, 6, 8)),))
    truncated = select(sources=cut)
    with pytest.raises(ValueError, match="verified source"):
        build_condition_subset(
            truncated,
            decisions.model_copy(update={"candidate_sha256": truncated.sha256()}),
        )


def test_review_first_full_wage_start() -> None:
    """Bind the full boundary to this wage and retain the original trigger."""
    zone = ZoneInfo("Australia/Darwin")
    rule = FirstFullPeriodRule(
        rule_id="fictional-august",
        jurisdiction="NT",
        employer="Synthetic employer",
        classification="Synthetic grade",
        timezone=zone.key,
        trigger_at=datetime(2025, 8, 9, tzinfo=zone),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic trigger",
        reviewed=True,
    )
    calendar = PeriodCalendar(
        calendar_id="synthetic-fortnight",
        boundaries=tuple(
            datetime(2025, m, d, tzinfo=zone) for m, d in ((7, 31), (8, 14), (8, 28))
        ),
        complete=True,
    )
    wage = PublishedWageCandidate(
        candidate_id="synthetic-full",
        classification=rule.classification,
        source_id=rule.source_id,
        source_sha256=rule.source_sha256,
        citation=rule.citation,
        trigger_on=date(2025, 8, 9),
        date_basis="first_full_pay_period",
        amounts_aud={"year": "82000"},
    )
    record = source(jurisdiction="NT", effective_from=date(2025, 8, 1))
    sources = SourceRegistry(records=(record,))
    when = date(2026, 1, 1)

    def resolve(
        candidate: PublishedWageCandidate = wage,
        trigger: FirstFullPeriodRule = rule,
        dates: PeriodCalendar = calendar,
        reviewed: date = when,
    ) -> ReviewedWageStart:
        return review_first_full_wage_start(
            candidate,
            rule=trigger,
            calendar=dates,
            sources=sources,
            reviewed_on=reviewed,
        )

    review = resolve()
    assert_that(review.effective_on == date(2025, 8, 14))
    assert_that(
        review.candidate_sha256 == wage.sha256()
        and calendar.calendar_id in review.evidence,
    )
    last = datetime(2025, 8, 29, tzinfo=zone)
    other = calendar.model_copy(
        update={
            "boundaries": (*calendar.boundaries[:2], last),
        },
    )
    assert_that(resolve(dates=other).evidence != review.evidence)

    def quote(start: date, candidate: PublishedWageCandidate = wage) -> UnitQuote:
        return published_wage_quote(
            candidate,
            "year",
            component="salary",
            period=(start, date(2025, 8, 28)),
            known_from=when,
            pay_period_review=review,
        )

    current = quote(review.effective_on)
    assert_that(current.amount == Decimal(82000) and current.status == "candidate")
    with pytest.raises(ValueError, match="does not match"):
        quote(date(2025, 8, 13))
    with pytest.raises(ValueError, match="does not match"):
        quote(
            review.effective_on,
            wage.model_copy(update={"amounts_aud": {"year": "82001"}}),
        )
    for update in (
        {"source_id": "wrong"},
        {"classification": "other"},
        {"source_sha256": "b" * 64},
        {"date_basis": "calendar"},
        {"date_basis": "first_pay_period"},
        {"trigger_on": date(2025, 8, 8)},
    ):
        with pytest.raises(ValueError, match="full pay period"):
            resolve(wage.model_copy(update=update))
    with pytest.raises(ValueError, match="retrieval"):
        resolve(reviewed=date(2025, 12, 31))
    with pytest.raises(ValueError, match="table ends"):
        resolve(wage.model_copy(update={"last_published_day": date(2025, 8, 13)}))
    late = RetrospectiveAuthority(
        entitlement_from=date(2025, 8, 1),
        entitlement_to=date(2025, 10, 1),
        known_from=date(2025, 10, 1),
        as_known_at=date(2026, 1, 2),
        citation="Synthetic backpay",
        reviewed=True,
    )
    with pytest.raises(ValueError, match="postdates"):
        resolve(trigger=rule.model_copy(update={"retrospective": late}))
    with pytest.raises(ValueError, match="full pay period"):
        resolve(
            trigger=rule.model_copy(
                update={"trigger_at": rule.trigger_at.replace(hour=1)},
            ),
        )
    with pytest.raises(ValueError, match="midnight"):
        resolve(
            dates=calendar.model_copy(
                update={
                    "boundaries": tuple(t.replace(hour=0) for t in calendar.boundaries),
                },
            ),
        )
    with pytest.raises(ValueError, match="complete"):
        resolve(dates=calendar.model_copy(update={"complete": False}))


def test_first_pay_period_wording_needs_a_bound_review() -> None:
    """Preserve an unspecific trigger until its payroll boundary is reviewed."""
    wage = PublishedWageCandidate(
        candidate_id="synthetic-first-period",
        classification="Synthetic grade",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic award minimum, table 1",
        trigger_on=date(2022, 7, 1),
        date_basis="first_pay_period",
        amounts_aud={"year": "12345.67"},
    )

    def select(
        review: ReviewedWageStart | None,
        candidate: PublishedWageCandidate = wage,
    ) -> UnitQuote:
        return published_wage_quote(
            candidate,
            "year",
            component="award-floor",
            period=(date(2022, 7, 7), date(2022, 7, 21)),
            known_from=date(2022, 7, 21),
            pay_period_review=review,
        )

    with pytest.raises(ValueError, match="reviewed pay-period"):
        select(None)
    review = ReviewedWageStart(
        candidate_id=wage.candidate_id,
        candidate_sha256=wage.sha256(),
        effective_on=date(2022, 7, 7),
        reviewed_on=date(2022, 7, 21),
        evidence="Fictional reviewed interpretation and payroll calendar",
        reviewed=True,
    )
    quote = select(review)
    assert_that(quote.status == "candidate" and quote.amount == Decimal("12345.67"))
    assert_that(quote.starts_on == review.effective_on)
    for update, message in (
        ({"candidate_id": "another"}, "does not match"),
        ({"candidate_sha256": "b" * 64}, "does not match"),
        ({"effective_on": date(2022, 6, 30)}, "does not match"),
        ({"effective_on": date(2022, 7, 8)}, "does not match"),
        ({"reviewed_on": date(2022, 7, 22)}, "does not match"),
        ({"evidence": " "}, "String should match pattern"),
        ({"reviewed": False}, "Input should be True"),
    ):
        with pytest.raises(ValueError, match=message):
            select(review.model_copy(update=update))
    for update in (
        {"source_id": "another"},
        {"source_sha256": "b" * 64},
        {"classification": "Another grade"},
        {"amounts_aud": {"year": "12345.68"}},
    ):
        with pytest.raises(ValueError, match="does not match"):
            select(review, wage.model_copy(update=update))
    with pytest.raises(ValueError, match="only used with first-pay-period"):
        select(review, wage.model_copy(update={"date_basis": "calendar"}))


def test_published_wage_candidates_enforce_exact_values_and_held_source() -> None:
    """Reject inexact input and a source mismatch before freezing the candidate."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    raw = (root / "workforce-national-award-source-rates.json").read_bytes()
    sources = SourceRegistry.model_validate_json(
        (root / "workforce-national-award-sources.json").read_bytes(),
    )
    batch = PublishedWageCandidates.model_validate_json(raw)
    batch.check_sources(sources)
    with pytest.raises(ValueError, match="held primary source"):
        batch.check_sources(SourceRegistry(records=(source(),)))
    repeated = batch.model_copy(update={"records": (*batch.records, batch.records[0])})
    with pytest.raises(ValueError, match="candidate identities must be unique"):
        repeated.check_sources(sources)
    malformed = raw.replace(b'"year": "81432"', b'"year": 81432', 1)
    assert_that(malformed != raw)
    with pytest.raises(ValueError, match="valid string"):
        PublishedWageCandidates.model_validate_json(malformed)


def test_casual_wage_preserves_first_and_subsequent_units() -> None:
    """The two published columns do not establish a general hourly price."""
    row = PublishedWageCandidate(
        candidate_id="fictional-casual",
        classification="Fictional grade",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Example table",
        trigger_on=date(2026, 1, 1),
        date_basis="calendar",
        amounts_aud={"first_hour": "77.11", "subsequent_half_hour": "31.22"},
    )
    period = (row.trigger_on, date(2026, 2, 1))
    first = published_wage_quote(
        row,
        "first_hour",
        component="casual",
        period=period,
        known_from=period[1],
    )
    later = published_wage_quote(
        row,
        "subsequent_half_hour",
        component="casual",
        period=period,
        known_from=period[1],
    )
    assert_that(first.amount == Decimal("77.11") and first.unit == "first_hour")
    assert_that(
        later.amount == Decimal("31.22") and later.unit == "subsequent_half_hour",
    )
    assert_that(first.quote_id != later.quote_id)
    with pytest.raises(ValueError, match="not published"):
        published_wage_quote(
            row,
            "hour",
            component="casual",
            period=period,
            known_from=period[1],
        )


def test_published_wage_column_is_an_unaccepted_exact_quote() -> None:
    """Copy one source column and citation; require review before pricing."""
    wage = PublishedWageCandidate(
        candidate_id="synthetic-wage",
        classification="Synthetic grade",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic wage table, row 1",
        trigger_on=date(2026, 1, 15),
        date_basis="first_full_pay_period",
        amounts_aud={"fortnight": "100.01", "year": "2700"},
    )
    selected = published_wage_quote(
        wage,
        "fortnight",
        component="salary",
        period=(date(2026, 1, 15), date(2026, 2, 1)),
        known_from=date(2026, 2, 1),
    )
    assert_that(selected.status == "candidate")
    assert_that(selected.amount == Decimal("100.01") and selected.unit == "fortnight")
    assert_that(selected.citation == wage.citation)
    assert_that(selected.source_id == wage.source_id)
    assert_that(selected.source_sha256 == wage.source_sha256)
    assert_that(
        selected.quote_id == f"{wage.source_id}:{wage.candidate_id}:salary:fortnight",
    )
    annual = published_wage_quote(
        wage,
        "year",
        component="salary",
        period=(date(2026, 1, 15), date(2026, 2, 1)),
        known_from=date(2026, 2, 1),
    )
    assert_that(annual.amount == Decimal(2700) and annual.unit == "year")
    assert_that(annual.quote_id != selected.quote_id)
    floor = published_wage_quote(
        wage,
        "fortnight",
        component="award-floor",
        period=(date(2026, 1, 15), date(2026, 2, 1)),
        known_from=date(2026, 2, 1),
    )
    assert_that(floor.quote_id != selected.quote_id)
    embedded_delimiter = published_wage_quote(
        wage.model_copy(update={"candidate_id": "wage:floor"}),
        "fortnight",
        component="salary",
        period=(date(2026, 1, 15), date(2026, 2, 1)),
        known_from=date(2026, 2, 1),
    )
    delimiter_in_component = published_wage_quote(
        wage.model_copy(update={"candidate_id": "wage"}),
        "fortnight",
        component="floor:salary",
        period=(date(2026, 1, 15), date(2026, 2, 1)),
        known_from=date(2026, 2, 1),
    )
    assert_that(embedded_delimiter.quote_id != delimiter_in_component.quote_id)
    release_data = {
        "release_id": "reviewed-wage",
        "currency": "AUD",
        "as_known_on": date(2026, 2, 1),
        "jurisdiction": "QLD",
        "employer": "Synthetic employer",
        "classification": "Synthetic grade",
        "sources": SourceRegistry(records=(source(),)),
        "quotes": (selected,),
    }
    with pytest.raises(ValueError, match="accepted"):
        UnitQuoteRelease.model_validate(release_data)
    accepted = selected.model_copy(update={"status": "accepted"})
    accepted_floor = floor.model_copy(update={"status": "accepted"})
    release = UnitQuoteRelease.model_validate(
        release_data | {"quotes": (accepted, accepted_floor)},
    )
    quantity = QuoteQuantity(
        quantity_id="synthetic-period",
        quote_id=selected.quote_id,
        unit="fortnight",
        quantity=Decimal(1),
        valued_on=date(2026, 1, 15),
        quantity_kind="analyst_assumption",
        basis="A reviewed synthetic payroll period",
    )
    assert_that(price_units(release, (quantity,)).total == Fraction(10001, 100))
    with pytest.raises(ValueError, match="published"):
        published_wage_quote(
            wage,
            "hour",
            component="salary",
            period=(date(2026, 1, 15), date(2026, 2, 1)),
            known_from=date(2026, 2, 1),
        )
    with pytest.raises(ValueError, match="trigger"):
        published_wage_quote(
            wage,
            "fortnight",
            component="salary",
            period=(date(2026, 1, 14), date(2026, 2, 1)),
            known_from=date(2026, 2, 1),
        )


@pytest.mark.parametrize(
    "candidate_id",
    [
        "ma000027-dental-assistant-level3-20260701",
        "ma000027-pathology-collector-level5-20260701",
    ],
)
def test_published_transition_quote_stops_after_last_published_day(
    candidate_id: str,
) -> None:
    """The stated final day is inclusive, while the quote end is exclusive."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    batch = PublishedWageCandidates.model_validate_json(
        (root / "workforce-national-award-source-rates.json").read_bytes(),
    )
    wage = next(row for row in batch.records if row.candidate_id == candidate_id)
    assert_that(wage.last_published_day == date(2026, 12, 31))
    final_day = published_wage_quote(
        wage,
        "hour",
        component="salary",
        period=(date(2026, 12, 31), date(2027, 1, 1)),
        known_from=date(2026, 12, 1),
    )
    assert_that(final_day.status == "candidate")
    for period in (
        (date(2026, 12, 31), date(2027, 1, 2)),
        (date(2027, 1, 1), date(2027, 2, 1)),
    ):
        with pytest.raises(ValueError, match="last published day"):
            published_wage_quote(
                wage,
                "hour",
                component="salary",
                period=period,
                known_from=date(2026, 12, 1),
            )


def test_calendar_wage_quote_cannot_start_before_its_published_date() -> None:
    """A calendar date is a lower bound, including for a spanning quote."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    batch = PublishedWageCandidates.model_validate_json(
        (root / "workforce-held-public-wage-source-rates.json").read_bytes(),
    )
    wage = next(
        row
        for row in batch.records
        if row.candidate_id == "nt-schedule-11-ao3-salary-row-1-2025-11-17"
    )
    assert_that(wage.date_basis == "calendar" and wage.trigger_on == date(2025, 11, 17))
    for period in (
        (date(2025, 11, 16), date(2025, 11, 17)),
        (date(2025, 11, 16), date(2025, 11, 18)),
    ):
        with pytest.raises(ValueError, match="published calendar trigger"):
            published_wage_quote(
                wage,
                "year",
                component="salary",
                period=period,
                known_from=date(2025, 11, 18),
            )
    for period in (
        (date(2025, 11, 17), date(2025, 11, 18)),
        (date(2025, 11, 18), date(2025, 11, 19)),
    ):
        quote = published_wage_quote(
            wage,
            "year",
            component="salary",
            period=period,
            known_from=date(2025, 11, 18),
        )
        assert_that(quote.status == "candidate")
        assert_that((quote.starts_on, quote.ends_on) == period)
        assert_that(str(quote.amount) == wage.amounts_aud["year"])


def test_wage_quote_without_a_last_day_or_at_date_max_remains_usable() -> None:
    """Do not invent an expiry or overflow the maximum representable date."""
    wage = PublishedWageCandidate(
        candidate_id="synthetic-wage-boundary",
        classification="Synthetic grade",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic wage table",
        trigger_on=date(2026, 1, 1),
        date_basis="calendar",
        amounts_aud={"hour": "10"},
    )
    period = (date(9999, 12, 30), date.max)
    for candidate in (wage, wage.model_copy(update={"last_published_day": date.max})):
        quote = published_wage_quote(
            candidate,
            "hour",
            component="salary",
            period=period,
            known_from=date(2026, 2, 1),
        )
        assert_that((quote.starts_on, quote.ends_on) == period)


def test_calendar_wage_quote_respects_inclusive_leap_day() -> None:
    """Calendar-based tables use the same inclusive source boundary."""
    wage = PublishedWageCandidate(
        candidate_id="synthetic-calendar-wage",
        classification="Synthetic grade",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic dated table",
        trigger_on=date(2024, 1, 1),
        date_basis="calendar",
        last_published_day=date(2024, 2, 29),
        amounts_aud={"hour": "10"},
    )
    last_day = published_wage_quote(
        wage,
        "hour",
        component="salary",
        period=(date(2024, 2, 29), date(2024, 3, 1)),
        known_from=date(2024, 3, 1),
    )
    assert_that(last_day.status == "candidate")
    with pytest.raises(ValueError, match="last published day"):
        published_wage_quote(
            wage,
            "hour",
            component="salary",
            period=(date(2024, 2, 29), date(2024, 3, 2)),
            known_from=date(2024, 3, 1),
        )


def test_published_ordinary_hours_stay_with_their_source_and_wage_rows() -> None:
    """Preserve source-specific minutes and reject misleading links."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    raw = (root / "workforce-national-award-source-rates.json").read_bytes()
    batch = PublishedWageCandidates.model_validate_json(raw)
    by_wage = {
        wage_id: hours
        for hours in batch.ordinary_hours
        for wage_id in hours.wage_candidate_ids
    }
    pacct = by_wage["ma000007-hew-5-1-pacct-20260701"]
    other = by_wage["ma000007-hew-5-1-other-20260701"]
    academic = by_wage["ma000006-academic-level-a-step-6-20260701"]
    pacct_minutes = 36 * 60 + 45
    other_minutes = 38 * 60
    assert_that(pacct.minutes_per_week == pacct_minutes)
    assert_that(other.minutes_per_week == other_minutes)
    assert_that(academic.basis == "nes_reference")
    assert_that(set(by_wage) == {item.candidate_id for item in batch.records})

    legacy = batch.model_dump(exclude={"ordinary_hours", "leave_loading"})
    invalid_source = pacct.model_copy(update={"source_id": academic.source_id})
    for invalid in ((invalid_source,), (pacct, pacct)):
        with pytest.raises(ValueError, match="distinct wage row with its own source"):
            PublishedWageCandidates.model_validate(
                {**legacy, "ordinary_hours": invalid},
            )
    assert_that(PublishedWageCandidates.model_validate(legacy).model_dump() == legacy)


def test_published_leave_loading_keeps_the_held_award_variations() -> None:
    """The shared percentage must retain each cap and alternative's basis."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    raw = (root / "workforce-national-award-source-rates.json").read_bytes()
    batch = PublishedWageCandidates.model_validate_json(raw)
    by_wage = {
        wage_id: loading
        for loading in batch.leave_loading
        for wage_id in loading.wage_candidate_ids
    }
    assert_that(set(by_wage) == {row.candidate_id for row in batch.records})
    assert_that({loading.rate for loading in batch.leave_loading} == {Fraction(7, 40)})
    ambulance = by_wage["ma000098-ambulance-officer-year1-20260701"]
    pharmacist = by_wage["ma000012-community-pharmacist-20260701"]
    nurse = by_wage["ma000034-non-aged-care-nurse-level1-point1-20260701"]
    medic = by_wage["ma000031-resident-medical-practitioner-1-20260701"]
    academic = by_wage["ma000006-academic-level-a-step-6-20260701"]
    assert_that(ambulance.shiftworker_alternative is None)
    assert_that(pharmacist.day_worker_alternative == "weekend_penalties")
    assert_that(pharmacist.basis == "minimum_rate")
    cap_weeks = 4
    assert_that(nurse.day_worker_hours_cap == cap_weeks * 38)
    assert_that(medic.standard_weeks_cap == cap_weeks)
    academic_cap_basis = "abs_may_average_weekly_total_male_earnings"
    assert_that(academic.earnings_cap_basis == academic_cap_basis)
    legacy = batch.model_dump(exclude={"leave_loading"})
    assert_that(PublishedWageCandidates.model_validate(legacy).model_dump() == legacy)
    misplaced = academic.model_copy(update={"source_id": nurse.source_id})
    with pytest.raises(ValueError, match="distinct wage row with its own source"):
        PublishedWageCandidates.model_validate(
            {**legacy, "leave_loading": (misplaced,)},
        )


def test_published_superannuation_changes_cap_and_basis_at_the_local_payday() -> None:
    """The same general percentage spans two distinct statutory cap windows."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    raw = (root / "workforce-national-award-source-rates.json").read_bytes()
    batch = PublishedWageCandidates.model_validate_json(raw)
    captured = batch.superannuation
    if captured is None:
        pytest.fail("Expected the held superannuation bundle")
    assert_that(
        {wage for rule in captured.awards for wage in rule.wage_candidate_ids}
        == {row.candidate_id for row in batch.records},
    )
    zone = ZoneInfo("Australia/Brisbane")
    boundary = datetime(2026, 7, 1, tzinfo=zone)
    previous = ContributionPeriod(
        period_id="quarter-close",
        resource_id="fictional-worker",
        allocation_id="fictional-scope",
        starts_at=datetime(2026, 6, 30, tzinfo=zone),
        ends_at=boundary,
        earnings_complete=True,
    )
    current = previous.model_copy(
        update={
            "period_id": "first-payday",
            "starts_at": boundary.astimezone(UTC),
            "ends_at": datetime(2026, 7, 2, tzinfo=zone),
        },
    )
    bases = ("eligible-pay",)
    no_prior_earnings = Decimal(0)
    schedule = captured.commonwealth
    old = schedule.contribution_rule(
        previous,
        earnings_basis="ordinary_time_earnings",
        bases=bases,
        prior_eligible_earnings=no_prior_earnings,
        local_timezone=zone.key,
    ).alternatives[0]
    new = schedule.contribution_rule(
        current,
        earnings_basis="qualifying_earnings",
        bases=bases,
        prior_eligible_earnings=no_prior_earnings,
        local_timezone=zone.key,
    ).alternatives[0]
    if old.cap is None or new.cap is None:
        pytest.fail("Expected both reviewed cap windows")
    assert_that(old.cap.limit == Decimal(62500))
    assert_that(old.cap.ends_at == boundary)
    assert_that(new.cap.limit == Decimal(270830))
    assert_that(new.cap.ends_at == datetime(2027, 7, 1, tzinfo=zone))
    assert_that(old.factors[0].fraction == new.factors[0].fraction == Decimal("0.12"))
    with pytest.raises(ValueError, match="dated earnings basis"):
        schedule.contribution_rule(
            current,
            earnings_basis="ordinary_time_earnings",
            bases=bases,
            prior_eligible_earnings=no_prior_earnings,
            local_timezone=zone.key,
        )


def test_published_overtime_reuses_profiles_with_distinct_award_scopes() -> None:
    """Keep the original wage basis, day and source when profiles coincide."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    raw = (root / "workforce-national-award-source-rates.json").read_bytes()
    batch = PublishedWageCandidates.model_validate_json(raw)
    schedule = batch.overtime
    if schedule is None:
        pytest.fail("Expected the held overtime schedule")
    by_wage = {
        wage_id: award
        for award in schedule.awards
        for wage_id in award.wage_candidate_ids
    }
    academic = "ma000006-academic-level-a-step-6-20260701"
    assert_that(
        set(by_wage) == {row.candidate_id for row in batch.records} - {academic},
    )
    profile_count = 4
    assert_that(len(schedule.profiles) == profile_count)
    pacct = by_wage["ma000007-hew-5-1-pacct-20260701"]
    other = by_wage["ma000007-hew-5-1-other-20260701"]
    ambulance = by_wage["ma000098-ambulance-officer-year1-20260701"]
    health_worker = by_wage["ma000115-generalist-grade3-level1-20260701"]
    assert_that(pacct.basis == other.basis == "minimum_hourly_rate")
    assert_that(ambulance.basis == "ordinary_hourly_rate")
    assert_that(pacct.day_profiles["weekday"] == pacct.day_profiles["saturday"])
    assert_that(other.day_profiles["weekday"] == ambulance.day_profiles["weekday"])
    assert_that(ambulance.day_profiles["saturday"] == ambulance.day_profiles["sunday"])
    assert_that(ambulance.day_profiles["weekday"] != ambulance.day_profiles["saturday"])
    assert_that(set(health_worker.day_profiles) == {"weekday"})
    pacct_tiers = schedule.profiles[pacct.day_profiles["weekday"]]
    assert_that(
        [(tier.threshold_hours, tier.multiplier) for tier in pacct_tiers]
        == [(Decimal(0), Decimal("1.5")), (Decimal(3), Decimal(2))],
    )

    legacy = batch.model_dump_json(exclude={"overtime"})
    assert_that(
        PublishedWageCandidates.model_validate_json(legacy).model_dump_json() == legacy,
    )
    unknown_profile = raw.replace(
        b'"weekday": "first-two-hours"',
        b'"weekday": "unknown"',
    )
    with pytest.raises(ValueError, match="defined overtime profile"):
        PublishedWageCandidates.model_validate_json(unknown_profile)
    profiles = {
        **schedule.profiles,
        "first-two-hours": tuple(reversed(schedule.profiles["first-two-hours"])),
    }
    with pytest.raises(ValueError, match="Overtime tiers must increase"):
        type(schedule).model_validate({"profiles": profiles, "awards": schedule.awards})


def test_published_on_call_and_progression_keep_each_award_basis() -> None:
    """Freeze exact quoted terms apart from individual eligibility and payroll dates."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    raw = (root / "workforce-national-award-source-rates.json").read_bytes()
    batch = PublishedWageCandidates.model_validate_json(raw)
    sources = SourceRegistry.model_validate_json(
        (root / "workforce-national-award-sources.json").read_bytes(),
    )
    batch.check_sources(sources)
    ambulance = next(
        item for item in batch.on_call if item.source_id.startswith("ma000098")
    )
    assert_that(ambulance.rates["on_call"].value == "4.38")
    assert_that(ambulance.rates["control_call"].basis == "AUD_per_hour_or_part")
    assert_that(ambulance.first_full_pay_period_on_or_after == date(2026, 7, 1))
    senior = next(item for item in batch.on_call if item.salary_for_all_purposes)
    assert_that(senior.wage_candidate_ids == ())
    assert_that(senior.rates["senior_doctor"].basis == "fraction_of_annual_base_salary")
    assert_that(senior.rates["senior_doctor"].value == "0.10")
    assert_that(senior.first_full_pay_period_on_or_after is None)
    wrong_hash = senior.model_copy(update={"source_sha256": "0" * 64})
    with pytest.raises(ValueError, match="held primary source"):
        batch.model_copy(update={"on_call": (wrong_hash,)}).check_sources(sources)

    by_award = {item.source_id[:8]: item for item in batch.progression}
    assert_that(
        {key: item.part_time_or_casual_hours for key, item in by_award.items()}
        == {"ma000027": None, "ma000031": 1824, "ma000034": 1786, "ma000115": None},
    )
    assert_that(
        by_award["ma000034"].next_amounts_aud == {"week": "1244.50", "hour": "32.75"},
    )
    continuous_service_months = 12
    assert_that(
        by_award["ma000115"].minimum_continuous_months == continuous_service_months,
    )

    legacy = batch.model_dump_json(exclude={"on_call", "progression"})
    assert_that(
        PublishedWageCandidates.model_validate_json(legacy).model_dump_json() == legacy,
    )
    malformed = raw.replace(b'"value": "4.38"', b'"value": 4.38')
    with pytest.raises(ValueError, match="valid string"):
        PublishedWageCandidates.model_validate_json(malformed)


def test_health_professional_award_uses_october_classification() -> None:
    """The new AQF rate waits for the first full October pay period."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    batch = PublishedWageCandidates.model_validate_json(
        (root / "workforce-national-award-source-rates.json").read_bytes(),
    )
    wage = next(
        row for row in batch.records if "physiotherapist-aqf7-year1" in row.candidate_id
    )
    assert_that(wage.candidate_id.endswith("20261001"))
    assert_that(wage.trigger_on == date(2026, 10, 1))
    assert_that("17.1(c)" in wage.citation)
    progression = next(
        item for item in batch.progression if item.source_id == wage.source_id
    )
    assert_that(progression.part_time_or_casual_hours is None)
    assert_that("years of experience" in progression.scope)
    assert_that("17.1(c)" in progression.next_wage_citation)

    with pytest.raises(ValueError, match="published pay-period trigger"):
        published_wage_quote(
            wage,
            "hour",
            component="salary",
            period=(date(2026, 9, 30), date(2026, 10, 1)),
            known_from=date(2026, 10, 1),
        )
    zone = ZoneInfo("Australia/Brisbane")
    calendar = PeriodCalendar(
        calendar_id="fictional-fortnight",
        boundaries=tuple(
            datetime.fromisoformat(value).replace(tzinfo=zone)
            for value in ("2026-09-28", "2026-10-12", "2026-10-26")
        ),
        complete=True,
    )
    rule = FirstFullPeriodRule(
        rule_id="fictional-october-award-trigger",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        timezone="Australia/Brisbane",
        trigger_at=datetime(2026, 10, 1, tzinfo=zone),
        source_id=wage.source_id,
        source_sha256=wage.source_sha256,
        citation="MA000027 clause 17.1, PR814029",
        reviewed=True,
    )
    fictional_source = source(
        source_id=wage.source_id,
        sha256=wage.source_sha256,
        effective_from=date(2026, 10, 1),
        retrieved_at=datetime(2026, 11, 30, tzinfo=UTC),
    )
    fictional_sources = SourceRegistry(records=(fictional_source,))
    period = first_full_period(rule, calendar, fictional_sources)
    assert_that(period.effective_date == date(2026, 10, 12))
    quote = published_wage_quote(
        wage,
        "hour",
        component="salary",
        period=(period.effective_date, date(2026, 10, 26)),
        known_from=date(2026, 11, 30),
    )
    assert_that(quote.amount == Decimal("34.44") and quote.status == "candidate")


def pending(identity: str, kind: str, value: str, unit: str) -> Condition:
    """Reuse the supported condition record with an explicit candidate status."""
    return condition(identity, kind, value, unit).model_copy(
        update={"status": "candidate"},
    )


@pytest.fixture
def candidates() -> ConditionCandidateSet:
    """Supply a scoped draft with salary, paid hours and a missing allowance."""
    return ConditionCandidateSet(
        candidate_id="synthetic-intake",
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        conditions=(
            pending("salary", "salary", "100000", "AUD/year"),
            pending("hours", "paid_hours", "2000", "hours/year"),
        ),
        gaps=(
            CandidateGap(
                condition_id="allowance",
                component="allowance",
                evidence="Synthetic missing appointment record",
                reason="Eligibility and amount unresolved",
            ),
        ),
    )


def review(candidates: ConditionCandidateSet) -> CandidateReview:
    """Account for every candidate and gap against one exact draft."""
    return CandidateReview(
        candidate_sha256=candidates.sha256(),
        release_id="synthetic-accepted",
        knowledge_date=date(2026, 6, 1),
        decisions=(
            CandidateDecision(
                condition_id="salary",
                accepted=True,
                evidence="Synthetic salary review",
            ),
            CandidateDecision(
                condition_id="hours",
                accepted=True,
                evidence="Synthetic hours review",
            ),
            CandidateDecision(
                condition_id="allowance",
                accepted=False,
                evidence="Synthetic eligibility gap retained",
            ),
        ),
    )


def test_review_cannot_predate_accepted_source_capture(
    candidates: ConditionCandidateSet,
) -> None:
    """A candidate hash does not make later-held evidence available earlier."""
    later_source = source(retrieved_at=datetime(2026, 6, 2, tzinfo=UTC))
    draft = candidates.model_copy(
        update={"sources": SourceRegistry(records=(later_source,))},
    )
    reviewed = review(draft)
    with pytest.raises(ValueError, match="retriev"):
        build_condition_subset(draft, reviewed)
    later = reviewed.model_copy(update={"knowledge_date": date(2026, 6, 2)})
    accepted, _ = build_condition_subset(draft, later)
    assert_that(accepted.as_known_at == date(2026, 6, 2))


def test_condition_review_builds_a_costable_replayable_subset(
    candidates: ConditionCandidateSet,
) -> None:
    """Use the existing costing and replay APIs on the approved exact subset."""
    reviewed = review(candidates)
    restored = ConditionCandidateSet.model_validate_json(candidates.model_dump_json())
    restored_review = CandidateReview.model_validate_json(reviewed.model_dump_json())
    result, pin = build_condition_subset(restored, restored_review)
    accepted = tuple(item.condition_id for item in result.conditions)
    assert_that(accepted == ("salary", "hours"))
    assert_that(candidates.gaps[0].condition_id == "allowance")
    assert_that(all(item.status == "candidate" for item in candidates.conditions))
    newer_salary = candidates.conditions[0].model_copy(
        update={"value": Decimal(110000)},
    )
    newer = candidates.model_copy(
        update={
            "candidate_id": "synthetic-correction",
            "conditions": (newer_salary, candidates.conditions[1]),
        },
    )
    later = review(newer).model_copy(
        update={
            "release_id": "synthetic-corrected",
            "knowledge_date": date(2026, 7, 1),
        },
    )
    corrected, latest_pin = build_condition_subset(newer, later)
    history = ConditionHistory(
        editions=(
            ReleaseEdition(release=result, known_from=reviewed.knowledge_date),
            ReleaseEdition(
                release=corrected,
                known_from=later.knowledge_date,
                supersedes=result.release_id,
            ),
        ),
    )
    worked = date(2026, 6, 1)
    snapshot = cost_condition_snapshot(history.replay(pin), worked, Decimal(2))
    assert_that(snapshot.total == Decimal(100))
    latest = cost_condition_snapshot(history.replay(latest_pin), worked, Decimal(2))
    assert_that(latest.total == Decimal(110))
    assert_that(history.select(reviewed.knowledge_date)[1] == pin)


@pytest.mark.parametrize("basis_id", ["salary", "hours"])
def test_review_requires_one_active_pay_basis(
    candidates: ConditionCandidateSet,
    basis_id: str,
) -> None:
    """Allow competing candidates and require one basis in the accepted release."""
    basis = next(
        item for item in candidates.conditions if item.condition_id == basis_id
    )
    alternative = basis.model_copy(
        update={"condition_id": "alternative", "component": "alternate basis"},
    )
    draft = candidates.model_copy(
        update={"conditions": (*candidates.conditions, alternative)},
    )
    reviewed = review(draft)
    decision = CandidateDecision(
        condition_id=alternative.condition_id,
        accepted=True,
        evidence="Synthetic alternative reviewed",
    )
    both = reviewed.model_copy(update={"decisions": (*reviewed.decisions, decision)})
    with pytest.raises(ValueError, match=f"Overlapping.*{basis_id} and alternative"):
        build_condition_subset(draft, both)

    declined = decision.model_copy(
        update={"accepted": False, "evidence": "Synthetic original basis selected"},
    )
    chosen = reviewed.model_copy(update={"decisions": (*reviewed.decisions, declined)})
    selected, _ = build_condition_subset(draft, chosen)
    result = cost_condition_snapshot(selected, date(2026, 6, 1), Decimal(2))
    assert_that(result.total == Decimal(100))


def test_review_keeps_conditions_in_the_declared_employment_basis(
    candidates: ConditionCandidateSet,
) -> None:
    """Bind reviewed appointment amounts and reject a different declared basis."""
    part_time = {"kind": "part_time", "fte": "1/2"}
    full_time = {"kind": "full_time", "fte": "1"}
    salary, hours = candidates.conditions
    conditions = [
        salary.model_dump(mode="json") | {"employment_basis": full_time},
        hours.model_dump(mode="json") | {"value": "1000"},
    ]
    draft_data = candidates.model_dump(mode="json") | {
        "employment_basis": part_time,
        "conditions": conditions,
    }
    draft = ConditionCandidateSet.model_validate_json(json.dumps(draft_data))
    wrong_review = review(draft)
    with pytest.raises(ValueError, match=r"employment basis.*release"):
        build_condition_subset(draft, wrong_review)

    conditions[0] = salary.model_dump(mode="json") | {
        "employment_basis": part_time,
        "value": "50000",
    }
    corrected = ConditionCandidateSet.model_validate_json(json.dumps(draft_data))
    with pytest.raises(ValueError, match="hash does not match"):
        build_condition_subset(corrected, wrong_review)
    accepted, _ = build_condition_subset(corrected, review(corrected))
    priced = cost_condition_snapshot(accepted, date(2026, 6, 1), Decimal(2))
    assert_that(priced.total == Decimal(100))
    assert_that(priced.model_dump(mode="json")["employment_basis"] == part_time)
    assert_that(
        priced.conditions[0].model_dump(mode="json")["employment_basis"] == part_time,
    )


def test_review_rejects_missing_or_stale_dispositions(
    candidates: ConditionCandidateSet,
) -> None:
    """A changed draft or an incomplete review requires a new explicit decision."""
    reviewed = review(candidates)
    changed = candidates.model_copy(update={"candidate_id": "later-intake"})
    with pytest.raises(ValueError, match="candidate hash"):
        build_condition_subset(changed, reviewed)
    short = reviewed.model_copy(update={"decisions": reviewed.decisions[:-1]})
    with pytest.raises(ValueError, match="exactly one review decision"):
        build_condition_subset(candidates, short)
    repeated = reviewed.model_copy(
        update={"decisions": (reviewed.decisions[0], *reviewed.decisions)},
    )
    with pytest.raises(ValueError, match="exactly one review decision"):
        build_condition_subset(candidates, repeated)


def test_review_cannot_promote_missing_or_unverified_evidence(
    candidates: ConditionCandidateSet,
) -> None:
    """Source and scope admission still belongs to the existing release schema."""
    reviewed = review(candidates)
    accepted_gap = reviewed.decisions[-1].model_copy(update={"accepted": True})
    invalid = reviewed.model_copy(
        update={"decisions": (*reviewed.decisions[:-1], accepted_gap)},
    )
    with pytest.raises(ValueError, match="unresolved condition gap"):
        build_condition_subset(candidates, invalid)

    unresolved = source().model_copy(update={"applicability": "unresolved"})
    without_source = candidates.model_copy(
        update={"sources": SourceRegistry(records=(unresolved,))},
    )
    with pytest.raises(ValueError, match="No verified source coverage"):
        build_condition_subset(without_source, review(without_source))

    future = source().model_copy(update={"published_on": date(2026, 7, 1)})
    with_future_source = candidates.model_copy(
        update={"sources": SourceRegistry(records=(future,))},
    )
    with pytest.raises(ValueError, match="publication postdates"):
        build_condition_subset(with_future_source, review(with_future_source))

    without_employer = candidates.model_copy(update={"employer": None})
    with pytest.raises(ValueError, match="employer and classification"):
        build_condition_subset(without_employer, review(without_employer))

    nothing_selected = reviewed.model_copy(
        update={
            "decisions": tuple(
                item.model_copy(update={"accepted": False})
                for item in reviewed.decisions
            ),
        },
    )
    with pytest.raises(ValueError, match="at least one accepted record"):
        build_condition_subset(candidates, nothing_selected)


def test_draft_requires_unique_pending_items_with_held_bytes(
    candidates: ConditionCandidateSet,
) -> None:
    """Reject inconsistent source hashes, reused IDs and accepted inputs."""
    first, second = candidates.conditions
    for update, message in (
        ({"conditions": (first, first)}, "identities must be unique"),
        (
            {"conditions": (first.model_copy(update={"status": "accepted"}), second)},
            "requires candidate status",
        ),
        (
            {
                "conditions": (
                    first.model_copy(update={"source_sha256": "b" * 64}),
                    second,
                ),
            },
            "declared held source hash",
        ),
    ):
        with pytest.raises(ValueError, match=message):
            ConditionCandidateSet.model_validate(candidates.model_dump() | update)


def test_rejected_candidate_source_does_not_change_accepted_cutoff(
    candidates: ConditionCandidateSet,
) -> None:
    """A later source can remain in the candidate set without being promoted."""
    future = source(
        source_id="later-source",
        sha256="b" * 64,
        published_on=date(2026, 7, 1),
    )
    pending_later = pending("later", "fixed_annual", "5000", "AUD/year").model_copy(
        update={"source_id": future.source_id, "source_sha256": future.sha256},
    )
    updated = ConditionCandidateSet.model_validate(
        candidates.model_dump()
        | {
            "sources": SourceRegistry(records=(*candidates.sources.records, future)),
            "conditions": (*candidates.conditions, pending_later),
        },
    )
    decision = CandidateDecision(
        condition_id="later",
        accepted=False,
        evidence="Synthetic source not selected in this edition",
    )
    reviewed = review(updated)
    reviewed = reviewed.model_copy(
        update={"decisions": (*reviewed.decisions, decision)},
    )
    result, _pin = build_condition_subset(updated, reviewed)
    assert_that(
        tuple(item.condition_id for item in result.conditions) == ("salary", "hours"),
    )


def test_first_salary_fortnight_keeps_the_reviewed_divisor() -> None:
    """The first local fortnight spans a clock change, not 336 elapsed hours."""
    zone = ZoneInfo("Australia/Sydney")
    rule = FirstFullPeriodRule(
        rule_id="salary",
        jurisdiction="ACT",
        employer="Synthetic employer",
        classification="Synthetic grade",
        timezone=zone.key,
        trigger_at=datetime(2026, 3, 21, tzinfo=zone),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic first full period",
        reviewed=True,
    )
    calendar = PeriodCalendar(
        calendar_id="fictional",
        boundaries=tuple(
            datetime(2026, m, d, tzinfo=zone) for m, d in ((3, 12), (3, 26), (4, 9))
        ),
        complete=True,
    )
    basis = FortnightlySalaryBasis(
        full_time_minutes_per_week=2205,
        annual_share=Fraction(12, 313),
        citation="Synthetic conversion and week",
    )
    wage = PublishedWageCandidate(
        candidate_id=rule.rule_id,
        classification=rule.classification,
        source_id=rule.source_id,
        source_sha256=rule.source_sha256,
        citation="Fictional salary table",
        trigger_on=date(2026, 3, 21),
        date_basis="first_full_pay_period",
        amounts_aud={"year": "77999.55"},
    )
    sources = SourceRegistry(records=(source(jurisdiction="ACT"),))

    hours_rule = PublishedOrdinaryHours(
        source_id=wage.source_id,
        wage_candidate_ids=(wage.candidate_id,),
        minutes_per_week=2205,
        basis="full_time_ordinary",
        scope="Fictional appointment",
        citation="Synthetic week",
        fortnightly_share=Fraction(12, 313),
    )
    loading = PublishedLeaveLoading(
        source_id=wage.source_id,
        wage_candidate_ids=(wage.candidate_id,),
        rate=Fraction(7, 40),
        basis="ordinary_pay",
        scope="Separate leave review",
        citation="Synthetic loading",
    )

    def select(
        row: PublishedWageCandidate = wage,
        *,
        other: tuple[PublishedWageCandidate, ...] = (),
        dates: PeriodCalendar = calendar,
        conversion: FortnightlySalaryBasis = basis,
        terms: PublishedOrdinaryHours = hours_rule,
    ) -> ConditionCandidateSet:
        return fortnightly_salary_candidate(
            PublishedWageCandidates(
                records=(row, *other),
                ordinary_hours=(terms,),
                leave_loading=(loading,),
            ),
            rule=rule,
            calendar=dates,
            sources=sources,
            basis=conversion,
        )

    draft = select()
    (item,) = draft.conditions
    assert_that(item.status == "candidate" and item.kind == "salary")
    assert_that(item.value == Decimal("77999.55"))
    assert_that(item.effective_from == date(2026, 3, 26))
    assert_that(item.effective_to == date(2026, 4, 9))
    for marker in (
        rule.citation,
        wage.citation,
        basis.citation,
        hours_rule.citation,
        "12/313",
        "2205",
    ):
        assert_that(marker in item.citation)
    hours = pending("hours", "paid_hours", "1911", "hours/year")
    intake = draft.model_copy(update={"conditions": (item, hours)})
    decisions = review(intake)
    decisions = decisions.model_copy(update={"decisions": decisions.decisions[:2]})
    release, _ = build_condition_subset(intake, decisions)
    result = cost_condition_snapshot(release, item.effective_from, Decimal("73.5"))
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == Fraction("77999.55") * 12 / 313,
    )
    with pytest.raises(ValueError, match="annual salaries"):
        select(wage.model_copy(update={"amounts_aud": {"week": "1500"}}))
    for share in (Fraction(1, 26), "ten_weekdays"):
        with pytest.raises(ValueError, match="fortnightly share"):
            select(conversion=basis.model_copy(update={"annual_share": share}))
    changed = select(dates=calendar.model_copy(update={"calendar_id": "different"}))
    assert_that(changed.sha256() != draft.sha256())

    for invalid in (
        {"candidate_id": "another"},
        {"amounts_aud": {"week": "1500"}},
        {"classification": "other"},
        {"date_basis": "calendar"},
        {"last_published_day": date(2026, 4, 7)},
    ):
        with pytest.raises(ValueError, match=r"salary|wage|table"):
            select(
                wage.model_copy(update=invalid),
                terms=hours_rule.model_copy(update={"fortnightly_share": None}),
            )
    for invalid in (
        {"full_time_minutes_per_week": True},
        {"annual_share": Fraction(0)},
        {"annual_share": Fraction(2)},
        {"citation": " "},
    ):
        with pytest.raises(ValueError, match="FortnightlySalaryBasis"):
            select(conversion=basis.model_copy(update=invalid))
    with pytest.raises(ValueError, match="full-time hours"):
        select(conversion=basis.model_copy(update={"full_time_minutes_per_week": 2280}))
    later = wage.model_copy(
        update={"candidate_id": "later", "trigger_on": date(2026, 3, 27)},
    )
    select(other=(later,))
    with pytest.raises(ValueError, match="fortnight"):
        select(
            dates=calendar.model_copy(
                update={
                    "boundaries": (
                        datetime(2026, 2, 26, tzinfo=zone),
                        *calendar.boundaries[1:],
                    ),
                },
            ),
        )
    # The next full-period trigger can wait until the following boundary.
    longer = calendar.model_copy(
        update={
            "boundaries": (*calendar.boundaries, datetime(2026, 4, 23, tzinfo=zone)),
        },
    )
    assert_that(select(dates=longer).conditions[0].effective_to == date(2026, 4, 23))
    with pytest.raises(ValueError, match="competing"):
        select(dates=longer, other=(later,))
    with pytest.raises(ValueError, match="fortnight"):
        select(
            dates=longer.model_copy(
                update={
                    "boundaries": (
                        *longer.boundaries,
                        datetime(2026, 5, 21, tzinfo=zone),
                    ),
                },
            ),
        )
    for change in (
        {"trigger_on": item.effective_from},
        {"trigger_on": wage.trigger_on},
        {"date_basis": "calendar"},
        {"date_basis": "first_pay_period"},
    ):
        with pytest.raises(ValueError, match="competing"):
            select(other=(later.model_copy(update=change),))


def test_ten_weekday_pay_keeps_the_award_and_each_financial_year() -> None:
    """Retain both authorities and price the 261-to-262-weekday change."""
    zone = ZoneInfo("Australia/Hobart")
    rule = FirstFullPeriodRule(
        rule_id="salary",
        jurisdiction="TAS",
        employer="Synthetic employer",
        classification="Synthetic grade",
        timezone=zone.key,
        trigger_at=datetime(2027, 6, 15, tzinfo=zone),
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic wage start",
        reviewed=True,
    )
    wage = PublishedWageCandidate(
        candidate_id=rule.rule_id,
        classification=rule.classification,
        source_id=rule.source_id,
        source_sha256=rule.source_sha256,
        citation="Fictional salary",
        trigger_on=date(2027, 6, 15),
        date_basis="first_full_pay_period",
        amounts_aud={"year": "108766"},
    )
    boundaries = tuple(
        datetime(2027, m, d, tzinfo=zone) for m, d in ((6, 3), (6, 17), (7, 1), (7, 15))
    )
    calendar = PeriodCalendar(
        calendar_id="fictional",
        boundaries=boundaries,
        complete=True,
    )
    award = PayrollDivisorEvidence(
        source_id="separate-award",
        source_sha256="b" * 64,
        citation="Fictional annual conversion",
    )
    salary_source = source(jurisdiction="TAS", verified_through=date(2027, 8, 1))
    divisor_source = salary_source.model_copy(
        update={"source_id": award.source_id, "sha256": award.source_sha256},
    )
    sources = SourceRegistry(records=(salary_source, divisor_source))
    basis = FortnightlySalaryBasis(
        full_time_minutes_per_week=2280,
        annual_share="ten_weekdays",
        citation="Synthetic hours",
        sources=(award,),
    )

    def select(
        dates: PeriodCalendar = calendar,
        registry: SourceRegistry = sources,
        conversion: FortnightlySalaryBasis = basis,
    ) -> ConditionCandidateSet:
        return fortnightly_salary_candidate(
            PublishedWageCandidates(records=(wage,)),
            rule=rule,
            calendar=dates,
            sources=registry,
            basis=conversion,
        )

    draft = select()
    first, second = draft.conditions
    assert_that(first.effective_to == second.effective_from == date(2027, 7, 1))
    assert_that(first.condition_id != second.condition_id)
    assert_that("10/261 weekdays" in first.citation)
    assert_that("10/262 weekdays" in second.citation)
    assert_that(
        FortnightlySalaryBasis.model_validate_json(basis.model_dump_json()) == basis,
    )
    for item in draft.conditions:
        assert_that(
            item.payroll_salary_divisor is not None
            and item.payroll_salary_divisor.sources == (award,),
        )
    capacity = pending("hours", "paid_hours", "1976", "hours/year").model_copy(
        update={
            "effective_from": first.effective_from,
            "effective_to": second.effective_to,
        },
    )
    intake = draft.model_copy(update={"conditions": (*draft.conditions, capacity)})
    decisions = CandidateReview(
        candidate_sha256=intake.sha256(),
        release_id="fictional",
        knowledge_date=date(2027, 7, 1),
        decisions=tuple(
            CandidateDecision(
                condition_id=c.condition_id,
                accepted=True,
                evidence="Test",
            )
            for c in intake.conditions
        ),
    )
    release, _ = build_condition_subset(intake, decisions)
    for day, count in ((date(2027, 6, 30), 261), (date(2027, 7, 1), 262)):
        result = cost_condition_snapshot(release, day, Decimal(76))
        assert_that(
            Fraction(result.exact_total_numerator, result.exact_total_denominator)
            == Fraction(1087660, count),
        )
    shifted = tuple(boundary + timedelta(days=1) for boundary in boundaries)
    with pytest.raises(ValueError, match="financial year"):
        select(dates=calendar.model_copy(update={"boundaries": shifted}))
    with pytest.raises(ValueError, match="source"):
        select(conversion=basis.model_copy(update={"sources": ()}))
    with pytest.raises(ValueError, match="held primary"):
        select(registry=SourceRegistry(records=(salary_source,)))
    short = divisor_source.model_copy(update={"verified_through": date(2027, 7, 1)})
    expired = select(registry=SourceRegistry(records=(salary_source, short)))
    with pytest.raises(ValueError, match="verified source"):
        build_condition_subset(
            expired,
            decisions.model_copy(
                update={
                    "candidate_sha256": expired.sha256(),
                    "decisions": decisions.decisions[:2],
                },
            ),
        )


def test_full_period_measured_allowance() -> None:
    """A weekly unit may start only inside the resolved local pay period."""
    rule, calendar = training_period()
    row = PublishedAllowanceRate(
        allowance_id=rule.rule_id,
        label="Training",
        scope="Eligible grade",
        citation="Table 4",
        unit="week",
        payment_basis="per_unit",
        amounts_aud=("12.40", "13.20"),
    )
    column = PublishedAllowanceDate(
        trigger_on=rule.trigger_at.date(),
        date_basis="first_full_pay_period",
    )
    start = date(2026, 6, 1)
    end = date(2026, 6, 15)

    def quote(
        period: tuple[date, date] = (start, end),
        trigger: FirstFullPeriodRule = rule,
        dates: PeriodCalendar = calendar,
        change: date = end,
        known: date = end,
    ) -> UnitQuote:
        table = PublishedAllowanceSchedule(
            schedule_id="training-grid",
            columns=(column, column.model_copy(update={"trigger_on": change})),
            rates=(row,),
        )
        return published_allowance_quote(
            PublishedAllowanceCandidates(
                source_id=rule.source_id,
                source_sha256=rule.source_sha256,
                schedules=(table,),
            ),
            row.allowance_id,
            period=period,
            known_from=known,
            sources=SourceRegistry(records=(source(),)),
            first_full=(trigger, dates),
        )

    price = quote()
    assert_that(price.amount == Decimal("12.40") and price.unit == "week")
    assert_that(price.status == "candidate" and "Period SHA-256" in price.citation)
    assert_that(quote((start, date(2026, 6, 8))).amount == price.amount)
    with pytest.raises(ValueError, match="complete period"):
        quote((column.trigger_on, end))
    with pytest.raises(ValueError, match="complete period"):
        quote((start, date(2026, 6, 16)), change=date(2026, 7, 1))
    with pytest.raises(ValueError, match="column"):
        quote(change=date(2026, 6, 12))
    for change in (
        {"rule_id": "other"},
        {"source_sha256": "b" * 64},
        {"trigger_at": rule.trigger_at + timedelta(hours=1)},
        {"trigger_at": rule.trigger_at + timedelta(days=1)},
    ):
        with pytest.raises(ValueError, match="match"):
            quote(trigger=rule.model_copy(update=change))
    late = calendar.model_copy(
        update={
            "boundaries": tuple(d + timedelta(hours=1) for d in calendar.boundaries),
        },
    )
    with pytest.raises(ValueError, match="midnight"):
        quote(dates=late)
    with pytest.raises(ValueError, match="retrieval"):
        quote(known=date(2025, 12, 31))
    authority = RetrospectiveAuthority(
        entitlement_from=column.trigger_on,
        entitlement_to=end,
        known_from=start,
        as_known_at=end,
        citation="Fictional retrospective review",
        reviewed=True,
    )
    later = rule.model_copy(update={"retrospective": authority})
    with pytest.raises(ValueError, match="postdates"):
        quote(trigger=later, known=start)
    assert_that(quote(trigger=later).amount == price.amount)


def test_calendar_salary_to_next_full_fortnight() -> None:
    """Keep the printed date even when the next raise waits for payday."""
    zone = ZoneInfo("Australia/Brisbane")
    wages = PublishedWageCandidate(
        candidate_id="fixed",
        classification="Synthetic grade",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Synthetic annual rate",
        trigger_on=date(2025, 12, 21),
        date_basis="calendar",
        amounts_aud={"year": "80000.45"},
    )
    later = wages.model_copy(
        update={
            "candidate_id": "increase",
            "trigger_on": date(2026, 1, 9),
            "date_basis": "first_full_pay_period",
            "amounts_aud": {"year": "83000"},
        },
    )
    dates = PeriodCalendar(
        calendar_id="synthetic-2026",
        boundaries=tuple(datetime(2026, 1, d, tzinfo=zone) for d in (1, 15, 29)),
        complete=True,
    )
    increase = FirstFullPeriodRule(
        rule_id=later.candidate_id,
        jurisdiction="QLD",
        employer="Synthetic employer",
        classification=later.classification,
        timezone=zone.key,
        trigger_at=datetime(2026, 1, 9, tzinfo=zone),
        source_id=later.source_id,
        source_sha256=later.source_sha256,
        citation="Fictional increase",
        reviewed=True,
    )
    backdated = RetrospectiveAuthority(
        entitlement_from=wages.trigger_on,
        entitlement_to=date(2026, 1, 1),
        known_from=date(2026, 1, 1),
        as_known_at=date(2026, 2, 1),
        citation="Synthetic retrospective authority",
        reviewed=True,
    )
    rule = CalendarSalaryRule(
        rule_id=wages.candidate_id,
        wage_sha256=wages.sha256(),
        jurisdiction=increase.jurisdiction,
        employer=increase.employer,
        starts_on=wages.trigger_on,
        ends_on=date(2026, 1, 15),
        citation="Fixed commencement",
        retrospective=backdated,
        next_rule=increase,
        reviewed=True,
    )
    basis = FortnightlySalaryBasis(
        full_time_minutes_per_week=2280,
        annual_share=Fraction(12, 313),
        citation="Synthetic conversion",
    )

    def select(
        start: CalendarSalaryRule = rule,
        table: tuple[PublishedWageCandidate, ...] = (wages, later),
        calendar: PeriodCalendar | None = dates,
        conversion: FortnightlySalaryBasis = basis,
    ) -> ConditionCandidateSet:
        return fortnightly_salary_candidate(
            PublishedWageCandidates(records=table),
            rule=start,
            calendar=calendar,
            sources=SourceRegistry(records=(source(),)),
            basis=conversion,
        )

    draft = select()
    (item,) = draft.conditions
    assert_that(item.effective_from == wages.trigger_on)
    assert_that(item.effective_to == rule.ends_on)
    assert_that(item.status == "candidate" and item.retrospective == backdated)
    assert_that(item.value == Decimal("80000.45"))
    raised = fortnightly_salary_candidate(
        PublishedWageCandidates(records=(wages, later)),
        rule=increase,
        calendar=dates,
        sources=draft.sources,
        basis=basis,
    )
    check_salary_transition(draft, raised, backdated, zone)
    changed = dates.model_copy(update={"calendar_id": "different"})
    assert_that(draft.sha256() != select(calendar=changed).sha256())
    plain = rule.model_copy(update={"next_rule": None, "ends_on": later.trigger_on})
    assert_that(
        select(plain, calendar=None).conditions[0].effective_to == later.trigger_on,
    )
    with pytest.raises(ValueError, match="calendar"):
        select(plain)
    with pytest.raises(ValueError, match="calendar"):
        select(calendar=None)
    for invalid in (
        {"starts_on": wages.trigger_on - timedelta(days=1)},
        {"starts_on": rule.ends_on},
        {"wage_sha256": later.sha256()},
        {"next_rule": None},
        {"next_rule": increase.model_copy(update={"employer": "Other"})},
        {"ends_on": rule.ends_on + timedelta(days=1)},
    ):
        with pytest.raises(ValueError, match=r"calendar|increase"):
            select(rule.model_copy(update=invalid))
    with pytest.raises(ValueError, match="verified source"):
        select(rule.model_copy(update={"retrospective": None}))
    with pytest.raises(ValueError, match="entitlement"):
        select(
            rule.model_copy(
                update={
                    "retrospective": backdated.model_copy(
                        update={"entitlement_to": date(2025, 12, 31)},
                    ),
                },
            ),
        )
    with pytest.raises(ValueError, match="competing"):
        select(table=(wages, later, later.model_copy(update={"candidate_id": "dup"})))
    with pytest.raises(ValueError, match="competing"):
        select(table=(wages, later.model_copy(update={"date_basis": "calendar"})))
    with pytest.raises(ValueError, match="share"):
        select(conversion=basis.model_copy(update={"annual_share": "ten_weekdays"}))
    with pytest.raises(ValueError, match="same start date"):
        select(table=(wages, wages.model_copy(update={"candidate_id": "copy"})))
    with pytest.raises(ValueError, match="requires a calendar"):
        fortnightly_salary_candidate(
            PublishedWageCandidates(records=(later,)),
            rule=increase,
            sources=SourceRegistry(records=(source(),)),
            basis=basis,
        )
    future = backdated.model_copy(update={"as_known_at": date(2026, 3, 1)})
    with pytest.raises(ValueError, match="same retrospective knowledge date"):
        select(
            rule.model_copy(
                update={
                    "next_rule": increase.model_copy(update={"retrospective": future}),
                },
            ),
        )


def check_salary_transition(
    draft: ConditionCandidateSet,
    raised: ConditionCandidateSet,
    backdated: RetrospectiveAuthority,
    zone: ZoneInfo,
) -> None:
    """Price the printed date and both sides of the first increase exactly."""
    hours = pending("hours", "paid_hours", "1976", "hours/year").model_copy(
        update={
            "effective_from": backdated.entitlement_from,
            "effective_to": raised.conditions[0].effective_to,
            "retrospective": backdated,
        },
    )
    items = (*draft.conditions, *raised.conditions, hours)
    intake = draft.model_copy(update={"conditions": items})
    decisions = CandidateReview(
        candidate_sha256=intake.sha256(),
        release_id="synthetic-fixed",
        knowledge_date=backdated.as_known_at,
        decisions=tuple(
            CandidateDecision(
                condition_id=item.condition_id,
                accepted=True,
                evidence="Synthetic only",
            )
            for item in items
        ),
    )
    release, _ = build_condition_subset(intake, decisions)
    before = cost_condition_snapshot(release, backdated.entitlement_from, Decimal(76))
    assert_that(
        Fraction(before.exact_total_numerator, before.exact_total_denominator)
        == Fraction("80000.45") * 12 / 313,
    )
    activity = Activity(
        activity_id="across-midnight",
        resource_id="synthetic",
        starts_at=datetime(2026, 1, 14, 23, tzinfo=zone),
        ends_at=datetime(2026, 1, 15, 1, tzinfo=zone),
        resources=Decimal(1),
    )
    result = cost_condition_activity(release, activity, zone.key)
    left, right = result.segments
    change = datetime(2026, 1, 15, tzinfo=zone)
    assert_that(left.ends_at == right.starts_at == change)
    assert_that(
        Fraction(result.exact_total_numerator, result.exact_total_denominator)
        == (Fraction("80000.45") + 83000) * 12 / (313 * 76),
    )


def test_salary_requires_review_for_first_pay_period() -> None:
    """A manually resolved period has its own evidence and knowledge date."""
    wage = PublishedWageCandidate(
        candidate_id="salary",
        classification="Synthetic grade",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation="Fictional award minimum",
        trigger_on=date(2026, 1, 1),
        date_basis="first_pay_period",
        last_published_day=date(2026, 1, 20),
        amounts_aud={"year": "76543.21"},
    )
    boundary = ReviewedWageStart(
        candidate_id=wage.candidate_id,
        candidate_sha256=wage.sha256(),
        effective_on=date(2026, 1, 7),
        reviewed_on=date(2026, 2, 1),
        evidence="Fictional payroll decision",
        reviewed=True,
    )
    rule = CalendarSalaryRule(
        rule_id=wage.candidate_id,
        wage_sha256=wage.sha256(),
        jurisdiction="QLD",
        employer="Synthetic employer",
        starts_on=boundary.effective_on,
        ends_on=date(2026, 1, 21),
        citation="Synthetic scope",
        reviewed=True,
        pay_period_review=boundary,
    )

    def select(
        terms: CalendarSalaryRule = rule,
        row: PublishedWageCandidate = wage,
    ) -> ConditionCandidateSet:
        return fortnightly_salary_candidate(
            PublishedWageCandidates(records=(row,)),
            rule=terms,
            sources=SourceRegistry(records=(source(),)),
            basis=FortnightlySalaryBasis(
                full_time_minutes_per_week=2250,
                annual_share=Fraction(12, 313),
                citation="Fictional ordinary rate",
            ),
        )

    draft = select()
    (item,) = draft.conditions
    assert_that(item.status == "candidate")
    assert_that(item.effective_from == boundary.effective_on)
    assert_that(item.pay_period_reviewed_on == boundary.reviewed_on)
    assert_that(boundary.evidence in item.citation)
    changed = boundary.model_copy(update={"evidence": "Other payroll evidence"})
    assert_that(
        select(rule.model_copy(update={"pay_period_review": changed})).sha256()
        != draft.sha256(),
    )
    decision = review(draft)
    decision = decision.model_copy(update={"decisions": decision.decisions[:1]})
    release, _ = build_condition_subset(draft, decision)
    assert_that(release.conditions[0].pay_period_reviewed_on == boundary.reviewed_on)
    with pytest.raises(ValueError, match="pay-period review"):
        build_condition_subset(
            draft,
            decision.model_copy(update={"knowledge_date": date(2026, 1, 31)}),
        )
    with pytest.raises(ValueError, match="pay-period review"):
        ConditionRelease.model_validate(release.model_dump() | {"as_known_at": None})
    authority = RetrospectiveAuthority(
        entitlement_from=date(2026, 1, 1),
        entitlement_to=date(2026, 1, 15),
        known_from=date(2026, 1, 15),
        as_known_at=date(2026, 1, 31),
        citation="Earlier fictional cutoff",
        reviewed=True,
    )
    with pytest.raises(ValueError, match="boundary"):
        select(rule.model_copy(update={"retrospective": authority}))
    with pytest.raises(ValueError, match="pay-period review"):
        select(rule.model_copy(update={"pay_period_review": None}))
    for update in (
        {"effective_on": date(2025, 12, 31)},
        {"effective_on": date(2026, 1, 8)},
        {"candidate_sha256": "b" * 64},
        {"candidate_id": "other"},
        {"reviewed_on": date(2025, 12, 31)},
        {"reviewed": False},
    ):
        with pytest.raises(ValueError, match=r"boundary|retrieval|True"):
            select(
                rule.model_copy(
                    update={"pay_period_review": boundary.model_copy(update=update)},
                ),
            )
    with pytest.raises(ValueError, match="table ends"):
        select(rule.model_copy(update={"ends_on": date(2026, 1, 22)}))
    for wording in ("first_full_pay_period", "calendar"):
        other = wage.model_copy(update={"date_basis": wording})
        with pytest.raises(ValueError, match=r"calendar|pay-period review"):
            select(rule.model_copy(update={"wage_sha256": other.sha256()}), other)


def weekly_row(day: int, amount: str) -> PublishedWageCandidate:
    """One fictional pay point with several published columns."""
    return PublishedWageCandidate(
        candidate_id=f"column-{day}",
        classification="Synthetic grade",
        source_id="synthetic-award-1",
        source_sha256="a" * 64,
        citation=f"Fictional weekly table, column {day}",
        trigger_on=date(2026, 1, day),
        date_basis="calendar",
        amounts_aud={"week": amount},
    )


def weekly_quotes(
    *rows: PublishedWageCandidate,
    reviews: tuple[ReviewedWageStart, ...] = (),
    known: date = date(2026, 2, 1),
) -> tuple[UnitQuote, ...]:
    """Price a period starting inside the first column."""
    return published_wage_quotes(
        PublishedWageCandidates(records=rows),
        "week",
        source_id="synthetic-award-1",
        classification="Synthetic grade",
        sources=SourceRegistry(records=(source(),)),
        component="salary",
        period=(date(2026, 1, 5), date(2026, 1, 26)),
        known_from=known,
        pay_period_reviews=reviews,
    )


def test_weekly_quotes_follow_calendar_columns_without_changing_grade() -> None:
    """A different grade, an expired column and the exclusive end add no quote."""
    first = weekly_row(1, "100.12")
    other = first.model_copy(
        update={"candidate_id": "other", "classification": "Other"},
    )
    middle = weekly_row(4, "125.25")
    last = weekly_row(12, "134.42")
    quotes = weekly_quotes(last, weekly_row(26, "160"), middle, first, other)
    assert_that(
        [(q.starts_on.day, q.ends_on.day, q.amount) for q in quotes]
        == [(5, 12, Decimal("125.25")), (12, 26, Decimal("134.42"))],
    )
    assert_that(all(q.status == "candidate" and q.unit == "week" for q in quotes))
    assert_that([q.citation for q in quotes] == [middle.citation, last.citation])
    with pytest.raises(ValueError, match="retrieval"):
        weekly_quotes(first, known=date(2025, 12, 31))
    with pytest.raises(ValueError, match="cover the start"):
        weekly_quotes(last)
    with pytest.raises(ValueError, match="distinct triggers"):
        weekly_quotes(first, first.model_copy(update={"candidate_id": "conflict"}))
    with pytest.raises(ValueError, match="last published day"):
        weekly_quotes(
            first.model_copy(update={"last_published_day": date(2026, 1, 9)}),
            last,
        )
    with pytest.raises(ValueError, match="held primary"):
        weekly_quotes(first, last.model_copy(update={"source_sha256": "f" * 64}))
    with pytest.raises(ValueError, match="unit was not published"):
        weekly_quotes(first, last.model_copy(update={"amounts_aud": {"year": "7735"}}))


def payroll_start(row: PublishedWageCandidate, day: int) -> ReviewedWageStart:
    """One reviewed date tied to the exact fictional row."""
    return ReviewedWageStart(
        candidate_id=row.candidate_id,
        candidate_sha256=row.sha256(),
        effective_on=date(2026, 1, day),
        reviewed_on=date(2026, 1, 28),
        reviewed=True,
        evidence="Fictional payroll calendar",
    )


@pytest.mark.parametrize("basis", ["first_pay_period", "first_full_pay_period"])
def test_weekly_quotes_follow_reviewed_period_starts(basis: str) -> None:
    """Retain the existing amount until the reviewed payroll boundary."""
    first = weekly_row(1, "101.90").model_copy(update={"date_basis": basis})
    next_row = weekly_row(10, "123.50").model_copy(update={"date_basis": basis})
    initial = payroll_start(first, 2)
    later = payroll_start(next_row, 16)
    with pytest.raises(ValueError, match="boundary"):
        weekly_quotes(
            first,
            next_row,
            reviews=(initial, later),
            known=date(2026, 1, 27),
        )
    a, b = weekly_quotes(next_row, first, reviews=(later, initial))
    assert_that(a.ends_on == b.starts_on == later.effective_on)
    assert_that(a.amount == Decimal("101.90") and b.amount == Decimal("123.50"))
    (only,) = weekly_quotes(
        first,
        next_row,
        reviews=(initial, payroll_start(next_row, 26)),
    )
    assert_that(only.ends_on == date(2026, 1, 26) and only.amount == a.amount)
    for reviews in ((initial,), (later,), (initial, initial, later)):
        with pytest.raises(ValueError, match="one review"):
            weekly_quotes(first, next_row, reviews=reviews)
    with pytest.raises(ValueError, match="one review"):
        weekly_quotes(weekly_row(1, "10"), reviews=(initial,))
    with pytest.raises(ValueError, match="boundary"):
        weekly_quotes(first, next_row, reviews=(initial, payroll_start(next_row, 9)))
    with pytest.raises(ValueError, match="increasing"):
        weekly_quotes(first, next_row, reviews=(payroll_start(first, 16), later))
    changed = next_row.model_copy(update={"amounts_aud": {"week": "456.78"}})
    with pytest.raises(ValueError, match="boundary"):
        weekly_quotes(
            first,
            changed,
            reviews=(
                initial,
                later.model_copy(update={"effective_on": date(2026, 1, 30)}),
            ),
        )


def test_national_minima_distinguish_rosters_and_payment() -> None:
    """Keep conditional hours separate even for the same attendance."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    batch = PublishedWageCandidates.model_validate_json(
        (root / "workforce-national-award-source-rates.json").read_bytes(),
    )
    batch.check_sources(
        SourceRegistry.model_validate_json(
            (root / "workforce-national-award-sources.json").read_bytes(),
        ),
    )
    by_wage = {
        key: rule for rule in batch.engagements for key in rule.wage_candidate_ids
    }
    assert_that(set(by_wage) == {w.candidate_id for w in batch.records})
    assert_that(
        all(r.casual_weekday_loading == Decimal("0.25") for r in batch.engagements),
    )
    for prefix, context, duration, pay in (
        ("ma000006", "casual", 120, 120),
        ("ma000007", "casual_student_attending", 60, None),
        ("ma000007", "casual_primary_job", 60, None),
        ("ma000007", "casual_other", 180, None),
        ("ma000012", "part_time", 180, None),
        ("ma000012", "casual", 180, None),
        ("ma000027-physio", "casual", 180, None),
        ("ma000027-health", "casual_private_practice", 120, None),
        ("ma000027-health", "casual_other", 180, None),
        ("ma000031", "casual_day", 120, 120),
        ("ma000031", "casual_weekday_shift", 480, 120),
        ("ma000031", "casual_weekend_or_holiday_shift", 240, 120),
        ("ma000031", "full_time_weekday_shift", 480, None),
        ("ma000031", "full_time_weekend_or_holiday_shift", 240, None),
        ("ma000031", "part_time_weekday_shift", 480, None),
        ("ma000031", "part_time_weekend_or_holiday_shift", 240, None),
        ("ma000034", "casual", None, 120),
        ("ma000098", "casual_no_agreement", None, 180),
        ("ma000098", "part_time", 240, None),
        ("ma000115", "casual", 180, None),
        ("ma000115", "part_time", 240, None),
    ):
        rule = next(value for key, value in by_wage.items() if key.startswith(prefix))
        case = rule.cases[context]
        assert_that(context.startswith(case.employment_type))
        assert_that(
            case.shortfall_minutes(
                duration=duration,
                paid=pay,
            )
            == (0 if duration is not None else None, 0 if pay is not None else None),
        )
        with pytest.raises(ValueError, match="Supply minutes"):
            case.shortfall_minutes()
        for length, credited in ((30, 15), (120, 180), (480, 480)):
            missing = case.shortfall_minutes(duration=length, paid=credited)
            assert_that(
                missing.duration
                == (None if duration is None else max(0, duration - length)),
            )
            assert_that(
                missing.payment == (None if pay is None else max(0, pay - credited)),
            )
    assert_that(
        by_wage[batch.records[0].candidate_id].loading_basis
        == "included_in_casual_table",
    )


def test_engagement_terms_require_one_source_and_meaningful_minima() -> None:
    """Reject misplaced references and ambiguous or unsupported comparisons."""
    path = (
        Path(__file__).resolve().parents[1]
        / "conductor/reviews/workforce-national-award-source-rates.json"
    )
    batch = PublishedWageCandidates.model_validate_json(path.read_bytes())
    with pytest.raises(ValueError, match="distinct wage"):
        PublishedWageCandidates(
            records=batch.records,
            engagements=batch.engagements * 2,
        )
    rule = batch.engagements[0]
    wrong = rule.model_copy(update={"source_id": batch.engagements[1].source_id})
    with pytest.raises(ValueError, match="own source"):
        PublishedWageCandidates(records=batch.records, engagements=(wrong,))
    case = rule.cases["casual"]
    for invalid in (
        {"duration_hours": None},
        {"duration_basis": None},
        {"duration_hours": None, "duration_basis": None, "payment_hours": None},
        {"payment_hours": 0},
    ):
        with pytest.raises(ValueError, match=r"duration|minimum|greater"):
            type(case).model_validate(case.model_dump() | invalid)
    for duration, paid in ((0, 1), (1, -1), (True, 1), (1, False)):
        with pytest.raises(ValueError, match="minutes"):
            case.shortfall_minutes(duration=duration, paid=paid)
    historical = batch.model_dump_json(exclude={"engagements"})
    assert_that(
        PublishedWageCandidates.model_validate_json(historical).model_dump_json()
        == historical,
    )


def test_health_reception_keeps_its_own_published_row() -> None:
    """The dental transition and cleaner exception do not apply to reception."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    batch = PublishedWageCandidates.model_validate_json(
        (root / "workforce-national-award-source-rates.json").read_bytes(),
    )
    key = "ma000027-receptionist-level3-20260701"
    rows = {row.candidate_id: row for row in batch.records}
    assert_that(key in rows)
    row = rows[key]
    assert_that(row.amounts_aud == {"week": "1106.20", "hour": "29.11"})
    assert_that(row.last_published_day is None)
    assert_that("A.1.3" in row.citation)
    (terms,) = (term for term in batch.engagements if key in term.wage_candidate_ids)
    assert_that(set(terms.cases) == {"casual"})
    minimum_hours = 3
    assert_that(terms.cases["casual"].duration_hours == minimum_hours)
    assert_that(any(key in term.wage_candidate_ids for term in batch.on_call))


def test_printed_ordinary_rates_select_one_dated_total() -> None:
    """Weekend and holiday rates never stack with shift or casual loadings."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    batch = PublishedWageCandidates.model_validate_json(
        (root / "workforce-national-award-source-rates.json").read_bytes(),
    )
    sources = SourceRegistry.model_validate_json(
        (root / "workforce-national-award-sources.json").read_bytes(),
    )
    known = date(2026, 12, 1)
    wage = next(
        w for w in batch.records if w.candidate_id.startswith("ma000027-receptionist")
    )
    review = ReviewedWageStart(
        candidate_id=wage.candidate_id,
        candidate_sha256=wage.sha256(),
        effective_on=date(2026, 7, 6),
        reviewed_on=known,
        reviewed=True,
        evidence="Fictional fortnight beginning 6 July",
    )
    cases = (
        ("full_time", "weekday", False, "29.11"),
        ("part_time", "weekday", True, "33.48"),
        ("full_time", "weekend", True, "43.67"),
        ("part_time", "public_holiday", True, "72.78"),
        ("casual", "weekday", False, "36.39"),
        ("casual", "weekday", True, "40.75"),
        ("casual", "weekend", True, "50.94"),
        ("casual", "public_holiday", True, "80.05"),
    )
    identities: set[str] = set()
    for employment, day, shift, expected in cases:
        selection = OrdinaryHourSelection.model_validate(
            {"employment_type": employment, "day": day, "shiftwork": shift},
        )
        (quote,) = published_wage_quotes(
            batch,
            "hour",
            source_id=wage.source_id,
            classification=wage.classification,
            sources=sources,
            component="ordinary",
            period=(known, date(2026, 12, 31)),
            known_from=known,
            pay_period_reviews=(review,),
            ordinary_hour=selection,
        )
        assert_that(quote.amount == Decimal(expected) and quote.unit == "hour")
        assert_that(
            quote.status == "candidate" and quote.source_sha256 == wage.source_sha256,
        )
        section = "C.1.7" if employment == "casual" else "C.1.1"
        assert_that(section in quote.citation and wage.citation in quote.citation)
        assert_that(quote.quote_id.endswith(f":{employment}:{selection.column}"))
        identities.add(quote.quote_id)
    assert_that(len(identities) == len(cases))


def test_hourly_columns_require_matching_base_and_valid_period() -> None:
    """Keep raw wage quotes stable and reject missing or expired alternatives."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    batch = PublishedWageCandidates.model_validate_json(
        (root / "workforce-national-award-source-rates.json").read_bytes(),
    )
    dental = next(
        w for w in batch.records if w.candidate_id.startswith("ma000027-dental")
    )
    last = date(2026, 12, 31)
    first = date(2027, 1, 1)
    case = OrdinaryHourSelection(
        employment_type="casual",
        day="public_holiday",
        shiftwork=False,
    )

    def select(
        row: PublishedWageCandidate,
        unit: Literal["week", "hour"] = "hour",
        end: date = first,
    ) -> UnitQuote:
        return published_wage_quote(
            row,
            unit,
            component="ordinary",
            period=(last, end),
            known_from=last,
            ordinary_hour=case,
        )

    assert_that("C.1.8" in select(dental).citation)
    with pytest.raises(ValueError, match="last published day"):
        select(dental, end=date(2027, 1, 2))
    with pytest.raises(ValueError, match="hourly quote"):
        select(dental, "week")
    raw = dental.model_dump(exclude={"ordinary_rates"})
    prior = PublishedWageCandidate.model_validate(raw)
    assert_that(prior.model_dump() == raw and prior.sha256() != dental.sha256())
    with pytest.raises(ValueError, match="published table"):
        select(prior)
    with pytest.raises(ValueError, match="weekday rate"):
        select(dental.model_copy(update={"amounts_aud": {"hour": "29.12"}}))
    with pytest.raises(ValueError, match="does not match"):
        published_wage_quote(
            dental,
            "hour",
            component="ordinary",
            period=(last, first),
            known_from=last,
            ordinary_hour=case,
            pay_period_review=ReviewedWageStart(
                candidate_id=dental.candidate_id,
                candidate_sha256=prior.sha256(),
                effective_on=last,
                reviewed_on=last,
                reviewed=True,
                evidence="Fictional earlier row",
            ),
        )


def test_health_schedule_columns_follow_each_published_classification() -> None:
    """Check the printed cents independently, including half-cent ties."""
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    batch = PublishedWageCandidates.model_validate_json(
        (root / "workforce-national-award-source-rates.json").read_bytes(),
    )
    tables = {
        "physiotherapist": ("C.2.1", "C.2.3"),
        "dental": ("C.1.2", "C.1.8"),
        "pathology": ("C.1.3", "C.1.9"),
        "health": ("C.1.1", "C.1.7"),
        "receptionist": ("C.1.1", "C.1.7"),
    }
    for wage in batch.records:
        if not wage.candidate_id.startswith("ma000027-"):
            assert_that(wage.ordinary_rates is None)
            continue
        if wage.ordinary_rates is None:
            pytest.fail(wage.candidate_id)
        base = Decimal(wage.amounts_aud["hour"])
        regular, casual = tables.pop(wage.candidate_id.split("-")[1])
        for row, section, percentages in (
            (
                wage.ordinary_rates.full_time_and_part_time,
                regular,
                (100, 150, 250, 115),
            ),
            (wage.ordinary_rates.casual, casual, (125, 175, 275, 140)),
        ):
            assert_that(section in row.citation)
            values = (row.weekday, row.weekend, row.public_holiday, row.weekday_shift)
            expected = tuple(
                str(
                    (base * factor / 100).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP,
                    ),
                )
                for factor in percentages
            )
            assert_that(values == expected)
    assert_that(not tables)


def _national_wages() -> tuple[PublishedWageCandidates, SourceRegistry]:
    root = Path(__file__).resolve().parents[1] / "conductor/reviews"
    return (
        PublishedWageCandidates.model_validate_json(
            (root / "workforce-national-award-source-rates.json").read_bytes(),
        ),
        SourceRegistry.model_validate_json(
            (root / "workforce-national-award-sources.json").read_bytes(),
        ),
    )


def _experience(point: str, basis: str = "part_time") -> CreditedHoursHistory:
    start = date(2026, 1, 1)
    return CreditedHoursHistory(
        pay_point=point,
        employment_basis=basis,
        evidence_id="Synthetic experience",
        evidence_sha256="b" * 64,
        known_on=date(2026, 12, 1),
        reviewed=True,
        complete=True,
        credits=tuple(
            DailyServiceCredit(day=start + timedelta(days=d), hours=Decimal(8))
            for d in reversed(range(228))
        ),
    )


def test_credited_progression_uses_the_selected_wage_threshold() -> None:
    """The same hours reach different printed thresholds on different days."""
    batch, sources = _national_wages()
    known = date(2026, 12, 18)
    for prefix, days in (("ma000031", 227), ("ma000034", 223)):
        term = next(p for p in batch.progression if p.source_id.startswith(prefix))
        (point,) = term.wage_candidate_ids
        for basis in ("casual", "part_time"):
            history = _experience(point, basis)
            result = check_credited_progression(
                batch,
                sources,
                history,
                wage_candidate_id=point,
                as_known_on=known,
            )
            assert_that(result.reached_on == date(2026, 1, 1) + timedelta(days=days))
            assert_that(result.term == term and result.wage.candidate_id == point)
            assert_that(result.history == history and result.as_known_on == known)
            short = history.model_copy(update={"credits": history.credits[-days:]})
            assert_that(
                check_credited_progression(
                    batch,
                    sources,
                    short,
                    wage_candidate_id=point,
                    as_known_on=known,
                ).reached_on
                is None,
            )


def test_credited_progression_requires_the_right_point_and_a_published_term() -> None:
    """Never transfer hours across wage rows or infer hours from a different rule."""
    batch, sources = _national_wages()
    known = date(2026, 12, 18)
    ids = {p.source_id[:8]: p.wage_candidate_ids[0] for p in batch.progression}
    point = ids["ma000031"]
    history = _experience(point)
    with pytest.raises(ValueError, match="pay point"):
        check_credited_progression(
            batch,
            sources,
            history,
            wage_candidate_id=ids["ma000034"],
            as_known_on=known,
        )
    with pytest.raises(ValueError, match="held primary"):
        check_credited_progression(
            batch,
            SourceRegistry(records=(source(),)),
            history,
            wage_candidate_id=point,
            as_known_on=known,
        )
    for other in (ids["ma000027"], ids["ma000115"], "absent"):
        with pytest.raises(ValueError, match="hours threshold"):
            check_credited_progression(
                batch,
                sources,
                _experience(other),
                wage_candidate_id=other,
                as_known_on=known,
            )
    with pytest.raises(ValueError, match="retrieval"):
        check_credited_progression(
            batch,
            sources,
            history,
            wage_candidate_id=point,
            as_known_on=date(2026, 1, 1),
        )


def test_credited_progression_checks_all_credits_before_returning_the_crossing() -> (
    None
):
    """Check the full history, including credits after the threshold."""
    batch, sources = _national_wages()
    point = next(
        p.wage_candidate_ids[0]
        for p in batch.progression
        if p.source_id.startswith("ma000034")
    )
    history = _experience(point)
    for changes, match in (
        ({"employment_basis": "full_time"}, "basis"),
        ({"complete": False}, "complete"),
        ({"reviewed": False}, "reviewed"),
        ({"credits": (*history.credits, history.credits[0])}, "one total"),
        (
            {
                "credits": (
                    *history.credits,
                    DailyServiceCredit(day=date(2026, 12, 2), hours=Decimal(2)),
                ),
            },
            "horizon",
        ),
        ({"known_on": date(2026, 12, 19)}, "horizon"),
    ):
        with pytest.raises(ValueError, match=match):
            check_credited_progression(
                batch,
                sources,
                history.model_copy(update=changes),
                wage_candidate_id=point,
                as_known_on=date(2026, 12, 18),
            )


def test_credited_threshold_must_be_finite_and_positive() -> None:
    """Reject invalid thresholds before looking at a daily credit."""
    history = _experience("Synthetic")
    with pytest.raises(ValueError, match="positive finite"):
        history.threshold_day(threshold_hours=True, as_known_on=history.known_on)
    for amount in ("0", "-1", "NaN", "Infinity"):
        with pytest.raises(ValueError, match="positive finite"):
            history.threshold_day(Decimal(amount), as_known_on=history.known_on)


def _illustrated_grid(**changes: object) -> PublishedAllowanceCandidates:
    """Illustrate just the middle column with a separate synthetic policy."""
    example = {
        "trigger_on": "2026-02-01",
        "payment_basis": "fortnightly",
        "allowance_id": "training",
        "ordinary_hours": "30.4",
        "full_time_hours": "76",
        "part_time_annual_aud": "712.40",
        "source_id": "policy",
        "source_sha256": "b" * 64,
        "citation": "Synthetic worked example, p. 3",
        **changes,
    }
    return PublishedAllowanceCandidates.model_validate_json(
        json.dumps(
            {
                "source_id": "synthetic-award-1",
                "source_sha256": "a" * 64,
                "schedules": [
                    {
                        "schedule_id": "development",
                        "columns": [
                            {
                                "trigger_on": f"2026-0{month}-01",
                                "date_basis": "calendar",
                            }
                            for month in (1, 2, 3)
                        ],
                        "rates": [
                            {
                                "allowance_id": "training",
                                "label": "Training",
                                "scope": "Synthetic grade",
                                "citation": "Synthetic table 1",
                                "amounts_aud": ["1738", "1781", "1826"],
                                "unit": "unresolved",
                                "payment_basis": "review_required",
                                "annual_example": example,
                            },
                        ],
                    },
                ],
            },
        ),
    )


def test_annual_example_applies_only_to_its_column() -> None:
    """Use the exact annual basis without extending it to adjacent amounts."""
    grid = _illustrated_grid()
    sources = SourceRegistry(
        records=(source(), source(source_id="policy", sha256="b" * 64)),
    )
    jan, feb, mar, apr = (date(2026, m, 1) for m in (1, 2, 3, 4))

    def select(start: date, end: date) -> ConditionCandidateSet:
        return calendar_allowance_candidate(
            grid,
            "training",
            period=(start, end),
            scope=("QLD", "Synthetic employer", "Synthetic grade"),
            sources=sources,
        )

    intake = select(feb, mar)
    (item,) = intake.conditions
    assert_that(item.value == Decimal(1781) and item.unit == "AUD/year")
    assert_that(item.annual_example == grid.schedules[0].rates[0].annual_example)
    assert_that("Synthetic worked example" in item.citation)
    for a, b in ((jan, feb), (mar, apr), (feb, apr)):
        with pytest.raises(ValueError, match="column"):
            select(a, b)
    with pytest.raises(ValueError, match="column"):
        published_allowance_quote(
            grid,
            "training",
            period=(feb, mar),
            known_from=mar,
            sources=sources,
        )
    with pytest.raises(ValueError, match="held primary"):
        grid.check_sources(SourceRegistry(records=(source(),)))


def test_annual_example_requires_matching_amount_and_date() -> None:
    """A mistyped amount or unrelated date must fail during intake."""
    with pytest.raises(ValueError, match="annual example"):
        _illustrated_grid(part_time_annual_aud="712.41")
    with pytest.raises(ValueError, match="annual example"):
        _illustrated_grid(trigger_on="2026-04-01")


def test_annual_example_binds_row_and_payment_frequency() -> None:
    """Keep a different row or payment basis from inheriting a worked example."""
    with pytest.raises(ValueError, match="annual example"):
        _illustrated_grid(allowance_id="travel")
    with pytest.raises(ValueError, match="payment_basis"):
        _illustrated_grid(payment_basis="lump_sum")


def test_annual_example_retains_the_policy_after_approval() -> None:
    """Require both held editions at intake and check the policy knowledge date."""
    policy = source(
        source_id="policy",
        sha256="b" * 64,
        retrieved_at=datetime(2026, 4, 1, tzinfo=UTC),
    )
    registry = SourceRegistry(records=(source(), policy))
    intake = calendar_allowance_candidate(
        _illustrated_grid(),
        "training",
        period=(date(2026, 2, 1), date(2026, 2, 15)),
        scope=("QLD", "Synthetic employer", "Synthetic grade"),
        sources=registry,
    )
    review = CandidateReview(
        candidate_sha256=intake.sha256(),
        release_id="illustrated",
        knowledge_date=date(2026, 4, 1),
        decisions=(
            CandidateDecision(
                condition_id="training",
                accepted=True,
                evidence="Fictional scope",
            ),
        ),
    )
    with pytest.raises(ValueError, match="retrieval"):
        build_condition_subset(
            intake,
            review.model_copy(update={"knowledge_date": date(2026, 3, 31)}),
        )
    release, _ = build_condition_subset(intake, review)
    assert_that(
        release.conditions[0].annual_example == intake.conditions[0].annual_example,
    )
    changed = SourceRegistry(
        records=(source(), policy.model_copy(update={"sha256": "c" * 64})),
    )
    with pytest.raises(ValueError, match="Allowance example source hash"):
        ConditionRelease.model_validate(release.model_dump() | {"sources": changed})
    with pytest.raises(ValueError, match="declared held source"):
        ConditionCandidateSet.model_validate(intake.model_dump() | {"sources": changed})
