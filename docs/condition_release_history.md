# Knowledge-dated condition releases

`ConditionHistory` stores a caller-reviewed linear series of full condition
releases for one jurisdiction, employer, classification, employment basis and
costing method.
Each edition has a unique release ID, a `known_from` date and, after the first,
the identity it supersedes. Knowledge dates must increase. These are explicit
modeller assertions; the library does not infer a decision's publication date,
worker eligibility, pay-period applicability or the current industrial instrument.

Select an edition with `history.select(knowledge_date)` and use the returned
release in the existing static or dynamic condition costing methods. Their work
date and effective-date validation remain separate from the knowledge date.
Selection returns a pin containing the release ID, knowledge date and SHA-256 of
canonical serialized release content. Preserve the pin with the result; `replay`
checks that the edition was known then and that its complete content still
matches. A changed edition must have a new release ID and must not rewrite a
previous pin. An unknown or unverified source still cannot be priced through a
condition release.

When a release has a fixed `as_known_at` date, its edition cannot be declared
known before that date. A source used by an accepted condition must have been
retrieved by the release's `as_known_at`, its edition's `known_from`, or an
assignment timeline's `as_known_on` cutoff. A recorded publication date also
cannot be later than the applicable cutoff. The checks apply to directly
constructed releases and histories, not just the candidate builder. An unknown
publication date remains unknown; retrieval is a custody record, not proof of
when the source was first published or known by someone else. An unused source
does not determine a standalone condition release's cutoff. A frozen history
also checks every verified source matching the release scope, since a separate
rule could select it later. Out-of-scope and unresolved leads cannot be
selected as applicable rule sources and do not set the history cutoff.

These are stricter admission checks: an older serialized release or history
with a later source retrieval or conflicting known publication date will now
be rejected even if its content pin is unchanged. Reconcile the evidence and
cutoff and create a new edition without rewriting the retained historical pin.
Work and entitlement dates can precede the retrieval date when a later review
and any required retrospective authority permit it. A release without a
knowledge cutoff remains undated; the work date does not supply one. A history
pin binds the release and its source registry, but does not establish when a
separately supplied rule definition was reviewed. Retain the rule's own
decision evidence and use an explicit release cutoff for combined calculations.
Retrospective conditions require reviewed entitlement
intervals, a matching release knowledge date and source scope and hash checks.
They do not establish legal entitlement or payment timing. A release with neither
new field retains its original canonical pin hash. Releases using the new
fields include them in the hash, so changing reviewed knowledge or retrospective
authority changes the pin.

The same publication and retrieval checks apply to separately sourced rules
and quotations when their calculation declares a knowledge cutoff. A
retrospective authority's source must also have been published by its asserted
`known_from` date, when that publication date is recorded; its held copy must
have been retrieved by the later review cutoff. A historical source must cover
its authority and applicable entitlement dates, but need not remain operative
at the later review. Review subsequent instrument changes separately. Combined availability costing
checks ordinary-rate sources against the quotation's cutoff, even if the
ordinary release has no cutoff of its own. The older `CostRelease` interface
has no knowledge cutoff, so none is inferred for it.

The history is linear for one scope. Price dated work through the selected
release and apply separate payroll evidence for legal pay-period and payment
timing.

## Select or replay an edition from the CLI

Use `--history` with `--knowledge-date` to choose a reviewed edition for any
single-release costing request. Use `--replay-pin` with a saved pin to repeat
the selection against the retained history, including after an edition is
appended. Keep the work date or activity interval in the same costing request.
Include workbook origins in the reviewed edition before sealing the history.

The version 1 output records the submitted history file's SHA-256, the
`release_pin` and the usual calculation JSON under `output`. Use
`--snapshot-receipt` or `--activity-receipt` to include the request and its
fingerprint in that calculation JSON. For dated activities, also supply the
local timezone. Retain the original request and applicable rule review for
replay.

From a checkout with the v2 CLI and `jq` available, reuse the fictional
[salary release](../examples/dapane/tiered-roster-synthetic-release.json).
This example changes the annual salary from AUD 100,000 to 110,000 in a
fictional correction first known on 1 June 2026. Both editions cover the
same two hours of February work.

```sh
run_dir=$(mktemp -d)
jq -n --slurpfile original examples/dapane/tiered-roster-synthetic-release.json '
  $original[0] as $release
  | {editions: [
      {release: $release, known_from: "2026-01-01"},
      {
        release: ($release
          | .release_id = "step-one-corrected"
          | (.conditions[] | select(.kind == "salary")).value = "110000"),
        known_from: "2026-06-01",
        supersedes: $release.release_id
      }
    ]}
' > "$run_dir/history.json"
printf '%s\n' '{"as_of":"2026-02-01","hours":"2"}' > "$run_dir/work.json"

microcosting-healthworkforce-v2 --history "$run_dir/history.json" \
  --knowledge-date 2026-03-01 --snapshot-receipt "$run_dir/work.json" \
  --output "$run_dir/original.json"
microcosting-healthworkforce-v2 --history "$run_dir/history.json" \
  --knowledge-date 2026-06-01 --snapshot-receipt "$run_dir/work.json" \
  --output "$run_dir/correction.json"
jq '.release_pin' "$run_dir/original.json" > "$run_dir/pin.json"
microcosting-healthworkforce-v2 --history "$run_dir/history.json" \
  --replay-pin "$run_dir/pin.json" --snapshot-receipt "$run_dir/work.json" \
  --output "$run_dir/replay.json"
```

The original snapshot costs AUD 100. The correction costs AUD 110. Replaying
the original pin returns the original AUD 100 receipt and checks the edition's
canonical hash. Appending to the history changes the history file hash.
This scenario assumes the scope of both fictional salary editions.

## Review candidate conditions

A `ConditionCandidateSet` retains proposed typed values, their held source
hashes and unresolved gaps. A gap records the affected component, reason
and evidence, with a workbook origin when available. A `CandidateReview`
specifies the candidate SHA-256, release identity, knowledge date and one
evidenced disposition for each item.

```python
from pathlib import Path

from microcosting_healthworkforce.condition_candidates import (
    CandidateReview,
    ConditionCandidateSet,
    build_condition_subset,
)

candidates = ConditionCandidateSet.model_validate_json(
    Path("candidates.json").read_bytes()
)
review = CandidateReview.model_validate_json(Path("review.json").read_bytes())
release, pin = build_condition_subset(candidates, review)
```

The builder creates an ordinary `ConditionRelease` and `ReleasePin`. The
existing release rules check source identity, verified applicability, date
coverage and overlapping components. An explicit source publication date
must fall on or before the review's knowledge date. Keep the candidate
and review files with the pin so the admitted values and exclusions can
be reconstructed. For a correction, review a fresh candidate fingerprint
and add a new `ReleaseEdition` with its own identity and knowledge date.

Each release can contain at most one salary and one paid-hours condition on a
given date, independently of component labels. A candidate may retain
competing records for review. A release can use different bases in adjacent
periods.

Declare the appointment's work pattern on the candidate or directly on the
release, for example `"employment_basis":{"kind":"part_time","fte":"1/2"}`.
FTE is an exact fraction of the full-time ordinary-hours schedule. Supply an
FTE of one for `full_time`, a positive fraction below one for `part_time`, or
a known fraction when available for `casual`. A condition with its own basis
must match the release's basis. The candidate and release fingerprints include
the declaration, and the static and dated results retain it. Historical
inputs without an explicit basis keep their original JSON and fingerprints.

For explicitly declared changes between classifications, use the separate
[assignment timeline costing API](assignment_costing.md). It composes independently
scoped condition releases with dated decision evidence and supports changes
in employment basis under the same classification.

## Published wage candidates

The successor bundle includes the reviewed national wage file when it is
present under the source root. Use `--wage-candidates` to select a reviewed
JSON file inside that root, including a file with both national and state
rows. `data.published_wages` carries the selected file's exact SHA-256,
candidate status and source-linked rows. Each row retains its published
year, fortnight, week or hour amounts as independent decimal strings.

### Import a private wage table

The installed package can import a caller-prepared UTF-8 CSV from one held
primary source. Required columns are `candidate_id`, `classification`,
`citation`, `trigger_on` and `date_basis`; include at least one of `year`,
`fortnight`, `week` or `hour`. `last_published_day` is optional. Dates are ISO
dates, and amounts are decimal strings without currency symbols or thousands
separators. Blank amount cells stay absent. Use separate rows when two amounts
have the same unit but different bases, such as ordinary and casual hourly pay.

```sh
python -m microcosting_healthworkforce.wage_csv \
  --input /private/wages.csv --sources /private/sources.json \
  --source-id example-source --source-file /private/source.pdf \
  --output /private/wage-candidates.json
shasum -a 256 /private/wages.csv /private/sources.json \
  /private/source.pdf /private/wage-candidates.json
```

The source registry must identify a held primary edition whose SHA-256 matches
the supplied file. The command validates all rows and writes a new candidate
file without replacing an existing file. It retains exact printed values; it
does not validate the transcription, interpret an agreement, choose a payroll
date or accept a rate. Retain the source, CSV, hashes and review evidence in
their authorised location, and check redistribution rights before sharing
either the source or derived data.

To link many rows to one reviewed hours clause, add
`--ordinary-hours /private/hours.json` to the import command. The JSON file
must contain the lowercase SHA-256 digests of the exact source and CSV bytes
and a nonempty array of hours rules. Replace the placeholders and use your
own citations, identifiers and reviewed terms. This example is fictional.

```json
{
  "source_sha256": "<source digest>",
  "csv_sha256": "<CSV digest>",
  "ordinary_hours": [{
    "source_id": "example-source",
    "wage_candidate_ids": ["grade-a-1", "grade-a-2"],
    "citation": "Example hours and salary clause",
    "scope": "Full-time ordinary hours for these rows only",
    "basis": "full_time_ordinary",
    "minutes_per_week": 2280,
    "fortnightly_share": "12/313"
  }]
}
```

Use an exact quoted fraction when the source provides a fixed fortnightly
share of annual salary. Omit the share for hours alone. A share requires
annual amounts and full-time ordinary hours. Link a row at most once and
only within its source. Unlisted rows inherit nothing. File changes require
a fresh review. Retain the hours file and its digest alongside the inputs.
The salary calculation separately checks the selected conversion against
linked full-time terms. The import leaves all rows as candidates.

