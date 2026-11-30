# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price annual availability instalments and hourly availability with work."""

from dataclasses import dataclass
from typing import Annotated, Self
lazy from fractions import Fraction

from pydantic import Field, model_validator

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    exact_hourly_components,
)
from microcosting_healthworkforce.numeric import (
    RoundingTies,
    nearest_nonnegative_units,
)
from microcosting_healthworkforce.unit_quotes import (
    NonnegativeQuantity,
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)


class AvailabilityInstalment(QuoteModel):
    """Explicit roster divisor and reviewed factors for one participant."""

    participant_count: int = Field(gt=0)
    annual_fraction: Annotated[Fraction, Field(gt=0, le=1)]
    payable_fraction: Annotated[Fraction, Field(ge=0, le=1)]


def price_availability_instalment(
    release: UnitQuoteRelease,
    event: QuoteQuantity,
    instalment: AvailabilityInstalment,
) -> UnitQuoteResult:
    """Apply reviewed conversion and eligibility factors to one location quote.

    The event identifies the participant, valuation date and review evidence.
    The payable fraction already reflects reviewed leave and recall treatment.
    """
    event = QuoteQuantity.model_validate(dict(event))
    instalment = AvailabilityInstalment.model_validate(dict(instalment))
    if event.unit != "annum" or event.quantity != 1 or not event.basis.strip():
        msg = "Availability instalment requires one annual quote and review evidence"
        raise ValueError(msg)
    quantity = (
        instalment.annual_fraction
        * instalment.payable_fraction
        / instalment.participant_count
    )
    return price_units(release, (event.model_copy(update={"quantity": quantity}),))


class AvailabilityWork(QuoteModel):
    """Review the actual paid-work groups and ordinary components at a date."""

    groups: tuple[NonnegativeQuantity, ...]
    ordinary_components: tuple[str, ...] = Field(min_length=1)
    rounding_ties: RoundingTies
    basis: str

    @model_validator(mode="after")
    def valid_groups_and_components(self) -> Self:
        """Require positive work groups and explicit ordinary components."""
        if any(hours <= 0 for hours in self.groups):
            msg = "Work groups must have positive hours"
            raise ValueError(msg)
        components = set(self.ordinary_components)
        if len(components) != len(self.ordinary_components) or any(
            not component.strip() for component in components
        ):
            msg = "Ordinary components must be unique and nonblank"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class HourlyAvailabilityResult:
    """Retain the allowance, actual work and paid hours at exact prices."""

    allowance: UnitQuoteResult
    work: AvailabilityWork
    payable_hours: tuple[int, ...]
    ordinary_release_id: str
    ordinary_release_sha256: str
    ordinary_hourly: Fraction

    @property
    def ordinary_cost(self) -> Fraction:
        """Return the ordinary work payment after rounding and minimums."""
        return sum(self.payable_hours) * self.ordinary_hourly

    @property
    def total(self) -> Fraction:
        """Return the allowance plus the selected ordinary work payment."""
        return self.allowance.total + self.ordinary_cost


def price_hourly_availability(
    release: UnitQuoteRelease,
    ordinary_release: ConditionRelease,
    event: QuoteQuantity,
    work: AvailabilityWork,
) -> HourlyAvailabilityResult:
    """Pay the full availability allowance and round each reviewed work group.

    Use one valuation date. The caller reviews group boundaries, the applicable
    allowance and ordinary pay components, and any allocation across dates.
    Rounding changes payable hours while preserving the actual work quantities.
    """
    work = AvailabilityWork.model_validate(dict(work))
    allowance = price_units(release, (event,))
    if event.unit != "hour" or allowance.currency != "AUD":
        msg = "Hourly availability requires an AUD hourly quote"
        raise ValueError(msg)
    if (release.jurisdiction, release.employer, release.classification) != (
        ordinary_release.jurisdiction,
        ordinary_release.employer,
        ordinary_release.classification,
    ):
        msg = "Availability quote and ordinary release must share an appointment scope"
        raise ValueError(msg)
    if (
        ordinary_release.as_known_at is not None
        and ordinary_release.as_known_at > allowance.as_known_on
    ):
        msg = "Ordinary release uses evidence after the allowance knowledge date"
        raise ValueError(msg)
    ordinary_release.require_publications_by(allowance.as_known_on)
    ordinary_release.require_retrievals_by(allowance.as_known_on)
    if sum((Fraction(hours) for hours in work.groups), Fraction(0)) > Fraction(
        event.quantity,
    ):
        msg = "Actual worked hours exceed the available hours"
        raise ValueError(msg)
    rates = exact_hourly_components(ordinary_release, event.valued_on)
    if not set(work.ordinary_components).issubset(rates):
        msg = "Availability work references an unknown ordinary component"
        raise ValueError(msg)
    payable = tuple(
        max(1, nearest_nonnegative_units(Fraction(hours), work.rounding_ties))
        for hours in work.groups
    )
    return HourlyAvailabilityResult(
        allowance=allowance,
        work=work,
        payable_hours=payable,
        ordinary_release_id=ordinary_release.release_id,
        ordinary_release_sha256=release_sha256(ordinary_release),
        ordinary_hourly=sum(
            (rates[name] for name in work.ordinary_components),
            Fraction(0),
        ),
    )
