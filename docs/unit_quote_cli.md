# Unit-quote snapshots, events and highest comparisons

`microcosting-healthworkforce-units` exposes the existing
`microcosting_healthworkforce.unit_quotes.price_units` and
`highest_quotes.price_highest_quotes` calculators using JSON files. It requires an explicit
accepted `UnitQuoteRelease`, a request with an explicit mode and a new output path.
The `started_major_portion` mode also checks a reviewed continuous group's
major local day and delegates to the existing started-unit pricer. See the
[grouped allowance example](started_units.md#checked-major-portion-date).
Callers select the source and review eligibility. Only the specific modes
below interpret hours or rates under their stated assumptions. The default workforce command and the condition-based v2
command retain their existing behavior.

## Runnable synthetic examples

The baseline release, snapshot and event files in `examples/unit_quotes/` are
fictional contract fixtures.
Their source URL, hash, review/applicability labels, wage amounts and employment
scope are synthetic. They demonstrate schema and arithmetic, not a held instrument
or real employee entitlement. Keep real instruments and staff data private.

After installing the project with its locked Python 3.15.2 environment:

```sh
uv run --locked microcosting-healthworkforce-units \
  --release examples/unit_quotes/release.json \
  --request examples/unit_quotes/snapshot.json --output /tmp/unit-snapshot.json

uv run --locked microcosting-healthworkforce-units \
  --release examples/unit_quotes/release.json \
  --request examples/unit_quotes/events.json --output /tmp/unit-events.json
```

Choose unused output paths. The snapshot explicitly prices one fortnight at
100.01 for development and one independently quoted registration annum at 2700: exact total `280001/100`
(2800.01 AUD). It does not equate an annum with 26 fortnights. The event example
prices one selected fortnight quantity on 30 June at 100.01 and one on 1 July
at 110.01: exact total `10501/50` (210.02 AUD). These are supplied quantities
at valuation dates, not a declaration that either date is a payroll boundary.

`python -m src.unit_quotes_cli` accepts the same flags when the installed entry
point is unavailable during development. The snapshot and event CLI modes call `price_units`; highest mode calls
`price_highest_quotes`. Each adds request and mode provenance.

## Request and release dictionaries

A snapshot request has `mode: "snapshot"`, an ISO `as_of` date and a nonempty
`quantities` array. Every `valued_on` must equal `as_of`. An event request has
`mode: "events"` and a nonempty `quantities` array with individually selected
dates; it rejects `as_of` rather than treating multiple dates as one snapshot.
Input order is retained. No stateful temporal rule is implied by that order.

Every quantity requires `quantity_id`, `quote_id`, `unit`, `quantity`, `valued_on`,
`quantity_kind` and `basis`. Quantities are finite nonnegative decimal strings
or exact fractions such as `"1/3"`. Provenance is `observed_use` or
`analyst_assumption`; a supplied label is not independent verification.
A known zero still produces a ledger row. Missing/empty inputs are rejected.

A release requires its identity/method, currency, knowledge date, jurisdiction,
employer/classification scope, source registry and accepted dated quotes. Every
quote names its source/hash/citation, denominator unit, amount, effective interval
and caller-asserted knowledge date. The release checks the source's recorded
publication, approval and retrieval against its own knowledge cutoff. It can
therefore use a later-published source for retrospective work even when the
quote's asserted `known_from` is earlier. The later publication date alone does
not establish that the quote was known on the earlier date; retain evidence of
that claim separately if it matters. Source, status, units, date bounds and
duplicate quantity/quote checks are the library's existing checks. A schema-valid
accepted label cannot establish real-world source authority or individual
applicability.

A highest request has `mode: "highest"`, a reviewed `rule` and nonempty
`cases`, with one explicit eligibility fact for every declared alternative.
Unknown or omitted eligibility, unreviewed comparability and mismatched source
scope fail before a result is written. The calculation selects one maximum
same-unit quote per independently supplied exposure window. It preserves ties
and eligible losing quotes; it does not determine whether a worker qualifies.

For the fictional South Australian salary-floor example run:

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/sa-aha-floor-synthetic-reference.json \
  --request examples/dapane/sa-aha-floor-synthetic-request.json \
  --output /tmp/sa-aha-highest.json
```

The supplied 0.2 annual-equivalent quantity values the selected floor once at
`67979/5` AUD. Eligibility and equivalent classification are assumptions,
and the brief exposure window does not determine the annual quantity.

The Victorian pharmacist example takes the AUD 1,187.90 weekly minimum from
clause 12.4(f) and uses a fictional covered Grade I first-year appointment.
It assumes that the applicable first full pay period on or after 1 July 2026
has already started. A half-week exposure and two separately dated quarter-week
exposures both give the exact total `11879/20` AUD. Eligibility, the payroll
calendar and both quantities are explicit scenario assumptions.
[MA000157](https://awards.fairwork.gov.au/MA000157.html)

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/vic-pharmacist-synthetic-reference.json \
  --request examples/dapane/vic-pharmacist-synthetic-request.json \
  --output /tmp/vic-pharmacist-snapshot.json

microcosting-healthworkforce-units \
  --release examples/dapane/vic-pharmacist-synthetic-reference.json \
  --request examples/dapane/vic-pharmacist-synthetic-events.json \
  --output /tmp/vic-pharmacist-events.json
```

### WCHN ASO5 annual salary comparison

The ASO5 example uses one release and comparison template with four pairs of
published annual rates. Each run selects one increment and retains both the
selected agreement rate and the lower award rate. Its synthetic Adelaide
fortnight starts on 6 July 2026 for both sources. The release values one annual
rate unit on 30 November 2026 under the held editions.
[Agreement, Schedule 1.1](https://www.agd.sa.gov.au/industrial-relations/current-agreements/South-Australian-Public-Sector-Enterprise-Agreement_-Salaried-2026-1.pdf#page=72) ·
[Interim Award, Schedule 4](https://www.saet.sa.gov.au/app/uploads/2026/10/427p.pdf#page=77)

| ASO5 increment | Agreement (AUD/year) | Award (AUD/year) | Difference (AUD/year) |
| --- | ---: | ---: | ---: |
| 1 | 92,122 | 86,081 | 6,041 |
| 2 | 95,410 | 88,598 | 6,812 |
| 3 | 98,937 | 91,298 | 7,639 |
| 4 | 102,456 | 93,997 | 8,459 |

Choose `step` from 1 to 4. The assignment, increment and payroll boundaries
are scenario assumptions. An individual costing needs the actual appointment,
increment, payroll boundary, hours and evidence for any later changes.
[Example inputs](../examples/dapane/sa-wchn-aso5-synthetic.json) ·
[Pay-period convention](pay_period_effective.md)

```sh
sample=examples/dapane/sa-wchn-aso5-synthetic.json
step=1
run=$(mktemp -d)
jq --argjson step "$step" '
  (.increments[] | select(.step == $step)) as $rates
  | .release
  | .release_id += "-step\($step)"
  | .quotes |= map(.amount = $rates[.component]
                   | .citation += ", adult increment \($step)")
' "$sample" > "$run/release.json"
jq '.request' "$sample" > "$run/request.json"
microcosting-healthworkforce-units \
  --release "$run/release.json" --request "$run/request.json" \
  --output "$run/result.json"
```

### Royal Perth transport example

The fictional covered Level 7 first-year Transport Officer uses the clause
19.1 weekly base amounts of AUD 1,349.46 before 5 August 2026 and AUD 1,414.46
from that date. The snapshot supplies a half-week on 5 August for exactly
AUD 707.23. The event request supplies a quarter-week to each side of the
change for exactly AUD 690.98. The user supplies the dated quote IDs and
quantities. Clause 19.2 lists the Royal Perth appointment under Level 7.
[Wage table, PDF page 35](https://www.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Miscellaneous-workers/WA-Health-System--United-Workers-Union-WA--Hospital-Support-Workers-Industrial-Agreement-2024.pdf#page=35)

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/wa-rph-transport-synthetic-reference.json \
  --request examples/dapane/wa-rph-transport-synthetic-events.json \
  --output /tmp/wa-rph-transport-events.json
```

Use `wa-rph-transport-synthetic-request.json` and a fresh output path to run the snapshot.

### NSW clinical academic example

The NSW Health policy sets a secondary clinical academic salary at 40% of the
mapped Staff Specialist salary, with a separate special allowance. The bulletin's
Lecturer Year 1 annual base amounts already reflect that appointment basis.
They are AUD 76,731 in the 1 July 2024 column and AUD 79,033 in the 1 July 2025
column. Use the published whole-dollar amounts as quotes. [Policy, section 5.1](https://www1.health.nsw.gov.au/pds/ActivePDSDocuments/PD2019_055.pdf#page=7) ·
[Bulletin, clinical academic table](https://www1.health.nsw.gov.au/pds/ActivePDSDocuments/IB2026_006.pdf#page=4)

The fictional payroll calendar uses 14 July 2025 as the transition. A
quarter-year-equivalent snapshot on that date produces AUD 19,758.25. The
event request values one eighth-year equivalent at each of the 13 and 14 July
rates and produces AUD 19,470.50. Both results cover the NSW Health base salary.
The quantities and dates are supplied assumptions. University pay and the
special allowance have their own evidence and costing bases.

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/nsw-clinical-academic-synthetic-reference.json \
  --request examples/dapane/nsw-clinical-academic-synthetic-events.json \
  --output /tmp/nsw-clinical-academic-events.json
```

Use the matching snapshot request with a fresh output path for the later column.

### ANU casual clinical skills support example

The ANU Officer 7 recruitment notice gives an hourly cash range of AUD
75.68–79.47 inclusive of 25% casual loading and lists superannuation
separately. The fictional 2.5-hour snapshot uses the advertised lower
endpoint as the loaded cash quote and gives exactly AUD 189.20.
An appointment, rate step and on-cost basis need their own evidence.
[ANU recruitment 564034](https://jobs.anu.edu.au/jobs/technical-officer-scrubbing-gowning-gloving-canberra-act-act-australia)

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/act-anu-casual-support-synthetic-reference.json \
  --request examples/dapane/act-anu-casual-support-synthetic-request.json \
  --output /tmp/anu-casual-support.json
```

#### Direct hourly minimum

The snapshot above assumes 2.5 **paid** hours. To start with 2.5
**worked** hours instead, use `hourly_minimum`. Supply one activity for
one resource on a single local date, an accepted `hour` quote and a
[reviewed engagement rule](costing_v2_foundation.md#explicit-minimum-engagement)
covering just that quote's component. The release must include the rate
source and the rule source. Each must cover the date and appointment
within the release's knowledge cutoff.

The [ANU comparison](../conductor/tracks/workforce-source-coverage_20261106/plan.md#anu-professional-engagement-evidence--19-december-2026)
illustrates two minimums. At AUD 75.68 per hour a one-hour minimum leaves
AUD 189.20 payable. A three-hour minimum adds half an hour at the same rate,
giving AUD 227.04. The rate already includes casual loading. Keep premiums,
on-costs, overtime and separate attendances outside this calculation.

The following example uses `jq` from the source root. It creates a fictional
rule record only in a temporary release. The registered agreement and the
original snapshot stay unchanged.

```sh
work=$(mktemp -d)
jq --slurpfile registry conductor/reviews/workforce-anu-psychology-sources.json '
  .release_id = "fictional-anu-minimum" |
  . as $r |
  .sources.records += [($registry[0].records[] |
    select(.source_id == "anu-enterprise-agreement-2023-2026") |
    {source_id: "fictional-anu-rule", title, uri, edition, sha256, retrieved_at,
     kind: "synthetic", holding: "held", authority: "primary",
     reason: "Assume the agreement applies to this fictional engagement only.",
     jurisdiction: $r.jurisdiction, employers: [$r.employer],
     classifications: [$r.classification], applicability: "verified",
     effective_from: "2026-12-02", verified_through: "2026-12-03"})]' \
  examples/dapane/act-anu-casual-support-synthetic-reference.json > "$work/release.json"
jq '{
  mode: "hourly_minimum", timezone: "Australia/Sydney",
  quote_id: .quotes[0].quote_id, quantity_kind: "analyst_assumption",
  basis: "Fictional 2.5 hours of ordinary work at the lower advertised rate.",
  activity: {activity_id: "demo", resource_id: "casual", resources: "1",
    starts_at: "2026-12-02T09:00:00+11:00", ends_at: "2026-12-02T11:30:00+11:00"},
  rule: {rule_id: "regular-minimum", minimum_hours: "3",
    included_components: ["gross_cash_wage"],
    source_id: .sources.records[1].source_id, source_sha256: .sources.records[1].sha256,
    citation: "ANU clause 14.15. Assume no exception or shorter agreement.",
    effective_from: "2026-12-02", effective_to: "2026-12-03",
    reviewed: true, eligibility_confirmed: true}
}' "$work/release.json" > "$work/request.json"
microcosting-healthworkforce-units --release "$work/release.json" \
  --request "$work/request.json" --output "$work/result.json"
jq '.result.total' "$work/result.json"
```

The exact total is `5676/25`. The receipt keeps the submitted activity and
rule. The `worked` row retains the quantity kind. A `minimum_increment`
row appears only for additional guaranteed hours and is labelled as an
assumption. Exclude it from measures of service time.

### Flinders casual academic teaching example

The dated example prices a fictional August 2025 casual allied-health
teaching engagement using the 2 July 2025 column of Schedule 5.

| Activity | Quantity | Quote | Exact cost (AUD) |
| --- | ---: | --- | ---: |
| Initial scripted tutorial under close coordinator direction | 1 delivered hour | TUT02, including preparation and consultation | 106.99 |
| Substantially the same tutorial four days later | 1.5 paid hours | TA1, one delivery hour plus 30 minutes of consultation | 80.235 |
| Separately assigned short-answer marking outside the tutorial | 0.5 paid hours | MRK02 | 29.525 |

The exact gross cash total is AUD **216.75**. Use the published TUT02 amount
for the initial tutorial. The assigned duties and repeat interval determine
the supplied quantities. Marking during the tutorial is included in the
tutorial payment. The example supplies the duty classification and the
related hours explicitly. It covers gross cash wages only.
[Flinders agreement, clause 21 and Schedule 5](https://staff.flinders.edu.au/content/dam/staff/pc/enterprise-agreement/enterprise-agreement-2023-2026/enterprise_agreement_2023-2026.pdf)

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/sa-flinders-schedule5-casual-teaching-synthetic-reference.json \
  --request examples/dapane/sa-flinders-schedule5-casual-teaching-synthetic-events.json \
  --output /tmp/flinders-casual-teaching.json
```

### Queensland Ambulance ordinary fortnights

Use `qas_ordinary` for one fictional qualified Advanced Care Paramedic (ACP)
appointment. The packaged example prices one hour on Friday, three on Saturday
and two on Sunday. Run it from the extracted source distribution or checkout
with the installed CLI and an unused output path.

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/qas-acp-qualified-release.json \
  --request examples/dapane/qas-acp-ordinary-request.json \
  --output qas-result.json
```

The Friday minimum gives two payable hours. The three engagements cost
`(2 × 5/4 + 3 × 15/8 + 2 × 2) × 3582/76 = 173727/304` AUD. The result
keeps the exact fraction in `result.ledger.total`. Each `result.periods`
entry separates attendance, additional ordinary hours already included in
attendance, paid base hours, noncash time credits and the ordinary-rate
equivalent of loading and penalties. Only the last two components and paid
base hours enter the ledger. One period is a snapshot. Supply ordered,
non-overlapping periods for a dated series on the same rate. The API is
`microcosting_healthworkforce.qas_ordinary.price_qas_ordinary(release, request)`.

Use the [updated Schedule 1](https://www.ambulance.qld.gov.au/__data/assets/pdf_file/0034/484918/Schedule-1-Updated-Wage-rates-2026.pdf#page=1)
fortnight column for Level 2 Band 2 Increments 1–7. The example release
covers Increment 1 only. Each other increment requires a separately scoped
reference with its own ID, exact classification, source and accepted price.
The whole fortnight must fit its quote and the review window from 1 September
through 1 December 2026 inclusive. The annual column cannot fund a roster.

The caller confirms complete ordinary daytime work with no aggregated
allowance via `review` and documents the assumptions in `basis`. Enter separate
continuous engagements in chronological order with aware timestamps and a
reviewed `public_holiday` flag. The supported window is 08:00–18:00 Brisbane
time. It is a costing limit. Determine holiday status, eligibility, breaks,
roster approval and any overtime before pricing.

| Pattern | Supported case |
| --- | --- |
| `full_time_40` | 80 hours over the fortnight, 76 paid and four credited |
| `requested_38` | Approved 76-hour fortnight, 76 paid and none credited |
| `part_time` | Positive regular hours below 76. Use `written_additional: true` only for separately agreed ordinary engagements bringing the total to at most 76 |
| `casual` | Minimum two hours per engagement, weekday ×5/4, Saturday ×15/8, Sunday ×2 without further loading |

Without the optional calendar, use non-casual weekday engagements of at
least two hours.
The [agreement](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=23)
sets the roster and accrual rules in clauses 27–28 (PDF pp. 23–24) and
employment rules in clauses 40–42 (pp. 30–32). See also clauses 26.1,
26.10–11 (pp. 15, 17–18) and [award clauses 8.2–8.3](https://www.qirc.qld.gov.au/sites/default/files/2026-09/ambulance_service_010926.pdf#page=9)
(pp. 9–10). For casual Saturdays, agreement clauses 4.2 and 42.3(a) apply
the multiplier to the loaded rate despite the award's different treatment.
Leave, accrued-time drawdown, allowances, other appointments, on-costs,
overtime, longer averaging cycles and pay progression remain outside this
calculation. Never add its base pay a second time to another ledger.

### Queensland Ambulance holiday calendar

For a reviewed non-casual appointment, supply one `calendar` for the series.
Confirm each duty's local date, the employee's actual receipt of the extra
leave under clause 49.3, the work district and whether another show day
was already paid that year. Exclude substituted days, leave, missed duties,
transfers and work outside ordinary hours. Do not infer leave status from
the shifts in one fortnight.

The [synthetic Noosa request](../examples/dapane/qas-acp-holiday-request.json)
uses the same wage window with an updated knowledge date for the five
[calendar sources](../conductor/reviews/workforce-qas-holiday-sources.json).
Keep the original reference intact and create a separate release.

```sh
run=$(mktemp -d)
jq '.release_id = "synthetic-qas-calendar-20261217" | .as_known_on = "2026-12-17"' \
  examples/dapane/qas-acp-qualified-release.json > "$run/release.json"
microcosting-healthworkforce-units --release "$run/release.json" \
  --request examples/dapane/qas-acp-holiday-request.json --output "$run/result.json"
jq '.result.ledger.total' "$run/result.json"
```

The two hours on Noosa Show Day attract a four-hour minimum. The six
hours on the King's Birthday use actual time. Without extra leave the
combined amount is `(4 + 6) × 5/2 × 3582/76 = 44775/38` AUD. With
`additional_leave_49_3` true the factor is 3/2 and the total is
`26865/38` AUD. Both rates include base pay. Only actual attendance
contributes to the ordinary hours limits. The holiday minimum affects
payable hours. Saturday and Sunday ordinary work outside a holiday pays
3/2 and 2 times base respectively, with the existing two-hour threshold
for non-casual engagements.

[Agreement clauses 49.3 and 51.3–7](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=37)
and [award clauses 23.2–3](https://www.qirc.qld.gov.au/sites/default/files/2026-09/ambulance_service_010926.pdf#page=33)
support the two leave cases. The [state calendar](https://www.qld.gov.au/recreation/travel/holidays/public)
lists 5 October 2026. A false flag on that date fails even without the
calendar. Use `no_show_in_window` only after ruling out a local show holiday.
Use the gazetted boundaries for other `show_district` values.

| Show date in 2026 | District selection |
| --- | --- |
| 9 September | `barcaldine_township`, `jericho_township`, `aramac_township`, `isisford_or_yaraka` |
| 11 September | `noosa_shire`, `quilpie_shire` |
| 18 September | `torres_shire`, `torres_strait_island_excluding_cairns` |
| 25 September | `northern_peninsula_area` |
| 3 November | `collinsville_gazetted_district` within the boundary on Gazette p. 235 |

The calculation rejects a second paid show day and any split holiday
duty. Casual holiday work remains unresolved. Clauses 42.2(c) and 42.3(i)
specify a casual rate while clause 51.3 has a different rate and minimum.
Obtain the authoritative interpretation before applying either to a casual.

### Queensland Ambulance full-time increment

Use `qas_increment` to cost one reviewed advance within Level 2 Band 2.
For a single rate, keep using [ordinary fortnights](#queensland-ambulance-ordinary-fortnights).
For two rates, pass the current release to the units CLI or to
`microcosting_healthworkforce.qas_ordinary.price_qas_increment`.
The request needs the following fields.

| Field | Input |
| --- | --- |
| `mode` | `qas_increment` |
| `roster` | One complete `qas_ordinary` request with the current quote ID. Use consecutive `full_time_40` or `requested_38` fortnights and one calendar where needed. Record the reviewed assumptions in `basis`. |
| `current_since` | First day of continuous full-time service at the current step. The change needs at least 12 months there. |
| `effective_on` | Reviewed first day at the next step. Supply at least one whole fortnight on each side. |
| `review` | `manager_certified_continuous_full_time` assumes certified ordinary service, performance and conduct. |
| `requirements` | Confirm the destination requirements with `qualified_acp` for steps 2–5 or `senior_acp` for 6–7. |
| `next_release`, `next_quote_id` | Separately scoped release and fortnight quote for the next step. Use distinct IDs, the same knowledge date and the same held wage edition. |

In the [fictional step 5 to 6 case](../tests/test_qas_ordinary.py), the
second fortnight starts on 5 October 2026. Eight holiday hours add 12
ordinary-rate hours under the [reviewed calendar](#queensland-ambulance-holiday-calendar).
The two fortnights cost `3941 + 4031 × 88/76` AUD. Each credits four
hours separately. Use `result.total` once. Its two components are
`result.before.ledger.total` and `result.after.ledger.total`.

Confirm the appointment, service, assessment and date independently.
The [agreement](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=11)
covers progression in clause 21 and Schedule 3 (PDF pp. 48 and 53).
The boundary is a costing restriction. This method cannot decide
eligibility, infer advancement, split a fortnight, credit higher duties
or calculate deferred or backdated changes.

### Queensland Ambulance night coverage

Use `qas_night_coverage` for the standalone clause 26.2 allowance on a
reviewed fictional roster. Run the [two-shift example](../examples/dapane/qas-night-request.json)
with the [Increment 5 reference](../examples/dapane/qas-night-reference-release.json).

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/qas-night-reference-release.json \
  --request examples/dapane/qas-night-request.json \
  --output qas-night.json
```

The [agreement, clauses 26.1.3(b) and 26.2](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=15)
specifies the reference point and eligibility criteria. The calculation uses
the [updated September 2026 fortnight amount](https://www.ambulance.qld.gov.au/__data/assets/pdf_file/0034/484918/Schedule-1-Updated-Wage-rates-2026.pdf#page=1)
for Level 2 Band 2 Increment 5. This is the benchmark even when the worker
has another increment. The example pays eight whole hours for 8½ hours of
weekend attendance. The second roster has only 3 hours 59 minutes of work
and contributes zero. The exact allowance is
`8 × 5/100 × 3941/76 = 3941/190` AUD. No casual or weekend factor applies
to this component.

Supply one employment pattern and ordered, non-overlapping rosters of less
than 24 hours, all inside the held rate window from 1 September through
1 December 2026. Give timezone-aware timestamps. The scheduled finish must
fall after midnight through 08:00 on the next Brisbane day to qualify.
An overtime extension cannot turn a daytime roster into a night roster.

For each roster list the actual `ordinary_worked` intervals in order, including
ordinary work attracting a meal overtime payment. Exclude leave, time off,
overtime work, on-call and callbacks. An empty list confirms no ordinary work.
The calculator checks containment and overlap, sums ordinary time per shift,
requires at least four hours and then counts only full hours. Check attendance,
eligibility and exclusions before selecting `complete_rosters_and_ordinary_work`.

The Python entry point is `qas_ordinary.price_qas_night_coverage`.
`result.shifts` retains local roster times, the night flag, exact worked hours
and whole allowance hours. `result.ledger` uses the benchmark salary quote
only to value the allowance. Base pay, the separate shift allowance under
clause 26.1, overtime and all other premiums remain outside this result.

### Queensland EB12 experience increment

Use `mode: "eb12_experience"` with a reviewed `rule` and one or more
dated `cases` for one appointment and work pattern. The agreement source is
`qld-eb12`, jurisdiction `QLD` and classification `OO2` or `OO3`.
The release uses the named pay points as its quote components, for example
`OO2.4` and `OO2.4E`, with the applicable unit, dates, amounts and source
lineage. Supply the reviewed wage basis for that appointment, including any
applicable award floor, and the quantity allocated to each valuation date.

Full-time and part-time assessments use 24 completed salary months at the
top ordinary point. Casual assessments require 24 salary months at the
declared point, 24 months of continuous service with the same employer, and
2,400 ordinary hours in that classification. Supply continuous months from
the reviewed contract history. The review treats a gap between contracts
as a break when it exceeds three months after excluding public holidays.
Salary months and hours in the classification are distinct inputs. Each
case carries the assessment and evidence date and requires complete
reviewed history.
[EB12 clause 13.1, PDF p. 47](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb157.pdf#page=47)

The method selects one point for each valuation date and prices it through
the shared unit-quote calculation. A verified unmet threshold selects the
declared ordinary point. Missing history or a missing applicable quote
raises an error. Valuation dates and quantities come from the caller's
assessment of the applicable pay period. A synthetic public-service OO2
case with equal half-fortnight exposures before and after its reviewed
progression uses AUD 2,683.90 and AUD 2,712.40. The exact total is AUD
`53963/20`.
[Published operational rates](https://www.health.qld.gov.au/hrpolicies/wage-rates/operational)

## NSW nursing ordinary shifts

Use `nsw_nursing_shifts` or `price_nsw_nursing_shifts` to cost ordinary
paid work for one reviewed worker. The result includes the base salary
share. Adding it to a full salary or to rest protection for the same
hours would double count pay.

Use the same accepted NSW AUD weekly salary quotes and Sydney holiday
calendar as [recall](#nsw-nursing-recall-after-leaving). Set `pay_basis`
to `weekly_salary_only_38h` only after checking the divisor and absence
of all-purpose additions. Supply `quantity_kind`, `roster_review` and
true `eligibility_verified` and `history_complete` declarations.
Check coverage, roster limits, other assignments, substitution dates and
payroll decisions against the [held edition](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nsw-nursing-ordinary-shift-evidence--18-december-2026).

Supply `shifts` in order with distinct `shift_id` values and offset-aware
`starts_at` and exclusive `ends_at`. Use the full shift for the start
band. Supply `unpaid_meals` as disjoint internal intervals of 30 to
60 minutes. Include `meal_review` whenever there is an unpaid meal or
the shift spans over five hours. Check paid breaks separately. Pricing
uses elapsed paid time, up to ten hours for day and afternoon starts or
eleven for night starts. For shorter engagements and cancellations
see [minimum payments](#nsw-nursing-minimum-payments).

| Sydney start on a weekday | Extra on ordinary hours |
| --- | --- |
| 04:00 to before 06:00 | 10% |
| 06:00 to before 10:00 | None |
| 10:00 to before 13:00 | 10% |
| 13:00 to before 16:00 | 12.5% |
| 16:00 to before 04:00 | 15% before the reviewed change, then 20% |

For the last band supply `night_periods` when the weekday premium
applies. Include the complete fortnightly boundaries at Sydney midnight
covering 1 July 2025 through the end of the first full period starting
on or after that date. The comparison uses the shift start for the
night percentage, even across the change. The weekly salary follows
each paid date. A Sunday night continuing into Monday retains the
original start band on Monday.

Choose one `basis` for the roster. For the two under-38-hour cases the
weekday shift premium requires a start before 06:00 or a finish after
18:00. Weekday casual loading adds ten percentage points separately.
Saturday and Sunday replace those additions with total factors of
1.5 and 1.75. A worked public holiday overrides both, including inside
a part-day holiday.

| Basis | Worked holiday calculation |
| --- | --- |
| `full_time_seven_day` | 1.5 times ordinary salary |
| `full_time_four_week` or `permanent_part_time` | Supply `holiday_election` for a shift with paid holiday work |
| `casual_under_38h` | 2.5 times ordinary salary without casual loading |

With `leave`, price 1.5 times actual holiday hours and account for
leave separately. With `cash`, price base hours worked plus 1.5 times
at least four holiday hours. The minimum adds premium only. For either
election use one shift per worked holiday and one holiday date per shift.
Multiple starts or dates need review. Omit the election in all other cases.

For example, the [fictional roster](../tests/test_nsw_nursing_on_call.py)
pays a casual worker AUD 40 per base hour from Friday 21:00 to Saturday
03:00 with a 23:45 to 00:15 unpaid meal. At the later night rate, Friday
costs AUD 143 and Saturday costs AUD 165. The two price rows correspond
to 5.5 hours worked. Each `segments` entry records the paid interval,
total multiplier and any separate holiday minimum balance.

## NSW nursing minimum payments

Use the same `nsw_nursing_shifts` request and weekly salary basis.
Check the [held provisions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nsw-nursing-minimum-payment-evidence--18-december-2026)
and record the payroll decision in a nonblank `review` on each
`minimum` or `cancellation`. These are comparison inputs. Confirm the
applicable pay treatment before using either calculation.

For a worked `permanent_part_time` or `casual_under_38h` start with
less than two paid hours after unpaid meals, supply `minimum`.
Omit it for all other starts. Choose its `rate` for the balance only.

- `ordinary` uses base pay plus the weekday casual loading where
  applicable. Weekend and holiday balances use base pay.
- `segment` uses a paid segment's multiplier. A worked holiday rate
  cannot be extended to this balance.

If the paid time splits into multiple segments, include an offset-aware
`at` inside the chosen paid segment. A meal or the exclusive end is
invalid. Omit `at` for a single segment. For example, a fictional
part-time worker earning AUD 40 per hour who works one holiday hour
with `cash` and an ordinary balance receives AUD 80 in base pay and
AUD 240 in holiday premium. Only one hour counts as work.

For an employer cancellation, supply `cancellation` instead of
`minimum` or `holiday_election`. Keep the scheduled start and end.
Include offset-aware `rostered_at` and `notified_at` in that order,
both strictly before the start. Notice uses elapsed time. At or above
the threshold the result is a zero payment.

| Cancellation `kind` | Reviewed employment | Notice below | Payment in this comparison |
| --- | --- | --- | --- |
| `rostered_overtime` | Full-time, either basis | 24 hours | Four base hours at the scheduled start |
| `additional_part_time` | Permanent part-time additional shift | 24 hours | Four base hours at the scheduled start |
| `casual_engagement` | Casual under 38 hours | Two hours | Two hours at scheduled rates |

For a late casual cancellation, count the first two scheduled paid
hours, excluding planned unpaid meals. Apply the ordinary meal review
rules to the schedule. If fewer than two paid hours were scheduled
and they split across segments, include `balance_at` inside the chosen
paid segment. Omit it otherwise. Omit meal inputs for timely notices
and base-only cancellations.

Payment rows have equal start and end instants and zero `worked_hours`.
A positive `guaranteed_hours` records unworked pay. The separate
`holiday_top_up_hours` attracts the extra holiday premium only.
For hours actually worked, use [worked overtime](#nsw-nursing-worked-overtime).

## NSW nursing worked overtime

Use `nsw_nursing_shifts` for reviewed full-time cash overtime with
either full-time basis. Check the [held terms](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nsw-nursing-worked-overtime-evidence--18-december-2026).
Record authorisation, ordinary hours, break decisions and the grouping
of overtime in `roster_review`. Keep the ordinary shift at its normal
start and end so that the extension cannot change its shift band.
Enter each overtime interval once with its own `shift_id` and set
`overtime` on that interval only.

| Value | Required position in the roster |
| --- | --- |
| `cash_before` | Ends at the start of a worked ordinary shift |
| `cash_after` | Begins at the end of a worked ordinary shift |
| `cash_day_off` | Separate overtime shift on a rostered day off |

Extensions must touch only their normal shift. Keep any paid meal
time inside the interval. Include `meal_review` for more than two
hours after normal duty. The review requirement for shifts over five
hours still applies. Only day-off overtime accepts `unpaid_meals`.
Omit `minimum`, `holiday_election` and `cancellation` on overtime.

Each overtime interval starts its own two-hour count. Unpaid meals
pause it. A salary change, midnight or part-day holiday does not
reset it. Sunday pays twice the base rate and holiday time pays
2.5 times. Other time pays 1.5 times for the first two paid hours
and twice thereafter. The `overtime` segments report actual work.
No shift loading, holiday minimum or recall guarantee is added.

For example, at a fictional AUD 40 base rate, a Monday 08:00–16:00
shift with eight paid hours costs AUD 320. An hour before the shift
adds AUD 60. Three hours after it including a paid meal add AUD 200.
The total is AUD 580. A separate return after departure belongs in
the recall calculation. Review meal money separately. Exclude special
rosters, multiple assignments, time off in lieu and part-time or casual
overtime from this comparison.

## NSW nursing rest after worked overtime

On `nsw_nursing_shifts`, add `rest_window` to check the next ordinary
start. Use the same [window and response fields](#nsw-nursing-rest-after-recall)
as for a recall. Select the window that matches the actual work.

- For `between_shifts`, start at the end of the ordinary shift where
  `cash_after` begins. End at the next ordinary start.
- For `rostered_day_off` or `nonordinary_weekend_or_holiday`, supply
  `cash_day_off` and the 24 elapsed hours before the next ordinary
  start. Only work inside the window counts. The latter scope requires
  worked time on a weekend or holiday.

List any other actual duty once in `other_duty`. Leave cancellations,
unpaid meals and availability out of that list. End the worked roster
before the next ordinary shift. Put any reviewed response in
`rest_window.next_shift` only. Assess pre-shift extensions separately.

Read `result.rest` for the longest break and any deadline. The original
roster total stays in `result.prices`. A priced following shift appears
once in `result.rest.payment.prices`. For example, an extension ending
at 23:00 leaves nine hours before an 08:00 start. With a ten-hour
requirement, release protects the first hour. If directed to work
until 09:00, that hour pays double and the break restarts at 09:00.
Omit `rest_window` to leave the rest question open.

## NSW nursing on-call periods

Use `nsw_nursing_on_call` or `price_nsw_nursing_on_call` for one worker on
the Sydney calendar under the [reviewed C10152 edition](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nsw-nursing-on-call-evidence--18-december-2026).
Use an accepted NSW AUD release with source ID
`nsw-public-nurses-midwives-award-2025` and the matching held file hash.
Each quote and period must fit within one July–June column from July 2025
through June 2028. Never split a period at midnight or a price change to
earn another minimum. Refer mixed-rate periods for separate allocation.

Supply `periods`, `quantity_kind` (`observed_use` or `analyst_assumption`),
`eligibility_verified` and `history_complete` (both true). Record the
grouping decision, appointment, leave exclusions and roster checks in
`roster_review`. Each complete, disjoint period needs a unique `period_id`,
offset-aware `starts_at` and exclusive `ends_at`, a `quote_id` and a `kind`.

| Kind | Required component | Quantity |
| --- | --- | --- |
| `ordinary` | `nsw-nursing-on-call-ordinary` | Started elapsed hours, minimum eight |
| `rostered_day_off` | `nsw-nursing-on-call-rdo` | Same hours, with `rdo_agreement` |
| `meal_break` | `nsw-nursing-on-call-meal` | One directed break |

Use `hour` for the first two rates and `break` for the third. For a rostered
day off, document the exception agreement and how the conflicting clause
reference was resolved. Exclude unresolved cases.

Only add `counselling` for an approved emergency telephone roster outside
ordinary hours. Provide `roster_evidence` and the number of qualifying
`calls`. For positive counts, supply `ordinary_hour_quote_id` for a separate
`nsw-nursing-ordinary-hour` quote excluding penalties. One supplement covers
all calls. It pays one, two or three hours based on elapsed availability
in eight-hour bands up to 24 hours. Record the interpretation in the
review and supply `boundary_hours` only for positive counts at exactly
eight hours (1 or 2) or sixteen hours (2 or 3). A two-hour roster with
five calls therefore pays eight on-call hours plus one ordinary hour.

Keep call-outs, expenses, actual work and rest eligibility separate.
The [synthetic CLI cases](../tests/test_nsw_nursing_on_call.py) exercise
the request and separate charge rows.

## NSW nursing recall after leaving

Use `nsw_nursing_recall` or `price_nsw_nursing_recall` to price a reviewed
series of distinct workplace returns. Each qualifying return starts a new
overtime shift in this scenario. Keep [availability and telephone counselling](#nsw-nursing-on-call-periods)
separate. Two calls during one attendance do not establish two returns.

Use the [C10152 source and eligibility checks](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nsw-nursing-recall-sources--18-december-2026).
Supply one worker's accepted NSW AUD weekly `salary` quotes, each within
one July rate year. The release must also cover the calendar source
throughout its stated interval. Supply the following request fields.

- Set `basis` to `full_time_cash_38h_salary_only` only after confirming this
  appointment and calculation basis. Record the decision and any rest,
  shift and break checks in `roster_review`. Both `eligibility_verified`
  and `history_complete` must be true.
- Supply a complete `calendar` using the existing `HolidayCalendar`
  format, with NSW jurisdiction, Sydney timezone (`Australia/Sydney`),
  locality, version, source hash and applicable full or part-day holidays.
  Resolve employer-specific dates and substitutions before pricing.
- Set `quantity_kind` to `observed_use` or `analyst_assumption`. Observed
  duty must fall within the release knowledge date. Derived weekly
  fractions remain assumptions in either case.
- Each entry in `recalls` needs a unique `recall_id` and offset-aware
  `left_at`, `starts_at` and exclusive `ends_at`. The departure must fall
  at or after the previous duty ended and before this attendance.
  Include paid meal time in the duty interval and document `meal_review`
  for duty over four hours. This mode does not add meal money.

The calculation measures elapsed work and applies one four-hour floor
per return. Sydney midnights and part-day holiday boundaries split rates
without restarting the first two hours. Public holiday time receives
2.5 times the base rate, Sunday time twice the base rate, and other time
1.5 times for the first two hours and twice thereafter. For a short
return crossing a boundary, set `minimum_at` to a reviewed instant inside
the attendance to select the rate for the remaining guarantee. Omit it
otherwise. The guarantee uses the tier remaining after actual work.

For example, two separate Monday returns lasting 15 and 10 minutes cost
AUD 560 on a fictional AUD 1,520 weekly salary. Each return gives seven
rate-weighted hours. The [worked example](../tests/test_nsw_nursing_on_call.py)
retains 25 minutes of duty and 455 minutes of minimum payment additions.
Each `segments` entry corresponds to one exact price row. Do not carry
guarantee additions into working hours or rest calculations.

## NSW nursing rest after recall

Use `nsw_nursing_rest` or `price_nsw_nursing_rest` with a complete
[recall request](#nsw-nursing-recall-after-leaving) in `recall` and a
reviewed `window`. This mode already prices the recalls. Do not add
their cost a second time.

- Set `basis` to `standard_roster`. Document the applicable
  [rest provision](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nsw-nursing-rest-evidence--18-december-2026)
  and roster in `review`. Give offset-aware `starts_at` and `ends_at`.
  For `scope` of `between_shifts`, use the end of ordinary work and
  the next ordinary start. For `rostered_day_off` or
  `nonordinary_weekend_or_holiday`, use the 24 elapsed hours immediately
  before that start. The latter needs actual weekend or holiday recall.
- Set `history_complete` to true only after checking all actual work.
  Supply disjoint intervals of `other_duty` or an explicit empty list.
  Exclude the recalls already listed, on-call availability, telephone
  counselling and minimum payment additions.
- The longest continuous break qualifies at ten hours. Only use
  `exception` of `management_agreement` or `shift_exchange` with
  `exception_evidence` for an eight-hour threshold.

The result gives `longest_hours`, `required_hours`, `sufficient` and,
if short, the initial `rest_until`. Omit `next_shift` for assessment
alone. A shortfall does not prove an instruction to work.

To price the next shift after a shortfall, supply `next_shift` with
`starts_at` equal to the window end, exclusive `ends_at`, `evidence`
and an `action`. Use `released` for ordinary pay during the protected
absence, or `directed` with `directed_until` for double pay until
release. The latter restarts the break at release. Use
`payment.rest_until` for that revised deadline. The payment includes
any remaining ordinary work once.

Only price a reviewed ordinary weekday day shift of at most ten hours
starting from 06:00 to before 10:00 in Sydney, without other premiums.
Declare all `unpaid_meals` as 30–60 minute intervals after directed work.
Supply `meal_review` for any breaks or a shift over five hours.
Resolve worked meals, premium shifts and special rosters separately.
See the [synthetic examples](../tests/test_nsw_nursing_on_call.py).

## SA medical scientist first aid

Use `sa_first_aid` with the units CLI or call
`price_sa_first_aid(release, request)` from
`microcosting_healthworkforce.sa_first_aid`. First verify the appointment,
eligibility, pay period and [award edition](../conductor/reviews/sa-2022-workbook-source-reconciliation-20261106.md#first-aid-allowance-comparison--18-december-2026).
Supply a single SA release in AUD with the accepted first aid quote for
the whole week. The component is the registered source ID followed by
`-first-aid-weekly` or `-first-aid-hourly`.

Set `week` to a complete [exposure window](started_units.md) for one
officer, from local midnight to midnight seven calendar days later in
Adelaide. Use the first date as `valued_on`. Enter the periods when the
officer had to be available, even if nobody needed treatment. Count each
local date once. A stop at midnight excludes the next date.

| Required dates | Selected quote | Required `hour_grouping` |
| --- | --- | --- |
| Three or more | One week | `null` |
| One or two | Started hours | `local_day` or `week` |
| Confirmed none | Zero hours | `local_day` or `week` |

For example, the following fictional week specifies two hours under daily
grouping. The same intervals give one hour under weekly grouping. The
selected release must contain the matching quote ID.

```json
{
  "mode": "sa_first_aid",
  "hour_grouping": "local_day",
  "week": {
    "window_id": "fictional-week",
    "resource_id": "fictional-officer",
    "starts_at": "2026-03-30T00:00:00+10:30",
    "ends_at": "2026-04-06T00:00:00+09:30",
    "valued_on": "2026-03-30",
    "quote_id": "hour",
    "intervals": [
      {"interval_id": "a", "starts_at": "2026-03-30T09:00:00+10:30", "ends_at": "2026-03-30T09:20:00+10:30"},
      {"interval_id": "b", "starts_at": "2026-03-31T09:00:00+10:30", "ends_at": "2026-03-31T09:40:00+10:30"}
    ],
    "no_exposure_confirmed": false,
    "eligibility_verified": true,
    "history_complete": true,
    "input_kind": "analyst_assumption",
    "basis": "Fictional required first aid availability",
    "evidence_id": "fictional-roster",
    "evidence_sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
    "known_on": "2026-05-01"
  }
}
```

The result retains exact elapsed microseconds per date and one charge.
The two hourly grouping choices are assumptions even for observed
intervals. Neither assumes separate payments per fragment. Keep the
hours and weekly payment mutually exclusive. Review any rate change
within a week separately. Missing history cannot stand in for zero.

## SA Consultant telephone and telemedicine additions

Use `mode: "sa_remote_contact"` with a complete eligible remote-call or
immediate-call roster under the signed 2022 agreement. The request needs
`period_id`, aware `starts_at` and `ends_at`, `roster_kind` of `remote_call`
or `immediate_call`, `eligibility_verified` and `history_complete` set to
true, and `quantity_kind` and `basis` for the evidence. The two arrays
hold the original observations.

- Each `calls` entry supplies a unique `call_id`, aware `received_at`
  and a reviewed `led_to_recall` decision. The fourth and subsequent calls
  that end without recall or immediate recall each earn 15 minutes.
- Each `telemedicine` entry supplies a distinct `interval_id` and aware
  `starts_at` and `ends_at` for qualifying work from home. Intervals must be
  disjoint and inside the roster. At 30 cumulative minutes, all worked time
  earns the addition, including eligible totals under three hours.

[Signed agreement, clauses 40.1–40.2](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=27)

Pass `hourly_basis_quote_id` and `schedule_4_1_quote_id` for distinct
accepted hourly quotes. The latter uses the held signed edition and the
applicable Steps 1–4 or Senior Steps 5–9 Schedule 4.1 amount. Both quotes
must cover the roster's Adelaide dates. When the selected rates change
during a roster or eligible time needs a rounding decision, use reviewed
dated quantities with the existing `events` mode. [Schedule 4.1](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=51)

```sh
microcosting-healthworkforce-units \
  --release sa-reviewed-quotes.json --request sa-remote-contact.json \
  --output sa-contact-additions.json
```

With an illustrative AUD 120 hourly basis, a Steps 1–4 supplement of
AUD 19.24, four qualifying calls and two telemedicine intervals totalling
30 minutes, the exact additions are AUD 19.81 for telephone and AUD 39.62
for telemedicine. The output keeps both price components, the original
observations, the worked and payable quantities, and the rule ID.
Full payroll still requires an accepted hourly rate and evidence of its
interaction with the other earnings.

## SA Consultant procedural Medicare election

Mode `sa_medicare_recall` applies the reviewed procedural item terms while
retaining the original item quantities and their source-qualified quotes.
The [fictional example and limits](recall_windows.md#sa-consultant-procedural-medicare-election)
show the request, exact amounts and unresolved payroll interactions.
The existing snapshot mode also supports a [reviewed consultation-only
arithmetic example](recall_windows.md#sa-consultant-consultation-only-medicare-election).

## SA Consultant recall vehicle travel

Use `mode: "sa_recall_vehicle"` to select reviewed actual or deemed
private-vehicle recall distances and price them with dated kilometre quotes.
The [vehicle travel example](recall_windows.md#sa-consultant-private-vehicle-recall-travel)
documents the required source, evidence and fictional runnable inputs.

## NT medical meal occasions

Use `nt_medical_meals` for one reviewed NT medical appointment. The mode
covers meal dates from 20 October through 31 December 2026. It prices only
the meal payment. Keep overtime pay, missed-break wages and catering costs
separate. Review any overlap between routes before choosing one per occasion.

The AUD release needs verified coverage for the same employer and classification
under both `nt-medical-2026-schedule-1-2` and
`nt-allowances-determination-reissued-held`. Use the exact editions in the
[source register](../conductor/reviews/workforce-public-sector-sources.json)
and an accepted `overtime-meal` quote of AUD 27 per `break` from the
[reissue](../conductor/reviews/workforce-nt-medical-determination-source-rates.json).
Check that no agency rate overrides it. The supplied candidate files leave
applicability unresolved. The [test fixture](../tests/test_nt_medical_meals.py)
shows a fictional scope with a quote ID of `meal`.

This fictional request prices one evening meal at AUD 27.

```json
{
  "mode": "nt_medical_meals",
  "quote_id": "meal",
  "agency_override": false,
  "quantity_kind": "analyst_assumption",
  "public_holidays": [],
  "occasions": [{
    "clause": "38.1a",
    "day": "2026-11-10",
    "period": "evening",
    "attendance": {
      "starts_at": "2026-11-10T17:00:00+09:30",
      "ends_at": "2026-11-10T19:00:00+09:30"
    },
    "ceo_no_return_home": true,
    "continuous_without_meal": true,
    "basis": "Fictional directed extra duty starting at ordinary finish"
  }]
}
```

Use offset-aware instants. Name the Darwin date on which the window starts.
The windows are `midnight` (00:00–01:00), `morning` (07:00–09:00), `midday`
(12:00–14:00) and `evening` (18:00–19:00). Each date and window can occur
once in a request, even across clauses. Reconcile separate requests before
combining them. Supply actual duty or its explicit scenario equivalent without
any minimum-payment extension.

For clause 38 confirm the authorising CEO's return-home assessment with
`ceo_no_return_home`. For routes b–d include an unpaid `meal_break` with
the same timestamp fields as `attendance` and set `break_payable` to false.
The method only handles breaks wholly inside the selected window.

| Route | Reviewed facts and timing |
| --- | --- |
| 38.1a | Start at ordinary finish, confirm continuous extra duty without a meal and work through the next full window. |
| 38.1b | Give ordinary finish as `ordinary_boundary`, followed by the break and then additional duty. |
| 38.1c | Include the break within the attendance. Confirm `additional_to_weekly_hours` and declare `rostered_day_off`. Weekdays require a declared holiday or rostered day off. |
| 38.1d | End the extra duty before the break. Supply ordinary start as `ordinary_boundary` after the break. |
| 48.13 | Supply authorised overtime spanning the full recognised window on a weekend or declared holiday. Confirm `unpaid_break_impracticable`. Use `outcome` of `meal_provided` for zero cash or `meal_unavailable_cash_approved` only when provision was impossible and the Director of Medical Services or delegate approved payment. |

The caller verifies the recognised period, approval, dates, scope and reason
in `basis`. Unresolved cases require review outside this method. See the
[medical agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=51)
at PDF pages 51, 62 and 139 and the
[reissued determination](https://ocpe.nt.gov.au/__data/assets/pdf_file/0010/1605979/determination1-2026-re-issued-annual-review-allowances.PDF#page=2).

## NT clinical advice by telephone

Use `nt_clinical_advice` for a reviewed, after-hours restriction under
clauses 51.8(c) and 51.9(c). Select Night or Day/Night from the approved
roster. Each period costs one unit, including all calls. Record the
CEO direction or permitted subsequent written approval. Check eligibility
and any alternative payment arrangements before using this mode. A roster
with routine workplace recalls needs separate review.

Use an accepted NT AUD release. Match `source_sha256` and both the unit
and component of each selected `nt-medical-2026-schedule-1-2` quote.
The `night` unit selects `telephone-advice-night` and `day_or_night`
selects `telephone-advice-day-or-night`. Supply distinct IDs, ordered
periods without overlap, offset-aware times and nonnegative call counts.
One quote must cover the full period in Darwin time. Review a rate change
within a period before pricing it. Splitting the period could pay it twice.

In this fictional request the first period costs AUD 195 for zero calls
and the second AUD 235 for seven calls. With those accepted quotes the
total is **AUD 430**. Use the quote IDs of your reviewed release.

```json
{
  "mode": "nt_clinical_advice",
  "source_sha256": "2e7a4f330c6debc74fbfa9468f61cc7abf4222a34ab1cf3832c19e4d8397c9b3",
  "quantity_kind": "analyst_assumption",
  "approval_evidence": "Hypothetical approved direction for the indicated periods",
  "periods": [
    {
      "starts_at": "2026-11-16T08:30:00Z",
      "ends_at": "2026-11-16T22:30:00Z",
      "interval_id": "night",
      "unit": "night",
      "quote_id": "allowance:nt-medical-2026-schedule-1-2:telephone-advice-night:night:2026-11-16",
      "calls": 0
    },
    {
      "starts_at": "2026-11-16T22:30:00Z",
      "ends_at": "2026-11-17T22:30:00Z",
      "interval_id": "day_or_night",
      "unit": "day_or_night",
      "quote_id": "allowance:nt-medical-2026-schedule-1-2:telephone-advice-day-or-night:day_or_night:2026-11-16",
      "calls": 7
    }
  ],
  "workplace_returns": null
}
```

Supply `workplace_returns` as `null` for no required attendance.
Otherwise supply one complete [medical overtime request](#nt-medical-salary-based-overtime)
with matching agreement digest and quantity kind. Each attendance must
use `duty` of `clinical_advice`, start within one restriction period and
finish by its end. A required return with zero work can still attract
the minimum. Keeping repeat returns together lets the overtime calculator
apply the continuous-duty ceiling once. The result retains the request,
`advice`, `overtime` and their combined `total`. Exclude ordinary pay
and keep [Second Roster](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-advice-and-second-roster-evidence--19-december-2026)
separate.

## NT medical salary-based overtime

Use `mode: "nt_medical_overtime"` for an assessed series of authorised
attendances under the 2026–2029 NT medical agreement. Supply the agreement
`source_sha256`, reviewed Darwin `public_holidays`, `basis` and
`quantity_kind`. Each attendance supplies a distinct `attendance_id`,
offset-aware `starts_at` and `ends_at`, and its reviewed `duty`.

| Duty | Payment basis |
| --- | --- |
| `continuous` | Actual overtime continuous with ordinary duty |
| `separate` | Actual overtime with a four-hour minimum |
| `immediate_roster`, `first_roster`, `clinical_advice` | Required workplace attendance with a three-hour minimum, including qualifying zero-work attendance |
| `training` | Approved out-of-hours training at single time in a separate series |

Provide an accepted NT AUD quote release and identify the Schedule 1.1
annual wage by `annual_salary_component`. Supply only distinct, applicable
annual quotes expressly included in overtime as `annual_salary_additions`.
Each selected quote has unit `year` and resolved effective dates. The
conversion uses the selected annual amounts times `6 / (313 × 38)` per
hour. Specialist First Roster workplace attendance uses
`nt_specialist_callback`. Report acting specialist appointments in
`holds_or_acts_as_specialist`.

Ordinary overtime uses 1.5 times the hourly rate on weekdays, twice on
weekends and 2.5 times on declared public holidays. A midnight crossing
values actual work on each civil date and applies one eligible minimum at
the higher rate. Select the reviewed `continuous_comparator` of
`actual_time` or `one_minimum`. The second method retains one floor at
the highest rate for the longest eligible guarantee in that comparison.
The ledger retains actual work, hypothetical gaps and each cap. Review
authorisation, continuity, any meal interruption disregarded under clause
48.11, included pay components and the comparator before submitting the
series. [NT medical agreement, clauses 48 and 51](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=61)

## NT Immediate Roster standby and emergency duty

Both modes take a reviewed NT AUD release with Schedule 1.1 annual salary
quotes and the held agreement `source_sha256`. Identify the selected salary
with `annual_salary_component` and any approved ordinary salary additions
with `annual_salary_additions`. Supply `eligibility_verified: true`,
`quantity_kind` and the review `basis`. Each interval uses aware
`starts_at` and `ends_at`. Its date comes from the Darwin calendar.

- For `nt_immediate_roster`, pass the approved and eligible `standby`
  interval and the actual `other_paid_periods`, with a distinct
  `interval_id` for each. The calculation subtracts the union of all paid
  overlaps within standby. It values the remaining time at 21% of the hourly
  salary, including qualifying higher duties as the only selected annual
  additions. The output keeps the original overlaps, eligible intervals
  and exact price ledger.
- For `nt_emergency_duty`, submit one reviewed emergency call outside
  restrictive duty and ordinary hours. Its first notice came on or after
  the end of the preceding ordinary shift. Confirm the scheduled shift
  start was retained. The ordered `periods` have distinct `interval_id` values and
  a `kind` of `outbound_travel`, `work` or `return_travel`.
  Supply the reviewed local `minimum_valued_on` within eligible work or
  travel, especially across a salary change. The result compares actual
  double-time work and necessary travel with one two-hour double-time
  minimum and returns the higher exact amount.

[NT medical agreement, clauses 51.9–51.10 and 52](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=66)

## NT remote-community excess travel cash

Use `mode: "nt_excess_travel_cash"` for a complete reviewed pay-period
claim under clause 53. Supply its inclusive `period_starts_on` and exclusive
`period_ends_on`, the accepted NT AUD salary quote and the agreement hash.
Set `history_complete`, `eligibility_verified` and `time_off_unavailable`
to true for the assessed cash route. Use `basis` for the approved scope,
including the remote-community travel assignment and the cash decision.

Provide one entry in `days` per reviewed Darwin-local remote-community travel date. Each
entry records `day`, `on_duty_hours`, `excess_hours` outside ordinary
duty, and `already_paid_excess_hours` covered by an overlapping overtime,
penalty or comparable payment. The supplied overlap is the duration of
that paid time counted once.

The result retains the full on-duty travel total. It applies the
30-minute daily and 2.5-hour pay-period thresholds to on-duty travel.
Each qualifying day pays the uncompensated excess up to five hours at
single time, using the accepted salary quote for that date. The output
shows each day's cash hours and the exact unit-quote ledger.
[NT medical agreement, clause 53, PDF pp. 68–69](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=68)

## Contracted-service fees

The fictional cases supply already approved service items with fees exclusive
of GST. DVA's NL03 uses one fee per 28-day claim period with the tariff selected
by the claim-period start. The starts on 31 July and 28 August select AUD 235.45
and AUD 239.60, for an exact total of `9501/20` AUD. The NSW general care voucher
uses one item 011 examination on 28 August for `6161/100` AUD. The item code and
voucher class together identify the fee. The actual provider terms, patient or
client eligibility, approval and tax treatment remain case-specific.
[DVA provider notes](https://www.dva.gov.au/sites/default/files/2026-07/notes-for-community-nursing-providers-effective-july-2026.pdf#page=6) ·
[July tariff](https://www.dva.gov.au/sites/default/files/2026-06/community-nursing-schedule-of-fees-effective-1-july-2026.pdf#page=1) ·
[August tariff](https://www.dva.gov.au/sites/default/files/2026-07/community-nursing-schedule-of-fees-effective-1august2026.pdf#page=1) ·
[NSW voucher policy](https://www1.health.nsw.gov.au/pds/ActivePDSDocuments/PD2026_006.pdf) ·
[NSW voucher fees](https://www.health.nsw.gov.au/oralhealth/Factsheets/fee-for-service-scheme-schedule.pdf#page=1)

```sh
run=$(mktemp -d)
for case in dva-community-nursing-synthetic nsw-ohffss-dental-synthetic; do
  sample="examples/dapane/$case.json"
  jq '.release' "$sample" > "$run/release.json"
  jq '.request' "$sample" > "$run/request.json"
  microcosting-healthworkforce-units \
    --release "$run/release.json" --request "$run/request.json" \
    --output "$run/$case.json"
done
```

## DVA treatment fees

Each fictional case supplies the eligible paid service or component and its date.
The provider's registration, applicable card, covered service, approval and
fee terms must be established for an actual case.

| Case | Priced unit | Exact total AUD |
| --- | --- | ---: |
| Physiotherapy | One PH10 initial consultation in rooms, GST-free | `771/10` |
| Dental | One D011 comprehensive examination, exclusive of GST | `1301/20` |
| Medical | Base fee for one item 23 GP attendance | `1037/20` |
| Pathology | One item 65060 service billed by an eligible non-GP provider | `33/4` |
| Pharmacy | One approved 99647N weekly supply and one completed 99648P review | `110` |

The GP case prices the base component. Any Veterans’ Access Payment or other
loading needs its own eligibility and amount. The pharmacy case uses figures
from the DVA payment table on its capture date. The page leaves the operative
start unknown.
[Physiotherapy, PDF page 3](https://www.dva.gov.au/sites/default/files/2026-07/2026-Physiotherapists.pdf#page=3) ·
[Dentistry, PDF page 7](https://www.dva.gov.au/sites/default/files/2026-07/2026-Dentists-and-dental-specialists.pdf#page=7) ·
[GP, PDF page 7](https://www.dva.gov.au/sites/default/files/2026-11/Medical-services-fee-schedules-1-Nov-2026.pdf#page=7) ·
[Pathology, PDF page 56](https://www.dva.gov.au/sites/default/files/2026-11/Medical-services-fee-schedules-1-Nov-2026.pdf#page=56) ·
[Pharmacy fee table](https://www.dva.gov.au/providers/information-for-gps-other-primary-care-providers/medicines/help-clients-access-our-medicine-organiser-service#how-providers-are-paid)

The DVA schedule lists Aboriginal and Torres Strait Islander health item 10950
with the MBS fee and a blank DVA fee field. The eight ambulance links use the
published provider names. The actual payable DVA fee for item 10950 and the
applicable ambulance tariffs are open.
[Item 10950, PDF page 62](https://www.dva.gov.au/sites/default/files/2026-11/Medical-services-fee-schedules-1-Nov-2026.pdf#page=62) ·
[Ambulance provider list](https://www.dva.gov.au/providers/for-transport-providers#ambulance-services)

```sh
run=$(mktemp -d)
sample=examples/dapane/dva-treatment-fees-synthetic.json
for case in physiotherapy dental medical pathology pharmacy; do
  jq --arg id "$case" '.[$id].release' "$sample" > "$run/release.json"
  jq --arg id "$case" '.[$id].request' "$sample" > "$run/request.json"
  microcosting-healthworkforce-units \
    --release "$run/release.json" --request "$run/request.json" \
    --output "$run/$case.json"
done
```

## DVA supervised follow-up, access payments and coordinated care

| Case | Explicitly approved components | Exact total AUD |
| --- | --- | ---: |
| Supervised Aboriginal and Torres Strait Islander health services | One item 10987 follow-up and one separate item 10997 visit | `248/5` |
| GP attendance in Modified Monash Model 1 | One item 23 base fee plus an independently eligible 75870 Veterans’ Access Payment | `391/5` |
| Coordinated care with a practice nurse | One UP01 enrolment and one UP03 completed-period review | `21071/20` |
| Coordinated care without a practice nurse | One UP02 enrolment and one UP04 completed-period review | `5641/10` |

The November DVA vendor files give the supervised follow-up base amounts
as AUD 33.05 and AUD 16.55. The case assumes eligible separate services
performed by an Aboriginal and Torres Strait Islander health practitioner
under the billing practitioner's supervision. Item 23 uses its published
AUD 51.85 base fee. The access payment uses the full AUD 26.35 in the
scheduled-fee column, as required for the selected incentive. Its eligibility
and item selection are supplied separately.
[DVA vendor files](https://www.dva.gov.au/providers/fees-claims/fee-schedules-for-gps-and-specialists#software-vendor-files) ·
[DVA access payment table](https://www.dva.gov.au/providers/fees-claims/incentive-payments-for-health-providers#veterans-access-payment-vap) ·
[Item 10987](https://www9.health.gov.au/mbs/fullDisplay.cfm?type=item&q=10987&qt=item) ·
[Item 10997](https://www9.health.gov.au/mbs/fullDisplay.cfm?type=item&q=10997&qt=item)

The current XML and vendor workbook leave the DVA base-fee field empty
for 10950 and 81300 and list the MBS amount. The historical XML uses a
different field layout and has the same empty fields for those two items.
Its index labels the file as effective 1 July 2026 despite the November
filename. Use the current November schedule and published incentive terms
for the selected examples. [Historical vendor index](https://www.dva.gov.au/providers/fees-claims/historical-software-vendor-files)

In each coordinated-care case, 3 August is the first day of the completed
90-day period and the review's date of service. The published ready
reckoner's submit-after field is 1 November. The fictional submission uses
2 November, with approved enrolment and completed review supplied as
distinct quantities. Supplier eligibility, completion and submission
evidence are case inputs. [DVA programme and ready reckoner](https://www.dva.gov.au/providers/CVC-program)

```sh
run=$(mktemp -d)
sample=examples/dapane/dva-payable-fees-synthetic.json
for case in supervised-follow-up metro-gp-vap cvc-with-nurse cvc-without-nurse; do
  jq --arg id "$case" '.[$id].release' "$sample" > "$run/release.json"
  jq --arg id "$case" '.[$id].request' "$sample" > "$run/request.json"
  microcosting-healthworkforce-units \
    --release "$run/release.json" --request "$run/request.json" \
    --output "$run/$case.json"
done
```

## Output and exact arithmetic

The output envelope carries `schema_version: 1`, explicit `mode`, snapshot
`as_of` (null for other modes), `request_sha256` of the exact request-file bytes
and `result`. The pricing ledger retains the release identity and normalized release
hash, method, currency, knowledge date, each original quantity and selected quote,
source hashes/citations, exact row costs and total. Fractions are JSON strings;
use `Fraction(value)` when consuming a rational total. For highest mode, the
pricing ledger is nested under `result.prices`; selections and the scenario
flag are retained alongside it. Major-portion mode keeps the started-unit
ledger under `result.started.prices`. Do not parse totals as floats
or infer a currency-rounding or cents-allocation policy.

The request-byte hash changes with file formatting; the release hash represents
the library's normalized model serialization. Retain original inputs with the
output for reproducibility. Validation and serialization finish before exclusive
output creation. Existing output/input aliases are never overwritten. Invalid
mode, date, units, duplicate quantities or unqualified release inputs fail before
a result is created.

## Choosing the appropriate interface

Use the original `microcosting-healthworkforce` command for legacy workbook
compatibility, DSA and explicitly exploratory PSA. Use
`microcosting-healthworkforce-v2 --release ... --snapshot ...` for explicit
condition-based paid hours at a date, or `--activity ... --timezone ...` for a
timed activity split at effective condition/local-day boundaries.

Use the unit command for selected, unit-matched quantities at explicit valuation
dates or a documented supported mode. It does not allocate a quantity spanning a
price change, infer resource hours from an ordinary roster, infer unreviewed
overtime/recall/leave rules, select component inclusions or combine ledgers
automatically. A timed roster or stateful rule must
first be evaluated by the relevant supported library method with complete history.
Review duplicate economic costs, allowance inclusion and paid/productive capacity
before combining outputs. PSA remains a separate uncertainty layer.

See [the library guide](costing_v2_foundation.md),
[leave pricing](leave_pricing.md) and
[whole-window annualised comparisons](annualised_pay.md) for the supported
calculation boundaries. National source coverage, actual worker applicability,
unknown workbook meanings and scientific PSA validation remain separate gaps.

## NT health standby

Use `nt_health_standby` for one reviewed period of home standby requiring
immediate recall. The two supported source IDs refer to NTPS Schedule 3
clause 14 and the Aboriginal Health Practitioner agreement clauses 63–64.
[Check the applicable agreement and evidence](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-health-standby-evidence--18-december-2026)
before pricing. Use the separate medical Immediate Roster mode for that
arrangement. Keep on-call duty and any attendance minimum separate.

The NT AUD release needs verified coverage for the cited agreement and
an accepted `nt-standby-ordinary` quote for each Darwin date touched by
the period. The default unit is `hour`. Supply the reviewed basis after
resolving the By-law 38 ceiling. Record the calculation in the quote
citation and identify the review in `ceiling_evidence`. The calculator
applies the half-rate factor itself. Leave the case unpriced if the
ceiling, eligibility or paid time is unknown.

For this fictional example the ordinary hourly basis is AUD 40 on
16 November and AUD 48 on 17 November. Save this as the request and
pass it with the corresponding release to the units command.

```json
{
  "mode": "nt_health_standby",
  "source_id": "nt-general-2025-2029-schedule-3-health",
  "normal_start": "2026-11-16T07:00:00+09:30",
  "last_start": "2026-11-16T09:30:00+09:30",
  "standby": {
    "starts_at": "2026-11-16T21:00:00+09:30",
    "ends_at": "2026-11-17T01:30:00+09:30"
  },
  "other_paid_periods": [
    {
      "interval_id": "example-overtime",
      "starts_at": "2026-11-16T21:00:00+09:30",
      "ends_at": "2026-11-16T21:30:00+09:30"
    },
    {
      "interval_id": "example-travel",
      "starts_at": "2026-11-16T23:15:00+09:30",
      "ends_at": "2026-11-16T23:45:00+09:30"
    }
  ],
  "eligibility_verified": true,
  "paid_history_complete": true,
  "quantity_kind": "analyst_assumption",
  "basis": "Fictional approved roster with continuous readiness",
  "ceiling_evidence": "Fictional review of both daily bases under By-law 38"
}
```

The later ordinary-duty start is 09:30. The first 14 hours end at 23:30.
The calculator removes the union of other paid periods and splits the
remaining time at that boundary and at local midnight. It charges 3/8
of an ordinary hour per eligible hour inside the first 14 hours and
1/8 outside. For this example, 1.75 × 3/8 × 40 plus 0.25 × 1/8 × 40
plus 1.5 × 1/8 × 48 gives **AUD 36.50**. Each returned interval corresponds
to one price row. End times are exclusive.

Supply time zone offsets and keep each case within the 24 hours from
the later start. Review any further window independently. Provide
`other_paid_periods` as an empty array only after confirming there are
none. Confirm eligibility for the entire restriction, including readiness
and compliance with instructions. Do not split a failed readiness period
into smaller claims.

### Use a reviewed annual salary for standby

For a full-time annual basis, use `year` quotes for the same component
and add `"full_time_minutes_per_week": 2280` to the example request for
a 38-hour week. This selects only annual prices. Omit the field to
keep hourly pricing. A missing quote for the selected unit fails even
if the other unit is present.

Confirm the applicable full-time week under the
[agreement and schedule](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-health-hours-and-schedule-d--18-december-2026).
Use 2,280 minutes for the practitioner reference. The general NTPS
agreement lists 2,205, 2,250 and 2,280 minutes. Supply only the value
confirmed for the reviewed appointment. Keep a part-time employee's
rostered hours separate from the full-time salary divisor.

For each priced portion the calculator multiplies the weighted hours
by `12 × 60 / (313 × 2 × full_time_minutes_per_week)`. The quantity
is an exact fraction of the annual quote. This preserves the printed
salary through the last multiplication. Split the review if the weekly
basis changes. Retain evidence of the ceiling assessment and the
effective salary, including any confirmed inclusions, for each date.

## NT annual allowances

Use `nt_annual` with the units CLI for an independently reviewed NT
appointment. The development, electricity and preserved cases below
apply from 9 April through 31 December 2026. For 1 January, see
[recreation loading](#january-recreation-loading). Set `as_of` to the
first day of the electricity or health duties fortnight, the charge date of the single
development claim or the date of an annual reference check.

For development, electricity and preserved cases, the AUD release needs
verified source coverage for both `nt-general-2025-2029-schedule-11` and
`nt-allowances-determination-reissued-held`. Supply an accepted quote
from the determination, with unit `year`, the component below and the
published amount. The CLI checks both edition hashes and the dates.
An agency override, an earlier credit or a later adjustment needs
separate review. Never grant coverage by copying the candidate grid.

This fictional case uses a reviewed professional appointment with
36 months of service on 1 January. The annual ceiling is AUD 1,000
after the half-time adjustment. A single approved claim includes
AUD 110 of other costs and AUD 900 of conference airfare. The travel
limit is AUD 500, giving a reimbursement of AUD 610.

```json
{
  "mode": "nt_annual",
  "as_of": "2026-11-15",
  "eligibility_evidence": "Fictional professional appointment and approved costs",
  "no_agency_override": true,
  "case": {
    "kind": "development",
    "service_months_at_january_1": 36,
    "contracted_share": "1/2",
    "other_approved": "110",
    "conference_airfare": "900",
    "sole_claim": true,
    "approval_evidence": "Fictional attendance, receipts and annual claim review"
  }
}
```

- **Development** uses `nt-2026-development-lower` below 36 completed
  months and `nt-2026-development-upper` from 36 months. Six through
  eleven months use half the lower ceiling. Supply the reviewed contracted
  share. Enter travel only in the airfare field. Both expense lines belong
  to one claim. The caller checks eligibility, attendance, expenses and
  prior claims. Exclude advances and multi-year arrangements.
- **Electricity** uses `kind` equal to `electricity`. Supply the reviewed
  locality `category` as `special`, `1`, `2` or `3`. The `basic` basis
  selects `nt-2026-electricity-basic-<category>`. A reviewed `dependant`,
  `shiftworker` or `after_hours` basis selects
  `nt-2026-electricity-dependant-after-hours-<category>` once.
  Confirm `meter_and_charges_verified`. Supply `contracted_hours`,
  `full_time_hours` and `nonservice_unpaid_hours` for one complete
  fortnight. The CLI subtracts the last quantity from contracted hours
  and divides by full-time hours. Enter `periods_per_year` and
  `divisor_evidence` explicitly. Check taxation and superannuation
  treatment separately.
- **Preserved** uses `kind` equal to `preserved` and component
  `nt-2026-preserved-nta`. Supply `commenced_on` from 1 August 1987
  through 29 May 2018 and `annual_review_evidence`. Both
  `continuous_receipt_since_2018_05_29` and `recognised_dependant`
  must be true. Exclude earlier cohorts and any interruption in eligibility.
  The annual quote remains visible and `payment` is null.

The [source review](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-annual-allowance-sources--18-december-2026)
records the separate timing and coverage requirements. The caller must
confirm the applicable instrument and any agency decision. Retain the
release with the returned fingerprint, case, agreement, quote and ledger.

### Community language allowance

Use `nt_annual` with `kind` set to `community_language` for a reviewed
2026 annual reference. The result carries the agreement and annual quote.
Payment and reimbursement fields stay null. Review the
[agreement and tier evidence](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-community-language-evidence--19-december-2026)
before selecting a date. The original comparison grids remain excluded
from direct pricing.

| Authority | Quote source | Date check |
| --- | --- | --- |
| `general_direction` | `nt-general-2025-2029-schedule-11` | Supply the actual payroll calendar. The first full fortnight on or after 10 August must agree with the printed 13 August start in Darwin. |
| `practitioner_approval` | `nt-ahp-2025-2029-approved-agreement` | Check the practitioner approval and Schedule D dates. Supply `calendar` as `null`. |

Use a separately accepted NT quote with unit `year` in AUD. Use component
`nt-2026-language-base` for `base` or `nt-2026-language-high` for `high`.
Split quotes at 13 August 2026. In the fictional high-tier example, the
12 August reference is AUD 2,472 and the 13 August reference is AUD 2,546.
The [installed comparison](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-community-language-replay--19-december-2026)
covers both tiers and agreements.

```json
{
  "mode": "nt_annual",
  "as_of": "2026-08-13",
  "eligibility_evidence": "Fictional appointment",
  "no_agency_override": true,
  "case": {
    "kind": "community_language",
    "authority": "general_direction",
    "tier": "high",
    "service": "additional_communication",
    "eligible_from": "2026-02-06",
    "review_before": "2027-01-01",
    "competence_expires_before": "2027-01-01",
    "language_and_duties_verified": true,
    "commencement_eligibility_verified": true,
    "decision_evidence": "Fictional reviewed scope and tier",
    "calendar": {
      "calendar_id": "NT",
      "complete": true,
      "boundaries": [
        "2026-07-30T00:00:00+09:30",
        "2026-08-13T00:00:00+09:30",
        "2026-08-27T00:00:00+09:30"
      ]
    }
  }
}
```

Use the inclusive `eligible_from` and the first excluded dates for
`review_before` and `competence_expires_before`. Bound the review by
any change in role, authority or tier. For paid leave use
`paid_leave_would_receive` only after checking the employee would
otherwise receive the allowance. Keep testing exceptions, work already
requiring the language, written translation and complex interpreting
outside this example.

### NT health duties

Use `nt_annual` for one regular full-time fortnight wholly within
6 February to 31 December 2026. Review [Schedule 3 coverage](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-health-duty-evidence--19-december-2026),
the duties for the entire period, commencement eligibility and agency
overrides. Use the NT general agreement `nt-general-2025-2029-schedule-11`
and an NT AUD release scoped to the reviewed employer and grade.
Each accepted `year` quote must cover the fortnight. Split prices on
13 August. Include consecutive Darwin fortnight boundaries covering
the requested dates, the 10 August trigger and the first full period
after it.

| Duty | Component | Before 13 August | From 13 August |
| --- | --- | ---: | ---: |
| Sonographer | `nt-2026-sonographer` | 6,966 | 7,175 |
| Qualified post mortem assistant | `nt-2026-post-mortem-assistant` | 561 | 578 |

For sonographers, supply a second annual quote named for the grade
and one-based salary row, such as `P2.5`. The reviewer must document
the actual placement and how the fifth increment maps to P2 row 5
or 6. The calculator checks the floor and the printed salary for
P2, P3, SP1 or SP2. It never chooses a higher point for the employee.

```json
{
  "mode": "nt_annual",
  "as_of": "2026-08-13",
  "eligibility_evidence": "Fictional appointment",
  "no_agency_override": true,
  "case": {
    "kind": "sonographer",
    "health_and_union_coverage_verified": true,
    "commencement_eligibility_verified": true,
    "full_time_duties_whole_period_verified": true,
    "point": 5,
    "minimum_p2_point": 5,
    "point_evidence": "Fictional placement and reviewed minimum",
    "calendar": {
      "calendar_id": "NT",
      "complete": true,
      "boundaries": [
        "2026-07-30T00:00:00+09:30",
        "2026-08-13T00:00:00+09:30",
        "2026-08-27T00:00:00+09:30"
      ]
    }
  }
}
```

With a fictional P2 appointment and an AUD 110,038 base, the
[installed example](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-health-duty-replay--19-december-2026)
returns `salary.annual` of AUD 117,213 and `salary.fortnight` of
`1406556/313` AUD. The allowance-only `payment` of `86100/313` AUD
is already included. Adding it again would double count the allowance.

For `post_mortem_assistant`, replace the three point fields with
`qualification` (`specified_diploma` or `commissioner_equivalent`),
`qualification_evidence` and `non_lump_income_verified` set to true
after review. Use the reviewed Schedule 3 grade (PH2–PH9, T1–T6,
P1–P3, SP1–SP2 or AO2). Only the annual allowance quote is needed.
The result gives its fortnightly payment at 12/313 of the annual rate.
It omits the salary breakdown and any per-body or examination charges.

### NT health events

Use `nt_health_events` for one employee and one reviewed NT AUD
release. Supply one or more occurrences dated from 6 February through
31 December 2026. Use the same [Schedule 3 scope and calendar](#nt-health-duties)
as the annual cases. For each component below supply an accepted
quote covering the event date. Split the two price periods on
13 August. Review the [eligibility and source references](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-health-event-evidence--19-december-2026)
including any interaction with other allowances.

| Kind | Component | Unit | Before 13 August | From 13 August |
| --- | --- | --- | ---: | ---: |
| `body` | `nt-2026-body` | `body` | 44.00 | 45.30 |
| `post_mortem` | `nt-2026-post-mortem` | `post_mortem` | 17.30 | 17.80 |
| `security_shift` | `nt-2026-security-shift` | `shift` | 6.63 | 6.83 |
| `window_cleaning` | `nt-2026-window-cleaning` | `day` | 7.70 | 7.93 |

Use opaque keys with lowercase letters, digits, underscores or hyphens
and an alphanumeric first character. Never include names or case details.
For the same employee, carry forward earlier `quantity_id` values in
`prior_quantity_ids`. Supply an empty list only after checking there
are no earlier charges. The command cannot discover claims you omit.
Keep `analyst_assumption` separate from `observed_use`.

```json
{
  "calendar": {
    "calendar_id": "NT",
    "boundaries": [
      "2026-07-30T00:00:00+09:30",
      "2026-08-13T00:00:00+09:30",
      "2026-08-27T00:00:00+09:30"
    ],
    "complete": true
  },
  "health_and_union_coverage_verified": true,
  "commencement_eligibility_verified": true,
  "mode": "nt_health_events",
  "employee_key": "worker1",
  "no_agency_override": true,
  "eligibility_evidence": "Fictional duties, interaction and prior payment review",
  "quantity_kind": "analyst_assumption",
  "prior_quantity_ids": [],
  "events": [
    {
      "day": "2026-08-12",
      "kind": "body",
      "body_key": "b1",
      "role": "orderly",
      "required_handling_verified": true,
      "pathologist_determination": "Fictional qualifying determination",
      "payment_approved": true
    },
    {
      "day": "2026-08-13",
      "kind": "post_mortem",
      "examination_key": "x1",
      "preparation": "both",
      "required_preparation_verified": true,
      "non_assistant_verified": true,
      "cross_reference_review": "Fictional review of printed 8.7(a) and operative 8.8(a)"
    }
  ]
}
```

The [installed PH2 example](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-health-event-replay--19-december-2026)
returns AUD 44.00 and 17.80, totalling AUD 61.80 (`309/5`). Both
preparations count as one examination. The two IDs are
`worker1:body:b1` and `worker1:post_mortem:x1`. Reuse the same body
key across duties and dates, even if the price changes.

- A `body` role must be `orderly`, `clinical_photographer` or
  `post_mortem_assistant`. Record the examining pathologist’s decision
  and payment approval separately.
- For `post_mortem`, select `before_examination`,
  `burial_after_examination` or `both`. Exclude anyone performing
  post mortem assistant duties from the preparation payment.
- A `security_shift` requires a PH2 release, a `shift_key` and true
  values for `agency_orderly_verified` and
  `required_security_unit_contact_verified`. Confirm the hospital unit
  and the worked shift before supplying its valuation day.
- For `window_cleaning` confirm `exterior_multistorey_cleaner_verified`
  and set `access` to `scaffold` or `similar_device`. Combine qualifying
  work on one local date into a single entry, including a partial day.

### NT hourly groups and weeks

The [health events command](#nt-health-events) also accepts reviewed
time groups. Keep the same scope, calendar and price split. Prefix each
component below with `nt-2026-` and check the
[Schedule 3 conditions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-hourly-and-weekly-evidence--19-december-2026).
The two amounts in each row are AUD before and from 13 August 2026.

| Event kind | Component suffix | Unit | Before | From |
| --- | --- | --- | ---: | ---: |
| `high_cleaning` | `high-cleaning` | hour | 0.56 | 0.58 |
| `high_cleaning` | `high-cleaning-extra` | hour | 0.56 | 0.58 |
| `grease_trap` | `grease-trap` | hour | 0.80 | 0.82 |
| `confined_space` | `confined-space` | hour | 1.13 | 1.16 |
| `dirty_work` | `dirty-work` | hour | 0.80 | 0.82 |
| `leading_hand` | `leading-2-to-10` | week | 46.90 | 48.30 |
| `leading_hand` | `leading-over-10` | week | 70.00 | 72.10 |
| `toxic` | `toxic` | week | 10.40 | 10.70 |

For an hourly group supply all disjoint intervals for one duty on
one Darwin day. Review the grouping convention before setting
`single_day_group_verified`. The method supports one group per duty
and day. Keep other groupings and changes of height under review.
For high cleaning use the height above the nearest horizontal plane.
A window allowance on the same day precludes this calculation.

```json
{
  "calendar": {
    "calendar_id": "NT",
    "boundaries": [
      "2026-07-30T00:00:00+09:30",
      "2026-08-13T00:00:00+09:30",
      "2026-08-27T00:00:00+09:30"
    ],
    "complete": true
  },
  "health_and_union_coverage_verified": true,
  "commencement_eligibility_verified": true,
  "mode": "nt_health_events",
  "employee_key": "worker1",
  "no_agency_override": true,
  "eligibility_evidence": "Fictional duties, interaction and prior payment review",
  "quantity_kind": "analyst_assumption",
  "prior_quantity_ids": [],
  "events": [
    {
      "day": "2026-08-13",
      "intervals": [
        {
          "starts_at": "2026-08-13T08:00:00+09:30",
          "ends_at": "2026-08-13T08:30:00+09:30"
        }
      ],
      "grouping_evidence": "Fictional review of one whole group",
      "single_day_group_verified": true,
      "kind": "high_cleaning",
      "height_mm": 18001,
      "no_window_entitlement_verified": true
    }
  ]
}
```

In this [installed example](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-hourly-and-weekly-replay--19-december-2026)
the first 9 metres earn half an hour. The next full band and the
remaining millimetre add two half-hour units. The exact price is
AUD 0.87. Time itself stays fractional. Carry forward both quantity IDs.

- For grease traps set `required_cleaning_verified`. For confined
  spaces set `behind_stove_verified` only for the specified cleaning
  or scraping duty. Round the group’s combined elapsed time up once.
- For dirty work supply `agency_decision` and confirm
  `outside_normal_duties_verified`. The calculator retains exact elapsed
  hours. Check any interaction with another rate independently.
- For a whole week use its reviewed first local date and set
  `full_week_verified`. Leading hands require PH2, an
  `appointment_verified` decision and a stable `employees` count of
  at least two. Toxic handling requires `agency_decision` and
  `required_outside_normal_duties`. The seven dates must use one quote.
  The method rejects overlapping weeks for the same duty. It does not
  infer the employer’s week, partial payments or all-purpose additions.

### NT special functions

Use `nt_special_functions` to compare a full-time PH2 day with the
same day at the usual rate. The [NT health scope](#nt-health-duties)
and [source checks](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-special-functions-evidence--19-december-2026)
apply from 6 February through 31 December 2026. Supply a PH2 release
in AUD with accepted annual quotes (unit `year`) for each required
point, e.g. `PH2.2` and `PH3.1`. Check both grades against
`nt-general-2025-2029-schedule-11`. Split quotes at 13 August and
verify the first full pay period against the Darwin calendar.

In this fictional [worked case](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-special-functions-replay--19-december-2026)
the annual rates are AUD 65,468 and AUD 67,945. Of 450 ordinary
minutes, 90 attract the difference. Training alone earns no extra.
The last 60 overtime minutes straddle the two-hour threshold, so
30 count at time and a half and 30 at double time. This gives 105
equivalent overtime minutes at the higher rate. The adjustment is
`2477 × (90 + 105) × 6 / (313 × 2280)`, or `96603/23788` AUD.
The total including base cost is `9131187/23788` AUD.

```json
{
  "calendar": {
    "calendar_id": "NT",
    "boundaries": [
      "2026-07-30T00:00:00+09:30",
      "2026-08-13T00:00:00+09:30",
      "2026-08-27T00:00:00+09:30"
    ],
    "complete": true
  },
  "health_and_union_coverage_verified": true,
  "commencement_eligibility_verified": true,
  "mode": "nt_special_functions",
  "role": "orderly",
  "area": "theatre",
  "weekly_minutes": 2280,
  "full_time_verified": true,
  "no_agency_override": true,
  "other_salary_inclusions_excluded": true,
  "quantity_kind": "analyst_assumption",
  "days": [
    {
      "day": "2026-08-13",
      "base_point": 2,
      "target_point": 1,
      "placement_evidence": "Fictional PH2 and PH3 placement",
      "ceo_assessment": "Fictional CEO assessment and direction",
      "mixed_duty_evidence": null,
      "ordinary": [
        {
          "duty": "usual",
          "minutes": 300
        },
        {
          "duty": "special",
          "minutes": 90
        },
        {
          "duty": "training",
          "minutes": 60
        }
      ],
      "overtime": {
        "rule": "general_day",
        "public_holiday": false,
        "approval": "prior_direction",
        "continuous_cash_verified": true,
        "rate_evidence": "Fictional day and tier review",
        "unrelieved_exclusions_verified": null,
        "blocks": [
          {
            "duty": "usual",
            "minutes": 90
          },
          {
            "duty": "special",
            "minutes": 60
          }
        ]
      }
    }
  ]
}
```

- Select one role (`orderly`, `theatre_orderly`, `hospital_assistant`)
  and area (`theatre`, `intensive_care`, `ecg`, `plaster`). Confirm
  coverage, commencement, no agency override and no other salary
  additions. Review weekly minutes (2205, 2250 or 2280) separately.
- Enter each Darwin date once in order, with all payable blocks in
  sequence. Review point placement (1–3) for each grade independently.
  Use `special` only for directed work with CEO assessment. A separate
  competent `higher_class` assignment requires mixed-duty evidence and
  replaces the whole day at PH3 once, including any special blocks.
  Use null for inapplicable evidence, absent overtime and an unused
  target point.
- Only include one continuous, same-day cash extension after ordinary
  duty. Check breaks, rest and direction beforehand. Use
  `subsequent_written` only where prior direction was impracticable.
  Record the applicable rate basis. `general_day` and `five_day`
  differ. The latter excludes Sundays and holidays. For `shift` or
  `unrelieved` use 2205 or 2280. Confirm the specific exclusions
  for `unrelieved` and exclude holidays. Review separate attendances,
  cross-midnight work, time off and other inclusions independently.

#### Standard breaks after ordinary duty

For a [reviewed standard extension](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-roster-evidence--19-december-2026)
add `break_review` inside `overtime`. Enter active whole minutes as
`worked_minutes`, set `standard_verified` to true and give the decision
in `evidence`. Leave the object out to retain the existing calculation
from supplied blocks alone.

For 241 minutes worked, supply 261 minutes of overtime blocks. These
include one paid 20-minute crib after four hours. At exactly four
hours there is no further work and no crib. Keep paid cribs in the
reviewed duty sequence so the overtime tier runs through them.
At two hours or more, leave the preceding 20-minute meal out of both
sets of blocks. The calculator adds it once at the ordinary PH2 rate
or the PH3 rate for a mixed day. The row's `breaks` shows the minutes
and included meal cost. Check any agreed variation separately.

### NT separate overtime

Use `nt_separate_overtime` for a complete series of separate returns
on one or two consecutive Darwin dates in 2026. Use the same
[PH2 appointment, annual quote and calendar](#nt-special-functions)
as for continuous work. Confirm the
[separate attendance rules](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-separate-attendance-evidence--19-december-2026)
and give the first date's schedule in `rate`. Enter the actual visits
in order with distinct identifiers and time offsets. Keep a continuous
return together across midnight. Do not split a meal interruption
into two visits or a longer series into independent requests.

For example, an employee returns twice for 30 minutes, with 30 minutes
off between visits. At the fictional PH2.2 placement below the annual
quote is AUD 65,468 and the overtime rate is double. The employee
worked one hour. The two four-hour guarantees would give eight hours
before applying the cap. The [checked comparison](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-separate-attendance-replay--19-december-2026)
gives the following alternatives.

| Reviewed basis | Paid equivalent | Calculation |
| --- | ---: | --- |
| `actual_time` | 90 minutes | Limit the guarantees to the elapsed span. |
| `one_minimum` | 240 minutes | Retain one four-hour guarantee for the span. |

The request below selects `actual_time`. The exact payable amount is
`589212/5947` AUD. The result separates actual work, hypothetical
gaps, uncapped guarantees, all contiguous caps and the final payment.
Keep the gaps out of recorded hours. Neither comparison is a default.
Record the reason for the selected basis in `comparator_evidence`.

```json
{
  "calendar": {
    "calendar_id": "NT",
    "boundaries": [
      "2026-07-30T00:00:00+09:30",
      "2026-08-13T00:00:00+09:30",
      "2026-08-27T00:00:00+09:30"
    ],
    "complete": true
  },
  "health_and_union_coverage_verified": true,
  "commencement_eligibility_verified": true,
  "mode": "nt_separate_overtime",
  "day": "2026-08-13",
  "base_point": 2,
  "placement_evidence": "Fictional PH2 placement",
  "weekly_minutes": 2280,
  "full_time_verified": true,
  "no_agency_override": true,
  "other_salary_inclusions_excluded": true,
  "separate_series_verified": true,
  "eligibility_evidence": "Fictional complete series and eligibility review",
  "rate": {
    "rule": "shift",
    "public_holiday": false,
    "approval": "prior_direction",
    "rate_evidence": "Fictional roster review"
  },
  "restrictive_evidence": null,
  "continuous_comparator": "actual_time",
  "comparator_evidence": "Fictional comparison decision",
  "quantity_kind": "analyst_assumption",
  "attendances": [
    {
      "attendance_id": "visit1",
      "starts_at": "2026-08-13T08:00:00+09:30",
      "ends_at": "2026-08-13T08:30:00+09:30",
      "duty": "separate"
    },
    {
      "attendance_id": "visit2",
      "starts_at": "2026-08-13T09:00:00+09:30",
      "ends_at": "2026-08-13T09:30:00+09:30",
      "duty": "separate"
    }
  ]
}
```

- Use `separate` for ordinary separate returns. For a reviewed
  restrictive series, provide `restrictive_evidence` and choose
  `restricted_workplace` (three hours) or `restricted_remote`
  (one hour) for each visit. Do not mix these with `separate`.
  For mixed restricted visits, `one_minimum` retains the longest
  applicable guarantee in each span.
- Confirm direction, weekly hours and the roster for each date. Exclude
  customary returns, emergency duty, unrelieved extensions, salary
  additions and part-time work. Check standby offsets, rest, meals,
  travel and time off separately.

#### Tiered and overnight returns

Use these [reviewed assumptions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-overnight-attendance-evidence--19-december-2026)
only when they fit the appointment. Record the decision in `rate_evidence`.

- Set `tier_basis` to `per_attendance` for a tiered rate. Each distinct
  return starts its own tier. Each hypothetical continuous span starts
  a single tier at its first visit. The gap rows show the price of
  each gap in isolation. Use the repriced `continuous_work_cost` for
  the cap. Adding gap costs to actual costs can give a different answer.
- Select `general_day` for the two-hour first tier Monday to Saturday,
  or `five_day` for the reviewed Monday to Friday flat rate and
  Saturday three-hour first tier. Use `general_day` for Sunday or a
  public holiday, or `shift` for the ordinary shiftworker rule.
- If the series ends **after** the first Darwin midnight, also supply
  `following_rate` with the same fields as `rate`. Omit it for an end
  exactly at midnight. Each day uses its own dated salary quote and
  divisor. An uninterrupted span carries elapsed hours and keeps at
  least its opening multiplier. The model compares the two daily
  guarantees for the applicable minimum duration and keeps the larger
  once. Midnight alone never creates another minimum.

For a [worked comparison](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-overnight-attendance-replay--19-december-2026),
change the example above to `general_day` with `per_attendance`.
Use two 90-minute returns starting at 08:00 and 10:00. In units of
the base overtime hourly rate, actual work costs 4.5. Continuous work
from 08:00 to 11:30 costs 6 (two hours at 1.5 and 1.5 hours at 2).
The four-hour guarantee costs 7. The payable factors are 6 under
`actual_time` and 7 under `one_minimum`.

### NT health roster

Use `nt_health_roster` for one PH2 series. Put the entire
[separate overtime request](#nt-separate-overtime) in `overtime`.
Supply `standby`, `rest` or both. The total includes the capped
overtime and each supplied component once. Check the
[scope and decisions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-roster-evidence--19-december-2026)
before using this comparison.

- For `standby`, nest the [standby request](#nt-health-standby) for
  `nt-general-2025-2029-schedule-3-health`. Use one period covering
  all restricted returns with the same quantity kind and weekly basis.
  Supply all other paid intervals, including any time separately
  attributed to travel or minimum payments. The calculator adds the
  actual visits as `return-0`, `return-1` and so on. Reserve those IDs.
  The standby result shows this combined history. Overlaps count once.
- For `rest`, give the prior ordinary finish as `previous_end` and the
  next Darwin day's ordered paid `intervals` with `starts_at` and
  `ends_at`. Include offsets. Retain paid meals. Omit only unpaid breaks.
  Confirm `history_complete` and `plain_ordinary_rate_verified` and explain
  the choice in `review`. Keep separate visits strictly between duties.
  Confirm that the gaps count as time off and that the next shift has
  the same PH2 point with no other loadings.
- Select `rule` from `standard`, `rotating_change`, `rotating_absence`
  or `employee_arrangement`. Use `action` of `normal` when no relief
  applies, `released` for immediate relief or `directed` for an
  instructed return. Only the last needs `directed_until`, the
  release instant during paid duty or at its end. The rest result
  prices the **whole following roster**. Do not add another base shift.

In this [fictional replay](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-roster-replay--19-december-2026)
ordinary work ends at 16:00. Standby runs from 18:00 to 06:00, with
an 08:00 anchor and a reviewed AUD 40 hourly basis. A workplace return
from 20:00 to 23:00 overlaps another paid period from 22:30 to 23:30.
Two hours before 22:00 and 6.5 hours after remain. Standby costs
`40 × (2 × 3/8 + 6.5 × 1/8)`, or AUD 62.50.

The next shift runs from 08:00 to 16:30. Its eight paid hours include
a 30-minute meal. Assume a separately agreed unpaid gap from 12:00
to 12:30. Nine consecutive hours off leave one protected hour until 09:00
under the standard rule. At PH2.2 on 13–14 August 2026 with a 38-hour
week and double overtime, the total is `6242687/11894` AUD. A direction
to work until 09:00 instead gives one double hour and seven protected
hours, raising the total to `6635495/11894` AUD.

### NT ordinary shift premiums

Use `nt_health_shifts` for **additional pay only** on reviewed full-time
PH2 ordinary shifts in 2026. The annual salary, separate
[38-hour allowance](#nt-shiftworker-salary-allowance), overtime and
leave remain separate. The CLI returns one `prices` row per paid
segment, in order. Add `prices.total` once. A zero-premium segment
still needs a dated salary quote.

1. Reuse the [PH2 scope and payroll calendar](#nt-special-functions).
   Keep the health, commencement, full-time, agency and salary checks
   and `quantity_kind`. Give one `base_point` and `weekly_minutes`
   of 2205 or 2280. Set `history_complete` to true and record the
   shiftworker, point, paid meal, roster and premium decisions in
   `roster_review`. Confirm the [substitution assumption](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-ordinary-shift-evidence--19-december-2026)
   with `premium_basis` set to `substitution_holiday_first`.
2. Supply `holidays` as a separate complete `HolidayCalendar` for NT
   in `Australia/Darwin`. Include its ID, locality, effective dates,
   citation, reviewed source ID and SHA-256 in the release scope.
   List whole holiday dates in `holidays.holidays` and any timed
   intervals in `holidays.part_day_holidays`. End dates and times
   are exclusive.
3. List distinct `shifts` in time order with `shift_id`, `starts_at`
   and `ends_at` including offsets. Keep the paid meal in the shift.
   Include `variation_evidence` for departures from eight hours or
   any additional `unpaid_breaks`. Give their starts and ends inside
   the shift. Keep each attendance together and shorter than 24 hours.
4. When more than half the paid time falls between 18:00 and 06:00,
   give `night_basis` as `ordinary` or `over_four_weeks` after reviewing
   the qualifying history. Otherwise omit it. A shift with no supported
   start band and no night majority needs separate review.
5. If two shifts both qualify for the same Sunday or holiday, name
   exactly one of their IDs in `whole_shift_ids`. The other keeps its
   actual segments. Omit the list when no decision is needed.

In this [fictional example](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-ordinary-shift-replay--19-december-2026)
18 August is a synthetic holiday. All shifts have ordinary night
history. The table shows the additional hours at the PH2.2 base rate.

| August 2026 in Darwin | Extra hours | Calculation |
| --- | ---: | --- |
| 12th 22:00 to 13th 06:00 | 2 | Apply 25% to two hours before and six after the salary change. |
| 14th 16:00 to midnight | 2 | Six of eight hours fall in the night window. |
| 15th 20:00 to 16th 04:00 | 8 | Exactly half falls on Sunday, so the whole shift qualifies. |
| 17th 19:00 to 18th 03:00 | 7.25 | Five night hours at 25% plus four premium hours at 150% for three holiday hours. |

With a 38-hour week the premium is `7555833/11894` AUD. The first
half equivalent hour uses AUD 63,561 per year and the other 18.75 use
AUD 65,468. The one-hour holiday balance appears in `top_up_hours`
and leaves `paid_hours` unchanged.

### NT short-notice shift changes

In [ordinary shifts](#nt-ordinary-shift-premiums), add `change` to
each affected attendance. Keep the shift actually worked at the top
level. Check the [notice and pay assumptions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-short-notice-evidence--19-december-2026)
before using this comparison.

- In `original`, give the rostered shift in the same format, with the
  same ID and a different start or finish. Keep both sequences ordered
  and separate. Review any variations, breaks and relevant night history.
- Give `notified_at` with its offset, no later than the earlier start.
  Use `reason` of `essential` for an essential change or `absence` for
  sickness or absence. Only the latter requires `absence_known_at`,
  when the agency learned of the absence. Record the direction or
  approval as `approval` of `prior_direction` or `subsequent_written`
  and put the supporting decisions in `review`.
- For overlap under short notice set `usual_band` to `original` or
  `worked` to identify the weekday band. Sunday and holiday assignment
  uses the work performed. When part of a holiday is replaced and
  less than four credited hours remain above zero, choose `holiday_floor`
  of `retained_only` or `all_credited`. Otherwise omit that field.

Each entry in `changes` gives the shift ID, `notice_hours`, `outcome`
and `substituted_hours`. With `sufficient_notice` or `unexpected_absence`,
use the ordinary premiums for the work performed. With `substitution`,
the `roster_change` segments include only the difference between
overtime and base salary. Keep these hours out of separate overtime.

For a [fictional example](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-short-notice-replay--19-december-2026),
move both 13 and 14 August 2026 from 12:00–20:00 to 09:00–17:00
in Darwin. Give notice of both essential changes at
`2026-08-06T09:00:00.000001+09:30`. On the 13th, the first three
hours earn one extra base hour each. The five remaining hours keep
15% under `original`. The 14th has seven days of notice and earns
no day premium. At PH2.2 and 38 hours, the total addition is
`736515/5947` AUD, or 3.75 times the hourly base.

### January recreation loading

Use `nt_annual` with `kind` set to `recreation` only for **1 January
2026**. Check that clause 88.1 of AE515498 continued to cover the
appointment and applicable schedule. The [two source records](../conductor/reviews/workforce-nt-recreation-sources.json)
leave applicability unresolved. A reviewed AUD release needs both
records verified for that date and scope, plus an accepted quote
for `nt-2026-recreation-loading` from `abs-nt-a85005414w-may-2025`
with unit `year` and ceiling 1811. The April reissue cannot establish
January coverage.

Supply the value of 2025 leave accrual including salary-like allowances
in `prior_leave_value`. For a shiftworker, give the reviewed penalties
that would have applied during leave. Otherwise supply null.
The fictional example returns `loading_entitlement` of AUD 700.
Equality with the ceiling leaves 17.5% of the accrual in place.
If the penalties were AUD 1,811.01, they would replace that result.

```json
{
  "mode": "nt_annual",
  "as_of": "2026-01-01",
  "eligibility_evidence": "Fictional clause 88.1 coverage and schedule review",
  "no_agency_override": true,
  "case": {
    "kind": "recreation",
    "prior_leave_value": "4000",
    "accrual_evidence": "Fictional salary and qualifying allowances for 2025 leave",
    "shiftworker": true,
    "shift_penalties": "1811"
  }
}
```

The gross entitlement is separate from any payment. Both `payment`
and `claim` are null. Do not add penalties again. Assess leave-period
payments, termination and automatic cash-out separately under the
[dated rules](../conductor/tracks/workforce-source-coverage_20261106/plan.md#january-nt-recreation-sources--18-december-2026).

## NT ordinary service increments

Use `nt_increments` or `price_nt_increments` to select an ordinary
salary point for a reviewed full-time or part-time appointment in AO2
through AO7 or T1 through T6. Check the
[agreement and exclusions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-service-and-salary-points--18-december-2026).
For a [dental assistant](#nt-dental-assistant-progression), use
`nt_dental` so the qualification rules also apply.

Supply an accepted NT release in AUD with the grade as classification,
the point as component (for example `T1.2`) and `year` as unit. The
calculator checks the edition, scope and applicable quote. Review
the amount and effective interval against the actual pay calendar.
Split events at every price, point or appointment change. Each event
costs the annual salary times 12/313 times its share of a full-time
fortnight. Keep premiums, allowances, back pay and on-costs separate.

Record the credited service at the opening point, including any
reviewed higher duties once. Combine adjacent spells. Only the final
spell has no `ends_before`. Earlier spells require whole calendar
months. The explicit `clamp_last_day` assumption keeps the anniversary
day where possible and uses the last day in a shorter month. Rebase
the history after special advancement or a change of grade.

Use `deferrals` only for reviewed written decisions. Give `due_on`,
`until` and `evidence`. A further decision after six months requires
`extension_until` and `extension_evidence`. Include only decisions due
by the final valuation date. Review interruptions separately. See the
[dated examples](../tests/test_nt_increments.py).

In this fictional example the anniversary and the printed salary
change coincide. A quarter fortnight at T1.2 on the new column
costs exactly 195,774/313 AUD.

```json
{
  "mode": "nt_increments",
  "history": {
    "grade": "T1",
    "employment": "part_time",
    "opening_point": 1,
    "service": [{"starts_on": "2025-08-13"}],
    "deferrals": [],
    "month_rule": "clamp_last_day",
    "review": "Fictional ordinary appointment, credited service and calendar checked",
    "reviewed": true
  },
  "events": [{
    "quantity_id": "part0",
    "valued_on": "2026-08-13",
    "fortnight_share": "1/4",
    "quantity_kind": "analyst_assumption",
    "basis": "Fictional quarter fortnight"
  }]
}
```

## NT shiftworker salary allowance

Use `nt_shift_salary` or `price_nt_shift_salary` for a reviewed
38-hour shiftworker role. Check [the salary basis](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-shiftworker-salary-basis--18-december-2026)
including the schedule, roster, any consolidation and whether other
payments count as salary. This mode covers Schedule 11 base salary alone.

Put the [ordinary request](#nt-ordinary-service-increments) in
`ordinary`, retaining its own mode. Set the outer `mode` to
`nt_shift_salary` and supply the following `roster` object for the
fictional example above.

```json
{
  "starts_on": "2026-08-06",
  "weekly_role_minutes": 2280,
  "contracted_minutes": 2280,
  "shiftworker": true,
  "salary_basis": "schedule_11_only",
  "evidence": "Fictional 38-hour role, roster and pay schedule reviewed"
}
```

The role is 2,280 minutes per week. Use one regular 14-day period
with 4,560 contracted minutes for full-time service or fewer for
part-time service. Use shares of the full-time fortnight throughout.
Their sum cannot exceed the employee’s contract. Split them at
point and rate changes. Review other roster cycles separately.

In this half-time example the event allocates a quarter of a full-time
fortnight. The allowance is 3.4% of that event’s salary, exactly
1,664,079/78,250 AUD. The result includes the ordinary ledger,
the separate allowance and their sum. Do not apply the contract share
again or add the ordinary ledger to the total. Shift penalties,
overtime and leave require separate calculations. See the
[allocation checks](../tests/test_nt_increments.py).

## NT dental assistant progression

Use `nt_dental` for reviewed ordinary minutes of a full-time NT Health
dental assistant on the Schedule 3 day-worker pattern. Check
[coverage and the underlying agreement](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-dental-assistant-qualification-and-salary-points--18-december-2026)
first. Supply an accepted NT release in AUD with classification
`Dental Assistant T1`, unit `year` and a component from `T1.1` to `T1.7`
for each required point. The release must verify the employer and
classification against the cited agreement. A candidate alone cannot
supply this approval.

Use one case per date and assessment. For `baseline_point`, give
the established point as an integer or the full-time T1 history
object described above. Rebase at any earlier special advancement
or change in qualification. Use whole completed years of recognised
service. Confirm recognition of experience and equivalent qualifications
by the Commissioner or delegate.

- `certificate` means the Dental Assistants’ Association of Australia
  Certificate of Proficiency. This or a `recognised_equivalent` sets a
  minimum of point 3, rising to 5 after two recognised post-qualification
  years.
- With `none`, five recognised years also give a minimum of point 3.
  Advancement past point 5 requires a qualification.
- Keep a higher valid baseline. Review any move to T2 separately.

Check the actual pay calendar. Keep each quote inside one printed
column, using exclusive end dates. For ordinary work the first column
begins on 6 February 2026. The next starts are 13 August 2026,
12 August 2027 and 10 August 2028. Review later changes including the
2028 CPI adjustment before use. Split minutes at any change. The annual
salary contributes 12/313 per fortnight of 4,410 ordinary minutes under
clause 35.5 and Schedule 3 clause 11.2(c). Price back pay, penalties,
allowances and on-costs separately.

This fictional retrospective request assumes the fifth recognised year
was completed on the date of a salary change. Use it with the matching
reviewed release and a new output path. The two 405-minute days select
T1.1 at AUD 62,094 and T1.3 at AUD 66,575. Together they cost exactly
6,948,126/15,337 AUD before rounding.

```json
{
  "mode": "nt_dental",
  "appointment_evidence": "Fictional covered Schedule 3 appointment",
  "calendar_evidence": "Printed periods for illustration, assumes unchanged CPI column",
  "cases": [
    {
      "quantity_id": "part000",
      "valued_on": "2026-08-12",
      "ordinary_minutes": 405,
      "quantity_kind": "analyst_assumption",
      "baseline_point": 1,
      "credential": "none",
      "recognised_years": 4,
      "post_qualification_years": 0,
      "evidence_id": "Fictional separate assessment",
      "reviewed": true,
      "known_on": "2028-12-31"
    },
    {
      "quantity_id": "part001",
      "valued_on": "2026-08-13",
      "ordinary_minutes": 405,
      "quantity_kind": "analyst_assumption",
      "baseline_point": 1,
      "credential": "none",
      "recognised_years": 5,
      "post_qualification_years": 0,
      "evidence_id": "Fictional separate assessment",
      "reviewed": true,
      "known_on": "2028-12-31"
    }
  ]
}
```

### NT dental assistant duty times

To check a roster before pricing the [T1 salary](#nt-dental-assistant-progression),
replace `ordinary_minutes` in every case with a `duty`. Supply one
complete duty per date in increasing order, using offset-aware times.
Each duty must fall on its Darwin `valued_on` date. For example,
the first case above can use this object.

```json
{
  "starts_at": "2026-08-12T09:00:00+09:30",
  "ends_at": "2026-08-12T16:45:00+09:30",
  "meal": {
    "starts_at": "2026-08-12T12:00:00+09:30",
    "ends_at": "2026-08-12T13:00:00+09:30"
  }
}
```

On weekdays use 09:00–16:45 with a one-hour unpaid `meal`. Keep both
paid tea breaks in the 405 minutes. On Saturday use 09:00–12:00 and
record the separate pay decision in `saturday_review`. For alternative
times supply the `ceo_determination` reference and check the
[time limits and exclusions](../conductor/tracks/workforce-source-coverage_20261106/plan.md#nt-dental-duty-evidence--19-december-2026).
The comparison prices ordinary base salary only. Review holidays
and premiums separately. Use manual minutes for partial quantities.

In the [six-day example](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-dental-duty-replay--19-december-2026)
from 10 to 15 August 2026, the worker completes five recognised
years of service on the 13th. The first three days use
T1.1 at AUD 62,094 and the last three use T1.3 at AUD 66,575. The
2,205 minutes cost exactly `18847128/15337` AUD before rounding.

## Health industry overtime and recall

Use `price_health_overtime(release, request)` in
[`health_overtime`](../microcosting_healthworkforce/health_overtime.py)
or pass the same `HealthOvertimeRequest` as JSON to
`microcosting-healthworkforce-units --release prices.json --request duty.json --output result.json`.
The [source review](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-industry-overtime-evidence--19-december-2026)
identifies the held MA000027 edition. The calculator prices already
eligible cash overtime for one appointment. Check coverage, pay-period
starts, contractual hours and the applicable clause 25.1 trigger first.

Supply an accepted AUD price release for the employer, classification
and jurisdiction. Each date needs a positive `hour` quote with component
`ma000027-minimum-hourly` from the held edition. Use the unloaded minimum,
including for casuals. Keep ordinary shift, weekend, on-call and casual
payments out of that price. Choose `rate_basis` explicitly.

- `exact_multipliers` applies the clause percentages without rounding the
  hourly product. Casual multipliers already include the loading.
- `published_hourly` uses accepted `hour` quotes for the relevant
  `ma000027-overtime-150`, `ma000027-overtime-200` or
  `ma000027-overtime-250` column from the same edition. Each must match
  the corresponding hourly product to cents with half cents rounded up.
  This comparison covers the full-time and part-time tables only.

For example, use the following fictional request with the corresponding
price and calendar sources. At AUD 29.11 per hour, the 30-minute return
adds 90 minutes of guaranteed pay. The exact total is AUD 87.33.
Selecting the printed AUD 43.67 rate instead gives AUD 87.34.
Keep that difference visible when deciding which basis applies.

```json
{
  "mode": "health_overtime",
  "employment_type": "part_time",
  "rate_basis": "exact_multipliers",
  "grouping": "separate_duties",
  "roster_review": "Fictional single cash recall after departure",
  "eligibility_verified": true,
  "history_complete": true,
  "quantity_kind": "analyst_assumption",
  "calendar": {
    "calendar_id": "fictional-calendar",
    "jurisdiction": "QLD",
    "locality": "Brisbane",
    "timezone": "Australia/Brisbane",
    "effective_from": "2026-12-01",
    "effective_to": "2026-12-04",
    "holidays": [],
    "source_id": "calendar",
    "source_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "citation": "Fictional three-day calendar",
    "complete": true
  },
  "duties": [{
    "duty_id": "one",
    "kind": "recall_after_leaving",
    "left_at": "2026-12-02T15:30:00+10:00",
    "starts_at": "2026-12-02T16:00:00+10:00",
    "ends_at": "2026-12-02T16:30:00+10:00"
  }]
}
```

Use `full_time`, `part_time` or `casual` and a complete versioned
`HolidayCalendar` covering the roster. Include agreed substitutions
and part-day holidays. Use `observed_use` only for work known by the
release cutoff. Derived units remain assumptions. The result preserves
the input, actual duration, minimum increment, rate-weighted hours,
dated price rows and exact total.

Each entry is a complete paid duty with an exclusive end. For
`overtime`, omit `left_at` and no recall minimum applies. For
`recall_after_leaving`, supply a new departure at or after the prior
duty ended and before the return. Include paid breaks and supply
`break_review` for duties over four hours. Join contiguous work.
The first two hours carry through midnight and holiday boundaries.

Use `separate_duties` only after reviewing the grouping. Each distinct
qualifying return starts its own minimum, even within two hours of a
previous return. This is an explicit scenario choice. Multiple calls
during one attendance do not establish separate duties. For a return
shorter than two hours crossing a date or holiday boundary, set
`minimum_at` to a reviewed instant inside that return to value the
balance. Otherwise omit it. No extra worked interval is created.
For the following roster see [rest after overtime](#health-industry-rest-after-overtime).
See [time off](#health-industry-time-off) for an alternative to cash.
Review travel and other payments separately.
[Worked examples and refusal cases](../tests/test_health_overtime.py)

## Health industry rest after overtime

Use `price_health_rest(release, request)` or the same units CLI with
`mode` set to `health_rest`. Supply the complete
[health overtime request](#health-industry-overtime-and-recall) as
`overtime` and the next planned shift as `roster`. Use this for one
reviewed appointment where the last overtime duty is the last work
before that shift. Include all separately qualifying recalls.

For a worked example, change the departure, start and end of the
part-time recall above to 23:00 and 23:30 on 2 December and midnight
at the start of 3 December, all at UTC+10. Use this `roster` object.

```json
{
  "previous_workday": "2026-12-02",
  "action": "directed",
  "directed_until": "2026-12-03T10:00:00+10:00",
  "ordinary_basis": "rostered_schedule_c",
  "review": "Synthetic roster, rest, day and release reviewed including meal gap",
  "history_complete": true,
  "intervals": [
    {
      "starts_at": "2026-12-03T08:00:00+10:00",
      "ends_at": "2026-12-03T12:00:00+10:00",
      "shiftwork": false
    },
    {
      "starts_at": "2026-12-03T13:00:00+10:00",
      "ends_at": "2026-12-03T17:00:00+10:00",
      "shiftwork": false
    }
  ]
}
```

The two-hour recall minimum pays AUD 87.33. Actual duty ended at
midnight, leaving eight hours before the roster. At AUD 29.11 per
hour the two directed hours pay AUD 116.44. Release at 10:00 starts
ten hours of rest until 20:00. Six protected hours pay AUD 174.66.
The meal gap is unpaid. The combined `total` is AUD 378.43 and already
includes both `overtime.prices.total` and the roster's `prices.total`.

- Use `normal` after at least ten consecutive elapsed hours off.
  With less rest use `released` for protected absence until ten hours
  have elapsed, or `directed` for an instructed return at roster start.
  Only `directed` requires `directed_until`, the actual release within
  or at the end of a paid interval. Each paid instant has one price.
- Record how any overnight duty belongs to `previous_workday`. The
  next shift must start on the following local date. Supply one shift
  spanning at most 24 elapsed hours with at most ten paid hours. Omit
  unpaid breaks and retain paid ones. Review all intervening duty,
  shift eligibility, direction and absence before asserting completeness.
  A further interruption during protected rest needs separate review.
- `rostered_schedule_c` values protected and worked ordinary hours
  as rostered. Check this assumption for the appointment. Supply
  `ma000027-minimum-hourly` and the accepted hourly columns used by
  this roster. For full-time and part-time weekday base hours the
  minimum suffices. Other columns use `ma000027-ordinary-` followed by
  `weekday` (casual), `weekday_shift`, `weekend` or `public_holiday`.
  Set `shiftwork` from the planned shift. Holiday rates take precedence
  over weekend rates and both replace weekday shift rates. Directed
  hours use the applicable minimum multiplied by 2 or 2.5 for casuals.

See [source and limits](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-industry-rest-evidence--19-december-2026).

## Health industry time off

Use `price_health_time_off(release, request)` or CLI mode
`health_time_off`. Supply the unchanged
[30-minute recall example](#health-industry-overtime-and-recall)
as `overtime` and this object as `agreement`.

```json
{
  "agreed_at": "2026-12-02T17:00:00+10:00",
  "agreement_id": "fictional-record",
  "allocation": "oldest_worked_first",
  "as_at": "2026-12-08T09:00:00+10:00",
  "covered": [
    {
      "ends_at": "2026-12-02T16:30:00+10:00",
      "starts_at": "2026-12-02T16:00:00+10:00"
    }
  ],
  "expiry_basis": "six_month_anniversary_midnight",
  "history_complete": true,
  "periods": {
    "boundaries": [
      "2026-12-01T00:00:00+10:00",
      "2026-12-08T00:00:00+10:00",
      "2026-12-15T00:00:00+10:00"
    ],
    "calendar_id": "weekly",
    "complete": true
  },
  "record_retained": true,
  "requested_at": "2026-12-07T09:00:00+10:00",
  "review": "Fictional written agreement, pay periods and leave allocation verified",
  "taken": [
    {
      "ends_at": "2026-12-03T09:15:00+10:00",
      "starts_at": "2026-12-03T09:00:00+10:00"
    }
  ],
  "terms_verified": true
}
```

The agreement covers half an hour. The employee takes 15 minutes
and requests payment for the remaining 15 on 7 December. The returned
pay period runs from 8 December up to 15 December, exclusive. The
original overtime price is AUD 43.665 per hour. The 90-minute guarantee
outside the agreement contributes AUD 65.4975 and the request adds
AUD 10.91625. The exact overtime cash total is AUD 76.41375.

Use `cash_total` once. The original `overtime.prices.total` is the
cash-only comparison. `banked_value` values hours still available at
their original rates. The result does not price ordinary wages during
leave, determine payroll rounding or deduct payments already made.

For one appointment and one agreement per pay period, supply the
complete reviewed duties together. Each `covered` interval must fall
within work actually performed. Mark `terms_verified` only after checking
the written agreement, voluntary consent, dates, hours, entitlement to
request payment and timing. Keep the signed record private. Confirm that
no credit or absence is allocated elsewhere. The agreement must follow
the final duty supplied. Include every agreed absence through `as_at`
in `taken`. The model applies the following explicit assumptions.

- Allocate absences in time order against the oldest unexpired hours.
  One elapsed hour worked earns one hour off. Keep any recall guarantee
  above actual work in cash.
- Close each credit at local midnight starting the six-month anniversary
  of its work date, using the last day of a shorter month. A period
  beginning at that instant follows the expired window. A request made
  exactly at a period start belongs to the new period.
- Supply consecutive reviewed pay boundaries through the end of each
  required following period. A request for the remaining balance
  (`requested_at`), expiry or termination (`terminated_at`) triggers
  cash once, at the original dated rate. A termination trigger has no
  ordinary next-period assignment. Review final payment separately.

See [agreement evidence and limits](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-industry-time-off-evidence--19-december-2026).

## Health industry on-call allowance

Use `price_health_on_call(release, request)` or pass a `health_on_call`
request to the units CLI. For one reviewed appointment supply accepted
AUD prices from the [held MA000027 edition](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-industry-on-call-evidence--19-december-2026).
Each component uses the unit `24_hours_or_part`. Cover every date and
rate encountered, including both sides of a mixed block.

| Component | AUD | When to use |
| --- | ---: | --- |
| `ma000027-on-call-monday_to_saturday` | 26.34 | Monday to Saturday outside public holidays |
| `ma000027-on-call-sunday_or_public_holiday` | 52.56 | Sunday or public holiday, including part-day hours |

Provide a complete payroll calendar around 1 July 2026 to resolve
the first full qualifying period. Confirm weekly, fortnightly or
agreed monthly boundaries with the employer. Monthly boundaries use
the first supplied day of month, shortened when the month ends earlier.
Check the terms, groupings and holiday substitutions before declaring
eligibility. The following fictional request selects the Sunday rate.

```json
{
  "calendar": {
    "calendar_id": "fictional-calendar",
    "citation": "Synthetic holiday for testing",
    "complete": true,
    "effective_from": "2026-12-01",
    "effective_to": "2027-01-01",
    "holidays": [
      "2026-12-07"
    ],
    "jurisdiction": "QLD",
    "locality": "Brisbane",
    "source_id": "calendar",
    "source_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "timezone": "Australia/Brisbane"
  },
  "eligibility_verified": true,
  "grouping": "elapsed_24h_per_period",
  "history_complete": true,
  "mode": "health_on_call",
  "pay_periods": {
    "boundaries": [
      "2026-06-29T00:00:00+10:00",
      "2026-07-06T00:00:00+10:00",
      "2026-07-13T00:00:00+10:00"
    ],
    "calendar_id": "weekly",
    "complete": true
  },
  "periods": [
    {
      "ends_at": "2026-12-06T15:00:00+10:00",
      "mixed_at": [
        "2026-12-06T00:00:00+10:00"
      ],
      "period_id": "weekend",
      "starts_at": "2026-12-05T15:00:00+10:00"
    }
  ],
  "quantity_kind": "analyst_assumption",
  "recall_interaction": "no_returns",
  "roster_review": "Fictional employer direction. Review selects the day at each supplied instant."
}
```

The Saturday 15:00 to Sunday 15:00 roster costs AUD 52.56 under that
selection. Selecting Saturday 15:00 instead gives AUD 26.34. The
result records nine standard and fifteen premium hours in either case.

- Use one period per uninterrupted direction. Join contiguous periods.
  The selected grouping starts a block at the beginning of the period
  and every 24 elapsed hours thereafter. Each block costs one unit,
  including a final part. Midnight and clock changes do not restart it.
- If a block spans both rates, supply one `mixed_at` instant within it.
  List choices in block order, excluding blocks with a single rate.
  End times are exclusive. Record why the selected rate applies in
  `roster_review`. Without a supported choice, leave the case unresolved.
- With `no_returns`, omit `recalls`. To model retaining the allowance
  alongside eligible cash recalls, select `allowance_plus_recalls` and
  supply a [cash overtime request](#health-industry-overtime-and-recall)
  as `recalls`. Use the same calendar and quantity kind. Every return
  requires a fresh departure and must start inside an on-call period.
  The start selects its block, even if work finishes later. The combined
  total includes the full allowance and each return once. No minimum
  extends on-call duty. See the [repeat-return test](../tests/test_health_overtime.py).

## Health industry weekly allowances

Use `price_health_weekly(release, request)` from
[`health_allowances`](../microcosting_healthworkforce/health_allowances.py)
or CLI mode `health_weekly_allowances`. Supply an accepted AUD release
with two quotes for each component. All eight prices must cover each
complete week in the request. Use the [reviewed edition](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-industry-weekly-allowance-evidence--19-december-2026)
and confirm each applicable activity and pay cycle first.

| Component | Activity unit | AUD per unit | Limit in AUD per `week` |
| --- | --- | ---: | ---: |
| `ma000027-nauseous` | `hour_or_part` | 0.61 | 3.29 minimum with positive use |
| `ma000027-interpreting` | `occasion` | 1.34 | 15.49 maximum |
| `ma000027-uniform` | `shift` | 1.26 | 6.41 maximum |
| `ma000027-laundry` | `shift` | 0.33 | 1.53 maximum |

Use the [on-call example's calendars](#health-industry-on-call-allowance)
for the local zone and first full pay period. Here is a complete
fictional request for two weeks.

```json
{
  "calendar": {
    "calendar_id": "fictional-calendar",
    "citation": "Synthetic holiday for testing",
    "complete": true,
    "effective_from": "2026-12-01",
    "effective_to": "2027-01-01",
    "holidays": [
      "2026-12-07"
    ],
    "jurisdiction": "QLD",
    "locality": "Brisbane",
    "source_id": "calendar",
    "source_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "timezone": "Australia/Brisbane"
  },
  "eligibility_verified": true,
  "history_complete": true,
  "mode": "health_weekly_allowances",
  "nauseous_grouping": "weekly_elapsed",
  "pay_periods": {
    "boundaries": [
      "2026-06-29T00:00:00+10:00",
      "2026-07-06T00:00:00+10:00",
      "2026-07-13T00:00:00+10:00"
    ],
    "calendar_id": "weekly",
    "complete": true
  },
  "quantity_kind": "analyst_assumption",
  "review": "Fictional weekly exposures, interpreting and agreed uniform and laundry eligibility reviewed.",
  "weeks": [
    {
      "interpreting": [
        "2026-12-01T08:00:00+10:00"
      ],
      "nauseous": [
        {
          "ends_at": "2026-12-01T08:01:00+10:00",
          "starts_at": "2026-12-01T08:00:00+10:00"
        }
      ],
      "shifts": [
        {
          "ends_at": "2026-12-01T16:00:00+10:00",
          "laundry": true,
          "shift_id": "work-1",
          "starts_at": "2026-12-01T08:00:00+10:00",
          "uniform": true
        }
      ],
      "starts_on": "2026-12-01"
    },
    {
      "interpreting": [],
      "nauseous": [],
      "shifts": [],
      "starts_on": "2026-12-08"
    }
  ]
}
```

The first week pays AUD 6.22. One minute of eligible work reaches
the AUD 3.29 minimum. Interpreting, uniform and laundry contribute
AUD 1.34, AUD 1.26 and AUD 0.33. The second week pays zero.
Use `total` once. Each row's signed `adjustment` includes any uniform
leave amount and the effect of the limit. The sum of adjustments plus
`raw.total` reproduces the paid total.

Provide complete consecutive local weeks. Enter distinct interpreting
events, uninterrupted exposure intervals and unique shifts. The method
rejects a shift spanning weeks. Resolve its allocation separately
without counting it twice. Select `weekly_elapsed` to round the total
exposure up once or `per_period` to round each separate exposure up
before applying the weekly minimum. Record the reason in `review`.

For uniform leave, supply one complete spell per affected week. Keep
the dates, basis and payment history consistent. For example, this
`leave` object gives AUD 3.15 per full week with no laundry payment.

```json
{
  "basis": "prior_four",
  "ends_before": "2026-12-22",
  "kind": "personal_carer",
  "prior_payments": [
    "1.26",
    "2.52",
    "3.78",
    "5.04"
  ],
  "share": "1",
  "starts_on": "2026-12-01"
}
```

Use `prior_four` with the four actual payments immediately before
leave in chronological order, or `weekly` without a history for a
weekly allowance. Supply `excluded` without a history for `long_service`
or a `personal_carer` spell longer than 21 days. Use `other` for other
eligible leave. The end date is exclusive. The reviewed `share` is one
for full weeks. For partial weeks the model adds the reviewed fraction
to the shift amount before applying the uniform cap. Confirm this
treatment for the appointment. Keep all activity outside leave.

## Health industry activity and board

Use `price_health_activity(release, request)` from
[`health_allowances`](../microcosting_healthworkforce/health_allowances.py)
or the units CLI with mode `health_activity`. The signed `total`
combines the positive `prices.total` and the two signed amounts in
each weekly reduction. Add it once to any separate wage comparison.
Keep `rest_minutes` separate from cash.

Use an accepted AUD release for the [reviewed edition](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-industry-activity-evidence--19-december-2026).
Each needed quote must cover its complete group. This comparison
starts at the first full pay period from 1 July 2026. Earlier
tools history needs separate review. For each row below, prefix the
component with `ma000027-`.

| Component | Unit | AUD |
| --- | --- | ---: |
| `heat-40-to-46` | `hour_or_part` | 0.61 |
| `heat-over-46` | `hour_or_part` | 0.73 |
| `meal` | `occasion` | 17.30 |
| `further-meal` | `occasion` | 15.60 |
| `tools` | `week` | 13.41 |
| `vehicle` | `km` | 1.01 |

This fictional request gives AUD 2.19 for heat, 32.90 for meals,
13.41 for tools and 12.625 for distance. Board and cafeteria costs
reduce the amount by AUD 36.83 and 22.93 respectively. The exact
net adjustment is AUD 1.365. The separate rest result is 20 minutes.

```json
{
  "calendar": {
    "calendar_id": "fictional-calendar",
    "citation": "Synthetic holiday for testing",
    "complete": true,
    "effective_from": "2026-12-01",
    "effective_to": "2027-01-01",
    "holidays": [
      "2026-12-07"
    ],
    "jurisdiction": "QLD",
    "locality": "Brisbane",
    "source_id": "calendar",
    "source_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "timezone": "Australia/Brisbane"
  },
  "eligibility_verified": true,
  "heat": [
    {
      "artificial": true,
      "celsius": "46.01",
      "employer_measured": true,
      "entry_id": "heat",
      "rest_basis": "continuing_work",
      "rounding": "all_started_hours",
      "shade": true,
      "site_since": "1991-08-07",
      "work": [
        {
          "ends_at": "2026-12-01T10:01:00+10:00",
          "starts_at": "2026-12-01T08:00:00+10:00"
        }
      ]
    }
  ],
  "history_complete": true,
  "meals": [
    {
      "entry_id": "extra",
      "provision": "cash",
      "required": true,
      "same_day_requested": true,
      "shiftworker": false,
      "usual_finish": "2026-12-02T08:00:00+10:00",
      "work": [
        {
          "ends_at": "2026-12-02T12:01:00+10:00",
          "starts_at": "2026-12-02T08:00:00+10:00"
        }
      ]
    }
  ],
  "mode": "health_activity",
  "pay_periods": {
    "boundaries": [
      "2026-06-29T00:00:00+10:00",
      "2026-07-06T00:00:00+10:00",
      "2026-07-13T00:00:00+10:00"
    ],
    "calendar_id": "weekly",
    "complete": true
  },
  "quantity_kind": "analyst_assumption",
  "review": "Fictional complete duties, approved work groups, weekly board and eligible travel.",
  "trips": [
    {
      "authorised": true,
      "day": "2026-12-02",
      "entry_id": "trip",
      "km": "12.5",
      "on_duty": true,
      "own_vehicle": true,
      "required": true
    }
  ],
  "weeks": [
    {
      "board": "adult",
      "cafeteria": true,
      "starts_on": "2026-12-01",
      "tools": "chef_or_cook_missing_tools"
    }
  ]
}
```

Enter one appointment per request. Use an empty array for any unused
activity. Supply unique IDs, complete intervals and the reason for
grouping them. Gaps, paid rest and recall guarantees do not count
as work. An observed history must finish by the knowledge date.
The request retains its original evidence type. The quantities
derived under these scenario rules are analyst assumptions.

- **Heat.** Use one employer-measured temperature per reviewed group.
  Keep continuous work in one band together. Groups may touch when
  the temperature moves between bands (40°C or below, over 40°C
  through 46°C, and over 46°C). Groups must never overlap.
  For service at this site before 8 August 1991, artificial heat in
  shade above 40°C and over one hour of work, `all_started_hours`
  counts every started hour from the beginning. The higher band starts
  above 46°C. At that temperature, over two hours of work also triggers
  a separate rest calculation regardless of cash eligibility.
  `continuing_work` counts breaks followed by more work.
  `completed_pairs` includes a final complete two-hour block once the
  threshold is exceeded. At exactly four hours these choices yield
  20 and 40 minutes respectively. Confirm the interpretation separately.
- **Meals.** Include both meal quotes. Enter actual overtime for one
  shift. Omit `usual_finish` for a shiftworker. Otherwise only work
  after that instant counts toward the first threshold of more than
  one hour. `return_home` excludes both amounts. `cash` includes a
  further amount above four hours of actual overtime. `supplied`
  replaces the first payment. For a qualifying supplied meal above
  four hours, set `further_after_supply` explicitly after review.
  `same_day_requested` records timing evidence only.
- **Weeks.** Supply the weekly tools quote for each complete, aligned
  week. Only `chef_or_cook_missing_tools` earns that amount.
  `tools_provided` and `other_role` give zero. The same checked
  edition supplies the board reductions. Select `adult`, `trainee`
  (AUD 16.64) or `none`. Cafeteria requires board. Keep reductions
  outside the [direct payment grid](condition_release_history.md#keep-weekly-conditions-separate-from-unit-prices).
- **Trips.** Enter each positive distance once. The minimum applies
  only when all four travel facts hold. Keep other reimbursements
  and any higher agreed amount separate.

## Health industry annual leave

Use `health_leave` with the units CLI, or call `price_health_leave`
with a reviewed release and `HealthLeaveRequest`. Supply one complete
period of paid annual leave for a full-time or part-time appointment.
Enter the roster that would have applied, excluding unpaid breaks.
Set `shiftworker` from the reviewed appointment. Mark each paid portion
with `shiftwork` according to the original shift. Check the
[clause references](../conductor/tracks/workforce-source-coverage_20261106/plan.md#health-industry-annual-leave-evidence--19-december-2026)
before choosing those flags.

```json
{
  "calendar": {
    "calendar_id": "fictional-calendar",
    "citation": "Fictional December calendar",
    "complete": true,
    "effective_from": "2026-12-01",
    "effective_to": "2027-01-01",
    "holidays": [],
    "jurisdiction": "QLD",
    "locality": "Brisbane",
    "source_id": "calendar",
    "source_sha256": "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    "timezone": "Australia/Brisbane"
  },
  "eligibility_verified": true,
  "employment_type": "full_time",
  "history_complete": true,
  "intervals": [
    {
      "ends_at": "2026-12-05T02:00:00+10:00",
      "shiftwork": true,
      "starts_at": "2026-12-04T22:00:00+10:00"
    }
  ],
  "mode": "health_leave",
  "ordinary_basis": "quoted_base",
  "quantity_kind": "analyst_assumption",
  "rate_basis": "published_hourly",
  "review": "Fictional complete roster and approved annual leave",
  "shiftworker": true
}
```

- Supply `ma000027-minimum-hourly` for every leave date. Use
  `ordinary_basis` of `minimum` when it is also the employee's base.
  For `quoted_base`, supply a dated `ma000027-base-hourly` quote at
  least equal to the minimum, with its own verified source.
- With `published_hourly`, the example needs the
  `ma000027-ordinary-weekday_shift` and `ma000027-ordinary-weekend`
  hourly columns. Only the excess over the minimum enters the comparison.
  With `exact_multipliers`, use 15% of the minimum for qualifying weekday
  shifts and 50% for weekend hours. These premiums never stack.
- The calculation splits elapsed time at local midnight and holiday
  boundaries. Settle `excluded_holiday_hours` separately. A request
  must have at least one eligible portion. Observed periods must be
  known by the release date.
- The result includes ordinary pay once. For a shiftworker, the higher
  of the two amounts across the whole period sets `loading`. Otherwise
  only the 17.5% loading applies. Add only `loading` to an existing
  ledger that already includes ordinary leave pay.

In this fictional [installed example](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#health-industry-annual-leave-replay--19-december-2026),
four hours at AUD 32.50 give AUD 130 ordinary pay. At the AUD 29.11
minimum the percentage loading is AUD 20.377. Two weekday shift hours
and two Saturday hours give AUD 37.86 using the printed columns.
The total is AUD 167.86. No additional leave balance is inferred.
