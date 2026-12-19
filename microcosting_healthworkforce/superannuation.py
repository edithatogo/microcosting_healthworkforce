# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Select dated Australian general super guarantee terms for reviewed payments."""

from bisect import bisect_left
from datetime import UTC, date, datetime, time
from decimal import Decimal
from typing import Literal, Self
from zoneinfo import ZoneInfo
lazy from collections.abc import Mapping

from pydantic import Field, model_validator

from microcosting_healthworkforce.costing import CostRelease, FrozenModel
from microcosting_healthworkforce.period_contributions import (
    ContributionAlternative,
    ContributionCap,
    ContributionFactor,
    ContributionPayment,
    ContributionPeriod,
    ContributionRule,
    PaidContributionCost,
    contribution_rates,
    cost_contribution_payments,
    ordered_payments,
)
lazy from microcosting_healthworkforce.source_registry import SourceRecord

type EarningsBasis = Literal["ordinary_time_earnings", "qualifying_earnings"]


class GeneralSuperannuationRate(FrozenModel):
    """The published general rate and maximum earnings for one financial year."""

    financial_year_start: date
    earnings_basis: EarningsBasis
    cap_window: Literal["calendar_quarter", "financial_year"]
    fraction: Decimal = Field(ge=0, allow_inf_nan=False)
    maximum_base_aud: Decimal = Field(gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def check_year_start(self) -> Self:
        """Require July boundaries for the published income year."""
        start = self.financial_year_start
        if (start.month, start.day) != (7, 1) or start.year == date.max.year:
            msg = "General superannuation rates require a bounded July financial year"
            raise ValueError(msg)
        return self

    @property
    def financial_year_end(self) -> date:
        """Return the next July boundary, exclusive."""
        return self.financial_year_start.replace(
            year=self.financial_year_start.year + 1,
        )


class GeneralSuperannuationSchedule(FrozenModel):
    """Pin published rates and qualifying-earnings guidance without worker scope."""

    rates_source: SourceRecord
    qualifying_earnings_source: SourceRecord
    rates: tuple[GeneralSuperannuationRate, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def check_sources_and_years(self) -> Self:
        """Keep both primary editions and one rates record per income year."""
        sources = (self.rates_source, self.qualifying_earnings_source)
        if (
            any(
                item.holding != "held" or item.authority != "primary"
                for item in sources
            )
            or self.rates_source.source_id == self.qualifying_earnings_source.source_id
        ):
            msg = "General superannuation requires distinct held primary sources"
            raise ValueError(msg)
        if len({item.financial_year_start for item in self.rates}) != len(self.rates):
            msg = "General superannuation requires one rate per financial year"
            raise ValueError(msg)
        return self

    def cap_window(self, paid_on: date) -> tuple[GeneralSuperannuationRate, date, date]:
        """Return the dated terms and half-open local cap interval for a payday."""
        rate = next(
            (
                item
                for item in self.rates
                if item.financial_year_start <= paid_on < item.financial_year_end
            ),
            None,
        )
        if rate is None:
            msg = "The payment period requires its published dated earnings basis"
            raise ValueError(msg)
        cap_start = rate.financial_year_start
        cap_end = rate.financial_year_end
        if rate.cap_window == "calendar_quarter":
            month = ((paid_on.month - 1) // 3) * 3 + 1
            year_offset, next_month = divmod(month + 2, 12)
            cap_start = date(paid_on.year, month, 1)
            cap_end = date(paid_on.year + year_offset, next_month + 1, 1)
        return rate, cap_start, cap_end

    def cost_payments(
        self,
        release: CostRelease,
        period: ContributionPeriod,
        payments: tuple[ContributionPayment, ...],
        *,
        components_by_basis: Mapping[EarningsBasis, tuple[str, ...]],
        prior_eligible_earnings: Decimal,
    ) -> tuple[PaidContributionCost, ...]:
        """Price a complete payment history, resetting only at local cap boundaries.

        Supply reviewed component names for every earnings basis encountered.
        The opening balance belongs to the first window only. Empty windows
        retain their evidence and still require scope and basis coverage.
        """
        schedule = type(self).model_validate(self.model_dump())
        period = ContributionPeriod.model_validate(period.model_dump())
        release = CostRelease.model_validate(release.model_dump())
        zones = {r.local_timezone for r in contribution_rates(release, period)}
        if len(zones) != 1:
            msg = "Supply a single local timezone for the payment history"
            raise ValueError(msg)
        zone = ZoneInfo(zones.pop())
        ordered = ordered_payments(period, payments)
        start = period.starts_at.astimezone(UTC)
        end = period.ends_at.astimezone(UTC)
        first = 0
        results: list[PaidContributionCost] = []
        while start < end:
            rate, _, limit = schedule.cap_window(start.astimezone(zone).date())
            stop = min(end, datetime.combine(limit, time(), zone).astimezone(UTC))
            basis = rate.earnings_basis
            if basis not in components_by_basis:
                msg = f"Supply reviewed components for {basis}"
                raise ValueError(msg)
            window = period.model_copy(update={"starts_at": start, "ends_at": stop})
            rule = schedule.contribution_rule(
                window,
                earnings_basis=basis,
                bases=components_by_basis[basis],
                prior_eligible_earnings=prior_eligible_earnings
                if not results
                else Decimal(0),
                local_timezone=zone.key,
            )
            last = bisect_left(
                ordered,
                stop,
                lo=first,
                key=lambda p: p.paid_at.astimezone(UTC),
            )
            results.append(
                cost_contribution_payments(release, window, rule, ordered[first:last]),
            )
            start, first = stop, last
        return tuple(results)

    def contribution_rule(
        self,
        period: ContributionPeriod,
        *,
        earnings_basis: EarningsBasis,
        bases: tuple[str, ...],
        prior_eligible_earnings: Decimal,
        local_timezone: str,
    ) -> ContributionRule:
        """Build the ordinary general-rate rule for one reviewed payment period.

        Supply the applicable earnings classification, components and cap history.
        The contribution calculator separately checks source applicability to the
        employer and worker scope. Payments in another cap window need their own
        period and history.
        """
        period = ContributionPeriod.model_validate(period.model_dump())
        zone = ZoneInfo(local_timezone)
        rate, cap_start, cap_end = self.cap_window(
            period.starts_at.astimezone(zone).date(),
        )
        if rate.earnings_basis != earnings_basis:
            msg = "The payment period requires its published dated earnings basis"
            raise ValueError(msg)
        starts_at = datetime.combine(cap_start, time(), zone)
        ends_at = datetime.combine(cap_end, time(), zone)
        if period.ends_at > ends_at:
            msg = "A general superannuation period must fit within one cap window"
            raise ValueError(msg)
        source = self.rates_source
        digest = source.sha256
        if digest is None:
            msg = "General superannuation needs a held rates source digest"
            raise ValueError(msg)
        citation = "ATO general super guarantee rates and maximum contribution base"
        cap = ContributionCap(
            limit=rate.maximum_base_aud,
            prior_eligible_earnings=prior_eligible_earnings,
            starts_at=starts_at,
            ends_at=ends_at,
            history_through=period.starts_at,
            source_id=source.source_id,
            source_sha256=digest,
            citation=citation,
            reviewed=True,
        )
        factor = ContributionFactor(
            factor_id="general-super-guarantee-rate",
            fraction=rate.fraction,
            starts_at=starts_at,
            ends_at=ends_at,
            source_id=source.source_id,
            source_sha256=digest,
            citation=citation,
            reviewed=True,
        )
        return ContributionRule(
            rule_id="australian-general-super-guarantee",
            component="superannuation",
            alternatives=(
                ContributionAlternative(
                    alternative_id=earnings_basis,
                    bases=bases,
                    factors=(factor,),
                    cap=cap,
                ),
            ),
            source_id=source.source_id,
            source_sha256=digest,
            citation=citation,
            effective_from=cap_start,
            effective_to=cap_end,
            reviewed=True,
            local_timezone=local_timezone,
            currency="AUD",
            requires_payment_dates=True,
        )
