# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Conditional Monte Carlo precision of simulation percentiles.

These order-statistic intervals concern simulation error under the supplied
model. They do not validate that model, its inputs or its estimand.
"""

import math
from dataclasses import dataclass
from numbers import Real
lazy from collections.abc import Iterable

_MINIMUM_SAMPLE = 2


@dataclass(frozen=True)
class QuantilePrecision:
    """One individual percentile's estimate, precision bounds and optional target."""

    sample_size: int
    probability: float
    confidence: float
    estimate: float
    lower_rank: int | None
    upper_rank: int | None
    lower: float | None
    upper: float | None
    absolute_half_width: float | None
    relative_half_width: float | None
    absolute_half_width_target: float | None
    meets_target: bool | None


def _binomial_tail_ranks(
    n: int,
    probability: float,
    confidence: float,
) -> tuple[int, int]:
    """Use normalized mode-centered weights to avoid tiny endpoint probabilities."""
    mode = min(n, math.floor((n + 1) * probability))
    weights = [0.0] * (n + 1)
    weights[mode] = 1.0
    for k in range(mode, 0, -1):
        weights[k - 1] = (
            weights[k] * k / (n - k + 1) * ((1 - probability) / probability)
        )
    for k in range(mode, n):
        weights[k + 1] = (
            weights[k] * (n - k) / (k + 1) * (probability / (1 - probability))
        )
    # Slightly conservative at a floating-point boundary: selecting an outer
    # rank can widen an interval but must not narrow its advertised coverage.
    cutoff = math.fsum(weights) * (1 - confidence) / 2 * (1 - 1e-14)
    cumulative = 0.0
    lower = 0
    for index, weight in enumerate(weights):
        cumulative += weight
        if cumulative >= cutoff:
            lower = index
            break
    cumulative = 0.0
    upper = n
    for upper in range(n, -1, -1):
        cumulative += weights[upper]
        if cumulative >= cutoff:
            break
    # One-based sample bounds: lower is PPF(alpha), upper PPF(1-alpha) + 1.
    return lower, upper + 1


def _check_target(target: float) -> None:
    if isinstance(target, bool) or not isinstance(target, Real):
        msg = "Absolute error target must be a real number"
        raise TypeError(msg)
    if not math.isfinite(target) or target < 0:
        msg = "Absolute error target must be finite and nonnegative"
        raise ValueError(msg)


def _ordered_sample(values: Iterable[float]) -> list[float]:
    sample: list[float] = []
    for value in values:
        if isinstance(value, bool) or not isinstance(value, Real):
            msg = "Simulation outcomes must be finite real numbers"
            raise TypeError(msg)
        converted = float(value)
        if not math.isfinite(converted):
            msg = "Simulation outcomes must be finite real numbers"
            raise ValueError(msg)
        sample.append(converted)
    if not sample:
        msg = "Simulation outcomes must not be empty"
        raise ValueError(msg)
    sample.sort()
    return sample


def _percentile(sample: list[float], probability: float) -> float:
    size = len(sample)
    position = (size - 1) * probability
    index = math.floor(position)
    fraction = position - index
    return sample[index] * (1 - fraction) + sample[min(index + 1, size - 1)] * fraction


