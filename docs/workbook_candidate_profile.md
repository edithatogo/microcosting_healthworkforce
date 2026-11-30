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
sheets, 267 sections and 27,929 populated cells. It records the empty percentage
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
