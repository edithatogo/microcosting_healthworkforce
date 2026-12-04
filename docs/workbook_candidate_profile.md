# Historical workbook candidate profile

`microcosting_healthworkforce.workbook_profile.load_candidate_profile()` loads
the bundled metadata for the retained workbook. Reconcile it against a private
copy using the catalogue of that copy.

```python
from pathlib import Path

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_profile import load_candidate_profile

catalog = read_workbook_catalog(Path("path/to/retained.xlsx"))
review = load_candidate_profile().reconcile(catalog)
```

`review.extraction` retains cells, source coordinates, formulas, caches and the
declared column meanings. `review.regions` binds each of the 94 physical regions
to its candidate sections. Every section belongs to one region and every
non-header cell has an explicit semantic role. The result accounts for all 20
sheets, 273 sections and 27,929 populated cells. It records the empty percentage
sheet and retains the unresolved historical values in `Labour - Prices (DSA)!AK39`
and `PSA - Validation!A2` at their original coordinates.

The profile distinguishes known archival meanings from candidate model inputs.
A reviewed role names a historical interpretation. Admission into an accepted
condition release requires its own source, scope and effective-date evidence.
Reconciliation checks the exact workbook SHA-256, so a different edition requires
its own profile. The profile metadata ships without the workbook.

The historical worksheet and `project_workbook_costs` cover Year 0 through
Year 4. The default compatibility runner uses `project_costs` and includes
Year 5. Each calculation keeps its existing indexation method.

## Compare the historical projection cache

The retained first workbook edition has cached values for the 25 state and
personnel rows. The delivered edition has the same 3,029 raw cells, types,
number formats and formulas on `Labour - Prices`, but its selected output
formulas have no cached values. The comparison checks both workbook hashes,
the sheet cells and defined names before using the earlier cache as a separate
historical reference.

The audit reuses the configured midpoint formula with the original lower and
upper salary inputs, then runs the existing workbook projection. It compares
annual and hourly lower, midpoint and upper costs for Years 0–4 by their
original addresses. In the retained editions, 307 of 750 values are exactly
equal and 443 are within relative and absolute tolerance `1e-9`; the maximum
absolute difference is approximately `2.33e-10`. The delivered edition is
not recalculated or modified. The historical salary midpoint is itself a
cached formula input.

```sh
.venv/bin/python -m microcosting_healthworkforce.workbook_projection_audit \
  --workbook 'data/Labour Model - v3, 20240328.xlsx' \
  --historical /private/path/to/earlier-cached-workbook.xlsx \
  --output /private/path/to/new-projection-receipt.json
```

The receipt pins both editions, the formula configuration and compatibility
run. It retains each address, historical value and Excel type, model result
and comparison status; missing caches and Excel errors in compared outputs
remain distinct and cause a nonzero exit. A match is evidence against the
earlier saved cache, not a recalculation of the delivered workbook. It does
not qualify ALL or weighted rows, sensitivity scenarios, the annual PSA,
individual employment conditions or scientific acceptance.

## Index a candidate section by its declared identities

For a section with explicit literal identity columns, use the shared row index:

```python
from microcosting_healthworkforce.workbook_tables import index_table_rows

section = next(
    table
    for table in review.extraction.tables
    if table.definition.table_id == "WS01-R01-inputs"
)
rows = index_table_rows(section)
row = rows[("VIC", "Lab technician", "LT")]
```

Key order follows the section's declared identity columns. Each read-only row
retains its source row number, identity cells and all populated cells in worksheet
column order, including formula text, missing formula caches and Excel errors in
non-identity fields.
A blank cell is absent from the populated-cell tuple; it is not converted to
zero. Keep the section definition and `review.extraction.workbook_sha256`
alongside the index for its sheet and workbook identity.

