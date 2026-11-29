# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare the installed exact ledger with the dated workforce entry point."""

from datetime import date, timedelta
from fractions import Fraction

import pytest

from microcosting_healthworkforce.costing import cost_dated_quantities
from microcosting_healthworkforce.dapane_adapter import (
    DapaneDatedPolicy,
    evaluate_dated_dapane,
)
from tests.checks import assert_that
from tests.test_costing import release
from tests.test_dated_quantities import quantity

POLICY = DapaneDatedPolicy("synthetic-dated-wages", date(2026, 8, 1), 2026)


def test_dated_costs_use_exact_native_lines_across_an_intraday_boundary() -> None:
    """One declared hour over three elapsed hours splits into thirds."""
    pytest.importorskip(
        "dapane",
        reason="Native Dapane is an optional installed consumer",
    )
    rates = release()
    exposure = quantity()
    exposure = exposure.model_copy(
        update={"ends_at": exposure.ends_at + timedelta(hours=1)},
    )
    native, report = evaluate_dated_dapane(rates, (exposure,), POLICY)
    legacy = cost_dated_quantities(rates, (exposure,))
    assert_that(native == legacy)
    total = native.ledger
    assert_that(
        Fraction(total.exact_total_numerator, total.exact_total_denominator)
        == Fraction(190, 3),
    )
    assert_that(
        [(row.exact_hours_numerator, row.exact_hours_denominator) for row in total.rows]
        == [(1, 3), (2, 3)],
    )
    totals = report["totals"]
    assert_that(isinstance(totals, dict))
    if isinstance(totals, dict):
        assert_that(totals["rounded"] == "63.33")


def test_dated_costs_preserve_uncovered_rate_error() -> None:
    """The provider rejects an uncovered segment before calling the kernel."""
    rates = release()
    gap = rates.model_copy(update={"rates": (rates.rates[0],)})
    with pytest.raises(ValueError, match="No rate coverage"):
        evaluate_dated_dapane(gap, (quantity(),), POLICY)
