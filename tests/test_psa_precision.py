# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Independent finite-sample checks of conditional PSA tail precision."""

import math

import polars as pl
import pytest

from microcosting_healthworkforce.psa_analysis import run_psa_analysis
from microcosting_healthworkforce.psa_precision import assess_quantile_precision
from tests.checks import assert_that
from tests.test_psa_analysis import mock_calculation_pipeline

HALF_WIDTH = 1.5
TWO = 2
HUGE = 1e308


def test_existing_psa_output_can_be_assessed_without_resampling() -> None:
    """The diagnostic accepts the existing API's simulation result column."""
    scenario = {
        "parameter_to_vary": "param1",
        "distribution": {"type": "uniform", "min": 90, "max": 110},
    }
    simulation = run_psa_analysis(
        base_case_df=pl.DataFrame({"param1": [100]}),
        formulas_data={"outputs": [{"parameter_mapping": {"param1": "param1"}}]},
        calculation_pipeline=mock_calculation_pipeline,
        scenarios=[scenario],
        iterations=100,
    )
    result = assess_quantile_precision(
        simulation["mean_cost"],
        probability=0.5,
        assume_iid_continuous=True,
    )
    assert_that(result.sample_size == simulation.height)
    assert_that(result.lower is not None and result.upper is not None)
    assert_that(result.meets_target is None)


def test_binomial_order_statistic_interval_and_explicit_target() -> None:
    """For Binomial(10, .5), ranks 4 and 7 give 65.625% coverage."""
    # P(4 <= B <= 6) = (210 + 252 + 210)/1024, exceeding 50%.
    result = assess_quantile_precision(
        list(range(1, 11)),
        probability=0.5,
        confidence=0.5,
        assume_iid_continuous=True,
        absolute_half_width_target=1.5,
    )
    assert_that((result.lower_rank, result.upper_rank) == (4, 7))
    assert_that((result.lower, result.estimate, result.upper) == (4, 5.5, 7))
    assert_that(result.absolute_half_width == HALF_WIDTH)
    assert_that(result.relative_half_width == pytest.approx(1.5 / 5.5))
    assert_that(result.meets_target is True)

    narrower = assess_quantile_precision(
        list(range(1, 11)),
        probability=0.5,
        confidence=0.5,
        assume_iid_continuous=True,
        absolute_half_width_target=1.49,
    )
    assert_that(narrower.meets_target is False)


@pytest.mark.parametrize(
    ("probability", "ranks", "bounds"),
    [(0.025, (220, 282), (219, 281)), (0.975, (9719, 9781), (9718, 9780))],
)
def test_10000_draw_tail_ranks_match_independent_binomial_reference(
    probability: float,
    ranks: tuple[int, int],
    bounds: tuple[int, int],
) -> None:
    """Compare both published tail ranks with independently computed binomial PPFs."""
    result = assess_quantile_precision(
        list(range(10000)),
        probability=probability,
        confidence=0.95,
        assume_iid_continuous=True,
    )
    assert_that((result.lower_rank, result.upper_rank) == ranks)
    assert_that((result.lower, result.upper) == bounds)
    assert_that(result.estimate == pytest.approx(9999 * probability))
    assert_that(result.meets_target is None)


def test_insufficient_tail_draws_report_unbounded_not_false_precision() -> None:
    """Ten draws cannot supply a finite two-sided 95% interval for a 2.5% tail."""
    result = assess_quantile_precision(
        list(range(1, 11)),
        probability=0.025,
        confidence=0.95,
        assume_iid_continuous=True,
        absolute_half_width_target=1000,
    )
    assert_that(result.lower_rank is None)
    assert_that(result.lower is None)
    assert_that(result.upper_rank == TWO)
    assert_that(result.upper == TWO)
    assert_that(result.absolute_half_width is None)
    assert_that(result.meets_target is None)


def test_zero_estimate_has_no_relative_precision_but_can_use_absolute_target() -> None:
    """A zero-valued quantile must not produce an invented relative width."""
    result = assess_quantile_precision(
        [-5, -4, -3, -2, -1, 1, 2, 3, 4, 5],
        probability=0.5,
        confidence=0.5,
        assume_iid_continuous=True,
        absolute_half_width_target=2,
    )
    assert_that(result.estimate == 0)
    assert_that(result.relative_half_width is None)
    assert_that(result.absolute_half_width == TWO)
    assert_that(result.meets_target is True)


def test_extreme_finite_draws_do_not_overflow_interval_width() -> None:
    """The interval half-width remains finite even if the full width overflows."""
    result = assess_quantile_precision(
        [-1e308] * 5 + [1e308] * 5,
        probability=0.5,
        confidence=0.5,
        assume_iid_continuous=True,
        absolute_half_width_target=1e308,
    )
    assert_that(result.absolute_half_width == HUGE)
    assert_that(result.meets_target is True)


@pytest.mark.parametrize("sample", [[], [1, math.nan], [math.inf]])
def test_invalid_draws_are_rejected(sample: list[float]) -> None:
    """No empty or nonfinite values can be interpreted as PSA draws."""
    with pytest.raises(ValueError, match="Simulation outcomes"):
        assess_quantile_precision(sample, probability=0.5, assume_iid_continuous=True)


def test_boolean_draw_is_not_a_numeric_outcome() -> None:
    """A boolean cannot masquerade as one unit of economic cost."""
    with pytest.raises(TypeError, match="finite real numbers"):
        assess_quantile_precision([True], probability=0.5, assume_iid_continuous=True)


def test_boolean_target_is_not_an_economic_tolerance() -> None:
    """A boolean must not be silently treated as a one-unit target."""
    with pytest.raises(TypeError, match="target must be a real number"):
        assess_quantile_precision(
            [1.0, 2.0],
            probability=0.5,
            assume_iid_continuous=True,
            absolute_half_width_target=True,
        )


@pytest.mark.parametrize(
    ("probability", "confidence", "target", "iid"),
    [
        (0.0, 0.95, None, True),
        (1.0, 0.95, None, True),
        (0.5, 1.0, None, True),
        (0.5, 0.95, -1.0, True),
        (0.5, 0.95, math.inf, True),
        (0.5, 0.95, None, False),
    ],
)
def test_invalid_precision_contract_is_rejected(
    probability: float,
    confidence: float,
    target: float | None,
    *,
    iid: bool,
) -> None:
    """Require a proper probability, explicit IID assumption and usable target."""
    with pytest.raises(ValueError, match=r"probability|Probability|target|IID"):
        assess_quantile_precision(
            [1.0, 2.0],
            probability=probability,
            confidence=confidence,
            assume_iid_continuous=iid,
            absolute_half_width_target=target,
        )
