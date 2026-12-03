# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Calculate explicitly conditional wage increases and capped CPI uplifts."""

import argparse
import sys
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
from pathlib import Path
from typing import Literal, Self
lazy from datetime import date
lazy from decimal import Decimal

from pydantic import Field, TypeAdapter, model_validator

from microcosting_healthworkforce.unit_quotes import QuoteModel


class CpiAdjustment(QuoteModel):
    """A supplied annual index change and the uplift cap, both as fractions."""

    annual_change_fraction: Decimal = Field(ge=-1, allow_inf_nan=False)
    cap_fraction: Decimal = Field(ge=0, allow_inf_nan=False)


class WageIncrease(QuoteModel):
    """One increase; null CPI explicitly means no uplift applies to this step."""

    effective_on: date
    increase_fraction: Decimal = Field(ge=0, allow_inf_nan=False)
    cpi: CpiAdjustment | None


class WageIncreaseScenario(QuoteModel):
    """A caller-supplied baseline and ordered, conditional increase steps."""

    amount: Decimal = Field(ge=0, allow_inf_nan=False)
    unit: str
    steps: tuple[WageIncrease, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def ordered_steps(self) -> Self:
        """Require distinct increase dates in their calculation order."""
        if any(a.effective_on >= b.effective_on for a, b in pairwise(self.steps)):
            msg = "Wage increase dates must be strictly increasing"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class WageIncreaseRow:
    """One exact amount before and after the declared conditional increase."""

    step: WageIncrease
    starting_amount: Fraction
    uplift_fraction: Fraction
    amount: Fraction


@dataclass(frozen=True)
class WageIncreaseResult:
    """Scenario output; it is not an accepted quote or payroll entitlement."""

    status: Literal["conditional_scenario"]
    method_id: Literal["capped_index_uplift_v1"]
    unit: str
    steps: tuple[WageIncreaseRow, ...]


def calculate_wage_increases(request: WageIncreaseScenario) -> WageIncreaseResult:
    """Apply capped top-ups to the original increase, then compound each step.

    The caller chooses and substantiates the index series, wage basis, dates and
    whether an uplift has crystallised. No rounding, award comparison, source
    acceptance, employee eligibility or retrospective payment is inferred.
    """
    request = WageIncreaseScenario.model_validate(request.model_dump())
    amount = Fraction(request.amount)
    rows: list[WageIncreaseRow] = []
    for step in request.steps:
        increase = Fraction(step.increase_fraction)
        uplift = Fraction(0)
        if step.cpi is not None:
            uplift = min(
                max(Fraction(step.cpi.annual_change_fraction) - increase, Fraction(0)),
                Fraction(step.cpi.cap_fraction),
            )
        result = amount * (1 + increase + uplift)
        rows.append(WageIncreaseRow(step, amount, uplift, result))
        amount = result
    return WageIncreaseResult(
        "conditional_scenario",
        "capped_index_uplift_v1",
        request.unit,
        tuple(rows),
    )


@dataclass(frozen=True)
class WageIncreaseReceipt:
    """Bind a conditional result to the exact supplied scenario bytes."""

    schema_version: Literal[1]
    request_sha256: str
    result: WageIncreaseResult


def main(argv: list[str] | None = None) -> None:
    """Print an exact scenario receipt without modifying supplied files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path)
    args = parser.parse_args(argv)
    content = args.scenario.read_bytes()
    request = WageIncreaseScenario.model_validate_json(content)
    receipt = WageIncreaseReceipt(
        1,
        sha256(content).hexdigest(),
        calculate_wage_increases(request),
    )
    sys.stdout.write(
        TypeAdapter(WageIncreaseReceipt).dump_json(receipt).decode() + "\n",
    )


if __name__ == "__main__":
    main()
