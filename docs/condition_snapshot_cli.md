# Condition snapshot CLI

Run `python -m src.conditions_cli --release release.json --snapshot snapshot.json
--output result.json` with the selected repository interpreter. The snapshot
JSON contains `{"as_of":"2026-06-01","hours":"2"}`. Use an exact fraction
such as `"1/3"` for twenty minutes. Python callers can supply a `Fraction`
or `Decimal`. The CLI emits the exact quantity as a JSON string.
The release must pass the same source and condition validation as the
static library API.

The result retains release, method, classification, date, component amounts,
exact total and source condition details. Both nominal-hour modes include the
release's [declared employment basis](condition_release_history.md#review-candidate-conditions)
when supplied. Output creation refuses an existing file. Activity costing
uses `--activity activity.json --timezone UTC`. Choose one input mode per
request. Snapshot hours represent nominal paid hours. Select the relevant
method for capacity, overtime or leave cover.

Release IDs, condition IDs, component names and source IDs require nonblank,
unpadded text. Use the same naming rule for components already included in
salary. An explicit zero remains a named component with its source lineage.
The supplied conditions determine which components appear in the result.

## Reproducible calculation receipts

Use `--snapshot-receipt snapshot.json` or `--activity-receipt activity.json`
instead of the corresponding ordinary mode to retain the resolved release,
its canonical fingerprint, the parsed request, the SHA-256 of the exact
request-file bytes and the unchanged result. Activity receipts also retain the
explicit `--timezone`. The request hash covers the file bytes; the timezone is
a separate receipt field. Workbook origins supplied on the command line are
bound into the resolved release before it is fingerprinted.

```sh
microcosting-healthworkforce-v2 --release release.json \
  --activity-receipt activity.json --timezone Australia/Brisbane \
  --output receipt.json
```

Receipts include the supplied release and request and should be stored under
the same privacy rules as those inputs. A fingerprint identifies content; it
does not establish source authenticity, eligibility or an award entitlement.
The ordinary snapshot and activity output formats remain unchanged.

## Productive capacity and replacement cover

Use `microcosting-healthworkforce-v2 --release release.json --capacity capacity.json --output result.json`
to price a single annual capacity scenario. Supply the valuation date and
explicit, nonoverlapping loss and cover assumptions.

```json
{
  "as_of": "2026-06-01",
  "losses": [{"loss_id": "leave", "hours": "200"}],
  "cover_hours": "100",
  "cover_hourly_cost": "60",
  "losses_disjoint": true
}
```

The result reports paid cost, incremental cover, productive hours for the
original worker, exact cost fractions and the original assumptions. Choose
one request mode. The output path must be new.

## Attach reviewed workbook provenance

For a single release, pass `--workbook-origins origins.json` to attach
reviewed workbook origins before pricing. The JSON object is keyed by
condition ID. Each value supplies `workbook_sha256`, `sheet`,
`coordinate`, `applicability`, and `review_evidence`.

The mapped condition must already have an accepted release and a
verified instrument source. Workbook applicability must also be
`verified`. An unknown condition ID, conflicting existing provenance
or unresolved applicability prevents output creation. Retain the
reviewed mapping with the release evidence. Assignment timelines
carry provenance inside their pinned releases.

## Roster overtime

Run `microcosting-healthworkforce-v2 --release release.json --roster roster.json --output result.json`
with one worker and reviewed overtime rules. The roster JSON has four
fields.

- `period` supplies `starts_at`, `ends_at`, `history_through`, `prior_hours`
  and `history_complete`. Use timezone-aware instants and end the prior
  history exactly at the first supplied activity. Use a decimal or an exact
  fraction such as `"1/3"` for twenty minutes of prior eligible work. Prior
  hours cannot exceed elapsed time from the period start. Credited or
  guaranteed hours require a separately qualified method.
- `rule` supplies the reviewed threshold, salary multiplier, source ID and
  SHA-256, citation and effective interval. Use the applicable rule for
  the worker and period. Supply one object or an array of successive rules
  with nonoverlapping effective dates. Eligible hours carry across rule
  changes within the pay period, and each activity date requires coverage.
- `activities` supplies all eligible activities from the history boundary
  through the period end, with one resource per activity and no overlap.
- `timezone` supplies the IANA timezone for condition dates.

The output records ordinary and overtime hours, the exact cost and
premium fractions, and the condition and rule lineage for each segment.
The salary-only overtime premium uses the release's declared payroll salary
divisor when supplied. Review the overtime basis for the particular worker and
rule; the calculation does not establish that it applies. Such releases report
method `cumulative_salary_overtime_v2`; releases without a payroll divisor
retain the v1 method and arithmetic.
At AUD 50 per hour, a two-hour shift beginning with 39 eligible hours
against a 40-hour threshold and a 1.5 multiplier costs AUD 125.


### Full-day public-holiday pay

For a roster with a reviewed single-threshold overtime policy, supply a
`RosterHolidayPolicy` object in the existing `rule` input. The Python API
accepts the same model in `cost_overtime_period`.

- `overtime` is the reviewed ordinary overtime rule or succession of rules.
- `holiday` is a separately sourced rule with `threshold_hours` set to zero
  and the reviewed salary multiplier for all worked hours on the holiday.
- `calendar` supplies `calendar_id`, `jurisdiction`, `locality`, `timezone`,
  half-open `effective_from` and `effective_to` dates, the full local dates
  in `holidays`, and the held `source_id`, `source_sha256` and `citation`.
  Set `complete` to true only for the scope and dates you have reviewed.
  Include the calendar edition in the release's source registry.
