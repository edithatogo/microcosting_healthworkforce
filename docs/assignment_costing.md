# Explicit assignment timeline costing

`src.assignment_costing` prices declared classification/assignment changes for
one opaque subject using the existing annual-condition pricing functions.
`cost_assignment_snapshot(timeline, when, hours)` values explicit nominal hours
at an aware instant. `cost_assignment_activities(timeline, activities)` splits
elapsed activities at assignment boundaries, then uses each state's reviewed
condition release and local calendar. Ordinary wage/condition date changes
inside a state retain the existing daily condition splitting.

For synthetic hourly equivalents of $50 and $60, one hour in each declared class
costs $110. Two snapshot hours cost $100 before the transition and $120 at its
exclusive next-state start. No average rate replaces the transition.

## Declared states and decisions

An `AssignmentTimeline` requires a versioned identity, opaque subject ID,
knowledge date, explicit history-completeness assertion and a nonempty tuple of
ordered, contiguous, positive, bounded `AssignmentState` intervals. Each state
requires its own `ConditionRelease`, valid IANA timezone and decision ID/basis,
making date, knowledge date, input kind and reviewed assertion.

`decision_kind` is `observed_assignment` or `analyst_scenario`. References and
review flags are caller assertions; the library does not open evidence documents
or establish an employee's eligibility. Promotion, performance satisfaction,
Grading Committee approval and credited service must be resolved before declaring
an observed assignment. Source conditions remain subject to their normal
accepted-status, source-scope, hash, interval and retrospective-authority checks.

Knowledge cannot predate making. A state beginning on a local date before the
decision's making date requires `earlier_effect_reviewed=True`; otherwise it
fails. A timely decision learned later is a separate case. Both decision and
release knowledge, including source retrieval dates, must fit the run's cutoff.
These knowledge/making fields are date-grained; exact assignment effect is an
aware instant. No intraday approval convention or missing calendar is inferred.

```python
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from src.assignment_costing import (
    AssignmentState,
    AssignmentTimeline,
    cost_assignment_snapshot,
)
from src.conditions import ConditionRelease

# An independently qualified release for this declared classification.
release = ConditionRelease.model_validate_json(Path("reviewed-step.json").read_bytes())
state = AssignmentState(
    state_id="opaque-assignment-1",
    starts_at=datetime(2026, 6, 1, tzinfo=UTC),
    ends_at=datetime(2026, 7, 1, tzinfo=UTC),
    release=release,
    timezone="Australia/Brisbane",
    decision_id="opaque-reviewed-decision-1",
    decision_made_on=date(2026, 5, 1),
    decision_known_on=date(2026, 5, 2),
    earlier_effect_reviewed=False,
    decision_kind="analyst_scenario",
    decision_basis="Explicit scenario assignment; no real worker acceptance",
    decision_reviewed=True,
)
timeline = AssignmentTimeline(
    timeline_id="scenario-path-v1",
    subject_id="opaque-subject",
    as_known_on=date(2026, 6, 2),
    history_complete=True,
    states=(state,),
)
result = cost_assignment_snapshot(
    timeline,
    datetime(2026, 6, 2, tzinfo=UTC),
    Decimal("2"),
)
```

The supplied release must actually cover the requested local dates and be known
at the cutoff. Add contiguous states with their own decision evidence and
independently scoped releases for changes in classification or employment
basis. `ConditionHistory` models successive editions within one scope.

## Quantities, ledgers and replay

Activities must name the timeline subject and contain at most one resource.
Duplicate IDs, overlap for that subject and empty activity requests fail.
Explicit zero quantities still require state and price coverage throughout.
Use the reviewed salary, paid hours and allowances for each appointment.
For a synthetic half-time appointment with AUD 50,000 salary, 1,000 annual paid
hours and an AUD 4,000 fixed annual allowance, one hour costs AUD 54. Its
full-time successor supplies AUD 100,000 salary and 2,000 paid hours with the
same allowance. One hour costs AUD 52. An activity spanning one hour in each
state costs exactly AUD 106.

