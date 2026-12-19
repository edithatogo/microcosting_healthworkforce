# Whole-period contribution comparisons

`src.period_contributions` implements `aggregate_then_greater_total_v1` for
one or more reviewed contribution definitions. Each alternative names its own
hourly earnings components and effective-dated fraction schedule. The library
sums each alternative over one explicit comparison period, then selects the
largest **period total once**. It retains losing alternatives and all ties.

For example, two hours earn salary of $100 each. Only the first hour earns a
$100 supplement. A broad alternative is 10% of salary plus supplement; a narrow
alternative is 15% of salary. Broad is $20 + $10 = $30; narrow is $15 + $15 = $30.
The contribution is $30 and base plus contribution is $330. Choosing the larger
amount independently each hour would incorrectly charge $35.

## Python interfaces

Create a `ContributionPeriod` with a stable period/resource/allocation identity,
aware start/end instants and `earnings_complete=True`. This assertion belongs
to the caller: it means all relevant earnings are supplied, including carry-in
where required by the selected comparison period. An empty complete period is
zero earnings; missing history cannot be represented as an empty period.

Create a reviewed `ContributionRule` with an output component, effective local
dates, timezone, source identity/hash/citation and one or more
`ContributionAlternative` definitions. Each alternative supplies explicit base
component names and reviewed `ContributionFactor` intervals. Sources must cover
the exact employer, jurisdiction, classification and entire comparison period.
Every relevant rate must contain every required base, including explicit zeros
for known absent components. Missing components are errors. For a levy with one
reviewed basis, supply a single alternative. Its total is the selected amount.
Periodic allowance payments require a separately dated posting and assignment
binding before they can be included in a paid-earnings basis.

Call `cost_contribution_activities(release, period, rule, activities)` for
complete earned activities. Wage and factor changes split the candidate ledger
independently. Activity order does not change totals. Activities must fit inside
the period and refer to one resource, one physical allocation and a resource
quantity of one. Duplicate/overlapping work is rejected by the base costing
contract. Elapsed time uses UTC microseconds and exact rational arithmetic;
no Decimal tolerance or intermediate money rounding changes the selected total.

Call `cost_contribution_snapshot(release, period, rule, at, resource_use)` for
an explicit complete quantity at one assumed snapshot price. Each alternative
must have a single factor covering the period, and quantity cannot exceed its
elapsed hours. This mode is a constant-price quantity scenario. Use earned
activities when factor or actual wage timing matters.

Both functions return `PeriodContributionCost`: the unchanged base cost ledger,
comparison period/rule, candidate rows with factor and rate lineage, every
alternative's exact `Fraction` total, all winning identities, one exact selected
contribution and exact combined total. The selected contribution is separate
from base components. A release already containing its named output component
is rejected to prevent charging it twice. This Python API does not add a CLI mode.

## Reviewed earnings caps

A contribution alternative can carry a `ContributionCap` with a reviewed
source, a limit, a cap window and prior eligible earnings through the start
of the costing period. Supply an explicit zero when the period starts at
the cap window boundary. The source must cover the entire cap window and
the costing period must fit inside it.

The calculation consumes the remaining earnings base in chronological order.
The ledger keeps both the gross `base_amount` and the `eligible_base_amount`
used for capped pricing. For example, a 62,500 limit with 60,000 already
earned leaves 2,500 available. If the period adds 5,000 of eligible earnings
at 12%, its capped contribution is 300. Each alternative is priced separately
before comparing totals.

## Price the Australian general super guarantee

