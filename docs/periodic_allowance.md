# Explicit periodic allowances

`cost_periodic_allowance` allocates one accepted `fixed_annual` condition across
caller-supplied ordinary-hour portions for a half-open payroll period. The caller
provides the full-time period hours, periods per year, labels and separate
accrual and payment factors. The output preserves each portion, source-linked
condition, and exact rational accrual and payment totals; callers choose any
rounding and presentation.

Use a positive `Decimal` or `Fraction` for `periods_per_year`. JSON accepts
a decimal string such as `"26"` or an exact fraction such as `"313/12"`.
Parent periods and their segments must use the same divisor.

For example, an accepted full-time annual allowance of $1,975, 30.4 ordinary
hours, 76 full-time hours and 26 periods yields exactly $395/13 per period,
which displays as $30.38 when rounded to cents. The caller must select and
justify the period divisor; it is not inferred from a calendar or an annual
amount. A half-pay portion can use distinct accrual and payment factors if the
applicable source supports those assumptions.

Each interval passed to `cost_periodic_allowance` needs one accepted condition
that covers the entire interval. Use `cost_periodic_allowance_schedule` when a
nominal period contains a rate change. Pass the whole period and its ordered
segments. The segments must cover the period contiguously, retain its full-time
hours and annual divisor, and conserve allocated hours for every combination
of label, accrual factor and payment factor. The result retains each segment
and sums exact accrual and payment amounts separately.

Use the condition's actual effective date when splitting. For an increase due
from the first pay period starting on or after 1 July, a fortnight starting
24 June keeps its existing rate throughout. The new rate starts on 8 July
if that is the next period on the supplied payroll calendar.

Supply reviewed eligibility, payroll dates, hours and factors. Allocation
hours may not exceed the specified full-time hours. When combining ledgers,
count the allowance once.

## Price a reviewed period from JSON

Use `--periodic-allowance` with `--release` or a selected edition from
`--history`. Provide a component and an explicitly allocated period. The
output retains the selected condition, release SHA-256, inputs and exact
accrued and payable amounts.

