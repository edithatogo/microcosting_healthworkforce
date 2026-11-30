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
