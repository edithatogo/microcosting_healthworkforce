# Microcosting Health Workforce

Microcosting Health Workforce replays the legacy Excel model and prices explicitly
scoped static and dated workforce conditions. It provides reproducible inputs and
exact unit-quote results for Dapane consumers.

## Overview

The primary function of this application is to process the "Labour - Prices" sheet from the `data/Labour Model - v3, 20240328.xlsx` file. It performs the following key tasks:

1.  **Data Loading:** It reads the specified Excel sheet, handles its multi-level headers, and cleans the data into a typed Polars DataFrame.
2.  **Data-Driven Calculation:** It uses a formula engine that dynamically calculates costs based on definitions in `data/formulas.json`. This approach allows for easy modification and extension of formulas without changing the core Python code.
3.  **Formula Logic:** The engine handles two scenarios:
    *   It applies standard, defined formulas for most positions.
    *   It correctly uses hardcoded override values from the original Excel sheet for specific generic or averaged rows.
4.  **Multi-Year Projections:** The tool projects costs into the future based on a defined indexation rate, allowing for sophisticated long-term financial analysis.
5.  **Rate Conversion:** After calculating the annual costs, it converts them into multiple time-based rates (hourly, daily, weekly, etc.) for flexible reporting.
6.  **Validation:** The script includes a validation step that compares the results of the Python calculation against the original values in the Excel file to ensure accuracy for the baseline year.

## Analytical Capabilities

Beyond simple cost translation, this tool is designed to support advanced analysis:

-   **Budget Impact Analysis:** Understand the financial implications of workforce changes over time.
-   **Long-Term Financial Forecasting:** Model total workforce costs over a multi-year horizon for strategic planning.
-   **Cost-Effectiveness Analysis (CEA):** Provide foundational cost data for health economics models that compare different interventions.
-   **Scenario & "What-If" Planning:** Easily model the financial impact of changes in indexation rates, staffing levels, or workforce composition.
-   **Deterministic Sensitivity Analysis (DSA):** Systematically analyze the impact of changing a single input parameter (e.g., "Superannuation Rate +/- 10%") on the final costs to identify the most influential variables in the model.

## Core Components

-   `microcosting_healthworkforce/main.py`: The main entry point that orchestrates the data loading, calculation, and validation process.
-   `microcosting_healthworkforce/data_loader.py`: Handles reading and cleaning the Excel data.
-   `microcosting_healthworkforce/formula_engine.py`: Calculates the foundational "Year 0" annual costs based on definitions in `data/formulas.json`.
-   `microcosting_healthworkforce/projection.py`: Takes the Year 0 costs and projects them into the future.
-   `microcosting_healthworkforce/rate_converter.py`: Converts annual costs for each year into time-based rates.
-   `microcosting_healthworkforce/sensitivity_analysis.py`: Runs Deterministic Sensitivity Analysis (DSA) based on scenarios defined in `data/dsa_scenarios.json`.
-   `microcosting_healthworkforce/formula_parser.py`: Safely evaluates the mathematical expressions defined in the formulas.
-   `data/formulas.json`: A JSON file that defines the parameters, expressions, and output mappings for all calculations.
-   `data/dsa_scenarios.json`: Defines the scenarios (e.g., parameter to vary, amount of variation) to be run by the DSA module.

## Formulas

The base-sheet logic is implemented as three concise formulas in `data/formulas.json`:

- `annual_raw_cost`: Year 0 raw annual cost before productive time adjustment.
  - `base_salary + base_salary*(super_rate + avg_penalties + pub_holiday_penalty + private_practice_loading + retention_allowance + sick_leave) + professional_development_allowance + base_salary*((52+annual_leave_weeks)/52)*(1+annual_leave_loading)`
- `year_0_total_cost`: Adjusts the raw cost by productive time.
  - `annual_raw_cost / productive_time_factor`
- `hourly_rate`: Converts annual total cost to hourly.
  - `year_0_total_cost / 52 / hours_per_week`

Output mapping mirrors the base sheet:
- `Calculated_Cost_LL` and `Calculated_Cost_UL` are read directly from sheet columns.
- `Calculated_Cost_Mid` is computed via `year_0_total_cost` using the row’s parameters.

