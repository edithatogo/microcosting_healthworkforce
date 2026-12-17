# Conditional simulation-percentile precision

`assess_quantile_precision` measures Monte Carlo precision for one percentile
of already calculated PSA outcomes. It does not generate or change draws,
priors, correlations, weights, or the model. Its bounds describe uncertainty
from a finite simulation, conditional on that model; they are not confidence
intervals for actual workforce costs or evidence of scientific validity.

```python
from microcosting_healthworkforce.psa_precision import assess_quantile_precision

# Existing output of run_psa_analysis; no new simulation is needed.
result = assess_quantile_precision(
    psa_results["mean_cost"],
    probability=0.025,
    confidence=0.95,
    assume_iid_continuous=True,
    absolute_half_width_target=500.0,  # explicit example, in outcome units
)
print(result.estimate, result.lower, result.upper, result.meets_target)
```

For an independent identically distributed sample from a continuous distribution,
the count below a population percentile follows a binomial distribution. The
function uses conservative binomial ranks to select the order-statistic bounds.
The point estimate follows the existing linear-interpolation convention. The
caller must explicitly assert the IID and continuity assumptions; the software
does not establish them. Each confidence level applies to one percentile. Two
individual 95% intervals are not a simultaneous 95% band.

The target is an absolute half-width in the units of the simulation outcome.
The example is illustrative, not an approved tolerance. Without a target,
`meets_target` is `None`. If there are too few draws to identify a finite
two-sided bound, the missing endpoint and target verdict are also `None`, rather
than a fabricated precision result. Relative half-width is descriptive and is
`None` when the estimate is zero or the ratio is not finite. Select and justify
a target for the actual decision before using the verdict.

The original Workforce annual PSA still requires its original run and settings.
The published hourly replay, conditional precision calculation and this utility
do not establish the annual replay or approve any uncertainty distribution.

## Check both endpoints across runs

With [rank pairing](../README.md#rank-pairing), sorting one parameter
against another links iterations within a run. Repeat the entire simulation
with independent seeds. Keep the input data, model, weights, draw count
and pairing rule fixed. Choose the reference endpoints and tolerance
before running the check. Use independent numerical references for the
same assumptions. Estimating the references from the runs under test
can understate their errors.

Pass each seed with its own `mean_cost` column. This example uses a
uniform distribution on 0 to 1,000 with known endpoints of 25 and 975.

```python
from random import Random

from microcosting_healthworkforce.psa_precision import assess_repeated_tails


def simulate(seed):
    rng = Random(seed)
    return [rng.uniform(0, 1000) for _ in range(1000)]


result = assess_repeated_tails(
    ((seed, simulate(seed)) for seed in range(100)),
    reference=(25.0, 975.0),
    absolute_error_target=50.0,
    assume_iid_runs=True,
)
print(result.error_bound, result.meets_target)
```

The check linearly interpolates the 2.5th and 97.5th percentiles separately
in each run. It keeps the larger absolute difference from the two references.
A run counts towards `runs_within_target` only when both endpoints meet the
limit. Runs must have distinct nonnegative integer seeds and equal lengths
of at least two. Distinct seeds alone cannot prove independence.

The question is whether at least 95% of fresh runs would meet the limit.
The function takes a one-sided 95% upper confidence bound for the 95th
percentile of the run errors. For `n` runs, choose the smallest one-based
rank `k` such that the probability of at least `k` successes in
`Binomial(n, 0.95)` is at most 0.05. In 100 runs that gives rank 99, the
second largest error. Ties can make the bound conservative.

- `True` means the bound is at or below the target.
- `False` means the runs did not establish that precision.
- With 2 to 58 runs there is no finite bound. Both `error_bound` and
  `meets_target` are `None`.

The bound applies jointly to both endpoints for one configuration.
It excludes error in the reference calculation. A comparison across
many configurations needs a separate assessment, for example by taking
the largest error across all configurations for each independent seed.