The successor command reads selected candidate files within its supplied
source root. For private material, use a private extracted source distribution
containing the matching registry and candidate; retain it outside the public
checkout. Supply the workbook and configuration inputs separately as described
below.

### Compare conditional wage increases

The installed `wage_increases` module calculates a declared sequence from a
caller-supplied amount **before** the first increase. Each fraction is expressed
as a decimal fraction, so `0.03` means 3%. A CPI step adds the positive
difference between the declared annual index change and the wage increase, up
to the declared cap. It adds that uplift to the original increase before
subsequent increases are compounded. The calculation retains exact rational
amounts and does not round.

For example, save this entirely fictional scenario as `scenario.json`:

```json
{
  "amount": "10000",
  "unit": "year",
  "steps": [
    {
      "effective_on": "2025-04-01",
      "increase_fraction": "0.03",
      "cpi": {"annual_change_fraction": "0.042", "cap_fraction": "0.005"}
    },
    {"effective_on": "2026-04-01", "increase_fraction": "0.025", "cpi": null}
  ]
}
```

```sh
python -m microcosting_healthworkforce.wage_increases scenario.json
```

The first result is exactly `10350`; the second is `42435/4`. The receipt
includes the request-byte SHA-256, method identifier and each unrounded step.
`cpi: null` is an
explicit declaration that no uplift applies to that step; it must not stand for
an unknown future index. The caller must select the correct index series,
baseline, eligibility, dates and source evidence. This conditional scenario is
not an accepted quote, a comparison against an award floor, a backpay payment or
proof of an employee's entitlement. Do not apply the uplift again to a salary
schedule that already includes it.

### Select a published column

With `date_basis` set to `first_full_pay_period`, the declared trigger is
the date on or after which the first full pay period must begin. Use
`first_pay_period` when the source says first pay period on or after a date
without specifying a full period. Use `calendar` for a stated table or reprint
date and cite its basis on the row.
A last published day records the stated end of the cited table. Actual
coverage and worker pay periods need their own evidence.

For a selected `PublishedWageCandidate` in `selected_wage`, the library can
copy one published column and its source citation into a candidate quote:

```python
from microcosting_healthworkforce.condition_candidates import published_wage_quote

quote = published_wage_quote(
    selected_wage,
    "fortnight",
    component="salary",
    period=(effective_from, effective_to),
    known_from=review_date,
)
```

The caller supplies a half-open interval and the knowledge date. The start
cannot precede either a calendar date or a first-full-pay-period trigger. For
the latter, use the reviewed payroll calendar to establish the actual boundary.
If a last published day is supplied, it is inclusive: the quote's exclusive
end cannot be later than the following day. A missing last day does not imply
an expiry. This conversion guard does not establish legal applicability or
validate a later modified quote. Calendar-based table dates do not themselves
establish pay applicability. No annual/period conversion is performed. Retain the
original candidate batch, its fingerprint, the appointment and date review
evidence: the quote alone does not include the candidate's classification,
trigger, last published day or date basis. The quote starts as
`candidate` and cannot be priced until explicitly accepted into a release with
the existing source, scope, hash and knowledge checks.

For `first_pay_period`, conversion also requires a `ReviewedWageStart` supplied
as `pay_period_review`. Bind it to the candidate ID and its `sha256()`; the
fingerprint includes the source ID, source SHA-256 and complete published row.
Provide the reviewed `effective_on` and `reviewed_on` dates, a nonblank
reference to the interpretation and payroll evidence, and `reviewed=True`.
The boundary cannot
precede the trigger or follow the quote start; the quote's knowledge date cannot
precede the review date. Retain this review separately
with the original candidate: the quote does not embed it. This records a caller's
review; it does not verify an award's interpretation, a payroll calendar or a
worker's entitlement. It does not automatically treat the wording as a first
full pay period.

```python
from microcosting_healthworkforce.condition_candidates import ReviewedWageStart

review = ReviewedWageStart(
    candidate_id=selected_wage.candidate_id,
    candidate_sha256=selected_wage.sha256(),
    effective_on=reviewed_boundary,
    reviewed_on=review_date,
    evidence="Reference to the retained interpretation and payroll review",
    reviewed=True,
)
quote = published_wage_quote(
    selected_wage,
    "year",
    component="award-floor",
    period=(reviewed_boundary, effective_to),
    known_from=review_date,
    pay_period_review=review,
)
```

### Select a Level 1 health professional wage

For MA000027 clause 17.1, review the Level 1 classification, the applicable
Australian Qualifications Framework (AQF) level under Schedule B and
completed years in this profession at Level 1. Supply the retained wage
batch and source registry. This fictional review places the worker in
the fourth year.

```python
from microcosting_healthworkforce.health_wages import HealthProfessionalLevelOne

review = HealthProfessionalLevelOne(
    applicable_aqf=7,
    completed_level_one_years=3,
    classified_on_30_september_2026=False,
    evidence="Fictional Schedule B and experience review",
)
selected_wage = review.select_wage(batch, registry)
```