def assess_quantile_precision(
    values: Iterable[float],
    *,
    probability: float,
    assume_iid_continuous: bool,
    confidence: float = 0.95,
    absolute_half_width_target: float | None = None,
) -> QuantilePrecision:
    """Assess one percentile of already generated IID simulation outcomes.

    The point estimate uses linear interpolation, as in the PSA report. The
    bounds use binomial order statistics for an individual percentile and
    require independent, identically distributed draws from a continuous
    distribution. The caller asserts that assumption; it cannot be inferred
    from the values. An unbounded endpoint is returned as None. No verdict is
    reported without a supplied absolute half-width target and two finite
    bounds. Multiple assessments do not form a simultaneous confidence band.
    """
    if assume_iid_continuous is not True:
        msg = "The caller must explicitly assume IID continuous simulation draws"
        raise ValueError(msg)
    if (
        not math.isfinite(probability)
        or not 0 < probability < 1
        or not math.isfinite(confidence)
        or not 0 < confidence < 1
    ):
        msg = "Probability and confidence must be finite and strictly between 0 and 1"
        raise ValueError(msg)
    if absolute_half_width_target is not None:
        _check_target(absolute_half_width_target)
    sample = _ordered_sample(values)
    size = len(sample)
    estimate = _percentile(sample, probability)
    lower_raw, upper_raw = _binomial_tail_ranks(size, probability, confidence)
    lower_rank = lower_raw if lower_raw > 0 else None
    upper_rank = upper_raw if upper_raw <= size else None
    lower = sample[lower_rank - 1] if lower_rank is not None else None
    upper = sample[upper_rank - 1] if upper_rank is not None else None
    half_width = (
        upper / 2 - lower / 2 if lower is not None and upper is not None else None
    )
    relative = (
        half_width / abs(estimate) if half_width is not None and estimate else None
    )
    if relative is not None and not math.isfinite(relative):
        relative = None
    verdict = (
        half_width <= absolute_half_width_target
        if half_width is not None and absolute_half_width_target is not None
        else None
    )
    return QuantilePrecision(
        sample_size=size,
        probability=probability,
        confidence=confidence,
        estimate=estimate,
        lower_rank=lower_rank,
        upper_rank=upper_rank,
        lower=lower,
        upper=upper,
        absolute_half_width=half_width,
        relative_half_width=relative,
        absolute_half_width_target=absolute_half_width_target,
        meets_target=verdict,
    )


@dataclass(frozen=True)
class TailRepeatPrecision:
    """Run-level joint error of the two reported endpoints in outcome units."""

    run_count: int
    iterations: int
    reference: tuple[float, float]
    absolute_error_target: float
    runs_within_target: int
    worst_error: float
    upper_rank: int | None
    error_bound: float | None
    meets_target: bool | None


def assess_repeated_tails(
    runs: Iterable[tuple[int, Iterable[float]]],
    *,
    reference: tuple[float, float],
    absolute_error_target: float,
    assume_iid_runs: bool,
) -> TailRepeatPrecision:
    """Bound both endpoint errors together, allowing dependence within a run.

    Supply (seed, outcomes) pairs from independent repeats of the same design
    and fixed numerical references for its 2.5th and 97.5th percentiles.
    The bound covers the 95th percentile of the maximum absolute error with
    at least 95% confidence. Reference uncertainty is outside this calculation.
    """
    if assume_iid_runs is not True:
        msg = "The caller must explicitly assume IID runs"
        raise ValueError(msg)
    _check_target(absolute_error_target)
    low, high = reference
    if (
        any(
            isinstance(x, bool) or not isinstance(x, Real) or not math.isfinite(x)
            for x in (low, high)
        )
        or low > high
    ):
        msg = "Tail references must be finite and ordered"
        raise ValueError(msg)

    seen: set[int] = set()
    errors: list[float] = []
    iterations = 0
    for seed, outcomes in runs:
        if type(seed) is not int or seed < 0 or seed in seen:
            msg = "Each run needs a distinct nonnegative integer seed"
            raise ValueError(msg)
        seen.add(seed)
        sample = _ordered_sample(outcomes)
        if len(sample) < _MINIMUM_SAMPLE or (iterations and len(sample) != iterations):
            msg = "Use the same number of iterations (at least two) per run"
            raise ValueError(msg)
        iterations = len(sample)
        error = max(
            abs(_percentile(sample, 0.025) - low),
            abs(_percentile(sample, 0.975) - high),
        )
        if not math.isfinite(error):
            msg = "Tail error exceeds the finite range"
            raise ValueError(msg)
        errors.append(error)
    count = len(errors)
    if count < _MINIMUM_SAMPLE:
        msg = "At least two independent runs are required"
        raise ValueError(msg)

    # The upper side of the central 90% interval spends 5% in one tail.
    _, rank = _binomial_tail_ranks(count, 0.95, 0.90)
    errors.sort()
    bound = errors[rank - 1] if rank <= count else None
    return TailRepeatPrecision(
        run_count=count,
        iterations=iterations,
        reference=(low, high),
        absolute_error_target=absolute_error_target,
        runs_within_target=sum(error <= absolute_error_target for error in errors),
        worst_error=errors[-1],
        upper_rank=rank if bound is not None else None,
        error_bound=bound,
        meets_target=bound <= absolute_error_target if bound is not None else None,
    )
