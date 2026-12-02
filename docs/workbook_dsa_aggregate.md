# Historical aggregate DSA scenarios

The hash-bound workbook profile identifies the five unweighted `ALL` rows in
`Labour - Prices (DSA)` and names their input bounds, source reference
aggregates and ten one-at-a-time output axes. Each axis has three historical
annual-cost results and three hourly-cost results. The hours axis uses upper,
midpoint and lower denominators for its lower, midpoint and upper hourly cost
respectively; the other output axes use the midpoint-hours denominator.

The labels describe workbook formula structure. They do not establish that the
bounds are statistical intervals, that Medicare counts are workforce weights,
or that any value is an accepted condition. A blank lower annual-leave input
in the first aggregate row remains blank, and an isolated zero below the block
is not moved into it. Original formulas and values are preserved.

The first aggregate annual-leave lower formula, `CW34`, references the
blank `AK34` through `(52+AK34)/52`. The delivered workbook has no saved
numeric caches for the 1,800 cost formulas.

A private LibreOffice recalculation kept AK34 blank and produced a
numeric CW34 result. An independent replay matched it using zero
for the blank operand, the only blank among the inputs to the 300
calculations. The AO34 multiplier applies to the final
annual-leave term only, before dividing the full sum by Q34.

The independent replay matched all 300 annual and hourly results
across the ten axes, three bounds and five aggregate rows. The largest
absolute difference was below AUD 0.000000001.

## Replay state and ALL costs against the earlier workbook

The [earlier saved workbook](workbook_publication_dispositions.md#replay-the-recovered-publication-calculation)
retains the caches for all 25 state and five ALL rows. Both editions have
the same 4,460 source cells, formulas and defined names on this sheet.
Run the comparison from the installed package with both source files
in a private directory.

```sh
python -m microcosting_healthworkforce.workbook_dsa_replay \
  --workbook "/private/path/delivered.xlsx" \
  --historical "/private/path/cached.xlsx" \
  --output "/private/path/dsa-cost-replay.json"
```

The report checks the exact workbook fingerprints and records each
formula, unit, input address and saved value. Removing row numbers
yields 51 distinct expressions for 1,800 outputs. All 1,500 state and
300 ALL results match the saved numbers exactly. The state block uses
leave loading in its final axis. The ALL block uses the three salary
references there. Hourly formulas use the newly calculated annual
values and the original hours denominators.

The blank `AK34` remains absent in the extracted data. Only its use
in the `CW34` calculation takes Excel's arithmetic value of zero. The
isolated literal at `AK39` is outside the replay. A missing input cache
fails the calculation. Missing output caches, Excel errors and unequal
results appear as separate statuses in the report, and the command exits
nonzero when any comparison fails. The comparison establishes historical
arithmetic. The applicability and statistical meaning of the input
bounds remain open.
