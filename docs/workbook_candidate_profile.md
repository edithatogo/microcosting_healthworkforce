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