The index retains whitespace in literal labels, including the original tabs in
some sensitivity labels. It rejects missing, blank or non-literal identities
and detects duplicates after trimming and case-folding; it does not evaluate
formulas to make keys. For this pinned workbook, 127 candidate sections (2,372
rows) meet that rule. Two identity-bearing sections use direct references, and
144 sections declare no identity columns. These counts do not establish complete
semantic or source-backed acceptance.

The five reordered Medicare enrolment rows and their fraction-sum formula are
separate sections. The archived base-salary publication layout is also split
into a 30-row flattened view and a five-row wide view, retaining its original
headers and display text. The two views agree for all 30 role and jurisdiction
or ALL combinations. These are historical displays, not accepted prices or
intervals. Callers using earlier profiles should read the weight check from
`WS04-R01-fraction-sum` and the wide identity labels from
`WS10-R01-display_other_below_2`; those cells were previously grouped into
their adjacent sections.

The jurisdiction display has a separate header section and five personnel
blocks. Each block retains its single original personnel label as context;
its rows are keyed by sensitivity variable. The five comparison blocks retain
their single denominator label as context and key rows by jurisdiction or ALL.
Context cells remain present only at their original coordinates; no blank
labels are filled. All 330 wide displays match separate archived rows when
joined by the block label, variable and jurisdiction or ALL. Callers using the
former `WS10-R01-jurisdiction_display` section should select
`WS10-R01-jurisdiction_display-1` through `-5` and read each block's context
cell. Comparison-row keys no longer include the table-level denominator label.

## Trace direct-reference identity labels

Two additional sections contain identity formulas that refer directly to
literal cells on the same sheet. Use an explicit catalogue-bound index to
trace them:

```python
from microcosting_healthworkforce.workbook_tables import index_direct_reference_rows

rows = index_direct_reference_rows(
    review.extraction,
    catalog,
    "WS10-R01-formatted_formula",
)
row = rows[("Admin staff", "Annual Leave", "ALL")]
```

`row.identity_cells` retains the original formula cells and their cache state;
`row.identity_sources` retains the referenced literal cells. Literal identity
cells are also accepted; an identity formula must be a single same-sheet cell
reference to a nonblank literal. The catalogue and extraction must have
matching workbook fingerprints and section cells. The adapter rejects formula
chains, expressions, missing or error targets, and conflicting cached values. It
does not recalculate Excel or fill a missing cache. The original workbook has
330 such rows and 990 identity references in these two sections. Together with
the literal index above, 129 sections and 2,702 rows can be indexed. This covers
the currently declared identity-bearing sections, not every workbook semantic
or source-backed costing requirement.

## Compare five-year ALL aggregates

The existing projection audit can also check the original unweighted `ALL`
rows for annual and hourly costs, years 0–4, and lower, midpoint and upper
values. Use the two separately held workbook editions and the selected formulas:

```sh
python -m microcosting_healthworkforce.workbook_projection_audit \
  --workbook '/private/path/Labour Model - v3, 20240328.xlsx' \
  --historical /private/path/earlier-cached-workbook.xlsx \
  --formulas data/formulas.json --all --output /private/path/all-comparison.json
```

The audit verifies the hashes and all 3,129 original worksheet cells and names
against the earlier edition, checks each original `MIN`, `AVERAGE` or `MAX`
formula and state identity, and reports 150 output addresses with their 750
state-source addresses, the model/formula fingerprints and Python and Polars
versions. It retains missing caches, Excel errors and numeric mismatches as distinct
statuses; the command exits nonzero when any selected
comparison is unqualified. The current workbook has no saved cache for those
150 formulas. In the retained historical edition, 72 results match exactly and
78 match within the projection audit's relative and absolute `1e-9` tolerance.
The 750 historical state sources show 307 exact matches and 443 within that
tolerance. Means are unweighted; minimum and maximum are state extrema, not
confidence intervals. The separate weighted Year 0 rows use Medicare counts.

The exact fractions in the receipt aggregate the decimal representations of
previously computed model floats. They do not make Excel floating arithmetic
exact or establish historical applicability, duration or scientific validity.

