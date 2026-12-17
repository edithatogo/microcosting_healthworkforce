# PSA prior provenance and release evidence — 6 November 2026

## Original implementation

Git commit `e90eb0fc331435a9d0280ae16859355fe5f3fcd6` introduced the PSA
configuration on 3 August 2025. Its `data/psa_scenarios.json` has the same
SHA-256 (`b683940687c81095ddffd11d708b859101f4b7184499931f6bf7152c8868c1e2`)
as the current file. The introduction contains no cited source for the
distributions. The original code sampled each listed parameter independently,
assigned its draw to the full corresponding column and took the mean of the
calculated row costs. This establishes implementation provenance and the legacy
estimand; it does not establish that the priors are calibrated or the rows
represent a population.

The [Australian Taxation Office historical rate table](https://www.ato.gov.au/api/public/content/0-af5a46ad-7287-431c-be8e-4a0c9bbc5fc1#page=41)
lists a general superannuation guarantee rate of 10.5% for 2022–23 and 11% for
2023–24. The normal prior's 10.5% mean is consistent with the former rate, but
this is not evidence that it was the author's source, that all workbook roles
have that entitlement, or that a standard deviation of one percentage point
is appropriate. The table also does not determine an employer-specific base,
contribution above the minimum, valuation period or eligibility.

The source investigation identified all 25 original workbook productive-time
values as fractions with nominal value one. The legacy uniform prior is an
absolute 0.95–1.05 draw and half of that continuous distribution lies above
one. Calling it a fraction therefore creates a domain conflict. It could only
be used as a relative index under a separately justified model definition;
the original code and configuration do not establish that interpretation.
No clipping, changed prior or substitution was applied.

## Historical superannuation comparison — 17 December 2026

The workbook uses a fraction of base salary in its annual cost formula.
For the 25 role and state pairs on `Labour - Prices`, compare the rate in
column J with both [ATO general rates](https://www.ato.gov.au/api/public/content/0-af5a46ad-7287-431c-be8e-4a0c9bbc5fc1#page=41)
(tables 21 and 24). The difference is workbook minus reference in basis
points, where 100 basis points equal one percentage point.

| Rows | Workbook | 2022–23 at 10.5% | 2023–24 at 11% |
| --- | ---: | ---: | ---: |
| Victoria, SA, NSW and WA (20) | 10.5% | 0 | −50 |
| Queensland (5) | 12.75% | +225 | +175 |

Column I says 2022 except for I5, which says 2023. These labels cannot
select a payment quarter. General rates apply to eligible ordinary time
earnings (OTE) with quarterly maximum bases of AUD 60,220 and 62,270
respectively. As a diagnostic, divide each Year 0 salary midpoint by four.
The three pathologist rows at J8, J14 and J32 exceed both thresholds under
that even-payment assumption. The source of OTE, actual payments and prior
quarter-to-date earnings still need review. No cap was applied to the workbook.

### Why the Queensland figures cannot be added

- The [December 2021 deed](https://www.legislation.qld.gov.au/view/whole/pdf/2021-12-10/sl-1990-sspsd#page=114)
  links a 5% member contribution to 12.75% of payday salary for non-police
  comprehensive accumulation. Member rates of 2%, 3% and 4% instead give
  prescribed percentages of 9.75%, 10.75% and 11.75% before any separate
  guarantee shortfall. Check sections 27A, 27C, 68, 71, 73, 74 and 165.
- The [2021 amendment](https://www.legislation.qld.gov.au/view/whole/pdf/asmade/act-2021-020#page=44)
  repealed the deed and introduced a transition in section 64. The
  [2022 notes](https://www.legislation.qld.gov.au/view/pdf/published.exp/sl-2022-0183) date repeal to 28 February 2022.
  The [2022 regulation](https://www.legislation.qld.gov.au/view/whole/pdf/asmade/sl-2022-0183#page=2) continued the previous
  rates and frequency for core government employees or those choosing the
  scheme. Identify the membership category and fund first.
- The [July 2023 QSuper update](https://qsuper.qld.gov.au/-/media/pdfs/qsuper-public/sen/qsuper_product_update_jul-2023.pdf#page=31)
  describes an eligible one-off payment in 2023–24. For the non-police
  example, 12.75% of **2022–23 OTE** is the total target. Count prior
  contributions towards it. A second full contribution would double count.
- From 1 July 2023, [schedule 1 part 1 item 5](https://www.legislation.qld.gov.au/view/whole/pdf/asmade/sl-2023-0047#page=91)
  gives a recurring 12.75% for covered employees under 75 outside items
  1–4. Sections 4 and 10 use period salary, including specified loadings
  and paid leave. Check exclusions and agreements under sections 14–18.
  The [2023 notes](https://www.legislation.qld.gov.au/view/pdf/published.exp/sl-2023-0047#page=2) explain employer participation.
  Neither a Queensland address nor a role title establishes those terms.

The [eight source records](./workforce-historical-super-sources.json)
identify the reviewed editions. All 25 rows remain unresolved for individual
costing. The comparison adds no wage, eligibility or contribution rule.

### Reproduce the Queensland sensitivity

In a private working directory with the installed package, set `ROOT` to
the reviewed source tree and `BOOK` to the original workbook. Use fresh
output names. The first command works independently of the PSA.

```sh
python -I -m microcosting_healthworkforce.successor_bundle \
  --root "$ROOT" --workbook "$BOOK" --superannuation-crosswalk --output review.json
jq --slurpfile review review.json '
  ($review[0].data.superannuation_crosswalk.rows) as $rows
  | map(if .parameter_to_vary == "super_rate" then
      .application = {
        version: 1, period: "Historical Year 0 workbook inputs",
        basis: "Sensitivity only. Preserve five Queensland fractions. No employer, period or eligibility inference.",
        rows: [$rows[] | {jurisdiction, personnel_type: .personnel,
          action: (if .jurisdiction == "QLD" then "baseline" else "draw" end)}]
      }
    else . end)
' "$ROOT/data/psa_scenarios.json" > retain-qld.json
```

Use `--run-psa --psa-scenarios retain-qld.json --seed 77 --psa-iterations 3`
on the same prepared inputs and compare with the default scenarios at the
same seed. The comparison preserves J22–J26 and shares the sampled rate
across the other 20 rows. All three saved draws matched. The annual means
increased by AUD 412.16, 893.41 and 617.38 respectively. Each change agreed
within AUD 0.0000000001 with the five midpoint salaries summed, multiplied
by (0.1275 minus the draw), divided by 25 and by the productive-time draw.

The expected increase is **AUD 511.95 per year** across the equal-weight
basket. Replace the rate difference above with 0.0225 and the reciprocal
productive-time factor with `ln(1.05 / 0.95) / 0.10` under the existing
independent distributions. This expectation is analytical. The three
draws check the implementation. They do not estimate the expectation,
validate the prior or recover the historical published annual PSA.

## Reuse and current-release evidence

The recorded qualification source hashes for `src/psa_analysis.py`,
`src/psa_simulation.py`, `src/formula_engine.py`, `src/calculations.py`,
`data/psa_scenarios.json` and `data/formulas.json` still match the current
checkout. The lock differs from the original Python 3.15.1 receipt because it
was subsequently qualified for Python 3.15.2; it is not represented as the same
artifact. The previously reported Python 3.15.2 installed-wheel replay and
receiving-main checks remain separate evidence for that later runtime.

As of this review, PR #46 was merged as `5e82c56`; receiving-main CI and
Security passed. The conditional 10,000-draw precision assessment is in the
[precision review](./psa-conditional-precision-20261106.md). A precision target,
scientific uncertainty specification, dependence justification, intended
workforce weights and appropriate allowance eligibility remain unestablished.
The original code establishes equal row weighting as a reproducible legacy
calculation, not its suitability for a national cost estimate.

The practical existing scenario is useful as a conditional compatibility and
software-validation exercise. The earlier panel recommended exactly that
limited interpretation, while retaining scientific validation as separate work.
This report does not assert scientific approval, change the model or promote
an unresolved prior to an evidence-based entitlement.
