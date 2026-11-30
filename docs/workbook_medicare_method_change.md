# Historical Medicare method-change counts

The pinned original workbook's `Medicare Enrolments!A28` describes a change in
how estimated eligible persons were counted and distributed across jurisdictions.
The immediately following `A29:B37` table reports the signed jurisdictional
changes for September 2005. Both the full candidate profile and the focused
weight mapping therefore label its eight observations as:

- Column name: `eligible_persons_method_change`.
- Unit: `persons`.
- Role: `historical_method_change`.
- Table status: `archived_candidate`.

The header retains no numeric unit. Original labels, values, number formats and
formula text remain unchanged. The mapping is bound to the exact reviewed
workbook hash; it is not a heuristic inferred from whether numbers look like
counts. Negative changes remain signed counts, not invalid population weights.

This resolves the column's workbook-context unit and purpose. It does not verify
the historical figures against their original external publication, establish
population growth, or make the values eligible for current costing or workforce
weighting. The neighbouring card counts, persons counts, persons-per-card ratios
and selected five-state weight formulas retain their different meanings.

The separate PSA scalar, mixed publication values, isolated zero
and scientific and source applicability gaps retain their existing qualifications.
No numerical costing path or weighting formula is changed by this metadata fix.

An independent replay against the private recalculation matched all 17
outputs in the Weightings sheet's two five-state normalisations. Column D
uses the column C subtotal at C10, while column H uses the sum of G2:G6.
H7 checks the latter weights sum to one. These calculations establish
the workbook's selected-state denominators. Workforce representativeness
still requires separate evidence.

All ten weighted labour outputs in Z46:Z50 and AC46:AC50 on
`Labour - Prices (WM)` use the column H weights. Independent weighted
sums reproduced the annual and hourly results within 0.00000001.
The formula scan found 50 references to column H and none to column D.

## Replay the weighted annual and hourly costs

Generate `base_case_results.csv` with the installed Workforce command. Then
run the weighted replay against the reviewed original workbook and write the
report into the same private output directory.

```sh
python -m microcosting_healthworkforce.workbook_weighted_replay \
  'data/Labour Model - v3, 20240328.xlsx' results/base_case_results.csv \
  > results/workbook_weighted_comparison.json
```

The command reads the five state enrolment counts in `Weightings!F2:G6` and
weights each set of five Year-0 midpoint costs. It compares the annual and
hourly totals for all five personnel types with the recalculated WM sheet.
It also compares the twenty lower and upper cells with the minimum and maximum
of the corresponding five state bounds. The workbook's bound formulas refer
through the unweighted ALL extrema and, in places, formatted or blank cells.
Those bounds are not weighted averages, quantiles or confidence intervals.
The report records the original workbook and input CSV hashes, counts, cell
addresses and exact rational results. The existing `comparisons` array retains
the ten midpoint checks; the new `bounds_comparisons` array records the twenty
extrema and their aggregation method. The overall `passed` result now requires
all thirty checks to pass, so a previously passing report can fail when a
bound differs. A discrepancy above AUD 0.00000001 exits nonzero. The workbook
uses a deterministic population weighting only for the midpoints. The published
PSA requires its own fit, aggregation and resampling evidence.