## Link a selected output section to row identities

Some output sections have no identity columns because their labels are in an
adjacent section on the same worksheet. After reviewing the relationship,
select both sections explicitly:

```python
from microcosting_healthworkforce.workbook_tables import link_table_rows

linked = link_table_rows(
    review.extraction,
    catalog,
    "WS01-R01-inputs",
    "WS01-R01-year0",
)
row = linked[("VIC", "Lab technician", "LT")]
```

`row.identity` retains the indexed identity cells and their sources;
`row.value_cells` retains the separate output section's original cells, units,
formulas, errors and cache state. An identity row with no populated output cells
has an empty tuple, not an invented zero. The returned mapping is read-only.
The function checks the workbook fingerprint, selected section cells, matching
worksheet, disjoint columns, row ranges and header rows. It rejects an output
row without a matching identity and supports direct-reference identity labels.

For the pinned workbook, 137 explicitly selected Year 0–4, DSA and archived
output sections link to 955 identity rows and retain 6,555 populated output
cells, including 4,425 formulas with absent caches. Seven other sections
without declared identity columns are outside that selected set. A shared row
number does not itself prove that two sections have the same meaning: the caller
must review the pairing. These links do not calculate formulas, resolve missing
caches or establish accepted prices or scientific validity.

## Reconcile the candidate row crosswalk

`build_row_crosswalk(catalog)` assembles the existing reviewed identity indexes
and same-row output links into one read-only view of the fingerprinted workbook.
It also identifies sections that are context, headers, an unevaluated formula
or unresolved values. Original cells remain available in the extraction; no
value or missing cache is replaced.

```python
from microcosting_healthworkforce.workbook_row_crosswalk import build_row_crosswalk

crosswalk = build_row_crosswalk(catalog)
source_row = crosswalk.indexed["WS01-R01-inputs"][("VIC", "Lab technician", "LT")]
output_row = crosswalk.linked["WS01-R01-year0"][("VIC", "Lab technician", "LT")]
```

For the pinned edition, all 273 candidate sections have a structural
disposition: 129 indexed sections, 137 linked output sections and seven other
sections. The indexed sections contain 2,702 identity rows; the output links
contain 955 row associations and retain 6,555 populated output cells, including
4,425 formulas without saved caches. The two unresolved historical values retain
their unresolved disposition. Changed source fingerprints, invalid identities,
incompatible links and unclassified sections fail instead of being inferred.

