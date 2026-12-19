# Candidate source links

`link_held_candidates` attaches explicit, reasoned associations between a
screening target and a held source edition in a validated `SourceRegistry`.
It checks target identity, source identity, held status, jurisdiction and
duplicate links. Existing discovery leads and candidate links are retained.

Source registries require nonblank, unpadded IDs and reject IDs that differ
only in case within a registry. Links use the exact stored ID. Titles, editions,
jurisdictions, source kinds and any supplied employer or classification names
require nonblank text and retain the supplied spelling. Separate scopes can keep
distinct IDs for the same held bytes.

Record an available approval date in `approved_on`. Keep it distinct from
`published_on`, the source's operative interval and the condition's
pay-effective date. For a release with a knowledge cutoff, a recorded
approval or publication after that cutoff rejects use of the source.
Use the reviewed payroll trigger and calendar to resolve the first full
period. [Pay-period rules](pay_period_effective.md)

These associations do not establish occupation, sector or employer coverage,
worker eligibility, operative dates or industrial precedence. Every linked gap
remains `applicability_unassessed`; source bytes and their hashes must be
verified independently before relying on a holding assertion. A candidate link
does not promote a `SourceRecord` or create an accepted condition release.

## Summarize screening decisions

The source-scope report groups the reviewed screening targets by jurisdiction,
profession family and sector. It counts targets with and without a conditional
reference, and targets excluded from default costing. Optional filters use exact
register labels; an empty selection is rejected.

```sh
python -m microcosting_healthworkforce.source_scope_report \
  --screening conductor/reviews/workforce-source-gap-screening-20261106.csv \
  --review conductor/reviews/workforce-costing-scope-20261130.csv \
  --jurisdiction VIC --sector public --output /private/path/scope-report.json
```

The command writes a new JSON file and records both input SHA-256 values. Omit
the filters for the complete register. Each breakdown sums to the selected
target total; do not add totals across dimensions. A reference may be shared by
many targets or describe more than one source. These are counts of broad
screening cells, not accepted worker coverage, source editions, acquisitions,
payroll prices or instrument chains. Use each reviewed decision and its source
record to investigate the remaining evidence for a specific target.

## Review finer applicability scopes

`FineScopeInventory` records declared targets separately from broad screening
cells. A target may link to more than one broad cell; these links are review
routes, not proof of sector or employer applicability. The
`review_fine_scopes` function validates link and source identities against an
existing scope review and `SourceRegistry`, then reports the declared target
IDs, link count, broad cells without links, missing dimensions and related
source IDs. A linked cell may contain additional targets and must not be
treated as fully expanded. Source records remain separate from an acceptance
decision, even if a source has verified applicability for another scope.

Null dimensions mean unknown, including either end of an effective interval;
they are not wildcards or open-ended dates. When both interval endpoints are
known, the interval is half-open and must be nonempty. Identical fully specified
targets must share an ID and use multiple links; partly unknown targets are not
automatically combined. Declared target counts are neither a census nor accepted
prices. The checked-in Victorian study inventory and its source records provide
two unresolved examples. They link the published bounds and related position
descriptions as leads without asserting that the study used either comparator.

```python
from pathlib import Path
from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry

reviews = Path("conductor/reviews")
inventory = FineScopeInventory.model_validate_json(
    (reviews / "workforce-victorian-fine-scopes.json").read_text()
)
sources = SourceRegistry.model_validate_json(
    (reviews / "workforce-victorian-scope-sources.json").read_text()
)
decisions = load_scope_review(
    reviews / "workforce-source-gap-screening-20261106.csv",
    reviews / "workforce-costing-scope-20261130.csv",
)
result = review_fine_scopes(decisions, inventory, sources)
```

The paths identify the repository's reviewed inputs; a separate application can
provide its own validated inventory and source registry.

The Queensland HPDO batch also uses `FineScopeInventory`, but its related
source registry combines the award record in
`conductor/reviews/workforce-qld-hpdo-award-source.json` with the existing source
records inside `examples/dapane/qld-hp3p1-release.json` and
`examples/dapane/qld-hp3p2-release.json`. The four broad public screening cells
remain excluded from default costing. See the source-coverage plan for the
conditional disciplines, dated reference and distinct verification horizons.

```python
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease

award = SourceRegistry.model_validate_json(
    (reviews / "workforce-qld-hpdo-award-source.json").read_text()
)
releases = [
    UnitQuoteRelease.model_validate_json(
        (Path("examples/dapane") / f"qld-hp3p{point}-release.json").read_text()
    )
    for point in (1, 2)
]
qld_sources = SourceRegistry(
    records=award.records
    + tuple(record for release in releases for record in release.sources.records)
)
qld_inventory = FineScopeInventory.model_validate_json(
    (reviews / "workforce-qld-hpdo-fine-scopes.json").read_text()
)
qld_result = review_fine_scopes(decisions, qld_inventory, qld_sources)
```

