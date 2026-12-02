# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Select dated Australian general super guarantee terms for reviewed payments."""

from datetime import date, datetime, time
from typing import Literal, Self
from zoneinfo import ZoneInfo
lazy from decimal import Decimal

from pydantic import Field, model_validator

from microcosting_healthworkforce.costing import FrozenModel
from microcosting_healthworkforce.period_contributions import (
    ContributionAlternative,
    ContributionCap,
    ContributionFactor,
    ContributionPeriod,
    ContributionRule,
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
        paid_on = period.starts_at.astimezone(zone).date()
        rate = next(
            (
                item
                for item in self.rates
                if item.financial_year_start <= paid_on < item.financial_year_end
            ),
            None,
        )
        if rate is None or rate.earnings_basis != earnings_basis:
            msg = "The payment period requires its published dated earnings basis"
            raise ValueError(msg)
        cap_start = rate.financial_year_start
        cap_end = rate.financial_year_end
        if rate.cap_window == "calendar_quarter":
            month = ((paid_on.month - 1) // 3) * 3 + 1
            year_offset, next_month = divmod(month + 2, 12)
            cap_start = date(paid_on.year, month, 1)
            cap_end = date(paid_on.year + year_offset, next_month + 1, 1)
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