Note: Percentage-like inputs must be provided in consistent units (e.g., fractions such as `0.10`), and `productive_time_factor` should reflect a fraction (e.g., `0.8`).

### Base-Sheet Column Mapping
- J → `super_rate` (`Grade(s)_Superannuation Rate (%)`)
- K → `hours_per_week` (`Grade(s)_Hours per week`)
- L → `productive_time_factor` (`Grade(s)_Average productive time (%)`)
- R → `professional_development_allowance` (`Grade(s)_Professional Development Allowance ($)`)
- S → `annual_leave_weeks` (`Grade(s)_Annual Leave Entitlement (Weeks)`)
- T → `annual_leave_loading` (`Grade(s)_Annual Leave Loading (%)`)
- Base salary (LL/Mid/UL): `Base Salary_LL`, `Base Salary_Mid-point`, `Base Salary_UL`
- Total cost (LL/Mid/UL, sheet): `Base Salary + Costs_LL`, `..._Mid-point`, `..._UL`

## Setup

1.  **Prerequisites:**
    -   Python 3.15.2
    -   `uv`

2.  **Install dependencies:**
    This project uses a locked uv environment with Polars, openpyxl and NumPy.
    ```bash
    make install
    ```

3.  **Activate the virtual environment:**
    ```bash
    source .venv/bin/activate
    ```

## Usage

-   **Run the main application:**
    To execute the data loading, calculation, and validation process, run the following command from the project root:
    ```bash
    uv run --locked microcosting-healthworkforce
    ```

-   **Run tests:**
    ```bash
    make test
    ```

-   **Lint and format the code:**
    ```bash
    make lint
    make format
    ```

-   **Run the full local suite for release, broad changes or offline verification:**
    ```bash
    make all
    ```

-   **Build the documentation:**
    The documentation is built using Sphinx.
    ```bash
    make docs
    ```
    Open `docs/build/html/index.html`.

### Inspect a workbook

```sh
uv run --locked --python 3.15.2 python -m scripts.inspect_workbook workbook.xlsx
uv run --locked --python 3.15.2 python -m scripts.inspect_workbook workbook.xlsx \
  --sheet "Labour - Prices" --range V4:X8
```

The first command lists worksheet names. The second reports formula text by
cell address. Use `--view values` for raw cell values or `--view cached` for
saved values, with Excel types and missing caches shown explicitly. The catalogue
reads the source without recalculation. Use
`microcosting_healthworkforce.data_loader.load_and_clean_data` for the separate
recalculated workforce-input preview.

## CI and local verification