### Reconcile selected review batches

`review_fine_scope_batches` combines explicitly supplied inventories and source
registries. It validates each batch, counts an identical target or source ID
once, retains the batches where it appeared, and rejects conflicting or
case-ambiguous identities. It preserves different source IDs even when their
held bytes have the same SHA-256. A fingerprint group identifies identical
bytes; it is not a count of acquisitions, instruments or applicable workers.

Using the inventories and registries from the examples above:

```python
from microcosting_healthworkforce.source_fine_scopes import review_fine_scope_batches
from microcosting_healthworkforce.source_gaps import GapTarget

portfolio = review_fine_scope_batches(
    decisions,
    {
        "victorian-study": (inventory, sources),
        "qld-hpdo": (qld_inventory, qld_sources),
    },
)
targets = portfolio.targets_for(GapTarget("QLD", "pharmacy", "public"))
related_ids = portfolio.related_source_chain(targets[0].scope_id)
source_batches = portfolio.source_batches
held_fingerprints = portfolio.held_fingerprints
```

The source chain includes directly related records and their recorded
supersession ancestors. Inspect `portfolio.sources` for individual records and
edges. A related source, even one verified for a different scope, does not
establish the target's eligibility. A known broad cell may have no declared
finer targets; a linked cell may still contain unexamined roles.

## Freeze the source coverage handoff

The [coverage manifest](../conductor/reviews/workforce-coverage-source-batches.json)
lists the reviewed screening decisions and declared source batches.
For metadata-only changes, point the installed Python 3.15.2 package at the
checkout. The required Actions job qualifies the extracted source archive.

The source distribution includes the declared metadata and dependency lock.
From the extracted archive, check the lock with
`uv lock --check --offline --python 3.15.2`. Supply the original workbook
and its three configuration files separately when regenerating the successor
candidate. The metadata-only handoff uses the archive directly.

```sh
python -m microcosting_healthworkforce.source_coverage_handoff \
  --root "/path/to/extracted-source" \
  --output "/private/path/workforce-source-coverage.json"
```

The handoff records SHA-256 for the manifest and every input. It retains the
required applicability evidence on each screening decision, links and source
editions from the declared batches, each source's review status and
supersession edges, and missing dimensions. The scope report and portfolio
use their existing validation. The output is deterministic and requires a
new file. Keep the resulting receipt with the private extraction evidence.