The semantic verification traces the declared units and formula roles to
the pinned workbook. It retains both unresolved cells with their evidence
requirements. Condition admission and scientific PSA qualification use their
own checks.
[Workbook semantic verification](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#workbook-semantic-verification--2-december-2026)

## Compare historical enrolment literals

For the same fingerprinted workbook, `extract_medicare_observations(catalog)`
provides a read-only mapping keyed by the original measure and jurisdiction
labels. The 153 records cover 117 card counts, 27 person counts and nine
persons-per-card ratios. Every record retains the original measure label,
jurisdiction header and value cell, including its unit, type, formula, error
and cache state. The nine jurisdiction headers must match the reviewed layout;
missing or duplicate identities and missing value cells fail. An Excel error is
retained as a source cell rather than converted to zero or a calculated value.

```python
from microcosting_healthworkforce.workbook_weight_mapping import (
    extract_medicare_observations,
)

observations = extract_medicare_observations(catalog)
row = observations.observations[("Total eligible persons", "NSW")]
# row.measure_cell, row.jurisdiction_cell and row.value_cell retain lineage.
```

These observations remain `archived_candidate` values. The mapping does not
evaluate formulas, establish individual eligibility, or validate the scientific
choice of historical Medicare counts as workforce weights.

`compare_enrolment_weight_literals` compares the labelled Medicare eligible
person counts with the original and reordered weighting-sheet literals in the
fingerprinted workbook. It returns the original source cells, their addresses,
matching indicators and the workbook's formula cells. It rejects missing or
duplicate identities, non-integer counts, Excel errors and changed five-state
selection references; a numeric mismatch is reported rather than silently
corrected. Formula text and cached values are retained without evaluating Excel.

```python
from pathlib import Path
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_weight_mapping import (
    compare_enrolment_weight_literals,
)

catalog = read_workbook_catalog(Path("/private/path/Labour Model - v3, 20240328.xlsx"))
comparison = compare_enrolment_weight_literals(catalog)
for row in comparison.counts:
    print(row.jurisdiction, row.enrolment.coordinate, row.original_matches)
```

In the retained edition, the eight jurisdiction literals and Australia total
match their enrolment cells, the reordered selection contains the same five
states, and both sums of those five sets of literals are 25,542,702. Equal
values do not prove copying or make historical Medicare enrolment an accepted
workforce weight. The original PSA estimand and scientific weighting choice
remain separate questions.

## Read component records

The mapped `Components $ and %` worksheet can also be read by its original
jurisdiction and personnel labels:

```python
from microcosting_healthworkforce.workbook_component_mapping import (
    extract_component_records,
)

components = extract_component_records(catalog)
row = components.records[("component_dollars", "NSW", "Lab technician")]
```

The read-only result binds the workbook fingerprint and retains the archived table
definition, both identity cells and the twelve original component cells in each
row. Separate keys distinguish annual amounts, fractions, and their formatted
ALL summaries. Formatted ranges remain text; the adapter performs no arithmetic
or rounding. It rejects padded or case-only duplicate identities, an incomplete
row, an Excel error in a component or a value of the wrong source type. Original
identity spelling is retained. The raw catalogue remains available for
examining such cells. This is a mapping of the hash-pinned historical worksheet,
not an accepted price or condition.

## Compare preprint component amounts

The retained [version 3 preprint supplement, Table 2](https://www.medrxiv.org/content/10.1101/2024.04.09.24305541v3.supplementary-material)
was compared with the original `Components $ and %` worksheet by jurisdiction,
personnel and component. All 300 amount cells in the 25 state-personnel rows
matched at the table's whole-dollar display precision, rounding the workbook
values with decimal half-up. The 75 salary-bound cells are included in that
count. All 60 cells in the five `ALL` rows matched exactly as text; their
formatted ranges were not treated as numeric observations.

The workbook SHA-256 is
`c72a5f9d8a232ee559516978537a7efdd1aea6df55738e9d851840fff837ddca`;
the preprint DOCX SHA-256 is
`b692f5fe68e2e4ceb5e06b1c01b7b4668351965be0abc7907e7cd5364fe0e59e`.
The private comparison report retains each workbook cell and preprint table
locator and has SHA-256
`2f08cd2a5189bc1df9b7a966eb440a9e86c46d815982b157ff2e4ed84d3868af`.
The comparison used the installed workbook mapping and docx CLI 0.29.0; a
separate read of the DOCX OpenXML and workbook cells checked all 360 source
values against the report. The DOCX revision listing was empty.

This is an output comparison at the stated precision, not exact equality of
the underlying amounts or independent validation of wage schedules. The
workbook and preprint may share a source. The preprint is a distinct edition
from the final journal supplement; neither the original Victorian position
descriptions nor the dated MCRI salary schedule was recovered by this comparison.

## Compare the final journal component table

The [archived publisher supplement, Table S2](https://web.archive.org/web/20241028033346id_/https://www.publish.csiro.au/ah/acc/AH24126/AH24126_AC.pdf#page=3)
identifies DOI `10.1071/AH24126`. Its 300 numeric cells match the same pinned
workbook at whole-dollar half-up precision. The 60 ALL display cells match
after whitespace and dash normalization; they remain text, not numeric
observations.
The final supplement and the version 3 preprint agree for all 360 cells.
Poppler 26.12.0 supplied cell positions, and an independent MuPDF 1.24.9
readback agreed on all 360 extracted cells.

The held final PDF SHA-256 is
`c56c2f0d1e4ec644ad61ff419e761714e5c8fe730c24e0f65b79c8f2308900b0`;
the private comparison receipt is
`7c68e7c2492b2d670dbde8b2547430a3321e7e25a9dd0d0578b68ff0da6a6d8f`.
This verifies displayed model outputs, not the underlying wage authority,
scientific assumptions or an individual entitlement. Source bytes and extracted
values remain private pending reuse-rights review.

## Compare archived component shares

An optional audit joins the archived annual amount and share rows to an
explicitly supplied Year 0 base-case CSV by jurisdiction and personnel. It
compares each share with the archived amount divided by that row's calculated
midpoint cost. The private report retains both original cell addresses, the
workbook and CSV fingerprints, the exact rational comparison and separate
exact, within-tolerance and different statuses. Missing or duplicate
identities, invalid or zero denominators, missing cells and Excel errors are
rejected rather than silently filled. The absolute and relative tolerance is
`1e-9`, matching the historical projection audit.

```sh
python -m microcosting_healthworkforce.workbook_component_shares \
  --workbook '/private/path/Labour Model - v3, 20240328.xlsx' \
  --base-case /private/path/base_case_results.csv \
  --output /private/path/component-share-audit.json
```

The retained workbook and base-case output reproduce all 300 comparisons:
79 are exact and 221 are within tolerance. This identifies a reproducible
relationship; it does not establish the original generation procedure or
accept the resulting rates. Lower, midpoint and upper salary values are
alternatives, not independent components to add together. The formatted ALL
rows remain separate text and are not included in this numerical audit.

## Compare archived component amounts

The same command accepts `--amounts` to compare each archived amount with
the corresponding supplied base-case fields. Three explicit patterns cover the
reviewed columns: direct values, midpoint salary multiplied by a rate, and
midpoint salary multiplied by annual-leave weeks divided by 52. The report
retains each original cell, the input field names and values, both input hashes,
exact rational differences and the same comparison statuses. A zero cost
midpoint is allowed in this mode because it is not used as a denominator.

```sh
python -m microcosting_healthworkforce.workbook_component_shares \
  --workbook '/private/path/Labour Model - v3, 20240328.xlsx' \
  --base-case /private/path/base_case_results.csv --amounts \
  --output /private/path/component-amount-audit.json
```

The retained inputs reproduce all 300 amount cells: 266 exactly and 34 within
tolerance. The archived leave-loading proxy is midpoint salary times the
loading rate. The full annual model instead includes that loading on salary
plus the annual-leave fraction; the two loading amounts differ in 13 of the
25 archived rows. These proxies are historical comparisons, not a complete
breakdown of the annual model or evidence of a real payroll entitlement.

## Reconcile the annual calculation with archived proxies

The annual bridge combines the existing amount comparison with the selected
Year 0 midpoint output. It excludes the lower and upper salary alternatives
from the component sum. The reviewed historical formula has two further terms:
one midpoint salary and midpoint salary multiplied by leave weeks divided by
52 and by the leave-loading rate. The original model divides the entire raw
annual amount by productive time. This is a statement about the historical
formula, not a decision that those terms should be used in a successor cost.

```sh
python -m microcosting_healthworkforce.workbook_annual_bridge \
  --workbook '/private/path/Labour Model - v3, 20240328.xlsx' \
  --base-case /private/path/base_case_results.csv \
  --formulas /private/path/formulas.json \
  --output /private/path/annual-bridge.json
```

The report retains the ten source cell addresses per row, exact rational
amounts and SHA-256 fingerprints for the workbook, supplied output and
reviewed formula edition. It rejects a changed formula edition, incomplete
components, invalid or zero productive time and mismatches. A different formula
requires its own review; no zero-to-one legacy fallback is applied here.

With the retained workbook and original base-case output, the bridge reconciles
all 25 state-role rows: two exactly and 23 within the existing relative and
absolute tolerance of `1e-9`. Thirteen rows have a nonzero leave-loading
interaction. The supplied output's fingerprint does not establish its origin
or scientific acceptance; the original workbook, data and report remain private.

## Trace the inputs into a successor review

Use the same catalogue and the directory containing the three original JSON
configuration files.

```python
from dataclasses import asdict
from pathlib import Path

from microcosting_healthworkforce.workbook_input_lineage import trace_workbook_inputs

lineage = trace_workbook_inputs(catalog, Path("path/to/configuration"))
receipt = asdict(lineage)
```

The receipt binds the workbook and each configuration by SHA-256. It records
the unit, historical role, successor use and evidence requirement for the
21 primary fields across the 25 state and profession rows. Five fields link
to the matching label and rationale in the `Assumptions` sheet. Blank source
cells and absent formula caches keep distinct states.

`link_workbook_assumptions(crosswalk, lineage)` reconciles those five reviewed
field bindings with the original indexed assumption rows. Each result retains
the original label and rationale cells and the existing field's unit, proposed
successor and review disposition. It rejects a different workbook, missing or
changed bindings and non-text source notes. The historical rationale is not an
empirical prior, entitlement, observed leave rate or approved costing input.

The `variants` records retain the separately typed sensitivity, weighted,
fixed-header and source fields. For example, primary indexation remains a
fraction per year, and the fixed-header entry remains a percentage per year.
The two unresolved historical cells keep their original coordinates and an
explicit evidence requirement.

Configuration links identify all 29 original records, the 12 midpoint
parameter bindings, 21 DSA operations and seven PSA distribution arguments by
JSON Pointer. An additive change retains the parameter's unit. A relative
change uses a fraction. PSA inputs retain their exploratory role.

The annual salary midpoint belongs to the historical calculation. A dated
condition review requires the applicable pay point and its instrument. The
weekly hours entry also needs the applicable paid period and employment fraction
before it can support an annual paid-hours condition. Use the
[condition review API](condition_release_history.md#review-candidate-conditions)
to record admission using verified sources. Keep the linked source artefacts
and the receipt in the retained evidence location.

## Reconcile candidate cell origins

When a condition candidate or gap declares a workbook origin, reconcile that
declaration with the input crosswalk:

```python
from microcosting_healthworkforce.condition_candidates import ConditionCandidateSet
from microcosting_healthworkforce.workbook_candidate_lineage import (
    link_candidate_origins,
)

candidates = ConditionCandidateSet.model_validate_json(
    Path("path/to/candidates.json").read_bytes()
)
report = link_candidate_origins(lineage, candidates)
```

The report binds the workbook, crosswalk and candidate fingerprints and lists
each linked cell's state, field role, unit, historical disposition and required evidence.
It retains source identity for candidate conditions and lists records without
an origin separately. A different workbook hash, a cell outside the crosswalk
or an ambiguous crosswalk is rejected.

The origin is still a caller assertion. Address reconciliation does not compare
values, convert units, establish appointment applicability or accept a condition.
Blank cells and formulas without cached values retain their states. Assumption
records and source-backed admission require their own review.

## Link capacity-loss assumptions

Capacity losses can cite one or more workbook input cells through explicit
`LossWorkbookOrigin` records. Each record names a loss ID, workbook hash,
sheet, cell and the analyst's basis for using that input. Reconcile the records
with `link_capacity_loss_origins(lineage, scenario, origins)` using the
`WorkbookInputLineage` and `CapacityScenarioInputs` already under review.

The receipt fingerprints the crosswalk and complete scenario, retains the
historical field unit, state and disposition, and lists losses with no origin.
It rejects unknown loss IDs, stale workbook hashes, unknown cells and duplicate
links. Distinct cells may support one loss. The retained workbook's primary
sick-leave field is a fraction; a capacity loss is expressed in hours. The
caller must document and review any conversion. This link does not perform or
validate the conversion, establish disjointness, or accept an entitlement.