Use `uv sync --locked --python 3.15.2` and verify `.venv/bin/python --version`.
For small PRs, run focused local checks and use the required Actions `build` for
the full pre-merge run. `make ci` runs the full local suite through the locked
environment. [Conductor verification workflow](https://github.com/edithatogo/microcosting_healthworkforce/blob/main/conductor/workflow.md#verification-and-release)

CI uses the same runtime and lock, with pytest coverage, Ruff formatting and ALL
lint rules, strict basedpyright, Bandit, a wheel build and installed CLI checks
outside the checkout. The source archive includes selected synthetic examples, source
review metadata and test helpers; CI verifies its source-review subset after
extraction. It excludes the original workbook, so workbook tests require a
separately supplied copy. Loader tests use the pre-existing tracked workbook
and require LibreOffice. Full workbook reconciliation is a separate local
acceptance gate. CI does not upload workbooks, generated tables, figures or
private run receipts.

Pipenv and tox-pipenv are retired. Dependency changes belong in `pyproject.toml`
and `uv.lock`; an old `Pipfile.lock` update does not qualify the active environment.
The optional pre-commit configuration delegates to locked uv tools. Normal Git
hooks stay enabled; setup does not install hooks into another owner's checkout.


## PSA qualification boundaries

PSA applies one absolute draw per declared parameter to every workforce row in an
iteration. Parameters are sampled separately using NumPy's seeded Generator;
this does not declare an empirically supported correlation model. By default the
result is an unweighted mean across the workforce rows. Equal seeds across legacy NumPy
RandomState and Generator implementations do not establish draw-level parity.

The PSA API recalculates derived base costs after sampling, including when a
caller supplies an already-calculated base case. Reported percentile intervals
use explicit linear interpolation and describe simulation percentiles, rather
than confidence intervals for an estimated population mean. Reference-mean
comparison requires complete finite numeric draws and one finite reference;
an empty simulation is not successful validation. Mean comparison alone does
not qualify scientific distribution assumptions or joint uncertainty.
The optional [conditional precision diagnostic](docs/psa_precision.md) assesses
an individual simulated percentile against a caller-specified tolerance without
changing the simulation or asserting scientific validation.

The development environment includes pre-commit, pytest-timeout and pytest-socket.
`make test` and hosted test jobs disable Python network sockets, permit local Unix
sockets and enforce a 120-second test timeout. This does not disable networking
in independently launched native processes. Scientific priors and original inputs
remain unchanged; source specification and scientific acceptance are separate.


Both PSA entry points share strict run/distribution validation and ordered
sampling. Unknown or duplicate parameters, unsupported distributions, malformed
bounds, nonfinite values and missing target columns fail before a successful
result can be written. This intentionally replaces the legacy API's warning-and-
skip behavior. Every calculated row must have a finite cost before aggregation.
When the input supplies jurisdiction or personnel type, every iteration must
also retain those labels and their original multiplicities.
The built-in calculator prepares its configured Polars expressions once per
simulation and evaluates them on each draw's values. Each new simulation
prepares its own expressions. Custom calculators are called once per draw.
Relative and absolute reference tolerances are explicit (defaults 1e-3 and 1e-8);
set both to zero for exact equality. A single draw is valid for execution checks,
but its report does not claim an estimable sample deviation or percentile interval.

The original workbook baseline uses nominal hours (productive-time fraction 1).
Keep that baseline separate from explicitly labelled productive-hours scenarios.
The retained PSA inputs are an exploratory conditional compatibility scenario: neither their
absolute productive-time support nor their independent draws and unweighted
aggregation constitute an approved uncertainty specification. No clipping or
replacement priors are implied by software parity.
The PSA summary labels the results as exploratory; the CSV retains its existing
numeric columns and does not embed the scenario's scientific qualification.
The workbook command writes `psa_provenance.json` alongside the CSV. It records
the seed, iteration count, row count, calculation runtime and hashes of the
recalculated workbook's source bytes, the prepared table, formula definitions,
scenario file and results. Keep the provenance file with the corresponding
private inputs and use the recorded package versions when comparing runs.

By default the `draw_application` summary describes independent parameter sampling with
one value per target column shared across all workforce rows each iteration.
For sampled columns it counts productive-time draws above one or at or below
zero, and positive professional development allowance draws. It also counts
baseline rows with zero allowance and distinct nonmissing superannuation rates
when the corresponding numeric columns are sampled. For example, three positive
draws and two zero rows mean that each draw replaced both zeros. These counts
include rows with zero aggregation weight. They leave the inputs and draws
unchanged and imply no judgement about eligibility.

### Compare PSA baselines with the sampling range

Read `draw_application.baseline_support` in `psa_provenance.json`.
For each sampled parameter, the four counts cover the prepared rows
receiving a draw. Each row counts once, including rows with zero weight.
A row retained at baseline is outside this count.

- `below` and `above` count finite values outside the configured range.
- `within` includes both endpoints. A continuous distribution can include
  an endpoint in its range while assigning zero probability to that exact
  value. Check the zero-allowance count separately.
- `unknown` counts null, nonfinite or nonnumeric prepared values. The
  check cannot reconstruct missing cells already converted to zeros.

The range comes from the distribution, independently of the sample size.
A normal distribution with positive standard deviation has no finite
bounds. A constant normal draw has a single value. The gamma range starts
at zero. For a productive-time multiplier the comparison uses one, the
factor that leaves each positive baseline unchanged.

For example, a triangular distribution from 0 to 200 applied to inputs
0, 80 and 250 reports two within and one above. Review the units and
eligibility of the last row before replacing it. The diagnostic leaves
the sampling rules unchanged.

### Choose which rows receive a draw

Use `--run-psa --psa-scenarios private.json` to supply the **complete**
scenario list for a run. The API accepts the same list through `scenarios`.
For example, in a synthetic two-row model only the second row receives the
annual allowance draw in this scenario.

```json
[
  {
    "parameter_to_vary": "professional_development_allowance",
    "distribution": {"type": "uniform", "min": 100, "max": 200},
    "application": {
      "version": 1,
      "period": "Synthetic year 1",
      "basis": "Illustrative two-role assumption",
      "rows": [
        {"jurisdiction": "A", "personnel_type": "one", "action": "baseline"},
        {"jurisdiction": "A", "personnel_type": "two", "action": "draw"}
      ]
    }
  }
]
```

Version 1 row selection accepts `super_rate` as a fraction and
`professional_development_allowance` in AUD per year. Give the valuation
period, the source or assumption for eligibility, and one exact decision per
jurisdiction and personnel type, including rows with zero aggregation weight.
At least one row must receive the draw. A baseline decision keeps that row's
prepared input, including any zero. A zero alone never establishes eligibility.

Each parameter without an `application` still applies to all rows. By default,
selected rows share one draw per parameter in each iteration. With this
default, row selection preserves the draw sequence and weights. The receipt
records the scope, unit, period, basis and row counts for each scoped parameter.
The zero-allowance and distinct-rate diagnostics count only rows receiving
the corresponding draw. Keep the hashed scenario file for exact row decisions.

For `productive_time_factor`, use a version 1 `application` to specify how
the draw relates to each row's prepared fraction. For example, this
synthetic scenario scales each baseline independently of previous iterations.

```json
[
  {
    "parameter_to_vary": "productive_time_factor",
    "distribution": {"type": "uniform", "min": 0.95, "max": 1.0},
    "application": {
      "version": 1,
      "period": "Synthetic year 1",
      "basis": "Illustrative reduction in productive hours",
      "mode": "baseline_multiplier"
    }
  }
]
```

With a baseline of 0.8, a draw of 0.95 gives 0.76 in `baseline_multiplier`
mode and 0.95 in `absolute_fraction` mode. Both require all possible resulting
fractions to be greater than zero and at most one. Multiplication also requires
valid baseline fractions for every row. A multiplier of 1.05 works at 0.8
but fails at the workbook baseline of 1. The check runs before sampling and
accepts bounded uniform and triangular distributions or a constant normal
draw with zero standard deviation. It never clips a draw.

The receipt records the declaration under `draw_application.productive_time`.
The draw archive contains the sampled number. In multiplier mode,
`productive_time_multiplier_above_one_draws` counts multipliers above one.
Omitting the declaration preserves the original exploratory replacement rule,
including its historical values above one.

To compare how sharing affects uncertainty, add a `sharing` field alongside
`distribution` for `productive_time_factor`, `super_rate` or
`professional_development_allowance`. For example, this scenario samples
one productive fraction per jurisdiction in each iteration.

```json
[
  {
    "parameter_to_vary": "productive_time_factor",
    "distribution": {"type": "uniform", "min": 0.95, "max": 1.0},
    "application": {
      "version": 1, "period": "Synthetic year 1",
      "basis": "Illustrative fraction", "mode": "absolute_fraction"
    },
    "sharing": {
      "version": 1, "period": "Synthetic year 1",
      "basis": "Compare states under the same marginal distribution",
      "by": "jurisdiction"
    }
  }
]
```

Use `jurisdiction`, `personnel_type` or `row` for independent draws across
states, roles or distinct state and role pairs. All require both identity
columns and a unique pair per row. A group draws once if any row in it is
selected, even if its weight is zero. Baseline rows retain their inputs.
Omit `sharing` or use `"common"` for one shared value. Changing sharing
alone leaves the distribution, units and weights unchanged.

The receipt lists each grouped parameter, rationale and group count under
`draw_application.groups`. Diagnostics count sampled values. The API
`record_draw` callback and optional archive keep ordinary column keys for
common draws. A grouped key is a compact JSON array encoded as a string,
such as `["time","jurisdiction","A"]`. A row key ends with both identity
labels, jurisdiction first. Keep these records private.

In sorted key order the first group uses the original draw. Additional
groups use the NumPy child stream spawned at that parameter's position
in the scenario list. Reordering workforce rows preserves the draws.
Changing the groups of one parameter preserves the other parameters'
streams. Changing which groups are active can reassign draws within that
parameter. These comparisons are exploratory.

Use `--run-psa --record-psa-draws` to save the sampled input values by iteration
and target column. The local JSONL archive is owner-readable and writable,
and its filename and SHA-256 are recorded in the successful run's provenance.
If generation fails, `psa_failure.json` records the error type and available
input fingerprints. The previous successful results and draw archive remain
available.

An analyst may instead supply explicit row weights and a description of their
basis. A weights CSV has exactly the columns `Jurisdiction`, `Personnel type`
and `weight`, with one row for each unique workforce identity. For illustration:

```csv
Jurisdiction,Personnel type,weight
A,one,1
B,two,3
```

Use `--run-psa --psa-weights weights.csv --psa-weight-basis "declared target and source"`
with a file matching the actual input identities. The API accepts the same
columns as a Polars DataFrame through `row_weights`, together with `weight_basis`.
Weights must be finite and nonnegative, with at least one positive value; they
are normalized and joined by identity, not by row order. The provenance records
the supplied basis and the weight-file SHA-256. The caller must justify the
target population and weight source. This opt-in calculation neither recovers
the original annual PSA nor validates the distributions or dependence model.

An explicit `gamma` scenario declares positive finite `shape` and `scale` values
for an absolute parameter draw. The caller supplies the fitted values and their
provenance. The published workforce analysis describes gamma fitting and
bootstrap intervals. The original fit inputs, weighting and resampling settings
are needed to reproduce those tables. [Published methods and results](https://www.medrxiv.org/content/10.1101/2024.04.09.24305541v3.full.pdf)

### Rank pairing

To compare dependence assumptions with exactly the same sampled values,
add this field to the `productive_time_factor` entry in a copy of
`data/psa_scenarios.json`. Pass the copy with `--psa-scenarios` and keep the
seed, scenario order, distributions and iteration count fixed.

```json
{
  "rank_pairing": {
    "version": 1,
    "period": "Year 0",
    "basis": "Illustrative stress comparison only",
    "directions": {
      "super_rate": "same",
      "professional_development_allowance": "reverse"
    }
  }
}
```

In this example the lowest productive-time draw gets the lowest
superannuation rate and the highest development allowance. The runner
preserves the original iteration order, breaks reference ties by iteration
and leaves all other parameters alone. Use parameter names from the
scenario, even when input columns have different names. Specify one
reference and at least one other sampled parameter. Each participant
needs common sharing and at least two distinct sampled values.

Only this mode buffers the sampled parameter rows before costing.
`draw_application` records the pairing and marks iterations as dependent.
Use the result to compare scenario percentiles. For precision, [check both
endpoints across independent runs](docs/psa_precision.md#check-both-endpoints-across-runs).
The single-run diagnostic requires independent iterations. Pairing does
not estimate correlations or establish a plausible joint model.
Omit `rank_pairing` for the original independent draws.

## Static and dynamic microcosting

The original command preserves the legacy workbook model. The separate
`microcosting-healthworkforce-v2` command accepts explicit condition-based
snapshots or timed activities with effective-dated conditions. The
`microcosting-healthworkforce-units` command prices explicitly selected unit
quantities as a common-date snapshot or a dated event series using the same
`price_units` library function. Its `highest` mode also compares explicitly
qualified same-unit alternatives using `price_highest_quotes`; it does not infer
eligibility.

Start with the synthetic unit examples and the library capability guide.
[Unit examples](https://github.com/edithatogo/microcosting_healthworkforce/blob/main/docs/unit_quote_cli.md) · [Library guide](https://github.com/edithatogo/microcosting_healthworkforce/blob/main/docs/costing_v2_foundation.md)
The examples provide no real award rates or worker eligibility. Source-backed
accepted releases, roster history and supported rule interactions remain explicit
requirements; dynamic costing does not mean PSA, and a cost change does not
establish a cash saving.

Use `microcosting-healthworkforce --workbook-projection` to replay the
original workbook's four base-case projection years. The stored
indexation value is interpreted as percentage points and applies to the
salary-dependent share. The development allowance stays fixed on the
same productive-time basis as the annual cost.

## Dapane and canonical Python imports

Use `microcosting_healthworkforce` for new integrations. Existing console names and
legacy `src` imports retain explicit compatibility. The [Dapane consumer](https://github.com/edithatogo/microcosting_healthworkforce/blob/main/docs/dapane_consumer.md)
exports immutable public-source quotation snapshots and keeps all shared valuation
in the optional native Dapane package. Provider and genomics environments retain
their own exact Python pins.
