# Exclusive quoted allowances

`src.exclusive_quotes.price_exclusive_quotes` validates a source-reviewed group
of alternative components and prices one caller-selected quote per explicit
resource exposure window. It accepts one or several dated windows, so the same
contract supports snapshot and dynamic allocations. The output retains the rule,
original case evidence and an exact `price_units` ledger.

Supply an `ExclusiveQuoteRule` with at least two distinct component names, a unit,
local timezone, held policy source/hash/citation, reviewed interpretation, scope,
operative dates and knowledge date matching the quote release. Each
`ExclusiveQuoteAllocation` supplies resource/identity, aware start/end instants,
a valuation date within the local window, chosen quote and explicit quantity.
Eligibility, complete relevant history, context-selection basis and dated evidence
are required. Assumed case inputs or policy interpretation mark the result as a
scenario. An observed complete-window assertion cannot predate that window.

The function rejects overlapping windows for the same resource within the call,
including different IDs or alternative quotes. Adjacent half-open windows and
simultaneous windows for different resources are allowed. A selected quote must
belong to the group, use the same unit and cover the entire local-date window.
Both ends require policy/source coverage. Split a price or policy change into
explicit non-overlapping windows; the function does not infer quantity allocation.

A known zero retains a qualified row. An empty set or unknown eligibility/history
is rejected. Inputs are revalidated, including instances modified with unchecked
`model_copy`. Exact fractions do not depend on Decimal context precision.

This validates supplied allocations. Geography, entitlement, proration, highest
amount selection, salary/overtime bases and whole-period caps require their own
source-qualified methods. In particular, non-overlap does not enforce a rolling
24-hour on-call allowance cap: two adjacent short windows might still belong to
one entitlement. The caller must qualify the window convention before using such
units. There is no automatic combination with salary, recall, tax,
superannuation or other cost ledgers. Public tests use fictional prices and
policy data; they do not establish actual award applicability.

## Extend a retained allocation history

When pricing a later batch under the same policy and release, pass the complete
prior result to `extend_exclusive_quotes(rule, release, previous, allocations)`.
It recalculates the prior result to verify the policy, release and prices, then
uses the same overlap and identity checks on the combined allocation set. An
overlap with any retained earlier window or a reused allocation identity fails.
Adjacent windows remain allowed. The result is a **cumulative** ledger and
total; do not add it to the earlier total.

The caller must retain and supply the complete prior history. This function is
not a shared database or lock: independent or concurrent calls can omit each
other, and separate ledgers still need reconciliation. It does not decide
eligibility, a rolling entitlement cap or the composition of other payments.

## WA on-call and recall example

The [synthetic consultant scenario](../examples/unit_quotes/wa_consultant_oncall_recall.json)
uses one fictional WA metropolitan appointment on Monday 30 November 2026.
The [medical practitioners agreement](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf#page=41)
states a senior-practitioner on-call allowance of AUD 26.02 per hour from
3 September 2026 and excludes it for a period receiving recall payment. For
the selected weekday recall, clause 33 uses 150% of the Consultant Year 1
recall reference rate of AUD 165 per hour, giving AUD 247.50 per hour.

The caller explicitly allocates three hours to recall and the following hour
to on-call, producing AUD 742.50 and AUD 26.02 respectively. The exact total
is AUD 19213/25. The selected three hours are all worked recall time; no
additional minimum is inferred. The shared exclusive-quote function rejects
overlap within this supplied allocation set.
After Workforce validates that selection, the selected quantities also replay
to the same exact total in Dapane. Dapane's quotation evaluator does not enforce
this exclusivity rule.

With the hash-matching agreement PDF held privately, run from the checkout:

```sh
.venv/bin/python scripts/replay_wa_oncall_recall.py \
  --agreement /private/path/to/medical-agreement.pdf \
  --output /private/path/to/new-receipt.json
```

The script verifies the held PDF and the fictional case-description fingerprint,
rejects duplicate keys and floating JSON numbers, then creates a new receipt.
The example assumes the appointment, roster,
eligibility, complete history and absence of other payments. A matching PDF
hash does not check individual values against the document. The case-description
fingerprint does not establish that the allocations match that description or
real events. The script does not automatically allocate time.
Separate calls are checked only when their complete prior result is supplied
to the extension above. Real classifications, travel, guarantee and
rate-boundary interactions, other allowances, tax and on-costs require their
own evidence.
