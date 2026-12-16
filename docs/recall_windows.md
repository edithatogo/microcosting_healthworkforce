# Anchored recall window planning

`plan_recall_windows` requires an explicit `anchored_first_recall_v1` selection,
a positive minimum duration and timestamped evidence for one opaque allocation.
Supply a single duration for the whole set or a mapping from each event ID
to its reviewed duration. The triggering event supplies each window's minimum.
A recall starting strictly before the first event's minimum ends joins that
window. An event at the boundary starts another window. A later contact does
not reset the anchor. Work extending beyond the minimum extends the planned
payable interval. Worked and payable microseconds are retained separately,
along with the original events, using UTC elapsed time.

For example, work at minutes 0–5 and 25–35 under a 30-minute window records
15 worked minutes and a 35-minute planned interval. Empty evidence yields no
windows; duplicate IDs, overlapping work, naive/nonpositive intervals and
multiple allocations fail. This method requires qualification against the
selected source's grouping interpretation and complete event evidence. It does
not establish employee eligibility, entitlement, loaded rates, multipliers,
rounding, payroll payment or integration with cumulative overtime.

## Effective-dated pricing

`cost_recall_windows` accepts an explicit `CostRelease`, resource identity,
events, minimum and grouping method. It prices each planned interval from its
start through its paid end using `cost_dynamic`. The returned `RecallCost`
retains both the original worked events and the component/rate/source ledger,
with pricing method `anchored_window_flat_rate_v1`. Rates must already include
any qualified loading or component composition; this adapter derives neither
a recall multiplier nor legal eligibility.

For example, a 30-minute guarantee starting at 11:50, priced at 50/hour before
noon and 70/hour afterwards, costs exactly 95/3 currency units. Actual calls
lasting five minutes at 11:50 and five minutes at 12:05 remain ten minutes of
work. All 30 guaranteed minutes require rate coverage, even when the actual
calls fit within a shorter covered interval. Rate changes split the pricing
ledger. Empty event evidence creates no windows or charges.

The adapter supplies planned flat-rate guarantee costing. Combining guarantees
with work-based cumulative overtime, source-specific eligibility, payroll
rounding or separately payable overlapping duties requires explicit rule
qualification; guarantee time must not silently become overtime work history.

## Previous-start recall payments

`plan_rolling_recall_payments` offers a separate, explicitly selected
`previous_start_half_open_v1` convention. Every supplied event is assumed to
be a qualifying recall. The caller must set `complete_history=True` after
establishing that the supplied events include every earlier qualifying start
that could affect the first one. This interface does not resume partial batches.

Under this convention, a new minimum applies when a start is at least the
minimum duration after the preceding event's start. The plan retains every
original event and the prior event used for each decision. It represents the union
of selected minimum intervals and actual work outside them, as disjoint
intervals. Gaps outside a minimum are not paid. Exact equality starts a new
minimum for this selected half-open convention; the source-specific boundary
interpretation still requires review.

Pass the resulting plan to `cost_rolling_recall_payments(release, resource_id,
plan)`. The cost function re-derives the plan from its events before using the
existing effective-dated pricing ledger. Ledger activity IDs use the index of
the corresponding `paid_intervals` entry; one interval can produce multiple
rows when rates change. Rates and their composition remain caller-supplied.
This method does not infer travel, on-call payments, overtime, rounding or
actual payroll eligibility.