The Queensland example models an eligible category C health practitioner and
uses the AUD 1,975 annual amount from the 17 October 2023 column. It applies
the policy's 30.4/76 hours and assumes 26 equal periods. The fictional period
classifies all 30.4 hours as half-pay leave. The guideline allows full accrual
and the policy pays half, giving exact accrued AUD `395/13` and payable
AUD `395/26`. Keep the allowance separate from the source's leave-loading,
penalty, overtime and superannuation bases.
[Agreement, clause 6.2](https://www.qirc.qld.gov.au/sites/default/files/2023-06/2023_cb43.pdf#page=31)
· [C42, sections 1.1 and 1.4](https://www.health.qld.gov.au/__data/assets/pdf_file/0037/395893/qh-pol-146.pdf)
· [Guideline, section 4](https://www.health.qld.gov.au/__data/assets/pdf_file/0027/731196/qh-gdl-146-1.pdf#page=5)

```sh
microcosting-healthworkforce-v2 \
  --release examples/periodic_allowance/qld-c42-release.json \
  --periodic-allowance examples/periodic_allowance/qld-c42-half-pay.json \
  --output qld-c42-result.json
```

Supply the actual appointment, facility category, eligible hours and payroll
period before using a release for a real case.

## Inaccessibility milestones and instalments

Use `price_inaccessibility_first_payment` and
`price_inaccessibility_recurring_payment` from `src.inaccessibility`
for reviewed single-category cases. Select an accepted annual quote
with unit `annum` and component `inaccessibility-category-N` for the
applicable category and valuation date. Supply the reviewed employment
fraction and evidence for eligible service and previous payments. Set
`service_assessed_through` to the last date covered by that assessment,
on or before the valuation date.

For the standard first milestone, categories 1–3 use six completed
eligible months and half the annual amount. Categories 4–7 use twelve
completed eligible months and the full annual amount. A completed,
unpaid recurring instalment after the initial milestone uses one
quarter of the annual amount. The supplied employment fraction applies
to each calculation. An unpaid, completed instalment at half time
therefore costs 150 from a synthetic annual quote of 1,200.

Provide a stable payment ID for each case so the resulting ledger row can be
matched to its payment history. This API prices a supplied case.
Calendar derivation, mixed-category service and vocational rotation
eligibility require separate evidence and methods.

For a reviewed single-category vocational RMO rotation case,
`price_inaccessibility_rotation_payment` applies the four-completed-month
threshold within the declared service year. The service assessment date
must fall within that year. Supply the reviewed annual
fraction as a decimal or exact fraction, separately from the employment
fraction. The calculator checks the supplied prior-payment status.

For Queensland Health, match the actual service location to the
community and category table in MOCA7 clause 8.1.1. Confirm appointment
coverage and the agreement operative for the service period before
selecting a quote.
[QIRC certified MOCA7](https://www.qirc.qld.gov.au/sites/default/files/2025-11/2025_cb128.pdf)

For reviewed concurrent or sequential service across categories, pass
one `InaccessibilityCategoryPayment` per payable share to
`price_inaccessibility_category_payments`. Supply the applicable
annual quote, a unique payment ID and the reviewed annual fraction
as a `Fraction`. Keep employment proration separate. For example,
a reviewed one-third annual share at half time prices one-sixth of
that category's annual quote. The assessment evidence should identify
the qualifying engagements and prior payments. Use distinct payment
IDs for distinct instalments so the resulting rows can be reconciled.

## SA Consultant regular remote-call allowance

For a regular one-in-four roster, clauses 34.3 and 34.3.1 of the signed
2022 agreement set the annual allowance at 9.5% of the sum of the scheduled
annual salary and any eligible managerial allowance. The fortnightly amount
uses the factor `12/313` and excludes
periods on leave. Use `periods_per_year=Fraction(313, 12)` on the accepted
annual condition and supply the eligible and leave portions. [Signed agreement, clauses 34.3–34.3.1](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=25)

In the declared full-time example, Schedule 1.1 Consultant Step 1 is
AUD 220,914 per year and the small-unit managerial allowance is AUD 9,385.
The resulting annual remote-call condition is AUD 21,878.405. One fully
eligible fortnight costs exactly `13127043/15650` AUD. A period with half
its declared hours eligible and the other half on leave costs
`13127043/31300` AUD. The example gives the leave portion zero accrual and
payment factors. Comparing a fictional AUD 419.39 posting with that exact
payable amount gives a signed difference of `-34/7825` AUD. Individual eligibility,
roster frequency, applicable salary schedule, eligible managerial role
and the period allocation are required inputs. [Schedule 1.1](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=44) · [Schedule 3.1](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=50)

## Transfers across releases

For a transfer across releases, use
`cost_periodic_allowance_across_releases(component, period, allocations)`.
Each allocation pairs the segment with its applicable condition release.
Supply the same allowance component and the parent denominators throughout.
The schedule preserves each segment's release ID and hash and checks the
classified hours and factors across the whole payroll period. The caller
supplies the reviewed assignment and facility evidence for each segment.

## Queensland medical vehicle allowance

Use `moca7_vehicle_level` with a reviewed SMO or MPPP appointment
covered by MOCA7 clause 11.33.2. Supply the actual classification
and the level of Medical Manager's Allowance received. A zero means
reviewed nonreceipt. Resolve missing receipt evidence before selecting
a level for a grade 13–24 appointment.

Use the selected level to identify the accepted annual vehicle
condition for the service period, then pass that condition's component
to the periodic costing API. Supply the reviewed fortnight denominator
and allocate ordinary hours and paid leave at their applicable pay
fractions. Unpaid leave has a zero payment factor. If the appointment
or manager allowance changes within a fortnight, use
`cost_periodic_allowance_allocations(period, allocations)`. Supply
one tuple of release, selected component and period segment for each
effective interval. The segments must cover the whole fortnight in order,
retain its full-time hours and annual divisor, and reconcile the hours
for every label and pair of accrual and payment factors. Retain the
appointment and receipt evidence for each selection.

The Queensland Labour comparator reselects the vehicle level using each
month's progressed pay point. The FTE comparator keeps its initial level.
Record which behavior a workbook comparison uses. For MOCA7, select a
level from the reviewed appointment for each effective interval. The
workbooks' projected rate increases are separate from that selection.

[QIRC certified MOCA7, clause 11.33](https://www.qirc.qld.gov.au/sites/default/files/2025-11/2025_cb128.pdf)

## Receipt-based vehicle travel exclusion

Use `src.vehicle_allowance.price_vehicle_travel` for a reviewed rule
that excludes an Award kilometre payment when the worker receives
a recurring vehicle allowance. Supply the exclusion source and hash,
travel component, effective interval and knowledge date. Each travel
case supplies explicit receipt or nonreceipt evidence for the worker
and valuation date. The result retains suppressed cases and prices
the remaining kilometres against the applicable release.

Value the recurring allowance separately using its own payable
period and leave portions. The caller must match the receipt evidence
to the worker and travel date.

## EDON recurring vehicle allowance

For an appointment verified under Queensland Health C24, use the dated SES
amount and classify the period into paid, half-pay and unpaid leave portions.
The policy pays the vehicle allowance in full during paid leave, at half
rate during half-pay leave and at zero during unpaid leave. Keep these
payment factors separate from any independently established accrual factors.

Exclude this component from the superannuation, annual leave loading and
termination payment bases when applying C24. Use separate travel quantities
for authorised private-vehicle travel.

[Queensland Health policy C24, sections 1 and 1.4](https://www.health.qld.gov.au/__data/assets/pdf_file/0026/164078/qh-pol-176.pdf)

## Payroll assignment binding

Set both `resource_id` and `allocation_id` on an allowance period to
bind it to a payroll assignment. Every segment of a bound schedule
carries the same pair. Payment reconciliation checks that the payroll
posting has those identities. For unbound periods the caller supplies
the assignment match.

A posting may also carry `earned_from` and `earned_to` as a half-open
date interval. Supply both dates when payroll identifies the earning
period. Reconciliation checks them against the priced allowance period.
The paid contribution calculation still selects its period and rate
using `paid_at`, including when the payment arrives late.

## NT half-pay parental leave

Clause 80.19(d) of the NT Aboriginal Health Practitioner agreement
doubles the duration when an employee elects half-pay parental leave.
Leave entitlement accrual and counted service under clauses 80.19(d)
and 80.19(h) follow the full-pay equivalent duration. Record those
quantities separately from the accrued monetary allowance.

The synthetic costing example uses a payment factor of 0.5 throughout
the extended period. Use that factor for an actual allowance only once
continued eligibility under clause 46, the effect of Annexure A and the
payroll conversion have been verified.

At an unchanged rate and equal contracted hours per fortnight, two
half-pay fortnights yield the same exact payable allowance as one
full-pay fortnight. If the annual rate changes, value each fortnight
under its applicable release.
