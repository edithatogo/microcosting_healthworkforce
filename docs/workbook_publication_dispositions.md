# Archived publication displays and scalar labels

The pinned original workbook's publication sheet contains both numeric hourly
bounds and literal formatted displays. Thirty flattened display strings have an
exact correspondence with the retained native results of thirty neighbouring
format formulas. Thirty wide display cells also match those results when joined
by the original profession, jurisdiction and sensitivity labels.

This supports candidate archival display associations. Equal strings and source
formula correspondence do not prove a historical copy operation, validate the
numeric bounds, or establish statistical confidence intervals or Monte Carlo
results. The numeric source columns retain their existing separate meanings.

The complete candidate profile now gives the flattened literal strings a
`presentation` role and `flattened_hourly_bounds_display` name. Their numeric
unit remains null because they are composite text, not accepted numeric values.
The adjacent five profession and five variable labels have explicit identity
roles. Original strings, including their formatting and any source discrepancies,
remain unchanged; they are not parsed into pay rates.

The declared column that has no populated cells in the pinned lower layout has
an `unpopulated_layout` disposition. This records physical emptiness in that
range, not the author's intended future use. It does not create a missing
observation, a zero or a numerical unit.

On the PSA validation sheet, the scalar's title is a label/header. The following
scalar retains `unresolved_historical_value` status with an unknown unit and
estimand. A title does not make it an accepted PSA oracle. The isolated zero on
the DSA sheet also remains unresolved. The profile records formula-backed annual units for development and leave.
Scientific and source qualification gaps remain explicit, including the retained failed archive
interpretation diagnostics. No numeric costing or stochastic method changes.

A private LibreOffice recalculation verified all 120 publication
comparison ratios. Dividing the corresponding scenario costs in
column BC reproduced the four comparison columns across five
personnel blocks and six rows per block within an absolute ratio
difference of 0.000000000001. The original BI and BS display labels
remain preserved alongside the formula-derived roles.

## Repeat the numeric comparison

Run the installed package with the original workbook and direct the JSON report
to a private directory.

```sh
python -m microcosting_healthworkforce.workbook_archive_mapping \
  "/path/to/Labour Model - v3, 20240328.xlsx" > publication-bound-comparison.json
```

The report checks the workbook SHA-256 and joins by personnel type, jurisdiction
and sensitivity label. It records exact numeric equality and all three cell
addresses for each lower, midpoint and upper value.

| Workbook comparison | Lower | Midpoint | Upper |
| --- | ---: | ---: | ---: |
| Matches the corresponding sensitivity archive | 5 | 300 | 5 |
| Matches the corresponding base case | 155 | 250 | 150 |
| Differs from both | 140 | 0 | 145 |

In total, 615 of 900 values match at least one comparator. The 285 remaining
bounds also differ from the corresponding live DSA cells after private
LibreOffice recalculation. All 900 stored publication figures are numeric
literals. The original generating calculation or a source artifact containing
it is needed to qualify the remaining bounds. The exact matches establish
value correspondence.

## Published supplement cross-check

Table 4 of the medRxiv v3 supplementary DOCX, posted on 17 September 2024,
matches all 330 workbook display triplets as whole-dollar values. This covers
five personnel types, eleven axes including Base Salary, and six jurisdiction
columns including ALL. Joining the two sources required three label mappings
for attraction and retention, leave loading and professional development.
[medRxiv v3 supplement](https://www.medrxiv.org/content/10.1101/2024.04.09.24305541v3.supplementary-material)

The DOCX retrieved on 29 November 2026 has SHA-256
`b692f5fe68e2e4ceb5e06b1c01b7b4668351965be0abc7907e7cd5364fe0e59e`.
The source file and cell-by-cell crosswalk are held privately. Both known
workbook editions contain numeric literals at D2:F301. The supplement records
rounded results. Qualifying the 285 unmatched bounds requires a generating
workbook or calculation with traceable input and formula lineage.
