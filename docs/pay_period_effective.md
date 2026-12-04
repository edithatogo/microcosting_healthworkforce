# First-full-pay-period commencement

`first_full_period` resolves a reviewed rule whose supplied trigger is an aware
instant and whose effect starts at the first complete pay period beginning on
or after that instant. Supply the actual contiguous payroll boundary instants,
an explicit completeness assertion and a verified source for the stated scope.
The calendar must start at or before the trigger and include the end of the
selected period. The result preserves the rule and full calendar with the
resolved half-open interval; use its start as an input to a dated rate release.

The caller must choose the correct trigger, calendar and industrial interpretation.
This method does not derive a payroll cycle, determine eligibility, calculate
backpay or cash timing, or generalize one agreement's rule to another. For
example, the retained ACT administrative, support, technical and ambulance
editions each contain first-full-period wording in clause C2.2.2; applicability,
actual payroll boundaries and later variations require independent verification.

For a later source that explicitly authorizes an earlier entitlement interval,
attach a reviewed `RetrospectiveAuthority` to the rule with the bounded
entitlement dates, when that authority became known, the run's knowledge cutoff
and a citation. The source must be verified for the same scope at the known-from
date, its hash must match, any recorded publication must not be later than that
date, and retrieval must precede or equal the knowledge cutoff. The instrument
may have ended before the later review. Earlier trigger and selected period-start
dates must lie inside the reviewed interval. Without that assertion, ordinary
source-date checks remain unchanged.

The authority is a caller-reviewed assertion; the resolver does not determine
whether the source grants retrospective effect or whether later changes affect
the historical entitlement. Review the relevant instrument chain separately.
A condition release can price reviewed retrospective entitlements in snapshots
and dated activities when its knowledge date matches the authority.
Entitlement pricing, payroll backpay settlement and cash timing are separate
calculations.

For a reviewed payroll adjustment, pass matched entitlement and credited amounts
to `reconcile_adjustment` in `microcosting_healthworkforce.adjustment_settlement`. Each line identifies
its component, half-open interval and evidence for both amounts. The result is a
signed difference per line and an exact net balance. The request can retain a
planned payment date. Actual payment and recovery require separate evidence.

## NT pharmacy transition

The amendment to Determination 1020 of 2026 took effect on signing on 13 May
2026. For covered work, the transition text compares amounts already received
with amounts due under a hypothetical 6 February commencement. The comparison
ends on 12 May, represented as the half-open interval `[2026-02-06, 2026-05-13)`.
The example supplies fictional eligibility, matched credits and the reviewed
decision to include both allowance lines. [NT determination, pages 1–2](https://ocpe.nt.gov.au/__data/assets/pdf_file/0007/1613437/amendment-of-determination-1020-of-2026-market-and-retention-allowances.pdf)

Use `reconcile_retrospective_adjustment` for the source-bound comparison. It
checks the held edition for the declared scope on the crystallisation date and
requires the evidence to be available at review. Every matched line must fit
within the reviewed entitlement interval. The result retains the exact
differences, appointment scope, held source and optional planned payment date.

| Fictional allowance | Hypothetical entitlement (AUD) | Matched credits (AUD) | Difference (AUD) |
| --- | ---: | ---: | ---: |
| Pharmacist market allowance | 2,700 | 1,800 | 900 |
| Darwin pharmacist retention | 5,000 | 4,000 | 1,000 |
| **Total** | **7,700** | **5,800** | **1,900** |

The market line applies the published 15% to an assumed AUD 18,000 eligible
salary for the matched work. The retention line uses the published Darwin
amount for a fictional full-time pharmacist with the required continuous
service. The selected evidence records later review and leaves the payment
date unknown. [Replay inputs](../examples/dapane/nt-pharmacy-transition-synthetic.json)

```python
import json
from pathlib import Path

from microcosting_healthworkforce.adjustment_settlement import (
    RetrospectiveAdjustment,
    reconcile_retrospective_adjustment,
)
from microcosting_healthworkforce.source_registry import SourceRegistry

case = Path("examples/dapane/nt-pharmacy-transition-synthetic.json")
payload = json.loads(case.read_bytes())
request = RetrospectiveAdjustment.model_validate_json(json.dumps(payload["request"]))
sources = SourceRegistry.model_validate_json(json.dumps(payload["sources"]))
result = reconcile_retrospective_adjustment(request, sources)
assert result.net_difference == 1900
```
