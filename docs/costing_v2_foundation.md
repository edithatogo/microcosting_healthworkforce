# Costing v2 foundation

The v2 modules provide a candidate foundation alongside the existing calculator.
They do not replace the legacy model or constitute an accepted award interpretation.
No real-world condition release is distributed with these modules.

## Workbook intake

`src.workbook_catalog.read_workbook_catalog(path)` preserves worksheet identity,
nonempty cell coordinates, formulas, cached values and their types, formats,
hyperlinks, merged ranges, defined names, and contiguous populated-row regions.
The Polars cell frame carries JSON scalar values and explicit scalar-type tags.
A region is a physical inventory unit, not necessarily a semantic table.
The manifest labels populated worksheets `raw_intake_only`; it is not a claim
that every semantic table or parameter has been incorporated. Formula caches can
be absent. Intake never recalculates or saves the source workbook.

## Source evidence

`src.source_registry` distinguishes source holdings, asserted authority and
asserted applicability. A verified record requires a held-byte hash, retrieval
time, primary-source designation, employer and classification, operative start,
and an exclusive verification horizon. Nominal expiry does not automatically
terminate operation. `verify_bytes` checks a selected file against its hash; the
model does not independently verify that a document is authoritative or applicable.
Reviewers must establish those claims and retain evidence separately.

`microcosting_healthworkforce.source_gaps` requires nonblank, trimmed target
identities and complete discovery-lead scope. Screening and review loading
reject case-only duplicate targets; lead IDs and profession-family entries
also cannot differ only by case within one collection. The original spelling is
retained and matching remains exact: the library does not infer an employer,
normalize an unknown label or turn a source lead into coverage. Existing padded
or duplicate inputs must be reconciled explicitly before reuse.

## Static and dynamic calculations

`src.costing` provides `cost_static` for explicit resource-hours at an instant
and `cost_dynamic` for elapsed activities with an explicit resource quantity.
`flat_hourly_v1` multiplies supplied hourly components by hours. Dynamic intervals
split at effective rate boundaries and use elapsed UTC time; costing fails when
rate or source coverage is absent. A rate is tied to one resource scope, source
hash, citation and declared review. Source dates are interpreted in the rate's
explicit local timezone. Each rate must supply an IANA `local_timezone`;
neither UTC nor a timezone inferred from a timestamp is assumed. Output includes
the release, method and component/source lineage. No monetary rounding policy is
applied. Decimal projections use the active Decimal context; the exact total
and row hours are retained as rational numerators and denominators.

A static snapshot requires a timezone-aware valuation instant even when its
resource list is empty; a valid empty snapshot has zero cost and no ledger rows.
Earlier revisions accepted missing or naive instants when the list was empty.
Retain the original inputs and software revision for historical replay; a new
request must supply the reviewed valuation instant explicitly.

Earlier flat-hourly inputs could omit `local_timezone` and implicitly use UTC.
Keep those original inputs and the exact software revision that interpreted
them for historical replay. For a successor release, review the source's actual
local calendar, supply its IANA timezone on every rate and assign a new release ID.
Do not assume that an old implicit UTC value was correct for an Australian source.

This method does not interpret awards, infer paid or productive hours, calculate
shift penalties, overtime, leave, escalation or uncertain parameters. Unsupported
required capabilities are rejected. Concurrent activities are additive and must
represent explicit, distinct resource use. A declared review is not legal advice,
independent source verification, or evidence that a rate is scientifically valid.
Complete source acceptance, rule coverage and semantic workbook mapping remain
in the implementation track. Supported interfaces include the condition
activity command below, the [snapshot command](condition_snapshot_cli.md), and
the [unit-quote command](unit_quote_cli.md). These are bounded method interfaces,
not a dispatcher that composes every award rule.

The [explicit legacy compatibility adapter](legacy_compatibility.md) retains the
old calculation pipeline and its fallback semantics as a separately selected
library mode. It does not promote legacy inputs to an accepted v2 release.

## Table segmentation and condition releases

