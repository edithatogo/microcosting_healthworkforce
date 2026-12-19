# SA scientist overtime capability review — 6 November 2026

The retained [Medical Scientists award](https://www.saet.sa.gov.au/app/uploads/2023/07/279p-Award-July-2023.pdf),
PDF page 13, distinguishes MS1/MS2 ordinary hours from the nominal hours of
MS3 and above. Its historical clause 6.2 sets out authorised MS1/MS2 overtime,
a maximum-MS1 salary basis for MS2 overtime, a three-hour daily tier, special
weekend and public-holiday rates, daily calculation, quarter-hour computation,
a minimum time worked and agreed time off in lieu. The next page contains recall
provisions. The scanned page was visually checked. Applicability, any enterprise
agreement changes and an individual employee's classification remain unverified.

The current cumulative salary-overtime method assumes an uncapped salary basis
and nonnegative premium added to ordinary base pay. It cannot represent the
full cited interaction, and a generic 1.5 multiplier must not be presented as
implementing this award. A synthetic weekday example illustrates the accounting:
if four authorised overtime hours have an ordinary salary rate of $50/hour but
the explicitly applicable MS1 cap is $40/hour, and no weekend, holiday, recall
or time-off rule applies, the cited tier structure gives three hours at 1.5 and
one at 2.0, or $260. If an existing base ledger has already charged $200 for
those hours, the adjustment is $60. Depending on the cap and tier, an adjustment
to already-counted base can also be negative; an always-positive premium is not
a general solution. These are synthetic assumptions, not an accepted award
calculation for an individual.

Implementation needs an explicitly sourced cap and effective period, local-day
and roster history, an authoritative holiday calendar, eligibility, selection of
cash versus time off, a declared rounding convention including tie handling,
recall grouping, and a non-double-counting interaction with existing base pay.
Tests must independently cover the three-hour boundary, capped and uncapped
salary, negative adjustments, midnight and weekend transitions, public-holiday
precedence, quarter-hour and minimum-duration boundaries, recall overlaps and
time-off choices. The clause alone does not settle every interaction; reject
unreviewed combinations rather than infer precedence. The private source and
synthetic arithmetic receipt retains the source hash and clause references.

## Implementation follow-up

The daily capped overtime engine now covers an explicit salary cap and
signed adjustment to the base ledger. Its synthetic tests check tier
boundaries, prior history, unchanged allowances and rejection of bundled
salary. The cumulative-tier and session engines cover separate threshold
methods. All 20 focused tests across these three engines passed at 224f1d6.
The complete SA rule still requires current instrument and worker scope,
and reviewed interaction evidence for rounding, holiday precedence, recall
and time off in lieu.

## 2026 agreement interaction

The [SA Public Sector Enterprise Agreement (Salaried) 2026](https://www.saet.sa.gov.au/app/uploads/2026/03/SA-Public-Sector-Enterprise-Agreement-Salaried-2026-04032026.pdf)
links clause 15 to clause 6.1.3 of the Salaried Employees Interim Award.
That table lists the Medical Physicist ceiling at the top MPH-2 increment.
The Medical Physicist appendix separately applies the Medical Scientists
Award safety net and maps clause 6.2 references to MPH-1 registrars, with
a cross-reference to clause 15. Preserve these as distinct classification
and clause relationships. Verify the worker classification, applicable
award and dated salary schedule before choosing a ceiling.

Schedule 1.16 (printed page 96) identifies increment 5 as the top MPH-2
step. The annual amounts for the first full pay periods on or after
1 August 2025, 1 July 2026 and 1 July 2027 are AUD 148,041, 153,222 and
158,202 respectively. Record these dates as schedule triggers. An hourly
ceiling still requires the applicable payroll period start and salary
conversion basis, as well as the clause applicability decision above.

For a reviewed case, resolve the Schedule 1.16 trigger with
[`first_full_period`](../../docs/pay_period_effective.md) using the actual
contiguous payroll calendar. Use the resulting start to date the ceiling
only after confirming the agreement and award scope. Keep the annual
schedule value and reviewed hourly divisor as separate inputs. The
resolver and capped-overtime tests exercise these steps independently.

For medical scientists, the 2026 salary schedule lists the fifth MeS1
increment at AUD 89,764 from the first full pay period on or after
1 July 2026. Treat it as a candidate annual basis only if the Medical
Scientists Award clause 6.2.2 and the MS1-to-MeS1 mapping are confirmed
for the case. Clause 15 separately names MeS3 for the Salaried Employees
Interim Award provision it references. The two ceilings cannot be selected
from the pay schedule alone. The reviewed hourly conversion remains open.

The current capped API prices one local day at a time. The midnight
regression qualifies an explicit split with separately supplied daily
history and ceilings. For rounding qualification, retain the original
worked durations and obtain a payroll example showing whether the
quarter-hour rule applies to the daily total or separate bouts, how ties
are handled, and whether the minimum is evaluated before rounding.
The public historical text and scanned award evidence do not yet settle
that sequence for a current worker.

Clause 6.2.6 distinguishes ordinary overtime time off in lieu from the
public-holiday option. With agreement, the leave credit equals overtime
worked. For public-holiday overtime the clause allows that leave credit
with a separate cash payment at 1.5 times the applicable rate. A generic
cash-or-leave switch would omit that payment. Preserve the leave credit,
additional cash and already-counted base as separate quantities. Current
worker scope, payment basis and the application of the rounding/minimum
provisions to the public-holiday payment still need review.

For a separately verified public-holiday cash case, clause 6.2.2.4
provides a flat 2.5 multiplier. Represent that case as one tier starting
at zero. For an agreed time-off case, use the separate credit and cash
result. Classify the activity date before selecting either rule, and
reconcile the salary already counted in the base ledger. The historical
workbook percentage provides no evidence for that classification.

The synthetic flat holiday cash test prices four hours at a capped
AUD 40 hourly basis and a 2.5 multiplier. It returns AUD 400 with a
net adjustment of AUD 200 to the pre-counted base and no time credit.
All 11 capped-overtime tests passed.

For quarter-hour qualification, keep elapsed activity duration, payable
cash duration and time-off credit as separate quantities. For a reviewed
time-off cash election, pass the payable duration through
`DailyHistory.time_off_payable_hours`. The base ledger and leave credit
use elapsed work. Standard cash tiers still use elapsed duration. Editing the
activity endpoints to represent rounded cash hours would also change base
salary and other hourly components. A payroll receipt should identify
which duration advances the daily tier and how a rounded amount is
apportioned when it crosses a tier boundary.

Use [adjustment settlement](../../docs/pay_period_effective.md) once a
reviewed cash entitlement and the actual payroll credit are available.
Match both amounts to the same overtime component and earning interval.
Keep leave hours in the time-credit record and retain the original roster
interval. The settlement computes the cash difference and can record a
planned payment date. It takes the reviewed entitlement as input, so
it cannot supply the missing rounding or tier allocation decision.

The synthetic settlement test reconciles AUD 240 of time-off cash against
a synthetic payroll credit of AUD 210. It retains four hours of time
credit separately and confirms an AUD 30 cash balance. The AUD 40 costing
adjustment reflects a different baseline, the salary already counted.

The [November 2025 SAET reprint](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf)
retains clause 6.2.5. It specifies nearest-quarter-hour cash computation
subject to at least half an hour actually worked. For a qualifying cash
case, apply the actual-work minimum before rounding the payable duration.
The wording leaves midpoint ties and allocation of rounded time across
pay tiers unspecified. Separate review is still needed for public-holiday
time-off cash and current worker coverage.

Use `quarter_hour_cash_duration` with the reviewed worked duration for
the applicable calculation group. It returns a duration, including zero
when the actual-work minimum is unmet. Retain the original activity
interval. An exact midpoint raises an error and requires a reviewed tie
decision. Apply the result to cash only after confirming the payment
method and any tier allocation.

A synthetic integration test passes four hours and eight minutes through
the rounding helper, then prices 4.25 payable hours at AUD 60. Cash is
AUD 255. Leave credit and the base cost adjustment use the original
worked duration. This test assumes the rounding rule applies to the
time-off cash case. Current payroll applicability remains open.

## Reviewed cash hours by tier

For ordinary cash overtime, set `DailyHistory.tiered_cash_payable_hours`
to one `TierCashHours` entry per rule threshold in schedule order. Give
each entry its `starts_at_hours` and `payable_hours`, including explicit
zeros. Submit the original activity interval and complete preceding
history. Use this input on its own for cash payment.

The worked time and prior history determine how much salary has already
been counted in each tier. The supplied payable hours determine cash
at each tier's capped rate. The API returns the base ledger and exact
per-tier adjustments. Retain the reviewed hours and their allocation
evidence with the original request.

In a fictional 4-hour 8-minute case, the reviewed allocation uses 3 cash
hours at AUD 60 and 1.25 at AUD 80. Cash is AUD 280. A separate AUD 1 per
hour allowance uses the original worked time of 62/15 hours. The exact
total is AUD 4,262/15. The November 2025 reprint gives the tier rates and
quarter-hour provision. The fixture supplies the allocation of the rounded
remainder. A current payroll case needs evidence for that allocation,
applicable transitions and worker eligibility.
[SAET reprint, PDF p. 13](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=13)

## Daily scientist overtime — 19 December 2026

The [November 2025 award](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=13)
sets out the daily tiers and cash or time-off choices in clauses 6.2.1
to 6.2.6. Schedule 4 on PDF page 38 gives AUD 77,712 as the sixth and
highest MS1 annual minimum. The calculation below models that schedule
only. Confirm the governing instrument, any agreement changes, salary,
divisor, period start and calendar before using a case.

### Submit one complete day

```sh
microcosting-healthworkforce-v2 --release release.json \
  --sa-scientist-overtime day.json --output result.json
```

The same request supports [knowledge-date selection and replay](../../docs/condition_release_history.md#select-or-replay-an-edition-from-the-cli).
Keep the exact condition release and request alongside the output.
The CLI returns the canonical release hash and the submitted request hash.

- Use one full-time SA appointment at an MS1 increment (1 to 6),
  MS2 increment (1 to 4) or MS2 Scientific Excellence. Follow the
  candidate names, such as `MS1 increment 2`. Supply the unbundled
  salary under `sa-medical-scientists-nov-2025` and the accepted paid
  hours. The release supplies the reviewed salary. Check the amount
  against its step separately. If it has a payroll divisor, include
  `payroll_basis_review` with the release SHA-256 and review evidence.
- Set `scope` to `authorised_full_time_no_recall_or_rest_override`
  only after that eligibility review. Use a `window` covering midnight
  to midnight in Adelaide on or after 6 November 2025. Set `valued_on`
  to that local day and `quote_id` to the salary condition ID. Include
  the worker, source of the assumption or observation, knowledge date,
  complete history and disjoint authorised intervals. Omit unpaid breaks.
  Supply a complete, source-backed `calendar` for the same timezone.
- Split overnight work into separate day requests. Check break, rest,
  recall and part-time rules separately (PDF pages 13–14). Do not
  include those interactions or a second salary charge in this request.

### Reconcile the payment

For `settlement` equal to `daily_cash`, the example groups all eligible
bouts on that day. Actual work advances the three-hour clock across gaps.
The first three hours use 1.5, then 2. The Saturday noon to Sunday
midnight period uses 2. Full or partial public holidays take precedence
at 2.5. These grouping and precedence choices need review for each case.

Apply the 30-minute minimum to actual work before rounding the daily
total to the nearest quarter hour. Exact midpoint ties stop the
calculation. If a nonzero payment needs rounding across different rates,
supply `rounding_multiplier` for the one worked tier that absorbs the
difference. Record the decision in the window basis. No allocation is
allowed when the total needs no adjustment, only one rate applies or
the day fails the minimum.

For agreed leave, credit actual overtime. Use
`time_off_holiday_actual` for additional cash at 1.5 on actual holiday
hours, or `time_off_holiday_rounded` to apply the minimum and rounding
to the holiday hours alone. These are alternative assumptions. Other
hours earn leave only. The leave credit is separate from cash.

The output retains each rate's worked and payable hours. The signed
salary adjustment removes the salary already counted and adds the cash
once. MS2 cash uses the MS1 ceiling with the same divisor. All other
base components stay on actual hours. In the [worked example](#reviewed-cash-hours-by-tier),
two bouts of 120 and 128 minutes reproduce AUD 280 cash and an exact
total of 4,262/15 AUD. The original interval order does not affect cost.

## Workplace recall and recovery — 19 December 2026

Use the same [reviewed salary and calendar](#submit-one-complete-day)
for a full-time MS1 or MS2 scientist. The [rest clauses](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=13)
and [recall clauses](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=14)
have different clocks. This example prices authorised cash recalls
after leaving work, with no other overtime between ordinary shifts.
Confirm those facts, the appointment, break compliance, ordinary pay
components and payroll assumptions separately. Exclude customary returns,
continuous duty, remote work, leave settlements and part-time contracts.

```sh
microcosting-healthworkforce-v2 --release release.json \
  --sa-scientist-recall returns.json --output cost.json
```

Use two complete windows with distinct IDs for the same worker.

- `gap` starts at the previous ordinary finish and ends at the next
  ordinary start. Include one actual interval per separate return.
  Require room for at least eight hours off before allowing for recalls.
- `following` starts at that next start on the next Adelaide date.
  End it with the last paid interval on that date. Include all paid
  ordinary intervals, omitting unpaid breaks. Each window's `valued_on`
  and salary `quote_id` must match its own day. Supply the complete
  `calendar` for both dates and any required `payroll_basis_review`.
- Set `scope` to `authorised_full_time_workplace_recalls_only`.
  Choose `previous_commencement_half_open_v1` as `method` to compare
  each start with the preceding start, including excluded recalls.
  Use `first_commencement_half_open_v1` to compare with the first
  start of the current group instead. Document the choice. A start
  exactly three hours later opens a new minimum under either convention.
- The `minimum` choice `elapsed_from_start_daily_tail_at_last_rate`
  places a three-hour guarantee from each qualifying start. Require
  separate review if it reaches into the following shift. Exclude
  extra cash inside a repeat exclusion period. Pay eligible excess
  time once, rounding only the combined extensions per day to the nearest
  quarter hour at the last extension rate. Midpoint ties and an
  insufficient last rate bucket stop the calculation. Split guarantees
  at midnight and calendar changes. Only actual work advances daily tiers.

For recovery, count all actual minutes, even inside an exclusion.
Use `action` equal to `normal` if the total is under three hours or
any uninterrupted eight-hour gap exists. Otherwise use `released`
for paid protection through eight hours after the final return ends.
For `directed`, supply the supervisor's release instant `directed_until`
within paid duty and choose `directed_basis` of `ordinary_salary` or
`overtime_basis` for double time. This example restarts protection
at release. Record those interpretations and the selected basis.

For example, two 90-minute returns at 22:40 and 00:30 between a
17:00 finish and 08:00 start reach three actual hours. The minimum
ends at 01:40 and the remaining 20 minutes round to 15. With a
fictional capped rate of AUD 40 and weekday multiplier of 1.5, cash
is AUD 195. Release protects 08:00 to 10:00. The total includes
recall cash, other components on actual work and the following
paid roster once, preserving fixed components during protection.
It excludes the earlier shift. Do not add a daily overtime calculation
or a second roster charge for the same intervals.

## Part-time scientist days — 19 December 2026

Use the existing [daily command](#submit-one-complete-day) with
`--sa-scientist-overtime`. For part-time MS1 or MS2 work, supply the
**whole day** of actual paid work, including ordinary time. Exclude
unpaid gaps. Separate mixed duties, shift premiums, break compliance,
recalls and interrupted rest for review. The full-time request continues
to take eligible overtime intervals only.

Use a reviewed `part_time` release with the actual employment fraction.
Supply the full-time annual salary and corresponding full-time hours
for conversion. [Clause 4.2.4](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=6)
ties salary to actual time. The calculator uses those hours once.
Applying the employment fraction to the hourly rate again would reduce
the cost twice. Verify the rate, pay point and hours on the release.

For a fictional four-hour contract on a longer day, include these
fields alongside `window`, `calendar` and `settlement`.

```json
{
  "scope": "authorised_part_time_full_rate_no_recall_or_rest_override",
  "part_time": {
    "contract_minutes": 240,
    "overtime_from": "after_7h30_if_over_8h",
    "agreement_evidence": "Synthetic overtime agreement for the example day"
  }
}
```

Report contract minutes actually worked, from 0 to 450. Pay additional
work at the ordinary rate until total work reaches 7½ hours. [Clause 6.2.12](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=14)
sets a strict trigger above eight hours. The example retains ordinary
pay through eight hours if the trigger is never crossed.

For longer days, supply nonblank `agreement_evidence` and document the
chosen interpretation in the window basis. Both conventions require
review. The clause leaves the start of payable time open to interpretation.

- `after_7h30_if_over_8h` counts overtime from 7½ hours once total work
  passes eight hours.
- `after_8h` counts only the excess over eight hours. If that produces
  less than 30 minutes for `daily_cash`, specify `short_cash` as
  `retain_salary` to keep the base salary for that time or `no_cash`
  to remove it. Both produce zero overtime cash. Omit this field in
  every other case.

Only overtime advances the [daily tiers](#reconcile-the-payment)
and earns time off. The output separates contract hours, extensions
through 7½, ordinary time above that point and actual overtime before
rounding. Base components cover all actual hours. The salary adjustment
replaces only the overtime portion, subject to the short cash decision.

For example, work from 08:00 to noon and 12:30 to 17:00 totals 8½ hours.
With fictional hourly rates of AUD 50 ordinary, AUD 40 capped and AUD 1
extra per worked hour, the first convention gives AUD 375 ordinary salary,
AUD 60 overtime and AUD 8.50 extra. The second gives AUD 400, AUD 30
and AUD 8.50. The totals are AUD 443.50 and AUD 438.50 respectively.

## Combined scientist duty — 19 December 2026

Price one complete ordinary roster with any preceding or following
authorised overtime, or check a duty composed entirely of overtime.

```sh
microcosting-healthworkforce-v2 --release release.json \
  --sa-scientist-duty duty.json --output cost.json
```

Supply `days` in Adelaide date order. Each entry uses the
[daily request](#submit-one-complete-day) for one calendar day.
An overnight duty needs two consecutive windows with different IDs,
the same worker and one calendar covering both dates. Salary conditions
and overtime tiers follow their own dates. Every date must contain work.

- For full-time work, put only overtime in each daily window and all
  paid ordinary intervals in `ordinary`. Each ordinary interval has
  a unique `interval_id`, `starts_at` and `ends_at` with offsets.
  Confirm an empty overtime window with `no_exposure_confirmed`.
  A full ordinary shift comprises 7½ actual hours.
- For a [part-time day](#part-time-scientist-days--19-december-2026),
  include all actual work in the daily window and supply an empty
  `ordinary` array. The calculation reuses the ordinary portion and
  charges the base once.
- Set `roster` to `standard`, `approved_shift` or `overtime_only`.
  Use `standard` for weekday ordinary work from 08:00 to 19:00 with
  a 30 to 60 minute meal gap. Record approval, completeness, any
  shift classification and payment choices in `review`. Check ordinary
  hours averaging, appointment scope, paid breaks, recalls, rest
  overrides and eligibility for any optional meals separately.
- Set `gaps` to `all_gaps_unpaid` only when verified. For this
  comparison, a single unpaid gap of at least 30 minutes starts a
  new block. Shorter gaps do not add worked minutes or reset the
  clock. Count the whole block if any work touches a weekend or
  public holiday, including a partial holiday. A block over five
  worked hours then stops for review. This conservative check spans
  midnight and switches between ordinary and overtime work.

### Ordinary premiums and leave

Use the complete approved shift's local start and end to identify
afternoons and nights under [clause 6.3](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=14).
Ordinary times within the weekday span alone earn no shift loading.
A qualifying afternoon can finish at midnight. Night duty finishes
after midnight by 08:00. The regular loading is 15%. For a reviewed
permanent night basis, set `permanent_night` to `night_only`,
`over_four_weeks` or `under_one_third_off` for 30%. Under
`employee_request` the example keeps 15%. Omit this field on other
shifts. Check the qualifying history before making that selection.

Weekend ordinary time adds 50%. Holiday time takes precedence and
adds 150%, or 50% with equal leave when `holiday_leave_agreement`
records the request and agreement. Select `premium_method` explicitly.
Use `calendar_first` to apply a weekend or holiday loading alone on
the affected portion. Use `calendar_plus_shift` to add the shift
loading as well. These are comparison assumptions. Both use uncapped
ordinary salary. Only the separate overtime calculation uses the
MS1 ceiling for MS2. The output retains both daily ledgers and the
ordinary portions. Use the combined total once.

For example, on Saturday work 08:00 to 12:00 and 12:30 to 16:00,
then work overtime to 17:30. The second block reaches exactly five
hours. With a fictional AUD 50 ordinary rate, AUD 40 overtime basis
and AUD 1 extra per worked hour, the total is AUD 691.50. It includes
AUD 375 salary, AUD 187.50 weekend premium, AUD 120 overtime and
AUD 9 extra. One more minute without a qualifying break stops pricing.

## Scientist meals and rostered holidays — 19 December 2026

Use the same reviewed MS1 or MS2 appointment, salary release and
Adelaide calendar as the [combined duty](#combined-scientist-duty--19-december-2026).
The following examples use the November 2025 edition from 6 November
onward. All inputs are fictional.

### Directed meals on a worked duty

Add an optional `meals` array to `--sa-scientist-duty`. Omitting it
leaves the prior calculation unchanged. For each meal under
[clause 5.3.1](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=8),
give a unique `interval_id`, offset-aware `starts_at` and `ends_at`,
`necessary_away_evidence` and a reviewed `kind`. Use `evening` for
AUD 19 or `other` for AUD 13.30. Set `employer_charge_cents` to
null if the employer supplied nothing, zero for a free meal or the
actual charge in cents. The smaller of the charge and rate applies.
The total already includes the payment alongside overtime.

Select the `trigger` from the reviewed facts.

- For `directed_early` or `directed_late`, supply the normal ordinary
  times for that roster. Actual duty must extend at least two hours
  on the chosen side. Place the meal within that extension.
- For `directed_exceptional`, place the whole meal in an unpaid
  gap with weekend or holiday work on both sides. For any weekend
  or holiday meal, confirm `normal_special_duty` is false. Omit it
  on other dates. Review split-date meals and changes in eligibility
  during a partial holiday separately.

For example, start two hours early and finish two hours late.
A necessary morning meal with no supply and an evening meal supplied
for AUD 8.45 add AUD 21.75. An earlier start by 119 minutes cannot
qualify the morning meal through rounding.

### Weekday public holiday on a rostered day off

Use `microcosting-healthworkforce-v2 --release release.json
--sa-scientist-day-off off.json --output result.json` for
[clause 6.4](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=15).
Supply one complete local `window` with no intervals and
`no_exposure_confirmed` true, a `calendar` with the full holiday,
`employment` of `full_time` or `part_time`, and `usual_minutes` for
that weekday. Use `scope` of `seven_day_active_duty_rostered_off`
only after checking required active duty across all seven days
including weekends. Document the roster and assumptions in `review`.

Choose exactly one benefit. Set `pay_basis` to `salary_only` or
`ordinary_components` to compare uncapped straight-time assumptions.
At AUD 50 an hour, 450 usual minutes give AUD 375 in extra salary.
Including an assumed AUD 1 per hour adds AUD 7.50. Alternatively,
supply `alternative` with the `agreement`, `previous_workday`,
`next_workday` and agreed date `on`. Choose either adjacent working
day or provide `delay_review` for a later practicable date. That
election records one replacement day with zero cash. Neither choice
creates worked time. Check actual leave use separately.