Recover the exact screened edition with the source archive and the
candidate fingerprint in the
[shared qualification](../conductor/reviews/workforce-package-qualification-20261202.md#shared-release-candidate-and-static-dispositions).
The screen covers 576 jurisdiction, profession and sector cells. The
conditional reference count measures the presence of a narrower lead.
Multiple fine scopes can share one held edition, and employer, grade,
employment basis and applicable date still govern an individual costing.
Retain conflicting editions and source retrieval receipts with the
individual review before admitting a condition.

Read `summary.total` and `summary.by_sector` in the handoff for the current
coverage totals and default-price exclusions. The maintained scope review
records the source details and pending cases.
[Current coverage review](../conductor/reviews/workforce-costing-scope-20261130.md)

## Check the retained source files

Use a trusted private CSV with columns `expected_sha256` and `verified_path`.
Each row names one digest from `held_fingerprints`. Supply an absolute path
or one relative to the CSV. Leave the path blank or omit the row when the
file is unavailable. Keep the index outside the repository. The command
reads only the listed source files. It ignores extra columns and rejects
unknown or duplicate digests before opening any source file.

```sh
root="/path/to/extracted-source"
report="/private/path/source-files.json"
python -m microcosting_healthworkforce.source_coverage_handoff \
  --root "$root" --verify-files "/private/path/source-recovery.csv" \
  --output "$report"
```

A complete match exits 0. An incomplete check writes a fresh report and
exits 1. Use a new output path each time. Inspect `file_status` for
`matched`, `not_supplied`, `unreadable` or `mismatch`. The report omits
local paths and groups source IDs that share one file. `affected_scopes`
lists gaps among each target's linked sources and supersession ancestors.
An older missing edition can affect the history even when the current
edition is available. A match establishes file identity only. Eligibility,
effective dates and pricing decisions stay unchanged.

To see which screening decisions depend on missing files, add
`--follow-up` to the same check.

```sh
python -m microcosting_healthworkforce.source_coverage_handoff \
  --root "$root" --verify-files "/private/path/source-recovery.csv" \
  --follow-up --output "/private/path/source-actions.json"
```

Start with `file_recovery`. Each unmatched digest has one action for the
evidence custodian and a list of all source IDs sharing that file.
Use `affected_scopes` to find the detailed scopes that need it. In each
`broad_scopes` entry, `file_check` counts distinct `held_files` and
`matched_files`, including earlier editions. It lists `unmatched_sources`
with a failed or missing file and `unheld_sources` without a registered
file digest. Zero held files gives no evidence of a match.

This combined report uses the same exit codes and file status as the
standalone check. The original review actions, owners and exclusions
remain in place. Check the costing candidate separately to identify
which wage and allowance rows depend on missing files.

## Check the files used by a costing candidate

To check one wage batch and the separate NT determination, run the
[successor export](condition_release_history.md) with `--verify-files`.
This writes a file report without the candidate amounts. Use the same
workbook, archive, batch order and crosswalk options as the candidate.

```sh
python -m microcosting_healthworkforce.successor_bundle \
  --root "$root" --workbook "$workbook" \
  --wage-candidates conductor/reviews/workforce-nt-medical-wage-source-rates.json \
  --allowance-candidates conductor/reviews/workforce-nt-medical-determination-source-rates.json \
  --verify-files "/private/path/source-recovery.csv" \
  --output "/private/path/cost-files.json"
```

The CSV follows the same rules as the register check. It may include
other registered files. Add the fingerprints for any selected embedded
Commonwealth superannuation terms and historical superannuation crosswalk
to the index. Supply each digest once. Unknown and duplicate digests
are rejected before opening the indexed files.

Compare `data_release_sha256` and `workbook_lineage_sha256` with the candidate
before using the report. For each ID in `uses`, look up its digest in
`source_sha256` and that digest in `file_status`. The lists identify wage
and allowance rows, funding and policy references, development cells and
superannuation sources. An allowance with several date columns counts as
one row. Each `on_call` entry gives the wage batch and provision positions,
both starting at one. For example, `2/3` means the third provision in the
second wage batch. Its source is checked even without a linked wage row.

Exit 0 and `cost_sources_matched` mean the selected source files matched.
Exit 1 and `incomplete_cost_sources` mean at least one was missing,
unreadable or different. The register check above covers the wider
inventory and supersession history. Neither check establishes eligibility,
completeness of the model or authority to pay.

### Keep the candidate and report together

Add `--include-candidate` to the file check above and choose a new
private output path. One run writes the same report fields plus the
complete export under `candidate`. This includes workbook data and
amounts even if a source is missing. Keep the file private. The outer
`status` and process exit code still report missing sources. The nested
`candidate.status` remains `candidate` even when all files match.

To inspect a saved review without printing amounts, check its status and
the two pairs of identifiers. Use the path you supplied to `--output`.

```sh
jq -e '.status == "cost_sources_matched" and
       .candidate.status == "candidate" and
       (.data_release_sha256 | length == 64) and
       (.workbook_lineage_sha256 | length == 64) and
       .data_release_sha256 == .candidate.data_release_sha256 and
       .workbook_lineage_sha256 == .candidate.workbook_lineage_sha256' \
  "/private/path/cost-files.json"
```

This checks agreement between recorded identifiers. Re-run verification
against the original inputs to check their contents. Existing output
paths are never replaced.

## Review the remaining source gaps

Use the same handoff command with `--follow-up` to record next actions
from the screened decisions, fine scopes, source editions and original
historical map. Run it from the installed package against a reviewed
checkout or the extracted source archive.

```sh
python -m microcosting_healthworkforce.source_coverage_handoff \
  --root "/path/to/extracted-source" --follow-up \
  --output "/private/path/workforce-source-follow-up.json"
jq -r '.fine_scopes[] | select(.priority == "historical")
  | [.scope_id, .owner_role, .next_action] | @tsv' \
  "/private/path/workforce-source-follow-up.json"
```

The report adds responsible roles and next actions for review. Existing
custodians retain their assignments. Historical workbook and instrument
references carry historical priority. A fine scope linked directly to a
study supplement also carries that priority. Other public-sector cases
precede later-sector cases. The priority of a linked source edition
follows the earliest priority among its related scopes.

The broad matrix retains the reviewed routes, default-price exclusions
and required evidence. Fine scopes retain missing dimensions and the
related source chain, including predecessor IDs. Source-edition rows
keep holding, authority, applicability, dates and reasons. Verified and
reasoned non-applicable source decisions have no remaining source action
at their recorded scope. A separate appointment can still need review.
The held fingerprints group identical bytes across source identities.

### Employee pay, agency charges and provider fees

In the follow-up report, inspect `open_cost_questions` on each agency or
contracted-service row. Use the jurisdiction, profession family and sector to
identify the case. Follow `depends_on` to its evidence.

- For an agency placement, check the worker's entitlement against the
  employer, placement, instrument and any applicable pay order. Check the
  host's purchase against the agency charge schedule, units and margins.
  A shared award can support the first review only.
- For a purchased service, check the provider relationship, eligibility,
  purchased unit, date and fee terms. For example, a nursing episode may
  have a provider tariff. The tariff alone tells you nothing about the
  nurse's hourly pay.
- For both routes, establish the cost perspective, GST treatment, on-cost
  responsibility and amounts already included before combining any costs.
  Leave missing answers unresolved. Counting the invoice and its underlying
  wages together can count the same work twice.

A fine scope linked only to contracted services goes to the service cost
reviewer. Shared scopes retain the employment review and a separate action
for the relevant purchase. Study source recovery retains priority.

```sh
jq '.broad_scopes[] | select(.sector == "agency_on_hire"
  and .jurisdiction == "NSW" and .profession_family == "medical")
  | {required_scope, depends_on, open_cost_questions}' \
  "/private/path/workforce-source-follow-up.json"
```

### Historical evidence

The historical entries retain the exact map labels and available
identifier corrections. A `related_held_sources` entry links a historical
filename lead to an existing source-edition ID and SHA-256. The complete
handoff includes the corresponding source edition in the report.
It does not establish the bytes of the original historical copy. The Queensland
general-employees file has a different official award title from the historical
map's agreement label; the 2023 agreement filename is only a range endpoint.
Both remain unresolved historical references. The report compares the linked
fingerprint with held-source metadata in the supplied handoff; it does not read
the external document. A link absent from a partial handoff is marked
`not_in_handoff`, not treated as a match.

Workbook source-row references retain their cell
addresses, including the blank NSW administration citation. For the
Victorian laboratory technician, recover the study's position description,
its employer and grade, and the dated salary evidence used in the model. For
the Victorian bioinformatics row, recover the dated MCRI salary schedule and
the classification used in the model. The related advertisements and employer
context remain references for those investigations. An individual's appointment
and eligibility require separate review when costing that person.
[Source qualification](../conductor/reviews/workforce-package-qualification-20261202.md#source-gap-follow-up)

### Compare historical salary endpoints

Use the original workbook and the [reviewed historical wage file](../conductor/reviews/workforce-historical-wage-source-rates.json)
from the source archive. The workbook stays outside the package. Set
`root` to the extracted project, `book` to the retained workbook and
`out` to a private directory with unused filenames.

```sh
python -m microcosting_healthworkforce.source_coverage_handoff \
  --root "$root" --follow-up --salary-workbook "$book" \
  --output "$out/review.json"
python -m microcosting_healthworkforce.successor_bundle \
  --root "$root" --workbook "$book" --salary-crosswalk \
  --wage-candidates conductor/reviews/workforce-historical-wage-source-rates.json \
  --output "$out/candidate.json"
jq '.workbook_references[] | select(.cell == "Labour - Prices!D18")
  | {depends_on, salary}' "$out/review.json"
```

The report uses each column D address as the reference key, even when
the original citation is blank. Its `depends_on` lists the source IDs
for both endpoints and all alternatives. The candidate contains the same
comparison at `data.salary_crosswalk["Labour - Prices!D18"]`. The two
options are independent. Omitting them preserves the original outputs.

Read `lower` (V) and `upper` (X) once per row. The workbook uses annual
literals and weekly amounts multiplied by 52. The comparison uses the
published annual column where present, otherwise the printed weekly
amount times 52. `difference_aud` is the annual comparison less the
workbook amount. Each `selected` entry reproduces the [retained comparison](../conductor/reviews/workforce-package-qualification-20261202.md#victorian-historical-salary-schedules).
An exact match in `alternatives` leaves the selection in place. For
example, the NSW administration lower amount matches an earlier year.
The comparison covers only these [dated candidates](condition_release_history.md#historical-wage-candidates).
It cannot establish the original document, effective payroll date,
grade or eligibility.

Add `--verify-files` with the corresponding private inventory to check
the [screening register](#check-the-retained-source-files) or the
[costing selection](#check-the-files-used-by-a-costing-candidate).
The latter writes a file report instead of the candidate. Look up
`uses[source_id].salary` for the D addresses that depend on a file.
Keep both reports private.

The follow-up report also lists `advertised_salary_matches` separately.
Each entry gives the workbook cell, the advertised bound and the
`scope_id` and `source_id` of an employer posting. Join the scope ID to
`fine_scopes` to see `advertised_salary`, including the period and
pro rata flag. Join the source ID to `source_editions` for the posting
date and fingerprint. Only explicitly annual amounts in the same state
are compared. Equal amounts can occur across jobs. The
[Victorian review](../conductor/reviews/workforce-costing-scope-20261130.md#victorian-advertised-ranges)
shows why these matches stay outside the historical selection.

### Find exact amounts in additional wage tables

Add `--salary-matches` to the [salary comparison](#compare-historical-salary-endpoints)
and repeat `--wage-candidates` for each additional reviewed table. For
example, use these two packaged files with the retained workbook.

```sh
python -m microcosting_healthworkforce.successor_bundle \
  --root "$root" --workbook "$book" --salary-crosswalk --salary-matches \
  --wage-candidates conductor/reviews/workforce-historical-wage-source-rates.json \
  --wage-candidates conductor/reviews/workforce-held-public-wage-source-rates.json \
  --output "$out/matches.json"
jq '.data.salary_matches.rows["Labour - Prices!D18"]' "$out/matches.json"
```

The second file illustrates the jurisdiction filter. All 598 of its
records fall outside the five states. The search counts rows
outside the workbook states in `other_jurisdictions`, then rows with
neither annual nor weekly pay in `other_units`. The remaining `annual`
and `weekly` counts sum to the number compared. A printed annual amount
takes precedence over weekly pay times 52. Comparisons use exact values
before rounding.

Each D address keeps every `lower` and `upper` match, including equal
amounts at different grades. Follow `input_sha256`, `column.source_id`
and `candidate_id` to the published wage row and its citation. The file
report lists each matching address once in `uses[source_id].salary_matches`.

A `shared_columns` entry means both amounts occur under the same source
ID, trigger date and date basis. Different streams can share all three.
An empty list can mean a missing amount or matches confined to different
columns. Inspect both lists before drawing conclusions. The search never
changes a selection, prices a role or establishes an appointment.

### Group salary matches by historical enrolment

In the [same command](#find-exact-amounts-in-additional-wage-tables),
replace `--salary-matches` with `--salary-matches enrolment` and use a new
output path. To inspect a standalone candidate, run

```sh
jq '.data.salary_match_weights | {denominator, bioinformatics: .counts_by_role["Bioinformatics staff"]}' "$out/weighted.json"
```

Use `.candidate.data` in a [combined file report](#keep-the-candidate-and-report-together).
The bare flag keeps the original output. The enrolment option adds the
counts to the candidate and changes its data digest.

For each role, divide each count by the full five-state denominator.
The [historical Medicare counts](workbook_medicare_method_change.md#compare-a-single-role-in-the-exploratory-psa)
describe eligible persons on 31 December 2023. Each state contributes
once, including when several grades match. Use `outcome_by_cell` to
find the D address and `counts_by_state` to check its contribution.

| Outcome | What the selected wage tables contain |
| --- | --- |
| `shared_column` | Both endpoints in at least one common source, trigger date and date basis |
| `separate_columns` | Both endpoints, with no common column |
| `lower_only` or `upper_only` | Just the named endpoint |
| `neither` | No exact match for either endpoint |

These are numerical comparisons. The option leaves wage selections,
staffing assumptions and PSA weights unchanged.

## Queensland nursing vehicle costs

For excess private-vehicle travel, use EB12 clause 22 to establish the
qualifying journey and calculate the distance beyond the usual commute.
Use award clause 13.10 to select the dated rate for the vehicle type.
The September 2026 reprint lists AUD 1.00/km for motor vehicles and
AUD 0.34/km for motorcycles. The August reprint lists AUD 0.99/km and
AUD 0.34/km respectively. Retain the quote edition and journey evidence.

- [EB12 certified agreement](https://www.qirc.qld.gov.au/sites/default/files/2025-10/2025_cb126.pdf)
- [Award reprint and variation history](https://www.qirc.qld.gov.au/documents/3416)

For recurring executive nursing remuneration, C24 links EDON grade 11
band 4 and grade 12 to the SES 1 and SES 2 vehicle allowances. Verify
the policy and SES schedule for the appointment and valuation date.
Track this recurring allowance separately from authorised travel, tolls
and time off in lieu.

- [Queensland Health policy C24](https://www.health.qld.gov.au/__data/assets/pdf_file/0026/164078/qh-pol-176.pdf)