`src.workbook_tables.extract_tables` applies explicit rectangular definitions to a
workbook catalog, rejects overlapping assignments and unknown sheets, and reports
unassigned cells and empty sheets. A definition may declare column names, units,
roles and header rows. Columns without a reviewed mapping remain unknown; one
physical region may need several definitions, and definitions do not validate the
substantive meaning of archived data by themselves.

`src.source_gaps.screen_gaps` links deliberately scoped discovery leads to
jurisdiction/profession/sector screening targets. It preserves
`applicability_unassessed` whether or not a lead exists; keyword matches and an
empty lead list are neither proof of coverage nor proof an instrument is absent.

`src.conditions.ConditionRelease` stores explicitly reviewed, dated conditions
with source hashes and citations. `annual_salary_components_v1` divides annual
salary and fixed annual components by the supplied annual paid hours by
default. An explicit payroll salary divisor changes the salary basis.
Each specified salary fraction applies to salary only. The method does not
infer which fractions share a base, derive annual hours from weekly hours,
or calculate leave coverage.
`cost_condition_activity` applies those dated conditions to an activity by local
calendar day, using actual elapsed time and retaining condition identities in
each segment. Release citations provide the provenance of each identity. Callers
must resolve the actual effective dates of first-full-pay-period changes; this
method does not derive pay cycles. Source applicability and review are assertions
supplied by the release author, not conclusions independently established by code.
Candidate workbook values cannot be used in an accepted release without review.

An optional rational `payroll_salary_divisor` may list independently reviewed
`sources` when the divisor relies on documents other than the salary source.
Each citation has its own source identity, byte hash and, when needed, reviewed
retrospective authority. The release checks each source's stated scope and
knowledge dates. A source-less divisor continues to use the enclosing salary
condition's source; its historical serialized form and release fingerprint are
unchanged. The checks do not derive the divisor or establish that an award applies.

For a `fixed_annual` allowance that follows the salary conversion rule, set
`"allowance_divisor": "payroll_salary"` on that condition and cite the rule.
The snapshot and activity commands then use the active salary's exact divisor
on each priced date. Pricing fails if the selected divisor is missing.
Unselected allowances still use paid hours. Capacity continues to use paid
hours for all components. The separate [periodic allowance](periodic_allowance.md)
calculation uses its own declared period count. Count a payment only once.

For example, suppose the annual allowance is 5.15% of a reference grade
paying AUD 80,000. Supply `"value": "4120"` with `"unit": "AUD/year"` even if
the worker earns a different salary. With a salary divisor of 5,947/3, the
allowance contributes exactly 12,360/5,947 AUD per hour. A salary fraction
would instead use the worker's own salary. The caller supplies eligibility,
the dated reference amount and its calculation evidence.

The [synthetic NSW dental example](../examples/dapane/nsw-dental-divisor-synthetic-release.json)
combines a full-time-equivalent annual salary with separate salary, weekly-rate
and hours sources. The [dental award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-dental-officers.pdf)
defines weekly rates using `52.17857`; the
[professional conditions award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-ph-prof-associated-staff.pdf)
states a one-thirty-eighth hourly rate for permanent part-time employees and a
three-hour minimum for each start. The example's exact divisor is therefore
`99139283/50000` for this specified calculation. The fictional appointment,
applicable first full pay period, and 52-week annual capacity are assumptions.
The activity calculation prices supplied task time; it does not determine a
complete engagement or apply its minimum. This is not an employee's entitlement
or a conclusion that every dental appointment has the same conditions.

The separate `microcosting-healthworkforce-v2` command accepts a condition-release
JSON file, an activity JSON file, a local IANA timezone and an output path:

```sh
microcosting-healthworkforce-v2 --release release.json --activity activity.json \
  --timezone Australia/Brisbane --output result.json
```

It validates both input schemas and creates a new result file exclusively; it
will not overwrite an existing result. The command uses the limited method and
source assertions described above. The original CLI remains unchanged.
[Release history](condition_release_history.md) and
[pay-effective/retrospective authority](pay_period_effective.md) document the
separate effective-date and knowledge contracts; those methods do not infer cash
already paid or worker eligibility.