The successor candidate includes the ATO general rates and maximum
contribution bases for 2022–23 through 2026–27. The quarterly
ordinary-time-earnings schedule applies through 30 June 2026. The
qualifying-earnings schedule starts on 1 July 2026 and uses a financial-year
cap. The general fraction is 12% on both sides of that boundary. The
published 2025–26 quarterly cap is AUD 62,500 and the published
2026–27 annual cap is AUD 270,830.
[ATO rate and cap tables](https://www.ato.gov.au/tax-rates-and-codes/key-superannuation-rates-and-thresholds/super-guarantee) ·
[ATO changeover guidance](https://www.ato.gov.au/businesses-and-organisations/super-for-employers/payday-super-how-to-manage-super-during-the-changeover)

Load the reviewed wage candidate and use
`candidate.superannuation.commonwealth.contribution_rule(...)` with the
local payment period, declared earnings basis, eligible component names
and known prior eligible earnings at the start of that period. The
builder selects one published cap window. For a single rule, supply a
period and history within that window. The rule requires an AUD release
and explicit payroll postings through `cost_contribution_payments`. Use
the scoped ATO rates source in that release and substantiate component
classification from the dated earnings rules.
[ATO qualifying earnings guidance](https://www.ato.gov.au/businesses-and-organisations/super-for-employers/paying-super-on-payday/what-payments-are-qualifying-earnings)

A posting can carry an earned interval before 1 July and a payment date
on or after 1 July. Retain the earned interval in the ledger and select
the statutory basis and cap history using the local payment period.

For a continuous history that spans multiple windows, use the same
schedule's `cost_payments` method. Each resource needs one local time zone
across the relevant rates. The release must cover the worker and the
source for each window. Declare every applicable earnings basis, even
when a window contains no payments.

```python
from decimal import Decimal

windows = candidate.superannuation.commonwealth.cost_payments(
    release,
    period,
    payments,
    components_by_basis={
        "ordinary_time_earnings": ("salary",),
        "qualifying_earnings": ("salary", "extra"),
    },
    prior_eligible_earnings=Decimal("62450"),
)
```

This fictional Brisbane example treats `extra` as eligible only under
the second basis. Confirm actual component classifications separately.
Start one hour before 1 April 2026 with AUD 62,450 already used. A salary
payment of 200 before midnight adds 6 in super. A salary payment of
63,000 at midnight starts a new quarter and adds 7,500. An extra 100
paid just before July stays in the ledger with no contribution. An
extra 270,800 earned in June and paid at midnight on 1 July leaves
30 of the annual cap. A salary payment of 200 on 1 October uses that
remainder. The two payments together add 32,499.60 for the new year.

Supply a complete history for one resource and allocation, including
payments outside the chosen bases. Each local boundary belongs to the
next window. Results retain empty periods, chronological postings and
exact amounts. Payment IDs must be unique across the history, ignoring
surrounding whitespace. Use exact component names without padding.
The opening balance must be zero at a cap boundary. Split histories
when the reviewed classification or payroll time zone changes and
carry forward eligible earnings within any unfinished cap window.

The eight linked award clauses retain separately stated paid-leave,
work-related absence and legacy tertiary-scheme provisions. Apply those
provisions using the actual appointment and arrangement evidence. The
general rule prices the minimum for reviewed eligible payments. Actual
fund receipts, exceptions, offsets and payment deadlines require their
own facts and calculations.

## Applicability and limitations

The caller must substantiate the comparison period, eligibility, selected bases
and fractions from the governing instrument. Resource employer/classification
scope is fixed over the period. Review flags and hashes bind supplied evidence;
they do not independently establish legal correctness or completeness of earnings.

This method values earned hourly components. It does not infer payment dates,
statutory ordinary-time earnings, statutory cap selection, credits, retrospective payroll,
minimum contributions, individual written arrangements or rounding conventions.
Explicit `required_capabilities` outside this method are rejected. Select another
qualified method when these conditions matter; do not silently omit them.

In particular, the unresolved Queensland VMO superannuation source chain is not
promoted by these synthetic tests. No universal rate, common base or VMO worker
eligibility is supplied. This capability supports testing a later verified rule;
actual source and arrangement qualification remains a separate task.

A period may retain an explicit `planned_remittance_at` timestamp at or after
its end. This is a timing assumption carried with the ledger. Pricing still
uses the earnings period. The timestamp does not establish a due date or
record a completed payment.

## Queensland medical officer vehicle allowance

For a reviewed MOCA7 scenario, clause 2.7.4 calls for comparing the
Commonwealth and Queensland employer contributions. Configure each
alternative with its own dated base, factor and applicable cap. Compare
the calculated amounts over the same reviewed period. The Commonwealth
and Queensland rates alone cannot determine which amount is greater.

Clause 11.33 describes a recurring cash payment in lieu of a supplied
vehicle. Keep it separate from reimbursement of work-related vehicle
expenses. For each alternative, resolve the payment's treatment against
the dated earnings definition and employee category. The Queensland
regulation distinguishes employer salary under section 4 from
superannuable salary under section 5. Apply the definition referenced
by the selected contribution row, including any applicable section 15
agreement. For a paid-earnings calculation, qualify the allowance's
payroll posting and assignment binding before including it.

Use `reconcile_allowance_payment` to compare a priced periodic
allowance with a caller-matched payroll posting. Pass that reconciliation
through `allowance_reconciliations` in `cost_contribution_payments`, and
pass the remaining postings through `payments`. Together they must cover
the complete period. Each reconciled posting enters the calculation
through its reconciliation. Supplying it in both arguments raises a
duplicate payment error.
It retains any paid-versus-payable difference and prices the actual
posting against each reviewed base that includes its component. This
keeps the allowance calculation and its cash posting separately auditable.

## Queensland long-service leave levy

The [Treasury Central Scheme guidelines](https://www.treasury.qld.gov.au/files/Long-Service-Leave-Central-Scheme-Guidelines-2.pdf)
distinguish monthly expense recognition from quarterly remittance.
Use a single contribution alternative for a reviewed levy base. For
monthly costing, price each month using its eligible gross earnings.
Aggregate those expenses for the quarter and retain the remittance
date separately. The engine preserves an explicit planned remittance
timestamp. A statutory due date requires the applicable working-day
calendar and the agency's remittance schedule. Use
`quarterly_levy_due_date(quarter_end, working_days)` to count the
12 working days after a calendar quarter ends. Supply a Boolean
classification for every intervening date, including non-working
days. The returned date is conditional on the supplied calendar.
Use the returned date as the conditional receipt deadline. Treasury
requires one remittance per agency or pay-office code per quarter and
remittance information at least one day before the EFT. Record the
information submission, EFT and receipt separately. The costing engine
calculates expenses and the conditional deadline. Remittance compliance
requires the actual submission and payment records.

Confirm member agency coverage, employee eligibility and payroll
component mapping before setting the base. The historical workbook
includes the vehicle allowance. A current levy calculation requires
evidence that the agency includes that payment in eligible gross
salary. Keep claims for leave paid separate from levy expenses.

## Historical Queensland workbook reconciliation

In the recalculated Senior Medical Officer diagnostic, 24 assignment
months had positive vehicle allowance. Independent component sums
reproduced all 96 downstream results for superannuation, long-service
leave levy, WorkCover and total cost within AUD 0.00000001.

The workbook includes vehicle allowance directly in each on-cost
base. Its WorkCover calculation also includes superannuation and
long-service leave levy. Preserve those dependencies when reproducing
the historical model. For current WorkCover costing, classify the
payment against the applicable premium guidance. The [WorkCover
wages manual](https://www.worksafe.qld.gov.au/__data/assets/pdf_file/0014/17240/wages-definition-manual.pdf)
distinguishes remuneration from reimbursement of work expenses.

Central West HHS's [2024–25 financial statements, notes B2-1 and B2-2](https://www.centralwest.health.qld.gov.au/__data/assets/pdf_file/0018/450702/central-west-hhs-annual-report-2024-2025.PDF)
show separate premium costs for directly employed staff and charges
for staff supplied by the Department of Health. When costing supplied
staff from the HHS perspective, use the applicable service charge.
When consolidating the HHS and Department perspectives, eliminate the
internal recharge and retain the external premium once. The annual
report establishes the accounting pathways. A dated policy or service
charge schedule is needed to price an individual assignment.

A reviewed fixed service charge can be priced as a dated unit quote
using the service agreement as its source. A reviewed percentage charge
can use a single contribution alternative with the agreement's explicit
earnings base. Keep the recharge and insurer premium in distinct
components and ledgers. These pricing APIs calculate the separate
charges. Consolidation and verification of matching inter-entity entries
require a separate accounting step.

## Queensland contributions on period salary

Use `QueenslandPeriodSalary` for a single reviewed pay period in
2023–24 under the [as-made regulation](../conductor/tracks/workforce-source-coverage_20261106/plan.md#queensland-period-salary-evidence--19-december-2026).
Check the employer, fund, age, employment and membership terms first.
The following scenarios assume ordinary unmodified terms. Leave
compensation in lieu of pay, agreed variations and special categories
outside this comparison.

| Arrangement | Schedule 1 | Member percentage input | Employer calculation |
| --- | --- | --- | --- |
| `part1_casual` | Part 1 item 2, eligible casual | `None` | 12.75% of salary |
| `part1_other` | Part 1 item 5 | `None` | 12.75% of salary |
| `part2_basic` | Part 2 item 2 | `None` | 11% of salary |
| `part2_comprehensive` | Part 2 item 3 | 2, 3, 4 or 5 | Higher of 11% of salary and the corresponding 9.75%, 10.75%, 11.75% or 12.75% of superannuable salary |

Use separate, non-overlapping postings for `ordinary` and `paid_leave`.
Both count towards both bases. Only salary also includes `over_award`,
`shift_loading` and `commission`. The ledger retains but excludes
`termination_unused_sick_leave`, `termination_unused_annual_leave` and
`termination_unused_long_service_leave`. Other components need separate
review. An unclassified fee or allowance stops the calculation.

Supply the [historical register](../conductor/reviews/workforce-historical-super-sources.json)
as bytes and a separately reviewed AUD release for the Queensland
appointment on Brisbane dates. Scope `qld-regulation-2023` and, for
part 2, `ato-sg-tables` to the same employer and classification. Both
the registered and scoped captures must be available by the review date.
Keep the request and scope evidence with the result.

```python
from datetime import date
from microcosting_healthworkforce.workbook_superannuation import QueenslandPeriodSalary

case = QueenslandPeriodSalary(
    arrangement="part2_comprehensive",
    member_percent=5,
    reviewed_on=date(2026, 12, 19),
    coverage_evidence="Fictional eligible member under 75, unmodified terms",
)
result = case.cost_payments(raw_sources, release, period, payments)
```

For $800 ordinary pay, $200 paid leave and $200 shift loading, the
two period totals are $132 and $127.50. The employer amount is $132.
With the loading paid in a different period the comparison must be
made again for each period. This calculation uses the charge percentage
on salary. It does not add a separate general guarantee, calculate
employee deductions, set a remittance date or apply a prior-year credit.

## Check a Queensland accumulation row

For an independently reviewed accumulation member, pass `membership`
to the [period calculation](#queensland-contributions-on-period-salary).
This checks the employer and arrangement against a specific row of
the [2023 schedule](../conductor/tracks/workforce-source-coverage_20261106/plan.md#queensland-employer-rows--19-december-2026).
Omitting the argument leaves the arrangement entirely caller-supplied.

| Evidence declared by `basis` | Non-casual options | Casual options |
| --- | --- | --- |
| `statutory_hhs` — statutory Hospital and Health Service | Part 1 other | Part 1 casual |
| `qas_service_officer` — Queensland Ambulance Service officer | Part 1 other | Part 1 casual |
| `griffith_approved` — Griffith University approval | Comprehensive | Basic or comprehensive |
| `cqu_approved` — Central Queensland University approval | Basic or comprehensive | Basic |
| `cqu_2014_transfer` — qualifying Central Queensland University transfer | Basic or comprehensive | Excluded from this row |

For example, suppose the fictional release and the preceding payment
example cover an approved non-casual Griffith University member whose
actual comprehensive rate is 5%.

```python
from microcosting_healthworkforce.workbook_superannuation import QueenslandAccumulation

row = QueenslandAccumulation(
    employer="Griffith University", basis="griffith_approved", casual=False
)
result = case.cost_payments(raw_sources, release, period, payments, membership=row)
```

Use the exact legal employer in the rate and the membership record.
Verify the statutory HHS identity separately. Do not infer it from a
hospital name. Record the appointment, approvals, membership, election,
transfers and dates in the review referenced by `coverage_evidence`.
The `arrangements` property lists candidates. Even a single candidate
needs evidence of the actual terms. Keep the declaration with the
result. The rule citation records the schedule page, basis and status.
Defined benefits and altered terms remain outside this check.

## Queensland one-off contribution comparison

Use `QueenslandTopUp` for the [historical non-police example](../conductor/reviews/psa-prior-provenance-20261106.md#why-the-queensland-figures-cannot-be-added).
The source describes a total for 2022–23 ordinary time earnings (OTE)
with a possible one-off payment in 2023–24. Keep the later recurring
contribution separate. The workbook's state and percentage cannot
establish eligibility.

Run from the project root or the extracted source archive with the
package installed. The dates and amounts below are fictional.

```python
from datetime import date
from decimal import Decimal
from pathlib import Path

from microcosting_healthworkforce.workbook_superannuation import QueenslandTopUp

registry = Path("conductor/reviews/workforce-historical-super-sources.json")
case = QueenslandTopUp(
    case_id="example",
    coverage="eligible_non_police_scenario",
    complete=True,
    ote_2022_23_aud=Decimal("100000"),
    employer_credits_2022_23_aud=Decimal("10500"),
    top_up_already_credited_aud=Decimal("250"),
    crystallised_on=date(2023, 8, 1),
    planned_payment_on=date(2024, 6, 30),
    reviewed_on=date(2026, 12, 19),
    eligibility_evidence="Fictional appointment and adjustment date",
    earnings_evidence="Example full-year OTE",
    credit_evidence="Example employer and adjustment statements",
)
result = case.compare(registry.read_bytes())
print(result.remaining)  # 2000
```

The target is AUD 12,750. Subtract 10,500 in prior-year employer
contributions and 250 of the same adjustment already credited. Include
each amount once. Supply disjoint totals for one appointment, exclude
member contributions and use zero only when confirmed. The caller must
reconcile the underlying statements. The calculator cannot detect a
repeated transaction within supplied totals.

The example assumes the adjustment arose on 1 August 2023. Supply the
reviewed date in that financial year. Use `None` for an unknown payment
plan. The review must cover the retained source capture. The returned
`balance.net_difference` keeps the signed difference. An excess leaves
zero remaining and establishes no right of recovery. The result retains
the scenario and source and changes no workbook or payroll entry.
