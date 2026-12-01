# Anchored recall window planning

`plan_recall_windows` requires an explicit `anchored_first_recall_v1` selection,
a positive minimum duration and timestamped evidence for one opaque allocation.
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