## Explicit cumulative overtime

`src.roster_costing.cost_overtime_period` supports one specified resource in one
explicit pay period. The caller supplies a reviewed, source-linked threshold and
salary-only multiplier, the complete eligible activity list, prior eligible hours,
and a history boundary at the first activity. The method rejects overlapping
activities, missing history, uncovered rule dates and source-hash mismatches.
Prior eligible-work hours cannot exceed the actual elapsed time between the
period start and history boundary; the comparison uses UTC elapsed time across
daylight-saving transitions. This check cannot establish that the supplied work
occurred or was eligible. Rules that credit extra or unworked hours require a
separately qualified method rather than an inferred adjustment here.
It applies the multiplier increment to salary only; other components are unchanged.
The salary rate uses the release's declared payroll salary divisor when present,
as in the ordinary-time ledger. The reviewed overtime rule must substantiate that
salary basis for the particular case; the method does not establish eligibility.
Results use `cumulative_salary_overtime_v2` when the release contains a payroll
salary divisor. Releases without one retain the existing v1 method and arithmetic.
The earlier v1 code used paid hours for the premium even when a divisor was
present; retain its original source revision for historical replay.
Earlier revisions also allowed prior history exceeding elapsed time. Preserve
their original inputs and software revision for replay; review the actual
history and the selected method before creating a successor request.
Totals retain each segment's conditions, rule ID, citation and source hash.

This is a narrowly defined arithmetic method, not an award interpreter. It does
not decide eligibility, reconstruct pay-period history, determine whether all
activities are eligible, calculate multiple overtime tiers, apply minimum
engagements, or combine penalties. The caller's completeness and review assertions
must be supported outside the calculation. Unsupported combinations must remain
outside this method until their actual interaction is modelled and verified.

## Capped daily overtime with a payroll divisor

The capped daily method can use a release's separate payroll salary divisor
when its `CappedDailyRule` includes a `PayrollBasisReview`. The review contains
the canonical `release_sha256` and a nonblank explanation of why that divisor
and the rule's sourced hourly cap apply together. The calculation rejects a
missing review, a review for a different release, or a review when the release
does not declare a divisor. Changing the release requires a new review.

The method reuses the exact salary basis from the ordinary ledger and replaces
only its salary contribution with the selected capped tier or time-off cash.
Other components remain in the base ledger once. Existing rules without a
payroll divisor retain their earlier serialized form and arithmetic. Source
and review fields are assertions: the caller must establish the current
instrument, the cap, worker eligibility and the selected rule interaction.

## Paid capacity and replacement-cover scenarios

`microcosting_healthworkforce.capacity_costing.capacity_scenario` starts from
the original worker's annual paid cost. Each disjoint lost hour reduces
productive capacity. The worker keeps paid wages and incremental cover adds
cost once. Cover output stays outside the denominator. A leave entitlement
(`PaidLeavePolicy`) alone supplies no lost hours.

For both `--capacity` and `--capacity-receipt`, a loss with only `loss_id` and
`hours` remains an analyst assumption (`CapacityLoss`). To supply an observed
annual total (`ObservedCapacityLoss`), include the fields shown for leave
in this synthetic request. Keep the source itself private. Use an opaque
record ID and omit worker identifiers.

```json
{
  "as_of": "2026-06-01",
  "losses_disjoint": true,
  "losses": [
    {
      "loss_id": "leave",
      "hours": "40/3",
      "quantity_kind": "observed_use",
      "release_id": "synthetic",
      "paid_hours": "2000",
      "period_start": "2025-01-01",
      "period_end": "2026-01-01",
      "recorded_on": "2026-01-10",
      "source_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "record_id": "annual-1",
      "basis": "Synthetic yearly record"
    },
    {"loss_id": "training", "hours": "20/3"}
  ],
  "cover_hours": "10",
  "cover_hourly_cost": "60"
}
```

