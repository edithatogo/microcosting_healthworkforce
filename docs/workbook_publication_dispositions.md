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
LibreOffice recalculation. The publication calculation below recovers these
285 differences from the archived DSA input cells.

## Compare the sensitivity baselines

The command below compares the primary and DSA midpoint input cells for the
25 jurisdiction-role rows, and the archived annual midpoint cells for all 30
jurisdiction-role rows. It records the original cells, types and caches as well
as the workbook hash. Write the report to a private location.

```sh
python -m microcosting_healthworkforce.workbook_archive_mapping \
  "/path/to/Labour Model - v3, 20240328.xlsx" --audit-midpoints \
  > "/private/path/sensitivity-baseline-audit.json"
```

Of 300 input pairs, 231 match and 43 differ: superannuation differs in all
25 rows, weekly hours in 13, and private-practice loading in five. The other
26 pairs have an absent formula cache in this edition: 25 midpoint salaries
and one annual-leave input. For input comparisons, an Excel error or absent
cache has no numeric match result. It is not replaced by zero.

The earlier cached workbook has the same raw values and formulas at these
600 input addresses. Its cached results make all 26 unavailable pairs equal;
the same 43 pairs differ. This is evidence from that earlier edition, not a
new cache or recalculation of the pinned workbook.

All ten archived scenario midpoint columns equal the archived base midpoint
for the 25 jurisdiction-role rows: 250 matches. The five `ALL` rows differ
from their archived base midpoint in each of those ten columns. The audit
also links each archived value to its corresponding DSA formula. For `ALL`,
the five base midpoint formulas average the five state costs; the sensitivity
midpoint formulas calculate from the `ALL` row's inputs. The earlier cached
edition's 55 corresponding results agree with the pinned archive literals to
within AUD 0.00000000003. These are separate stored variants; numerical
agreement does not establish a historical copy operation.

The existing `archived_dsa_comparison.csv` retains its original comparison
and flags. It compares configured scenario results with stored midpoint values,
so its `within_cent` field does not establish scenario parity. The runner now
states that distinction and points to `dsa_validation.csv`, which compares
against recalculated workbook scenarios. Neither comparison resolves scientific
PSA assumptions or source applicability.

## Replay the recovered publication calculation

For each role and jurisdiction, including ALL, use the corresponding row in
`Labour - Prices (DSA)`. Select salary from `AR`, `AS` or `AT` for the lower,
midpoint or upper result. Four scenarios also select the corresponding
endpoint of their own input. Annual leave, attraction and retention, leave
loading, private practice, professional development and sick leave use
midpoint settings for all non-salary inputs.

| Scenario | Lower cost input | Midpoint input | Upper cost input |
| --- | --- | --- | --- |
| Superannuation rate | J | K | L |
| Average penalties | S | T | U |
| Public holiday penalty | V | W | X |
| Hours worked per week | O | N | M |

The hours scenario uses the highest hours for the lower cost and the lowest
hours for the upper cost. In the expression below, `K`, `T`, `W` and `N` are
the values after any scenario substitution.

```text
(salary + salary*K + salary*T + salary*W + salary*Z + salary*AC
   + salary*AF + AI + salary*((52 + AL)/52)*(1 + AO)) / Q / 52 / N
```

Use the cached 411,769-byte workbook from the first repository commit as the
input source. Its SHA-256 is
`4f72fa10fdee05c166994e8dcfa7644c6b15e3d6ccb616ba91244d55876a1e4e`.
In a clone with that historical workbook blob, extract it to a private location
and run the check from the installed package.

```sh
git cat-file blob cdf410fb0a614fa19c12deda42eb556e89838c27 > "/private/path/cached.xlsx"
python -m microcosting_healthworkforce.workbook_archive_mapping \
  "/path/to/Labour Model - v3, 20240328.xlsx" \
  --historical-workbook "/private/path/cached.xlsx" > "/private/path/publication-replay.json"
```

The replay exactly matches 900 of 900 cells in the earlier workbook, including
all 140 previously unexplained lower bounds and 145 upper bounds. Serialising
the results to 16 significant digits matches all 900 literals in the later
workbook. The report records the 12 input cells per result, both workbook
hashes and the equality outcomes, and exits nonzero if any calculation differs.
The replay establishes numerical derivation from the retained inputs. The
historical paste operation and statistical coverage remain undocumented.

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
rounded results. The replay above verifies the workbook values at their
stored precision.