The [WA medical agreement](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf#page=44)
clause 33(2)(d) refers to a previous qualifying workplace recall. The
[three-call synthetic replay](../scripts/replay_wa_repeat_recall.py) selects
the previous-start convention for calls at 18:00, 20:00 and 22:00, with
5, 10 and 10 minutes of work. It assumes the first three-hour minimum is
allocated continuously from 18:00. The plan prices that minimum and the
10 minutes of actual work at 22:00, not the intervening hour. At the selected
AUD 247.50 hourly quote, the total is exactly AUD 3135/4.

From the source checkout, call `replay_rolling(SCENARIO, agreement_path)` in
`scripts.replay_wa_repeat_recall`, supplying the held agreement PDF path.
The installed Dapane consumer independently prices the selected 19/6 hours
at the same quote and returns the same exact total. Dapane does not decide
the recall intervals or enforce this grouping convention.

The source is checked by hash in the replay. The appointment, complete
history, qualifying recalls, contiguous minimum allocation and rate are
synthetic assumptions. The [combined on-call example](exclusive_quotes.md#price-a-rolling-recall-plan-with-an-on-call-roster)
applies the same paid intervals to an eligible fictional roster.
A source-specific interpretation for longer chains and the exact further-minimum
boundary still requires evidence. The [workplace travel example](#wa-workplace-travel-and-normal-duty)
supplies the journey and normal-duty clocks for a separate selected case.

## Previous-call commencement

Supply `RecallCall` records and select `previous_call_start_half_open_v1`
when the reviewed rule measures from the previous call's commencement.
Keep each `call_started_at` distinct, timezone-aware and no later than
that call's work start. Calls determine the order for minimum eligibility.
The returned decisions and paid intervals follow work order. Each selected
minimum starts at the corresponding work start. If those minimum placements
overlap, supply a reviewed allocation through the applicable pricing method.
Both methods use `cost_rolling_recall_payments` to re-derive the decisions
and price the retained intervals.

For a fictional MA000098 clause 20.6(b) case, calls start at minutes 0,
75 and 165. Work runs from 10 to 20, 110 to 130 and 170 to 180. A new
90-minute minimum is selected for the first and third calls. The second
adds 20 minutes of work. The plan retains 40 worked and 200 payable
minutes. With a reviewed fictional ordinary rate of AUD 50 per hour
and the clause's doubled rate, the total is exactly AUD 1000/3.
[Ambulance Award, clause 20.6](https://awards.fairwork.gov.au/MA000098.html)

This example assumes complete call and work records, a qualifying on-call
roster and a contiguous minimum from work commencement. Verify those
inputs, rate basis, allowance interaction and placement for the actual
appointment.

## WA workplace repeat-recall example

The [WA medical practitioners agreement](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf#page=44)
clause 33(2)(d) describes a three-hour minimum for the selected workplace
recall and no further minimum when a practitioner recommences work within
three hours of starting a previous qualifying recall. Clause 33(2)(e) treats
the separately described senior-practitioner case differently: its payment is
for actual time without that minimum.

The fictional example assumes an eligible Consultant Year 1 at a metropolitan
hospital, with no earlier relevant recall. On Monday 30 November 2026, the
first call is worked from 18:00 to 18:15 and the second from 19:00 to 19:10
Perth time. The selected first-commencement method places both calls in one
three-hour window. It retains 25 minutes of actual work and prices the
three-hour guarantee at the existing example's selected weekday recall quote
of AUD 247.50 per hour, for an exact total of AUD 742.50.

With the hash-matching agreement held privately, run from the checkout:

```sh
.venv/bin/python -m scripts.replay_wa_repeat_recall \
  --agreement /private/path/to/medical-agreement.pdf \
  --output /private/path/to/new-receipt.json
```

The example reuses the existing synthetic quote and source record; it does not
derive eligibility or validate the quoted amount from the PDF. It assumes the
minimum is a contiguous paid window at that rate and that both calls and the
window are within the selected weekday period. The result does not establish
an individual entitlement or resolve chains of three or more recalls, boundary
cases, travel, normal-duty interaction, on-call payment during a guarantee,
other allowances or payroll rounding. The source and appointment must be
reviewed for any real case.

## WA senior-practitioner actual-time extension

The agreement describes a separate case where a senior practitioner is
authorised to continue emergent or unanticipated work beyond the rostered
shift and professional commitment. Clause 33(2)(e) pays actual time for this
case. The ordinary workplace recall described above has its own minimum.
[WA medical practitioners agreement, printed pages 40 to 42](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf#page=42)

The fictional Consultant Year 1 finishes a rostered shift at 05:48 and
continues until 06:12 on 30 November 2026, Perth time. The scenario assumes
the agreement's authorisation and eligibility criteria are met. The two
12-minute periods use AUD 330 per hour before 06:00 and AUD 247.50 from
06:00. The timed costing ledger retains both intervals and their source
citations. The exact total is AUD 115.50 for 24 minutes.

```sh
.venv/bin/python -m scripts.replay_wa_repeat_recall \
  --senior-extension \
  --agreement /private/path/to/medical-agreement.pdf \
  --output /private/path/to/new-receipt.json
```

The example checks the held PDF's fingerprint and supplies the reviewed
time intervals and rates explicitly. The costing engine applies each rate
to elapsed time. A real payroll calculation needs evidence of appointment,
authorisation, the actual interval and any other applicable components.

## WA workplace travel and normal duty

`plan_wa_workplace_recall_payments` accepts complete qualifying workplace
recall history for one worker. Each record supplies the employer's call
time, original work start and end, on-call status, outbound journey start
and next normal-duty start. Supply `None` for an explicitly absent journey
or normal-duty boundary. Use timezone-aware timestamps throughout.

The WA payment clock begins at work for an on-call practitioner. A
qualifying off-call journey can start payment at departure. A call less
than two hours before normal duty excludes that journey. Select a reviewed
`include` or `exclude` treatment if the case is exactly at two hours.
Eligible elapsed recall stops when work finishes or normal duty starts,
whichever comes first. [WA medical agreement, clause 33(2)(f) and (g)](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf#page=44)

The selected `wa_previous_start_contiguous_v1` convention checks new
minimums against original work starts. It places each chosen three-hour
minimum from the eligible payment start. The plan retains original work,
eligible elapsed recall and the final paid intervals. Qualifying work
inside a paid minimum is counted once. Overlapping minimum placements
require a reviewed allocation. The caller qualifies contiguous placement,
the previous work start, entitlement and applicable rates for the case.
The pricing function rederives the plan before using the dated ledger.
Supply rate periods that reflect any applicable threshold or premium.

### Worked WA recall travel example

The fictional first call is directed at 16:50, departs at 17:00 and works
17:40 to 17:50. The selected 17:00 to 20:00 minimum includes its journey.
For the second call, the direction is at 20:05 and work starts at 20:15.
Normal duty starts at 20:45, so the 20:08 journey is excluded and the second
recall pays 30 minutes. The second work start is two hours 35 minutes after
the first. The source-bound replay prices 210 minutes at the selected
weekday rate of AUD 247.50 per hour, for an exact total of AUD 866.25.
The plan retains all 55 supplied work minutes, including the 15 minutes
after normal duty starts.

```sh
.venv/bin/python -m scripts.replay_wa_repeat_recall \
  --workplace-travel \
  --agreement /private/path/to/medical-agreement.pdf \
  --output /private/path/to/new-receipt.json
```

## SA Consultant recall additions

For the signed 2022 agreement, clauses 37 and 38 provide separate standard
and immediate recall paths. A reviewed example supplies the applicable hourly
rate, designation and election where required, original work and travel times,
and eligible payment bands. Use `price_units` to keep the percentage of the
supplied base and the Schedule 4 hourly amount as separate rows. [Signed agreement, clauses 37 and 38](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=25) · [Schedule 4](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=51)

In the fictional weekday cases below, the declared base is AUD 120 an hour
and the Steps 1–4 Schedule 4 column applies. The example quantities are
exact quarter-hours. The totals are the agreement's additions over the
declared base.

| Case | Declared payable bands | Exact addition (AUD) |
| --- | --- | ---: |
| Standard recall, 05:00–08:15 | Three hours at 50% of the base plus AUD 19.24/hour from Schedule 4.1, then 15 minutes at 100% plus AUD 25.65/hour from Schedule 4.2 | `109653/400` |
| Immediate recall, 05:15–08:30 | Two hours 45 minutes at 50% plus AUD 115.43/hour from Schedule 4.4a, 15 minutes at 50% plus AUD 38.48/hour from Schedule 4.4, then 15 minutes at 100% plus AUD 51.30/hour from Schedule 4.5 | `219951/400` |

A separate standard case starts its first trip at 06:00 and has 75
minutes of work and travel. A repeat begins at 08:15 and finishes at
09:00, wholly within the first three hours. `partition_repeat_recalls`
retains the actual intervals and gives the repeat zero eligible payment
minutes under the selected three-hour convention. The first recall's
reviewed three-hour minimum costs `5943/25` AUD in additions.
[Agreement clauses 37.5–37.8](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=25)

A total payroll amount requires a reviewed hourly basis and the applicable
agreement and Award interaction. General use also requires evidence for
part-quarter rounding, repeats that extend beyond the cutoff, public holidays,
and the separate Medicare election. [Immediate recall election and interaction](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=27)

### SA Consultant procedural Medicare election

`price_sa_medicare_recall` and CLI mode `sa_medicare_recall` calculate the
procedural item terms in clause 38.4.1 for one reviewed immediate recall.
The caller supplies the verified designation, recall authorisation, effective
Medicare election, item selection and ordering, and a dated source-qualified
payment quote for each item. The calculator accepts one to three items because
the clause specifies those positions; it does not infer treatment of later items.

The first item's quoted payment receives a factor of `13/10`; the second and
third receive `39/40` each. The result retains the original item quantities of
one, the base quote ledger, the factors and the exact adjusted item amounts.
An observed item cannot be evidenced before its date, and evidence must be
known by the release cutoff. The API does not request patient identity or
clinical records. It retains supplied inputs in its output, so keep sensitive
data private. It is not a substitute for the agreement's prescribed timesheet.

The [fictional release](../examples/unit_quotes/sa_medicare_release.json),
[request](../examples/unit_quotes/sa_medicare_request.json) and
[payment fixture](../examples/unit_quotes/sa_medicare_fictional_rates.txt)
use item payments of AUD 100, 80 and 60. Their adjusted amounts are 130, 78
and 58.50, for exact AUD `533/2`. These are not Medicare rates.

```sh
.venv/bin/microcosting-healthworkforce-units \
  --release examples/unit_quotes/sa_medicare_release.json \
  --request examples/unit_quotes/sa_medicare_request.json \
  --output /private/path/to/sa-medicare-recall-result.json
```

This is the item-terms calculation, not total recall pay. The applicable
three-hour minimum, consultation-only pathway, further items, rounding,
Medicare eligibility and other agreement or Award interactions require separate
review. Clause 38.5 addresses overlapping recall payments.
[Signed agreement, clauses 38.4–38.5](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=27)

### SA Consultant consultation-only Medicare election

Clause 38.4.2 specifies an additional 50% of the applicable hourly rate plus
Schedule 4.4 for consultation-only recall. The existing unit-quote snapshot
can price a reviewed allocation without another calculation mode. In the
[fictional release](../examples/unit_quotes/sa_consultation_release.json) and
[request](../examples/unit_quotes/sa_consultation_request.json), a 45-minute
consultation uses a [fictional AUD 120 hourly basis](../examples/unit_quotes/sa_consultation_fictional_basis.txt)
and the agreement's AUD 38.48 Schedule 4.4 amount for Consultant steps 1–4.
The example assumes a non-public-holiday Monday, 09:00–09:45, in the first
three hours. These facts and the selected pay-period column are caller reviews,
not determinations made by the snapshot command.

The `3/8` base-quote quantity represents half of the actual `3/4` hour;
the Schedule 4.4 quantity is `3/4` hour. Their additions are AUD 45 and 28.86,
for exact AUD `3693/50` (73.86). The first quantity is a pricing factor, not
an assertion that the consultation lasted 22.5 minutes.

```sh
.venv/bin/microcosting-healthworkforce-units \
  --release examples/unit_quotes/sa_consultation_release.json \
  --request examples/unit_quotes/sa_consultation_request.json \
  --output /private/path/to/sa-consultation-result.json
```

The caller must verify the designation, authorised recall, election,
appointment, applicable hourly basis, rate and date. Schedule 4.4's table
caption describes ordinary-day 8am–midnight first-three-hour recall, while
clause 38.4.2 refers to that schedule for each hour. Application outside the
example's reviewed assumptions, the three-hour minimum, rounding and total
recall pay remain open. No real employee eligibility or payment is inferred.
[Clause 38.4.2](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=27)
· [Schedule 4.4](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=51)

### SA Consultant private-vehicle recall travel

`price_sa_recall_vehicle` and CLI mode `sa_recall_vehicle` price reviewed
private-vehicle recall journeys with the existing dated unit-quote ledger.
Supply a source record for the held 2022 SA medical agreement, the reviewed
Consultant and employer scope, and independently accepted kilometre quotes
from the applicable HR Manual edition. A claim records its date, selected
quote, reviewed recall eligibility, actual private-vehicle use, evidence date
and whether the quantity is observed or an analyst assumption. The caller
reviews the shortest practical route and any election; the calculator does not
establish employment or travel eligibility.

For each case, `deemed` is either `null`, meaning the review found no relevant
deemed election, or a reviewed round-trip distance and five explicit facts:
employer notification, mutual agreement, the worker's election, vehicle-use
declaration and whether the worker had left the health unit when recalled.
When all five are true, the mutually deemed distance is selected. Otherwise
the actual shortest practical distance is required. Unknown is not zero: use
`null` for the actual distance only when the deemed conditions are satisfied.
The result retains the source record, every input decision, the selected basis
and the exact unrounded ledger. An observed journey cannot be known before its
date; evidence must also be known by the release cutoff.

The [fictional release](../examples/unit_quotes/sa_recall_vehicle_release.json)
and [request](../examples/unit_quotes/sa_recall_vehicle_request.json) use a
fictional employer and a [fictional rate file](../examples/unit_quotes/sa_recall_vehicle_fictional_rate.txt).
The two dated claims price 12 actual kilometres at AUD 0.90 and 8.5 deemed
kilometres at AUD 1.10, for exactly AUD `403/20`. These are not HR Manual rates.

```sh
.venv/bin/microcosting-healthworkforce-units \
  --release examples/unit_quotes/sa_recall_vehicle_release.json \
  --request examples/unit_quotes/sa_recall_vehicle_request.json \
  --output /private/path/to/sa-recall-vehicle-result.json
```

Clause 39 also addresses taxis, government vehicles and necessary parking.
Those costs, travel time, recall additions and full payroll are separate from
this private-vehicle mileage ledger. The caller must reconcile separate claims
and retain evidence of the applicable rate and actual appointment.
[Signed agreement, clause 39.1](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=27)

### SA Consultant recall parking

The existing uncapped reimbursement path can price a necessary parking expense
after the caller reviews the covered Consultant, recall, expense and source
applicability. It retains parking separately from the assignment's labour
ledger. The generic path records the supplied evidence; it does not itself
decide whether the agreement or the expense applies.
[Clause 39.1.4](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=27)

For a fictional reviewed subject, `parking.json` can contain:

```json
{
  "reviewed_subject_id": "fictional-consultant",
  "period": {
    "currency": "AUD",
    "starts_on": "2022-06-01",
    "ends_on": "2022-07-01",
    "cap": null,
    "prior_use": "0",
    "applicability_evidence": "Fictional consultant, recall, necessity and agreement applicability explicitly reviewed",
    "claims": [
      {
        "claim_id": "fictional-necessary-parking",
        "charged_on": "2022-06-02",
        "eligible_amount": "17.25",
        "approval_evidence": "Fictional reviewed necessary parking receipt following recall"
      }
    ]
  }
}
```

With a reviewed [activity request and timeline](assignment_costing.md#explicit-json-requests-and-cli)
for that same subject, run:

```sh
microcosting-healthworkforce-v2 --timeline timeline.json \
  --assignment-request activity.json --reimbursements parking.json \
  --output result.json
```

In the qualified fictional example, AUD 110 of assignment activity and
AUD 17.25 of approved parking total exactly AUD 127.25. An empty claims list
adds nothing. Taxi expenses, government-vehicle costs and the full recall
payroll remain separate calculations.

## ACT nursing workplace and remote recall

The ACT nursing agreement provides a three-hour minimum for an eligible
recall at a designated workplace and a one-hour minimum for eligible remote
work. For both ordinary on-call and close-call, the call that earns the minimum
sets the window. Supply the reviewed duration for each event ID to the existing
anchored planner. Remove paid overtime intervals from the applicable standby
roster using the existing interval subtraction.
[Clauses 30 and 32](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0007/2548897/ACTPS-Nursing-and-Midwifery-EA-2023-2026.pdf#page=33)

The fictional Sunday roster runs from 06:00 to 13:00 Canberra time. Each of
the four calls lasts 15 minutes.

| Local start | Type | Pay window |
| --- | --- | --- |
| 07:00 | Workplace | Opens the 07:00–10:00 minimum |
| 08:30 | Remote | Within the workplace minimum |
| 10:15 | Remote | Opens the 10:15–11:15 minimum |
| 11:00 | Workplace | Within the remote minimum |

The planner retains one hour of actual work, four hours of paid recall and
three hours of remaining standby. At the Schedule 1 annual salary of
AUD 82,993, clauses 12.3.1 and 79.5 give an exact overtime base of
AUD `248979/5947` per hour. For this example, assume the same hourly base for
standby, no higher duties or other allowances, and a covered full-time
appointment with the 4 December 2025 pay-period start. The four paid Sunday
recall hours use double time. The remaining standby uses 15% for ordinary
on-call or 30% for close-call in two separate scenarios. The installed
condition APIs reproduce exact static and dynamic totals of AUD
`42077451/118940` and AUD `22159131/59470` respectively.
[Schedule 1, PDF page 183](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0007/2548897/ACTPS-Nursing-and-Midwifery-EA-2023-2026.pdf#page=183)
· [Clauses 78 and 79](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0007/2548897/ACTPS-Nursing-and-Midwifery-EA-2023-2026.pdf#page=61)

The case uses four paid overtime hours, already a multiple of the quarter-hour
in clause 79.2. It assumes complete call and roster history and stays within
one Sunday. Other cases may need the daily overtime tiers, pay-period
aggregation and rounding, actual allowance bases, or separate emergency-duty
conditions.

## WA PACTS 2024 on-call recalls

For a reviewed on-call case under
[clauses 19.9–19.11, PDF pages 42–45](https://fsfhg.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Salaried-officers/WA-HEALTH-SYSTEM---HSUWA---PACTS-INDUSTRIAL-AGREEMENT-2024.pdf#page=42),
supply `PactsRecall` events with explicit work intervals and one of three
relationships. The caller must establish which matter required attendance.

| Kind | Effect on payment |
| --- | --- |
| `remote` | Open a one-hour minimum outside an active guarantee. Within one, count only actual work that extends past it. |
| `complete_remote` | Attend for the opening remote matter within its hour. Replace that hour with three hours from the original start. |
| `new_workplace` | Start a fresh three hours at attendance, ending any prior guarantee at that instant. |

Pass the same complete event set to both functions. The effective minimum
for a superseded call can be shorter than its original guarantee. Recalculate
it when a call changes.

```python
from microcosting_healthworkforce.recall_costing import cost_recall_windows
from microcosting_healthworkforce.recall_windows import pacts_on_call_minima

minima = pacts_on_call_minima(events, complete_history=True)
result = cost_recall_windows(
    release, "staff", events, minima, "anchored_first_recall_v1"
)
```

In the [fictional example](../tests/test_recall_costing.py), remote work
starts at 11:00 and 11:20. Attendance at 11:30 to complete the opening
matter pays through 14:00. A new matter instead pays the first 30 minutes
and a fresh minimum through 14:30. At supplied hourly prices of 50 before
noon and 70 thereafter, the totals are 190 and 225. Both cases contain
30 minutes of work.

Use only for eligible, non-overlapping on-call work clear of normal duty,
with no hospital accommodation exception. Starts exactly at a boundary
fall outside the prior guarantee. Defer ambiguous links, travel, normal-duty
cutoffs and other editions for separate review. Supply applicable overtime
rates separately. Exclude paid windows from any associated hourly standby
roster [before pricing it](exclusive_quotes.md#price-an-hourly-roster-around-paid-recall).