Each observation must match the release ID and paid hours. Use one reporting
window from the first day up to the exclusive end, either the same date a
year later or 52 or 53 whole weeks later. The record must be available from
the final reporting day through the release's `as_known_at` cutoff, inclusive.
If the release omits that cutoff, `as_of` sets it. A source SHA-256 and
record ID may occur together only once. The caller must verify the record,
comparability of the period and exposure, and absence of overlap. The model
does no extrapolation. Only assumptions can link to workbook assumption cells.
The receipt retains both kinds of loss under the existing `assumptions` key.

For a synthetic annual salary of AUD 100,000 and 2,000 paid hours, this
request gives 20 lost hours, 1,980 productive hours and AUD 600 cover cost.
The exact cost per productive hour is 100,600 / 1,980 = 5,030 / 99 AUD.

The conditions CLI also accepts `--capacity-receipt` with the same request
file used by `--capacity`. Its versioned JSON receipt retains the calculated
result, parsed scenario, resolved condition release, the SHA-256 of the exact
request bytes and the canonical release fingerprint. Any accepted workbook
origins are included in the resolved release before fingerprinting. The
original `--capacity` output remains available unchanged. The receipt contains
the supplied release and assumptions, so keep it with the inputs under their
existing privacy rules. A fingerprint identifies content; it does not prove
the source is authentic, the assumptions are appropriate or the result is an
accepted payroll entitlement.

```sh
python -m microcosting_healthworkforce.conditions_cli \
  --release /private/path/release.json \
  --capacity-receipt /private/path/capacity.json \
  --output /private/path/capacity-receipt.json
```

### Statistical weights and uncertainty