Results retain the validated complete timeline, original ordered activities or
snapshot instant, every state/decision/release pin, condition IDs and exact
rational hours/component amounts. Totals are `Fraction` values in AUD, aggregated
before any caller-selected rounding. Decimal projections in underlying condition
pricing do not become the aggregation oracle. Preserve the timeline SHA-256 with
the run. The pin includes the declared employment basis, and each row links
its cost to the corresponding state and release. Reusing a release ID for
different content within a path fails.

A frozen earlier timeline can be replayed independently of a later decision
snapshot. The result is a nominal-hour valuation: historical cash paid, backpay,
settlement, productive capacity, overtime and source-specific progression rules
remain separate. No automatic FTE, month-length, payroll-cycle, approval or source
priority rule is added. Existing single-release CLI behavior and PSA are unchanged.

## Expenses for a single assignment

Use `--timeline`, `--assignment-request` and `--reimbursements` with either
`snapshot` or `activities`. The expense file contains `reviewed_subject_id`
and one [reviewed period](condition_release_history.md#reimbursements-with-a-shared-sub-limit).
The subject and currency must match. The snapshot instant or every priced
activity slice must fall within the reporting period in its assignment's
local timezone. The period includes its first date and excludes its end date.
A zero-hour snapshot still needs a valid state, rate and date. Claims may
fall outside worked hours. Keep overtime and scenario comparisons separate.

The result retains `assignment` and `reimbursements` with their own totals.
An approved AUD 75.25 expense plus two hours at AUD 60 costs AUD 195.25
in either mode. If the first hour actually costs AUD 50, the dated total
is AUD 185.25. The expense appears once in both cases.

### Health industry expenses

Use the same assignment command and add `health_2026` to each
reviewed MA000027 expense claim. The following fictional claim belongs
in `period.claims` for a worker whose assignment B starts at Brisbane
midnight on 2 December. Use an opaque reference for each expense line.
Keep actual receipts and personal information private.

```json
{
  "approval_evidence": "Reviewed fictional cost",
  "charged_on": "2026-12-03",
  "claim_id": "item-10",
  "eligible_amount": "11/3",
  "health_2026": {
    "clause": "23.3(f)",
    "expense_id": "expense-10",
    "incurred_at": "2026-12-01T14:00:00Z",
    "item": "installation",
    "on_call_requirement": "Fictional direction",
    "out_of_pocket": "11/3",
    "receipted": true,
    "state_id": "B"
  }
}
```

Select the assignment active at `incurred_at`, including its exact start
and excluding its end. Its release must verify the held MA000027 edition
for that employer, classification, jurisdiction and local date. The charge
must fall on or after that date, inside the reporting period and by the
timeline knowledge date. Supply the full positive out-of-pocket amount
in AUD. Use `cap: null`, zero prior use and no sub-limit on the claim.
Keep each expense ID unique and check for payments already made in
other periods. Each claim uses one expense rule.

Keep the four shared fields `expense_id`, `state_id`, `incurred_at` and
`out_of_pocket`. Use JSON booleans for the following decisions.

| `clause` | Additional fields |
| --- | --- |
| `23.3(a)` | Give a `radiation_exposure` reference and set `blood_count_necessary` to true. |
| `23.3(b)(v)` | Use `item` of `rubber_gloves`, `special_clothing` or `safety_equipment`, with `required` true and `employer_supplied` false. |
| `23.3(c)` | Use `item` of `clothing_except_female_hosiery` or `other_personal_effects` and `action` of `replacement`, `repair` or `cleaning`. Record `work_incident`, `immediate_notice` true and `employee_negligence` false. |
| `23.3(f)` | Use the example above for `installation` or change `item` to `rental`. |
| `23.3(h)(ii)-(iii)` | Use `item` of `fare`, `meal` or `accommodation` and `proof` of `receipt` or `employer_accepted`. Record the `agreed_standard` and confirm `on_duty`, `transport_unavailable`, `reasonable` and `within_standard` as true. |

Check the [underlying conditions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-industry-expense-evidence--19-december-2026)
before costing an expense. Reconcile travel against
[mileage and overtime meals](unit_quote_cli.md#health-industry-activity-and-board)
to avoid counting a cost twice. A declaration cannot authenticate a receipt.

### SA scientist first aid courses

Use the same [assignment expense request](#expenses-for-a-single-assignment)
for a reviewed MS1 or MS2 full-time or part-time appointment under
the [November 2025 edition](../conductor/tracks/workforce-source-coverage_20261106/plan.md#scientist-certificate-evidence--19-december-2026).
For example, include this fictional claim in an uncapped AUD period.

```json
{
  "claim_id": "course",
  "charged_on": "2026-06-02",
  "eligible_amount": "95.25",
  "approval_evidence": "Fictional paid invoice",
  "sa_first_aid": {
    "clause": "5.3.2.1",
    "expense_id": "invoice",
    "state_id": "current",
    "incurred_at": "2026-06-01T23:30:00+09:30",
    "out_of_pocket": "95.25",
    "required_from": "2026-06-01T08:00:00+09:30",
    "attained_at": "2026-06-02T11:00:00+09:30",
    "training_review": "Fictional reviewed course during paid duty"
  }
}
```

For initial acquisition, confirm the qualification was required for
the duties. Check `attained_at` against the exact `required_from`
instant. For an officer who agreed to renew, use clause `5.3.2.2`,
omit `required_from` and give the agreement in `renewal_agreement`.
Record when ordinary-hours training was available and how it was
costed in `training_review`. Both the expense and attainment must
fall in the named Adelaide assignment and occur by the accounting
date. Check any changes of appointment separately.

Use only the full, positive amount still owed. Check prior payments
across periods and keep each invoice line unique. The usual paid
hours belong in the labour request once. At AUD 51 per hour, two
paid hours and this invoice total AUD 197.25. The [weekly or hourly
allowance](unit_quote_cli.md#sa-medical-scientist-first-aid) for required
availability has its own eligibility and quantity checks.

## Cumulative overtime across assignments

`cost_assignment_overtime(timeline, request)` composes the dated assignment
ledger with the existing reviewed salary-only cumulative overtime method. The
request supplies one pay period, a complete worked-hours history, one or more
dated overtime rules and the actual activities. It must affirm that the eligible
work history continues across the declared assignment changes and give a
nonblank basis for that assertion. Each rule's source, hash, employer,
classification and local date are checked in every applicable assignment.
Use an exact fraction for `period.prior_hours` when resuming after partial
hours. The history boundary is the start of the next supplied activity.

For example, with nine prior eligible hours and a ten-hour threshold, a
fictional one-hour assignment at $50 followed by one hour at $60 and a 1.5
salary multiplier costs $140: $50 ordinary plus $90 overtime. The counter is
not reset at the assignment boundary. Rows preserve exact rational ordinary and
overtime hours, the cumulative total before each slice, the premium, the full
selected rule and the underlying assignment, decision and release lineage.

To call the CLI, save an `AssignmentOvertimeRequest.model_dump_json()` to
`overtime.json` and use:

```bash
uv run --locked microcosting-healthworkforce-v2 --timeline timeline.json --assignment-overtime overtime.json --output result.json
```

The timeline subject must match every activity, and overtime requires one full
resource and one consistent allocation. The first activity begins at the
declared history boundary and all activities must fit within the supplied pay
period. The caller supplies every eligible worked hour and must review continuity
and the meaning of any changed threshold; the library cannot establish these
facts. Minimum guarantees, recall, paid non-work, other premiums, rounding, cash
and backpay are not automatically composed. Tiered overtime has the separate
explicit route below. Comparison
and reimbursement options are separate from this request. These examples do not
establish a real worker's eligibility or an accepted award interpretation.


## Tiered overtime across assignments

`cost_assignment_tiered_overtime` reuses the existing assignment overtime and
tier-increment methods. It counts the assignment base once, retains each tier's
incremental premium and source-qualified slices, and carries the declared prior
worked hours across assignment boundaries. A single supplied tier rule must cover
every selected assignment slice; its source must apply to each release. The caller
must review continuity and all eligibility assumptions. Minimum guarantees, recall,
other premiums, rounding, cash and backpay remain separate.

The checked-in fictional example has a $50 hour followed by a $60 hour, nine
prior hours, and tier thresholds 9.5 and 10.5 at 1.55 and 2.05 times salary.
Base pay is AUD 110; the incremental premiums are AUD 46.75 and 15.00, giving
exactly `687/4` AUD. Both sources and employment are synthetic. From a checkout:

```sh
microcosting-healthworkforce-v2 \
  --timeline examples/dapane/assignment-tiered-synthetic-timeline.json \
  --assignment-tiered-overtime examples/dapane/assignment-tiered-synthetic-request.json \
  --output /tmp/assignment-tiered.json
```

Save the validated timeline and request when constructing another case. Result
amounts and worked hours use rational strings; a `1/3` must not be parsed as a
floating-point oracle. A real entitlement requires independently verified source
coverage and the actual assignment, period and eligible-work history.

## Explicit JSON requests and CLI

The existing `microcosting-healthworkforce-v2` command also accepts an assignment
timeline. Save the complete `AssignmentTimeline.model_dump_json()` in
`timeline.json`, including its independently qualified releases. Select exactly
one request mode in `request.json`:

```json
{"mode": "snapshot", "when": "2026-06-02T00:00:00+00:00", "hours": "2"}
```

Snapshot hours can also be an exact fraction such as `"1/3"`. The ledger
keeps the exact nominal hours and component amounts.

For dated work, supply an `activities` array of the existing `Activity` JSON
objects. The subject must match the timeline; each state supplies its timezone.

```json
{
  "mode": "activities",
  "activities": [{
    "activity_id": "fictional-shift",
    "resource_id": "opaque-subject",
    "starts_at": "2026-06-02T00:00:00+00:00",
    "ends_at": "2026-06-02T02:00:00+00:00",
    "resources": "1"
  }]
}
```

```bash
uv run --locked microcosting-healthworkforce-v2 --timeline timeline.json --assignment-request request.json --output result.json
```

The output retains the full validated timeline, its hash, supplied activities or
snapshot instant, release/source pins and exact component ledger. Rational hours
and amounts serialize as strings such as `"1/3"`; parse them with `Fraction`
when exact arithmetic is needed. Output creation is exclusive and never replaces
an existing file. Unknown modes/fields, naive snapshot times and invalid inputs
fail before a new output is created. Assignment requests cannot be combined with
`--release`, `--snapshot`, `--activity` or an external `--timezone`.

For scenario calls, validate with
`TypeAdapter(AssignmentRequest).validate_json(request_bytes)` and invoke
`run_assignment_request(timeline, request)` from `src.assignment_requests`.
The adapter revalidates unchecked copies and delegates directly to the same
snapshot/activity functions used by the CLI. It introduces no default prices,
probabilities, promotion decisions, worker eligibility or uncertainty model.

## Compare two assignment scenarios

Supply a second request to price both scenarios through the same snapshot or
dated-activity function. The subject and selected mode must agree. Share the
timeline to compare quantities, or supply `--alternative-timeline` to compare
two declared assignment paths. To isolate a price change, pass the same request
file for both scenarios.

```sh
microcosting-healthworkforce-v2 --timeline timeline.json \
  --assignment-request request.json --compare-assignment-request request.json \
  --alternative-timeline alternative-timeline.json --output comparison.json
```

The result retains the two pinned ledgers and the exact alternative-minus-baseline
difference. Give a changed timeline or condition release a new ID. Both scenarios
may refer to the same ID when its content agrees. A conflicting ID fails before
the CLI writes a comparison. Call `compare_assignment_requests` for the same
validation and calculation in Python.
