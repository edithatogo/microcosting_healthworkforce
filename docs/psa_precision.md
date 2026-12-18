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

## Compare the published PSA tables

This command tests one reconstruction of the [journal supplement](https://web.archive.org/web/20241028033346id_/https://www.publish.csiro.au/ah/acc/AH24126/AH24126_AC.pdf#page=14).
Keep fitted inputs, transcriptions and results private. To repeat the
[recorded comparison](../conductor/tracks/workforce-modernization_20261106/plan.md#annual-psa-and-bootstrap-comparison--18-december-2026),
fit the two positive Base Case endpoints in columns D and F of
`Labour - Pr (PSA,Val,Long,Tot)` and `Labour - Pr (PSA,Val,Hr)` separately.
The candidate used `scipy.stats.gamma.fit([lower, upper], floc=0)`
with SciPy 1.18.1. Save shape and scale at full precision. The installed
replay only needs the supplied fits and the reference table.

```sh
python -m microcosting_healthworkforce.psa_publication \
  --fits /private/fits.json --reference /private/journal.json \
  --output /private/new-comparison.json
```

Both JSON files need a `rows` array with one entry per combination of
the following fields. Order does not matter.

- `table` is the integer 5 for annual or 6 for hourly costs.
- `role` is `admin staff`, `bioinformatics staff`, `lab technician`,
  `medical scientist` or `pathologists`.
- `jurisdiction` is `NSW`, `QLD`, `SA`, `VIC`, `WA` or `ALL`.

In the fits file also supply a top-level `method` description and the
lowercase `workbook_sha256` of the source. The command records that
declaration and hashes the two supplied files. Verify the workbook
separately. Each fit row adds a `fit` object. A fictional example is
`{"type":"gamma","shape":4.0,"scale":25.0}`.

In the reference file provide a top-level `source` object with textual
metadata such as the DOI and edition. Each row adds the positive integer
`pdf_page` and a `value` object containing whole-dollar values such as
`{"lower":100,"mean":101,"upper":102}`.

Each fit starts a fresh NumPy `RandomState(42)` stream. Draw 10,000
costs, then continue the same stream for 1,000 bootstrap samples of
10,000 costs with replacement. The limits are the linearly interpolated
2.5th and 97.5th percentiles of the bootstrap means. They describe
variation in the estimated mean under this reconstruction.

The report gives unrounded results and signed differences in whole
dollars, calculated minus published. The primary `sample` comparison
uses the mean of the initial draws. The `bootstrap` comparison uses
the average of the resampled means. Both use the same limits.
The command refuses to overwrite a file. It returns 0 only if all
60 primary triplets agree after nearest-dollar rounding with ties
to even. Differences produce a report and exit status 1.

For each triplet, `scale_possible` tests whether a positive multiplier
could put all three estimates within their published rounding intervals.
`affine_possible` also allows a common offset within that row. The
mean's fractional position between the two limits stays fixed under
this transformation. These checks use exact fractions of the computed
values. Neither changes a cost or counts toward the primary result.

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