- `precedence` is `"holiday_replaces_overtime"`. Use it where the review
  establishes a single holiday rate for all worked hours.

Select the calendar for the actual work locality and holiday arrangements.
Every priced day must fall within its coverage. The engine checks the calendar
jurisdiction, timezone, source fingerprint, scope and knowledge cutoff. The wage
rules require their own evidence. Use a base release without a pre-priced
holiday or overtime premium.

The ledger retains cumulative eligible work and the threshold split across
midnight. On a holiday row, `holiday_increment` records the exact salary
premium as a rational string and `overtime_increment` is zero. The result
includes the policy with the calendar and both rule sources. The method
covers cash replacement for full dates and the timed intervals below. Stacking
and holiday interactions with tiered, capped or minimum-engagement rules require
separate review. [Townsville qualification](../conductor/reviews/workforce-package-qualification-20261202.md#versioned-public-holiday-roster)

### Part-day public-holiday pay

Add `part_day_holidays` to the same calendar. Each entry has `starts_at`
and `ends_at` with explicit UTC offsets. The interval includes its start
and excludes its end. It must fit within one covered date in the roster's
timezone and may end at the next midnight. Use `holidays` for full dates.
Calendar entries must be disjoint.

For a Brisbane calendar covering 24–25 December 2026, use these date and
time fields with the existing calendar scope and source fields.

```json
{
  "holidays": ["2026-12-25"],
  "part_day_holidays": [
    {
      "starts_at": "2026-12-24T18:00:00+10:00",
      "ends_at": "2026-12-25T00:00:00+10:00"
    }
  ]
}
```

The Adelaide calendar starts Christmas Eve at `2026-12-24T19:00:00+10:30`
and ends it at `2026-12-25T00:00:00+10:30`. The same method splits activity
at both interval endpoints and the local midnight. Holiday work continues
to count towards the overtime threshold. Requests with timed holidays
report `cumulative_salary_overtime_with_holiday_v2`.
[Queensland calendar](https://www.qld.gov.au/recreation/travel/holidays/public) ·
[South Australian calendar](https://safework.sa.gov.au/resources/public-holidays)

The installed examples use a hypothetical Level 8 pay point 1 appointment
under MA000027, with AUD 33.78 ordinary, AUD 50.67 first-tier weekday
overtime and AUD 84.45 holiday rates. Each scenario has 75.75 prior
hours, one hour straddling commencement and one hour straddling midnight.
A quarter hour at each nonholiday rate and 1.5 holiday hours total exactly
AUD 147.7875. The exact ledger leaves payroll rounding and actual eligibility
to a separate review.
[Award clauses 16.2(a), 25 and 33](https://awards.fairwork.gov.au/MA000027.html) ·
[Installed qualification](../conductor/reviews/workforce-package-qualification-20261202.md#part-day-public-holiday-roster)

### Reviewed holiday substitutions

Supply `substitutions` on the existing `rule` object for a holiday schedule
agreed for the roster's worker. Each `original` must match an occurrence in
the original calendar exactly. Use ISO dates for full days and the same
offset-bearing interval objects as `part_day_holidays` for partial days.
Use the same kind of occurrence for each `replacement`. The adjusted
calendar must stay complete for the covered dates and contain disjoint holidays.

Each declaration supplies `resource_id`, `agreed_on` and `mutually_agreed`,
plus separate `authority` and `agreement` references. Each reference contains
`source_id`, `source_sha256` and `citation`. Both records cover the worker's
employer, classification, jurisdiction and both selected dates. The roster
checks the worker ID and the release's knowledge date. For a real worker,
retain the mutual agreement as evidence and use an opaque worker identifier.
[Fair Work Ombudsman guidance](https://www.fairwork.gov.au/employment-conditions/public-holidays) ·
[MA000027 clauses 33.3(a) and (b)](https://awards.fairwork.gov.au/MA000027.html)

For example, these are the declared full-day substitution fields from the
hypothetical Brisbane scenario.

```json
{
  "original": "2026-12-25",
  "replacement": "2026-12-22",
  "resource_id": "example-worker",
  "agreed_on": "2026-12-01",
  "mutually_agreed": true,
  "authority": {
    "source_id": "ma000027-consolidation-20261202",
    "source_sha256": "6661685608fdb2f0a4c4655c0576157e58bf9cf33ed2bb56ac595a873ac1f250",
    "citation": "MA000027 clause 33.3(a)"
  },
  "agreement": {
    "source_id": "synthetic-worker-christmas-substitutions",
    "source_sha256": "acf945b1a1e391972646d45aaf34641ac0c06eef33acecf1414bb4c1188a4ca7",
    "citation": "Fictional matched schedule"
  }
}
```

The same request can move the part-day from 18:00 on 24 December to 18:00 on
23 December, with the same midnight end convention. The hypothetical
Level 8 pay point 1 roster includes half an hour on 22 December, one hour
straddling 18:00 on each of 23 and 24 December and half an hour on
25 December. With 75.75 prior hours, the substituted roster costs exact
AUD 185.79. The same activities against the published calendar cost
AUD 181.5675 before payroll rounding.

Requests with substitutions report `cumulative_salary_overtime_with_holiday_v3`.
The result retains the original official calendar and both source references
per substitution. The calculation uses the adjusted schedule and the same
salary, overtime and holiday premium rules.
[Installed qualification](../conductor/reviews/workforce-package-qualification-20261202.md#reviewed-holiday-substitution-roster)
