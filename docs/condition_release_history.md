# Knowledge-dated condition releases

`ConditionHistory` stores a caller-reviewed linear series of full condition
releases for one jurisdiction, employer, classification and costing method.
Each edition has a unique release ID, a `known_from` date and, after the first,
the identity it supersedes. Knowledge dates must increase. These are explicit
modeller assertions; the library does not infer a decision's publication date,
worker eligibility, pay-period applicability or the current industrial instrument.

Select an edition with `history.select(knowledge_date)` and use the returned
release in the existing static or dynamic condition costing methods. Their work
date and effective-date validation remain separate from the knowledge date.
Selection returns a pin containing the release ID, knowledge date and SHA-256 of
canonical serialized release content. Preserve the pin with the result; `replay`
checks that the edition was known then and that its complete content still
matches. A changed edition must have a new release ID and must not rewrite a
previous pin. An unknown or unverified source still cannot be priced through a
condition release.

When a release has a fixed `as_known_at` date, its edition cannot be declared
known before that date. A source used by an accepted condition cannot have a
known publication date after the release's `as_known_at`, its edition's
`known_from`, or an assignment timeline's `as_known_on` cutoff. The check
also applies to directly constructed releases and histories, not just the
candidate builder. Unknown publication dates remain unknown and require their
own evidence; an unused source does not determine the release cutoff.
This is a stricter admission check: an older serialized release or history
with a conflicting known publication date will now be rejected even if its
content pin is unchanged. Reconcile the source date and cutoff and create a
new edition without rewriting the retained historical pin. Records without a
known publication date keep their existing hash and cutoff behavior.
Retrospective conditions require reviewed entitlement
intervals, a matching release knowledge date and source scope and hash checks.
They do not establish legal entitlement or payment timing. A release with neither
new field retains its original canonical pin hash. Releases using the new
fields include them in the hash, so changing reviewed knowledge or retrospective
authority changes the pin.

The same publication check applies to separately sourced rules and quotations
when their calculation declares a knowledge cutoff. A retrospective authority's
source must also have been published by its asserted `known_from` date. Combined
availability costing checks ordinary-rate sources against the quotation's cutoff,
even if the ordinary release has no cutoff of its own. A work or effective date
is not treated as a knowledge date. The older `CostRelease` interface has no
knowledge cutoff, so none is inferred for it.

The history is linear for one scope. Price dated work through the selected
release and apply separate payroll evidence for legal pay-period and payment
timing.

## Review candidate conditions

A `ConditionCandidateSet` retains proposed typed values, their held source
hashes and unresolved gaps. A gap records the affected component, reason
and evidence, with a workbook origin when available. A `CandidateReview`
specifies the candidate SHA-256, release identity, knowledge date and one
evidenced disposition for each item.

```python
from pathlib import Path

from microcosting_healthworkforce.condition_candidates import (
    CandidateReview,
    ConditionCandidateSet,
    build_condition_subset,
)

candidates = ConditionCandidateSet.model_validate_json(
    Path("candidates.json").read_bytes()
)
review = CandidateReview.model_validate_json(Path("review.json").read_bytes())
release, pin = build_condition_subset(candidates, review)
```

The builder creates an ordinary `ConditionRelease` and `ReleasePin`. The
existing release rules check source identity, verified applicability, date
coverage and overlapping components. An explicit source publication date
must fall on or before the review's knowledge date. Keep the candidate
and review files with the pin so the admitted values and exclusions can
be reconstructed. For a correction, review a fresh candidate fingerprint
and add a new `ReleaseEdition` with its own identity and knowledge date.

For explicitly declared changes between classifications, use the separate
[assignment timeline costing API](assignment_costing.md). It composes independently
scoped condition releases with dated decision evidence while preserving this
single-classification history contract.