The [role comparison](workbook_medicare_method_change.md#compare-a-single-role-in-the-exploratory-psa)
uses `--psa-weights` and `--psa-weight-basis`. A `StatisticalWeight` assigns
a normalized share to one jurisdiction and personnel type. This controls
aggregation after costing. A `PSAScenario` distribution controls sampling.
Neither supplies a capacity loss.

The optional `run_psa_analysis(record_weights=...)` callback receives one
immutable `PSAWeighting` per resolved weighted input, before sampling.
The workbook receipt adds `weight_rows`, `positive_weight_rows` and
`sha256.resolved_weights` alongside the raw CSV hash. To reproduce the
digest, order the rows by jurisdiction and personnel type, including zeros.
Hash the UTF-8 JSON object containing `basis` and `rows` with each row's
`jurisdiction`, `personnel_type` and `share`. Use sorted keys, compact
separators, unescaped Unicode and the normalized Python float values.
This records the caller's choice. Selecting a population and validating the
weighting basis remain separate research decisions. The default equal-row
analysis emits no weight record.

### Tiered overtime

`microcosting_healthworkforce.tiered_overtime.cost_tiered_overtime` extends the same explicit-period
method to strictly increasing cumulative thresholds with nondecreasing total
salary multipliers. It counts base cost once and reports each incremental
premium. Hours above a later threshold also appear in earlier threshold totals;
these are cumulative, not mutually exclusive bands. Decreasing multipliers,
shift-specific thresholds, premium stacking and minimum engagements are not
supported by this method.
Incremental tier multipliers are formed without rounding the supplied Decimal
values. Tier premiums, base cost and total are each projected once from exact
fractions using the active Decimal context; independently projected row amounts
may sum differently. Earlier revisions could round multiplier differences before
calculating even the reported exact total, so retain the original revision for
historical replay and review any affected results.
The v2 roster CLI also accepts one explicit tiered rule in the existing
`--roster` request. The [synthetic release](../examples/dapane/tiered-roster-synthetic-release.json)
and [request](../examples/dapane/tiered-roster-synthetic-request.json) use a
single $50 hourly salary, nine prior hours and two reviewed fictional tiers.
Run from a checkout with unused output paths:

```sh
microcosting-healthworkforce-v2 \
  --release examples/dapane/tiered-roster-synthetic-release.json \
  --roster examples/dapane/tiered-roster-synthetic-request.json \
  --output /tmp/tiered-roster.json
```

The exact result is `615/4` AUD. A tiered request returns a versioned envelope
with the validated request, exact request-file SHA-256, normalized release
SHA-256 and the existing tiered result. Its rational total is represented by
`exact_total_numerator` and `exact_total_denominator`; per-tier Decimal displays
remain subject to the active Decimal context. Existing one-rule and dated-rule
roster requests keep their earlier output shape. No real assignment, award
eligibility, premium stacking or cash timing is inferred.

The corresponding tiered result uses `cumulative_salary_overtime_tiers_v2`
when its release contains a payroll divisor, and retains v1 otherwise.
The minimum-engagement composition retains its interaction method ID and
records the selected cumulative method in its nested overtime result.

## Explicit minimum engagement

`src.minimum_engagement.cost_minimum_engagement` supports one explicitly eligible
engagement contained within a local calendar date. It pays all base components
for worked hours and adds any guaranteed minimum hours using only the components
specified in the reviewed rule. It rejects unknown components, uncovered source
or rule dates and unconfirmed eligibility. Additional hours use the local-day
rate as a declared allocation method; their actual timing is not inferred. This
method does not combine the minimum with overtime, shift penalties, multiple
engagements or changes across local dates.

The v2 CLI runs the same method through `--minimum-engagement`. The
[NSW dental release](../examples/dapane/nsw-dental-divisor-synthetic-release.json)
and [request](../examples/dapane/nsw-dental-minimum-synthetic-request.json)
assume one eligible permanent part-time start under clause 5, Part 1(ii) of
the scoped professional conditions award. The request specifies the local
timezone, actual activity, included component and reviewed rule. Run the
fixture from a checkout with an unused output path.

```sh
microcosting-healthworkforce-v2 \
  --release examples/dapane/nsw-dental-divisor-synthetic-release.json \
  --minimum-engagement examples/dapane/nsw-dental-minimum-synthetic-request.json \
  --output /tmp/nsw-dental-minimum.json
```

One hour of work plus two hours of guaranteed salary gives exactly
`16718850000/99139283` AUD. The version 1 receipt keeps the resolved release,
validated request, their fingerprints and the rule source. The example uses
a fictional appointment and pay period. Submit each independently confirmed
start separately and use the appropriate rule for its pay components.

## Selected minimum and tiered overtime interaction

`src.rule_interaction.cost_minimum_with_tiered_overtime` composes the existing
minimum and cumulative overtime methods for one local-day activity, one
release and a complete supplied pay-period history. The caller explicitly
provides reviewed, dated authority for the minimum, the tiers and their
interaction. Only actual worked time enters the overtime tiers; unworked
minimum top-up is paid at the selected ordinary components and is not added to
the tier history. The minimum is included once in the rational total. Each
nested tier result contains that same minimum for audit and must not be summed
as an independent bill.

The fictional example uses a $50 hourly salary, a three-hour minimum, two hours
of work and two cumulative tiers. The exact result is `815/4` AUD. Run it with
an unused output path:

```sh
microcosting-healthworkforce-v2 \
  --release examples/dapane/tiered-roster-synthetic-release.json \
  --minimum-tiered examples/dapane/minimum-tiered-synthetic-request.json \
  --output /tmp/minimum-tiered.json
```

The versioned output retains the validated request, exact request-file hash,
normalized release hash, complete per-tier evidence and exact numerator and
denominator. This selected method does not infer eligibility, an actual award
interpretation, multiple engagements, assignment changes, recall, premium
stacking or a rounding policy.

Flat-rate, condition snapshot and condition-activity results expose
`exact_total_numerator` and `exact_total_denominator`: an unrounded rational
total calculated from the supplied conditions and quantities. Condition and
minimum-engagement Decimal amounts are each projected once from their exact
fractions using the active Decimal context. Projected components can still sum
to a slightly different Decimal than the independently projected total.
Combine the rational totals before applying a declared monetary rounding policy
when exact aggregation is required. Cumulative overtime, tiered overtime,
minimum engagement and capacity scenarios also expose exact rational totals;
the capacity scenario additionally exposes its exact productive-hour rate.

## Exact aggregate presentation

Flat-rate ledger rows retain `exact_hours_numerator` and
`exact_hours_denominator`, alongside their Decimal hours. Dynamic row hours use
exact elapsed microseconds and resource quantities; static rows retain the
supplied exact Decimal quantity as a rational number. Components are aggregated
from exact hours and source rates before each aggregate amount is projected once
to Decimal. The total is projected from the exact rational total, rather than
summing rounded Decimal row amounts.

Splitting an activity therefore preserves aggregate component amounts and the
reported total within the same Decimal context. Row-level Decimal amounts and
their sum can differ in final representation digits from a once-projected
aggregate; the rational quantities and exact total remain the accounting oracle.
This is numerical projection, not a currency-rounding policy. No industrial
rounding, cents allocation or payroll payment rule is inferred. Previously
serialized rows lacking exact hours must be recomputed from their source inputs,
rather than inventing zero or treating rounded hours as exact originals.
## Direct quoted units and dated events

`src.unit_quotes.price_units` prices explicit `QuoteQuantity` inputs against an
accepted `UnitQuoteRelease`. Each input names its quote, exact denominator unit,
valuation date, nonnegative quantity, provenance kind (`observed_use` or
`analyst_assumption`) and basis. Quantities at one date form a static snapshot;
quantities at different dates form a dated event series. Results retain the full
quote/source citation, quantity, release hash and exact `Fraction` amounts.

For example, a synthetic price of 100.01 AUD/fortnight and an independently
published 2700 AUD/annum can coexist. One fortnight costs exactly 100.01; one
annum costs exactly 2700. Neither quote is converted to the other. A quantity
of 0.5 fortnight must be supplied with its reviewed basis; the library does not
infer it from seven elapsed days, part-time hours or an annual divisor.

The release requires held primary sources with verified employer/classification/
jurisdiction scope, matching hashes, full effective-interval coverage and a
knowledge date covering source retrieval, any recorded source publication date
and the quote's known-from date. A missing publication date remains unknown;
the work date is not used to infer when a source became known.
Candidate quotes, overlapping same-component/unit versions, duplicate identities,
wrong units and dates outside a named quote are rejected, including for zero
quantities. Explicit quote IDs prevent silent substitution of another version.

This is direct price application. Worker eligibility, mutually exclusive
allowances, award comparisons, alternative payment arrangements, actual payroll
accrual/payment dates and partial-period allocation remain separate reviewed
inputs. A quantity spanning a price change must first be allocated by an explicit
qualified method. Annual and fortnight inputs must not represent the same cost
twice; no automatic combination with hourly/fixed-annual ledgers is performed.
The API does not assert a source-specific payroll rule, a full employment cost,
or empirical PSA validity. No real source rates or private records are bundled.

### Hourly availability and work from home

`microcosting_healthworkforce.availability_fee.price_hourly_availability`
joins an accepted hourly allowance quote to an ordinary conditions release
for the same appointment. Supply the available hours and valuation date in
`QuoteQuantity`. An `AvailabilityWork` value lists the actual hours for each
reviewed work group, the ordinary components, the tie rule and the basis
for those choices. An empty list of groups records an availability period
with zero work.

The allowance covers the supplied available hours. The method rounds each
work group to the nearest hour and applies a one-hour minimum to that group.
The result retains actual hours, payable hours, the two release hashes and
the exact allowance and ordinary costs. Use the actual work hours for any
separate worked-time calculation.

For the Tasmanian allied-health clause 16 example, the source supplies the
rounding quantum and minimum. The allocation into work groups, midpoint
treatment and any adjustment to the availability rate under clause 17
require their own reviewed inputs. For an availability period spanning a
price boundary, allocate the availability quantity and the reviewed work
payment groups to their verified valuation dates before pricing.
[Agreement clauses 16–18](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855133/Allied-Health-Professionals-Public-Sector-Union-Wages-Agreement-2025.pdf#page=12)

## Complete historical-hours comparison

`src.historical_hours.select_normal_hours` supplies the quantity-base step for an
explicitly selected twelve-month/forty-week comparison method. It compares an
exact historical weekly average with commencement weekly hours and retains both
comparands, the winner (including a tie), original history rows, rule/source and
normalization declarations. It does not calculate monetary normal pay.

For at least twelve calendar months of verified continuous service, the method
uses the preceding calendar anniversary window. For shorter service of at least
forty weeks, it uses the whole service interval. The anniversary clamp convention
must be selected explicitly, including its treatment of leap day. This convention
is an execution choice requiring review; the library does not claim it is mandated
by every instrument. Service eligibility outside the selected comparison and all
employee/leave-route conditions remain upstream decisions.

Supply fully allocated `HistoricalHours` rows covering that exact window, including
explicit zero periods. Missing rows, gaps, overlaps, duplicate identities and rows
outside the selected window fail; the engine does not clip or distribute a total
across a boundary. History completeness and continuous-service verification must
also be asserted. The rule admits only matching held-primary source scope/hash
and a covered commencement date, with an explicit knowledge date.

The averaging exposure is a mandatory rational number of equivalent weeks with
its own kind (`reviewed_payroll_exposure` or `analyst_assumption`) and nonblank
basis. No value of 52, 26 or calendar days divided by seven is inferred. In a
synthetic calendar-day/7 scenario, 1500 hours over 365/7 weeks yields exactly
2100/73 hours/week; comparison with 20 selects the historical mean. Choosing a
payroll exposure instead remains an explicit input requiring source qualification.

This quantity selection does not choose wage rates or continuing allowances,
interpret service credit, establish variable-part-time/parental eligibility,
calculate leave accrual/payment, or infer cover/cash savings. The unresolved source
normalization convention remains visible even when a scenario's arithmetic passes.
No real employee histories or private instrument extracts are bundled.

## Exact selected-hours pricing and allowance interactions

`QuoteQuantity.quantity` accepts a nonnegative finite Decimal or an exact
Fraction. Existing Decimal inputs keep their behavior. Fractions remain exact
through pricing and JSON roundtrip, with no conversion to a context-rounded
Decimal quantity. Use `model_validate_json` for JSON; runtime revalidation retains
raw typed fields so an unchecked Python float copy is still rejected.

`src.normal_pay.price_selected_hours` connects a `NormalHoursSelection` to an
explicit `HoursPricingRequest` and accepted `UnitQuoteRelease`. It recomputes the
selection from its original rule/request/history, requires matching source scope
and knowledge date, and multiplies selected hours/week by the supplied exact week
quantity and an explicitly named hour quote. The request's valuation date selects
the applicable price; it does not assert a cash date or earned leave period.
Repeated calls can price separately qualified dated exposure partitions.

Supply additional allowance `QuoteQuantity` records separately in their own
source units at the same snapshot. A fixed fortnight quantity is not scaled a
second time by salary hours or the week exposure. Caller-declared base inclusions
and their basis are mandatory; an allowance already included in the base or a
second quote for the same component is rejected. Explicit exclusive-component
groups and an interaction basis are also mandatory (an empty tuple is a deliberate
no-groups declaration). Alternative categories cannot be combined, including when
one is already loaded into the base or has a zero supplied quantity. The engine
does not discover these source-specific groups from component names.

For the existing synthetic 2100/73 hours/week selection, one explicit week at
30 AUD/hour costs exactly 63000/73 AUD. A separately supplied half-fortnight at
100.01 AUD/fortnight adds exactly 10001/200 AUD. Results retain the recomputed
selection, exposure/inclusion/interaction declarations, source quotes and exact
component ledger. Monetary results are price exposures, not an assertion of pay
due. Eligibility, continuing status, allowance proration, calendar normalization,
paid/unpaid leave/accrual and employment endpoints remain separate qualifications.

## Paid-leave exposure state

`src.paid_leave.build_paid_leave` builds a dated ledger from an explicitly reviewed
`PaidLeavePolicy` and approved `PaidLeaveRequest`. Calendar absence, normal-pay-
equivalent salary exposure, accrual eligibility and entitlement-budget debits are
separate axes. Full pay uses the declared paid weeks; the selected half-pay option
spreads that exposure over twice the calendar duration. An advance election records
a separate caller-supplied earlier payment instruction, without adding a second
salary exposure or valuing actual cash.

The explicit calendar-days/7 convention and its basis are mandatory. Policy,
accrual-cap and caller split boundaries partition the approved episode. Half-pay
exposure beyond the independently declared accrual cap does not accrue additional
eligible weeks. An unknown paid cap or unpaid accrual factor remains null; the
known accrual subtotal is retained separately and is not an actual accrued-leave
credit. A numeric unpaid factor requires an explicit source-review or analyst-
assumption kind and basis; unresolved review requires null. No twenty-working-day rule is inferred from calendar days.

Entitlement offsets require a review kind and rationale. An unresolved offset
leaves debit/remaining-budget outputs null. Calendar-absence and normal-pay-
equivalent debit scenarios can be supplied explicitly, without implying either
is the correct interpretation of a particular instrument. Calendar absence limits
remain independent. Fixed-term episodes require a covering contract endpoint;
only an explicitly approved shorter endpoint truncates the planned exposure,
with unused salary-equivalent budget retained. It is not forfeiture or cash due.

All policy/approval/eligibility declarations and source scope/hash/date/knowledge
are validated. There is no default approval, employee classification, payroll
rounding or cash date. Keeping-in-touch work/extensions, family/route interactions,
other leave and approved extension processes need their own qualified state rules;
they must not be inferred from this core profile.

To price these exposures, partition rows at every applicable price boundary,
select covering quotes and pass each row's exact `salary_equivalent_weeks` to
`price_selected_hours` as its explicit week exposure. Supply allowances separately
with their own qualified units/continuation basis. The full and half profiles have
equal constant-price salary exposure; a wage increase during the longer half-pay
period can make their dated prices differ. This is exposure costing, not the
valuation or execution of an actual advance payroll payment.

## Keeping-in-touch history and extension decisions

`src.keeping_in_touch.evaluate_kit` validates a complete KIT history/scenario
against an explicitly reviewed rule and approved paid/unpaid chronology. The rule
must declare waiting-day thresholds, per-period versus whole-episode count scope,
a unique-local-calendar-day method and an interpretation kind/basis. No fourteen/
fifteen-day boundary or definition/operative count interpretation is selected by
default. Initial leave and an optional immediately following unpaid extension
must have complete nonoverlapping classifications and explicit approval.

Positive work fragments require return-to-employment purpose, both consents,
paid-work verification, quantity provenance and a supplied local day. Fragments
across entities on the same local day consume one day, while exact actual hours
remain separate. External records need their own qualification basis; they consume
count capacity but do not automatically become current-employer work or extension.
The current employer's request wait does not adjudicate another entity's terms.
Counts remain conditional on complete relevant cross-entity history.

Source scope/hash/date checks apply at assessment and supplied work dates. An
approved future endpoint alone does not require future source coverage to count
today's history; projected work dates still need coverage. Observed work cannot
be after the knowledge/assessment date. Planned quantities remain explicitly
labelled assumptions.

Each counted day needs exactly one extension decision, independent of its number
of fragments. For current-employer work during paid leave, a positive calendar-
week delta requires source-review or analyst-assumption status/basis, or stays
null when unresolved. No part-day-to-full-day conversion is inferred. Unpaid or
external-only work requires a non-applicable primary extension decision and has
zero primary paid/unpaid extension. Known extension subtotals remain separate
when the total contains unknowns.

Results retain original work/decisions, day ordinals, count scope, exact total and
current-employer hours, rule hash and source/context declarations. Current-employer
actual hours can be supplied separately to an applicable hourly pricing method;
foreign hours must not be priced under that employer's quote. The method does not
move an approved leave endpoint, pause/reallocate parental salary/accrual or
execute a payment. Applying extensions to the leave/cost ledger still requires
qualified conversion, timing, contract and entitlement interactions.
