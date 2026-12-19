# Complete-window annualised-pay comparison

`microcosting_healthworkforce.annualised_pay.compare_annualised_pay(rule, request, earnings)` compares
explicitly supplied annualised wages with the complete alternative agreement
wages for one selected window. It sums each side first, then computes one exact
shortfall using `max(0, agreement_total - annualised_total)`. Signed period differences
remain visible. A gain and a loss of AUD 200 cancel over the window.
Applying a floor to each fortnight would invent an AUD 200 top-up.

The caller supplies a reviewed `AnnualisedPayRule` with exact source/hash/citation,
jurisdiction/employer/classification, operative dates, knowledge date, currency,
comparison-period count and complete component names for each side. The fixed
`fortnight` option checks each supplied interval as two local calendar
weeks in the selected timezone. Daylight-saving transitions
can change elapsed UTC hours. No fixed 336-hour comparison duration is inferred.

An `AnnualisedPayRequest` identifies one opaque case and an explicitly complete
`PeriodCalendar`, eligibility basis and complete-wage assertion. The count
must match the intervals included in the comparison. Each `WagePeriodEvidence` covers exactly
one included interval with a unique period ID. It retains all declared components,
explicit known zeros, currency, economic dates, paid/counterfactual/scenario
labels, evidence IDs/hashes and knowledge dates. Missing/extra components, null
or negative amounts, duplicate/missing intervals and uncovered source scope fail.
Reviewed source assertions do not independently establish a real employee's
eligibility or the correctness of the upstream counterfactual wages.

The wage amounts can be exact Decimal or Fraction values. The returned
`AnnualisedPayComparison` retains every input row, exact per-period and whole-
window totals, one shortfall, the annualised total plus that shortfall, rule hash,
source and case lineage. The result is a scenario when any supplied wage or
settlement-convention input is an analyst assumption. Observed-pay labels require
completed economic periods and known evidence. Keep the payroll audit separate.
Supply the applicable wage, penalty, allowance and leave amounts explicitly
and retain the source editions used for those calculations.

## Annual and shortened reviews

Set the rule's `period_unit` to `pay_period` or `roster_cycle`. Give
`AnnualisedPayRequest` the original calendar, `year=window` and
`settlement=None`. Count the intervals after clipping. Supply the actual
earnings and the reviewed alternative for each included interval, even
if the first or last interval covers only part of a cycle. The calculation
does no automatic proration. The result retains the original calendar
and the exact dates of each amount.

A year starting on 1 January 2026 extends one day beyond 26 fortnights.
A 2028 calendar year extends two days beyond them. Start each review from
the original anniversary. A 29 February commencement requires an explicit
`leap_day` choice of `february_28` or `march_1` for a non-leap year.
Record the convention and reviewed dates in `basis`.

This fictional agreement ends before 15 March, ahead of the employment
end. The review includes 73 days and the last interval includes three.

```python
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from microcosting_healthworkforce.annualised_pay import AnnualisedYear
from microcosting_healthworkforce.pay_period_effective import PeriodCalendar

zone = "Australia/Sydney"
start = datetime(2026, 1, 1, tzinfo=ZoneInfo(zone))
periods = PeriodCalendar(
    calendar_id="example",
    complete=True,
    boundaries=tuple(start + timedelta(weeks=2 * i) for i in range(7)),
)
window = AnnualisedYear(
    commenced_on=start.date(),
    year_number=1,
    employment_ends_before=date(2026, 3, 20),
    arrangement_ends_before=date(2026, 3, 15),
    basis="Fictional reviewed dates, with exclusive ends",
)
included = window.clip(periods, zone)
```

## Separate cycle limits

Use `HealthAnnualisedLimits.check(records, sources, as_known_on=...)`
from `microcosting_healthworkforce.health_wages` with the
[held MA000027 edition](../conductor/reviews/workforce-national-award-sources.json).
Check the agreement, classification and full-time appointment first.
For the continuing Level 2 route, supply the historical classification
date and agreement commencement. Review the
[transition evidence](../conductor/tracks/workforce-source-coverage_20261106/plan.md#annualised-wage-evidence--19-december-2026)
separately from any minimum-rate selection.

Supply one `HealthCycleHours` per complete, acknowledged pay period or
roster cycle, in order. Use ordinary hours attracting penalties for
`penalty_hours` and keep overtime separate. With limits of four and two
hours, 4.5 ordinary penalty hours and one overtime hour leave 0.5 and
zero hours respectively for separate pricing. Spare hours expire at the
end of each cycle. A review anniversary inside a cycle does not reset
its limits.

Use the dated rates for each excess portion and reconcile any separate
payments before supplying the comparison amounts. The hour check does
not select rates, determine coverage or add money to the comparison.
The [installed replay](../conductor/tracks/workforce-conditions-costing-v2_20261106/plan.md#annualised-wage-replay--19-december-2026)
uses fictional rates. Check any payment deadline independently.

## Fixed fortnight review and payment timing

Set `review_requested` explicitly. Pending or unrequested review leaves payment
timing null while retaining the comparison amount. A completed review supplies
`ReviewSettlement` with an aware completion instant, a complete payment calendar,
and an explicit reviewed or assumed boundary convention with its basis.
The supported convention selects the first **complete period starting strictly
after** review completion. At an exact boundary this excludes the period starting
at that instant. Record the basis for this choice. A different convention
needs a separately qualified method.

The review must follow the complete comparison window and be known at the selected
knowledge date. The payment calendar must include a boundary at/before completion
and cover the whole next period. Only a positive shortfall returns a settlement
period. The payment day and proof of payment require separate evidence.
The calculation leaves payroll records unchanged.

## Source qualification

One source may require six fortnightly periods, a specific employer/grade,
annualised-pay arrangement, an employee request and a review before settlement.
The release author must qualify those facts and select that rule. No count,
employer, classification, salary rate, written arrangement or entitlement is
selected automatically. This API supports source-specific qualification. The
synthetic tests do not accept a national rule or resolve conflicting source text.