The [retained table](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-professional-wage-evidence--19-december-2026)
gives AUD 41.19 hourly and AUD 1,565.30 weekly for this row. Keep the
review with the row. [Resolve the payroll start](#bind-a-first-full-pay-period-to-a-wage)
before using the row in a quote. Split the costing period and review
again when experience or classification changes.

Set the September flag to true for an employee already classified under
the award as a health professional on that date. Selection then stops
for Schedule J.4 review. Leave unknown cases pending. The selector
cannot establish appointment eligibility or infer a promotion from hours.

### Compare a retained health professional minimum

Use this comparison for a worker classified as a health professional
under MA000027 on 30 September 2026. Review the old level and pay point
and the new classification independently. A single old point can lead to
different bands. Refer any continuing annualised wage arrangement for
separate review under J.4.4.

Keep the clause 17 wage batch in `current`. [Import a separate batch](#import-a-private-wage-table)
for J.4.3 with both the weekly and hourly columns. For the previous
Level 2 pay point 4, use the classification `J.4.3 Level 2 pay point 4`
and ID `ma000027-j4-3-2-4-20261001`. Substitute the previous level and
point in both fields for other rows. Use the same held edition and
1 October 2026 first full pay period trigger as the translated table.
[Review both starts](#bind-a-first-full-pay-period-to-a-wage) separately
against the same calendar. Each review binds its own row fingerprint.

In this fictional J.4.1(n) example the employee is in the sixth year.
The two review objects cover a payroll boundary on 5 October.

```python
from datetime import date
from microcosting_healthworkforce.health_wages import HealthProfessionalTransition

transition = HealthProfessionalTransition(
    previous_level=2,
    previous_pay_point=4,
    translated_classification="AQF Level 9—4th – 6th year",
    employment_type="full_time",
    continuing_annualised_arrangement=False,
    evidence="Fictional September classification and translated duties",
    reviewed_on=date(2026, 12, 19),
    translated_start=current_start,
    retained_start=prior_start,
    period=(date(2026, 12, 1), date(2026, 12, 8)),
    known_from=date(2026, 12, 19),
    unit="hour",
)
result = transition.compare(current, retained, registry)
```

The [comparison](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#health-professional-retained-minimum-replay--19-december-2026)
selects AUD 43.98 per hour. `result.selected` is one candidate before
loadings and penalties. Keep both `result.translated` and
`result.retained` with `result.review`. A tie selects the translated row
once and sets `result.tied`. For a full-time weekly comparison use
`unit="week"`. Split at any change in the applicable rate or grade and
review each period. Establish actual scope and eligibility separately.

### Follow a pay point across rate changes

`published_wage_quotes` takes a complete wage batch and a half-open
interval for one source, classification and price unit. The following
example uses a held nursing table imported with `wage_csv`. The table and
the [extraction record](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nsw-nursing-and-pharmacist-salary-tables--18-december-2026)
describe the historical edition. Keep source files and payroll evidence
in the approved private location.

```python
from datetime import date
from microcosting_healthworkforce.condition_candidates import published_wage_quotes

quotes = published_wage_quotes(
    nursing_batch,
    "week",
    source_id="nsw-public-nurses-midwives-award-2025",
    classification="Registered Nurse / Midwife, 1st Year",
    sources=registry,
    component="salary",
    period=(date(2026, 6, 24), date(2026, 7, 8)),
    known_from=date(2026, 12, 18),
)
```

The first quote ends on 1 July, when the second begins. With an explicit
quarter week at AUD 1,521.10 and half week at AUD 1,566.70, the example
costs exactly AUD 1,163.625 before rounding. The caller allocates the
quantities and checks eligibility before using an accepted release.

For a pay-period table, pass `pay_period_reviews` with exactly one
`ReviewedWageStart` for each matching payroll trigger before the end
date. Include the earlier columns and any increase deferred beyond the
requested interval. Use the [payroll calendar](#bind-a-first-full-pay-period-to-a-wage)
for first-full-period rows. A fictional pharmacist fortnight starting
8 July keeps the old weekly price through 7 July, even if the printed
trigger is 1 July. A request ending on 8 July contains only the old price.

The function checks the source fingerprint, knowledge date, unique triggers,
increasing starts, interval coverage and printed units. It can only check
columns supplied in the batch. Retain the complete table, inputs and
reviews with the candidate quotes. Check successors, progression and any
change of classification separately.

### Bind a first full pay period to a wage

For a `first_full_pay_period` row, use the existing payroll calendar and
source registry to create the review before copying the rate. The example
assumes a published annual amount and a separately reviewed appointment.

```python
from microcosting_healthworkforce.condition_candidates import (
    published_wage_quote,
    review_first_full_wage_start,
)

review = review_first_full_wage_start(
    selected_wage,
    rule=reviewed_rule,
    calendar=payroll_calendar,
    sources=applicable_sources,
    reviewed_on=review_date,
)
quote = published_wage_quote(
    selected_wage,
    "year",
    component="salary",
    period=(review.effective_on, effective_to),
    known_from=review_date,
    pay_period_review=review,
)
```

The rule must match the wage classification, source ID, edition hash and
trigger. Supply the trigger at payroll-local midnight. A period starting
partway through a local day cannot be represented by this date-only quote.
The review checks the table end and the dates of publication, approval,
retrieval and any retrospective evidence. Keep the inputs with the review.
Its evidence identifies the rule and calendar and records the SHA-256 of
the resolved period's JSON, including the supplied boundaries.

Passing the review rejects a start before the resolved date, a knowledge
date before the review, or a changed candidate. Without a review, a full
period candidate keeps the original trigger-only check. A manual review
records the caller's assertion. Use the helper to resolve the calendar.
Neither route accepts the quote for pricing. Verify scope and dates over
the entire intended interval before releasing it.

The [NT nursing comparison](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-nursing-pay-date-discrepancy)
shows why the actual payroll calendar matters. Do not apply this helper to
a fixed calendar date or to ambiguous first-pay-period wording.

### Review a fortnightly salary

Use this path for a published annual salary starting in the first full
pay period. Set the reviewed rule's `rule_id` to the wage candidate ID.
Supply the whole wage batch and the applicable registry. Include the
boundary at or before the trigger and every payroll-local midnight
boundary through the **exclusive end** of the reviewed interval. End
the calendar at the next salary change or earlier. Start a new review
if the pay basis changes.

The [ACT comparison](../conductor/tracks/workforce-source-coverage_20261106/plan.md#act-fortnightly-salary-review--18-december-2026)
uses the following annual share. The 38-hour week is fictional.
Supply the full-time reference for the position even for a part-time
employee. Record the applicable provisions in the basis citation.

```python
from fractions import Fraction

from microcosting_healthworkforce.condition_candidates import (
    ConditionCandidateSet,
    FortnightlySalaryBasis,
    fortnightly_salary_candidate,
)

salary = fortnightly_salary_candidate(
    wage_batch,
    rule=reviewed_rule,
    calendar=payroll_calendar,
    sources=applicable_sources,
    basis=FortnightlySalaryBasis(
        full_time_minutes_per_week=2280,
        annual_share=Fraction(12, 313),
        citation="ACT nursing clause 12.3.1 and fictional 38-hour week",
    ),
)
intake = ConditionCandidateSet.model_validate(
    salary.model_dump() | {"conditions": (*salary.conditions, paid_hours_candidate)}
)
```

Supply a separate `paid_hours` candidate covering the same dates for
annual capacity. The salary divisor is full-time fortnight hours divided
by the annual share. Thus 76 hours cost exactly 12/313 of the salary
before any further components. Use the actual paid quantity for a shorter
shift. Keep the printed salary, calendar, rule and basis with the review.

A published full-time hours rule can specify `fortnightly_share` as
an exact fraction string for its annual salary rows. The review must
match both the published week and any stated share. When the share is
absent, supply a separately reviewed basis. No fraction is assumed.

For the [NT comparison](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-nursing-and-practitioner-salary-basis--18-december-2026),
the annual nursing rows outside schools and the Aboriginal Health
Practitioner rows use 2,280 minutes per week and `"12/313"`. Multiplying
the week by 52 gives 1,976 hours, which would overstate the cost here.
The salary divisor is exactly 5,947/3 hours. Keep any progression
threshold separate from the conversion.

[Review the combined intake](#review-candidate-conditions) before using
a snapshot or activity. The helper checks competing rows within the
supplied batch. Confirm external variations, coverage and the employer's
actual pay calendar separately. It does not award overtime or back pay.

### Use a reviewed first pay period for a salary

When the table says *first pay period* without *full*, keep the
`first_pay_period` basis. Use the same `ReviewedWageStart` as for the
[printed wage quote](#select-a-published-column). Supply the payroll decision explicitly.
A full-period calendar cannot decide this wording.

```python
from microcosting_healthworkforce.condition_candidates import CalendarSalaryRule

rule = CalendarSalaryRule(
    rule_id=selected_wage.candidate_id,
    wage_sha256=selected_wage.sha256(),
    jurisdiction="SA",
    employer=reviewed_employer,
    starts_on=review.effective_on,
    ends_on=effective_to,
    pay_period_review=review,
    citation="Reviewed payroll interval and applicable weekly hours",
    reviewed=True,
)
salary = fortnightly_salary_candidate(
    wage_batch, rule=rule, sources=applicable_sources, basis=reviewed_basis
)
```

Use the actual employer and a separately reviewed salary basis. The review
must identify the exact published row, including the edition. Its boundary
must fall on or after the printed trigger and no later than the interval
start. Keep the review with the source and record a reference in
`evidence`. The condition carries the review date. The release knowledge
date must include it. As with a fixed start, stop at the exclusive end and
check subsequent changes before extending the interval.

For the [SA interim award comparison](../conductor/tracks/workforce-source-coverage_20261106/plan.md#sa-interim-award-and-reviewed-pay-periods--18-december-2026),
clause 1.5.9 gives an ordinary hourly calculation where no exception
applies. Multiplying the annual amount by 6/313 and dividing by weekly
hours is equivalent to a fortnightly share of `Fraction(12, 313)` divided
by twice those hours. Use 2,250 minutes for 37.5 hours or 2,280 for 38
only after checking the appointment. An award minimum alone cannot select
the applicable agreement or prove an employee's rate.

### Select an NT nursing rate

For re-entry training use the listed annual amount. Applying 75% again
would discount an already reduced salary. Verify the supervised program
and its dates. Check advanced practice and the applicable year separately.

For an undergraduate, choose the correct year and employment basis from
the [student undertaking](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-training-advanced-practice-and-undergraduate-rates--18-december-2026).
Table 2 gives fixed-period annual amounts with explicit calendar dates.
Table 3 gives casual hourly amounts including the 22% loading. Use
`published_wage_quote` with `"hour"` for the casual column. For example,
two ordinary hours at the third-year rate on 15 August 2024 cost
AUD 75.72 before any separately reviewed components. Do not add another
loading or use that inclusive figure to calculate penalties. Establish
the actual scope and date coverage before accepting a quote.

### Start a salary on a fixed date

Use `CalendarSalaryRule` with the same `fortnightly_salary_candidate`
function when a salary column takes effect on a stated date. Retain the
whole batch. Bind the review to the printed row using its ID and hash.
The start is inclusive and the end exclusive. The salary uses a fixed
share per fortnight even when the dated interval covers part of a pay
period. Supply paid hours separately, as above.

If the interval extends past the next first-full-period trigger, supply
the next row's reviewed rule and complete calendar. The old salary can
continue only until the resolved increase. For example, given a fixed
row, its retrospective authority and a subsequent reviewed increase:

```python
from microcosting_healthworkforce.condition_candidates import CalendarSalaryRule

fixed = CalendarSalaryRule(
    rule_id=row.candidate_id,
    wage_sha256=row.sha256(),
    jurisdiction=increase.jurisdiction,
    employer=increase.employer,
    starts_on=row.trigger_on,
    ends_on=change_date,
    citation=row.citation,
    retrospective=authority,
    next_rule=increase,
    reviewed=True,
)
earlier = fortnightly_salary_candidate(
    wage_batch,
    rule=fixed,
    calendar=payroll_calendar,
    sources=applicable_sources,
    basis=conversion,
)
```

Omit both `next_rule` and `calendar` when the interval ends by the
next trigger. Service before the source became operative requires
reviewed retrospective coverage and a matching release knowledge date.
A fixed column cannot use the financial-year weekday conversion.
See the [NT nursing comparison](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#fixed-salary-dates-and-the-next-increase--18-december-2026)
for an example of pricing across the change.

### Use a financial-year weekday count

For a [Tasmanian ambulance salary](../conductor/tracks/workforce-source-coverage_20261106/plan.md#tasmanian-ambulance-salary-divisor--18-december-2026),
use the [fortnightly salary steps](#review-a-fortnightly-salary) with
`annual_share="ten_weekdays"` and `sources=(award,)` on
`FortnightlySalaryBasis`. Build `award` as a `PayrollDivisorEvidence`
from `microcosting_healthworkforce.conditions` with the held award's
`source_id`, `source_sha256` and clause citation. The agreement still
supplies the annual salary. Include both records in the registry.

Count every Monday through Friday from 1 July to 30 June. Each complete
fortnight receives ten days' share of the annual salary. When 1 July
is a payroll boundary, review each returned salary condition separately
and keep the original weekday counts in the citations. If a fortnight
straddles 1 July, the helper stops for a separate review of that period.
Check the paid hours and employment basis independently.

### Review a calendar allowance for a snapshot or dated events

Use `published_allowance_quote` for a duty or measured unit with a printed
calendar date. Supply the exact allowance ID, the reviewed interval and
the source registry for the grid. For example, with a private candidate
grid and its held primary edition, quote one day of a schedule as follows.

```python
from datetime import date

from microcosting_healthworkforce.condition_candidates import published_allowance_quote

quote = published_allowance_quote(
    grid,
    "overtime-meal",
    period=(date(2026, 4, 9), date(2026, 4, 10)),
    known_from=date(2026, 12, 18),
    sources=registry,
)
```

The end date is exclusive. The interval must fit one priced
column. Split a request at a rate change and keep each quote with its own
quantities. The helper rejects comparison columns and annual amounts.
It preserves the printed denominator. A `night`, a
single `day_or_night` duty and a `day_and_night` duty covering 24 hours
are distinct units. Do not convert between them or add alternative rates.

For a *first full pay period* column, supply the rule and the complete
calendar used to determine that interval. Set `rule.rule_id` to the
allowance ID and use the printed trigger at payroll-local midnight.
For example, after reviewing a fictional pay period from 1 to 15 June
and a price per week, quote its first week as follows.

```python
quote = published_allowance_quote(
    grid,
    rule.rule_id,
    period=(date(2026, 6, 1), date(2026, 6, 8)),
    known_from=date(2026, 12, 18),
    sources=registry,
    first_full=(rule, calendar),
)
```

Both payroll boundaries must be local midnights. The quote must fit
inside the first complete period and stop by the next printed trigger.
Keep the grid, rule and calendar with the quote. Its citation identifies
the grid and resolved period by digest. Supply the number of eligible
weeks separately. This step cannot determine eligibility or prorate a week.

When a source says *first pay period* and leaves out *full*, retain
`first_pay_period`. Check the payroll evidence for that appointment
before quoting a duty or measured unit. For example, a fictional
fortnight starting on 7 July could use this review.

```python
from microcosting_healthworkforce.condition_candidates import ReviewedAllowanceStart

review = ReviewedAllowanceStart(
    candidate_id="on-call-night",
    candidate_sha256=grid.sha256(),
    trigger_on=date(2022, 7, 1),
    effective_on=date(2022, 7, 7),
    reviewed_on=date(2026, 12, 18),
    evidence="Fictional roster and payroll start for this example",
    reviewed=True,
)
quote = published_allowance_quote(
    grid,
    review.candidate_id,
    period=(review.effective_on, date(2022, 7, 21)),
    known_from=review.reviewed_on,
    sources=registry,
    pay_period_review=review,
)
```

Keep the review with the grid. The quote cites the effective date and a
digest of the review. Changing the grid, allowance ID or printed trigger
requires a fresh review. A quote cannot start before the reviewed date
or span the next trigger. Calendar columns take no review. The result
remains a candidate pending separate coverage and eligibility checks.

For measured expenses or work, use `per_unit` with the unit printed in
the schedule. Enter kilometres as `km`. Supply a separate quantity for
each applicable price. A travel `meal` and an overtime `break` require
different evidence, as do an `accommodation_night` and a duty `night`.
Use `hour`, `day`, `week`, `fortnight` or `shift` without converting the
duration. A price per fortnight differs from a yearly sum paid fortnightly.
Keep counts per `body` and per `post_mortem` separate. Leave caps and
eligibility thresholds out of unit quotes.

The quote remains a candidate. Retain the grid and any open conditions.
Check the governing agreement, appointment, dates, approvals and any
overlap with other payments before accepting a quote in a scoped
`UnitQuoteRelease`. Use the existing units CLI with `snapshot` for one date
or `events` for dated quantities. It prices the supplied quantities only.
[Source and period checks](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-allowance-determination-and-nursing-rates--18-december-2026)

### Keep weekly conditions separate from unit prices

Use one `PublishedAllowanceRate` per printed row with its own
`allowance_id`. Preserve `hour_or_part`, `24_hours_or_part` and
`occasion` as distinct units with a `per_unit` payment basis.
For a reviewed on-call block of 25 elapsed hours, for example,
the [on-call calculation](unit_quote_cli.md#health-industry-on-call-allowance)
can identify two started blocks. A direct unit quote takes the
supplied count and does no rounding or day selection.

A `week` row can carry a `per_unit` price or a `minimum`, `maximum`
or `deduction` condition. Only the price can be selected directly.
For example, keep the per-shift price for a uniform and the weekly
maximum under different IDs. Adding both would overstate the cost.
Apply the [weekly calculation](unit_quote_cli.md#health-industry-weekly-allowances)
with separately reviewed activity and limit quotes. The importer
does not pair rows by name, subtract board charges or decide
eligibility. Keep private schedules outside the repository.
See the [Schedule D comparison](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#health-industry-schedule-d-import--19-december-2026).

### Check progression and a weekly qualification allowance

Use `price_progression_week` when you have reviewed a service-year
barrier and a separate weekly allowance. Supply the wage quote IDs
for the chosen classification, the proposed year in the request and,
when required, the year of the rate actually in receipt. The allowance
must have its own quote ID, distinct from every wage in the mapping.

```python
from microcosting_healthworkforce.qualification_progression import (
    WeeklyQualificationAllowance,
    price_progression_week,
)

allowance = WeeklyQualificationAllowance(
    quote_id="training-supplement",
    accepted_codes=frozenset({"fictional-training"}),
    minimum_year_in_receipt=4,
    year_in_receipt=3,
)
decision, result = price_progression_week(
    release,
    barrier,
    request,
    {3: "step-three", 4: "step-four"},
    allowance=allowance,
)
```

In this fictional example a qualifying request for year four can
advance while the rate in receipt is still year three. The result
prices one week at the proposed step and omits the supplement.
`decision.allowance_year_met` is false. Check
`decision.allowance_qualification_met` separately. Both properties
return `None` if the caller supplied no allowance rule. A rule with no
minimum year passes the year check. A missing required year or a blocked
advance raises an error. Keep the decision with the result to retain
the allowance terms even when no allowance line was priced.

### When a printed allowance has no verified unit

Set `unit` to `"unresolved"` and `payment_basis` to `"review_required"`
on the published row. Keep the citation and amounts. The candidate export
retains the evidence and blocks direct quotes. Calendar selection needs
a dated example for the particular amount.
Payment every fortnight does not identify the period covered by a table
amount. Check the exact column before assigning a unit.

For example, the [Queensland C42 editions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#historical-queensland-development-table--18-december-2026)
illustrate 30.4 ordinary hours out of 76. Divide the stated part-time
annual amount by each trial divisor and round half up to cents only for
comparison with the printed fortnightly figure.

| Example | Part-time annual | Printed fortnightly | Matches among 26, 313/12 and 26.089 |
| --- | ---: | ---: | --- |
| 2017, repeated in two editions | $662.00 | $25.37 | 26.089 |
| 2021 | $712.40 | $27.31 | 313/12 and 26.089 |
| 2023 | $790.00 | $30.38 | 26 |

For annual amount `A` and displayed fortnightly amount `F`, a positive
divisor must be greater than `A / (F + 0.005)` and at most
`A / (F - 0.005)`. These intervals have no common value. Retain the
published examples and obtain the dated payroll rule before costing.

### A dated annual example for one allowance

Keep the original row and add `annual_example` only where a worked
calculation supports an annual amount for a specific date. For example,
the [June 2022 C42 calculation](../conductor/tracks/workforce-source-coverage_20261106/plan.md#dated-queensland-allowance-evidence--19-december-2026)
supports one column of the HPDO3 row for other eligible employees.
Use this object as the value of `annual_example` on that row.

```json
{
  "allowance_id": "qld-hpdo3-pda-other",
  "citation": "June 2022 C42, section 1.3, p. 3, part-time calculation for 17 October 2021. Section 1.1, p. 2, other employees and fortnightly payment.",
  "full_time_hours": "76",
  "ordinary_hours": "30.4",
  "part_time_annual_aud": "712.40",
  "payment_basis": "fortnightly",
  "source_id": "qld-health-c42-2022-06",
  "source_sha256": "9ae346adba27b152b25158325147ead33b6bbf32c4f46bc495e1e17e77ee8e12",
  "trigger_on": "2021-10-17"
}
```

The row ID and date identify the amount. Check the proportion exactly
before rounding. Here $1,781 × 30.4 / 76 gives $712.40 per year. Keep
the full-time amount on the condition so that the periodic calculator
applies the hours once. Both the agreement and the policy must cover
the requested employment and period. Check their hashes and knowledge
dates when reviewing the release.

Use the calendar selector below. A different column, a comparison
column or a period spanning a change cannot use the example. The
example supplies neither eligibility nor a pay-period divisor. Direct
unit quotes remain unavailable.

### Select an annual allowance by calendar date

Use `calendar_allowance_candidate` for a published annual amount paid
fortnightly when a calendar date selects the rate. Supply an exact row
and a half-open interval within one column. The source must cover the
jurisdiction, employer and classification throughout the interval.

```python
from microcosting_healthworkforce.condition_candidates import (
    calendar_allowance_candidate,
)

intake = calendar_allowance_candidate(
    grid,
    allowance_id,
    period=(starts_on, ends_on),
    scope=(jurisdiction, employer, classification),
    sources=applicable_sources,
)
```

The condition uses the row ID for its component and keeps the full
annual amount. The intake retains the grid fingerprint and all open
questions. Review the intake before using the
[periodic calculator](periodic_allowance.md). A comparison column,
lump sum or missing source coverage stops selection. For a first full
pay period use the calendar and rule below.

If a rate changes during a fortnight, select and review each side
separately. Pass both releases and their allocated hours to
`cost_periodic_allowance_across_releases`. Keep the full period's
denominators and account for each hour once. Avoid adding the same
allowance to both a salary quote and a separate payment.

### Review the first fortnight of an annual allowance

Use this helper when a published annual amount is paid fortnightly and
starts in the first full pay period on or after a stated date. Check the
appointment against the row's scope. Set the reviewed rule's `rule_id` to
the exact `allowance_id`, cite that review and use the printed trigger at
payroll-local midnight. Supply the same source ID and SHA-256 as the grid.

```python
from microcosting_healthworkforce.condition_candidates import (
    first_full_allowance_candidate,
)

intake = first_full_allowance_candidate(
    grid,
    component="professional_development",
    rule=reviewed_rule,
    calendar=payroll_calendar,
    sources=applicable_sources,
)
```

The result contains one candidate for the first complete local fortnight
and keeps all the grid's unresolved questions. It rejects comparison
columns, lump sums, unsupported dates and a rate superseded during that
fortnight. Retain the grid, rule and calendar with the intake. The grid
and resolved period fingerprints bind the review to these inputs.

Follow the [candidate review](#review-candidate-conditions) for this intake.
Release validation checks source coverage through the last included day.
Only after acceptance can `cost_periodic_allowance` allocate the annual
amount using the supplied hours, accrual, payment factors and divisor.
Never count the same allowance in both an hourly price and a separate
payment. Later periods require their own effective-date evidence.

### Other published conditions

The optional `ordinary_hours` section records exact minutes per week and
links each cited basis to wage rows from the same source edition. Several
rows can share one basis. Higher-education PACCT and other day workers
retain their separate hours. The academic reference is explicitly for
the National Employment Standards. Use reviewed appointment and roster
evidence for paid hours. Productive capacity uses observed time or an
explicitly declared modelling assumption.

The optional `leave_loading` section links each award's fraction, pay
basis, comparisons and caps to its wage rows. A benchmark cap retains
the required earnings series and timing. A reviewed leave exposure
supplies the applicable benchmark amount, cap consumption, pay basis
and penalty amounts for pricing.
[Leave-loading calculation](leave_pricing.md#compare-capped-loading-with-penalties)

The optional `superannuation` section links the held award clauses to
their wage rows and binds one shared ATO schedule. It preserves dated
earnings bases and cap windows, alongside any separately stated leave,
absence and legacy tertiary contribution provisions.
[General super guarantee pricing](period_contributions.md#price-the-australian-general-super-guarantee)

The optional `overtime` section maps wage rows and local day types to four
reusable rate profiles. Each link preserves the award clause and its minimum
or ordinary hourly pay basis. For example, PACCT uses the three-hour first
tier on weekdays and Saturdays. The named ambulance classification uses the
two-hour weekday tier and a flat Saturday rate.

For a reviewed full-time case, confirm the relevant clause, the local day
type, the hourly basis and the complete eligible overtime history. Use the
profile's tiers as an input to `TieredOvertimeRule` and the existing roster
pricing interface. The first threshold is zero because the profile prices
hours that already qualify. Apply the profile only to its reviewed local
interval with the appropriate prior eligible hours. Missing day entries
require source and applicability review. The award map does not determine
public holidays, ordinary-hour thresholds or interactions with recall,
breaks, allowances and other penalties.
[Tiered roster pricing](condition_snapshot_cli.md#roster-overtime)

The optional `on_call` section keeps the printed amount or fraction,
its payable unit or salary base, and the clause for each context. The
published first-full-pay-period trigger is recorded for the fixed amounts.
The senior doctor provision retains its own held source and all-purpose
salary basis separately from the resident wage row.

The optional `progression` section keeps the next named pay point, its
printed currency columns and any stated hours or continuous-service
threshold. Some classifications instead depend on qualifications and years
of professional experience. Review the applicable basis and any retained
minimum, then supply the actual payroll change date before choosing the
next quote.

### Check credited hours for a pay point

Use `check_credited_progression` to find the first date a reviewed
part-time or casual history reaches the selected row's published
hours threshold. The history must identify the wage candidate in
`pay_point` and contain one total per credited day. Keep the appointment
and source review with the history. The function checks the entire
history against the knowledge date, including days after the crossing.

This example uses the [published medical row](../conductor/reviews/workforce-national-award-source-rates.json),
the [source registry](../conductor/reviews/workforce-national-award-sources.json)
and fictional credits. The history contains 227 days at eight hours and
one last day at eight hours. The final day is 16 November 2026.

```python
from datetime import date
from microcosting_healthworkforce.condition_candidates import check_credited_progression

check = check_credited_progression(
    batch,
    registry,
    history,
    wage_candidate_id="ma000031-resident-medical-practitioner-1-20260701",
    as_known_on=date(2026, 12, 19),
)
```

Here `check.reached_on` is 16 November. Reduce the last credit to 7.99
hours and it returns `None`. A missing threshold, a history for another
point or an incomplete record raises an error. Review `check.term` and
[the applicable clause](../conductor/tracks/workforce-source-coverage_20261106/plan.md#credited-progression-evidence--19-december-2026)
before applying a change. The calculation leaves skills, annual
movement, eligibility and the operative pay date for separate review.

The corrected MA000027 health-professional candidate uses the 1 October 2026
first-full-period trigger and a new candidate identity. Previously generated
bundles retain their original input hash and must be re-created from the
corrected source file when the corrected reference is needed; they are not
silently replaced.
[National allowance and progression qualification](../conductor/reviews/workforce-package-qualification-20261202.md#national-award-on-call-quote-qualification)

Resolve the actual legal employer, classification and pay calendar before
reviewing a quote or condition for admission. Keep the candidate and the
reviewed release as separate artifacts.
[Held award wage rows](../conductor/reviews/workforce-national-award-source-rates.json)

## Compare engagement length and paid time

The optional `engagements` section of a published wage batch records
[conditional minima](../conductor/tracks/workforce-source-coverage_20261106/plan.md#national-award-engagement-evidence--18-december-2026).
Select the wage ID and review the employment type, clause and context
before choosing a case. For example, compare a fictional two-hour
weekday shift with one credited hour for a casual resident who meets
both the shiftworker and attendance conditions.

```python
from pathlib import Path
from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates

source = Path("conductor/reviews/workforce-national-award-source-rates.json")
batch = PublishedWageCandidates.model_validate_json(source.read_bytes())
wage = "ma000031-resident-medical-practitioner-1-20260701"
terms = next(row for row in batch.engagements if wage in row.wage_candidate_ids)
case = terms.cases["casual_weekday_shift"]
gap = case.shortfall_minutes(duration=120, paid=60)
assert gap.duration == 360
assert gap.payment == 60
```

The shift falls six hours short of the selected eight-hour duration.
The two-hour payment comparison shows one hour missing. Never add the
two gaps. Supply whole minutes for the stated `duration_basis` and
the time already credited for the same occasion. Omit a measure if
the case gives no minimum for it. A result of `None` leaves that
question open. Zero means the supplied minutes meet the threshold.

Keep `casual_weekday_loading` separate from these time checks. Read
`loading_basis` before using a rate and avoid adding a loading to a
table that already includes it. Review exclusions, penalties and
ordinary hourly inclusions separately. For an eligible payment, the
[minimum engagement calculation](costing_v2_foundation.md#explicit-minimum-engagement)
uses a reviewed release and an explicit selection of components.

## Freeze the successor candidate

Run the installed Python 3.15.2 package with the reviewed source checkout and
the retained original workbook. The checkout supplies the three original
configurations in `data/` and the files declared by the source coverage manifest.
The source distribution includes those configuration files and review metadata;
the original workbook remains a separate input.

```sh
/path/to/installed/bin/python -m microcosting_healthworkforce.successor_bundle \
  --root "/path/to/reviewed-source" \
  --workbook "/path/to/retained-workbook.xlsx" \
  --output "/private/path/workforce-successor-candidate.json"
shasum -a 256 "/private/path/workforce-successor-candidate.json"
```

Add `--development-crosswalk` to review all 25 professional development
inputs in `Labour - Prices`. In `data.development_crosswalk`, use `sheet`
and `cell` to identify a row. The data hash covers the personnel label,
workbook input, reference, comparison, evidence needs and source hashes.
Costing defaults, workbook results and the uncertainty model stay unchanged.
For the five pathologist rows the difference is workbook minus reference
in AUD per year.

| Cell | Workbook AUD | Reference AUD | Basis and qualification |
| --- | ---: | ---: | --- |
| R8 VIC | 29,000.16 | 29,000.16 | [Full-time reimbursement limit](https://amavic.com.au/media/rppjzdei/amavic_medical-specialists-enterprise-agreement-2022-2026.pdf#page=133) from the March 2022 column, subject to [approved expenses](https://amavic.com.au/media/rppjzdei/amavic_medical-specialists-enterprise-agreement-2022-2026.pdf#page=65) |
| R14 SA | 26,000 | 22,000 | [Annual expense cap](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=29) for a non-casual consultant with at least five nominal half days per week, including any applicable FBT |
| R20 NSW | 38,000 | 38,000 | [Full-time Level 1 study funding for 2022/23](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/IB2022_037.pdf#page=2) requires the [private-practice arrangement](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/PD2019_043.pdf#page=15) to be established separately from salary grade |
| R26 QLD | 21,500 | 21,500 | Fortnightly allowance for eligible officers under [MOCA5](https://www.qirc.qld.gov.au/sites/default/files/2020_cb43.pdf#page=22) and [MOCA6](https://www.qirc.qld.gov.au/sites/default/files/2023-06/2023_cb53.pdf#page=33), counted once |
| R32 WA | 28,909 | 28,909 | [Arrangement A allowance](#registered-wa-agreement-and-queensland-role-checks) in both the registered and varied texts, counted once |

The SA workbook exceeds this annual cap by AUD 4,000. A smaller appointment
has a lower cap. A two-year balance requires its own evidence. The basis
for AUD 26,000 remains unresolved. The Queensland workbook cites an award.
The agreements supply independent comparisons. MOCA6 lists a July 2022
rate and [took effect in June 2023](https://www.qirc.qld.gov.au/sites/default/files/2023-06/2023_cb53.pdf#page=1).
Verify the appointment, instrument, dates and any retrospective adjustment
before selecting a rate. An amount match alone establishes neither an
expense nor an entitlement for the original worker.

The other 20 rows have no comparable annual reference. Their
`difference_aud` and `reference_unit` are null.

- R22–R25 each record AUD 1,826. The `same_number` result identifies a
  [Queensland allowance table](https://www.qirc.qld.gov.au/sites/default/files/2020_cb55.pdf#page=25)
  entry from 17 April 2022. Confirm the original annual basis, appointment,
  C42 category, hours, service and protected amount. The
  [payment rules](https://www.qirc.qld.gov.au/sites/default/files/2020_cb55.pdf#page=26)
  specify fortnightly payment. A [medical laboratory technician](https://www.qirc.qld.gov.au/sites/default/files/2020_cb55.pdf#page=55)
  and a [laboratory assistant](https://www.qirc.qld.gov.au/sites/default/files/2020_cb55.pdf#page=73)
  can fall under different provisions. Establish eligibility for each role
  separately, including administration and bioinformatics. See the
  [historical cohort review](../conductor/reviews/qld-hpdo-current-chain-20261107.md#historical-workbook-technical-assistant-row).
- The 16 other cells record zero. Their `unassessed` result retains that
  input with a null reference. The workbook alone cannot tell us whether
  the worker was ineligible, received nothing or lacked a recorded amount.
  The [dated evidence](../conductor/tracks/workforce-source-coverage_20261106/plan.md#development-conditions-behind-recorded-zeros--18-december-2026)
  identifies what to check for each role. A file match does not establish
  that the employee received an allowance.

### South Australian salaried development

For R10–R13, first check the appointment, relevant duties, dates and
[2021 agreement, clauses 21–22](https://www.saet.sa.gov.au/app/uploads/2021/12/SA-Public-Sector-EA-Salaried-2021-ET-21-05787.pdf#page=25).
Keep the four recorded zeros. A development application alone establishes
neither a paid day nor an annual allowance. For R11, review scientist
study leave separately and account for the same hours only once.

An approved claim can include `sa_salaried_2021`. Use the same claim
with [either assignment mode](assignment_costing.md#expenses-for-a-single-assignment).
For example, the following fictional clause 21 review supports an approved
`eligible_amount` of AUD 75.25 on a mixed invoice.

```json
{
  "clause": "21",
  "qualification_basis": "Fictional covered professional classification",
  "compulsory_registration": "Fictional mandatory accreditation activity",
  "agency_requirement": "Fictional agency requirement for the duties",
  "completion": "Fictional completion certificate",
  "registration_status": "active",
  "incurred": "110",
  "during_duties": "87.25",
  "part_approval": "Fictional agency approval for the covered share"
}
```

Check the listed classification or essential qualification, the recognised
body's requirement and the agency's explicit requirement. Record successful
completion and current registration or accreditation. Use `cleared` only
after a potentially disqualifying process ends without an adverse finding.
Withhold lost, pending or adverse cases. The approved reasonable amount
cannot exceed the share incurred during covered duties. A mixed charge
requires agency agreement. Exclude wholly earlier costs.

For a direction to miss an event under [clause 22.4](https://www.saet.sa.gov.au/app/uploads/2021/12/SA-Public-Sector-EA-Salaried-2021-ET-21-05787.pdf#page=27),
use this alternative for each original item. Enter the incurred amount
in full as `eligible_amount`. Valid items are `travel`, `accommodation`
and `conference_fee`. Keep membership requests and unapproved applications
separate. A withdrawal creates no attendance hours.

```json
{
  "clause": "22.4",
  "item": "travel",
  "incurred_in_request": "70.25",
  "participation_approval": "Fictional approved event",
  "agreed_contribution": "Fictional agreed employee contribution",
  "employer_direction": "Fictional instruction to cancel",
  "request_evidence": "Fictional travel item in the original request"
}
```

The ledger rejects a cap that would reduce a reviewed SA amount or a
currency other than AUD. Assignment costing requires a priced SA state.
The caller verifies the documents and the connection to that assignment.
Claims without this optional review keep their existing format.

For approved qualifying attendance, `sa_development_leave_balance` in
`leave_pricing` subtracts days used in the reviewed two years from five.
Additional leave needs a separate decision. `sa_development_travel_balance`
takes prior use in the reviewed year and three road distances including
ferries. Measure `headquarters_km` from Adelaide GPO and both necessary
travel routes from headquarters. The one-day tier requires headquarters
and `safest_direct_km` both above 100 km. The two-day tier requires
headquarters and `safest_km` both above 200 km. Use the higher qualifying
tier once and subtract prior use, with a minimum result of zero.
Convert only approved time taken to rostered hours. Keep those hours
separate from cash expenses and avoid adding salary twice.

### Review development leave in hours

For a health professional confirmed under [PACTS 2020 clause 48.1](https://downloads.wairc.wa.gov.au/agreements/wah028.pdf#page=124)
or [PACTS 2022 clause 51.1](https://downloads.wairc.wa.gov.au/agreements/wah036.pdf#page=118),
start with the previous closing balance. Credit 16 hours once at the
start of the year, cap the opening balance at 32 hours, then subtract
approved use to date. This calculation prorates the credit and cap by
the same constant employment fraction. Check a change in fraction or
protected conditions separately. A change of agreement within the year
does not itself trigger a second credit.

```python
from fractions import Fraction
from microcosting_healthworkforce.leave_pricing import wa_pacts_development_balance

remaining = wa_pacts_development_balance(
    carried_hours=Fraction(12),
    used_hours=Fraction(11, 2),
    employment_fraction=Fraction(1, 2),
)
assert remaining == Fraction(21, 2)
```

Enter total use for the year, excluding travel. Value only the approved
hours taken, if needed, without adding a second salary cost. Keep the
unused balance in hours. Other employees have a separate discretionary
route under clause 48.2 or 51.2.

### Registered WA agreement and Queensland role checks

For WA row 32 the [registered agreement](https://healthywa.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2022-PSAAG-052022.pdf#page=1)
includes the registration order dated 2 September 2022. The July 2022 column
is a table label. Establish the applicable appointment and pay period before
using it. The [March 2024 variation](https://downloads.wairc.wa.gov.au/agreements/wah033.pdf#page=1)
has a separate fingerprint. Both copies support these comparisons.

| Workbook cell | Value | Registered PDF page | Varied PDF page |
| --- | ---: | ---: | ---: |
| K32, average ordinary hours per week | 40 | 23 | 25 |
| V32, consultant year 1, AUD/year | 297,757 | 77 | 79 |
| X32, consultant year 9, AUD/year | 386,515 | 77 | 79 |
| R32, professional development, AUD/year | 28,909 | 36 | 38 |

Check the employer, consultant grade, fraction and any alternative terms.
[Clause 27(13)](https://healthywa.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2022-PSAAG-052022.pdf#page=31)
addresses a verified absence of either election. An incomplete study file
leaves that fact unknown. For an eligible Arrangement A case, clause 30(6)
sets pro rata fortnightly payments from the first pay period on or after
the stated date. Count the allowance once across both editions. Review
overlapping funding and the separate Arrangement B provisions before
assigning a cost. The historical filename alone cannot identify the file
used in the study.

For R22–R25, the [HPDO3 table and conditions](https://www.qirc.qld.gov.au/sites/default/files/2020_cb55.pdf#page=25)
require separate evidence of stream, appointment, C42 category, hours,
service and any protected amount. Check the technician's duties against the
laboratory and assistant streams. Check the scientist's HP2–3 entry against
the appointment. Administration and bioinformatics have no grade in these
rows. Each needs its own classification evidence. The four equal inputs
remain numeric comparisons only.

### Historical wage candidates

Add `--wage-candidates conductor/reviews/workforce-historical-wage-source-rates.json`
to select the historical reference set for NSW, Queensland, South Australia,
Victoria and Western Australia. The file is included in the source distribution.
To freeze several reviewed files in one candidate, repeat the corresponding
option. Supply the national file explicitly if it is needed with another wage
file. The default national file is selected when no wage option is supplied.

```sh
/path/to/installed/bin/python -m microcosting_healthworkforce.successor_bundle \
  --root "/path/to/reviewed-source" \
  --workbook "/path/to/retained-workbook.xlsx" \
  --wage-candidates conductor/reviews/workforce-national-award-source-rates.json \
  --wage-candidates conductor/reviews/workforce-historical-wage-source-rates.json \
  --allowance-candidates conductor/reviews/workforce-qld-hpdo-development-source-rates.json \
  --allowance-candidates conductor/reviews/workforce-nt-medical-allowance-source-rates.json \
  --output "/private/path/combined-candidate.json"
```

A single selected file retains `published_wages` or `published_allowances`
and its existing output. Multiple wage files use `published_wage_batches`.
Multiple allowance files use `published_allowance_batches`. Each list preserves
the supplied order, each file's content fingerprint and source-linked conditions.
The same source and candidate identity cannot occur in two batches. Two sources
may use the same identity because their records remain in separate batches.
The output is a candidate. Select and review the applicable conditions before
costing. [Historical wage qualification](../conductor/reviews/workforce-package-qualification-20261202.md#five-state-historical-salary-references)

The Queensland development file records the three category rows and three
printed date columns from HPDO4 clause 6.2.1. The 2022 column is a comparison
pending predecessor or retrospective authority. C42 section 1.4 explicitly
demonstrates the annual basis of the 2023 category C amount. The other eight
annual units use the shared-table interpretation in the source review. Category
C is linked to the agreement's all-other-employees row by that table comparison.
Review the applicable stream, facility, employment, dates and any protected rate.
[Queensland source review](../conductor/reviews/qld-hpdo-current-chain-20261107.md#declared-annual-unit-interpretation-for-the-shared-pda-table)

Select the Tasmanian medical schedules with
`--wage-candidates conductor/reviews/workforce-tas-medical-wage-source-rates.json`.
The file includes four dated rural hourly amounts and 36 annual entries from
the general medical agreement. The rural rates include the specified leave
allowance. For the general agreement, check the covered appointment and clause
7.2 at registration. Level 4A applies to new appointments after registration.
All 35 January 2025 comparison amounts match the predecessor schedule.
The published wage file keeps the 2026 column. The professional development
schedule does not identify a Level 4A rate.
[Tasmanian qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#tasmanian-medical-wage-schedules--3-december-2026)

Select the reviewed Tasmanian nursing and allied-health schedules with
`--wage-candidates conductor/reviews/workforce-tas-nursing-allied-wage-source-rates.json`.
The nursing entries cover Grade 3 and Grade 4 December base salary columns
from 2023 through 2025. The allied-health entries cover Schedule 5 Table 1's
final salary columns for the three scheduled increases. Review the
classification and qualifications, relevant agreement and first full pay
period before accepting any of these entries.
[Tasmanian nursing and allied-health qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#tasmanian-nursing-and-allied-health-wages--3-december-2026)

Select Tasmanian ambulance salary candidates with
`--wage-candidates conductor/reviews/workforce-tas-ambulance-wage-source-rates.json`.
The file includes the two later salary columns and five former Intensive
Care Paramedic increments. Review the classification, registration and
payroll calendar for the appointment before accepting a rate.
[Tasmanian ambulance qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#tasmanian-ambulance-wages--3-december-2026)

Select the combined NT and Tasmanian schedule batch with
`--wage-candidates conductor/reviews/workforce-held-public-wage-source-rates.json`.
The file retains the cited salary column, pay-period trigger, classification
and unit for each amount. Review eligibility and dated applicability before
accepting an annual salary or undergraduate hourly rate.
[Held public wage qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#held-public-wage-schedules--3-december-2026)

Select the NT medical salary spine with
`--wage-candidates conductor/reviews/workforce-nt-medical-wage-source-rates.json`.
The 147 candidates retain 124 current-agreement amounts and 23 earlier
comparisons. The 38-hour full-time reference links to the current agreement's
31 groupings. Review the actual classification, agreement commencement and
pay-period boundaries before pricing the annual salary.
[NT medical source qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#northern-territory-medical-salary-spine--3-december-2026)

Add `--allowance-candidates conductor/reviews/workforce-nt-medical-allowance-source-rates.json`
to the same successor command to include Schedule 1.2 and its signed
undertaking. The 33 rows contain 160 amounts across four date grids. The
regional and remote combined grid starts on 12 March 2026. The 2028 and 2029
rural amounts come from Annexure A, and the Senior Rural Medical Practitioner
pathway covers RL4.1 through RL4.6. The output
`published_allowances` records the supplied input hash and the two rates
that require Commissioner Determination 1. Review the appointment, eligible
quantity and payment basis before admitting a rate to an accepted quote release.
[Allowance source qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#signed-nt-medical-allowance-undertaking--3-december-2026)

Select `--allowance-candidates conductor/reviews/workforce-nt-medical-determination-source-rates.json`
to freeze the re-issued Determination 1 of 2026 as its own candidate. It
retains an exact break rate and an exact hourly rate, the 9 April reissue and
the cited predecessor basis for medical on-call. Use the existing unit-price
and retrospective adjustment methods with reviewed quantities and credits.
[Determination source qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-commissioner-determination-1-of-2026--3-december-2026)

For an assessed NT rural medical fortnight, use `mode: "nt_rural_retention"`
with the existing `microcosting-healthworkforce-units` command and an accepted
AUD quote release. Supply the credited service spans, the reviewed due date
and transition, and the dated duty portions with their shares of a full-time
fortnight. In the due fortnight supply the reviewed payout share before the
correctional exclusion and the separate exclusion share. Use the Schedule
1.2 allowance IDs as quote components and `earned_lump_sum` for the
retention quote. The result carries the credited service, the selected
component for each allocation and the exact cost rows.
[NT transition qualification](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-medical-rural-retention-transition--3-december-2026)

Use `--allowance-candidates conductor/reviews/workforce-nt-medical-callback-source-rates.json`
to freeze the nine specialist fixed hourly callback rows in the successor
bundle. For assessed First Roster workplace callbacks, use
`mode: "nt_specialist_callback"` with the existing units CLI, a scoped AUD
release, ordered attendances and the reviewed holiday calendar. The request
declares which continuous-attendance comparator applies. Use the callback
allowance ID as the hourly quote component. The output includes actual
time, the minimums and the continuous-duty comparisons as exact amounts.
[Callback costing qualification](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-specialist-workplace-callbacks--3-december-2026)

Select the cited Queensland HPDO award minimums with
`--wage-candidates conductor/reviews/workforce-qld-hpdo-award-source-rates.json`.
The amounts use the payable fortnightly unit and retain the certified reprint
date. Review the appointment and any applicable agreement before accepting
an award minimum or using the sourced weekend quantities.
[Queensland award qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#recovered-sources-and-queensland-award-minimums--3-december-2026)

Select the Queensland Health support schedules with
`--wage-candidates conductor/reviews/workforce-qld-support-wage-source-rates.json`.
The 339 published fortnightly candidates cover September 2025, 2026 and 2027.
They retain the 72.5-hour public-service and 76-hour hospital operational
streams, HWF pay points and date-specific footnotes. Review eligibility, award
precedence and subsequent adjustments for the declared appointment.
[Queensland support qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#queensland-health-support-wage-schedules--3-december-2026)

Select the Queensland operational award floors with
`--wage-candidates conductor/reviews/workforce-qld-operational-award-source-rates.json`.
The 67 fortnightly values use the 1 September 2026 parent award reprints.
Select the correct stream and compare the applicable pay point with the
employer rate. Review the conditions of any experience increment separately.
[Queensland operational floor qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#queensland-operational-award-floors--3-december-2026)

Select the ACT nursing and midwifery schedules with
`--wage-candidates conductor/reviews/workforce-act-nursing-wage-source-rates.json`.
The file retains 61 salary rows across the three pay increases after the
2023–2026 agreement commenced operation. Each entry retains the clause's
first-full-pay-period trigger and cites the separate calendar date printed
in Schedule 1. Where the schedule leaves individual salary rows unlabelled,
the row number describes their order under the classification.
[ACT qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#act-nursing-and-midwifery-wages--3-december-2026)

Select the ACT medical salary schedule with
`--wage-candidates conductor/reviews/workforce-act-medical-wage-source-rates.json`.
The 32 entries come from Annex A of the original determination. The
caregiver leave variation preserves the salary table. For an individual
case, confirm the appointment and the actual first full pay period on or
after 1 December 2025.
[ACT medical qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#act-medical-practitioners-wages--3-december-2026)

Select the other registered ACT wage schedules together with
`--wage-candidates conductor/reviews/workforce-act-registered-wage-source-rates.json`.
It contains 202 annual figures across 54 pay points in five agreements.
Use the cited post-commencement classification, first full pay period and any
stated upgrade, retention or 44-hour roster restriction to review a case.
[Registered ACT role qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#registered-act-role-wages--3-december-2026)

The candidate records its schema version, condition method and data release
fingerprint. The fingerprint covers the UTF-8 JSON in `data` with sorted keys,
compact separators and non-ASCII characters retained. The workbook crosswalk
records each historical field's successor disposition, original cells and
remaining evidence needs. The configuration links identify historical formulas,
scenarios and exploratory parameters by pointer and file hash. The source
handoff carries input hashes, scope decisions, source editions, supersession
and unresolved applicability.
[Workbook crosswalk](workbook_candidate_profile.md#trace-the-inputs-into-a-successor-review)
· [Source handoff](source_candidate_links.md#freeze-the-source-coverage-handoff)

Keep the file checksum with the input editions and source review evidence.
The command writes a complete file at a new path for each edition. Apply the
existing candidate review and release pin to admit verified conditions for a
specific scope.

## Freeze published funding candidates

Funding allocations and accumulated-balance ceilings are separate from wages,
allowances and paid expenses. Select the historical NSW TESL reference with:

```sh
/path/to/installed/bin/python -m microcosting_healthworkforce.successor_bundle \
  --root "/path/to/reviewed-source" \
  --workbook "/path/to/retained-workbook.xlsx" \
  --funding-candidates conductor/reviews/workforce-nsw-tesl-funding-source-candidates.json \
  --output "/private/path/funding-candidate.json"
```

Repeat the option to include distinct funding candidates. The
`published_funding_candidates` list retains each input fingerprint, the annual
allocation in `AUD/year`, the balance ceiling in `AUD`, the funding period,
and the separate held primary bulletin and policy hashes. Duplicate identities,
missing or changed source hashes and periods outside known source intervals are
rejected. An unknown source boundary remains unknown. Omitting the option adds
no funding list to an existing candidate output.

The 2022/23 Level 1 reference records an annual full-time allocation of
AUD 38,000 and a maximum accumulated balance of AUD 76,000. The bulletin was
published during that financial year and the held bulletin and policy have since
been rescinded. The candidate is not an accepted rate, an approved claim or
evidence of cash paid. Review the appointment, private-practice arrangement,
operative dates, part-time fraction, prior balance and any executive exception.
The existing TESL and reimbursement functions can then value explicitly
reviewed fictional or actual inputs; the candidate does not do so automatically.
[Source comparison](../conductor/reviews/nsw-2022-workbook-source-reconciliation-20261106.md#nsw-health-source-counterparts--4-december-2026)


## Compare development claims with workbook limits

Use `cost_development_claims` for a historical comparison of approved
expenses at R8, R14 or R20. A budget alone contributes zero. The
function checks the selected [source editions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#development-balances--19-december-2026)
and workbook cell, then passes the reviewed claims to the existing
[reimbursement ledger](#reimbursements-with-a-shared-sub-limit).

The example assumes a fictional South Australian consultant and a
verified AUD 4,000 opening carry. Use a price-sheet `catalog` from
`read_workbook_catalog` and the `portfolio.sources` registry from
`load_coverage_handoff`.

```python
from datetime import date
from fractions import Fraction
from microcosting_healthworkforce.reimbursement import ReimbursementClaim
from microcosting_healthworkforce.workbook_development import (
    SAConsultantClaims,
    cost_development_claims,
)

expense = ReimbursementClaim(
    claim_id="course",
    charged_on=date(2023, 2, 1),
    eligible_amount=Fraction(26000),
    approval_evidence="Fictional manager approval including applicable tax",
)
case = SAConsultantClaims(
    starts_on=date(2023, 1, 1),
    ends_on=date(2023, 4, 1),
    reviewed_on=date(2026, 12, 19),
    nominal_half_days=Fraction(5),
    carry=Fraction(4000),
    prior_use=Fraction(0),
    claims=(expense,),
    applicability_evidence="Synthetic non-casual consultant and verified balances",
)
result = cost_development_claims(catalog, sources, case)
print(result.reference["cell"], result.annual_credit, result.ledger.total)
```

This prints `R14 22000 26000`. With zero carry the same claim costs
AUD 22,000. The source comparison remains unresolved in both cases.

| Scenario | Comparison window, end excluded | Inputs and limits |
| --- | --- | --- |
| `VicSpecialistClaims` (R8) | 3 Nov 2022 to 1 Jul 2023 | Supply `weekly_hours` up to 35. The ordinary annual benchmark and the AUD 5,000 device limit scale by hours over 35. Only verified general carry is allowed. Total support cannot exceed two full-time years. |
| `SAConsultantClaims` (R14) | 14 Apr 2022 to 14 Apr 2023 | Set `nominal_half_days` per week. Below five, both the annual limit and the two-year ceiling halve. |
| `NSWLevelOneClaims` (R20) | 1 Jul 2022 to 1 Jul 2023 | Set `employment_fraction` within (0, 1]. Add unspent funds to the prorated annual credit up to AUD 76,000. Supply `device_carry` from the reviewed cycle. The active AUD 2,338 allocation and carry together cannot exceed AUD 7,014. |

For Victoria and NSW list `device_claim_ids` and `device_prior_use`,
even when empty or zero. Include the latter once in overall `prior_use`.
A device claim consumes both limits. Verify the applicable category,
including Victoria's separate treatment of portable technological aids.
NSW's device allocation follows the employment anniversary. Split the
window when any balance changes and reconcile prior use before continuing.

Supply approved, disjoint amounts in AUD and accounting order, including
applicable tax. The ledger total covers only the supplied claims. Confirm
the appointment, rate trigger, approvals, eligible carry and claims before
use. This comparison excludes special increases, advances, recovery and
the paid allowances in R26 and R32. It changes no workbook or PSA defaults.

## Compare specialist salary and development pay

Use `compare_specialist_pay` to compare a fictional full-time appointment
with the salary midpoint in W and the annual allowance in R. Supply the
reviewed workbook and [source registry](../conductor/reviews/workforce-public-sector-sources.json).
The function preserves the original grade and endpoints. It leaves both
rows excluded from default costing.

```python
from datetime import date
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_development import (
    QueenslandSpecialist,
    WASpecialist,
    compare_specialist_pay,
)

# root and workbook are paths to the review bundle and its original workbook.
catalog = read_workbook_catalog(workbook, sheet_names=("Labour - Prices",))
sources = load_coverage_handoff(root).portfolio.sources
terms = dict(
    as_of=date(2023, 6, 2),
    reviewed_on=date(2026, 12, 19),
    applicability_evidence="Fictional full-time specialist with standard terms",
)
qld = QueenslandSpecialist(
    employer="department",
    pay_point="MO2-3",
    **terms,
)
wa = WASpecialist(
    employer="PathWest Laboratory Medicine WA",
    arrangement="agreed_b",
    consultant_year=6,
    **terms,
)
for case in (qld, wa):
    result = compare_specialist_pay(catalog, sources, case)
    print(result.row["cell"], result.component, f"{result.annual_subtotal:.2f}")
```

The examples return R26 professional development pay with a subtotal
of AUD 270,452 and R32 professional expenses with a subtotal of AUD
246,432.65. `workbook_midpoint_delta` gives the signed change before
on-costs. For WA use `elected_a`, `verified_no_election` or `agreed_b`
only with evidence of that basis. For Queensland use `department` or
`statutory_hhs` and the exact specialist pay point. See the
[dates and limits](../conductor/tracks/workforce-source-coverage_20261106/plan.md#specialist-pay-sources--19-december-2026)
before interpreting a result. These annual comparisons confer no
payroll eligibility and create no condition release.

## Reimbursements with a shared sub-limit

`ReimbursementPeriod` can include explicitly reviewed `subcaps`. Each subcap
names its `cap`, `prior_use`, the `claim_ids` to which it applies, and its
applicability evidence. The existing `build_reimbursement_ledger` and
`microcosting-healthworkforce-v2 --reimbursements` route apply the overall
cap and every selected subcap together, in the supplied claim order. Each
allocated expense reduces each applicable balance once. The result retains the
original claims and reports the final `subcaps_remaining`; an allocation alone
is not an expense. Requests without subcaps retain their existing JSON shape.

For example, a fictional reviewed period has AUD 5,000 overall with AUD 1,000
already used. It has a device subcap of AUD 2,338 with AUD 338 already used.
Three approved claims, ordered course/device/course for AUD 1,000/2,500/1,500,
are costed at AUD 1,000/2,000/1,000. Both balances finish at zero. The
corresponding `subcaps` entry in the period is:

```json
{
  "subcap_id": "device",
  "cap": "2338",
  "prior_use": "338",
  "claim_ids": ["device"],
  "applicability_evidence": "Fictional reviewed device allocation"
}
```

The rescinded [NSW 2022 bulletin, PDF page 3](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/IB2022_037.pdf#page=3)
states an annual device allocation of AUD 2,338 and an accumulated maximum of
AUD 7,014 over three years. The rescinded [policy, section 5.2, PDF pages 17–18](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/PD2019_043.pdf#page=17)
places device purchases within Level 1 TESL expenses and describes the annual
allocation and possible employer-approved advances. These are historical source
references, not an automatic eligibility determination or a current policy.

The caller must establish the applicable edition, device and appointment,
review the actual available balances and approvals, and assign each claim to
the appropriate subcaps. Split the accounting interval whenever an allocation,
advance, carry or cap changes; the ledger does not accrue or advance funding.
It does not infer FTE proration, the operative start of the device amount,
actual expenditure, or whether a purchase is eligible.

## Medical officer award units

For an award casual engagement, pass the published `first_hour` and
`subsequent_half_hour` prices on the same wage candidate. Call
`published_wage_quote` once per required unit with a separate component
and the same reviewed pay-period start. A row containing only these two
prices rejects `hour`. Supply the number of payable units explicitly.
The quote does not round a partial interval or decide when a new
engagement begins.

For example, the [July 2024 award, Schedule 1, page 41](https://web.archive.org/web/20250316013228id_/https://www.saet.sa.gov.au/app/uploads/2024/12/394p-July-2024.pdf#page=41)
lists AUD 111.70 for a Consultant's first hour and AUD 47.00 for each
subsequent half hour. One of each costs AUD 158.70. Confirm casual
eligibility under clause 3.1.2, agreement priority and the actual
pay period before using these prices.

For remote call, use `night_or_part_day` per duty under clause 5.5.2.2
and `day` for a full day under clause 5.5.2.3. Check the listed roles,
site, qualifications and roster. Keep annual qualification and
management allowances under `review_required`. They cannot be quoted
as measured duties.

### SA annual allowances and continuous duty

Use the v2 conditions CLI after [reviewing the medical award](../conductor/tracks/workforce-source-coverage_20261106/plan.md#sa-medical-officer-allowance-criteria--18-december-2026).
This path prices one full-time appointment over one interval. The
published grid stays under review. Never copy its prices directly into
a duty ledger.

```sh
microcosting-healthworkforce-v2 --release reviewed.json --sa-medical case.json --output priced.json
```

Supply a dated SA release with verified employer and classification,
`employment_basis` of `full_time` with `fte` equal to one, and a single
award edition from the [source register](../conductor/reviews/workforce-public-sector-sources.json).
Use the unbundled individual `salary` in AUD/year and `hours` of kind
`paid_hours` in hours/year. Add exactly one `fixed_annual` condition
named `management` or `qualification` when applicable. Use the same
source and half-open dates throughout. Review the first fortnight
beginning on or after 1 July. Split the release at a change of salary,
eligibility, duties or edition.

The fictional `case.json` below uses Senior Consultant Level 5 under
`sa-medical-officers-award-2026-consolidation` from 6 July up to but
excluding 20 July 2026. The inputs are AUD 155,379 salary, AUD 8,008
management allowance and 1,976 assumed annual paid hours.

```json
{
  "first_period": "2026-07-06",
  "period_evidence": "Fictional Monday cycle",
  "appointment_evidence": "Fictional full-time role, agreement and salary review",
  "allowance": {
    "kind": "management",
    "band": "small-unit",
    "appointed_on": "2026-07-06",
    "clinical_and_management_evidence": "Fictional active practice and appointment criteria"
  },
  "continuous_duty": {
    "basis": "night_and_weekend",
    "joint_decision_on": "2026-07-05",
    "service_and_review_evidence": "Fictional joint review of regular essential clinical service",
    "on_call_or_recall": false
  },
  "work": {
    "as_of": "2026-07-06",
    "hours": "8"
  }
}
```

The exact eight-hour cost is AUD 3431127/4940. The separately reported
`calculation.duty_fortnight` of AUD 490161/1565 is the full instalment.
The exposure already includes the duty fraction. Adding the instalment
would count that work twice. For elapsed time, replace `work` with one
ordinary activity object. The calculation splits at Adelaide midnight.

- **Management** accepts `small-unit`, `large-unit`, `division` or
  `clinical-director`. The last band also needs `director` with
  `indexed_minimum_aud`, `operating_budget_aud`, `budgeted_fte` and
  `strategy_and_reporting_evidence`. Review the actual duties and use a
  new appointment after five years.
- **Qualification** uses `kind` of `qualification`, `passed_on`,
  `certified_from`, `recognition` and `recognition_on`. Use `granted`
  for recognition already obtained or `pending_practical_time` for the
  final twelve months before the expected recognition date. Exclude
  Senior Registrars and set `continuous_duty` to null.
- **Continuous duty** accepts `night_and_weekend`,
  `exceptionally_long_hours` or `both`. Supply a joint decision before
  the interval and review regular essential care and competing payments.
  Set `allowance` to null for duty alone or `continuous_duty` to null
  for an annual allowance alone.

For a 29 February start, this comparison uses 28 February when the
anniversary year has no leap day. Pending recognition may fall on that
date. A five-year management term ends just before that date begins.
Review the convention against the appointment before use.

The salary check tests the declared grade minimum. It cannot decide
progression, agreement priority, agency eligibility or real payroll dates.
Part-time and casual terms, mixed intervals, bundled pay and alternate
payroll divisors need separate review.

### NT technical salary comparison

Use the [combined wage file](../conductor/reviews/workforce-held-public-wage-source-rates.json)
and [NT public role sources](../conductor/reviews/workforce-nt-public-role-sources.json).
Review the designation and salary point independently. Schedule 11
lists trainee prices directly. Do not derive them by rounding a T2
salary or infer a pharmacy technician’s classification from the job title.

[Clauses 35.3–35.8](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=39)
separate the 17 November 2025 salary date from eligibility at agreement
commencement on 6 February 2026. Supply the actual payroll calendar
for the first full pay period on or after 10 August in 2026–2028.
The columns show 13, 12 and 10 August respectively. Check any later
Darwin CPI adjustment for the final column.

For example, `nt-schedule-11-t1-salary-row-1-2026-08-10` has an
annual amount of AUD 63,957. With a reviewed 13 August start, one
ordinary fortnight gives AUD 767484/313 before rounding. Use the
[existing fortnightly method](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-administrative-fortnightly-salary--3-december-2026).
Check ordinary hours, part-time status, shiftworker additions and
the separate market allowance before applying any employee cost.

## Select an ordinary hourly rate

For a job and period already classified by the reviewer, select one
complete hourly amount in the [national wage examples](../conductor/reviews/workforce-national-award-source-rates.json).
The following example reads the file from an unpacked source distribution
using the installed package. The date and job are illustrative.

```python
from datetime import date
from decimal import Decimal
from pathlib import Path

from microcosting_healthworkforce.condition_candidates import (
    OrdinaryHourSelection,
    PublishedWageCandidates,
    published_wage_quote,
)

path = Path("conductor/reviews/workforce-national-award-source-rates.json")
batch = PublishedWageCandidates.model_validate_json(path.read_bytes())
row = next(
    r
    for r in batch.records
    if r.candidate_id == "ma000027-receptionist-level3-20260701"
)
quote = published_wage_quote(
    row,
    "hour",
    component="ordinary",
    period=(date(2026, 12, 5), date(2026, 12, 6)),
    known_from=date(2026, 12, 1),
    ordinary_hour=OrdinaryHourSelection(
        employment_type="casual",
        day="weekend",
        shiftwork=True,
    ),
)
assert quote.amount == Decimal("50.94") and quote.status == "candidate"
assert "C.1.7" in quote.citation
```

The weekend column already includes the casual loading. Adding the
weekday shift rate or another loading would double count. Classify
public holidays explicitly. Split hours at changes of band or wage,
and keep overtime and any minimum engagement review separate.
Omitting `ordinary_hour` keeps the base quote. The selector requires
an hourly unit and a matching table.

Before costing, verify the held edition, job duties, retained rates,
employer coverage and pay-period start. For successive intervals use
`published_wage_quotes` with the source registry and reviewed boundaries.
A table changes the wage fingerprint, so renew any affected boundary
review. A candidate cannot enter an accepted price release directly.
