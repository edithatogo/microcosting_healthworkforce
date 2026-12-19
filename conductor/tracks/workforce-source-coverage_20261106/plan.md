# Workforce source coverage and acquisition — implementation plan

Status: in progress. The approved plan has a source-registry foundation and a first
official-source discovery batch; source applicability and jurisdictional coverage
remain unqualified. See the implementation receipt below.






## Tasmanian public-sector discovery — 6 November 2026

The [Tasmanian discovery review](../../reviews/tas-public-source-discovery-20261106.md) identifies later allied-health, ambulance, nursing and rural-medical leads and a documented distinction between ambulance decision and commencement dates. Direct decision downloads returned HTTP 403; source bytes, scope, variations and actual worker applicability remain unverified.

## ACT public-sector source batch — 6 November 2026

The [historical ACT batch](../../reviews/act-historical-source-batch-20261106.md)
adds six held, hash-verified previous agreements and records original operation,
nominal expiry and the medical variation separately. The nursing document's
title differs from the portal label. A medical outreach allowance arithmetic
discrepancy has a plausible two-increase explanation in the earlier and later
agreements, but its starting amount and payroll timing remain unverified, as do
worker applicability, further variations and rights.
The private 576-row successor now separately links the seven historical ACT
editions to ten public-sector profession-family targets (eleven candidate
links). Coverage clauses, source hashes and target identities were checked;
all such links remain unassessed for individual applicability.
A further successor adds the earlier medical agreement: 12 historical candidate
links to eight hash-verified editions, with all 576 targets retained.

The [ACT batch review](../../reviews/act-public-sector-source-batch-20261106.md) records six retrieved and hash-verified primary source files with separate candidate SourceRecords. The medical file is a determination with a retrospective variation. The batch review now traces each instrument’s coverage clause and classification schedule, including historical employer wording. Seven held ACT candidates are linked to ten ACT/public screening targets in a versioned 576-row private register; links remain applicability-unassessed. Worker-specific scope, later changes, rights and accepted conditions remain unresolved.

The nursing edition's 6 August 2024 approval and seven-day commencement clause
give an original operative date of 13 August 2024, recorded in a separate private
candidate successor. This does not resolve pay-effective dates, later variations
or worker applicability.

## ACT health-professional source — 6 November 2026

The [ACT source review](../../reviews/act-health-professionals-source-20261106.md)
now records a strong arithmetic explanation for the professional-lead table:
the 2022 HP5.2–HP4.2 gap, indexed by the later table's seven percentage factors,
reproduces all five published level-3 amounts when rounded. The earlier official
agreement and arithmetic receipt are retained privately. Intent, classification
transition, payroll timing and worker eligibility remain unresolved; this is
not an accepted industrial interpretation.

The [ACT source review](../../reviews/act-health-professionals-source-20261106.md) records a hash-verified official agreement edition, scoped candidate coverage, position-specific weekly hours and a retrospective 2026 correction. A private 32-record successor preserves the previous 17 candidates and adds dated professional-lead table amounts and calculation lineage. The percentages use a separately calculated allowance, not salary; displayed amounts differ from direct percentage arithmetic by up to $0.60 per annum. A separate comparison found that obvious Annex A pay-point differences do not reproduce the Annex C level-3 figure; commencement, payroll and classification-transition basis remain unresolved. Employer/position eligibility, rights and later variations remain unverified; no condition was accepted.

## Northern Territory public-sector discovery — 6 November 2026

The [NT discovery review](../../reviews/nt-public-source-discovery-20261106.md) identifies five official instrument leads and selected approval/operation/nominal-expiry evidence. The selected direct agreement downloads returned HTTP 403, and the [held-source batch](../../reviews/nt-tas-held-source-batch-20261107.md) records subsequent internal-browser retrieval with verified hashes. Coverage, variations and individual applicability remain open.

## Queensland applicability cross-check — 6 November 2026

The [historical instrument comparison](../../reviews/qld-workbook-applicability-20261106.md) distinguishes indicative occupational groupings from agreement coverage and the different award relationship for clinical assistants. It identifies the employer, appointment, stream and date evidence needed to resolve the conflicting workbook classification. A separately retrieved 1 September 2022 HPDO award expressly lists medical laboratory scientists and technicians and specifies a 38-hour average ordinary week for covered employees; the workbook uses 36.25 for those two roles. Coverage and denominator intent remain unverified. The later HP agreement also lists these disciplines; the general award's 36.25-hour pathology provision has specific employment and continuity conditions. Four workbook rows use 36.25 hours; a 38-hour comparison changes their hourly denominator by about 4.83%, holding annual cost fixed. No individual entitlement is inferred.

## South Australian historical salary reconciliation — 6 November 2026

The [SA source comparison](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md)
visually checks four scanned salaried-agreement schedules and separately the
medical-scientist award minimum. Workbook endpoints are close but not identical;
two upper labels differ from the selected close classifications. Applicability,
source intent and individual applicability remain unresolved. The dated 2022 medical-officer schedules were visually compared; their salary-sacrifice schemes differ and neither matches the workbook endpoints exactly. A 2022-named AGD URL delivered a 2025-labelled document and is not used as 2022 evidence.

## Comparative costing templates — 6 November 2026

A historical NSW workbook and its first-pass migration inventory, plus two
Queensland project-attached labour costing workbook copies, were located in
restricted sources. The Queensland 2026 copy includes pay progression,
allowances, leave backfill, overtime, penalties and on-cost sheets. Source
identities and byte hashes are retained in the ignored private evidence area;
these copies are comparative evidence, not current or universally applicable
authority. Establish provenance, redistribution rights, effective dates and
applicable awards before extracting or accepting any rates or rules.

## Queensland EB11 salary reconciliation — 6 November 2026

The [EB11 source trace](../../reviews/qld-eb11-workbook-reconciliation-20261106.md)
links Queensland laboratory and administrative endpoints to the certified
agreement's 1 September 2022 schedules. Identical laboratory amounts occur in
multiple streams; worker scope and the 2023 certification/2022 wage-date
distinction remain explicit. Practitioner-row amounts match General Employees professional Level 2–6 reference salaries, while the HP2–HP3 label belongs to a different health-practitioner scale; worker applicability remains unresolved. The Queensland medical-officer upper workbook endpoint matches L29 in a 2023 reprint, while its grade label ends at L27; dates and individual applicability remain separate.

## NSW historical salary reconciliation — 6 November 2026

The [NSW 2022 review](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md)
records recovery of the previously unavailable official gazette and matches
both endpoints for the laboratory and scientist workbook rows to specific
salary tables. Individual classifications, employer and pay-period applicability
remain unresolved; the historical matches are not accepted entitlements. A further bioinformatics candidate matches a restricted transferred-staff table across different 2021/2022 rate columns; its source and applicability remain unresolved. Administration endpoints also match different pay-period columns in a 2022 award; the staff-specialist upper amount matches Senior rather than the labelled level 5. These are candidate matches, not individual applicability. A 2022 Hospital Scientists clause supports a 38-hour average for its ordinary-hours measures; the workbook bioinformatics row records 40, with basis and coverage unresolved. Technical and administrative candidates also have 40-hour inputs versus a conditional 38-hour roster average under their incorporated 2022 conditions award; individual roster basis remains unresolved.

## Source integration — 6 November 2026

Source foundation and costing commits through `073c3d3` were integrated by
[PR #46](https://github.com/edithatogo/microcosting_healthworkforce/pull/46),
merged as `5e82c56`. Exact-head checks and receiving-main CI and Security passed;
local `make ci` passed 142 tests on Python 3.15.2. The integrator reconciled the
lane-freeze checklist against the existing manifest, runtime and ownership
receipts. The bounded register exists; complete inventory import, source
applicability and all declared jurisdiction/sector coverage remain open.

## Latest exact-costing checkpoint — 6 November 2026

The [exact-costing continuation](../../reviews/workforce-v2-exact-costing-20261106.md)
records source commits `00db1e5` and `d266c98` and a full `make ci` pass with
139 tests on Python 3.15.2. Source commit `073c3d3` subsequently extended exact
totals and input revalidation to flat-hourly costing; full `make ci` passed
with 142 tests. Source applicability,
semantic acceptance and unimplemented rule interactions remain open; both tracks
remain in progress.

## Latest source and parity review — 6 November 2026

The [source and parity review](../../reviews/workforce-v2-source-and-parity-20261106.md)
records the retained Victorian scientist agreement, a specific workbook
RX4/RX1 conflict, and further archived sensitivity-bound comparisons. Source
commit `dc3ff70` adds exact rational condition-activity totals; `make ci` passed
with 135 tests on Python 3.15.2. Grade intent, source applicability, workbook
bound semantics and remaining cost-rule interactions are unresolved; both tracks
remain in progress.

## Current review — 6 November 2026

The [mapping/source/rules review](../../reviews/workforce-v2-review-20261106.md)
records 248 candidate workbook sections, a reproducible archive comparison,
additional NT/TAS discovery leads and 403 access outcomes, and source commit
`872ef9b` and `300b8b7` for explicit overtime tiers and a bounded minimum
engagement rule. `make ci` passed with 133 tests on Python 3.15.2. Candidate semantic mappings, source applicability and further
costing-rule interactions remain open; neither track is complete.

## Latest continuation — 6 November 2026

The [continuation review](../../reviews/workforce-v2-continuation-20261106.md)
records the 240-section candidate workbook profile, targeted Queensland agreement
extraction, historical NSW acquisition timeout and source commits `30da372` and
`f9fdb44` for overtime and paid-capacity scenarios. Full `make ci` passed with
127 tests on Python 3.15.2. One isolated workbook cell is explicitly unresolved and broader
semantic, applicability and costing-rule qualification remains open. Neither
track is complete and no accepted national condition bundle is implied.

## Continuation receipt — 6 November 2026

Source commit `87d08a7` adds explicit table segmentation, candidate condition
releases, limited annual-salary rules, dated activity costing and scoped source
gap screening. The full repository `make ci` passed on Python 3.15.2 with 120
tests. The private [implementation review](../../reviews/workforce-v2-implementation-20261106.md)
records extraction reconciliation, the initial NSW instrument batch, remaining
semantic/source gaps and boundaries. Both tracks remain in progress; raw or
keyword discovery coverage is not reviewed economic or industrial coverage.

## Implementation receipt — 6 November 2026

Source foundation commit `3622856` in the isolated `codex/workforce-costing-v2`
worktree distinguishes holding, declared authority, scoped applicability, hash,
operative dates and an exclusive verification horizon. Focused synthetic tests
and the complete `make ci` gate passed on Python 3.15.2 (111 tests). This is
not yet the full planned gap-register import or applicability review.

The GHA owner’s frozen 11-record manifest was checked once: all eight saved
artifacts match their recorded hashes; three previously unavailable requests
remain unavailable. Their rights and applicability remain unresolved. A new
private discovery batch retained six state/territory index pages and three
national award pages; four requests returned HTTP 403 (two Queensland, one
Tasmania and one Northern Territory). Receipt and byte hashes are at
`.private-runs/workforce-source-coverage-20261106/manifest.json`; a successful
response does not establish instrument coverage, currency, rights or scope.

## Frozen starting evidence and ownership

- Read the [approved specification](./spec.md) and canonical
  [workflow](../../workflow.md).
- Reuse the 20-sheet/94-region intake, 69 historic candidate entries, 25 legacy
  source rows and 576-cell initial screening matrix. The latter is not an
  exhaustive employer/occupation census or a count of required instruments.
- Qualified source main: 11df8b3; original workbook SHA-256 is pinned in the intake
  register. Preserve original input/configuration bytes and every prior edition.
- The GHA owner reports edition 22/source 3bb926e with eight locally retained public
  sources and three preserved HTTP 403 failures. This is an external owner handoff,
  not eight sources already held/accepted in this repository. Verify its frozen
  manifest, rights and hashes once before registering reusable evidence; do not
  repeat acquisition or copy private DVC/authentication bindings as discovery.
- This chat remains integrator for main, Conductor and dependencies. Source
  implementation uses a separate, verified clean worktree based on current main;
  acquisition artifacts stay in an explicitly owned private evidence location.
  GHA reporting/scenarios and genomics retain their existing owners.

## Phase 0: Reconcile baseline, scope and reusable evidence

- [x] Task: Freeze the actual implementation and acquisition lanes.
  - [x] Inspect worktrees, branch/dirty state, active operations and current path
    ownership; record exact chat/worktree/source scope before any writes.
  - [x] Pin source/runtime/configuration/workbook and the inherited audit hashes;
    verify the actual repo-local Python 3.15.2 interpreter.
  - [x] Read the GHA edition-22 source manifest and identify reusable public
    sources/failed requests; preserve evidence attribution and private ownership.
- [~] Task: Enumerate the target coverage denominator.
  - The screening register contains 576 unique cells across eight jurisdictions,
    12 profession families and six sectors. The 96 public-sector cells define
    the first current-source screening batch. These counts measure review
    workload. Each cell can contain multiple applicability targets.
  - Identify each applicability target by industrial system, jurisdiction,
    employer scope, occupation, classification, pay point, employment basis and
    effective interval. Link overlapping sector cells to the same target when
    those dimensions match. Keep unknown dimensions unresolved and count
    historical recovery separately by workbook row and reference date.
  - [~] Expand broad families into occupational subtypes, employers/employer
    classes, grades/pay points and employment bases; retain an explicit unknown
    category where scope is not yet enumerated.
  - [x] Separate eight jurisdictions, national industrial systems and six sector
    dimensions; document overlaps without double counting accepted coverage.
  - [x] Define batch target IDs and priority: historical recovery and public
    sector first, then remaining sectors. No unattested completion percentages.

    The earlier installed follow-up report reproduced all 576 decisions
    from the source archive. It retained 284 unique finer scopes and 511
    links, with 109 scopes linked to multiple broad cells and 22 cells
    linked to multiple scopes. The manifest names 17 source batches. The
    report identifies five historical, 111 public and 168 later-sector
    fine scopes, alongside 69 historical instrument entries and 25 original
    workbook references. The audit verified 41 metadata hashes against
    the archive. All 576 default prices remain excluded. The expansion
    remains open for unknown occupational, employer, pay-point or date
    dimensions.
    [Run the source follow-up report](../../../docs/source_candidate_links.md#review-the-remaining-source-gaps)
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Manually inspect scope, source hashes, exclusions and reusable receipts;
    record unresolved ownership/identity/access questions without starting a
    competing source or native operation.

### Screening register check — 18 December 2026

At `aa961cd`, the installed [source follow-up](../../../docs/source_candidate_links.md#review-the-remaining-source-gaps)
reproduced both registers across all eight jurisdictions, 12 families and six
sectors. All 576 cells retain their exclusions. The 21 batches supply 505
distinct targets and 777 links. Of those targets, 120 appear in more than
one cell. Of the cells, 104 have multiple targets. The five study targets
retain historical priority, 202 have public priority and 298 have later
priority. Count the 25 workbook references and 69 historical instrument
entries separately.

The [award and pay point review](../../reviews/workforce-costing-scope-20261130.md#award-links-and-victorian-pay-points)
corrected 50 missing award links and identified eight Victorian schedule
points independently of the study appointments. All 74 focused tests passed.
The clean replay verified all 49 metadata inputs and the additional historical
wage input. Of 321 distinct document fingerprints for 328 source IDs, 289
matched and 32 lacked a file. Those gaps touch 40 targets. Across the 576
cells, 542 had every file, 14 had some and 20 had none.

The evidence custodian retains responsibility for the missing originals
and reuse terms. The study custodian still needs the technician's employer
and grade and the dated MCRI schedule and classification. The applicability
reviewer must check actual appointments. Among the 392 targets other than
service-only cases, 290 lack a named employer, 204 lack a pay point and 316
lack the employment type. The same target can lack several fields. The 113
service-only cases require provider terms. This checkpoint covers the
registered workload. Further enumeration remains open.

### Screening breakdown — 1 December 2026

The [source-scope report](../../../docs/source_candidate_links.md#summarize-screening-decisions)
reconciles the existing decisions by jurisdiction, profession family and sector,
with optional exact-label filters and input fingerprints. At this checkpoint the
register contained 576 broad targets: 353 had a conditional reference and 223
did not. All were excluded from default costing. Each jurisdiction contains 72 targets;
each sector contains 96. The contracted-service sector has no scoped references
in this edition. These are screening cells, not individual applicability,
accepted prices, distinct source editions or acquisitions. Actual employer,
classification, instrument chains and source acceptance remain open.

### Queensland practitioner scope links — 1 December 2026

The held [September 2026 HPDO award reprint, Schedule 2, PDF pages 42–43](https://www.qirc.qld.gov.au/sites/default/files/2026-09/health_practitioners_010926.pdf#page=42)
lists pharmacists and technicians, medical laboratory scientists and
technicians, and specified researchers and clinical-trial roles among eligible
disciplines. The definition also requires the stated service-delivery and
clinical involvement or management conditions. Four Queensland public-sector
screening cells now reference this narrow candidate scope. The existing
[HP3.1 and HP3.2 wage references](#queensland-health-hp3-pay-point-2--29-november-2026)
are available only if the actual appointment and pay point are established.
These links do not classify every technician, researcher or worker in a broad
family; clinical assistants have a separate award and transition chain.
Employer, duties, classification, period and instrument precedence remain
open, and all four defaults remain excluded. At that checkpoint the register
had 357 broad targets with a conditional reference and 219 without one; those are not
counts of accepted prices, workers or source acquisitions.

### Queensland practitioner finer scopes — 1 December 2026

The [finer-scope inventory](../../reviews/workforce-qld-hpdo-fine-scopes.json)
enumerates six named Schedule 2 disciplines or roles with the two previously
qualified HP3 pay-point references: 12 conditional targets and 16 review links
to four existing Queensland public screening cells. Pharmacy technicians and
medical laboratory technicians each link to their discipline family and the
technical-assistant family; these links do not count as separate workers or
independent source acquisitions. They are possible review routes, not proof that
any role is classified at HP3. Other occupations and pay points remain outside
this batch.

The inventory links the [September 2026 award source](../../reviews/workforce-qld-hpdo-award-source.json)
to the existing [HP3.1](../../../examples/dapane/qld-hp3p1-release.json) and
[HP3.2](../../../examples/dapane/qld-hp3p2-release.json) source records.
The recorded start is the wage-reference date, not an appointment date; an
unknown end is not evidence of continuing operation. The HP3.1 and HP3.2
source records have separate exclusive verification horizons of 16 and
30 November 2026. The award's Schedule 2.1 conditions, employer coverage,
actual duties, appointment, grade, pay point, employment basis, roster,
instrument chain and pay-period dates still require review for an actual
worker. Source-level verification of a published table cell does not establish
any finer target's applicability or a complete employment cost.

Five focused finer-scope tests passed on Python 3.15.2; the Queensland case
was rerun after its overlap assertion was added. The unchanged installed wheel
also reviewed the 12 targets and 16 links against all 576 screening decisions,
with employer and employment type still missing on every target and every
broad default excluded. These are conditional review identities, not accepted
employment coverage.

### Queensland ambulance source reference — 1 December 2026

The [QAS 2025 certified agreement](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf)
was certified and commenced on 27 November 2025, with nominal expiry on
31 August 2028. It covers specified QAS employees and must be read with the
[2016 ambulance award, September 2026 reprint](https://www.qirc.qld.gov.au/sites/default/files/2026-09/ambulance_service_010926.pdf).
Schedule 3 describes qualified Advanced Care Paramedics in Level 2 Band 2 and
their progression conditions. The employer's
[CPI-updated Schedule 1](https://www.ambulance.qld.gov.au/__data/assets/pdf_file/0034/484918/Schedule-1-Updated-Wage-rates-2026.pdf)
lists AUD 3,582 per fortnight and an annual reference of AUD 93,452 from
1 September 2026. The original agreement table lists AUD 3,565 per fortnight
for that date; its unadjusted amount must not replace the updated table. The
annual and fortnightly columns are separately published rounded references,
not amounts to add or proof of an actual worker's payroll.

The September 2026 award lists qualified ACP pay points 1–3 at AUD 3,352,
3,431 and 3,510 per fortnight. The agreement's clause 5.3 preserves the
applicable award floor. Its separate Level 2 Band 1 Increment 1 internship
reference is AUD 3,330 per fortnight in the CPI-updated table, below the
award's qualified ACP rates; the corresponding award classification for that
internship has not been established. Do not use the internship figure as an
accepted worker rate. The Band 2 reference selected here exceeds the three
listed qualified ACP rates, but the precise agreement-to-award pay-point
mapping and actual appointment remain to be verified.
[Award, clause 12.2](https://www.qirc.qld.gov.au/sites/default/files/2026-09/ambulance_service_010926.pdf#page=17)

The [source records](../../reviews/workforce-qas-instruments.json),
[conditional target](../../reviews/workforce-qas-acp-qualified-fine-scope.json)
and [synthetic quote release](../../../examples/dapane/qas-acp-qualified-release.json)
link the evidence without admitting a broad default. Captured bytes on
1 December 2026 have SHA-256 values: agreement
`67506d2418caca2315b63cd9d0f1b535fe30d03667213208f1578a994808e21a`,
award reprint `976b7f2dbfc295c5bcd1eccc84fd1016743db91b9d7c1c558a7b80836bce44b1`,
and updated wage schedule
`ac20c39fbb9e8a9ee4316b18e1da940e6cdcc2362c457b0056257c587fe47395`.
The release's exclusive 2 December evidence horizon is not a legal expiry.
Confirm the individual appointment, employment basis, pay calendar, roster,
allowances and subsequent variations before using a worker cost. The screening
register had 358 cells with a conditional reference and 218 without at that
checkpoint; all 576 defaults remain excluded.

On Python 3.15.2, 25 focused source-gap and QAS-reference tests passed. The
previously qualified installed wheel verified all three captured hashes and
replayed separate synthetic three-quarter-fortnight and quarter-year exposures
as exact AUD 5373/2 and 23363 respectively. These are alternative assumed
quantities against separate published columns, not a payroll reconstruction or
an estimate of an actual worker's entitlement.

### Queensland public health workforce and operational sources — 1 December 2026

The [HWF EB3 agreement](https://www.qirc.qld.gov.au/sites/default/files/2026-01/2026_cb159.pdf)
identifies eligible roles in clause 4.2, excludes unlisted identified roles in
clause 4.4, and makes HWF1.3 the minimum for employees aged 21 or over in
HWF1 under clause 39.3. The 1 September 2026 column of its Schedule 1 gives
AUD 2,706.30 per fortnight before the later CPI adjustment. Queensland Health's
[indexed wage table](https://www.health.qld.gov.au/hrpolicies/wage-rates/aboriginal-torres-strait-hw)
lists AUD 2,719.40 for HWF1.3 after its stated uplift. Clause 7.1 applies the
award as if HWF1–HWF7 were in its operational stream, but the corresponding
pay-point mapping has not been established. The table's footnote cites an
inconsistent agreement number; the operative clause is in the certified No. 3
agreement itself.
Clause 81.1 acknowledges HWF1 health worker trainees; the declared target
uses that occupation without assuming an actual person or appointment.

The [HHS general employees award reprint](https://www.qirc.qld.gov.au/sites/default/files/2026-09/hospital_health_010926.pdf#page=22)
lists operational level 2 point 1 at AUD 2,497 per fortnight from 1 September
2026. Its Schedule 2 lists cleaner as an indicative operational occupation;
Schedule 6 describes OO2 duties but does not classify every cleaner as OO2.
The [employer's indexed table](https://www.health.qld.gov.au/hrpolicies/wage-rates/operational)
lists HHS OO2.1 at AUD 2,519.00 for a 76-hour fortnight. The separate
public-service table lists AUD 2,521.20 for a 72.5-hour fortnight. EB12
clause 2.2.4 preserves the corresponding award floor, and the employer notes
that award amounts apply where higher. The nominal expiry of both 2025
agreements is 31 August 2028; it does not itself establish termination.

Three held primary PDFs have SHA-256 fingerprints: HWF EB3
`e3291808a595f692fc5b014298ecfd71ba07863412bfa7aa56482fb29e247179`, EB12
`0fdb9ca5b521bf21f6db7c5b12e00da13f5daa0fbb9ec45383a71182baa48fc5`, and
the award reprint
`6ab706eb11a15e2414e99bc44ed892cec976ba907801be67b53edb9875ad037b`.
The two employer wage pages are indexed observations, not held source bytes;
direct retrieval of the HWF page returned HTTP 403. The
[source inventory](../../reviews/workforce-qld-support-sources.json) and
[two finer targets](../../reviews/workforce-qld-support-fine-scopes.json)
record these limits and retain unknown employer, employment type and work
pattern. Neither target establishes an individual entitlement, accepted
quote or complete cost. Two broad cells gained conditional references, for
360 of 576 with a reference and 216 without at that checkpoint; all defaults
remain excluded.

Twenty-seven focused source-gap and new scope tests passed on Python 3.15.2.
The unchanged installed wheel verified all three held hashes and loaded the
two finer targets against the 576 decisions; its 92 installed Python modules
matched the current source bytes. Both targets retain unknown employer,
employment type and work pattern, and the review does not choose a price.

### South Australian ancillary schedules — 1 December 2026

The [approved Weekly Paid 2025 agreement and order](https://www.saet.sa.gov.au/app/uploads/2025/12/ET-25-04997-EA-Order.pdf)
commenced on 9 December 2025 and has a nominal expiry of 30 June 2028.
Schedule 2.8 lists health ancillary Level 2 increment 2 at AUD 1,268.82 per
week in its 2026 column. Schedule 2.12 lists AUD 1,269.53 for the same level
and increment in its regional/direct-care 2026 column. Clause 12 makes the
date a first-full-pay-period trigger, not a universal 1 July start. Clause
12.7 requires comparison with the 3.5% increase on existing wages, Schedule
2.8 and applicable SCHADS or Aged Care Award minimums; the greater amount
applies to a covered regional/direct-care case. A table cell alone therefore
does not establish the final rate for such a case. Clause 12.9 separates the
other employee wage schedules; clause 12.10 preserves existing wages.

The captured source has SHA-256
`cfe55207c54d21650b631825facf0205eb300a8aaba0bffff28682a98a637d92`.
The [source record](../../reviews/workforce-sa-ancillary-source.json) and
[two review targets](../../reviews/workforce-sa-ancillary-fine-scopes.json)
retain unknown employer, employment basis and actual pay-period start. The
two targets link to one broad cell; they are not two independent acquisitions.
The [non-regional hypothetical](../../../examples/dapane/sa-ancillary-nonregional-reference.json)
assumes an appointment outside the regional and direct-care schedules and a
30 November 2026 pay-period start. It prices an assumed three-quarter weekly
unit at exactly AUD 190323/200. That exposure is not payroll proration or an
actual worker entitlement. The regional comparison remains unresolved and no
regional quote is accepted. At that checkpoint the register had 361 of 576
broad cells with a conditional reference and 215 without; all broad defaults
remained excluded.

Twenty-nine focused source-gap and SA-reference tests passed on Python 3.15.2.
The unchanged installed Workforce wheel matched the current 92 Python modules,
verified the source hash and reviewed both targets. Installed Workforce and
Dapane reproduced the same exact synthetic amount, with the export labelled
synthetic and unvalidated. No regional higher-of comparison was inferred.

### SA Health Aboriginal health-worker role — 1 December 2026

The Women's and Children's Health Network's [job 949158](https://careers.pageuppeople.com/532/cai/en/job/949158/myh-north-aboriginal-clinical-health-practitioner-aboriginal-health-worker)
advertises an Aboriginal Health Worker or Aboriginal Clinical Health
Practitioner role at ASO5, full-time and fixed-term, with an annual salary
range of AUD 92,122–102,456. Its linked role description also identifies
ASO5. The advertisement is a role reference, not evidence of an actual
employee or the historical Victorian study input.

The [approved 2026 salaried agreement](https://www.agd.sa.gov.au/industrial-relations/current-agreements/South-Australian-Public-Sector-Enterprise-Agreement_-Salaried-2026-1.pdf)
commenced on 4 March 2026; nominal expiry is 1 July 2027. Appendix 2,
Schedule 1.1 lists ASO5 increments 1–4 as AUD 92,122, 95,410, 98,937 and
102,456 in the column for the first full pay period commencing on or after
1 July 2026. Clause 7.4 addresses a salary below the applicable award. The
advertised endpoints match the first and fourth increments, but the actual
pay point, pay-period start and award comparison remain unassessed.

The [source records](../../reviews/workforce-sa-aboriginal-sources.json) and
[two review targets](../../reviews/workforce-sa-aboriginal-fine-scopes.json)
link the role to the two table endpoints without accepting an individual
rate. The three held source fingerprints are: agreement
`3eb77b852d99aead06978af60efef2c9f1cb49c549061b08d0156be1657a57a4`,
advertisement `7ce448f09fe516d88dc87fcb482b76462315bf5ed5d833c3c81bc3adb5139c23`,
and role description
`829cfed93598a8179923db87fca138c891753a1db5a18fb428bf1ae107ef3877`.
Raw employer documents remain private. The two endpoints share one broad
review cell: 362 of 576 cells now have a conditional reference and 214 do
not; all defaults remain excluded.

Twenty-nine focused source-gap and SA role tests passed on Python 3.15.2.
The unchanged installed wheel matched 92 source modules, verified the three
held source hashes and reviewed both endpoint targets against the 576 broad
decisions. The role and its salary steps remain conditional review evidence.

#### Same-step award comparison — 2 December 2026

The held July 2026 Interim Award reprint lists Administrative Services
Stream Level V adult increments of AUD 86,081, 88,598, 91,298 and 93,997.
The installed comparison selected the agreement annual rate at all four
same-step amounts. The declared 6 July pay-period start and appointment
scope make this a pricing example. The actual employee's pay point, hours,
payroll calendar and later applicable changes remain open. Both role
endpoints remain conditional with default costing excluded.
[Award, Schedule 4](https://www.saet.sa.gov.au/app/uploads/2026/10/427p.pdf#page=77) ·
[Runnable example](../../../docs/unit_quote_cli.md#wchn-aso5-annual-salary-comparison)

### ACT role-specific source batch — 1 December 2026

Three Canberra Health Services position descriptions identify a rotational
clinical pharmacist (Pharmacist Level 2/3), senior diagnostic genomics scientist
(Health Professional Level 3) and community Aboriginal Health Worker
(Professional Officer Class 2). The employer's agreement guide lists the first
two classifications in the health-professional agreement and the third in the
technical-professional agreement. These descriptions identify positions, not an
individual worker, employment basis, legal employing entity or pay point.

In the health-professional agreement's 4 December 2025 table column, the
pharmacist Level 2.1 and 3.4 amounts are AUD 99,336 and 128,816 per year;
the separately labelled personal upgrade 3.5 is AUD 135,130. Health
Professional 3.1 and 3.4 are AUD 111,639 and 120,057; its personal upgrade
3.5 is AUD 126,060. The technical-professional agreement's corresponding
column lists Professional Officer Class 2 amounts from AUD 102,657 to 116,592.
The table headings and clause C2.2.7's first-full-pay-period trigger are
distinct; later variations and actual payroll dates remain to be checked.
These are historical source-table values, not accepted current worker costs.
[Health-professional table, PDF page 180](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0006/2510448/ACTPS-Health-Professional-Enterprise-Agreement-2023-2026.pdf#page=180)
· [Pharmacist table, PDF page 189](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0006/2510448/ACTPS-Health-Professional-Enterprise-Agreement-2023-2026.pdf#page=189)
· [Professional-officer table, PDF page 197](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0019/2382220/ACTPS-Technical-and-Other-Professionals-EA-2023-2026.pdf#page=197)

The [source records](../../reviews/workforce-act-role-sources.json) and
[three declared scopes](../../reviews/workforce-act-role-fine-scopes.json)
retain held-byte fingerprints without redistributing the source documents.
The 576-cell screen now has 365 conditional references and 211 cells without
one; all defaults remain excluded. The latter are review routes, not a count of
applicable pay rates. Other roles within the three linked cells remain open.

### Tasmanian allied-health occupations — 1 December 2026

The Department of Health's [2026–2028 employment register](https://careers.jobs.tas.gov.au/jobs/allied-health-professional-fixed-term-and-casual-employment-register-2026-2028-north-tas-australia-north-west-south-statewide)
lists pharmacists and medical scientists among its Allied Health Professional
Level 1–2 professions, across fixed-term and casual options. Its advertised
AUD 81,614–117,074 pro rata range matches AHP1-3 and AHP2-6 Qual in the
[agreement's Schedule 5 Table 1](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855133/Allied-Health-Professionals-Public-Sector-Union-Wages-Agreement-2025.pdf#page=100)
December 2025 column. The upper amount is the separately labelled qualified
point, not a default for all Level 2 employees.

The same table's December 2026 column lists AUD 84,887 and 121,410 at those
points. Clause 7.1 makes the increase effective from the first full pay period
commencing on or after 1 December 2026. The register's displayed range must
therefore not be assumed to be the current payable rate. Verify the actual
payroll calendar, appointment, qualification, employment basis, any casual
loading and later instruments before pricing. The agreement and employer
register are held by hash; direct agreement retrieval on 1 December returned
HTTP 403, so the previously held, hash-verified edition was reused.

The [source records](../../reviews/workforce-tas-role-sources.json) and
[two occupational targets](../../reviews/workforce-tas-role-fine-scopes.json)
share the same two source identities. The screen now has 367 cells with a
conditional reference and 209 without one; all 576 remain excluded from
default costing. These links do not exhaust either broad cell.

### ANU clinical psychologist source case — 2 December 2026

The [ANU advertisement](https://jobs.anu.edu.au/jobs/ehealth-clinical-psychologist-canberra-act-act-australia)
identifies a fixed-term, 0.2 FTE eHealth clinical psychologist position at
ANUO8 (Specialist). The [agreement](https://services.anu.edu.au/files/2024-03/ANU%20Enterprise%20Agreement%202023-2026%20Approved.pdf)
Schedule 3.1 lists the advertised AUD 124,392 and 133,017 full-time-equivalent
endpoints at steps 1 and 2 in its 18 June 2026 column. Clause 22.3 specifies a
first-full-pay-period boundary. The actual appointment, pay point, applicable
instrument, payroll period and any later changes require verification. The
advertised 17.5% superannuation and the retained agreement's 17% clause 25.1
are distinct evidence; do not silently select either for an individual.

The [held source records](../../reviews/workforce-anu-psychology-sources.json)
and [conditional scope](../../reviews/workforce-anu-psychology-fine-scopes.json)
add a specific reference for ACT allied health in research/academic employment.
The screen now has 368 of 576 targets with a conditional reference and 208
without; all remain excluded from default costing. A synthetic step-one annual
quantity example remains salary-only and does not establish an appointment.
A nine-batch cross-review incorporates this scope and the previously recorded
ACT and Tasmanian cases: 27 declared scopes, 33 links to 19 broad cells, 30
source IDs and 23 distinct held fingerprints. These are review artefacts,
not a census or accepted worker rates.

### South Australian and WA allied-health sources — 2 December 2026

The [held SA agreement](https://www.sahealth.sa.gov.au/wps/wcm/connect/7bf26112-eada-4777-a5b1-cdde7a344c41/Allied%2BHealth%2BProfessionals%2C%2BAssistants%2Band%2BPsychologists%2BEnterprise%2BAgreement%2B2025.pdf?MOD=AJPERES)
identifies occupational therapists, dental therapists, pharmacists and allied-health
assistants. Its approval undertaking creates an AHA2 increment 3 floor only for
certain assistants whose award classification would be OS1 or OS2 increments 1–2.
Schedule 2.2 gives AHA1.1 AUD 52,382 and AHA2.3 AUD 67,979 for the first full pay
period on or after 1 May 2026. The [WA employer salary page](https://www.wacountry.health.wa.gov.au/Our-workforce/Work-with-us/Allied-health-and-health-science-careers/Salaries-and-benefits---Allied-Health-Professionals)
and [career page](https://www.wacountry.health.wa.gov.au/Our-workforce/Work-with-us/Allied-health-and-health-science-careers)
provide a separate WACHS physiotherapy reference. Actual appointment, award
coverage, equivalence, classification, relevant pay period and later changes remain
unresolved. The [source records](../../reviews/workforce-sa-wa-allied-sources.json)
and [fine scopes](../../reviews/workforce-sa-wa-allied-fine-scopes.json) add four
first references: 372 of 576 broad cells now have a conditional reference and 204
have only a route or exclusion; every broad default remains excluded. Ten reviewed
batches contain 32 scopes, 38 links to 24 broad cells, 33 source IDs and 26 held
fingerprints. Those counts do not establish applicable real-world rates.

### WA PACTS specified-callings source — 2 December 2026

The [registered 2024 PACTS agreement](https://fsfhg.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Salaried-officers/WA-HEALTH-SYSTEM---HSUWA---PACTS-INDUSTRIAL-AGREEMENT-2024.pdf)
replaced its 2022 predecessor and commenced on registration, 19 March 2025.
Clause 21.5(a) names dentists, pharmacists and medical scientists who meet
its qualification and covered-employment conditions. Clause 21.5(b) and
Schedule 2 distinguish increment and salary references; clause 21.2 qualifies
retrospective entitlement. Other dental agreements can apply. The held source
record and three [fine scopes](../../reviews/workforce-sa-wa-allied-fine-scopes.json)
add conditional references for WA public dental, pharmacy and health science;
actual appointment and pay point remain unknown. The screen now has 375 of 576
broad cells with a conditional reference and 201 with a route or exclusion;
all broad default costing remains excluded. Ten reviewed batches contain 35
scopes, 41 links to 27 broad cells, 34 source IDs and 27 held fingerprints.

### NT allied-health recruitment source — 2 December 2026

The held [NT Health allied-health recruitment register](https://jobs.nt.gov.au/Home/JobDetails?rtfId=360251)
names pharmacists and dental or oral-health therapists for potential
Professional 1–3 appointments. The [source record](../../reviews/workforce-nt-allied-sources.json)
and [fine scopes](../../reviews/workforce-nt-allied-fine-scopes.json) add two
conditional references. Selection, pay point, employment basis, governing
agreement, dates and roster remain unresolved for an actual worker. The screen
now has 377 of 576 broad cells with a conditional reference and 199 with a
route or exclusion; every broad default remains excluded. Eleven reviewed
batches contain 37 scopes, 43 links to 29 broad cells, 35 source IDs and 28
held fingerprints. Expired vacancy pages with removed details are not held
as evidence of their earlier content.

### Tasmanian health role sources — 2 December 2026

Five held Department of Health recruitment pages identify conditional scopes for
oral-health therapists, dental assistants, administrative assistants, TasEquip
asset maintenance officers and intensive-care paramedics. The [source records](../../reviews/workforce-tas-role-sources.json)
and [fine scopes](../../reviews/workforce-tas-role-fine-scopes.json) retain the
advertised roles and classifications. An advertisement does not establish an
individual appointment, actual pay point, operative agreement or payroll period;
its stated range is not an accepted current rate. The oral-health page says
"No. 2 of 2025"; its relationship to the separately held 2025 allied-health
agreement remains unresolved. The screen now has 382 of 576
broad cells with a conditional reference and 194 with a route or exclusion; every
broad default remains excluded. Eleven reviewed batches contain 42 scopes, 48
links to 34 broad cells, 40 source IDs and 33 held fingerprints.

### NSW public health sources — 2 December 2026

The held [dental-officer award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-dental-officers.pdf),
[HSU salary attachment](https://www.health.nsw.gov.au/careers/conditions/Documents/health-services-union-attachments/hsu-pay-rates-2026.pdf)
and [paramedic award](https://lpab.nsw.gov.au/content/dam/dcj/ctsd/irc/documents/current-awards/008---nsw-ambulance-paramedics-state-award/20260805-008-AIRC-C10190.pdf)
support three conditional [fine scopes](../../reviews/workforce-nsw-public-fine-scopes.json)
for a dental officer, hospital assistant and paramedic. The paramedic award
excludes employees located in the County of Yancowinna. The salary attachment
and paramedic award use first-full-pay-period triggers; actual payroll dates,
eligibility, appointment and pay point remain unverified. The screen now has
388 of 576 broad cells with a conditional reference and 188 with a route or
exclusion; all broad default costing remains excluded. Thirteen reviewed batches
contain 48 scopes, 54 links to 40 broad cells, 47 source IDs and 40 held
fingerprints.

### Victorian public role references — 2 December 2026

The [fine-scope batch](../../reviews/workforce-vic-public-role-fine-scopes.json)
links three employer advertisements to public allied-health, paramedic and
Aboriginal-health screening targets. Monash Health advertised a Grade 2
occupational therapist; Ambulance Victoria advertised a triage practitioner
with a paramedic pathway and named AVEA 2024. The Alfred Health Aboriginal
mental-health trainee advertisement closed in 2025 and is historical only.
The employer's annual report separately describes AVEA 2024's commencement.
The advertisements do not establish appointments, individual pay points or
complete instrument chains. The historical trainee's current employer and
instrument remain unconfirmed. All broad default prices remain excluded.

### Victorian dental and pharmacy references — 2 December 2026

The [Victorian source batch](../../reviews/workforce-vic-public-role-sources.json)
adds three held editions for Wodonga dental assisting, Bendigo hospital
pharmacy and MA000157. The Wodonga description identifies Grade 2 and an
agreement family with no confirmed operative edition. Bendigo's advertisement
gives its own SW5–SX5 range. The separate MA000157 fine scope requires
state-reference public-sector employer status and an applicable classification
under clauses 3 and 4. No industrial instrument is assigned to the Bendigo
scope on that basis. All broad default prices remain excluded.

The screen now has 390 of 576 broad cells with a conditional reference and
186 with a route or exclusion. The thirteen batches contain 51 fine scopes,
57 links to 42 broad cells, 50 source IDs and 43 held fingerprints.

### NT Health administrative reference — 2 December 2026

The [two NT Health vacancies](../../reviews/workforce-costing-scope-20261130.md#nt-health-administrative-appointments)
match both AO3 and SAO2 base salary endpoints to the held Schedule 11 table.
The scopes retain advertised employment basis and classification. The
operative appointment, pay point and payroll period remain open. This adds
one conditional public-sector reference, bringing the screen to 391 of 576
with a narrow reference and 185 with a source route or exclusion. The
fourteen reviewed batches now contain 53 fine scopes, 59 links to 43 broad
cells, 53 source IDs and 46 held fingerprints.

### Broader public-sector references — 2 December 2026

This batch qualifies 13 held editions and adds 15 fine scopes across six
jurisdictions. The decision register now has 404 of 576 broad targets with a
conditional source reference, including 91 of 96 public targets. The other
172 targets retain a source route or exclusion. The 15 reviewed batches have
68 fine scopes, 74 links to 56 broad cells, 66 source identities and 59 held
fingerprints.

The five public gaps are Tasmanian research appointments and the NT ambulance,
pathology, technical-assistant and operational-support streams. The WA
hospital transport and ambulance-duty provisions cover distinct support roles.
The NT retrieval role and the historical Monash research description retain
their discrepant recruitment fields. Confirm the actual appointment and
instrument for every priced case. Both historical Victorian study gaps stay
open. [Scope review](../../reviews/workforce-costing-scope-20261130.md#public-hospital-ambulance-and-research-appointments--2-december-2026)

### Public screening checkpoint — 2 December 2026

The five residual public cells now have narrow references. Three use held NT
instrument or employment evidence, one uses a historical Territory Pathology
position description and one identifies a Tasmanian Department of Health
Project/Research Nurse. The screen has 409 of 576 broad cells with a conditional
reference and 167 with a route or exclusion. All 96 public cells have a
conditional reference. The 15 reviewed batches contain 73 fine scopes,
79 links to 61 broad cells, 71 source identities and 63 held fingerprints.
Detailed employment bases, governing editions, dates, rates and individual
eligibility remain case-specific. Both historical Victorian wage gaps remain
open. [Scope review](../../reviews/workforce-costing-scope-20261130.md)

## Victorian scientist reconciliation — 6 November 2026

The [source reconciliation](../../reviews/victorian-scientist-source-reconciliation-20261106.md)
traces the workbook's 2017–2021 source note and historical salary endpoints to a
retained VHIA circular. They support RX1–RZ7 while the workbook grade label says
RX4–RZ7; author intent, employer and actual applicability remain unresolved.

## Phase 1: Executable source and gap registers

- [x] Task: Write focused failing register-contract tests before implementation.
  - [x] Cover stable identity, duplicate/variation relationships, missing title/
    source bytes, pattern-only references and conflicting identifiers.
  - [x] Cover holding, authority and applicability as separate axes; a successful
    download must not automatically become verified applicability.
  - [x] Cover date provenance, unknown dates, nominal expiry versus continuing
    operation, retrieval hash changes and auditable status transitions.
- [x] Task: Implement the bounded register and validation interface.
  - [x] Use existing Pydantic/Polars contracts and portable JSON/tabular manifests;
    do not introduce a database/cloud framework or duplicate extraction schemas.
  - [x] Preserve original map labels and code corrections with exact source
    citations, and import the legacy-row/region inventory losslessly.
  - [x] Add owner/priority/next-action/dependency fields and explicit failed,
    restricted, unknown, conflicted and reasoned-not-applicable dispositions.
- [x] Task: Verify register integrity and gap reports.
  - [x] Match the 576 reviewed decisions to the original screening targets.
    Preserve all 102 scoped references and require a reason and required
    evidence for every default-costing exclusion.
  - [x] Account for all 69 historical entries and 25 source-row references.
    Preserve patterns and range endpoints as recorded in the map.
  - [x] Verify jurisdiction/profession/sector totals and drill-down to instrument
    chains without counting the same instrument repeatedly as new acquisition.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Review exact affected tests and inspect sample accepted/rejected records;
    record full-gate evidence at the coherent source-code milestone.

The [installed follow-up report](../../reviews/workforce-package-qualification-20261202.md#source-gap-follow-up)
adds owner roles, priorities, next actions and linked evidence to the
reviewed registers. The regression rejected the missing CLI mode before
implementation. The package check accounted for all 576 broad decisions,
153 declared scopes, 152 source editions, 69 historical entries and 25
workbook source-row references. It compared the existing coverage output
byte for byte and checked the held fingerprints separately from source
identities. The open appointment and acquisition outcomes remain in their
source phases.

### Source identity checkpoint — 2 December 2026

Ten regressions exposed blank source metadata, a padded identifier, and
case-ambiguous IDs in a standalone registry. The checks now reject those
inputs at source intake and at registry assembly. The existing tests cover
conflicting cross-batch records and supersession, distinctly scoped IDs for
identical source bytes, and rejection when held bytes or a title are missing.

The installed Python 3.15.2 wheel reproduced the coverage and follow-up
reports and the successor candidate exactly. The report retains all 69
historical references, including three unresolved filename patterns or
ranges. Fifty-two focused tests passed. Remaining acquisition and
applicability requirements stay in their source phases.
[Source registry tests](../../../tests/test_source_registry.py) ·
[Installed qualification](../../reviews/workforce-package-qualification-20261202.md#source-identity-checkpoint)

### Cross-batch source reconciliation — 1 December 2026

The six explicitly selected fine-scope batches contain 21 declared targets and
27 links to 13 broad screening cells. Their combined registries retain 19 source
IDs, including 12 distinct held-byte fingerprints and seven referenced-only
records. Every declared target still has at least one unknown dimension; the
linked broad cells remain excluded from default costing. These counts are not a
census, acquisition count, accepted eligibility or evidence that the 13 cells
are fully expanded. The two historical Victorian source inputs remain unresolved.

`review_fine_scope_batches` reconciles shared identities and links, records batch
provenance, rejects conflicting records and exposes source supersession chains.
Held records with identical hashes remain distinct scoped source IDs. The focused
portfolio tests exercise the six recorded batches and synthetic shared, conflicting
and superseding sources. The complete instrument-chain review across all 576
screening cells and final phase gate remain open.

### Historical reference reconciliation — 30 November 2026

The frozen inventory reproduced all 69 document tokens and their 57 exact
source-map lines from `b486e6d`. Three pattern or range records retained
their original tokens. All 69 retained their original referenced-only
and unresolved dispositions, including the five entries with an earlier
official identifier check.
[Historical candidate inventory](../../reviews/source-candidate-register-20261106.json)

### NSW historical source counterparts — 4 December 2026

NSW Health supplied official counterparts for two 2022 bulletin filenames, a
related policy directive, a 2015 determination and a 2022 award varied in 2023.
The two bulletins and policy are rescinded; the determination and varied award's
current status is unverified. The salary bulletin concerns
Staff Specialists; the other concerns their training, education and study leave
funding, rather than a general salary increase. The policy governs that leave,
rather than recognition of prior service as the earlier map stated. The original
historical files' byte identities and applicability remain unresolved. The held
salary table
corroborates the already recorded Staff Specialist 1 versus Senior endpoint
and its conflict with the workbook's SS1–SS5 label. It also identifies the
workbook's 17.4% attraction-and-retention-labelled value as matching a special
allowance, while the $38,000 development value matches a Level 1 TESL funding
entitlement. Neither match establishes an actual payment or appointment.
Seven additional same-named NSW files are later 2023–2025 award editions;
they remain separate from the historical copies and 2022 rates. The Public
Hospital Medical Officers PDF has retained qpdf linearization warnings.
The held TESL bulletin and policy are also linked to the three 2022 staff
specialist review scopes and a separately typed funding candidate. The salary
grade is distinct from private-practice Level 1; these links do not establish
eligibility or enable a default price.
[Source and workbook comparison](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md#nsw-health-source-counterparts--4-december-2026)

The scope loader now retains the historical workbook addresses alongside
each reviewed decision. Deduplicating the addresses yields all 25
workforce rows in the installed reconciliation of the original workbook.
The NSW administration row retains its address at `Labour - Prices!D18`
with a blank source label. Each employer, grade and date still requires
its own evidence before admission into an accepted costing release.

### Publication dates on held issuer copies — 4 December 2026

Five issuer PDFs matched the hashes already held for six scoped source
records. Their cover pages state publication on 20 January 2026 for NSW
bulletin `IB2026_006`, 16 June 2014 for `IB2014_036`, and 10 August 2023,
9 May 2024 and 2 April 2026 for the three ACT gazettes. The gazette dates
are publication dates, not the earlier week-beginning dates. The 2014
bulletin's held copy notes an addition on 28 July 2014; the original-edition
bytes are not established. The two records for `IB2026_006` retain their
separate clinical-academic and staff-specialist scopes and one source hash.

The records retain their 2026 retrieval timestamps and unresolved
applicability. Three focused portfolio checks passed on Python 3.15.2,
including rejection of cutoffs before publication or capture. These dates
do not establish an individual appointment, a payroll period or the
operative date of a condition; all broad default prices remain excluded.

## Phase 2: Historical source recovery and five-state public baseline

### NSW standalone historical award captures — 4 December 2026

The source register now retains three Internet Archive counterparts of named
NSW Health award URLs: the 2022 Health Professional and Medical Salaries and
Administrative Staff awards, and the 2021 Health Professionals award. The
retrieved PDFs match their archive catalogue payload digests. Sampled scope,
pay-period and salary table pages were visually checked against the existing
gazette comparison. The 2022 salary and administration figures agree with the
previously qualified gazette references. Capture dates, retrieval times and
SHA-256 fingerprints remain distinct from the later 2023–2025 counterparts.
The original study-file byte identities and individual applicability remain
unresolved. [Source comparison](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md#archived-standalone-award-editions--4-december-2026)

The focused follow-up test, Ruff and strict typing passed on Python 3.15.2.
The installed provider reproduced the updated follow-up report byte for byte;
all 576 broad decisions and every other report field were unchanged apart from
the register fingerprint and the three added counterpart records. The source
archive contains the updated register and test, but no captured PDF or workbook.

Five further captures add the 2022 Health Employees, Technical, Hospital
Scientists and Staff Specialists awards and the 2021 Public Hospital Medical
Officers award. Their catalogue digests, SHA-256 fingerprints and sampled pages
were checked. The technical endpoints, scientist ordinary-hours clause and
specialist salary table agree with the earlier gazette comparisons. A 2023
capture of the specialist PDF prints 2022 rates; the capture date alone does
not establish which rates applied later. These remain archived counterparts,
with the original study copies, appointments and reuse rights unresolved.
[Source comparison](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md#archived-standalone-award-editions--4-december-2026)

The focused follow-up test, Ruff and strict typing passed on Python 3.15.2.
The installed provider's follow-up retained all 576 broad decisions and other
fields; only the register fingerprint and five counterpart records changed.
The source archive contains the updated register and test, without the captured
PDFs or a workbook.

### National award archive references — 4 December 2026

Three archived Fair Work award-viewer pages provide related 2022 references:
the Health Professionals and Support Services Award 2020 includes amendments
through 15 July 2022; the Medical Practitioners Award 2020 through 17 October
2022; and the Nurses Award 2020 through 11 July 2022. Each captured HTML
payload matches its archive catalogue SHA-1 digest; the register also records
its SHA-256, capture date and retrieval time. The same Medical Practitioners
reference is linked to the two differently formatted MA000031 filenames, and
the same health-professionals reference to two source-map entries. The names
and codes confirm the existing MA000031/MA000034 label reversals.

The two historical health-professionals entries name a 2010 award; these 2020
consolidations are related references, not recovered copies of those files.
The original PDF/DOCX bytes, appointment and employer applicability, relevant
pay-period boundary and reuse rights remain unresolved. A capture date does
not prove the full instrument chain or current rates. The source register
retains the original labels and unresolved dispositions.
[MA000027 capture](https://web.archive.org/web/20221021013853id_/https://awardviewer.fwo.gov.au/award/show/MA000027)
· [MA000031 capture](https://web.archive.org/web/20221021034427id_/https://awardviewer.fwo.gov.au/award/show/MA000031)
· [MA000034 capture](https://web.archive.org/web/20221007190242id_/https://awardviewer.fwo.gov.au/award/show/MA000034)

The focused follow-up regression, Ruff and strict typing passed on Python
3.15.2. A previously qualified installed provider reproduced the updated
follow-up from the extracted source archive byte for byte. The report retains
all 576 broad default exclusions; apart from the register fingerprint, the
only changes are the five related-reference records. The archive contains
the source metadata and test, but no captured pages, PDFs or workbooks.

### 2022 national-award wage determinations — 4 December 2026

Three Fair Work Commission determinations dated 28 June 2022 amend the
national Health Professionals and Support Services, Medical Practitioners
and Nurses awards. Direct issuer retrieval returned HTTP 403. Retained
Internet Archive copies captured on 16 November 2022 match their catalogue
payload digests. Each determination states the 1 July 2022 operation and
the first full pay-period trigger for an individual employee.
[PR740705](https://web.archive.org/web/20221116035124id_/https://www.fwc.gov.au/documents/awardsandorders/html/pr740705.htm)
· [PR740712](https://web.archive.org/web/20221116035423id_/https://www.fwc.gov.au/documents/awardsandorders/html/pr740712.htm)
· [PR740715](https://web.archive.org/web/20221116035544id_/https://www.fwc.gov.au/documents/awardsandorders/html/pr740715.htm)

Twenty-five ordinary minimum wage tables match the retained award-viewer
consolidations above row for row, including classification headings and
the printed amounts. These are related issuer materials, not independent
proof of an appointment, a complete variation chain or the original
study files. The source pages and derived rows remain private pending
reuse-rights review. The [costing handoff](../workforce-conditions-costing-v2_20261106/plan.md#historical-national-award-wage-candidates--4-december-2026)
records the candidate extraction and its limits.

- [~] Task: Recover the original instrument editions and supporting schedules.
  - [x] Distinguish [eight held historical sources](../../reviews/workforce-historical-super-sources.json)
    for column J. Verify both general rates and quarterly caps, the
    Queensland transition, the prior-year top-up target and the later
    recurring rate. The comparison registry is separate from the wage
    inventory. All employer and scheme assignments remain open.
  - [x] [Reconcile the historical and successor general superannuation cap windows](#general-cap-evidence--19-december-2026).
  - [x] [Verify the prior-year target and separate it from recurring contributions](#queensland-adjustment-evidence--19-december-2026).
  - [x] [Trace Queensland period salary and the alternative member rates](#queensland-period-salary-evidence--19-december-2026).
  - [x] [Reconcile later Queensland employer labels with four historical schedule entries](#queensland-employer-rows--19-december-2026).
  - [x] [Verify the accumulation and device rules for R8, R14 and R20](#development-balances--19-december-2026).
  - [x] [Check Queensland specialist grades and WA private practice choices](#specialist-pay-sources--19-december-2026).
  - [x] [Compare NT telephone and Second Roster columns with the retained clauses](#nt-advice-and-second-roster-evidence--19-december-2026).
  - [x] [Check ANU professional casual minimums against the loaded recruitment rate](#anu-professional-engagement-evidence--19-december-2026).
  - [x] [Reconcile the C42 calculation with its exact HPDO3 category and date](#dated-queensland-allowance-evidence--19-december-2026).
  - [x] Link the [September 2021 medical award](https://www.qirc.qld.gov.au/sites/default/files/medical_officers_010921.pdf#page=20)
    and the two medical agreements to the [three staff specialist comparisons](../../reviews/qld-eb11-workbook-reconciliation-20261106.md#staff-specialist-pay-points-and-award-floors).
    The inventory now holds 277 source records and 272 distinct fingerprints.
    Keep the two L18 streams separate and the historical L27 label unresolved.
  - [x] Verify [HPDO3 clause 64](https://www.qirc.qld.gov.au/sites/default/files/2020_cb55.pdf#page=25)
    and the [HPDO4 replacement date](https://www.qirc.qld.gov.au/sites/default/files/2023-06/2023_cb43.pdf#page=2).
    The prior agreement operated from 18 August 2020. Its nominal expiry
    was 16 October 2022 and it terminated on 26 May 2023. The registered
    sequence now accounts for 276 sources across 271 held fingerprints.
    Eligibility and the original C42 category remain unresolved.
  - [x] Verify the two Queensland medical officer agreement editions for
    development payments. On 17 December 2026 the QIRC certificate and
    reprint confirmed the 2 June 2023 changeover. Both documents are in
    the [source registry](../../reviews/workforce-public-sector-sources.json).
    The 275 records represent 270 distinct held fingerprints. Appointment
    coverage and any retrospective adjustment remain open.
  - [~] Resolve VIC HPA/MSEBA, grade/reference conflicts and employer-specific
    MCRI bioinformatics applicability; preserve historical/current editions.
  - [~] Resolve SA technical/ASO/PO/scientist/medical sources. The signed
    2022 medical agreement, award clauses and two conditional casual salary
    schedules are linked to a dated replay. The original workbook
    calculation and other source and appointment evidence remain open.
    [SA medical comparison](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#casual-consultant-costing-and-the-workbook-salary-comparison)
    - [x] [Check scientist certificate costs and the prior qualification exclusion](#scientist-certificate-evidence--19-december-2026).
    - [x] [Verify scientist meal allowances and holiday roster conditions](#scientist-meal-and-holiday-evidence--19-december-2026).
    - [x] [Check scientist shifts and weekend and holiday breaks](#scientist-duty-evidence--19-december-2026).
    - [x] [Check part-time salary, agreement and the two daily thresholds](#scientist-part-time-evidence--19-december-2026).
    - [x] [Review the scientist recall and recovery clauses together](#scientist-recall-evidence--19-december-2026).
    - [x] [Check the scientist award overtime clauses and MS1 maximum](#scientist-overtime-evidence--19-december-2026).
    - [x] [Verify the SA pegged salary rule against the dated tables](#sa-salary-protection--19-december-2026).
    - [x] [Check four dated columns across the six SA tables](#south-australian-pay-points--19-december-2026).
  - [~] Resolve NSW administration's blank award and the technician/scientist/
    specialist classification and determination chains. Five historical
    references and a dated installed replay bind the administration and
    specialist columns. The original workbook source and appointments remain
    open. [NSW replay](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md#installed-administration-and-specialist-replay)
  - [~] Resolve QLD HP versus general-employees attribution, pay streams and
    medical grades. The 2022 reprints and exact pricing replay qualify the
    candidate table values for all five Queensland rows. The appointment,
    stream, grade and ordinary-hours evidence remains open.
    [Queensland replay](../../reviews/qld-eb11-workbook-reconciliation-20261106.md#installed-2022-column-replay)
  - [~] Resolve WA salaried-officer editions/grades, PACTS/HSU and medical
    agreements, arrangements and supplementary rules.
- [~] Task: Qualify each source chain and exact applicable scope.
  - [ ] Retrieve primary instruments, approval/commencement evidence, variations
    and wage schedules through supported official routes; retain byte hashes,
    retrieval/access history, terms and source lineage privately.
  - [x] Resolve the national award identifier reversals and national awards
    filed under state headings. The five historical references keep their
    original filenames, headings and labels. Fair Work identifies the three
    national awards by code. The original mapped copies still need recovery;
    the related 2022 captures above do not establish their identity.
    [HPSS MA000027](https://awards.fairwork.gov.au/MA000027.html)
    · [Medical Practitioners MA000031](https://awards.fairwork.gov.au/MA000031.html)
    · [Nurses MA000034](https://awards.fairwork.gov.au/MA000034.html)
  - [~] Record instrument-specific eligibility. Inherited GHA QLD allowance and
    WA Arrangement A evidence cannot be treated as universal role entitlements.
    - [x] Check the QLD R22–R25 and WA R32 eligibility questions against
      the retained HPDO3 and [registered WA text](../../../docs/condition_release_history.md#registered-wa-agreement-and-queensland-role-checks).
      The November GHA public evidence and role review retained identical
      PDF bytes for both instruments. The workbook hashes differed. Only
      the five role and jurisdiction labels, allowance inputs and paired
      salary endpoints were reconciled against the role review. The WA
      comparison also checked K32 against both editions. The study copy,
      appointments, categories, elections and pay dates remain unverified.
  - [x] Hand the first frozen verified batch to the extraction track; retain
    unresolved items as explicit gaps and do not wait for nationwide completion
    before delivering a genuinely qualified subset.
    The installed successor handoff for
    [PR #477](https://github.com/edithatogo/microcosting_healthworkforce/pull/477)
    verified 40 metadata hashes and carried 192 source records, 287 finer scopes
    and three source-qualified research references. It retained all 576
    default-price exclusions and the previous workbook crosswalk fingerprint.
    The data release SHA-256 is
    `d89a08669ba446281a4ecc0895dc244d29e0ff586d2f5ed1f218f6d2ce3f263c`.
- [ ] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [ ] Inspect document identity/pages and sampled cited clauses; verify hashes,
    applicability evidence and historical/current separation, not merely URLs.

The [dated NSW cost-basis comparison](../../reviews/workforce-package-qualification-20261202.md#workbook-and-dated-cost-basis)
matched seven of ten salary endpoints at the selected table amounts and
traced the other three to the selected pay-period column or grade. Two
declared hospital scientist scenarios used a source-verified ordinary-hours
basis. The workbook's original worker classification, source intent and
applicable pay period still require evidence.

The [WA salaried-officer comparison](../../reviews/workforce-package-qualification-20261202.md#western-australian-salaried-officer-cost-basis)
links the corrected 2020 edition, the registered 2022 edition and the
2024 successor. Four historical scopes cover workbook rows 28–31. The
eight amounts match selected wage columns. The lab technician grade,
scientist valuation date, administration increment and bioinformatics
stream still require appointment evidence. The updated handoff has 149
fine scopes, 161 links, 147 source IDs and 139 held fingerprints. The
480 conditional broad references and all 576 default-cost exclusions are
retained.

The [Victorian salary qualification](../../reviews/workforce-package-qualification-20261202.md#victorian-historical-salary-schedules)
links three dated agreements to the five workbook rows and compares all
ten endpoints. Four amounts match selected schedule entries. The shared
record also covers all 50 endpoints across the original study workbook.
The original Victorian employers, grades and pay periods remain open,
including the MCRI schedule and classification.

The WA Commission links `wah020.pdf` to the WA Health System medical
practitioners agreement registered on 13 January 2017 under PSAAG 5/2016.
Clause 6 says it takes effect on registration and continues if a
replacement is delayed. Its nominal expiry was 30 September 2019 and the
Commission records cancellation on 2 September 2022. Clause 3 excludes
clinical academics covered by a separate agreement and senior executives.
The historical register retains the original filename and unidentified
label. The coverage register records the official 93-page copy and its
hash. The archived copy, original appointment and later wage basis remain
unresolved. [Commission register](https://www.wairc.wa.gov.au/resources/agreements?id=WAH020)
· [Registration order and agreement](https://downloads.wairc.wa.gov.au/agreements/wah020.pdf)

The [WA pathologist comparison](../../reviews/workforce-package-qualification-20261202.md#wa-pathologist-arrangement-a-salary-and-development-allowance)
links the 2016, 2022 and 2024 medical practitioner agreements. The 2022
order, registered text and March 2024 variation have separate fingerprints.
The installed source archive links all three to HIST-063, preserving the
unknown historical file identity. The handoff verified 47 metadata hashes,
278 source records, 273 held fingerprints, 431 narrower scopes and 660
links. The study appointment, pay point and private practice basis remain
open.

The [five-state historical wage batch](../../reviews/workforce-package-qualification-20261202.md#five-state-historical-salary-references)
freezes 67 published salary references in one candidate. The November 2022 NSW
Gazette supplies dated technical and scientific wage tables. Original appointments,
eligibility and actual pay periods still require evidence for the individual rows.

### Primary agreement terms — 3 December 2026

Three held source editions now record their registration or approval dates and
nominal terms separately. The SA nursing tribunal order states that the
agreement comes into force on 1 December 2022; clause 1.5.1 states effect from
1 October 2022. The nominal expiry is 31 July 2025. Retrospective treatment and
later pay remain for review. [Order and agreement](https://www.agd.sa.gov.au/industrial-relations/current-agreements/Nursing-midwifery-EA-2022.pdf#page=1)

The WA medical agreement was registered on 28 November 2024 and names
2 September 2027 as its expiry; it continues until a new agreement is made.
The WA nursing agreement was registered on 19 February 2025 and names
11 October 2027 as its expiry; it continues until replaced. [Medical order and
clause 6](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf#page=7)
· [Nursing order and clause 5](https://www.breastscreen.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Nurses-Registered-and-Enrolled-Mental-Health/WA-Health-ANF-Agreement-2024.pdf#page=11)

These dates do not establish an actual appointment, pay point, payroll period
or later source coverage. Applicability remains unresolved and no exclusive
end date or verified-through date is inferred from nominal expiry.

### Victorian agreement terms — 4 December 2026

The Victorian allied health agreement was approved on 11 November 2022 and
operated from 18 November, with nominal expiry on 28 February 2026. Its clause
6 continues operation after nominal expiry in accordance with the Act.
[Decision](https://www.fwc.gov.au/documents/agreements/approved/ae518146.pdf#page=2)
· [clause 6](https://www.fwc.gov.au/documents/agreements/approved/ae518146.pdf#page=14)

The Victorian public nursing and midwifery agreement was approved on
8 November 2024 and operated from 15 November, with nominal expiry on
30 April 2028. Clause 7 continues it until replaced.
[Decision](https://westernhealth.org.au/sites/default/files/2025-08/Approved%20Nurses%20and%20Midwives%20Agreement%202024-2028.pdf#page=2)
· [clause 7](https://westernhealth.org.au/sites/default/files/2025-08/Approved%20Nurses%20and%20Midwives%20Agreement%202024-2028.pdf#page=16)

These dates do not identify the original Victorian study appointment or prove
any individual worker's coverage, pay point, payroll period or later source
coverage. Neither nominal expiry is an exclusive end date.

## Phase 3: Missing jurisdictions and broader public-sector workforce

### Queensland nursing agreement and private wage intake — 3 December 2026

The source registry also identifies the held September 2025 nursing CUA FAQ
and the ABS quarterly index workbook by SHA-256. These are an employer guide
and a statistical series, respectively, not verified employment coverage.
The [conditional comparison](../workforce-conditions-costing-v2_20261106/plan.md#conditional-cpi-uplift-comparison--3-december-2026)
checks the guide's worked examples and keeps quarterly and monthly measures
distinct. Source files remain private; individual eligibility and applicable
rates require separate review.

The held [EB12 certified agreement](https://www.qirc.qld.gov.au/sites/default/files/2025-10/2025_cb126.pdf)
is now linked alongside the nursing award to the existing conditional Grade 5
scope. Its hash is recorded in the source registry; the agreement and the
derived wage grid remain private. The Commission's
[copyright statement](https://www.qirc.qld.gov.au/copyright) restricts
redistribution. Direct CLI retrieval of Queensland Health's later wage page
returned HTTP 403; no later adjusted table is claimed as held.
The agreement was certified on 29 October 2025 and operates from certification;
its salary schedule has administrative effect from 1 April 2025. Those dates
remain distinct from source capture and any individual backpay decision.

Schedule 1's four printed dates produced 384 candidate records and 768 exact
amounts, with ordinary and casual hourly columns kept separate. An independent
PDF-layout extraction checked each amount against its row and unit; sampled
pages were also visually inspected. The December 2027 Grade 6 Band 1 pay-point
renumbering and the new Grade 5 point are explicit. These are the certified
table's unadjusted figures, not an accepted current wage: the agreement's CPI
adjustment, award comparison, classification, appointment and any retrospective
entitlement remain separate review inputs. The 2027 columns are prospective.

The installed private CSV importer binds each candidate to a held source hash
and writes the existing candidate format. It does not establish transcription
correctness or worker coverage. The source and fine-scope metadata remain
unresolved, and the raw instrument and extracted values are not distributed.
The Python 3.15.2 wheel reproduced the private candidate byte for byte outside
the checkout. An installed successor run combined it with the national wage
candidate in a private extracted source root while retaining both input hashes.
An explicitly fictional comparison passed one selected unadjusted fortnight
column through the existing quote calculator exactly; it is not a current
payroll rate or an individual entitlement.
Twenty-three focused importer, source-portfolio and successor tests passed.

### Queensland professional-development grid — 3 December 2026

The source candidate retains all nine amounts in HPDO4 clause 6.2.1 and the
corresponding C42 table. The held agreement and policy hashes matched their
reviewed editions, and all nine amounts matched both source tables. The 2022
column predates certification and is comparison-only until its operative
authority is resolved. The 2023 category C annual basis has a published worked
example. The other eight annual bases retain the declared shared-table
interpretation and need applicable case review.
[Candidate](../../reviews/workforce-qld-hpdo-development-source-rates.json)
· [Source review](../../reviews/qld-hpdo-current-chain-20261107.md#declared-annual-unit-interpretation-for-the-shared-pda-table)


- [~] Task: Acquire ACT, NT and TAS public-sector instrument chains.
  - [x] Compare the [NT nursing dates](#payroll-calendar-comparison--17-december-2026)
    across three possible fortnight cycles. Preserve the separate fixed
    dates and keep the actual payroll anchor and successor approval open.
  - NT nursing and midwifery: the [OCPE copy of FWC approval 2023 FWCA 2406](https://ocpe.nt.gov.au/__data/assets/pdf_file/0003/1262595/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF)
    identifies AG2023/2310, operation from 9 August 2023, nominal expiry on
    9 August 2026 and an attached employer undertaking that forms part of the
    agreement. The indexed decision was readable, but direct retrieval returned
    HTTP 403. The [FWC register](https://www.fwc.gov.au/documents/agreements/resources/agreements2023.pdf)
    links the matter to instrument AE520978 and decision reference PR764853. The
    FWC approved-agreement PDF route also returned HTTP 403. The private [held-source batch](../../reviews/nt-tas-held-source-batch-20261107.md)
    includes the complete NT nursing PDF. Clause 19 separates retrospective
    salary effects from approval and uses first-full-pay-period triggers for
    2023–2025. Clause 39 separates ordinary full-time rostering from school RN
    averaging. Overtime triggers also differ by employment basis. Resolve
    appointment, roster and pay calendar before admitting conditions.
  - On 3 December 2026 the OCPE current-agreement index still linked to the
    approved 2022–2026 agreement, AE520978. The 1 December bulletin schedules
    the proposed 2026–2030 agreement's ballot to open on 9 December. It ties
    the proposed backpay to the first full pay period beginning on or after
    9 August 2026, subject to an affirmative vote and Fair Work Commission
    approval. Check the approval, final instrument and applicable payroll
    calendar before using any successor rates.
    [OCPE current agreement index](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreements-current)
    · [OCPE 1 December bulletin](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreement-negotiations/ntps-nurses-and-midwives-enterprise-agreement/bulletin-8)
  - NT Health’s casual medical retrieval scope now links the advertised
    classification to the approved agreement AE534347. The two salary
    columns and the selected casual minimum are recorded with a fictional
    costing replay. [NT medical source qualification](../../reviews/workforce-package-qualification-20261202.md#nt-medical-retrieval-salary-and-casual-minimum)
  - [ ] Include health/medical/nursing and general professional/technical/support
    streams, with employer and classification mappings.
  - [ ] Distinguish agreement approval, conditions commencement, wage-effective
    and first-full-pay-period dates, including retrospective pay/backpay evidence.
- [~] Task: Fill profession and employment-basis gaps across all eight jurisdictions.
  - [x] Check the [state and district calendar](../../reviews/workforce-qas-holiday-sources.json)
    for ordinary QAS work from 1 September through 1 December 2026. On
    17 December the review verified five held files against the installed
    source distribution. Queensland's statewide table gives 5 October.
    Gazette volume 400 p. 235 and volume 401 pp. 133, 237 and 548 establish
    the ten district selections, including Jericho, the Northern Peninsula
    Area and Aramac. The live show index had a future modification date.
    Only the gazettes supply the district dates. Duty location, prior
    payment, roster and leave status require individual review.
  - [x] Bind [QAS qualified ACP roster cases](../../../docs/unit_quote_cli.md#queensland-ambulance-ordinary-fortnights)
    to the held agreement, September 2026 award and updated Schedule 1.
    On 17 December 2026 all three PDF fingerprints matched. Each of the
    seven private Level 2 Band 2 fortnight prices matched its printed cell
    and passed a separate synthetic comparison in the installed package.
    The example release remains at Increment 1. Employment type, work
    pattern and operative end date remain unresolved for real appointments.
    No screening decision or factual scope changed.
  - [x] Record at least one conditional scope reference in all 96 broad public
    cells across the eight jurisdictions and 12 profession families. See the
    Public screening checkpoint above.
  - [ ] Cover nursing/midwifery, allied health, dental/pharmacy, ambulance/paramedic,
    Aboriginal and Torres Strait Islander health, science/technical/assistant,
    administrative/managerial, operational/support and research-related roles
    with case-specific employer, classification and dated instrument evidence.
  - [ ] Enumerate actual occupational/classification targets within families and
    identify separate awards, agreements, policies and wage schedules as needed.
    - [x] [Link all specialist grades and both WA arrangements to source review](#specialist-review-targets--19-december-2026).
    - [x] [Link all 15 weekly pharmacy rows in MA000157](#victorian-pharmacy-table--19-december-2026).
    - [x] [Identify the student and intern pharmacy references](#pharmacy-training-references--19-december-2026).
  - [ ] Record permanent/part-time/casual, trainee, executive, on-call/visiting and
    other relevant employment bases; do not imply every cell is applicable.
- [x] Task: Deliver verified public-sector batches with remaining-gap receipts.
  - [x] Reconcile all declared public targets to verified coverage, reasoned
    exclusion or a genuine unresolved gap; keep unresolved tasks open.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Review each jurisdiction/family scope and frozen extraction handoff;
    report source availability separately from costing-model acceptance.

### Public file and extraction review — 18 December 2026

At `aa961cd` each jurisdiction had 12 public family decisions. The 96 cells
link to 205 distinct targets through 212 links, including three historical
study targets. The columns count cells by how many linked files matched
their registered fingerprints, including earlier editions.

| Jurisdiction | All | Some | None |
| --- | ---: | ---: | ---: |
| ACT | 12 | 0 | 0 |
| NSW | 12 | 0 | 0 |
| NT | 6 | 4 | 2 |
| QLD | 8 | 4 | 0 |
| SA | 11 | 0 | 1 |
| TAS | 6 | 4 | 2 |
| VIC | 6 | 0 | 6 |
| WA | 12 | 0 | 0 |
| Total | 73 | 12 | 11 |

Use `broad_scopes[].file_check.unmatched_sources` for the exact missing
editions. No supplied file matched the medical or pharmacy cells in NT,
the research cell in SA, dental or research in TAS, or six Victorian cells
covering allied health, pharmacy, ambulance, Aboriginal and Torres Strait
Islander health, operational support and research.

The installed costing export changed its source inventory and release
fingerprint. All other costing data, the workbook crosswalk and file checks
matched the preceding export. The selected set covered 4,396 wages and 209
allowances with all 99 files matched. Across all 4,543 wages and 251
allowances, NT agreement AE534347 still lacks its original file for 147
wages and 42 allowances. The broader file checks correctly returned status
1. Matching bytes alone cannot establish the applicable classification,
employment basis or payroll date.

### Earlier public salary batches

The [ACT and NSW salary scope batch](../../reviews/workforce-package-qualification-20261202.md#act-and-nsw-public-salary-scopes)
adds 18 classification links across 17 public-sector cells. Seventy-eight of
96 public cells now have a declared fine scope, including all 24 ACT and NSW
cells. The source register retains unresolved appointment, pay-period and
instrument-chain evidence for these salary references.

The [remaining public salary scopes](../../reviews/workforce-package-qualification-20261202.md#remaining-public-salary-scopes)
link the other 18 cells across the NT, Queensland, South Australia, Tasmania,
Victoria and Western Australia. All 96 public cells now have at least one
declared fine scope. The linked documents and the follow-up report give each
target a traceable source and a concrete disposition. Appointment evidence,
later instruments, employment bases and rule extraction remain open where
the references do not establish them.

## Phase 4: Private, not-for-profit, research, agency and contracted services

- [~] Task: Enumerate employer/industry-specific coverage and source routes.
  - [ ] Identify relevant national awards, enterprise agreements, employer
    schedules and appropriately authorised contract templates, rather than
    assigning one public instrument to an entire private profession.
  - [x] Separate employee entitlements from agency charging/service fees and
    contracted-service terms. Record relevant tax and on-cost questions as gaps.
    The [follow-up report](../../../docs/source_candidate_links.md#employee-pay-agency-charges-and-provider-fees)
    separates 96 on-hire screening cases from 96 contracted-service screening
    cases. All 113 service-only scopes now request provider evidence. All
    96 shared award scopes retain the employment review and a separate
    agency charge check. Four focused tests passed, including a mixed
    employment and service case. Installed replay from the source archive
    verified 47 input hashes and an unchanged candidate handoff across
    431 fine scopes and 660 links. All 576 default prices remain excluded.
    Actual invoices, tax treatment and employer on-costs need case evidence.
- [~] Task: Acquire and verify later-sector batches.
  - [ ] Preserve access/reuse restrictions; do not solicit confidential individual
    contracts, send messages or acquire new permissions/subscriptions by default.
  - [ ] Reconcile employer/occupation/industrial-system applicability and dated
    variations; retain unavailable or restricted records without inventing values.
  - [ ] Hand each qualified subset to extraction with immutable source identity.
- [ ] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [ ] Inspect source rights, applicability, gaps and unchanged private bindings;
    retain an honest batch/track status if the declared scope remains incomplete.

The original [national award scope batch](../../reviews/workforce-package-qualification-20261202.md#national-award-scope-links)
links all 96 cells in each of private employment, not-for-profit employment
and agency/on-hire employment. Eight held awards supply 12 named
classification references, reused through the jurisdiction-specific fine
scopes. The two higher-education awards also cover the conditional role
references in the remaining 22 research cells. Each of the 480 conditional
targets now has a fine-scope link. Each retains its screening decision and
the employer, appointment and pay-period evidence still required. On-hire cases also
need the placement, governing agency instrument and any applicable order.
Employer agreements and contracted-service prices still require their
own review.

### Published provider tariffs — 3 December 2026

The contracted-services batch links eight DVA community nursing scopes
and one NSW dental voucher scope. Both use the installed unit-quote CLI
with supplied service quantities, the exact fee edition and the applicable
valuation date. The DVA example values one approved NL03 claim from each
edition at AUD 475.05 in total. The NSW example values one approved general
care voucher examination at AUD 61.61. Both examples exclude GST.
[Sources and exact examples](../../../docs/unit_quote_cli.md#contracted-service-fees)

The candidate handoff covers 489 of 576 broad cells with a conditional
reference. The remaining 87 contracted-service cells still need an
applicable service arrangement or a supported disposition. The price for an
actual service requires its governing provider terms, eligibility, item and
date. All 576 default costs remain excluded.
[Coverage review](../../reviews/workforce-costing-scope-20261130.md#contracted-community-nursing-and-dental-services--3-december-2026)

The extracted source archive supplied the source handoff and both fixtures.
Its 104 runtime modules matched the previously qualified installed wheel byte
for byte. That wheel reproduced both exact totals outside the checkout on
Python 3.15.2 using the archive inputs.

### DVA treatment and ambulance — 3 December 2026

A single DVA source batch adds 56 conditional links, of which 55 are first
references. Eleven held sources support it. The five synthetic cases use the
same unit-quote entry point as the earlier nursing and NSW dental examples.
The Aboriginal and Torres Strait Islander health item 10950 needs the payable
DVA rate for the actual case. The eight named ambulance providers each need
their own applicable fee terms.
[Source and example details](../../../docs/unit_quote_cli.md#dva-treatment-fees)

This checkpoint covered 544 of 576 broad targets with a conditional
reference. It left 32 service scopes for the contracted support batch below.
Every default cost was excluded.
[Current coverage review](../../reviews/workforce-costing-scope-20261130.md#dva-treatment-and-ambulance--3-december-2026)

Forty-four focused source tests passed on Python 3.15.2. All eleven registry
hashes match the held sources. The source archive supplied the handoff and the
five examples. A previously qualified wheel with the same 104 runtime modules
priced all five exactly outside the checkout.

### DVA payable item qualification — 3 December 2026

The current November XML and workbook support published prices for supervised
items 10987 and 10997 and a separately eligible general practice access
payment. The coordinated-care table supplies four priced enrolment and
completed-period items. Sixteen narrower links identify the supervised and
coordinated-care services across the eight jurisdictions. The vendor check
retains missing DVA-price fields for 10950 and 81300 and the historical file's
date-label discrepancy. Applicable ambulance agreement tariffs are still open.
[Payable item evidence and replay](../../../docs/unit_quote_cli.md#dva-supervised-follow-up-access-payments-and-coordinated-care)

### Contracted support services and research — 3 December 2026

Six held publications support 32 conditional links across the eight
jurisdictions. The scopes cover assistive equipment repairs, contracted
project coordination, domestic assistance and commissioned health research.
All 576 broad targets now have a narrow reference and a follow-up route.
All 576 defaults are excluded. Actual prices still need applicable
supplier terms, approval and valuation dates, including the unpriced DVA
health and ambulance cases above.

The Support at Home administration example reconciles the published
AUD 562.80 equipment bundle, its AUD 56.28 cap and the same agreed charge
in the existing reimbursement ledger. The price remains case-specific.
[Sources and exact replay](../../reviews/workforce-costing-scope-20261130.md#contracted-support-services-and-research--3-december-2026)

Forty-four focused checks passed on Python 3.15.2. The extracted source
archive produced the complete candidate handoff and supplied the fee
example. All six held fingerprints matched and the 104 runtime modules
matched a qualified wheel byte for byte. That installed wheel reproduced
the exact approved amount outside the checkout.

### Research appointment review — 2 December 2026

Nine held university sources add 12 appointment scopes. Four existing public
scopes also link to the research review through their original role and source
identities. Twelve additional research cells now have narrow references across
six jurisdictions, bringing that sector to 37 of 96 and overall coverage to
421 of 576. The 155 other cells are 59 research-appointment routes and 96
service-contract routes. The portfolio has 85 fine scopes and 95 links to 73
broad cells, with 80 source identities and 72 held fingerprints. Individual
appointments, wage-effective dates and the applicable pay editions remain open
for costing. [Research appointment review](../../reviews/workforce-costing-scope-20261130.md#research-and-university-appointments--2-december-2026)

### Research laboratory and technical support evidence — 2 December 2026

Five directly captured employer notices supply six appointment scopes, one
reference for each of five previously open research cells. The review now
counts 42 of 96 research cells and 426 of 576 overall with a narrow reference.
Fifty-four research cells require role-specific sources. All 96 purchased
service routes and all 576 default exclusions retain their prior decisions.
The portfolio has 91 fine scopes, 101 links to 78 broad cells, 85 source
identities and 77 held fingerprints.

The notices cover ACT and Queensland clinical teaching support, NSW cancer
research laboratory operations, NT laboratory research leadership and the
Victorian medical scientist clinical trials stream. The Menzies D and E
alternatives share one capture. Each source retains its own employer, stream
and scope limitations. Thirty-six focused tests passed on Python 3.15.2.
An installed wheel reproduced the scope totals using the registers from the
source distribution. The 2022 Victorian wage gaps remain open.
[Role and salary evidence](../../reviews/workforce-costing-scope-20261130.md#research-laboratories-and-health-education-support--2-december-2026)

### South Australian university appointment routes — 2 December 2026

Six held primary editions add three fine scopes for Flinders University.
The medical education and FORGE support advertisements match the Academic
Level B and HEO6 annual salary endpoints in the agreement and employer salary
table. The allied-health casual register points to activity-based Schedule 5
rates. Admission to that costing route needs an actual engagement and its
assigned duty code. The April table heading and July scheduled wage date
remain separate evidence, and the proposed successor's operative date still
needs verification for later appointments.

The screen now records 45 of 96 research references and 429 of 576 overall.
Fifty-one research routes and both historical Victorian wage inputs remain
open. All 576 default prices are excluded. The portfolio has 94 fine scopes and
104 links to 81 broad cells, with 91 source identities and 83 held fingerprints.
Forty-seven focused tests passed on Python 3.15.2. The installed scope report
reproduced the counts outside the checkout using the register files from the
source archive. All runtime files matched the previously qualified wheel.
[Appointment evidence](../../reviews/workforce-costing-scope-20261130.md#south-australian-university-appointment-routes--2-december-2026)

### Regional academic and research appointments — 2 December 2026

Eleven held primary editions add ten conditional research scopes across NSW,
SA, TAS and NT. The Sydney and Hobart paramedicine scopes share one source.
Six Flinders scopes link to the existing agreement for instrument review at
the relevant date. The NSW clinical trials nursing route retains the actual
award classification as a required input. All 576 default prices are excluded.

The candidate handoff records 55 of 96 research references and 439 of 576
overall. It reconciles 104 fine scopes and 114 links to 91 broad cells, with
102 source identities and 94 held fingerprints. Forty-one research routes
and both original Victorian wage inputs still require evidence. The 96
purchased-service routes require their own contracts.

Forty-seven affected tests passed on Python 3.15.2. The installed handoff
matched the current checkout and all 38 source archive input fingerprints.
The review confirmed exactly ten new references and all 576 default
exclusions. The installed wheel and the archive match the 100 tracked runtime
files byte for byte.
[Regional appointment evidence](../../reviews/workforce-costing-scope-20261130.md#regional-academic-and-research-appointments--2-december-2026)

### Research roles and historical trial budgeting — 2 December 2026

Seven held primary records add eight conditional references across ACT, NSW,
QLD, TAS, VIC and WA. The Griffith clinical bioinformatics reference covers
clinical translation in the health-science family. The WA historical
budgeting guide supplies both a nursing comparator and a trial operations
comparator. The original dates and missing scope dimensions are retained.

The source handoff reconciles 447 of 576 total references and 63 of 96
research cells. It contains 112 fine scopes and 122 links to 99 broad cells,
with 109 source IDs and 101 held fingerprints. All 576 default prices remain
excluded. Thirty-three research cells and both historical Victorian wage
inputs still require evidence.

Forty-seven affected tests passed on Python 3.15.2. The command from the
installed wheel reproduced the eight new references and 38 fingerprints from
the rebuilt source archive. Verification matched all 100 runtime files to the
previously qualified wheel and confirmed each of the 576 default exclusions.
[Acquisition evidence](../../reviews/workforce-costing-scope-20261130.md#research-roles-and-historical-trial-budgeting--2-december-2026)

### Clinical academic and laboratory research sources — 2 December 2026

Seven primary holdings add conditional references to seven open research
cells across VIC, SA, WA and QLD. Two paramedicine position descriptions
share one broad cell, and one Metro South medical director scope links to
both medical research and Indigenous health. UWA's conflicting work-pattern
labels leave that dimension open.

The handoff records 454 of 576 conditional references overall and 70 of 96
in research. It contains 119 fine scopes, 130 links to 106 broad cells,
116 source IDs and 108 held fingerprints. Twenty-six research cells and
the two original Victorian wage inputs still need evidence.

Eight targeted tests passed on Python 3.15.2. The installed handoff checked
all 38 source archive fingerprints and the seven changed screening decisions.
The previously qualified wheel and rebuilt archive match all 100 runtime
files. The readback retained both shared-link cases and UWA's open work pattern.
[Clinical academic and laboratory evidence](../../reviews/workforce-costing-scope-20261130.md#clinical-academic-and-laboratory-research-sources--2-december-2026)

### Clinical research and dental teaching appointments — 2 December 2026

Six held primary records add five conditional references across ACT, NSW
and SA. They cover clinical trials pharmacy, Indigenous health research
leadership, dental radiology teaching, dental hospital
clinical supervision and Lyell McEwin Hospital trial pharmacy. The pharmacist's role description and Gazette match position
P71082. The role links to the existing ACT agreement, which provides
the historical salary steps matching the notice. Actual employment terms
and pay-effective dates remain open. University and hospital publications supply
role evidence with open classification and appointment dimensions.

The register contains 459 of 576 conditional references and 75 of 96
research references, with 124 fine scopes, 135 links to 111 cells, 122
source IDs and 114 held fingerprints. All 576 broad default prices remain
excluded. Twenty-one research cells and both historical Victorian wage
inputs still require evidence.

Nine targeted tests passed under Python 3.15.2. The scope and source records
reuse the current installed source coverage handoff.
[Appointment evidence](../../reviews/workforce-costing-scope-20261130.md#clinical-research-and-dental-teaching-appointments--2-december-2026)

### Clinical education and hospital research sources — 2 December 2026

Nine newly held primary records and the existing ACT Pathology scope add ten
conditional references. The clinical education, university research and
hospital roles identify distinct costing cases. Some appointments require
separate public and university terms. The ACT general medicine description
states that its optional ANU conjoint appointment carries no university
remuneration. The Tasmanian AHP4 vacancy retains its advertised part-time
day work and links the existing agreement. The two dated wage columns and
the qualification-dependent endpoint have distinct case requirements.

The register contains 469 of 576 conditional references and 85 of 96
research references. It reconciles 133 fine scopes, 145 links to 121 cells,
131 source IDs and 123 held fingerprints. All 576 broad default prices
remain excluded. Eleven research cells, both historical Victorian wage
inputs and their individual applicability remain open.
[Source review and wage comparison](../../reviews/workforce-costing-scope-20261130.md#clinical-education-and-hospital-research-sources--2-december-2026)

### Dental education and pathology research sources — 2 December 2026

Eight held records support six further research and academic references.
Two ACT dental records retain separate scopes for the Level 2 position
description and the 2024 Level 1–2 vacancy. The Tasmanian Medical Scientist
role links its advertised 60.8-hour fortnight to the existing agreement.
The historical dental placement fee remains separate from employee pay.
Launceston and PathWest role evidence identifies research activities with
case-specific terms. The Menzies report and journal article corroborate
the NT historical dental study scope.

The register contains 475 of 576 conditional references, including 91 of
96 research references. The existing handoff reconciles 140 fine scopes,
152 links to 127 cells, 139 source IDs and 131 held fingerprints. All 576
broad defaults remain excluded. Five research cells and the two original
Victorian wage inputs remain open.
[Source review](../../reviews/workforce-costing-scope-20261130.md#dental-education-and-pathology-research-sources--2-december-2026)

### Remaining research and academic source combinations — 2 December 2026

Six held records add five conditional references, one for each remaining
combination. They cover Victorian research facility safety,
Western Australian paramedic research, Tasmanian Aboriginal health research
and laboratory technical support, and Northern Territory laboratory
operations. Each reference retains the scope of the original document.

The installed handoff reconciles 480 of 576 scoped references, including
96 of 96 research and academic combinations. The 96 genuine purchased
service combinations retain their exclusion. It records 145 fine scopes,
157 links to 132 cells, 145 source IDs and 137 distinct held fingerprints.
All 576 default prices remain excluded. The historical Victorian
lab technician and bioinformatics wage records remain open. Priced cases
still need the specific appointment, classification and dated instruments.
[Source review](../../reviews/workforce-costing-scope-20261130.md#remaining-research-and-academic-source-combinations--2-december-2026)

## Phase 5: Coverage release, documentation and terminal handoff

- [x] Task: Produce a versioned coverage release and source-to-extraction handoff.
  - [x] Generate a candidate handoff for the current screened decisions and
    declared source batches, with exact metadata input fingerprints.
  - [x] Freeze register/schema/manifest versions, applicability decisions, source
    hashes, duplicate/supersession edges and all unresolved-target dispositions.
  - [x] Publish only approved source-code/metadata documentation; source PDFs,
    restricted contracts, values and private evidence remain outside public packets.
  - [x] Update workbook/source documentation, matrix definitions and reproducible
    acquisition/recovery instructions; no automatic recurring acquisition job.
- [~] Task: Run applicable final qualification and source integration.
  - [x] [Reconcile the costing selections after adding Victorian pharmacy](#costing-file-reconciliation--19-december-2026).
  - [x] [Check the retained source files](../../../docs/source_candidate_links.md#check-the-retained-source-files)
    and trace missing editions through the declared source chains.
    On 17 December 2026 the installed Python 3.15.2 wheel checked the
    extracted archive and private inventory. It matched 231 of 273 files
    covering 233 of 278 source IDs. The 42 files absent from this inventory
    affected 44 fine scopes. No original file was replaced. Both existing
    reports matched the prior wheel byte for byte.
  - [x] Recover nine distinct registered files from public archive
    captures on 17 December 2026. The Tasmanian medical, rural medical,
    ambulance and nursing agreements and the NT nursing agreement account
    for 433 wage rows. Four Tasmanian filing documents also matched.
    Compare each capture with the archive catalogue, decompress if
    needed, then check the original PDF against its registered SHA-256.
    Two captures of one medical agreement count once. The installed
    file check now matches 240 of 273 files and 242 of 278 source IDs.
    It exits 1 because 33 files are still absent, affecting 40 fine
    scopes. The private inventory retains the individual retrievals.
  - [~] Recover the remaining editions and qualify applicability. Across
    17 published rate files the verified originals cover 1,816 of 1,963
    wage rows, including all 67 historical rows, and 3 of 47 allowance
    rows. Two NT files account for the remaining rate rows. AE534347
    covers 147 wage and 42 allowance rows. Re-issued Determination 1
    covers two allowances. The archived determination returned a missing
    capture page. Retain the extracts separately and check the registered
    originals before claiming file coverage. The two Victorian study
    appointments remain unresolved. All 576 default exclusions stand.
  - [x] Validate register/link/hash consistency and focused/full code gates, inspect
    package contents where changed, and reuse unchanged workbook/native receipts.
  - [x] Use integration preflight, whole outgoing-range privacy scans and exact-head
    Actions before any authorised merge; verify receiving main before pruning.
  - [x] Record the next owner/action for every unresolved source or applicability
    gap; track completion requires the approved target scope actually be resolved.
    The [follow-up report](../../../docs/source_candidate_links.md#review-the-remaining-source-gaps)
    records roles and actions for the declared gaps.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Supply one terminal evidence handoff with exact revision, covered denominator,
    source batches, tests, remaining blockers and private artifact locations.

The [shared technical candidate](../../reviews/workforce-package-qualification-20261202.md#shared-release-candidate-and-static-dispositions)
reproduces the reviewed source handoff from the inspected archive. The
source custodian retains the exact private artifacts and approval
conditions. The first four phases retain their individual scope and
appointment evidence requirements.

The [frozen successor candidate](../workforce-conditions-costing-v2_20261106/plan.md#frozen-successor-candidate--2-december-2026)
includes the existing coverage handoff with the same payload fingerprint.
Its installed replay verified the 38 source metadata inputs. The candidate
preserves all 576 scope decisions and the two unresolved Victorian source
records.

The [shared installed-package qualification](../../reviews/workforce-package-qualification-20261202.md#coverage-candidate-and-installed-costing)
reproduced the candidate from the archived source metadata. It records the
coverage denominator, archive checks and evidence still required for
historical and employer-specific cases. The source-only package passed
integration preflight, outgoing privacy scans and exact-head Actions before
merge. The receiving tree matched and passed all four workflows before pruning.
[Package PR](https://github.com/edithatogo/microcosting_healthworkforce/pull/452)
· [Receiving CI](https://github.com/edithatogo/microcosting_healthworkforce/actions/runs/46844903024)

### Reproducible candidate source handoff — 2 December 2026

The [installed handoff command](../../../docs/source_candidate_links.md#freeze-the-source-coverage-handoff)
uses the same 16-batch manifest as the portfolio regression. It binds all 38
metadata inputs, including the manifest, with SHA-256 and preserves the
reviewed screening decisions, source records and their missing applicability
dimensions. There are 94 declared fine scopes, 104 links, 91 source IDs and
83 distinct held fingerprints. The report is a source-to-extraction
candidate. Fifty-one research routes and the two original Victorian wage
inputs still need evidence.

Forty-seven affected tests passed on Python 3.15.2, including the existing
scope and portfolio contracts. The three portfolio tests also passed from
the extracted source archive. The installed package used those archived
metadata files and reproduced the checkout report byte for byte. A repeat
request for the same output path preserved the existing report.

## Cross-track dependencies and stop conditions

The extraction track can start raw workbook/schema work immediately. Accepted
successor parameters depend on the relevant verified source batch. Acquisition
does not approve scientific assumptions, and output parity does not verify source
applicability. A malformed response, login/interstitial, changed document hash,
missing schedule or ambiguous employer/classification is a scoped stop for that
record, not permission to bypass access controls or declare the whole batch valid.
No native workbook replay or original-parameter recalibration is required merely
to complete acquisition. Current scientific PSA blockers remain independent.

## Skill review

The installed Conductor catalog was reviewed. Its missing Firebase/GCP deployment
skills do not match this Python/source-acquisition scope. No new skill installation
or environment refresh is needed. Use existing document-reading skills when an
actual PDF/workbook extraction step begins.

## Storage interruption — 6 November 2026

Continuation was interrupted by ENOSPC while creating a rule-interaction module; pytest could not create temporary files. The incomplete untracked test was removed and no new source change or passing validation is claimed. Both data volumes remain nearly full. See [ownership](../../ownership.md) for the exact recovery boundary. Recheck writable free space before resuming.

## Additional budgeting sources — 6 November 2026

NSW and Queensland budget workbooks were located and structurally inspected as
restricted comparison sources. They do not close award or applicability gaps;
see [template discovery](../../reviews/workforce-budget-template-discovery-20261106.md).

## Held-source candidate linking — 6 November 2026

Isolated branch `codex/workforce-source-linkage`, commit `df9dcd3`, adds
validated, reasoned associations between held source editions and existing gap
targets without changing their unassessed status. Eight focused tests and Ruff
passed; focused basedpyright reported no errors on Python 3.15.2. A private run
reproduced the 576-target ACT-linked register, validated 11 links across ten
targets, and verified the hashes of all seven held source editions. The receipt
is `gap-candidate-link-validation-v1.json` alongside the private register.
Occupation, sector, employer and effective-date applicability remain separate
decisions. Outgoing Gitleaks and reviewed Presidio passed; [PR #66](https://github.com/edithatogo/microcosting_healthworkforce/pull/66)
is open with hosted checks and integration pending.

## NT and Tasmania acquisition checkpoint

The [held-source review](../../reviews/nt-tas-held-source-batch-20261107.md)
supersedes the download-failure disposition for the selected 28 PDFs.
Source holdings and candidate transcriptions are evidenced. The separate
[ACT acquisition review](../../reviews/act-public-sector-source-batch-20261106.md)
records six verified files and seven held candidates linked to ten public-sector
screening targets, including the separately acquired health-professionals
agreement. The retained nursing edition commenced on 13 August 2024.
Later variations, complete instrument chains, employer and classification
coverage, and the applicable pay period remain open.

## NT professional-health applicability checkpoint

The [professional-health source review](../../reviews/nt-professional-health-chain-20261107.md)
records candidate scope for three NT public-sector cohorts and separates
market allowance, retention and receipt-based exclusions. Approval
undertakings and operative, transition and end dates are documented.
Actual worker cohort and service history, missing instrument links and
payroll treatment remain open.

## NSW source chain reviews

The retained reviews qualify selected source chains and distinguish
candidate rates from worker-level applicability.

- [Crib-away rate chain](../../reviews/nsw-crib-away-rate-chain-20261107.md)
- [Dental source chain](../../reviews/nsw-dental-source-chain-20261107.md)
- [Hospital science chain](../../reviews/nsw-hospital-science-chain-20261107.md)
- [PTO parent chain](../../reviews/nsw-pto-parent-chain-20261107.md)
- [Skilled trades chain](../../reviews/nsw-skilled-trades-chain-20261107.md)

## Nursing, retention and delegate award evidence

- [Public nursing source chain](../../reviews/public-nursing-source-chain-20261107.md)
  records at least one held candidate for each of the eight public nursing and
  midwifery screening rows.
- [Nursing dependencies](../../reviews/nursing-dependency-chain-20261107.md)
  records subsequent source acquisitions and operative-text corrections.
- [Retention source boundary](../../reviews/retention-source-boundary-20261107.md)
  records conditional source-price parity for the NTPS retention allowance.
- [NT delegate award dependency](../../reviews/nt-delegate-award-dependency-20261107.md)
  records acquisition of the award referenced by the approval undertaking.

The review counts describe their respective matrix versions. Worker coverage,
eligibility and payroll evidence remain separate acceptance requirements.

## Queensland health practitioner and dental officer chain

The [current HPDO source review](../../reviews/qld-hpdo-current-chain-20261107.md)
and its [development policy companion](../../reviews/qld-hpdo-development-interaction-20261106.md)
record instrument and policy dependencies, dated rate comparisons and
qualification boundaries. Individual eligibility and application approvals
remain separate from the documented source chain.

## Vehicle and exemplary practice source checkpoint

For Queensland medical officer vehicle allowances, MOCA7 clause 11.33
supports a recurring payroll remuneration classification. The WorkCover
wages manual distinguishes remuneration from reimbursement. Confirm the
employer premium scope, eligible gross salary mapping for the Treasury
long-service leave levy and the applicable Commonwealth and Queensland
superannuation bases before approving a release.

For NT Aboriginal health practitioners, the Fair Work Commission register
establishes the 31 March 2026 agreement operation date. Schedule D and
clause 46 establish the fixed classification reference and payment
conditions. PR #225 verifies the generic dated quote arithmetic with
synthetic amounts. The [published approval decision and agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1604663/northern-territory-public-sector-aboriginal-health-practitioner-2025-2029-enterprise-agreement.PDF)
identify the undertaking as a term of the agreement and locate it at
Annexure A on PDF page 3. At that checkpoint the searchable text showed only
the annexure heading and the local filename search found no copy. The later
[source reference review](../../reviews/nt-ahp-reference-20261201.md) verifies
the recovered page image against agreement AE532390, approval [2026] FWCA 749
and matter AG2026/305. The undertaking concerns clause 11, not clauses 46 or
80.19. Direct official download still returned HTTP 403 from the CLI.
Actual payroll conversion remains a separate evidence gap.
Clause 80.19(d) governs the extended half-pay period and leave accrual.
Clause 80.19(h) separately limits counted service to the full-pay equivalent.
Keep these quantities separate from the monetary allowance calculation.

## NT Aboriginal health practitioner reference — 1 December 2026

The recovered 125-page official-download copy and published tables support one
narrow public-sector reference for AHP2 and AHP3 exemplary-practice annual
allowances on 13 August 2026. The source copy is hash-pinned and remains private;
the public review records the source, page locations, scope, and a synthetic
replay. At this checkpoint, the [coverage register](../../reviews/workforce-costing-scope-20261130.csv)
had 113 narrower references among 576 decisions. Default costing remains
excluded. Appointment, entitlement, later variation and payroll conversion
evidence are still required for a real case.

## Candidate workforce weighting sources

The [2021 Census occupation dictionary](https://www.abs.gov.au/census/guide-census-data/census-dictionary/2021/variables-topic/income-and-work/occupation-occp)
uses ANZSCO 2013 v1.3. Candidate matches for three workbook roles are
Medical Laboratory Scientist (234611), Medical Laboratory Technician
(311213) and Pathologist (253915). Administrative and bioinformatics
staff still need service-specific role definitions.

Cross-tabulate by workplace state or territory and main-job industry.
Compare all-industry counts with separate hospital (8401) and pathology
and diagnostic imaging (8520) strata. Retain unknown and imputed
workplace geography separately. These industry codes do not identify
hospital laboratory departments or isolate pathology from imaging.

The pathology workforce review provides a senior-scientist FTE
benchmark. Its Fellow counts describe a narrower population in
headcount. An accepted replacement series still requires a matched
extract, a common denominator and coverage of all five roles.

The public Working Population Profile uses broader occupation groups.
The September 2026 ABS data-item list identifies TableBuilder Basic
Employment, Income & Education as the route for six-digit occupation,
industry, workplace geography and the workplace imputation flag. Basic
provides hours bands. Pro lists a separate hours worked field. A native
export must still verify industry class selection and suppression before
these data can support replacement weights.

Source screening now rejects whitespace-only lead identities, titles and
locators. Five focused screening tests passed. Lead validation preserves
the distinction between discovery and assessed applicability.

Appendix A of the [Queensland Treasury scheme guidelines](https://www.treasury.qld.gov.au/files/Long-Service-Leave-Central-Scheme-Guidelines-2.pdf)
confirms one remittance per agency or pay-office code per quarter and
requires the remittance information at least one day before the EFT.
The twelfth working day is the receipt deadline. Keep the information
submission, actual EFT and calculated receipt deadline separate. Appendix A
does not specify which local holidays or office closures count as working
days, so retain the applicable pay-office calendar as an explicit input.

Queensland publishes separate [statewide](https://www.qld.gov.au/recreation/travel/holidays/public),
[show](https://www.qld.gov.au/recreation/travel/holidays/show) and
[special holiday](https://www.qld.gov.au/recreation/travel/holidays/special)
calendars. The show and special holiday schedules identify local areas.
Use those sources to build a candidate calendar for the confirmed pay-office
location. The worker location alone cannot establish the calendar used by
the office or scheme administrator. The office mapping and closure treatment
remain unverified.

The [SA overtime review](../../reviews/sa-scientist-overtime-capability-20261106.md#2026-agreement-interaction)
now records the 2026 agreement clause 15 and Medical Physicist appendix
relationships. The ceiling remains conditional on worker and award scope.

## NT nursing pay-date discrepancy

The [OCPE nursing salary table](https://ocpe.nt.gov.au/employment-terms-and-conditions/rates-of-pay/nurses-and-midwives)
labels its rates effective 19 August 2025. In the approved agreement,
[Schedule 3 Table 1](https://ocpe.nt.gov.au/media/documents/nt-public-sector-employment-information-about-ntps-employment/information-about-ntps-employment/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF#page=114)
labels its annual salary columns 22 August 2023, 20 August 2024 and
19 August 2025. Its notes derive the ordinary hourly rate from fortnightly
pay divided by 76. Preserve the annual and hourly bases separately.

The attached [salary-date undertaking](https://ocpe.nt.gov.au/media/documents/nt-public-sector-employment-information-about-ntps-employment/information-about-ntps-employment/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF#page=120)
instead labels those columns 17 August 2023, 15 August 2024 and 14 August
2025. It reproduces the wider annual classification table, including Nurse 2;
it is not limited to undergraduates. A separate undertaking on PDF page 122
clarifies registered undergraduate nursing and midwifery rates. The approval
decision states an attached undertaking forms a term of the agreement. Clause
19 uses a first-full-pay-period trigger. Reconcile the undertaking, rate page,
any later instrument and the applicable payroll calendar before accepting a
dated pay-point release; the available sources alone do not identify the
actual payroll date for a particular appointment.

Both annual tables list Nurse 2 points 2.2 and 2.7 at AUD 85,008 and
106,722 in their respective 2025 columns, as does the OCPE rate page. The
[scope register](../../reviews/workforce-costing-scope-20261130.md) records
these as an unresolved-date source reference, not an accepted cost. At that
checkpoint it had 118 scoped references across 576 broad decisions; 458 had no
scoped reference and every broad default remained excluded. The earlier 117/459
checkpoint below records the previous state.

The [26 November 2026 bargaining bulletin](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreement-negotiations/ntps-nurses-and-midwives-enterprise-agreement/bulletin-7)
describes a replacement agreement as an offer. Its current Nurse 2 point 2.1
amount is AUD 81,479, while the agreement tables and OCPE rate page show
AUD 80,665. Do not select either as a verified current rate until the
difference, applicable instrument and appointment have been resolved.

The [26 October 2026 bargaining bulletin](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreement-negotiations/ntps-nurses-and-midwives-enterprise-agreement/bulletin-5)
records ongoing negotiations after the August offer lacked endorsement
from the bargaining representatives. The official search on 8 November
located no replacement approval. The [OCPE current-agreements page](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreements-current)
still links the 2022–2026 nursing agreement, as checked on 1 December.
Keep the held edition as a reference and record later operability as
unresolved pending a dated Commission register check. Nominal expiry alone
does not establish a replacement or a termination.

### Payroll calendar comparison — 17 December 2026

The [held wage candidates](../../reviews/workforce-held-public-wage-source-rates.json)
contain 168 NT nursing rows. Keep all 42 fixed 2022 dates separate.
For 2023–25, four undergraduate rows per year have calendar dates in the
[separate undertaking](https://ocpe.nt.gov.au/__data/assets/pdf_file/0003/1262595/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF#page=122).
The remaining 38 per year use the first full pay period starting on or
after 9 August. All 114 retain both conflicting column labels.

Apply that trigger to three fictional, uninterrupted fourteen-day cycles
at Darwin midnight. Each starts one fortnight before its first displayed
boundary. The installed resolver produced the following dates.

| Calendar hypothesis | August 2023 | August 2024 | August 2025 |
| --- | ---: | ---: | ---: |
| Thursday cycle matching the salary undertaking | 17 | 15 | 14 |
| Other Thursday cycle | 10 | 22 | 21 |
| Tuesday cycle matching Schedule 3 | 22 | 20 | 19 |

The [OCPE general conditions](https://ocpe.nt.gov.au/employment-terms-and-conditions/general-employment-conditions)
describe fortnightly pay from Thursday to Wednesday. That favours the
undertaking dates over the Tuesday labels but cannot choose between the
two Thursday cycles for a particular nursing appointment. Verify one
actual payroll boundary, continuity, applicable instrument and employer
before using a date. Do not infer a cash settlement date.

Comparing the [26 November offer's current column](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreement-negotiations/ntps-nurses-and-midwives-enterprise-agreement/bulletin-7)
with the 2025 agreement amounts for Nurse 2.1–2.8 and 3.1 gives eight
matches. The sole difference is AUD 814 at 2.1. The offer's AUD 81,479
also appears at Nurse 1.6 in the agreement. That coincidence does not
explain the discrepancy. [Bulletin 13](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreement-negotiations/ntps-nurses-and-midwives-enterprise-agreement/bulletin-13)
sets the ballot deadline at 10 am on 17 December. A ballot result and
Commission approval remain unverified. The public index and bulletins
were readable in search results. Direct requests returned HTTP 403.
No proposal or calendar was added to accepted costing.

### Budget template applicability

The [structural review](../../reviews/workforce-budget-template-discovery-20261106.md)
already covers the three Queensland SharePoint leads and the NSW calculator.
The repeated title search corroborates discovery. Use the two later Queensland
examples to compare calculation categories and seek template-owner confirmation
of edition, scope and reuse rights. Keep the 2018 workbook as historical
context. Verify employer, classification and effective dates against the
governing instrument before applying any condition.

## Tasmanian rural medical recall references — 2 December 2026

The [dated recall qualification](../../reviews/workforce-package-qualification-20261202.md#tasmanian-rural-medical-recall)
registers the held rural medical agreement and decision T15339 under one
Tasmanian public medical scope. The portfolio now has 153 fine scopes and
165 links, with 480 conditional references and all 576 default exclusions.
The covered appointment, employer approval and first full pay period are
fixture assumptions. An applicable worker and combined repeat-call payment
still need dated employer evidence.

## Tasmanian public nursing salary references — 1 December 2026

The held [2023 agreement](https://www.tic.tas.gov.au/__data/assets/pdf_file/0011/738866/Nurses-and-Midwives-Tasmanian-State-Service-Agreement-2023.pdf#page=22)
lists Grade 3 Year 1 at AUD 80,524 and Year 9 at AUD 102,295 in Schedule 1's
base salary column for the first full pay period commencing on or after
1 December 2025. The separate one-off low-income payments must not be added
to that column as base salary. The [filing decision](https://www.tic.tas.gov.au/__data/assets/pdf_file/0012/738867/2023-TASIC-66-T15086-of-2023-Filing-of-the-Nurses-and-Midwives-Tasmanian-State-Service-Agreement-2023.pdf)
confirms the trigger and the agreement's 1 July 2023 commencement and
30 June 2026 nominal expiry. A [Department of Health register](https://careers.jobs.tas.gov.au/jobs/acute-sub-acute-registered-nurse-registered-midwife-employment-register-statewide-tas-australia)
describes its Grade 3–4 advertised range as annual and pro rata.

The held agreement has SHA-256
`8e8a4670b1648ab03994ea016f8d6f91229ea29005e765bda6f782466f609363`;
the relevant scanned table is on PDF pages 22–23. The
[current negotiations page](https://www.tas.gov.au/tss-negotiations) lists
the 2026 nursing proposal as an offer and labels its salary table indicative.
Its later columns are not qualified as operative rates. The trigger alone does
not identify a payroll commencement date; nominal expiry does not establish
termination or a replacement. Verify the actual employer, appointment,
classification, instrument chain, pay calendar and relevant conditions
before accepting a price. This is a source reference, not an individual
entitlement or a complete employment cost.

At that checkpoint the [scope register](../../reviews/workforce-costing-scope-20261130.md)
recorded 119 scoped references across 576 broad decisions; 457 had no scoped
reference, and all broad defaults remained excluded.

## National nursing source references — 1 December 2026

Clause 15.1(c)(i) of the [Nurses Award](https://awards.fairwork.gov.au/MA000034.html)
lists the non-aged-care registered nurse Level 1 pay point 1 minimum as AUD
1,219.50 per week and AUD 32.09 per hour; point 8 and thereafter is AUD
1,465.50 per week and AUD 38.57 per hour. The 2026 variation applies from the
first full pay period starting on or after 1 July 2026. The retained source HTML
was captured on 1 December and has SHA-256
`7f8a0c3732106698bdb60d7f0586c71396d135c8ffc90a00c3f487f6100cc18f`.
These source amounts are not complete employment costs. Keep the published
weekly and hourly columns distinct rather than deriving either from the other.

The same narrow source is linked to sixteen private and not-for-profit
jurisdiction/profession/sector targets. This is one source reused across those
targets, not sixteen separate acquisitions or evidence of sixteen applicable
employers. All broad defaults remain excluded. Confirm the employer's industrial
system, applicable instrument, classification, work and pay period first;
WA requires a system determination. Aged-care employees have separate rates and
transition rules, and some settings and nursing-assistant work are excluded.
At that checkpoint the register had 135 targets with scoped references and
441 without one.

The [Dapane example](../../../docs/dapane_consumer.md#bounded-source-release)
is limited to an assumed NSW employer and a hypothetical 30 November pay-period
start. Its source-selected weekly and hourly prices are alternatives, not costs
to add together. It does not assert actual worker eligibility or payroll.
Three focused cases passed on Python 3.15.2 using the previously qualified
native Dapane wheel. For a synthetic 45-minute activity, the Workforce static
and dated paths and Dapane agree on the exact AUD 9627/400, rounded to 24.07.
This validates the bounded arithmetic and source transport, not applicability
or a fully loaded employment cost.

## Three national award references — 1 December 2026

The [scope review](../../reviews/workforce-costing-scope-20261130.md) now links
three published adult ordinary-rate references to 48 private and not-for-profit
targets: a community pharmacist in MA000012, an Ambulance Officer Year 1 in
MA000098, and a Generalist Health Worker Grade 3 Level 1 in MA000115. These are
three source acquisitions reused across targets, not findings that any particular
employer or worker is covered. The register has 183 targets with scoped
references and 393 without one; every broad default remains excluded.

The held 1 December HTML captures have these SHA-256 values:

| Award | Capture SHA-256 |
| --- | --- |
| [MA000012](https://awards.fairwork.gov.au/MA000012.html) | `9a5583e5ca26dd82d84f755c876b28e990e8e89185bc4811d48f4dd043cd0656` |
| [MA000098](https://awards.fairwork.gov.au/MA000098.html) | `735977f04fca8f627b06af6ca67e346647a7534c32a7ee4b95f2848497d28269` |
| [MA000115](https://awards.fairwork.gov.au/MA000115.html) | `981cb77551533a465a1c26bee2f160f1ba57a9081f5f309ec5056ba8a164c3f0` |

The selected tables were independently parsed from those bytes. Using an
assumed covered NSW employer and a hypothetical pay-period start on
30 November, a 45-minute ordinary activity gave exact costs of AUD 6261/200,
5169/200 and 2457/100 respectively. Workforce's unit-quote path and the
installed Dapane evaluator agreed for each case. This demonstrates source
transport and arithmetic, not individual entitlement, payroll or a fully
loaded labour cost. Employer system, instrument precedence, classification,
pay period and additional conditions still require review.

### Portable award examples — 1 December 2026

The three previously checked source rows are available as separate
[hypothetical releases](../../../docs/dapane_consumer.md#bounded-source-release).
Each carries its source fingerprint, clause and an assumed NSW employer and
30 November pay-period start. Weekly and hourly amounts remain separate
alternatives, bounded to that example date. Six focused cases passed on Python
3.15.2: three checked both published units and the date boundary, and three
replayed a 45-minute hourly quantity through the installed Dapane consumer.
These examples do not establish real appointments, eligibility or fully
loaded employment costs; all broad default exclusions remain unchanged.

### Medical and higher-education academic references — 1 December 2026

The [Medical Practitioners Award](https://awards.fairwork.gov.au/MA000031.html)
clause 16.1(b) lists resident medical practitioner pay point 1 as AUD 70,529
annually, AUD 1,356.33 weekly and AUD 35.69 hourly. Clause 12.2 defines the
classification; clauses 4.1–4.4 limit the covered settings and address
on-hire and exclusions. The [Higher Education Academic Staff Award](https://awards.fairwork.gov.au/MA000006.html)
clause 16.1 lists Level A step 6 as AUD 81,432 annually and AUD 41.08 hourly.
Its coverage is limited to the defined higher education industry and
classifications; its step-6 footnote and Schedule A require case-specific
review. Both cited 2026 variations apply from the first full pay period
starting on or after 1 July 2026.

The privately retained official HTML copies captured on 1 December have
SHA-256 `b7ee62dba68cd5a8d0715dc6f83373cf92c78eadfee20c9a09670e44d2a5a5fd`
for MA000031 and `d123e035d1bbbdbc4b50cde489b8703c802341faa3d3a56801df78b8233a9aca`
for MA000006. Fifty-six conditional register links reuse those two references;
55 targets gain their first scoped reference, while the prior Victorian MCRI
reference is preserved. At that checkpoint the register had 238 of 576 targets
with a scoped reference and 338 without one. Actual employer, instrument,
classification, pay period and on-hire order remain unverified, and every
broad default remains excluded.

The two source rows also have bounded hypothetical unit-quote releases. For
a 45-minute ordinary activity at the separately published hourly rates,
Workforce and Dapane agree on exact totals of AUD 10707/400 and AUD 3081/100.
The academic annual price remains a separate valuation unit; a fractional
annual quantity does not establish a real employment interval. Eleven focused
register and example cases passed on Python 3.15.2. These examples assume
coverage and do not establish an individual entitlement or fully loaded cost.

### Higher-education general-staff reference — 1 December 2026

The [Higher Education General Staff Award](https://awards.fairwork.gov.au/MA000007.html)
clause 17.1 lists HEW 5.1 at AUD 66,928.49 per year, AUD 35.02 per hour for
PACCT staff and AUD 33.87 per hour for other staff. Its hourly columns use
36.75 and 38 weekly hours respectively. The selected variation applies from
the first full pay period starting on or after 1 July 2026. Clauses 4.1–4.5
and Schedule A limit coverage and require classification and staff-category
review.

The complete official HTML capture retained privately has SHA-256
`84060de9f839df44e470bd08db81c3c539389aa836b8c3a379ab210b5ff17d86`.
Ninety-six conditional register links reuse this one reference; 46 targets
gain their first reference. At that checkpoint the register had 284 of 576
targets with a narrow reference and 292 without one. No broad default price
was accepted.
Two hypothetical releases keep the hourly categories separate. For a
45-minute ordinary activity, Workforce and Dapane agree on exact totals of
AUD 5253/200 and AUD 10161/400. Eighteen focused cases passed on Python 3.15.2.
The examples do not establish an actual appointment or fully loaded cost.

Review identified that earlier hypothetical national-award examples exported
the real published source as source-verified even though the employer and pay
period were assumed. All eight hypothetical examples now mark the selected
scenario synthetic, so Dapane exports it as synthetic and unvalidated while
retaining the actual award URL and source fingerprint. The quote model's
required verified applicability applies only to the constructed scenario.
Earlier artifacts retain their original hashes; revised examples require
re-export and a new pin.

## Source identity validation — 1 December 2026

Screening previously accepted padded or blank target identities and incomplete
discovery scopes; case-only variants could count as separate targets. Target
construction now rejects blank or padded identities. Screening, candidate
linking and review loading reject case-only duplicate targets. Discovery leads
require a canonical ID, jurisdiction, sector and nonempty, distinct profession
families. Original spelling and exact matching remain unchanged, and an explicit
`unknown` category is still permitted. Existing malformed inputs require
reconciliation; no scope is inferred from a label.

All 12 focused source-gap tests passed on Python 3.15.2, including the existing
576-target register. An installed wheel outside the checkout loaded the same
register and rejected malformed identities. This protects the denominator and
lead linkage; it does not establish source applicability or complete the
coverage track.

## Queensland Health HP3 pay point 2 — 29 November 2026

- [x] Qualify one adjacent published hourly reference and replay it against HP3.1.
  [HP3.2 source release](../../../examples/dapane/qld-hp3p2-release.json)

The 1 September 2026 table lists HP3.1 at AUD 3,501 per fortnight and
46.0658 per hour, and HP3.2 at AUD 3,700 per fortnight and 48.6842 per hour.
The example uses the published four-decimal hourly reference under note 3.
The source digest identifies the held 29 November rendered table extract.
[Queensland Health wage table](https://www.health.qld.gov.au/hrpolicies/wage-rates/health-practitioners#table36083)

The award reprint operative 1 September 2026 corroborates both fortnightly
amounts in clause 12.3(a) and the 38-hour weekly average and 76-hour work
cycle of up to 14 days in clause 15.1(a)–(b). The Commission delivered the
State Wage Case ruling on 4 September with effect from 1 September.
HPDO4 clause 1.7 links the agreement and award. Clause 2.2.4 preserves the
award floor. The 17 October 2024 Schedule 1 amounts for these pay points
are AUD 3,319.70 and AUD 3,519.20 per fortnight.
[Award reprint](https://www.qirc.qld.gov.au/sites/default/files/2026-09/health_practitioners_010926.pdf)
· [2026 State Wage Case](https://www.qirc.qld.gov.au/sites/default/files/2026-09/2026_b59_b60_declaration_0.pdf)
· [HPDO4 reprint](https://www.qirc.qld.gov.au/sites/default/files/2024-11/2023_cb43_reprint_230924.pdf)

The synthetic activity covers 09:00–09:45 Brisbane time on 13 November
2026. The 29 November knowledge cutoff admits both source editions.
HP3.2's exclusive verification horizon is 30 November. The example
covers the base-pay reference for a declared pay point and duration.

| Pay point | Static and dated exact AUD | Dapane rounded AUD |
| --- | ---: | ---: |
| HP3.1 | 690987/20000 | 34.55 |
| HP3.2 | 730263/20000 | 36.51 |

Four replay cases passed from clean Workforce and native Dapane wheel
installs outside the checkout on Python 3.15.2. The local `make all` gate
passed with 1,094 tests and four optional native-consumer skips.
[Reproducible replay](../../../tests/test_qld_hp3_replay.py)

## MA000027 rate-date correction and private table intake — 3 December 2026

The held award consolidation has SHA-256
`0a35755a0bd01020ff71218b29a7c10e6240a4b4cccfd53d0ae3c6967b5dff74`.
Its clause 17 and AQF health-professional structure were substituted by
PR814029 from the first full pay period on or after 1 October 2026. The
previous physiotherapist candidate incorrectly used a July trigger and the
support-services 1,824-hour progression clause. Its corrected identity and
the limits of the prior replay are recorded in the
[package qualification](../../reviews/workforce-package-qualification-20261202.md#published-wage-candidates-and-installed-handoff).
The employee's payroll calendar, professional experience, classification and
any retained minimum remain separate review inputs.
The earlier 540 Schedule C quote artifacts were bounded to the observed
30 November 2026 day; they did not use the incorrect July trigger.
The installed highest-quote calculator also compared two fictional one-hour
transition scenarios under Schedule J.4.3: an assumed translated AUD 34.44
rate against retained rates of AUD 34.66 and AUD 32.09 selected AUD 34.66
and AUD 34.44 respectively. Both remained analyst-assumption scenarios; no
individual's eligibility or translation was inferred.

The existing private CSV importer was used with the held source to prepare
45 candidate rows and 90 printed weekly/hourly amounts from the nine adult
ordinary-rate tables in clauses 16.2(a)–(c), 17.1(a)–(e) and 17.2. Two table
parsers agreed on the cells. Twenty-one support-services rows retain the
1 July 2026 first-full-period trigger; 24 health-professional rows retain
the 1 October trigger. Dental and pathology transition rows also retain the
source's published 31 December table boundary. Every resulting unit quote
remained unaccepted in the illustrative replay. These rows do not cover junior
or apprentice rates, penalties, every occupation or actual eligibility.
A clean installed Python 3.15.2 wheel bound the corrected 12-row national
candidate and the private 45-row batch as distinct source-hashed inputs in
one successor candidate. Its data fingerprint is
`fff8109fb67a33e9e35d1a63d763addda90e01f731a18fe6161946926898c684`.
The 25 affected candidate and successor tests passed; the changed boundary
and three affected candidate/successor cases passed again after the final
citation and fictional source dates were corrected. Direct retrieval of the
FWC determination PDF returned HTTP 403; the hash-checked Ombudsman award
consolidation and its published explanatory guidance were used instead.

The full extraction remains private. The
[Fair Work Ombudsman copyright statement](https://www.fairwork.gov.au/website-information/copyright)
states non-commercial terms for its licensed materials and excludes
third-party material; the terms applicable to bulk redistribution of this
particular consolidated award require separate review. No source document or
bulk table is included in this repository update.

## National pharmacy, ambulance and Aboriginal health grids — 3 December 2026

The held [pharmacy](https://awards.fairwork.gov.au/MA000012.html),
[ambulance](https://awards.fairwork.gov.au/MA000098.html) and
[Aboriginal health](https://awards.fairwork.gov.au/MA000115.html) award
editions support 14, 53 and 60 ordinary-rate candidate rows respectively.
The pharmacy and Aboriginal health tables specify adult rates; the ambulance
tables include student, trainee, operational and administrative categories.
Ambulance Years 1–3 are years of service within each classification, not
three successive calendar years. The Aboriginal health dental classifications
also require review of the relevant Schedule H translation.

The source clauses identify a first full pay period on or after 1 July 2026.
Beautiful Soup and libxml2 independently agreed on the selected table cells,
including the classification headings and 254 printed weekly/hourly amounts.
The existing private CSV importer bound each batch to its held source hash;
the three already recorded scoped examples matched the corresponding rows.
An installed Python 3.15.2 package reproduced every amount as an unaccepted
candidate quote for a fictional period beginning 6 July, using evidence known
on 30 November. Actual classification, award coverage and payroll boundaries
remain separate inputs.

That installed package also bound the 127 new candidates, the earlier 45-row
MA000027 batch and the 12-row national file to the same retained workbook as
five distinct inputs. Its successor data fingerprint is
`198f0d647706ac840a70be7226bb612dae31a0c5a46c1dbd34e9b415b994dad2`.
The 184 entries include overlapping examples and are not 184 independent
pay points. All remained candidates. The package's 106 Python modules matched
the current source byte for byte. The bulk tables and held award bytes remain
private pending review of their redistribution terms; no actual worker or
current payroll is implied.

## Source-backed quote coverage — 30 November 2026

- [x] Export all 608 quotes from the frozen GHA five-state salary snapshot
  through the installed Workforce unit-quote interface.
- [x] Qualify 721 additional reference quotes from selected official
  instruments and a separately identified Tasmanian recruitment range.
- [x] Reproduce exact static pricing for all 1,329 quote records through
  the installed Workforce and native Dapane wheels. Replay one dated
  ordinary and overtime split through both costing paths.

The GHA exporter validates the frozen inputs and all 14 used source
document hashes. It preserves annual and weekly denomination, the
calendar or pay-period date basis, scope and citation. The price
comparison identified 189 weekly rates rounded to whole dollars in the
derived CSV. The exact input values were corroborated on their eight
cited PDF pages. The GHA workbook crosswalk identifies 22 of the 25
published role rows as possible matches within this batch.
[Installed export instructions](../../../docs/dapane_consumer.md#historical-salary-references)

| Source scope | Quote records |
| --- | ---: |
| GHA historical schedules for NSW, Queensland, SA, Victoria and WA | 608 |
| Queensland HP fortnightly award amounts in clause 12.3(a) | 39 |
| Victorian laboratory technician Grade 1 and 2 agreement amounts in four wage columns | 52 |
| ACT Health Professional levels 1 and 2 annual amounts | 10 |
| NT general professional stream annual amounts | 24 |
| Tasmania Schedule 5 Table 1 annual amounts for 54 pay points, plus two advertised range endpoints | 56 |
| National MA000027 Schedule C hourly amounts across 12 tables | 540 |

Victorian references retain the printed agreement column and declared
grade. Tasmanian agreement references use the first full pay period
commencing on or after 1 December 2025. Tasmania's recruitment amounts
are identified separately. Each national reference prices the published
ordinary, penalty or overtime context once. The dental and pathology
transition schedules carry their stated December 2026 limit.
[Queensland award](https://www.qirc.qld.gov.au/sites/default/files/2026-09/health_practitioners_010926.pdf)
· [Victorian agreement](https://westernhealth.org.au/sites/default/files/2025-08/Health%20Professionals%20VPS%20Agreement%202021%20-%202026.pdf)
· [ACT agreement](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0006/2510448/ACTPS-Health-Professional-Enterprise-Agreement-2023-2026.pdf)
· [NT rates](https://ocpe.nt.gov.au/employment-terms-and-conditions/rates-of-pay/general-ntps-professional-stream)
· [Tasmanian agreement](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855133/Allied-Health-Professionals-Public-Sector-Union-Wages-Agreement-2025.pdf)
· [T15332 decision](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855043/2026-TASIC-18-T15332-of-2026-Filing-of-Allied-Health-Professionals-Agreement-2025.pdf)
· [Fair Work Schedule C](https://awards.fairwork.gov.au/MA000027.html)

On Python 3.15.2, an explicit three-quarter-unit exposure matched the
independent rational calculation for every quote. For the dated case,
30 ordinary minutes and one hour at the first weekday overtime rate
yielded the same exact total through both costing paths.
Fifty focused quote and CLI tests passed. The source documents, additional
releases and per-case receipts are retained privately.

The [coverage review](../../reviews/workforce-costing-scope-20261130.md)
records a source route and default-price exclusion reason for each of the
576 jurisdiction, profession and sector combinations. One hundred and four targets
link to a reference for a narrower scope. Those links include shared national
schedules and the dated role advertisements below. The remaining
targets have source routes and identify which appointment, employer or contract
evidence is required. Effective coverage still depends on the exact scope and
date of the costing case.

## NT professional pay table — 30 November 2026

The held signed agreement supplies 24 pay points across Professional 1–3
and Senior Professional 1–2 and five dated columns on PDF page 237. The
re-extraction retained all 120 printed amounts. Each of the 24 entries in
the 13 August 2026 column matched the separately retained OCPE table at the
same pay point. The direct PDF request returned HTTP 403. The replay used
the exact previously verified copy.
[Signed schedule](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=237)
· [Published comparison](https://ocpe.nt.gov.au/employment-terms-and-conditions/rates-of-pay/general-ntps-professional-stream)

The conditions track qualifies ordinary-cost calculations on either side
of the dated change for a declared Schedule 7 day-worker appointment.
Schedule, eligibility, ordinary hours, payroll period and other components
remain explicit inputs for additional cases.
[Dated costing replay](../workforce-conditions-costing-v2_20261106/plan.md#nt-professional-schedule-7-costing-replay--30-november-2026)

## NT Health Professional 2 allied-health scope — 30 November 2026

The October 2026 NT Health position description at RTF 360251 names
diagnostic radiography within Professional 2. Its salary endpoints match
Schedule 11 Part A's 13 August 2026 column. The position description and
the held signed agreement supply the occupation, classification and wage
reference. Pay point, Department of Health and union eligibility,
employment basis, payroll period and roster remain appointment inputs.
[Employer position description](https://jobs.nt.gov.au/Home/DownloadAttachment/901885?rpFile=False)
· [Schedule 11 salary table](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=237)
· [Costing replay](../workforce-conditions-costing-v2_20261106/plan.md#nt-health-professional-2-day-shift-replay--30-november-2026)

## Metro South Health registered nurse scope — 30 November 2026

The held Metro South Health role description MSTP695804 identifies a
registered nurse at Nurse Grade 5 and advertises a full-time range of
AUD 3,365.00–4,316.20 per fortnight. The employer's indexed nursing wage
table associates these values with Grade 5 pay points 1 and 7, respectively.
The 2026 award reprint lists lower rounded minimums for those points. The
role, certified agreement and award PDFs are retained and hashed. Direct
retrieval of the wage webpage returned HTTP 403, so the indexed table is
corroboration rather than a held source.
[Employer role description](https://springboard.health.qld.gov.au/jobtools/b_fileupload.proc_download?in_file_id=44381546&in_hash_key=D232B4B8FEFAD666DB3BB1777020F9CC&in_organid=15149&in_servicecode=CUSTOMSEARCH&in_sessionid=0)
· [Employer nursing wage table](https://www.health.qld.gov.au/hrpolicies/wage-rates/nursing)
· [2026 award reprint](https://www.qirc.qld.gov.au/sites/default/files/2026-09/nurses_midwives_010926.pdf#page=20)

This is a source reference for one employer and role, not an appointment or
an accepted default price. Verify the employee's actual pay point, current
instrument, effective period, roster, payroll calendar and other entitlements.
The two endpoint replays are synthetic and cover ordinary hours only.
[Costing replay](../workforce-conditions-costing-v2_20261106/plan.md#metro-south-health-registered-nurse-endpoint-replay--30-november-2026)

## Tasmanian Schedule 1 scope — 30 November 2026

The 54 reviewed Schedule 5 Table 1 amounts now have ordinary-hours costing
evidence for declared full-time Department of Health appointments. The
signed agreement supplies the Schedule 1 scope and its 38-hour week. The
Commission decision establishes the agreement's operation from 1 July
2025. The December salary column uses the first full pay-period rule.
The replay's calendar and 52-week denominator are declared inputs.
[Commission decision](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855043/2026-TASIC-18-T15332-of-2026-Filing-of-Allied-Health-Professionals-Agreement-2025.pdf)
· [Costing replay](../workforce-conditions-costing-v2_20261106/plan.md#tasmanian-schedule-1-salary-and-availability-replay--30-november-2026)

## Victorian workbook wage lineage — 30 November 2026

The study identifies Victorian Clinical Genetics Services (VCGS) as the
process-mapping site. The March 2023 costing workbook for that lab uses the
weekly amounts in `Labour costs` rows 3 and 6 from Schedule 3B, Part 1,
pp. 247–248 of the
Victorian public-sector managers and administrative workers agreement.
The column for the first full pay period on or after 1 July 2022 gives
$1,785.70 for HS5 (Grade 5 Level 1), $2,257.10 for HS7 (Grade 7) and
$2,525.90 for HS8 (Grade 8). The technician uses HS5–HS7 and bioinformatics
uses the HS5 and HS8 amounts, although the latter row's reference text
also says HS5–HS7. These rates cover the agreement's specified
managers and administrative classifications.
[Schedule 3B](https://westernhealth.org.au/sites/default/files/2025-08/Health%20Allied-%20Managers%20and%20Admin%20Enterprise%20Agreement%202021-2025.pdf#page=248)

The signed managers and administrative workers agreement lists 87 employers
in Schedule 1A, including the Royal Children’s and Royal Women’s hospitals.
The list omits VCGS and MCRI. Schedule 3B Part 1, cited by the workbook,
excludes those two hospitals and Part 2 gives their rates. The separate
medical scientists agreement names VCGS in Schedule 11 for progression from
Grade 1 Year 7 to Grade 2.
[Managers and administrative workers agreement, Schedule 1A](https://westernhealth.org.au/sites/default/files/2025-08/Health%20Allied-%20Managers%20and%20Admin%20Enterprise%20Agreement%202021-2025.pdf#page=140)
· [Medical scientists agreement, Schedule 11](https://moynehealth.vic.gov.au/wp-content/uploads/2023/07/2021-2025-Medical-Scientists-Pharmacists-and-Psychologists-Victorian-Public-Sector-Single-Interest-Employers-Enterprise-Agr.pdf#page=232)

The July 2023 draft and the March 2024 `Labour - Prices` rows 4 and 7
retain those weekly references alongside separately entered annual
bounds. At 52 weeks, the cited weekly amounts give $92,856.40–$117,369.20
for the technician and $92,856.40–$131,346.80 for bioinformatics. Published
Table S2 gives $79,624–$110,314 and $79,624–$124,098, respectively.
[Published Table S2](https://connectsci.au/ah/article-supplement/233393/pdf/ah24126_ac/#page=5)

VCGS is confirmed as the study lab. The [published methods](https://doi.org/10.1071/AH24126)
say the Victorian labour types were classified using position descriptions;
advertisements then supported identification of equivalent roles elsewhere.
Reproducing the historical model needs the position description or descriptions
and salary evidence actually used for each input. An identified individual's
payroll or appointment is a separate requirement when costing that actual
person; it is not a prerequisite for reproducing the model's input choices.
The bioinformatics row cites MCRI Professional and Administrative Salaries,
levels 5–8. The two March 2023 labour worksheets and the delivered March 2024
price sheet retain source labels. The audit found no linked files, attached
comments or embedded documents for the two rows. Filename searches of the two
retained Git bundles yielded no copies of the missing documents. The
historical document map identifies the payscales as separate PDFs. The study’s
original technician position description and scale, and the dated 2022 MCRI
schedule with endpoint steps, are still needed to qualify the provenance of
the published annual bounds.

The separately held version 3 preprint supplement provides another historical
output check: its Table 2 matches the workbook's 300 numeric component cells
at displayed whole-dollar precision and its 60 `ALL` cells as text. The
[fingerprinted comparison](../../../docs/workbook_candidate_profile.md#compare-preprint-component-amounts)
does not identify the underlying Victorian employer, position descriptions or
MCRI schedule. The direct publisher URL returned HTTP 403 on 4 December 2026.
A held archive capture of the publisher's final supplement
independently identifies the study DOI and matches the same 300 workbook
amounts at whole-dollar precision and 60 ALL display cells after whitespace
and dash normalization. The preprint and final supplement remain distinct
editions; neither establishes the original salary source or applicability.
The source PDF remains private pending reuse-rights review.
[Archived final supplement, Table S2](https://web.archive.org/web/20241028033346id_/https://www.publish.csiro.au/ah/acc/AH24126/AH24126_AC.pdf#page=3)

The [finer scope inventory](../../reviews/workforce-victorian-fine-scopes.json)
records both labour categories with unknown employment and date dimensions.
Its links to broad screening cells are candidate review routes, not findings
about the original employing entity or an exhaustive expansion. The associated
[source records](../../reviews/workforce-victorian-scope-sources.json) identify
the published table, two related advertisements' position descriptions and an
employer report.
Neither comparator is shown to be the study source. The register retains
unresolved applicability, and no broad default price is enabled.

MCRI's [October 2023 report, page 110](https://sciencegenderequity.org.au/wp-content/uploads/2024/03/Murdoch-Childrens-Research-Institute-Athena-Swan-Bronze-Award-Application.pdf#page=110)
describes professional classification levels 1–10 with individual pay steps and
discusses 2018–2022 step progression. The report's separate 2022 pay-equity
figures are group averages, not salary-table endpoints or evidence of the
study's chosen steps. Its [scope statement, page 16](https://sciencegenderequity.org.au/wp-content/uploads/2024/03/Murdoch-Childrens-Research-Institute-Athena-Swan-Bronze-Award-Application.pdf#page=16),
explicitly excludes VCGS from its 2018–2022 staff data. The report does not
establish the study lab's employment arrangements. A local capture on
1 December 2026 has SHA-256
`1994915bce7a447c031f07b0c3bb798d74e9ccbacfea59fecca23e2c95b37b61`.
The public manifest references the document without redistributing its bytes.

On Python 3.15.2, 35 focused source-register, gap and finer-scope tests passed.
An offline-built wheel was installed outside the checkout and checked against
the 576 reviewed cells and the two Victorian labour categories: four candidate
review links, 572 broad cells without a link and all source applicability
unresolved. A linked broad cell may still contain other unenumerated scopes;
these figures are not completed-coverage totals. The original study sources and
the wider occupational and employer expansion remain open.

## Executable scope review — 30 November 2026

The `source_gaps.load_scope_review` API reconciles the original screening
grid and the reviewed costing register by jurisdiction, profession family
and sector. It requires one decision for every screened target, with a
source route, reason and required applicability evidence. At that checkpoint, the released
register passed with 576 decisions and 104 narrower references. A
reference within a broad cell retains its own employer, classification
and date requirements. The tests exercise missing or unexpected targets
and attempts to enable a broad default price.

The issuer's cytogenetics technician position PD418772024 provides a
later VCGS classification comparator. The indexed description names the
VCGS Professional and Administrative scale from Level 3 Step 1 to Level 4
Step 1. Direct PDF retrieval returned HTTP 403, so the indexed position
is recorded as a lead. The study still needs the original dated employer
and classification. The applicable 2022 MCRI salary schedule and endpoint
steps remain open.
[VCGS position description](https://www.mcri.edu.au/images/documents/careers/2024/PD418772024-Medical-Laboratory-Technician.pdf)

## MCRI research-role comparators — 30 November 2026

Two MCRI advertisements from June and July 2022 provide advertised annual
salary ranges for specified bioinformatics research roles. Their linked
position descriptions identify Research Salaries Level A Step 6 to Level B
Step 2, and Level A Steps 1–5, respectively. The [scope review](../../reviews/workforce-costing-scope-20261130.md)
records the ranges, dates and source links. The captured documents are retained
privately with their hashes. They support one narrow Victorian research-sector
reference while default costing remains excluded. They do not identify an
actual appointment, establish the complete salary table or resolve the study's
professional-and-administrative wage endpoints.

## VCGS laboratory-technician comparator — 30 November 2026

The 27 June 2022 VCGS job advertisement and its linked position description
provide an advertised salary range and Professional and Administrative Levels
3–4 for a full-time Biochemical Genetics laboratory-technician role. The
[scope review](../../reviews/workforce-costing-scope-20261130.md) records the
range and source links. This is a narrow not-for-profit comparator, not an
identified study appointment. The original technician's employer and grade
remain open, as do the bioinformatics salary table and endpoint steps. The
captured source bytes and hashes are retained privately.

## Victorian wage cross-check — 1 December 2026

Two 2022 MCRI advertisements for project-officer and finance-analyst roles
list AUD 79,624 as the lower annual salary, matching the
published model's lower Victorian technician and bioinformatics bound.
The [scope review](../../reviews/workforce-costing-scope-20261130.md) records
their different ranges, source links and limits. Neither identifies the study's
appointment or classification step. A separate 2021 VCGS bioinformatics
advertisement and its position description support a Level 8–9 senior-role
comparator, not the study's 2022 Level 5–8 schedule. Captured public source
copies and fingerprints remain private. The register now records 114 scoped
references across 576 decisions, with all broad defaults still excluded.
The full 2022 schedule, upper endpoint and technician employer/grade remain open.

### Further VCGS role references — 1 December 2026

Two employer advertisements and their linked position descriptions provide
additional dated role references: a January 2022 Grade 4 medical-scientist
genomics specialist and a March 2022 Level 5–6 Professional and Administrative
communications coordinator. The [scope review](../../reviews/workforce-costing-scope-20261130.md)
records their stated ranges, classifications, dates and limits. Four separate
three-quarter annual-unit scenarios reproduced exact arithmetic through the
installed Workforce wheel; they are illustrative price exposures, not actual
payroll or proof of an appointment. The two affected broad cells already had
other scoped references, so the register remains at 114 of 576 and all default
prices remain excluded. The study-specific wage gaps remain open.

### NSW public nursing reference — 1 December 2026

The [scope review](../../reviews/workforce-costing-scope-20261130.md) now
links the NSW public nursing cell to two registered nurse/midwife weekly
amounts from the 2025 State Award's 1 July 2026 column, cross-checked against
NSW Health's information bulletin. The retained award and bulletin bytes,
page renders and exact synthetic three-quarter-week replays are private.
This adds one scoped reference: 115 of 576 broad decisions now have a reference;
all broad defaults remain excluded. Employer, actual classification, roster,
subsequent variations and entitlement remain case-specific.

### Victorian and WA public nursing references — 1 December 2026

The [scope review](../../reviews/workforce-costing-scope-20261130.md) adds
two narrowly scoped references: Victorian RN Grade 2 weekly amounts from the
approved agreement's 30 November 2026 column, and WA RN Level 1 annual amounts
from the ANF agreement's 12 October 2026 column, with the annual unit checked
against a public-employer advertisement. The source bytes, page renders and
four separate exact synthetic three-quarter-unit replays are retained privately.
At that checkpoint the register had 117 scoped references across 576 decisions, with
459 decisions lacking a scoped reference and every broad default excluded.
Employer, eligibility, classification, applicable variations and roster remain
case-specific; the two units are not automatically converted.

## ACT classification candidates — 30 November 2026

The [ACT source review](../../reviews/act-public-sector-source-batch-20261106.md#selected-salary-table-candidates--30-november-2026)
records eight specific salary-table rows across nursing, medical, dental,
assistant, operational, administrative, research and ambulance roles. Five
held editions and the eight rows were checked against their hashes and pages.
At the 30 November checkpoint, the linked scope register had 112 narrower
references among 576 decisions; 464 cells retained routes without a scoped
reference. Every broad cell remains
excluded from default costing. Review the actual employer and appointment,
pay period, current instrument chain and conditions before accepting a price.
The historical Victorian technician and bioinformatics gaps remain unresolved.

## SA public nursing historical reference — 1 December 2026

Appendix 6 of the [2022 agreement](https://www.agd.sa.gov.au/industrial-relations/current-agreements/Nursing-midwifery-EA-2022.pdf#page=52)
lists the 2025 annual amounts of AUD 74,831 and AUD 102,103 for Registered
Nurse/Midwife Level 1 increments one and nine. The captured PDF has SHA-256
`36deefdc6f5a810fd641ecc45320cdb7d89a12349d879dda50fca41f3094e912`.
The table refers to the first full pay period after the cited date. The
agreement's nominal expiry, the approval-order versus agreement operation-date
distinction and the unqualified current interim-pay authority remain separate.

The [synthetic example](../../../examples/dapane/sa-nursing-2025-reference.json)
selects the first increment in a hypothetical one-day 2025 scope. An assumed
three-quarter annual valuation quantity gives AUD 224493/4 in both Workforce
and Dapane. It does not establish an actual employer, payroll period, duration
of service or a current salary. The broad public nursing target remains
excluded from default costing. This adds one conditional reference; 285 of
576 screening targets now have at least one, with 291 lacking one.

## WA public medical geographic references — 1 December 2026

The [2024 medical practitioners agreement](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf)
lists 2026 Resident Medical Officer Year 1 annual salary of AUD 102,377 in
Schedule 1 and AUD 128,760 in Schedule 3. The latter applies to WA Country
Health Service appointments north of 26 degrees south and prevails over
inconsistent provisions. The retained PDF has SHA-256
`1328d12a620336fbe609e67873b80779fc248a4af7c3ed7073b221f7f3649a25`.
The commission register identifies registration on 28 November 2024 and
listed the agreement in force at this review; nominal expiry is 2 September
2027. It excludes clinical academics employed under its named separate agreement
or a replacement.

Separate [general](../../../examples/dapane/wa-medical-general-2026-reference.json)
and [northern](../../../examples/dapane/wa-medical-north-2026-reference.json)
synthetic examples value three-quarters of an annual unit at AUD 307131/4 and
AUD 96,570 respectively. They do not establish a real employer, location,
classification, payroll period or service duration. The broad public medical
target remains excluded from default costing. This adds one conditional target
reference; 286 of 576 screening targets now have at least one, with 290 lacking
one. Source coverage, allowances and real appointment applicability remain open.

## NSW public pharmacist weekly reference — 1 December 2026

The [2025 pharmacists award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-pharmacists.pdf#page=5)
lists Grade 1 Year 1 and Year 5 at AUD 1,668.95 and AUD 2,171.37 per week
in the column for the first full pay period on or after 1 July 2026. The
captured PDF has SHA-256
`a70730aa2a9e25c5bae7894a7664c549415fd7f71e3cd6e9dc61aa050f9e8df7`.
Clause 8 covers specified NSW Health Service classifications and excludes the
County of Yancowinna. The [Commission index](https://irc.nsw.gov.au/industrial-instruments/awards/IRC_procedures_legislation_awards_index_H.html)
records the award made on 14 October 2025, effective from 1 July 2025 and
published on 21 January 2026. Review later variations and the applicable pay
calendar separately.

The [synthetic Year 1 example](../../../examples/dapane/nsw-pharmacist-grade1-2026-reference.json)
assumes a covered NSW Health Service appointment outside the excluded county
and a 30 November 2026 period start. Three-quarters of a weekly valuation unit
is exactly AUD 100137/80 in Workforce and Dapane. It is not evidence of an
actual appointment, payroll proration or complete labour cost. The broad
target remains excluded from default costing. The register has 287 of 576
targets with a conditional reference and 289 without one.

## Conditional national on-hire references — 1 December 2026

The existing national award references now also link to 64 agency/on-hire
screening targets in the [scope register](../../reviews/workforce-costing-scope-20261130.md).
These reuse five sources and their previously selected classifications; they
are not 64 new acquisitions or established employer decisions. All 96 broad
on-hire targets now have at least one narrow conditional reference. Across all
sectors 351 of 576 have one and 225 do not; every broad default remains
excluded.

The retained official copies were checked for the relevant coverage clauses:
[MA000027](https://awards.fairwork.gov.au/MA000027.html) clauses 4.3–4.4,
[MA000034](https://awards.fairwork.gov.au/MA000034.html) clause 4.5,
[MA000012](https://awards.fairwork.gov.au/MA000012.html) clause 4.3(a),
[MA000098](https://awards.fairwork.gov.au/MA000098.html) clause 4.4, and
[MA000115](https://awards.fairwork.gov.au/MA000115.html) clause 4.3. Their
respective retained SHA-256 fingerprints are
`0a35755a0bd01020ff71218b29a7c10e6240a4b4cccfd53d0ae3c6967b5dff74`,
`7f8a0c3732106698bdb60d7f0586c71396d135c8ffc90a00c3f487f6100cc18f`,
`9a5583e5ca26dd82d84f755c876b28e990e8e89185bc4811d48f4dd043cd0656`,
`735977f04fca8f627b06af6ca67e346647a7534c32a7ee4b95f2848497d28269`, and
`981cb77551533a465a1c26bee2f160f1ba57a9081f5f309ec5056ba8a164c3f0`.
The MA000027 Schedule C references retain their historical dates and
transition boundaries. The other references retain their selected 2026 pay
period and classification limitations. Current official coverage wording was
also checked on 1 December 2026.

Each on-hire clause is subject to its exclusions. Actual employer, industrial
system, placement, duties, classification, agreement, protected-pay order,
pay period and separate agency charge still require case-specific evidence.
This checkpoint does not establish a real employee's entitlement or a fully
loaded price.

Twenty focused source-gap tests passed on Python 3.15.2, including the 64
new links, prior references and default exclusions. A separate row comparison
confirmed that only the 64 previously blank reference fields changed. The
previously qualified installed wheel loaded the revised register outside the
checkout; all 90 installed Python modules matched the current source bytes.

## NSW public health classification references — 1 December 2026

The [health-professional award](https://www.health.nsw.gov.au/careers/conditions/Awards/health-professional.pdf#page=15)
lists Level 1 Year 1 at AUD 79,419 annually in its first-full-pay-period-on-or-
after-1-July-2026 column. Schedule A includes occupational therapists;
clause 14 excludes the County of Yancowinna. The captured PDF has SHA-256
`3d53e404cc458cc513dfc0cf9bc5d1c0147072ca15aff09f6f095b01c3b5c16f`.

The [Aboriginal health-workers award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-nsw-health-ahw.pdf)
defines and scopes that classification and refers to the separate
[salary award](https://www.health.nsw.gov.au/careers/conditions/Awards/health-professionals-salaries.pdf#page=5),
which lists first year at AUD 67,612 annually in the same 2026 pay-period
column. The captured PDFs have SHA-256
`bc6f13d3db5f38d82bc326073f017ffce6b9dd2f50bed7ddeb1a405146ec2b9b` and
`b1350302627b11d98b38ff71c640fc0cb10201546dbc03f016df07e85306fb0b`
respectively. The worker award permits eligible qualified workers to begin
at Year 2; check qualification, prior service and the actual appointment.

Two hypothetical one-day releases assume covered appointments outside the
County of Yancowinna and a 30 November 2026 pay-period start. Three-quarters
of an annual valuation unit gives AUD 238257/4 and AUD 50,709. This does not
establish real employment, service duration, payroll proration, a later
variation or complete labour cost. The two broad public targets remain
excluded from default costing. The register now has 353 of 576 broad targets
with a conditional reference and 223 without one.

Eight focused register and example cases passed on Python 3.15.2. A reused
installed wheel outside the checkout verified all three held source hashes,
loaded the revised register and reproduced both exact amounts through Workforce
and Dapane. Its 90 installed Python modules matched the current source bytes.

## Tasmanian medical wage schedules — 3 December 2026

The filed 2022 rural agreement states operation from 1 July 2022 through
30 December 2024. The Commission approved it on 31 July 2024. The 2025 rural
agreement cancels that edition, with a stated term of 1 January 2025 through
30 December 2026. The register retains the stated dates and links the two
agreements through supersession. The 2022 filing reasons are an indexed reference.
Its source file and decision have separate holding states.
[2022 agreement, clauses 4 and 8](https://www.tic.tas.gov.au/__data/assets/pdf_file/0009/771489/Rural-Medical-Practitioners-Tasmanian-State-Service-Agreement-2022.pdf#page=4)
· [2022 approval, paragraph 7](https://www.tic.tas.gov.au/__data/assets/pdf_file/0003/771438/2024-TASIC-15-T15145-of-2024-Filing-of-the-Rural-Medical-Practitioners-Tasmanian-State-Service-Agreement-2022.pdf#page=4)
· [2025 approval, paragraphs 8–9](https://www.tic.tas.gov.au/__data/assets/pdf_file/0009/855081/2026-TASIC-24-T15338-of-2026-Filing-of-Rural-Medical-Practitioners-Tasmanian-State-Service-Agreement-2025.pdf#page=3)

The [wage candidate file](../../reviews/workforce-tas-medical-wage-source-rates.json)
retains four rural hourly amounts of AUD 191.64, 197.39, 203.31 and 209.41, with
first-full-pay-period triggers on 1 September 2023 and 1 April 2024, 2025 and
2026 respectively. The two undated comparison amounts remain in the source
tables. Clause 8.3 includes specified leave compensation in the hourly amounts.
Each edition's clause 11.2 describes the separate one-hour exclusion, capped
travel, quarter-hour rounding and two-hour minimum. Governing payroll evidence
is still needed to select the reference call in a longer repeat chain and to
combine a partial exclusion with travel caps, rounding and the minimum.
[2022 recall, PDF pages 6–7](https://www.tic.tas.gov.au/__data/assets/pdf_file/0009/771489/Rural-Medical-Practitioners-Tasmanian-State-Service-Agreement-2022.pdf#page=6)
· [2025 rural wages, PDF page 5](https://www.tic.tas.gov.au/__data/assets/pdf_file/0006/855339/Rural-Medical-Practitioners-Tasmanian-State-Service-Agreement-2025.pdf#page=5)
· [2025 recall, PDF pages 8–9](https://www.tic.tas.gov.au/__data/assets/pdf_file/0006/855339/Rural-Medical-Practitioners-Tasmanian-State-Service-Agreement-2025.pdf#page=8)

The separate general Medical Practitioners Agreement was approved on 13 May
2026 with a stated term of 2 August 2025 through 1 August 2026. The export
includes 36 January 2026 amounts for medical practitioners, career medical
officers and specialists. Clause 9 applies the new Level 4A to appointments
after registration. Clause 7.2 limits eligibility for the 2026 increase to
employees covered at registration. Verify the appointment, registration,
actual pay period and any later instrument before costing.
[General agreement, Schedule 1](https://www.tic.tas.gov.au/__data/assets/pdf_file/0008/855341/Medical-Practitioners-Tasmanian-State-Service-Agreement-2025.pdf#page=17)
· [General agreement decision, paragraphs 9–11](https://www.tic.tas.gov.au/__data/assets/pdf_file/0008/855080/2026-TASIC-23-T15338-of-2026-Filing-of-Medical-Practitioners-Tasmanian-State-Service-Agreement-2025.pdf#page=4)

On 17 December 2026 a page-by-page check of the recovered originals
matched all 36 annual amounts on pages 17–18 and both rural hourly
amounts on page 5. Senior Career Medical Officer Level 1 and Specialist
Level 8 each print one dollar below a whole-dollar projection of the
previous figure at 3 percent. Keep the printed values. Level 4A has a
blank predecessor cell. Clause 9.12 limits that classification to new
appointments after registration. Its development allowance remains open.
[Allowance review](../workforce-conditions-costing-v2_20261106/plan.md#tasmanian-medical-allowance-review--17-december-2026)

Schedule 1 also reprints 35 January 2025 amounts from before the agreement's
operative date. A held Internet Archive capture of the 2022 predecessor's
Schedule 1 matches all 35 reprinted classifications and amounts. Clause 7 and
the schedule state a first-full-pay-period trigger on or after 1 January 2025.
The archive capture was retrieved on 4 December 2026; its PDF fingerprint is
recorded in the source registry. The direct issuer link returned HTTP 403.
Rows marked "Remove" and the later agreement's new Level 4A are not part of
this comparison. Source bytes and derived rates remain private pending
reuse-rights review; appointment, classification, actual pay period and later
variations remain unresolved. This agreement is separate from the rural
medical agreement and does not identify the original study's inputs.

The same schedule also prints a July 2023 base-salary column for these 35
classifications. Each 2025 amount matches the 2023 amount increased by 3%
and rounded to whole dollars. This is an arithmetic consistency check within
the agreement, not an independent source or a payroll determination. Clause 7
uses a first-full-pay-period trigger for each increase.
[2022 general agreement](https://www.tic.tas.gov.au/__data/assets/pdf_file/0010/738865/Medical-Practitioners-Tasmanian-State-Service-Agreement-2022.pdf)
· [Archived filed copy, Schedule 1](https://web.archive.org/web/20240323235300id_/https://www.tic.tas.gov.au/__data/assets/pdf_file/0010/738865/Medical-Practitioners-Tasmanian-State-Service-Agreement-2022.pdf#page=15)
· [Filing reasons, PDF page 4](https://www.tic.tas.gov.au/__data/assets/pdf_file/0008/739115/2023-TASICFB3-T115094-of-2023-s552-Decision-Filing-of-the-Medical-Practitioners-Tasmanian-State-Service-Agreement-2022.pdf#page=4)

The predecessor's held 2019 agreement and its Commission decision confirm
the 1 July 2022 first-full-pay-period trigger and the earlier classification
schedule. Twenty-nine corresponding amounts match the 2022 agreement's
transition column; seven additional historical classifications remain
separate. The 2019 schedule also supplies 2020 and 2021 columns for all 36
historical classifications. Their stated annual increases match the printed
amounts under whole-dollar rounding. This comparison does not establish an
individual classification transition or actual payroll period. The Commission
decision records approval on 23 December 2020; the agreement's stated term
and any later variations remain distinct from that approval date. Captured
source files and derived rates remain private pending reuse-rights review.
[Archived 2019 agreement, Schedule 1](https://web.archive.org/web/20210403032618id_/https://www.tic.tas.gov.au/__data/assets/pdf_file/0004/598054/T14815-of-2020-Salaried-Medical-Practitioners-Agreement-2019.pdf#page=9)
· [Archived approval decision](https://web.archive.org/web/20210316050422id_/https://www.tic.tas.gov.au/__data/assets/pdf_file/0005/598046/T14815-of-2020-s552-Decision-Salaried-Medical-Practitioners-Agreement-2019.pdf)

The held general medical agreements also contain Schedule 2 allowance tables.
The 2019 schedule has five continuing professional development (CPD) rows and
a separate specialist communication row; the latter is paid in lieu of a
mobile telephone. The 2022 schedule has eight CPD rows, distinguishing career
medical officers employed at registration from those commencing afterwards.
Both schedules describe annual pro-rata equivalents paid fortnightly, with
dates of effect based on the first full pay period on or after each trigger.
Five overlapping 2022 CPD comparison values agree across the schedules; three
comparison cells in the later schedule are blank. This comparison does not
establish an individual's classification transition or entitlement.

The July 2019 column is retained for comparison only, pending review of its
predecessor authority. The printed 2021 senior-registrar CPD amount differs by
one dollar from a simple rounded 2.3% increase; the printed amount is retained
and its basis remains unresolved. Source copies and derived amounts remain
private pending reuse-rights review. The employer, appointment, registration,
actual pay period, pro-rata fraction and later variations require review.
[Archived 2019 agreement, Schedule 2](https://web.archive.org/web/20210403032618id_/https://www.tic.tas.gov.au/__data/assets/pdf_file/0004/598054/T14815-of-2020-Salaried-Medical-Practitioners-Agreement-2019.pdf#page=11)
· [Archived 2022 agreement, Schedule 2](https://web.archive.org/web/20240323235300id_/https://www.tic.tas.gov.au/__data/assets/pdf_file/0010/738865/Medical-Practitioners-Tasmanian-State-Service-Agreement-2022.pdf#page=18)

The held 2017 general agreement's Schedule 2 prints all six July 2019
allowance amounts also shown in the 2019 agreement. Five corresponding
descriptions align; the other Level 10–13 row is labelled Senior Medical
Practitioners in 2017 and Career Medical Officers in 2019. A numerical match
does not establish a classification transition. The 2017 schedule separately
prints a January 2016 column, retained only for comparison pending review of
its predecessor authority.

The 2017 approval decision states a first-full-pay-period trigger on or after
19 December 2017. The captured agreement instead refers to the first full pay
period on or after registration, with separate dates for its salary and
allowance increases. The decision also records a clause 6 amendment referring
to the 2009 agreement; the captured agreement's clause 6 refers only to the
award. The 2019 agreement names the 2017 agreement as the one it replaces,
whereas the 2020 approval decision refers to cancelling a 2019 agreement. The
source register retains the documents without asserting a resolved relationship
or actual payroll start. Appointment, classification, pay period, variations
and reuse rights remain open.
[Archived 2017 agreement, clauses 5–6](https://web.archive.org/web/20180320114247id_/https://www.tic.tas.gov.au/__data/assets/pdf_file/0017/402335/T14573-of-2017-Salaried-Medical-Practitioners-TSS-Agreement-2017.pdf#page=3)
· [Schedule 2](https://web.archive.org/web/20180320114247id_/https://www.tic.tas.gov.au/__data/assets/pdf_file/0017/402335/T14573-of-2017-Salaried-Medical-Practitioners-TSS-Agreement-2017.pdf#page=10)
· [Archived 2017 approval decision](https://web.archive.org/web/20180320114317id_/https://www.tic.tas.gov.au/__data/assets/word_doc/0018/402336/T14573-of-2017-Tas-salaried-Med-Pract-2017-Industrial-Agreement.doc)

The two existing scope links are for the Tasmanian public medical target.
The separately held predecessor candidates bind to the 2022 agreement's
SHA-256 and use the existing successor bundle interface. All 576 broad
targets remain excluded from default costing.

For the earlier 2025 scope work, twelve focused source tests passed on Python
3.15.2. The existing installed exporter ran outside the checkout against the
built source distribution and exported 40 wage candidates. Its 102 installed
Python modules matched the distribution. Five held PDF hashes matched the
registry. The wage input SHA-256 is
`bc90fe2e2cc74bc54f4cc6e74a056ff968d5f44094ff99d1a8c3501c708ebd99`.

## ACT nursing and midwifery wages — 3 December 2026

The approved 2023–2026 agreement commenced on 13 August 2024. Schedule 1
contains 61 salary rows on PDF pages 182–187. The three columns after
commencement contain 183 annual wage candidates. The clause 11 triggers are
1 December 2024, 1 June 2025 and 1 December 2025. The printed calendar
dates are 5 December 2024, 5 June 2025 and 4 December 2025. The file retains
the first-full-pay-period basis and cites the printed date and individual
salary row. The earlier five table columns remain source comparison evidence
for a separately qualified historical or retrospective case.
[Pay increases and fortnight conversion, PDF page 19](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0007/2548897/ACTPS-Nursing-and-Midwifery-EA-2023-2026.pdf#page=19)
· [Schedule 1, PDF pages 182–187](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0007/2548897/ACTPS-Nursing-and-Midwifery-EA-2023-2026.pdf#page=182)

The [wage candidate file](../../reviews/workforce-act-nursing-wage-source-rates.json)
binds all amounts to the existing held source. The layout and raw PDF
extractions agree on 488 figures and the classification of all 61 rows.
The table places the Enrolled Nurse Level 1 and Level 2 labels on lines
separate from their amounts. They cover five rows and one row respectively.
The installed successor exporter read all 183 selected entries from the
source distribution outside the checkout. Its wage input SHA-256 is
`9f0e1d55dfdec1279f6a10ed939f748c263680074b07d87a25ffbfd674c04857`.
Verify the covered appointment, payroll calendar and later variations before
selecting a rate for an individual case. The ACT employment portal still
lists this edition and notes ongoing negotiations.
[ACTPS Employment Portal](https://www.cmtedd.act.gov.au/employment-framework/for-employees/agreements)

## ACT medical practitioners wages — 3 December 2026

The original determination commenced on 12 November 2025. The correction
approved on 12 February 2026 operates from that same date and changes
clause 95.18. The two held editions have identical Annex A tables.
Register both editions and retain one [wage file](../../reviews/workforce-act-medical-wage-source-rates.json)
bound to the original. Its 32 annual entries use the 1 December 2025
first-full-pay-period trigger in clause 28.2.7 and cite the printed
4 December date. Earlier printed columns precede commencement and remain
historical source evidence. Case-level appointment, pay period and
applicability remain open.
[Original, clause 28 and Annex A](https://www.fwc.gov.au/documents/agreements/approved/ag531082.pdf#page=36)
· [Variation, paragraphs 3–8](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0006/2979537/ACT-Public-Sector-Medical-Practitioners-Determination-2023-2026-Variation.pdf#page=1)

The raw and layout extracts agreed on the classification and all eight amounts
for each of 32 rows. The installed successor exporter read the 32 candidates
from the source distribution outside the checkout, using Python 3.15.2.
All 102 installed Python modules matched the distribution. The two PDF
hashes matched the registry. The wage input SHA-256 is
`01f6e99360296cc8c6a30c4d712a4573062db7acb0344a2770d6b4329719cbad`.
Thirteen focused source tests passed.

## Registered ACT role wages — 3 December 2026

The [shared wage candidate file](../../reviews/workforce-act-registered-wage-source-rates.json)
contains 202 annual base figures for 54 salary points across the five held
2023–2026 agreements below. The points cover 12 existing conditional role
scopes. The nursing and medical tables cover the other two registered ACT
role scopes. The two pharmacist roles share one PH2/3 schedule.

| Agreement | Pay points | Candidate records | Annex A PDF pages |
| --- | ---: | ---: | --- |
| Health Professional | 26 | 78 | [179–180 and 189](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0006/2510448/ACTPS-Health-Professional-Enterprise-Agreement-2023-2026.pdf#page=179) |
| Technical and Other Professionals | 5 | 20 | [197](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0019/2382220/ACTPS-Technical-and-Other-Professionals-EA-2023-2026.pdf#page=197) |
| Support Services | 7 | 28 | [182, 185–186](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0011/2519948/ACTPS-Support-Services-EA-2023-2026.pdf#page=182) |
| Administrative and Related Classifications | 12 | 60 | [193 and 199](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0004/2287633/ACT-Public-Sector-Administrative-and-Related-Classifications-Enterprise-Agreement-2023-2026.pdf#page=193) |
| Ambulance Service, 44-hour pattern | 4 | 16 | [199](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0011/2410121/ACT-Public-Sector-Ambulance-Service-Enterprise-Agreement-2023-2026.pdf#page=199) |

Each row uses the clause C2.2 first-full-pay-period trigger and cites the
printed calendar date. The file includes only triggers after each
agreement commenced. The health professional and pharmacist entries
use the consolidated successor pay points, including corrected HP2
figures, and label the personal-upgrade points. The support entries
retain the published full-time salary floor and the TCH-only retention
point. The ambulance entries use the base column within the 44-hour
roster table. The covered appointment, actual payroll dates, roster
commencement and subsequent edition history still need review for a
worker-specific release.
[HP2 correction, [2024] FWCA 3976](https://www.fwc.gov.au/documents/decisionssigned/pdf/2024fwca3976.pdf#page=3)

All five held PDF hashes matched the registry, and raw and layout
extractions agreed on the selected pay points and printed values. The
installed successor exporter read the 202 candidates from the source
distribution outside the checkout. All 102 installed Python modules
matched the distribution. Four focused tests passed on Python 3.15.2.
Wage input SHA-256
`29ec1c8e16b92d6fe0155fd0f09ec41d250c4aaf902897320ff71514a528e96e`.

## Tasmanian nursing and allied-health wages — 3 December 2026

The [combined wage candidate file](../../reviews/workforce-tas-nursing-allied-wage-source-rates.json)
contains 204 dated annual base salaries. The nursing agreement contributes
42 figures for 14 Grade 3 and Grade 4 pay points across the December 2023,
2024 and 2025 first-full-pay-period columns. The one-off low-income payments
and October 2023 adjustments have separate eligibility and date rules.
The Commission approved the agreement on 30 November 2023 with effect
from 1 July 2023. Its index still lists the 2023 agreement. The government
describes the December 2026 nursing increase as a proposed offer.
[Nursing agreement and salary pages](https://www.tic.tas.gov.au/__data/assets/pdf_file/0011/738866/Nurses-and-Midwives-Tasmanian-State-Service-Agreement-2023.pdf#page=22)
· [Filing decision](https://www.tic.tas.gov.au/__data/assets/pdf_file/0012/738867/2023-TASIC-66-T15086-of-2023-Filing-of-the-Nurses-and-Midwives-Tasmanian-State-Service-Agreement-2023.pdf#page=2)
· [November 2026 offer](https://www.premier.tas.gov.au/latest-news/2026/november/second-wage-offer-put-to-tasmanian-nurses-and-midwives)

The allied-health agreement contributes 162 figures for 54 points in
Schedule 5 Table 1, which covers Schedule 1 classifications except
Radiation Oncology Medical Physicists. The file uses the final salary
columns effective from the first full pay period on or after 1 December
2025, 1 December 2026 and 1 September 2027. The published final amounts
already reflect the structural adjustments and percentage increases.
The Commission approved the agreement on 7 May 2026 with effect from
1 July 2025. Actual appointments, qualifications, progression and
payroll boundaries remain scoped review inputs.
[Allied-health salary table](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855133/Allied-Health-Professionals-Public-Sector-Union-Wages-Agreement-2025.pdf#page=100)
· [Filing decision](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855043/2026-TASIC-18-T15332-of-2026-Filing-of-Allied-Health-Professionals-Agreement-2025.pdf)

The two agreement fingerprints match the source registry. The signed scans
resolve OCR ambiguities in the nursing and later allied-health columns.
The prior 54 visually reviewed December 2025 allied-health amounts match
the same held agreement and are reused. The installed exporter read the
204 figures outside the checkout from the built source distribution.
All 102 installed module files matched the distribution. Thirteen
focused tests passed on Python 3.15.2. The wage input SHA-256 is
`8b7ada6aa722a765dc743ad51c1be83657ee04a53f5c0f94d6d20fc663627a2f`.

## Tasmanian ambulance wages — 3 December 2026

The [wage candidates](../../reviews/workforce-tas-ambulance-wage-source-rates.json)
retain 67 printed salary rows for each of the 1 December 2026 and
1 September 2027 first-full-pay-period triggers. Five 1 December 2025
amounts retain the former Intensive Care Paramedic increments 03–07.
Former increments 01 and 02 moved to 03 and 04 at that trigger.
Clause 8.20(ii) moves 03–07 to revised 01–05 at the first full pay period
on or after registration. The four new streams also start at the
registration-triggered period. Table 2 already includes the scheduled
adjustments. The Clinical Support Officer amounts use the former row
labels with a review note for the merged classification cells.
[Filed agreement, clauses 7–8 and Schedule 1](https://www.tic.tas.gov.au/__data/assets/pdf_file/0010/929305/Ambulance-Tasmania-Industrial-Agreement-2025-Redacted.pdf#page=4)

The portfolio links the existing Intensive Care Paramedic scope to five
held editions. The Commission approved agreement operation from 1 July 2025
through 30 June 2028, cancelled the 2022 agreement and referred the
2025 agreement for registration. The award order and variation reasons
describe some August commencement dates differently. Resolve the
registration and applicable payroll boundaries for any transition case.
The [held wage batch](#held-public-wage-schedules--3-december-2026)
adds the other December 2025 salary rows. The registration-triggered
salary column still needs a verified registration and payroll boundary.
[Filing reasons](https://www.tic.tas.gov.au/__data/assets/pdf_file/0006/929094/2026-TASIC-47-T15376-of-2026-Filing-of-the-Ambulance-Tasmania-Industrial-Agreement-2025.pdf#page=2)
· [Award variation reasons](https://www.tic.tas.gov.au/__data/assets/pdf_file/0003/929091/2025-TASIC-46-T15375-of-2026-Variation-of-Ambulance-Tasmania-Award.pdf#page=2)

All five held PDFs matched their registry fingerprints. The installed
exporter read 139 rows from the source distribution outside the checkout.
All 102 installed module files matched the distribution. Fourteen focused
tests passed on Python 3.15.2. Wage input SHA-256
`0ef6e7155bef98172a5e8f11065fc38c8d00cadc27a18494e4bdc67de6b2c509`.
[Installed fortnight replay](../workforce-conditions-costing-v2_20261106/plan.md#tasmanian-ambulance-fortnightly-salary--3-december-2026)

## Held public wage schedules — 3 December 2026

One [wage candidate file](../../reviews/workforce-held-public-wage-source-rates.json)
binds 470 amounts from four held public agreements to their sources and quoted
units. Each printed salary row retains its classification and trigger.

| Source | Coverage | Amounts |
| --- | --- | ---: |
| [NT public sector, Schedule 11 Part A](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=236) | 33 Administrative and Executive Officer rows across four salary columns | 132 |
| [NT Aboriginal Health Practitioner, Schedule C](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1604663/northern-territory-public-sector-aboriginal-health-practitioner-2025-2029-enterprise-agreement.PDF#page=122) | 31 rows across Classes 1–8 and four salary columns | 124 |
| [NT nurses and midwives, Schedule 3](https://ocpe.nt.gov.au/media/documents/nt-public-sector-employment-information-about-ntps-employment/information-about-ntps-employment/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF#page=114) | 38 annual salary rows and four corrected student rows across four dates | 168 |
| [Tasmanian ambulance, Schedule 1 Table 1](https://www.tic.tas.gov.au/__data/assets/pdf_file/0010/929305/Ambulance-Tasmania-Industrial-Agreement-2025-Redacted.pdf#page=20) | 46 remaining salary rows for the December 2025 trigger, plus five already held in the earlier file | 46 |

The NT general agreement uses a fixed 17 November 2025 date and an August 10
first-full-pay-period trigger in each subsequent year. The Aboriginal Health
Practitioner agreement uses the August 10 trigger for all four increases. The
citations retain the different dates printed above the salary columns. The
2028 general rates remain subject to the CPI provision in clause 35.3(d).

The nursing annual base figures retain the clause 19.1 triggers, original
table dates and corrected dates from the salary-date undertaking. The
separate student undertaking supplies annual fixed-period figures and
casual hourly figures on its printed dates. The 2025 third-year student
casual rate is AUD 38.99 per hour. Appointment, progression, retrospective
eligibility and actual payroll boundaries still need scoped evidence.
[Salary-date undertaking](https://ocpe.nt.gov.au/media/documents/nt-public-sector-employment-information-about-ntps-employment/information-about-ntps-employment/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF#page=120)
· [Student-rate undertaking](https://ocpe.nt.gov.au/media/documents/nt-public-sector-employment-information-about-ntps-employment/information-about-ntps-employment/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF#page=122)

All four PDF fingerprints matched their registry records. The installed
exporter read all 470 rows from the source distribution outside the checkout.
The 102 installed module files matched the distribution. Eleven focused tests
passed on Python 3.15.2. Wage input SHA-256
`0552931ea232cdb532ffc5bd9998758bf86f4e64373f06dee86fab70b98e0a63`.
[NT fortnight replay](../workforce-conditions-costing-v2_20261106/plan.md#nt-administrative-fortnightly-salary--3-december-2026)

## Recovered sources and Queensland award minimums — 3 December 2026

The registry now records held copies of five linked editions. The Queensland
Registrar certified the HPDO award reprint on 11 September 2026 with operation
from 1 September. The Tasmanian Commission's rural medical filing reasons
record the separate 31 July 2024 approval and retrospective 1 July 2022
commencement. The Registry retains the 30 December 2024 nominal expiry.
[Queensland award reprint](https://www.qirc.qld.gov.au/sites/default/files/2026-09/health_practitioners_010926.pdf)
· [Tasmanian filing reasons, paragraph 7](https://www.tic.tas.gov.au/__data/assets/pdf_file/0003/771438/2024-TASIC-15-T15145-of-2024-Filing-of-the-Rural-Medical-Practitioners-Tasmanian-State-Service-Agreement-2022.pdf#page=4)

Fresh captures of the 2021 VCGS bioinformatics position description, the
2022 laboratory technician position description and the 2023 MCRI Athena
SWAN report match the retained copies. These documents establish the specific
advertised roles and institutional context. The original two Victorian
study inputs still need their dated source descriptions and wage evidence.
[2021 position description](https://static.ethicaljobs.com.au/media/1624405276_2j6YL_.pdf)
· [2022 position description](https://static.ethicaljobs.com.au/media/1656291062_kDFQF_.pdf)
· [MCRI report](https://sciencegenderequity.org.au/wp-content/uploads/2024/03/Murdoch-Childrens-Research-Institute-Athena-Swan-Bronze-Award-Application.pdf)

The [award wage candidates](../../reviews/workforce-qld-hpdo-award-source-rates.json)
retain all 39 HP and 22 dental officer fortnightly minimums in clause 12.3.
The adjacent annual amounts are the award's reference equivalents. The
candidate file uses the payable fortnightly column and cites the marked
points and age-based eligibility. The calendar date identifies the reprint.
An applicable instrument, appointment and actual pay period govern acceptance.
[Pay table, PDF pp. 16–18](https://www.qirc.qld.gov.au/sites/default/files/2026-09/health_practitioners_010926.pdf#page=16)

The installed exporter read all 61 candidates from the source distribution.
All 102 installed module files matched the distribution. The five held source
fingerprints matched the original bytes. Seventeen focused tests passed on
Python 3.15.2. Wage input SHA-256
`1f05a1b3b3a12d8062e3e77934e021ee30e51cd501543bee56e1bfab3fbf4ae4`.
[Weekend pricing replay](../workforce-conditions-costing-v2_20261106/plan.md#queensland-dental-casual-weekend-award-floor--3-december-2026)

The source follow-up report now has four editions requiring byte recovery.
They are the two Queensland Health wage pages, the Tasmanian general
medical predecessor agreement and the journal's published supplement.
The retained scope and applicability actions are separate from this count.


### Queensland Health support wage schedules — 3 December 2026

The [candidate batch](../../reviews/workforce-qld-support-wage-source-rates.json)
contains 339 published fortnightly amounts across nine tables. Each September
2025, 2026 and 2027 column has 43 health-workforce, 30 public-service operational
and 40 hospital-and-health-service operational rates. It retains the table ID,
classified pay point, notes and printed date. The two registered fingerprints
identify the retained extracts of the rendered payable columns. The earlier
403 responses concerned direct HTML retrieval. All 113 payable rates and notes
for September 2026 matched the earlier rendered capture. The 2027 amounts
remain subject to later adjustments.

The ABS released the March 2026 Brisbane all-groups annual CPI of 4.7% on
29 April. The first 3% agreement increase left a 1.7 percentage-point
difference. Clauses 18.1–18.4 of HWF EB3 and clauses 2.1.1–2.1.11 of EB12 cap
the first adjustment at 0.5 percentage points and compound it into later rates
where eligibility crystallises. The award comparison, qualification and
progression rules still depend on the declared appointment.
[ABS March release](https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/mar-2026)
· [HWF EB3](https://www.qirc.qld.gov.au/sites/default/files/2026-01/2026_cb159.pdf)
· [EB12](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb157.pdf)

A comparison of all 339 published amounts with the corresponding certified
schedule scaled by `1.035 / 1.03` found 306 within AUD 0.10. Twenty-one
September 2026 operational rows carry note 2 and differ by up to AUD 21.80
when rounded to cents. The other 12 differences beyond AUD 0.10 are at most
AUD 0.15. The batch retains the exact printed amounts and date-specific notes,
including HWF3.8 Transitionary and the separate 4E increments.
[Health-workforce wage tables](https://www.health.qld.gov.au/hrpolicies/wage-rates/aboriginal-torres-strait-hw)
· [Operational wage tables](https://www.health.qld.gov.au/hrpolicies/wage-rates/operational)


### Queensland operational award floors — 3 December 2026

The [selected wage batch](../../reviews/workforce-qld-operational-award-source-rates.json)
holds all 67 payable fortnightly amounts from clause 12.3(d) of both
1 September 2026 reprints. The public service award has 28 operational points
and the hospital and health service award has 39. The reprints are signed
11 September. The ruling was delivered 4 September with a 1 September
operative date and gives a 4.75% full-time adult award increase, subject to
its exceptions. The dates of the instruments and actual appointment inputs
remain separate.
[Public service award, pp. 24–25](https://www.qirc.qld.gov.au/sites/default/files/2026-09/qld_public_service_010926.pdf#page=24)
· [Hospital and health service award, pp. 22–23](https://www.qirc.qld.gov.au/sites/default/files/2026-09/hospital_health_010926.pdf#page=22)
· [State Wage Case ruling](https://www.qirc.qld.gov.au/sites/default/files/2026-09/2026_b59_b60_declaration_0.pdf)

Of the 70 employer rows for September 2026, 66 have the same printed level
and numbered pay point in their own award stream. All 20 of these rows with
note 2 equal the award amounts. The other 46 exceed their corresponding
award amounts. Four EB12 4E rows have a different label from the award rows.
The remaining note 2 amount, HHS OO2.4E at AUD 2,732, equals HHS award Level 2
point 5 numerically. That comparison retains both labels and leaves the
individual classification and experience progression to the case review.
[Queensland Health operational rates](https://www.health.qld.gov.au/hrpolicies/wage-rates/operational)
· [EB12 clauses 2.2 and 13.1](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb157.pdf)


### Northern Territory medical salary spine — 3 December 2026

The [Schedule 1.1 batch](../../reviews/workforce-nt-medical-wage-source-rates.json)
contains all 124 annual salary entries across 31 groupings and four columns.
The groupings cover MO1–MO13, VT1–VT8, Fellow and SMO1–SMO9. The batch retains
the listed aliases, including the separately reviewed rural transitions.
It carries 23 further rates from the dated January 2025 comparison column.
The eight vocational-trainee transition figures remain in the source
comparison. Review the previous classification and the clause 21 transition
before selecting a historical rate.
[Approved agreement, Schedule 1.1, PDF pp. 137–138](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=137)

Approval was on 13 October 2026 and operation began on 20 October. Clause 21
states a 12 March 2026 salary-effective date and three later first-full-pay-
period triggers on or after 1 January 2027, 2028 and 2029. Its commencement
and back-payment provisions require employment scope and a pay calendar.
Clause 47.1(a) gives the 38-hour ordinary full-time reference linked to the
124 current-agreement amounts. The earlier retrieval vacancy scope and the
full Schedule 1.1 comparison each retain their own register record. Both
records identify the same held agreement bytes. The current issuer URL
returned HTTP 403 during retrieval, so the extraction used the existing
SHA-256-verified approval copy.
[Salary and transition clauses, PDF pp. 30–32](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=30)

### Northern Territory medical allowance schedules — 3 December 2026

The initial Schedule 1.2 intake captured **163 printed AUD amounts across
33 rows** in the held AE534347 agreement. The current
[allowance candidate](../../reviews/workforce-nt-medical-allowance-source-rates.json)
incorporates the signed undertaking below and uses four shared date grids.
It records the unit, payment basis, scope and clause for each row. The first
Professional Development comparison follows the first full pay period of
2025. The Community Language rates have their own stated calendar dates and
refer to NTPS Schedule 11 Part B.

The source registry retains the agreement's 13 October 2026 approval,
20 October commencement and the separate printed 12 March rate date. The
retained PDF matches the registered SHA-256. The candidate preserves the
separate fortnightly and lump-sum payment bases.

The meal and First Roster on-call allowances require the applicable
Commissioner Determination 1. The Professional Development rows record the
leave quantities. Review clause 36 for the separate reimbursement of up to
AUD 3,000 and up to five travel days for eligible remote appointments. Actual
costing requires the applicable paid duty, appointment scope and pay calendar.
[Schedule 1.2, PDF pp. 139–141](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=139)

### NT Commissioner Determination 1 of 2026 — 3 December 2026

The [determination candidate](../../reviews/workforce-nt-medical-determination-source-rates.json)
binds the verified reissue to two published amounts. The Commissioner
signed it on **9 April 2026**. Page 1 provides for the difference between
reviewed entitlement and credits for eligible work from **1 January through
8 April 2026**. It also preserves any authorised agency rate that applies to
the payment.

| Published row | Rate |
| --- | ---: |
| Overtime Meal Allowance under By-law 25 | AUD 27.00 per break |
| Medical Officers on call under the 2022–2025 agreement, clause 48.8(b) | AUD 5.02 per hour |

The successor medical agreement uses the Commissioner's meal rate for the
eligibility in clauses 38 and 48.13. Its First Roster clause 51.9(b) refers to
the annual determination through Schedule 1.2. The 2026 determination's
medical hourly row retains its predecessor-clause citation and a scoped
follow-up for current appointments. Future amounts require their dated
determination. The public index returned HTTP 403 over the CLI and the
retained issuer PDF matched its recorded fingerprint.
[Re-issued Determination 1, PDF pp. 1–2](https://ocpe.nt.gov.au/__data/assets/pdf_file/0010/1605979/determination1-2026-re-issued-annual-review-allowances.PDF#page=1)

### NT specialist fixed hourly callbacks — 3 December 2026

The [specialist callback candidate](../../reviews/workforce-nt-medical-callback-source-rates.json)
binds nine classifications and **45 printed amounts** to the held AE534347
agreement. It retains the nine January 2025 comparisons, the stated
12 March 2026 rate date and the three later first-full-pay-period triggers.
The source record preserves the separate October approval and commencement.

Clause 48.16 and the table title specify hourly rates for a Specialist
recalled to the workplace on First Roster. The table columns display annual
abbreviations. The candidate uses the operative hourly unit and retains
the printed amounts, including the SMO2.1 hourly rate of AUD 147 in the
12 March 2026 column. The standby allowance has its own determination and
appointment scope.
[NT medical agreement, PDF pp. 62–63](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=62)

### Signed NT medical allowance undertaking — 3 December 2026

The approval decision incorporates the 22 September 2026 undertaking as
agreement terms. A visual readback of Annexure A compared the ten affected
rows with the earlier page 140 intake. The candidate uses the 20 replacement
2028 and 2029 amounts at the first full pay periods. Clause 32.6 starts on
12 March 2026 and has four rate columns. The three 2025 cells are marked
inapplicable in the undertaking and have no amount in the candidate.

The candidate contains 160 numeric amounts across the same 33 allowances.
The Senior Rural Medical Practitioner pathway in clause 33.1(b) covers
RL4.1–RL4.6. The Senior Staff Specialist pathway retains the SMO2.1–SMO2.3
ratings and the clause 32.3 regional or remote duty requirement. The
agreement and undertaking share the same held PDF fingerprint.
[Approval and signed undertaking, PDF pp. 1–4](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=1)

Twenty-seven focused checks passed. The installed successor command
reproduced all 47 numeric Annexure A cells from the new source archive and
exported data fingerprint
`97086d7d702ddff46c6ef4a6f603c753a7115989d62f51773ac468e18afb3a98`.
The archive's 104 runtime modules matched the previously qualified wheel.

### Held counterparts for historical filename leads — 4 December 2026

The [historical register](../../reviews/source-candidate-register-20261106.json)
now links five filename leads to existing held Commission source identities
and their SHA-256 fingerprints: Queensland's
2023 agreement endpoint and three 2022 award reprints, and Western Australia's
2016 medical-practitioners agreement. The five private PDF fingerprints match
their source records. The original map wording is retained.

The held `hospital_health_010922.pdf` is a General Employees Award reprint;
the historical map calls that filename a certified agreement. The official
file's title and this discrepancy are recorded separately. The agreement
filename `2023_cb41.pdf` is an endpoint of a mapped range, not proof that
every file in that range was held. None of the five links proves the original
study copy's bytes, worker eligibility or actual applicability. The historic
references remain unheld and unresolved; no default costing is enabled.

The follow-up compares linked fingerprints with source metadata when present
and marks absent links in a partial handoff; it does not read the PDFs. Three
focused cases passed on Python 3.15.2, including the mismatch rejection and
partial-handoff behavior. A
separately installed wheel produced the same report bytes as the checkout;
the other 64 historical entries and all source-scope decisions were unchanged.
The wheel SHA-256 is
`1f540cc9b197f80121be7c2236e0cf1cc60f74584ce993afa37ec18bda63e191`.

### SA salaried interim award editions — 4 December 2026

The historical June 2020 filename now has a complete hash-verified archive
counterpart, and two later tribunal catalogue editions are held. The original
study bytes, classification, source reuse rights and individual applicability
remain unresolved. The three salary schedules state first-pay-period triggers
in 2019, 2021 and 2022; none of six workbook endpoints exactly matches an
amount in the checked corresponding stream tables. The comparison and PDF
qualification limits are recorded in the [SA reconciliation](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md).
The 2019-, 2021- and 2022-trigger award schedules were imported privately as
three batches of 125 unaccepted minimum-rate candidates. Two PDF readers
agreed on their page, classification, printed order and amount; reuse rights,
the original study-copy identity and worker applicability remain open.

### Historical source links and WA salary schedules — 17 December 2026

Eight more entries in the [historical register](../../reviews/source-candidate-register-20261106.json)
now link to eleven held files. Their bytes matched the registered SHA-256
values. The installed follow-up report matched 19 links across 14 of the
69 historical entries and verified all 47 input fingerprints. Original map
labels, paths, jurisdiction headings and applicability decisions are unchanged.

- HIST-002, 008 and 013 link to the later NSW professional award and two
  rescinded TESL documents. The latter two concern funding and leave.
- HIST-033 links to the signed SA medical agreement. HIST-050 links to the
  Victorian specialist agreement with the matching parties and period.
- HIST-062 remains under WA. The possible counterpart, [2022 FWCA 4030](https://moynehealth.vic.gov.au/wp-content/uploads/2023/07/2021-2025-Medical-Scientists-Pharmacists-and-Psychologists-Victorian-Public-Sector-Single-Interest-Employers-Enterprise-Agr.pdf#page=1),
  identifies Victoria. The original file still needs identification.
- HIST-063 separates the WA medical registration order from the later
  variation. HIST-067 links the corrected 2020, registered 2022 and
  succeeding 2024 PACTS agreements in order.

The [private schedule replay](../workforce-conditions-costing-v2_20261106/plan.md#wa-pacts-schedules-13--17-december-2026)
identified a discrepancy for G-1/2.7. In the 2022 agreement, 68 of 69
existing rates agree with the 2021 column of the corrected predecessor.
The correcting order on PDF page 4 addresses another amount. Retain both
printed amounts pending source clarification. The next comparison matched
all 64 continuing classifications and the five junior comparison values in
clause 21.10. The junior transition requires separate review at registration.

Three focused source follow-up tests passed on Python 3.15.2. The installed
report retains 419 fine scopes and references for all 576 screening cells.
All 576 remain excluded from default costing. The links do not establish
study-copy identity, reuse rights or individual coverage.

### WA PACTS predecessor and salary corrections — 17 December 2026

The [WAIRC register](https://www.wairc.wa.gov.au/resources/agreements?id=WAH024)
records registration on 18 September 2018 and replacement on 30 December
2020. Clause 6 gives a nominal expiry of 30 June 2020. HIST-067 now links
the four editions in order. Its original study copy remains unverified.

The [2018 agreement and correcting order](https://downloads.wairc.wa.gov.au/agreements/wah024.pdf#page=2)
contain three amendments to the 2018 column. The private comparison retains
the printed entries for G-9.2, P-1.3 and P-6.1 and applies the replacements
from Table One of 2018 WAIRC 00852. OCR of the rendered pages matched all 207
amounts on PDF pages 123–126 and the three correction pairs. All 138 dated
increases then agreed with the 2018 and 2019 headings.

Of the 69 final 2019 values, 68 match the existing-rate column in the
[2020 agreement](https://downloads.wairc.wa.gov.au/agreements/wah028.pdf#page=154).
For P-1.1, the 2020 dated figure agrees with the preceding dated figure plus
the stated increase. Its comparison column is two dollars lower than the
2019 figure. Retain both printed values. The separate G-1/2.7 difference
between 2021 and the next agreement remains unresolved. Neither discrepancy
authorises changing a published value.

The installed package rejected all 138 unreviewed quotes for accepted use.
A fictional full-time replay matched static and dated one-hour prices for
all 138 entries and 69 within-edition changes. It applied the later of
registration and the salary date under the selected scenario, using the
38-hour average in clause 15.1(b) and the divisor in clause 18.8(b)–(c).
Individual coverage and retrospective payments still require review.

Four focused portfolio tests passed on Python 3.15.2. The installed
successor linked 606 dated candidates across four WA editions, including
335 within-edition changes in the combined replays. The earlier three
batches, workbook crosswalk and all 576 default exclusions were unchanged.
The review matched 47 input fingerprints and 20 source links for 14 of
69 historical leads. The candidate data SHA-256 is
`ce819c858a22f7ab6a1c1eb613430b041291082b98adffb7ccd9a54689310f4a`.

### NSW award editions and laboratory classifications — 17 December 2026

- [x] Reconcile eight archived awards and two NSW Health documents with
  historical references and pay points. Compare the installed handoff.

The [historical register](../../reviews/source-candidate-register-20261106.json)
now has 30 checked links for 23 of 69 leads. The eight archived copies matched
their SHA-256 and archive catalogue digests. They retain separate capture and
retrieval times and unverified authority. The salary bulletin and specialist
determination matched their issuer-copy hashes. Their retrieval times use the
retained download completion timestamps in UTC. The bulletin was published
on 20 September 2022 and later rescinded.

The [NSW inventory](../../reviews/workforce-nsw-public-fine-scopes.json)
adds six pay points for technical officers, hospital scientists and staff
transferred from the Division of Analytical Laboratories. The last group
has a separate table. The [workbook reconciliation](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md)
retains the mixed years in the bioinformatics and administration rows and
the difference between Staff Specialist 5 and Senior. Employer, classification,
first full pay period and original study-copy identity remain unresolved.

On Python 3.15.2, 24 focused tests passed. The installed provider read the
source distribution outside the checkout and reproduced the follow-up report
byte for byte. All 47 input hashes matched. Using fictional pay periods, the
13 NSW candidate quotes matched the printed columns in their original units
across 11 review scopes. The three specialist prices also matched the salary
bulletin. The combined inventory contains 425 review scopes and 273 source
records. All 576 broad default exclusions and 25 workbook references remain
unchanged. No PDF or workbook is distributed.

### NT medical meal rate for the successor agreement — 17 December 2026

The Schedule 1.2 reference `meal-allowance` resolves to the 2026 reissue's
`overtime-meal` row for reviewed occasions from 20 October to 31 December
2026 without an agency override. The [agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=51)
supplies the conditions on PDF pages 51 and 62 and the rate reference on
page 139. The [reissue](../../reviews/workforce-nt-medical-determination-source-rates.json)
supplies AUD 27 per break. The method checks both source fingerprints and
requires separate verified coverage for the appointment. The agreement's
four timing paths and the weekend or holiday overtime provision share
one price and one occasion identity.

Both candidate files matched the verified combined export byte hashes.
The earlier Schedule 1.2 export predates the signed rural correction. Its
two external references match the current file. The new method leaves the
original references in the versioned inputs. Only the meal reference has
a reviewed successor pricing path for this interval. The First Roster
predecessor citation, actual appointment, overrides and future determinations
remain separate decisions. No new payroll evidence was acquired.

[Method and qualification](../workforce-conditions-costing-v2_20261106/plan.md#nt-medical-meal-occasions--17-december-2026)

### Queensland Ambulance qualified ACP increments — 17 December 2026

- [x] Trace all seven Level 2 Band 2 increments to the September 2026
  source chain and check that the existing example retains its scope.

The [qualified ACP inventory](../../reviews/workforce-qas-acp-qualified-fine-scope.json)
now links Level 2 Band 2 Increments 1–7 to the [QAS agreement](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=53),
the [September award](https://www.qirc.qld.gov.au/sites/default/files/2026-09/ambulance_service_010926.pdf#page=17)
and the [updated salary schedule](https://www.ambulance.qld.gov.au/__data/assets/pdf_file/0034/484918/Schedule-1-Updated-Wage-rates-2026.pdf).
Schedule 3 distinguishes the two Band 1 internship steps from qualified
practice at Band 2, including its senior increments. An increment number
alone cannot determine the corresponding award point. Check recognised
service, advancement evidence and classification against the award.

All three held PDFs matched their registered fingerprints. Across both
pages of the updated schedule, the private intake retained 50 increments
on three dates and 300 printed amounts. Each annual reference agreed with
the rounded conversion in the table note. The annual column stays separate
from fortnightly pay. Review commencement, retrospective authority and later
CPI updates for each date. Only Increment 1 retains a synthetic reference.
Actual employment type, work pattern and end date remain open for all seven.

The installed follow-up report contains 431 scopes and 660 links. The
six new scopes link to the same Queensland public ambulance cell. Its
default remains excluded, as do all other broad screens.
[Cost comparisons](../workforce-conditions-costing-v2_20261106/plan.md#queensland-ambulance-base-rate-comparisons--17-december-2026)

### Queensland Ambulance night allowance benchmark — 17 December 2026

- [x] Check the [Increment 5 benchmark](../../../examples/dapane/qas-night-reference-release.json)
  for the [standalone night calculation](../../../docs/unit_quote_cli.md#queensland-ambulance-night-coverage).

The held [agreement, PDF page 15](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=15)
specifies the clause 26.2 benchmark from 1 March 2026. The calculation
uses only the reviewed September window. We checked the updated Schedule 1
page 1 fortnight column against the retained extraction and verified
the original agreement, award and schedule hashes. Increment 5 has a
separate source ID from Increment 1 and shares its schedule fingerprint.
The two records cover only their own reference cells.

The installed handoff verified 47 metadata inputs. Of 279 source IDs,
243 matched 240 of the 273 registered files. The same 33 files remain
absent across 40 fine scopes. Of 576 broad combinations, 542 have every
linked file, five have a mix of complete and incomplete scopes and 29
have a missing file in every linked scope. File verification leaves all
576 default exclusions intact. The 431 fine scopes and 660 links are
unchanged. Actual appointments, pay periods and work patterns still
need their own evidence.

### Queensland Ambulance role and pay point review — 17 December 2026

- [x] Link named Schedule 3 roles to the September 2026 pay points and
  verify that the existing references remain separate.

The [role inventory](../../reviews/workforce-qas-role-fine-scopes.json)
adds 39 role and increment combinations across 24 pay points to the
existing seven qualified ACP steps. The
[agreement, Schedule 3, PDF pages 48–57](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=48)
identifies the roles. We matched each point to the 1 September 2026
column in the [updated salary schedule](https://www.ambulance.qld.gov.au/__data/assets/pdf_file/0034/484918/Schedule-1-Updated-Wage-rates-2026.pdf).
The [review record](../../reviews/workforce-qas-instruments.json) shares
the schedule fingerprint with the two benchmark references. Neither
benchmark supplies a rate to the new roles.

- Level 1 includes fixed ambulance officer placements, dispatcher,
  cadet and patient transport routes. Check dispatch duties above
  Increment 3. The designated Certificate IV transport position requires
  appointment. Cadet higher duties at Increment 5 remain separate.
- Level 2 Band 1 covers the two internship steps. At Level 3 Band 1,
  the critical care internship and extended advanced care route share
  the first point. Keep their appointment and qualification tests distinct.
  Level 3 Bands 2 and 3 distinguish qualified and extended critical care.
- Level 4 Band 2 includes the first three operations centre supervisor
  steps. Of the 50 pay points, 31 now have a named role. Two restricted
  senior steps and 17 points with only general descriptions still need
  evidence of placement. Service alone does not establish progression.

On Python 3.15.2, 32 focused tests passed. The installed report and
source archive retained 470 scopes and 699 links across the same 576
broad combinations. All remain excluded by default. Of 280 source IDs,
244 matched 240 of the 273 registered files. The missing 33 files still
affect 40 scopes. We checked all 48 metadata inputs and reproduced the
prior handoff after removing the new links, roles and their source
metadata. The workbook crosswalks, 3,281 wage rows and 75 allowance
rows were unchanged. Employment type, work pattern, end date and actual
worker eligibility remain unresolved for every new role.

### Verify the files behind selected candidate rows — 17 December 2026

- [x] Trace source file gaps directly from costing inputs, including
  allowances with no occupation link.

The [installed file check](../../../docs/source_candidate_links.md#check-the-files-used-by-a-costing-candidate)
followed 77 source IDs to 75 distinct originals. Of those, 73 matched.
The missing NT medical agreement affects 147 wage and 42 allowance rows.
The reissued NT determination affects two allowance rows despite having
no fine scope link. The retained extracts remain separate evidence.
The historical-only selection matched all 17 files for 67 wage rows.

The full register still lacks 33 of 273 files. Its scope and file reports
matched the prior release byte for byte. The candidate check also covers
ten superannuation documents registered separately. All ten matched.
No worker eligibility or default exclusion changed.

### NT allowance determination and nursing rates — 18 December 2026

- [x] Recover the registered reissue and check its two medical references
  and five nursing on-call rates against the corresponding schedules.

The [standard archive capture](https://web.archive.org/web/20261207214027/https://ocpe.nt.gov.au/__data/assets/pdf_file/0010/1605979/determination1-2026-re-issued-annual-review-allowances.PDF)
matched the archive digest and the registered SHA-256 for
`nt-allowances-determination-reissued-held`. The signed page reads 9 April
2026. OCR misread the handwritten day. Page 2 confirms the meal rate per
break and the medical on-call rate per hour. The latter cites the earlier
medical agreement. Its use under the successor remains unresolved. For
1 January through 8 April, retain the difference review and check prior
payments and any authorised agency rates.

Page 3 lists three general nursing alternatives and two hourly rates for
operating theatre staff at Katherine and Gove District Hospitals.
[AE520978, clause 50.8 and Schedule 3 Table 4](https://ocpe.nt.gov.au/media/documents/nt-public-sector-employment-information-about-ntps-employment/information-about-ntps-employment/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF#page=52)
distinguishes a period between shifts from a day and a night covering 24
hours. Table 4 on PDF page 116 has three earlier numeric columns. Retain
all 15 amounts for comparison only. The later CPI references supply no
printed rate. Review the operative instrument, written direction, grade,
readiness, site, holiday boundaries and competing payments for each case.

The installed register check now matches 241 of 273 fingerprints and
245 of 280 source IDs. The remaining 32 files affect 40 detailed scopes.
The original costing selection matches 74 of 75 files. The missing
[NT medical agreement AE534347](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf)
accounts for 147 wage rows and 42 allowance rows. All 576 default pricing
exclusions remain in force.

### NT health allowance crosswalk — 18 December 2026

- [x] Account for all entries on pages 2–4 of the
  [reissued determination](#nt-allowance-determination-and-nursing-rates--18-december-2026)
  and cross-check the relevant health rows against the
  [registered NTPS agreement](../../reviews/workforce-nt-public-role-sources.json).

Of 46 printed amounts, the existing batches held seven. The private
review adds 19 measured or duty rates and 12 annual amounts. Six utility
and trade amounts fall outside this selection. The clothing maximum
and weekly minimum wage are limits. The remaining entry refers earlier
employees to separate Northern Territory Allowance determinations
without stating an amount.

Schedule 11 Part B of the 2025–29 agreement (PDF pages 242–243) supplies
five columns for three on-call rows, two community language rows and
all 14 Department of Health Schedule 3 rows. Part C (PDF page 245)
supplies 11 earlier expense amounts. Preserve these 106 cells for
comparison. Eight community language cells across four dates agree with
the medical transcription. The two development amounts in the Part C
note agree with the reissue. Neither check replaces the original medical
agreement or establishes appointment coverage.

Keep these decisions open before applying any amount.

- Compare the Part B dates with the first full pay periods under clause
  35.3 and review the separate annual adjustment under clause 35.4.
- Check Schedule 3 clause 14 for the on-call alternatives, weighted
  standby time, competing payments and the By-law 38 ceiling. Check
  clauses 63–64 separately for Aboriginal health practitioners.
- The table cites clause 8.7(a) both per body and per post-mortem.
  Schedule 3 clause 8.8(a) describes the latter. Resolve the discrepancy
  before use. Preserve the once-per-body limit and classification review.
- For development, review service at 1 January, approval, claims,
  part-time hours and the air travel limit in clause 38.3. For electricity,
  check clause 45.4 for dwelling, locality, metering, dependants or
  after-hours work, service and part-time hours.

### NT health standby evidence — 18 December 2026

- [x] Compare the two standby provisions against their held PDF editions.
  Keep appointment and ceiling reviews open.

The [source register](../../reviews/workforce-public-sector-sources.json)
identifies the two editions checked by SHA-256. In the NTPS 2025–29
agreement, Schedule 3 clause 14 spans PDF pages 180–181. In the Aboriginal
Health Practitioner 2025–29 agreement, clauses 63–64 span PDF pages
58–59. The text on those pages supports the same timing calculation for
home standby. Each has a different on-call reference and separate
attendance provisions. Keep the agreement identity with each request.

For each case confirm instrument coverage, prior roster approval, the
instruction before ceasing duty, immediate availability at home outside
ordinary hours and compliance throughout the restriction. Review all
payments for the same time and resolve the hourly limit under By-law 38.
Neither the determination's on-call rates nor a medical Immediate Roster
rate establishes the ordinary basis for this calculation. Both registered
sources retain unresolved appointment coverage.

### NT health hours and Schedule D — 18 December 2026

- [x] Link the full-time reference to the 124
  [practitioner salary records](../../reviews/workforce-held-public-wage-source-rates.json)
  and reconcile Schedule D separately.

In AE532390, clause 21.1 (PDF page 23) states 38 ordinary hours per
week for a full-time employee. Clauses 54.1 and 55.2 (pages 48–49)
describe cycles and shifts. Clause 37.4 (page 34) uses 12/313 of the
annual salary per fortnight. The NTPS 2025–29 agreement has the same
conversion in clause 35.5 (page 39). Clause 56.1 (page 59) lists 36.75,
37.5 and 38 hours depending on the applicable schedule. Check Schedule 3
clauses 9.2 and 11.2 (pages 176–177) and the actual appointment before
selecting a divisor. Do not assign the practitioner week across roles.

The private Schedule D comparison (AE532390, PDF pages 123–124) matched
all 33 printed amounts. Eleven agree numerically with the reissued
determination. Ten match the two NTPS community language rows. Twelve
match the nearest whole dollar from the stated fourth-point salary
percentages. This last comparison is a diagnostic. Keep the printed
amounts and check eligibility and payment dates separately.

Keep all 16 rows for comparison only. Resolve these differences first.

- Clause 47 refers to By-law 25. The schedule prints a meal amount per
  day and the determination uses a break. Check supply and notice.
- Schedule D and clause 61.1 refer to clause 62 for on-call duty. In the
  body, 62 covers ambulance duty and 63 covers on-call and standby.
  Check the exceptional approval for AHP6–8 and clause 64 separately.
- The language table cites 52 while clause 53 describes language duty.
  The first date differs from NTPS Schedule 11. Confirm direction and tier.
- Review clause 46 for non-casual status, approval, leave, higher duties,
  part-time hours and the mutually exclusive AHP3 categories. Check the
  dates against commencement and the pay calendar before use.

### ACT fortnightly salary review — 18 December 2026

- [x] Check the conversion clauses and the salary handoff for the six
  registered ACT nursing and other occupational agreements.

The [nursing and midwifery agreement](#act-nursing-and-midwifery-wages--3-december-2026)
gives the annual share in clause 12.3.1 on PDF page 19. For the
[five other agreements](#registered-act-role-wages--3-december-2026),
clause C3.3.1 gives the same fraction. The table identifies the pages in
the six files matched to the registered SHA-256 values.

| ACT agreement | Conversion page | Salary sequences | Annual amounts |
| --- | ---: | ---: | ---: |
| Nursing and midwifery | 19 | 61 | 183 |
| Health professional | 50 | 26 | 78 |
| Technical and other professionals | 49 | 5 | 20 |
| Support services | 51 | 7 | 28 |
| Administrative and related classifications | 46 | 12 | 60 |
| Ambulance service | 46 | 4 | 16 |
| Total | | 115 | 385 |

Each full fortnight uses 12/313 of annual pay. The
[installed comparison](../workforce-conditions-costing-v2_20261106/plan.md#first-full-salary-fortnight--18-december-2026)
used 76 fictional hours to isolate the conversion. Ordinary hours depend
on the position and roster. In particular, nursing clause 79.5 (PDF
page 61) supplies an overtime divisor. Check ordinary hours under clause
55 (PDF page 46) separately. Review the 44-hour ambulance roster terms
before using its base column. All six source scopes remain unresolved
for actual appointments.

### Tasmanian ambulance salary divisor — 18 December 2026

- [x] Check the agreement and award separately for the two scheduled
  columns and distinguish former classifications and registration dates.

The [agreement and filing record](#tasmanian-ambulance-wages--3-december-2026)
give 67 salary points for each of the December 2026 and September 2027
triggers. The agreement sets the annual amounts. Part II clause 2(a)
of the consolidated award (PDF page 15) converts each to a fortnight
using ten times the annual amount divided by the financial year's
Monday-to-Friday count. A weekday public holiday still counts. Keep
the award digest and clause alongside the agreement evidence.

The [installed replay](../workforce-conditions-costing-v2_20261106/plan.md#salary-across-financial-years--18-december-2026)
used both held files. All 134 scheduled amounts failed the unresolved
appointment check. With only the agreement treated as applicable, all
67 synthetic reviews still failed on award coverage. Keep the 51 earlier
December 2025 entries separate, including the five former Intensive
Care Paramedic increments. The current award alone cannot establish
the earlier basis. Confirm registration, the relevant August variation
date, actual payroll boundaries and classification before applying any
translation or rate to a person.

### Tasmanian salary conversion sources — 18 December 2026

- [x] Match the remaining Tasmanian salary schedules to dated primary
  award evidence, retaining the gaps for real appointments.

The [Tasmanian role register](../../reviews/workforce-tas-role-sources.json)
and [public sector register](../../reviews/workforce-public-sector-sources.json)
add seven Commission orders. For each original PDF, the archived capture
digest matched its index. The register preserves the issuer URL, capture
timestamp, local SHA-256, order date, clause and PDF page. Where an order
sets a pay-period trigger or several commencement dates, the order date
alone does not establish an effective day.

| Salary schedule | Consolidated order | Evidence for fortnightly conversion |
| --- | --- | --- |
| Ambulance, 51 former rows | S004 No. 3 of 2025 | Part II 2(a), page 13. Confirm registration and translation separately. |
| Allied health, 54 points across three dates | S177 No. 4 of 2025 and S085 No. 2 of 2025 | Part II 1(a), pages 10 and 11 respectively. Check agency under agreement 18.1 before selecting an award. |
| Medical, 36 rows | S099 No. 1 of 2025 | Part II 12(a), page 9. Review clause 32 on page 39 for training time. |
| Nursing, 14 points across three dates | S198 No. 6 of 2023, No. 4 of 2024 and No. 2 of 2025 | Part II 6(a), page 20 in each. Check part-time and casual terms separately on page 21. |

Ten existing review targets gained links. Keep S085 separate from the
Department of Health roles. All seven sources remain unresolved for real
appointments. The installed register matched 248 of 280 distinct files
covering 252 of 287 source IDs. The same 32 files remain outstanding.
The [salary replay](../workforce-conditions-costing-v2_20261106/plan.md#tasmanian-salary-schedule-checks--18-december-2026)
keeps comparisons separate from accepted employment conditions.

- [ ] Retain and fingerprint the later allied-health orders and review
  subsequent changes for the 108 December 2026 and September 2027 rows.
  The Commission text of [S177 No. 5 of 2026](https://www.tic.tas.gov.au/__data/assets/pdf_file/0010/904996/T15350-No-5-of-2026-Consolidated-Health-and-Human-Services-Tasmanian-State-Service-Award-S177-.pdf#page=9)
  and [S085 No. 6 of 2026](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/929041/T15379-No-6-of-2026-Consolidated-Tasmanian-State-Service-Award-S085.pdf#page=10)
  showed the same weekday rule. Neither later PDF was available in the
  checked archive. Recheck the applicable edition at the payroll date.

### Victorian specialist weekly units — 18 December 2026

- [x] Recheck both pathologist comparisons against Appendix 2 Table 1.1.

The [agreement](https://amavic.com.au/media/rppjzdei/amavic_medical-specialists-enterprise-agreement-2022-2026.pdf#page=126)
prints weekly rates for full-time specialists without additional private
practice income. The [historical input](../../reviews/workforce-historical-wage-source-rates.json)
had labelled both amounts as fortnightly. HM33 is AUD 4,797.50 per week
and HM41 is AUD 6,596.65 per week. Both pricing sheets multiply the rates
in V8 and X8 by 52. The workbook names Year 9, so the Year 1 lower bound
remains a comparison. The March 2022 trigger and November 2022 agreement
start remain distinct.

All 87 amounts across the 67 historical records were found on the cited
pages of 17 held editions, using OCR for scanned pages. This checks number
presence. The unit correction rests on the Table 1.1 heading and the
workbook formulas. All 29 portfolio tests passed. See the
[installed checks](../workforce-conditions-costing-v2_20261106/plan.md#victorian-specialist-unit-replay--18-december-2026).

### SA medical scientist and medical officer editions — 18 December 2026

- [x] Recover dated award schedules and distinguish them from the study copies.

Four [tribunal editions](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#dated-scientist-and-medical-officer-awards--18-december-2026)
now support four existing scopes. The archived medical officer filename
matches HIST-035. The scientist award records the wage decision named by
HIST-038. Both original study copies and their applicability remain unknown.

Poppler and MuPDF agreed on the 29 annual minimums in each of three
scientist schedules, 45 medical officer minimums in Schedule 1 Parts I–V
and 18 allowance prices across the scientist editions. None of the
respective salary tables contained the literal endpoints in V11, X11,
V14 or X14 on either workbook pricing sheet. Keep the originals intact.

The installed handoff matched 252 of 284 held fingerprints covering
256 of 291 source IDs. The same 32 files remain outstanding. All 470 fine
scopes, 699 links and 576 default exclusions remain intact. See the
[pricing replay](../workforce-conditions-costing-v2_20261106/plan.md#sa-first-pay-period-allowances--18-december-2026).

### Earlier SA scientist award copies — 18 December 2026

- [x] Check HIST-034 and retain the two later consolidations for comparison.

The [June 2020 capture](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#earlier-scientist-schedules--18-december-2026)
matches the filename. The study copy remains unavailable. For each of
the three editions, the downloaded bytes matched the archive digest and
passed PDF validation. Poppler and MuPDF agreed on all 35 prices per
edition. Changes in scope and salary have separate dates.

The installed source report matched 255 of 287 fingerprints across
259 of 294 source IDs. The same 32 files affect 40 detailed scopes.
Only the existing SA MeS1 reference gained links to the three editions.
All 576 broad decisions and 699 links to 470 detailed scopes are unchanged.

### South Australian scientist schedule dates — 18 December 2026

- [x] Distinguish the 2023, 2024 and July 2025 award copies by pay trigger.

The three [held copies](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#matching-schedules-to-pay-triggers--18-december-2026)
matched their archive digests and passed PDF checks. Poppler and MuPDF
agreed on all 105 prices. Only the existing SA MeS1 reference gained
these source links. HIST-038 retains unknown study-copy identity.
The installed register matched 258 of 290 fingerprints, covering 262 of
297 source IDs. The same 32 missing files affect 40 fine scopes. All
470 fine scopes and 699 broad links remain unchanged. The
[costing check](../workforce-conditions-costing-v2_20261106/plan.md#sa-scientist-schedule-continuity--18-december-2026)
keeps both 2025 editions without counting the same schedule twice.

### SA medical officer award editions — 18 December 2026

- [x] Connect the four intervening award editions to the retained endpoints and check both workbook cells.

The [schedule comparison](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#medical-officer-award-prices-by-pay-period--18-december-2026)
covers the six July triggers from 2021 through 2026. Two PDF readers
agreed on all 348 amounts. The July 2023 original has linearization
warnings. A separately checked copy gave identical text. The registry
keeps the original digest. HIST-035 retains unknown study-copy identity.
The four additional editions and the two endpoints link to three SA
consultant scopes. No annual minimum matched either workbook salary.

The installed handoff matched 262 of 294 distinct files covering 266 of
301 source IDs. The same 32 missing files affect 40 fine scopes. The
470 fine scopes and 699 broad links remain unchanged. Actual appointment
coverage and pay dates still need evidence.

### NSW laboratory salary schedules — 18 December 2026

- [x] Link five transferred grades, the part-time analyst and both
  hospital scientist series. Check the workbook endpoints on both sheets.

For each July trigger from 2021 through 2026 the private review traced
18 annual, one hourly and 16 weekly wages, plus one separate weekly
qualification allowance. Poppler and MuPDF agreed on 360 printed cells
including overlaps. The Commission's C9400, C9688 and C9901 records
also matched all 108 selected cells in the three corresponding archive
copies. The Commission's index links those records over HTTP. The
independent archived PDFs matched their capture digests. Archive records
remain unverified for costing. The [workbook comparison](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md#six-salary-columns-checked-on-18-december-2026)
retains the row 19 date mismatch and the original denominators.

The installed handoff matched 268 of 300 distinct files, covering 272
of 307 source IDs. Eight additional scopes bring the inventory to 478
with 707 links. The same 32 missing files affect 40 scopes. All 576 broad
combinations still default to exclusion. Transfer status, appointments,
progression, allowance qualifications and actual pay dates remain open.

### NSW principal hospital scientists — 18 December 2026

- [x] Trace the ten principal pay points and compare the advancement
  and allowance provisions across all six July triggers.

The private comparison used the same [nine source records](../../reviews/workforce-nsw-public-sources.json)
as the senior scale. Poppler and MuPDF agreed on all 100 printed principal
amounts including repeated columns. After matching the date headers,
60 distinct weekly amounts remained. The three Commission texts agreed
with the corresponding archived NSW Health tables. Keep the earlier
previous-rate comparison column out of the 2021 selection.

| July column | Principal scale in Table 1 | PDF pages checked |
| --- | --- | --- |
| 2021 | C9400 and archive | 12 |
| 2022 | Gazette volume 393 and archived NSW Health copy | 141 and 13–14 respectively |
| 2023 | C9688 and archive | 12–13 |
| 2024 | C9901 and archive | 14 |
| 2025 and 2026 | C10093 | 12–13 |

The additional principal scope brings the inventory to 479 scopes and 708
links. Of 300 files, 268 matched. The same 40 detailed scopes still lack
one or more files. Keep employee eligibility and equivalence decisions open.
See the [conditional price checks](../workforce-conditions-costing-v2_20261106/plan.md#senior-and-principal-scientist-progression--18-december-2026).

### NT annual allowance sources — 18 December 2026

- [x] Match eleven annual amounts to the agreement's separate timing
  and eligibility provisions. Source commit `44ca961` checks both editions.

On 18 December 2026 a second extraction of the
[reissued determination, PDF pages 3–4](https://ocpe.nt.gov.au/__data/assets/pdf_file/0010/1605979/determination1-2026-re-issued-annual-review-allowances.PDF#page=3)
matched all eight electricity bands, both NTPS development amounts and
the preserved annual reference. The first page reserves authorised agency
rates. Earlier payments from 1 January through 8 April require a separate
credit reconciliation. Retain the schedule's approval and date evidence.

The references below are PDF pages of the
[NTPS 2025–29 agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf).
The checked source hashes are the two registry editions used in the
[units CLI](../../../docs/unit_quote_cli.md#nt-annual-allowances).

| Record | Evidence and remaining review |
| --- | --- |
| Development | Clause 38.3, pp. 44–46 and Schedule 11 Part C, p. 245. Confirm professional stream, service at 1 January, contracted share, annual claim history, approval and supporting expenditure. Apply the conference airfare limit inside the annual limit. |
| Electricity | Clause 45, pp. 51–52. Check locality, metering, charges and the alternative dependant or work-pattern criteria. Review service exclusions and contributory treatment. Part C lists expense allowances. Clause 35.5 on p. 39 does not by itself establish their divisor. |
| Preserved reference | Clause 54.1, p. 57 and Schedule 11 Part D from p. 246. Review receipt from 29 May 2018, continuity, annual review and By-laws 26 and 49. An earlier commencement requires its own table. |

- [x] Check the [January benchmark](#january-nt-recreation-sources--18-december-2026)
  separately from the later clause 86.1 and the agency review.

### January NT recreation sources — 18 December 2026

- [x] Reconcile the general NTPS clause 88.1 calculation with the May
  2025 earnings benchmark and the reissued schedule.
- [ ] Check continued operation, variations, the appointment and applicable
  schedule for any actual use. Keep other By-law 5 cohorts under review.

The [FWC register, PDF p. 125](https://web.archive.org/web/20240118175052id_/https://www.fwc.gov.au/documents/agreements/resources/agreements2022.pdf#page=125)
identifies AE515498 and PR739920. The [corrected agreement](https://web.archive.org/web/20250312174341id_/https://ocpe.nt.gov.au/__data/assets/pdf_file/0004/513193/ntps-2021-2025-enterprise-agreement.pdf#page=85)
records operation from 7 April 2022 and nominal expiry on 10 August
2025 (PDF pp. 2–4). The successor began on 6 February 2026.
Neither nominal expiry nor the successor verifies the intervening
January appointment. For the general agreement case, clause 7.3
(p. 20) excludes a separate By-law 5 calculation.

The [ABS May 2025 workbook](https://www.abs.gov.au/statistics/labour/earnings-and-working-conditions/average-weekly-earnings-australia/may-2025/63020013G.xlsx),
Table 13G, Data1!D72, original NT male total earnings A85005414W,
gives AUD 1,811. This matches the amount printed on p. 2 of the
reissue. The adjacent full-time adult total is a different series.
Use the earnings observation directly for clause 88.1 (p. 85).
Cap 17.5% of prior-year accrued leave value at that amount. Substitute
shift penalties only if they exceed the ceiling. Review clause 76
(p. 73) and clauses 88.2–88.3 (p. 86) separately for any payment.
The [source register](../../reviews/workforce-nt-recreation-sources.json)
pins both inputs and leaves the candidate grid unchanged.

### SA medical officer allowance criteria — 18 December 2026

- [x] Check Schedule 1 Parts I, III, VIII and IX and the allowance
  criteria in clause 4.3 across the [six editions](#sa-medical-officer-award-editions--18-december-2026).

The [October 2026 consolidation](https://www.saet.sa.gov.au/app/uploads/2026/10/0394p.pdf#page=9)
illustrates the checks. In each retained edition the published salary
minima on PDF pp. 38–39 and five annual prices on pp. 41–42 matched
the extracted rows. The 13 supported grades per edition span resident
years 6 and 7+, registrar years 3 and 4, consultants at levels 1–4
and senior consultants at levels 5–9.

- Clauses 4.1.2 and 4.3.1, p. 9. Review the fortnightly calendar,
  trainee level, specialist examinations, recognition and date of
  certified additional duties. Exclude Senior Registrars.
- Clause 4.3.2, pp. 10–12. Review the active clinical role, actual
  responsibilities, appointment and renewal independently. For Clinical
  Services Director verify the indexed budget, budgeted workforce,
  divisional responsibilities, strategy, qualifying direct reports,
  CEO reporting and executive membership. Limit this path to Senior
  Consultants. Assess other roles separately.
- Clause 4.3.3, p. 12. Require advance joint determination and periodic
  review of essential continuous care. Exclude competing on-call or
  recall circumstances. Only managerial pay joins the salary base.
  Check leave treatment separately.

The six source hashes matched. All 30 candidate cells still require
review. An accepted synthetic interval verifies no actual employee or
historical workbook appointment.

### NT technical salary sources — 18 December 2026

- [x] Read the [technical scale](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=238)
  independently of the pharmacy technician market allowance. Commit
  `dcfe0ce` links both instruments in the NT public role batch and keeps
  the same scope and source identifiers.

Poppler and MuPDF agreed on all 160 annual amounts on printed page 232.
Schedule 11 Part A has 29 salary points across T1–T6 and three trainee
rates. The [wage file](../../reviews/workforce-held-public-wage-source-rates.json)
adds 128 prices for four columns. Keep the old August 2024 column for
comparison only. Use each printed trainee amount. Check progression
separately under clauses 36 and 39, including the employer decision on
T1 to T2.

The [role](../../reviews/workforce-nt-public-role-fine-scopes.json) still
needs an actual classification, pay point, appointment and the separate
[market determination](../../reviews/workforce-nt-public-role-sources.json).
The registered determination bytes remain unavailable. The exact November
Common Crawl query and Internet Archive directory query returned no
captures. The October index timed out.

The installed check matched 268 of 300 files. One of the 576 broad
categories changed from no file matched to some files matched. The
other 575 stayed unchanged. All 576 remain excluded by default. The
479 finer scopes, 708 links and 307 source identities are unchanged.

### NT dental assistant qualification and salary points — 18 December 2026

- [x] Link one [NT Health day-worker role](../../reviews/workforce-nt-public-role-fine-scopes.json)
  to public dental and technical assistant work in `ee62dab`. Retain
  the existing [agreement](../../reviews/workforce-nt-public-role-sources.json)
  and all 28 published T1 amounts.

Two extractions of the same [NTPS agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=181)
agreed on the salary grid and relevant provisions. Review Schedule 3
coverage on PDF page 165, qualification on page 172, ordinary time on
page 177 and advancement on page 181. Use the Schedule 11 Part A
table on page 238. The full-time Department of Health appointment
requires United Workers Union membership or eligibility. Confirm the
appointment, ordinary increment, recognition of experience and any
equivalent qualification, pay dates and subsequent adjustments.

The installed comparison found 480 detailed scopes, 710 links and
307 source identities. Of 300 distinct files, 268 matched. Public NT
dental moved from no matched file to partial coverage. The oral health
therapist register is still missing. NT technical assistant remains
partial pending the pharmacy determination. Across the 576 broad
categories, 542 had every linked file, 12 had some and 22 had none.
All remain excluded by default. No new salary row or worker decision
was needed for this [cost comparison](../../../docs/unit_quote_cli.md#nt-dental-assistant-progression).

### NT nursing and practitioner salary basis — 18 December 2026

- [x] Check the Nurse 4 research reference, full-time hours, annual share and salary calendars. `07aca68ced08`

The recorded NT Health research vacancy (RTF 362395) describes a
temporary full-time Nurse Level 4 position. Its salary range of
AUD 123,717–134,257 matches the endpoints of the 2025 column in
AE520978, Schedule 3 Table 1. Schedule 1 clause 1.2.6 includes research
in the specialist role. Two PDF readers agreed on all 34 numbered
points across four columns. The package value is separate from salary.

The installed handoff now links this role to both the agreement and
the vacancy. The agreement matched its held digest. The notice remains
unavailable in this selection. Both public research and research nursing
in the NT therefore moved from no file to partial coverage. Of 576 broad
categories, 542 had all linked files, 14 had some and 20 had none.
Of 480 detailed scopes the corresponding counts were 440, 14 and 26.
The 710 links, 307 source identities and 268 of 300 matched files are
unchanged. All broad categories remain excluded by default.

Confirm the original notice, appointment, pay point, dates and applicable
instrument before using the [salary comparison](../../../docs/condition_release_history.md#review-a-fortnightly-salary).
Check the undertaking against the employer calendar and any replacement
agreement. The comparison establishes neither coverage nor back pay.

### Fixed salary dates and the next increase — 18 December 2026

- [x] Check the 2022 nursing salaries and the transition to the first full pay period in 2023. `ce7b3b94f2cd`

The held AE520978 approval records operation from 9 August 2023.
Clause 19.1(a) on PDF page 23 fixes the first salary increase at
9 August 2022. Clause 19.1(b) uses the first full pay period on or
after 9 August 2023 for the next increase. Both text extractions
confirmed these distinct triggers. Schedule 3 Table 1 and the
undertaking agree on the 2022 date. The 2023 column dates differ.

The [installed comparison](../workforce-conditions-costing-v2_20261106/plan.md#fixed-salary-dates-and-the-next-increase--18-december-2026)
used fictional review evidence for the earlier service and kept the
34 numbered points separate. It makes no decision about advancement,
back pay, the actual roster or precedence of the calendar dates.
The source inventory, matched files and unresolved appointments
remain as recorded in the preceding review.

### NT training, advanced practice and undergraduate rates — 18 December 2026

- [x] Verify the remaining NT nursing rates and keep annual and hourly pricing distinct. `52aa4fb030a4`

Two PDF readers confirmed the eight training and eight advanced
practice salaries in AE520978, Schedule 3 Table 1 on page 114.
Clause 19 on page 24 refers to a supervised three-month re-entry
program. The listed training salaries are AUD 1.75 to 3.75 higher than
75% of the corresponding printed base points. Preserve the printed
values and check the applicable basis before use.

The [held agreement](../../reviews/workforce-public-sector-sources.json)
includes a separate undergraduate undertaking on PDF page 122.
The rendered Tables 2 and 3 confirmed eight fixed-period annual rates
and eight casual hourly rates. The third-year casual entry for
15 August 2024 reads AUD 37.86. Text extraction dropped the decimal.
The Table 3 note on page 115 identifies the 22% loading as included.
See also clause 21 and Schedule 1 clauses 1.2.1 and 1.2.3.

The [cost comparison](../workforce-conditions-costing-v2_20261106/plan.md#nt-training-advanced-practice-and-undergraduate-rates--18-december-2026)
keeps the program, classification, supervision, student year and
individual eligibility open. No wage value or trigger changed.

### WA PACTS salary history and ordinary hours — 18 December 2026

- [x] Bind ordinary hours at import and check the salary history across four agreements. `0b688c83e286`

The [wage importer](../../../docs/condition_release_history.md#import-a-private-wage-table)
now binds a reviewed hours file to the source and CSV bytes. Four private
imports preserved the 138, 138, 138 and 192 dated annual rows for the
2018, 2020, 2022 and 2024 agreements respectively. Without the hours file
the same imports returned the original wage rows without any hours links.

The [2018 order and agreement](https://downloads.wairc.wa.gov.au/agreements/wah024.pdf#page=43)
and [2020 agreement](https://downloads.wairc.wa.gov.au/agreements/wah028.pdf#page=55)
give the conversion in clause 18.8(b)–(c). The rendered 2018 page
confirmed the fractional divisor despite a text extraction error.
The [2022 agreement](https://downloads.wairc.wa.gov.au/agreements/wah036.pdf#page=50)
uses 20.8(b)–(c) and the [2024 agreement](https://fsfhg.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Salaried-officers/WA-HEALTH-SYSTEM---HSUWA---PACTS-INDUSTRIAL-AGREEMENT-2024.pdf#page=53)
uses 21.8(b)–(c). Each review links the 38-hour week, the 12/313 share
and the printed hourly divisor of 76 to its edition.

The corrected editions retain the orders of 15 November 2018 and
28 May 2021. The comparison uses only dated amounts. Both earlier
comparison discrepancies (P-1.1 and G-1/2.7) remain open. Check continued
service at registration under 18.2, 20.2 or 21.2, appointment, grade,
actual hours and payment history before applying a rate. No real scope
was approved. Source verification still matched 268 of 300 distinct files.

### SA interim award and reviewed pay periods — 18 December 2026

- [x] Review first pay period boundaries and check four minimum salary schedules. `ebe34b1e11ca`

The [three historical extracts](#sa-salaried-interim-award-editions--4-december-2026)
retain their 375 annual minima. The [2026 reprint](https://www.saet.sa.gov.au/app/uploads/2026/10/427p.pdf#page=77)
adds 125 more from the same held file used for the Administrative
Services Level V comparison. That role link remains limited to Level V.

Poppler and MuPDF matched every amount in order on PDF pages 77–80.
The schedule layout and labels agreed across editions after excluding
the amounts and trigger dates. Each schedule has 33 administrative,
28 operational, 38 technical and 20 professional rows plus three manager
rows for each of administrative and professional services. The first
pay period triggers are 1 July in 2019, 2021, 2022 and 2026. These are
four distinct schedule checks. They do not fill intervening years.

Clause 1.5.9 on PDF page 6 supplies the [hourly comparison](../../../docs/condition_release_history.md#use-a-reviewed-first-pay-period-for-a-salary).
Check exceptions, the applicable agreement, appointment, stream, entry
point, age restrictions, weekly hours and actual payroll boundary.
The original workbook endpoints remain unresolved. No classification
or default price was approved. The register still matches 268 of 300
file fingerprints. All 576 screening cells retain their exclusions.

### Source recovery and screening actions — 18 December 2026

- [x] Connect file verification to the follow-up actions for each screening cell.
  [Combined CLI check](../../../docs/source_candidate_links.md#check-the-retained-source-files)
  implemented in `cc6e0da41e41`.

The installed CLI reproduced both standalone reports byte for byte. An
independent traversal of 710 links across 480 detailed scopes confirmed
the file counts for all 576 screening cells. All linked files matched
for 542 cells, some matched for 14 and none matched for 20. Each of the
32 missing files has one recovery action. The gaps affect 40 detailed
scopes. All default costing exclusions remain in force.

The separate costing check shared 83 file digests with the register.
Its other ten files matched. Only NT agreement AE534347 was missing
from that candidate, affecting 147 wage and 42 allowance rows. Preserve
those exclusions pending recovery and review of the exact edition.
The 36 focused portfolio tests passed, including a synthetic case with
a missing predecessor and multiple source IDs sharing a file.

### Queensland operational source comparison — 18 December 2026

- [x] Check every operational point in the two retained award tables,
  the certified schedule and the employer tables against the candidate.

At `d2be4d8155f0`, the three PDFs and both retained employer extracts
matched their registered SHA-256 values. Poppler and MuPDF agreed on
all 67 [award rates](#queensland-operational-award-floors--3-december-2026)
and 210 fortnightly amounts on pages 55 and 60 of EB12. The nine
[employer tables](#queensland-health-support-wage-schedules--3-december-2026)
matched the candidate on all 210 operational and 129 health workforce
amounts, including dates and notes. The employer evidence covers the
retained payable columns. The check did not refresh the live pages.

For September 2026, 28 public service and 38 hospital and health service
points shared a stream, level and numbered point with an award entry.
The [pricing comparison](../workforce-conditions-costing-v2_20261106/plan.md#queensland-operational-rate-comparisons--18-december-2026)
excludes all four 4E rates and the unmatched hospital Level 2 point 5.
Equal amounts do not establish a classification match. Actual coverage,
age, experience and eligibility remain appointment decisions.

### Historical Queensland development table — 18 December 2026

- [x] Check the earlier allowance grid and its dated relationship to the successor.

Implementation `5df004d0b0f7`. The four C42 records in the
[public source register](../../reviews/workforce-public-sector-sources.json)
link document editions. Archive timestamps and edition order do not determine
which agreement applied on a particular day. The three archived PDFs matched
their capture index digests. Each record pins the PDF by SHA-256.

| C42 edition | Table on PDF p. 2 | Part-time illustration |
| --- | --- | --- |
| [October 2018](https://web.archive.org/web/20190316123950id_/https://www.health.qld.gov.au/__data/assets/pdf_file/0037/395893/qh-pol-146.pdf#page=2) | 6 amounts, October 2017 and 2018 | 2017, p. 3 |
| [June 2020](https://web.archive.org/web/20220119162004id_/https://www.health.qld.gov.au/__data/assets/pdf_file/0037/395893/qh-pol-146.pdf#page=2) | Same 6 amounts | Same 2017 example, p. 3 |
| [June 2022](https://web.archive.org/web/20230605101219id_/https://www.health.qld.gov.au/__data/assets/pdf_file/0037/395893/qh-pol-146.pdf#page=2) | 9 amounts, October 2019, October 2021 and April 2022 | October 2021, p. 3 |
| [October 2024](https://www.health.qld.gov.au/__data/assets/pdf_file/0037/395893/qh-pol-146.pdf#page=2) | 9 amounts from HPDO4 | October 2023, p. 4 |

Poppler and MuPDF agreed on all 30 table entries. The last two grids
matched all nine amounts in each corresponding agreement. Keep the joint
facility table on pp. 8–11 of the 2022 policy distinct from the two
occupation lists in the 2024 attachments. The latter policy also prints
a [Category D practitioner amount](https://www.health.qld.gov.au/__data/assets/pdf_file/0037/395893/qh-pol-146.pdf#page=4)
of $3,512. Keep it separate from dental coverage and from the extra leave
days. No assumption about stacking or cash conversion was made.

On a clean install the combined source check returned 1 with the expected
missing-file report. The register now has 311 source IDs and 272 of 304
distinct files matched. The same 32 missing files affect 40 detailed
scopes. The 480 detailed scopes and all 576 broad screening decisions
were unchanged. None of the 576 defaults became eligible.

See the [workbook comparison](../workforce-conditions-costing-v2_20261106/plan.md#allowances-without-a-verified-unit--18-december-2026)
and [uncertainty check](../workforce-modernization_20261106/plan.md#queensland-development-allowance-assumptions--18-december-2026).

### Development conditions behind recorded zeros — 18 December 2026

- [x] Check dated sources for the non-Queensland roles with recorded zeros.

Implementation `552c0c5e3cad`. All 16 zeros in the development column now
link to historical evidence. Keep a distinction between the study's source,
a comparator for a similar role and the terms for a particular appointment.

| Cells | Review evidence and remaining decision |
| --- | --- |
| R4, R7 | [VCGS technician](https://static.ethicaljobs.com.au/media/1656291062_kDFQF_.pdf#page=2) and [bioinformatics](https://static.ethicaljobs.com.au/media/1624405276_2j6YL_.pdf#page=1) comparators. The former mentions development activity. Neither identifies the study's exact job and pay scale. |
| R5 | [Scientist agreement, clauses 73 and 75](https://moynehealth.vic.gov.au/wp-content/uploads/2023/07/2021-2025-Medical-Scientists-Pharmacists-and-Psychologists-Victorian-Public-Sector-Single-Interest-Employers-Enterprise-Agr.pdf#page=114). Check the November 2022 changeover, approved leave and actual expenses supported by receipts. |
| R6 | [Section 3, clauses 12–15](https://westernhealth.org.au/sites/default/files/2025-08/Health%20Allied-%20Managers%20and%20Admin%20Enterprise%20Agreement%202021-2025.pdf#page=244). Identify the employer before selecting a study or professional leave provision. The employer list omits VCGS and MCRI. |
| R10–R13 | [SA salaried agreement, clauses 21–22](https://www.saet.sa.gov.au/app/uploads/2021/12/SA-Public-Sector-EA-Salaried-2021-ET-21-05787.pdf#page=25). Check the qualification, accreditation and agency requirements. Separate an application from approved leave and reimbursement. For R11 also review study leave under the [scientist award, clause 8.1.5](https://web.archive.org/web/20231020173014id_/https://www.saet.sa.gov.au/app/uploads/2023/07/279p-Award-July-2023.pdf#page=28). |
| R16–R19 | [Conditions award, clause 42](https://irc.nsw.gov.au/documents/industrial-gazette/2022/041122ig.pdf#page=57). The technical and [administrative](https://irc.nsw.gov.au/documents/industrial-gazette/2022/201022ig.pdf#page=15) awards refer to it through clause 4. Review the scientist and bioinformatics appointments separately. |
| R28–R31 | Check the salary stream in [PACTS 2020](https://downloads.wairc.wa.gov.au/agreements/wah028.pdf#page=53) and [PACTS 2022](https://downloads.wairc.wa.gov.au/agreements/wah036.pdf#page=48). Both list Medical Scientist. Confirm actual coverage before calculating hours. |

The [NSW register](../../reviews/workforce-nsw-public-sources.json)
records three archived leave policies. Each cover page identifies the
next edition. [PD2019_010](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/PD2019_010.pdf#page=39)
was rescinded on 9 March 2022, [PD2022_006](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/PD2022_006.pdf#page=46)
on 15 February 2023 and [PD2023_006](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/PD2023_006.pdf#page=45)
on 18 December 2023. R16–R19 cite the March 2022 edition. Check specific
award provisions first. Separate employer-required training from tertiary
study, and time off from fees. Keep staff specialist funding separate.

Poppler and MuPDF agreed on the selected passages across 28 pages.
Three SA scan pages (25–27) were checked visually against the OCR.
The installed source check matched 275 of 307 fingerprints across 314
source IDs. It returned 1 for the same 32 missing files affecting 40
detailed scopes. All 480 scopes, 710 links and 576 default exclusions
remained unchanged.

### NSW nursing and pharmacist salary tables — 18 December 2026

- [x] Extract both complete salary tables from the held 2025 editions and verify the printed dates and amounts.

The [NSW nursing award](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.pdf#page=94)
C10152, clause 59(v), dates the three salary increases to 1 July 2025,
2026 and 2027. The private extraction covers all 70 pay points on PDF
pages 95–97, including the mothercraft restriction and the consultant
appointment dates. Clause 4(i)(a), page 10, gives 152 hours in 28 days
for covered full-time day work. Keep that average of 38 hours distinct
from the shift limit and the separate flight restriction.

The [NSW Health bulletin](https://www1.health.nsw.gov.au/pds/ActivePDSDocuments/IB2026_018.pdf#page=5)
IB2026_018, Table 1, PDF pages 5–10, separates several nursing and
midwifery titles. All three columns matched across 122 bulletin rows
mapped to 70 award rows. Keep the other 18 bulletin rows outside this
award extraction. They cover student nurse assistants, residential care
nurses, student midwives and former mental health student nurses.

The [pharmacists award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-pharmacists.pdf#page=4),
clause 8 and Table 1 on PDF pages 4–6, separates commencement on
1 July 2025 from the first full pay periods on or after 1 July 2025
and 2026. The extraction covers 21 pay points and both columns. Table 2
supplies two weekly fellowship amounts. Review the hospital group,
registration, grade, progression, locality and fellowship separately.
Check the County of Yancowinna exclusion. Keep previous rates for any
initial gap pending evidence of that earlier column.

Poppler and MuPDF agreed on the pay-point labels and 252 salary amounts.
The [installed replay](../workforce-conditions-costing-v2_20261106/plan.md#weekly-rates-across-changes--18-december-2026)
used the held editions and fictional appointments. The register still
matches 275 of 307 files across 314 source IDs. All 576 broad defaults
remain excluded. No individual coverage, backpay or actual payroll
calendar was established.

### NSW nursing on-call evidence — 18 December 2026

- [x] Reconcile the 2025 award and bulletin for on-call rates, minimum payments and meal breaks.

The held [C10152 award](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.pdf#page=97)
Table 2 items 2–4 and [IB2026_018](https://www1.health.nsw.gov.au/pds/ActivePDSDocuments/IB2026_018.pdf#page=11)
page 11 agree on all 15 amounts across the three July columns. Poppler
and MuPDF extractions agreed for both files. Each of the six minimum
amounts equals eight times its hourly rate. Retain only three candidate
rows for the nine unit prices. The minimum amounts check the formula.

Read clauses 4(xvi), 12(ii) and 12(vii) on pages 13–14 and 26–27
together. Review leave and the preceding day, the shift before a rostered
day off and the extreme circumstances agreement between the employer
and Association Head Office. Clause 12(ii)(b) prints 4(xvii)(c), while
the exception appears at 4(xvi)(c). Require an explicit interpretation
before selecting the rostered-day-off rate. The adjacent shift period
has no automatic uplift. Keep the employee decision unresolved.

The [costing replay](../workforce-conditions-costing-v2_20261106/plan.md#nsw-nursing-on-call-payments--18-december-2026)
reuses the registered edition. The wider register still matches 275
of 307 fingerprints and excludes all 576 broad defaults.

### NSW nursing recall sources — 18 December 2026

- [x] Check the full-time cash recall clauses, salary basis and the calendar and employment exclusions.

In the held [C10152 edition](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.pdf#page=36),
clause 25(ii)(a) on page 36 sets the overtime tiers by shift and
25(iii) on page 37 gives a four-hour minimum for each recall after
leaving. The [installed comparison](../workforce-conditions-costing-v2_20261106/plan.md#nsw-nursing-returns-after-departure--18-december-2026)
uses the first-year registered nurse weekly row on page 95, the dates
in 59(v) on page 94 and an assumed 38-hour divisor based on clause 4
on page 10. Both text extractions matched the three salary amounts
and the material passages. The comparator assumes one new overtime
shift per qualifying return and uses fictional departures and holidays.

Check multiple assignments under 4A on pages 14–15, salary additions
under 17 on page 31 and management exclusions under 25(xi) on page 38.
Require a separately established full-time, salary-only basis. Keep
permanent part-time policy, time off in lieu, cancellations and any
unresolved interaction outside this case. Check meal treatment under
25(vi)–(viii), rest under 25(ix) and employer-specific holiday choices
under 30(iii)–(iv) on page 45. The supplied calendar must resolve the
holiday dates. This comparison adds no new eligible employer or rate.

### NSW nursing rest evidence — 18 December 2026

- [x] Check the rest windows, exclusions, exceptions and pay consequences in C10152 clause 25(ix).

The held [C10152 edition](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.pdf#page=38)
distinguishes the gap between ordinary shifts in 25(ix)(a) from
the preceding 24 hours in 25(ix)(b). Check the entire applicable window
for a continuous break. Paragraph (c) requires an agreement or a shift
exchange for the shorter threshold. Paragraph (d) counts availability
and specified telephone counselling as off duty. Use actual duty times
for the [rest assessment](../workforce-conditions-costing-v2_20261106/plan.md#nsw-nursing-rest-after-recall--18-december-2026).

Clause 25(ix) protects ordinary pay during release and provides double
rates for instructed resumption until release. Keep the scenario within
the standard day shift and meal provisions in 4(iv)(a) and 4(ix) on
pages 10–11. Check the separate 12-hour system in clause 5 on page 20
and the shift and weekend premiums in clause 15 on page 30 before use.
This review adds no employer, salary rate or calendar approval.

### Price source check — 18 December 2026

- [x] Locate the retained amounts and check selected salary tables by row and date.

At `c5a3af3426d6`, all 99 files in the
[file-matched selection](../workforce-conditions-costing-v2_20261106/plan.md#cost-candidate-comparison--18-december-2026)
matched their registered SHA-256 digests. The 5,176 wage and allowance
amounts draw on 82 of those files. The wider inventory still has 32
unavailable files.

| How the amount was located | Amounts |
| --- | ---: |
| Text on a cited PDF page | 3,467 |
| Printed spaces separating thousands | 283 |
| Hourly rates printed in cents | 7 |
| OCR on a cited page | 511 |
| Direct inspection of 16 rendered pages | 62 |
| HTML source | 507 |
| Queensland Health table captures | 339 |

The screen used Python 3.15.2, Poppler 26.12.0 and Tesseract 5.5.5.
For example, the Queensland HP1 point 4 and operational level 2 point 1
rates carry a superscript footnote. The NT third-year undergraduate
casual rate on page 122 lost its decimal in text extraction. The
rendered amounts matched the stored values.

Two additional comparisons checked row and column identity within
those counts.

- The [NT tables](#held-public-wage-schedules--3-december-2026) on PDF
  pages 236 and 238 matched 65 salary points across four columns. Check
  the printed column and the clause 35.3 trigger separately. The August
  2026 and 2027 headings differ from the first-full-pay-period triggers.
- The [Queensland tables](#queensland-health-support-wage-schedules--3-december-2026)
  matched all 339 fortnightly amounts across nine captured tables by
  table, classification, pay point and date. This leaves the earlier
  comparison with the certified schedules unchanged.

Finding a number in the source alone cannot establish the correct row,
appointment, applicable period or payment. The wider rule review remains
open. No source or rate was replaced.

### NT service and salary points — 18 December 2026

- [x] Verify the ordinary increment, deferral and progression limits against the held NTPS agreement.

The held [NTPS agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=40)
on PDF pages 39–41 distinguishes pay periods from service dates.
Clause 35.5 uses 12/313 of annual salary per fortnight. Under 36.1–6
the ordinary step requires twelve months at the point, continuous
or within the preceding 24 months. Part-time service uses elapsed
time. Confirm promotion and higher duties credits and any specific
schedule. Exclude casuals, senior progression and Schedules 8 and 9.

Under 36.7–12 review the performance process and written reasons.
A deferral can last up to six months, with earlier payment possible.
A second decision after six months can bring the total to twelve.
The actual deferred date sets the next anniversary. Clause 39.1 on
page 46 requires a separate decision for T1 to T2. Check Schedule 3
on pages 172, 177 and 181 for dental assistants.

Fresh extractions of pages 236 and 238 matched both saved salary
tables. The [installed checks](../workforce-conditions-costing-v2_20261106/plan.md#nt-service-increments--18-december-2026)
covered 54 ordinary points across four columns. Keep the printed
pay periods distinct from clause 35.3 trigger dates. Confirm the
calendar, any CPI adjustment and the individual appointment before use.
No employer, rate, source or blanket coverage was added.

### NT shiftworker salary basis — 18 December 2026

- [x] Distinguish the weekly role hours from part-time salary and shift penalties.

The held [NTPS agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=39)
on PDF page 39 sets the fortnightly conversion in 35.5. Clause 35.6
specifies 3.4% for shiftworkers on 38 hours a week. Clause 35.7 uses
the part-time salary where the role is 38 hours a week. Do not infer
eligibility from hours worked in a single week.

Check ordinary hours and averaging on pages 59–60, the shiftworker
definition and roster on page 70 and separate shift penalties and
consolidation on page 71. For example, review Schedule 3 coverage
on page 165. Its shift cycle on page 176 and the dental assistant
hours on page 177 are different. A 36.75-hour appointment cannot use
the [38-hour calculation](../workforce-conditions-costing-v2_20261106/plan.md#nt-shiftworker-salary-allowance--18-december-2026).
Verify the appointment, instrument, cycles and salary inclusions
separately. No employer coverage or source status changed.

### QAS increment evidence — 18 December 2026

- [x] Reconcile the updated schedule by pay point, date and unit.

The [held editions](../../reviews/workforce-qas-instruments.json)
matched all three PDF fingerprints. A second extraction of the
[updated schedule](https://www.ambulance.qld.gov.au/__data/assets/pdf_file/0034/484918/Schedule-1-Updated-Wage-rates-2026.pdf)
matched the current verified export by page, level, band, increment,
date and unit. All 50 pay points across three dates matched both
columns, including all 150 rounded annual references. The
[full-time calculation](../../../docs/unit_quote_cli.md#queensland-ambulance-full-time-increment)
uses only the seven September 2026 Band 2 fortnight prices at Level 2.

The [agreement](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=11)
at clause 21 and Schedule 3 (PDF pp. 11, 48 and 53) distinguishes
time served from the manager's assessment and occupational requirements.
Senior increments 6 and 7 add leadership and service improvement.
Review higher duties, unavailable training and backdating separately.
The three award pay points do not establish a one-to-one mapping to
seven steps. No new appointment or retrospective payment was established.

### Salary reference dependencies — 18 December 2026

- [x] Link each historical workbook reference to its reviewed wage comparisons and source editions.

The installed [salary comparison](../../../docs/source_candidate_links.md#compare-historical-salary-endpoints)
matched all 25 workbook addresses to both annual endpoints. Across
the 67 wage candidates, 30 links connect the 25 rows to 17 distinct
source editions. All 17 files matched their recorded hashes. Each
address retains its six sector links and a specific evidence question.
The technician employer and grade at D4 and the dated MCRI schedule
and classification at D7 remain unresolved. The D18 award is still blank.

The [endpoint results](../workforce-conditions-costing-v2_20261106/plan.md#historical-salary-comparison--18-december-2026)
use a fixed comparison set. For example, the separate
[NSW transferred-staff review](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md#bioinformatics-candidate-and-date-mismatch)
identifies an earlier lower column outside that set. Across the wider
register the same 32 files remain absent. The CLI returned the expected
incomplete status with 275 of 307 files matched, 40 affected detailed
scopes and all 576 default exclusions unchanged. No appointment was
accepted or original source inferred.

### Additional salary sources — 18 December 2026

- [x] Trace exact matches to the selected source editions and wage dates.

The [installed search](../../../docs/source_candidate_links.md#find-exact-amounts-in-additional-wage-tables)
used 4,396 wage records. Of these, 1,582 were outside the five workbook
jurisdictions and 491 had neither annual nor weekly pay. The remaining
1,901 annual and 422 weekly amounts yielded 22 distinct links from
workbook addresses to 14 source editions. All 99 files used by the
selected costing inputs matched their recorded hashes.

The [NSW transferred-staff comparison](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md#bioinformatics-candidate-and-date-mismatch)
now reproduces the earlier grade 1 year 1 amount at V19 when the
additional table is supplied. The packaged example uses only two
tables. The [full comparison](../workforce-conditions-costing-v2_20261106/plan.md#salary-matches-across-batches--18-december-2026)
used the retained private selection. Transferred status and the original
appointments remain unresolved. The register still has 32 files missing
out of 307 and 40 affected detailed scopes.

### South Australian adjacent columns — 18 December 2026

- [x] Verify adjacent columns for the 15 South Australian comparisons.

Checked the August 2021 column of the salaried agreement for the
11 retained August 2022 candidates. Checked April 2023 for the four
April 2022 medical comparisons across both schemes. The installed
[replay](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#financial-year-hypothesis--18-december-2026)
verified both original PDF fingerprints, the workbook, the historical
file and the private transcription. It used the original registered
source IDs. No new file or appointment was accepted.

The [calendar comparison](../workforce-conditions-costing-v2_20261106/plan.md#south-australian-financial-year-replay--18-december-2026)
still needs the original calculation, explanation of the higher
technical and scientist grades, and confirmation of duties, employer,
scheme and pay cycles. The first full pay period can start later than
the calendar date used here.

### Victorian job advertisements — 18 December 2026

- [x] Bind the retained employer postings and position descriptions to distinct review targets.

The [Victorian review](../../reviews/workforce-costing-scope-20261130.md#victorian-advertised-ranges)
bound nine postings and seven linked position descriptions. All 16
files matched the retained fingerprints. Two descriptions were already
registered. Seven ads have classification evidence. No grade was
assigned to the project officer or finance analyst. The five study
targets retain their original source dependencies.

The installed register now has 489 detailed targets and 719 links
to 576 broad cells. All broad defaults remain excluded. The 328
source IDs refer to 321 distinct files, of which 289 matched. The
same 32 missing files still affect 40 targets. The [costing comparison](../workforce-conditions-costing-v2_20261106/plan.md#victorian-advertised-salary-comparisons--18-december-2026)
does not establish applicability.

### NSW nursing ordinary shift evidence — 18 December 2026

- [x] Check the held C10152 shift bands, substitutions, hours and employment restrictions.

Checked 26 passages and table entries on 11 pages in both retained
text extractions of the [C10152 award](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.pdf#page=30).
The held PDF still matched the registered digest. Clause 4(ii), (iv)
and (viii)–(x) on pages 10–11 distinguishes roster averages, shifts
and breaks. Clause 15 on page 30 fixes the shift bands by start.
The weekend rate replaces the shift premium. The night change uses
a first full pay period. Clause 27(i) on page 39 identifies the
fortnightly cycle. The weekly figures on page 95 instead use the July
dates in 59(v) on page 94.

Clause 29 Parts I and II A on pages 40–42 and clause 30(i)–(ii) on
pages 44–45 distinguish ordinary starts, casual additions, seven-day
employment and the holiday election. The [installed comparisons](../workforce-conditions-costing-v2_20261106/plan.md#nsw-nursing-ordinary-shifts--18-december-2026)
use a fictional calendar and the existing first-year weekly quotes.
The source record stays unresolved. Check management exclusions,
salary additions, employment basis, payroll dates, paid breaks,
holiday substitutions and actual elections before applying any amount.
The comparison excludes special rosters, saved terms and overtime.

### NSW nursing minimum payment evidence — 18 December 2026

- [x] Check the held edition for short starts, cancellations, notice boundaries and interaction with premiums.

Checked 15 passages and table entries on seven pages in both retained
extractions of the [held C10152 edition](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.pdf#page=40).
The PDF matched the registered digest. Clause 29 Part I(iii) and
Part II A(ii) on pages 40–42 distinguish two hours of minimum pay
per start from actual attendance. Part I(v) and Part II A(v) separate
holiday work and elections. Clause 15(iv) on page 30 covers weekend
substitution. The comparison uses the same weekly row on page 95.

Clause 25(x) on page 38 and clause 29 Part I(xi) on page 41 cover
cancellation of rostered overtime and an additional part-time shift.
Both use less than 24 hours of notice and four hours of ordinary pay.
Part II A(vi) on page 42 uses less than two hours of notice and two
hours at the rates that would have applied to the casual engagement.

The [costing cases](../workforce-conditions-costing-v2_20261106/plan.md#nsw-nursing-minimum-payments--18-december-2026)
use reviewed assumptions for allocating a balance across rate changes.
The held wording alone does not select an instant for a split balance.
Confirm the employer, engagement, notice history, payroll treatment and
any saved terms under Part IV on page 44. Source status is unchanged.

### NSW nursing worked overtime evidence — 18 December 2026

- [x] Check the held cash overtime terms, break treatment, employment scope and return distinction.

Checked 18 passages and table entries on six pages of both retained
text extractions of the [C10152 edition](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.pdf#page=36).
The PDF matched the registered digest. Clause 25(ii)(a) on page 36
distinguishes shifts, extensions and Sunday and holiday work. The
[installed comparison](../workforce-conditions-costing-v2_20261106/plan.md#nsw-nursing-worked-overtime--18-december-2026)
uses the page 95 weekly row and treats the periods before and after
ordinary duty as separate overtime periods.

On page 37, clause 25(iii) concerns returns after departure. Clause
25(v) counts the twenty-minute meal intervals after more than two
hours following a normal shift and each subsequent four hours.
Clause 25(viii) refers rostered days off to clause 4. Review actual
meal and tea breaks under clause 4(ix)–(x) on page 11.

Confirm excess hours, the grouping of extensions, approval and cash
treatment. Check part-time arrangements, time off, meal money and
manager exclusions under clause 25(ii)(b), (iv), (vii) and (xi)
on pages 37–38. Clause 29 Part II A(iii) on page 42 excludes clause
25 for the casual case. No appointment or source status changed.

### NSW nursing overtime rest evidence — 18 December 2026

- [x] Check both rest windows, exceptions and payment instructions against the held award.

The retained [C10152 award](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.pdf#page=38)
matched the registered digest. Both text extractions agreed on 31
checks across nine pages, including the weekly amounts on page 95.
Read clause 25(ix) on pages 37–38 alongside the
[worked overtime review](#nsw-nursing-worked-overtime-evidence--18-december-2026).

Paragraphs (a) and (b) distinguish the gap between ordinary shifts
from the 24 hours preceding the next ordinary start. The
[comparison](../workforce-conditions-costing-v2_20261106/plan.md#nsw-nursing-rest-after-worked-overtime--18-december-2026)
requires evidence for an eight-hour exception under (c). Paragraph
(d) counts rostered availability and qualifying telephone counselling
as time off duty. Verify the roster, duty history, agreement or shift
exchange, instructions and release time. No appointment was assessed.

### National award engagement evidence — 18 December 2026

- [x] Reconcile employment basis, minimum duration, minimum pay and ordinary weekday loading across eight held national awards.

Checked 41 passages with two HTML parsers against the eight
[registered award editions](../../reviews/workforce-national-award-sources.json).
All eight fingerprints matched. The
[conditional cases](../../reviews/workforce-national-award-source-rates.json)
retain distinct employment bases and the clause for each comparison.

| Award | Clauses | Selection to review |
| --- | --- | --- |
| MA000006 | 12.1–12.2, 16.4 | Academic task, preparation and associated time. The casual table includes the loading. |
| MA000007 | 12.1–12.2 | Student attendance, teaching calendar, holidays and primary occupation. |
| MA000012 | 10.7, 10.12, 10.14, 11.1–11.5 | Adult pharmacist roster. School students and additional hours need separate review. |
| MA000027 | 11.1–11.4 | Separate cleaners employed in private medical practices from the other cases. |
| MA000031 | 2, 11.1, 11.3, 13.2 | Check the resident's shiftworker status and the day type separately from required attendance. |
| MA000034 | 11.1–11.4 | Non-aged-care nursing. Check payment for each casual engagement. |
| MA000098 | 2, 10.4–10.5, 11.1–11.4 | Separate casual attendance without a different agreement from part-time shift length. |
| MA000115 | 10.4–10.5, 11.1–11.3 | Check part-time roster and casual engagement separately. |

For the [cost comparisons](../workforce-conditions-costing-v2_20261106/plan.md#national-award-engagement-comparisons--18-december-2026),
the 25% weekday loading has three treatments. Six editions give a
minimum hourly basis or include the loading in a separate table.
Medical and ambulance cases use the ordinary hourly basis. Confirm
all-purpose additions, any variations, employer coverage and the
applicable pay period. All 576 default exclusions remain in place.

### Health industry hourly evidence — 19 December 2026

Rechecked the held [MA000027 edition](../../reviews/workforce-national-award-sources.json)
against clauses 11, 16.2, 17.1, 26 and 33 and Schedules A and C.
The Level 3 receptionist example uses the duties and indicative role in
A.1.3(b)–(c) and the general table in 16.2(a). It links a job to an
existing pay point. A title alone cannot classify an appointment.

| Pay points | Full-time and part-time | Casual | Rows |
| --- | --- | --- | ---: |
| General support | C.1.1 | C.1.7 | 13 |
| Transitional dental | C.1.2 | C.1.8 | 4 |
| Transitional pathology | C.1.3 | C.1.9 | 4 |
| Health professionals | C.2.1 | C.2.3 | 24 |

Matched all 360 private amounts to the printed weekday, weekend, public
holiday and shift columns. The [five examples](../../reviews/workforce-national-award-source-rates.json)
reuse 40 of those cells. Check the first full pay period from 1 July
2026 for support services and 1 October for health professionals.
Both transitional tables end on 31 December 2026. The
[installed replay](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-ordinary-hours--19-december-2026)
preserves all 576 default exclusions. The 16 reception references still
require employer and duties review.

### Health industry overtime evidence — 19 December 2026

Rechecked the [held MA000027 consolidation](../../reviews/workforce-national-award-sources.json)
against two text extractions. The register keeps applicability unresolved.
For each appointment review the employment basis and clause 25.1
trigger, including agreed changes to part-time hours. The
[ordinary-hour comparisons](#health-industry-hourly-evidence--19-december-2026)
use separate columns.

| Input to the cost comparison | Full-time and part-time | Casual |
| --- | ---: | ---: |
| Monday to Saturday, first two hours | 150% | 187.5% |
| Monday to Saturday, later hours | 200% | 250% |
| Sunday | 200% | 250% |
| Public holiday | 250% | 312.5% |

Clauses 25.2–25.3 give total percentages of the minimum hourly rate.
The casual column equals the first column multiplied by 1.25. The
[calculation](../../../docs/unit_quote_cli.md#health-industry-overtime-and-recall)
does not add clause 26 penalties. C.1.4–C.1.6 and C.2.2 supply 180
full-time and part-time comparison amounts. The casual comparison uses
the clause percentages alone.

Clause 25.6 gives a two-hour payment minimum for an eligible return
after leaving the premises. The separate-return grouping and the
allocation of a shortfall across price changes are modelling decisions.
Clause 25.7 calls for a paid 20-minute break after each four hours
when work must continue. Check that the supplied paid interval includes
those breaks. Clauses 25.4–25.5 need separate rest and time-off review.
No appointment, payroll ruling or new source acquisition is recorded.

### Health industry rest evidence — 19 December 2026

Checked clauses 11.5, 13.1, 25.1(d), 25.4 and 26 with Schedule C in
the [same edition](#health-industry-overtime-evidence--19-december-2026).
Both retained text extractions agreed on the rest, release and payment
terms. The ten-hour period starts at the end of actual work. Under
clause 25.4(b) an instructed early return pays 200% for full-time
and part-time employees or 250% for casuals until release, using the
minimum hourly rate. Clause 25.4(c) starts a new ten hours on release.
Neither percentage needs another casual loading.

The [worked example](../../../docs/unit_quote_cli.md#health-industry-rest-after-overtime)
prices protected ordinary hours using the scheduled column as an
explicit assumption. Check loss of ordinary pay, late recall attribution,
the instruction and the actual release against the individual roster.
[Installed checks](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-rest-after-overtime--19-december-2026)
use fictional appointments. Applicability stays unresolved. No new
source, employment decision or time-off agreement was recorded.

### Health industry time off evidence — 19 December 2026

Checked clauses 21 and 25.5 in the
[held edition](#health-industry-overtime-evidence--19-december-2026).
The written terms identify the hours worked and when, agreement to
time off, the option to request payment and its timing. Check the
separate pay-period record, retention, free agreement and agreed time
of use. Keep employment records private.

One hour of overtime worked provides one hour of time off. The six-month
window runs from the work. For unused hours a request or expiry leads
to payment in the following pay period at the original overtime rate.
Clause 25.5(k) also covers unused hours on termination. Check final
payment under clause 21.3 separately, including any applicable orders.

The [scenario](../../../docs/unit_quote_cli.md#health-industry-time-off)
explicitly selects oldest-first use, the anniversary boundary and cash
for the unworked recall guarantee. These choices need review for a
real appointment. The [replay](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-time-off--19-december-2026)
records no change in source applicability or payroll status.

### Health industry on-call evidence — 19 December 2026

Compared the [registered prices](../../reviews/workforce-national-award-source-rates.json)
with clause 23.2(d) and Schedule D.1 of the held MA000027 edition
in both retained text extractions. The two rates match AUD 26.34
for Monday to Saturday and AUD 52.56 for Sundays or public holidays
per 24 hours or part. PR799308 gives a 1 July 2026 trigger. Use the
first full pay period starting on or after it and check clause 21.1
for the applicable cycle.

The wording provides no selector here for a period spanning both
categories. The [costing interface](../../../docs/unit_quote_cli.md#health-industry-on-call-allowance)
requires a reviewed choice for each such block. Grouping by elapsed
hours from roster start and keeping the allowance during a separately
eligible clause 25.6 return are explicit assumptions. Confirm the
employer's direction, actual dates, mixed-period treatment, recall
eligibility and interaction before use. The [installed comparison](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-on-call-replay--19-december-2026)
does not establish appointment coverage or change the source register.

### Health industry weekly allowance evidence — 19 December 2026

In both retained extractions of the
[registered edition](../../reviews/workforce-national-award-sources.json),
the eight [activity and weekly prices](../../../docs/unit_quote_cli.md#health-industry-weekly-allowances)
matched clauses 23.2(b)–(c), 23.3(b) and Schedules D.1 and D.2.
Check the first full pay period from 1 July 2026 under PR799308
and PR799465. Confirm the actual seven-day week separately.

Check qualifying linen and sealed-container exclusions or work that
is unusually dirty or offensive for the classification. Check required
interpreting duties and the exclusion for a full-time interpreter.
Verify an agreed payment in place of uniforms, who pays for washing
and the uniform payments immediately before leave. Clause 23.3(b)(iv)
distinguishes uniform from laundry during leave and excludes long
service leave and personal or carer's leave longer than 21 days.

The [comparison](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-weekly-allowance-replay--19-december-2026)
keeps grouping, partial leave shares and actual eligibility subject
to review. No appointment or source status changed.

### Health industry Schedule D evidence — 19 December 2026

Matched all 19 amounts in clause 23 of the
[held MA000027 edition](../../reviews/workforce-national-award-sources.json)
to the three monetary tables in Schedule D. Checked the extracted table
cells against the retained clause text. The eight D.1.1 percentages
applied to the stated AUD 1,308.80 standard rate reproduced all eight
printed amounts to the cent. Keep the printed amounts for this edition.

| Table | Unit prices | Weekly limits | Weekly deductions |
| --- | ---: | ---: | ---: |
| D.1.1 wage-related | 6 | 2 | 0 |
| D.2.1 expenses | 6 | 2 | 0 |
| D.2.2 board and lodging | 0 | 0 | 3 |

The private grid separates the tool rate under clause 23.3(g)
(PR774080, July 2024) from the July 2026 entries under PR799308
and PR799465. The standard-rate note cites PR814029 from October
2026. Check the first full pay period and intervening variations
before using any rate for an appointment. The held consolidation
alone cannot establish the full historical series.

Confirm the service, exposure and temperature conditions for heat,
meal provision and return-home exclusions for overtime, missing tools
for a chef or cook, and required authorised travel in a personal
vehicle. For board, distinguish the adult and trainee alternatives and
review the additional cafeteria deduction separately. The
[installed check](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-schedule-d-import--19-december-2026)
preserves those questions and leaves eligibility unresolved.

### Health industry activity evidence — 19 December 2026

The [private Schedule D comparison](#health-industry-schedule-d-evidence--19-december-2026)
supplied six unit prices and three signed reductions for the
[activity replay](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-activity-replay--19-december-2026).
We checked the following conditions against clause 23 of the
[registered MA000027 edition](../../reviews/workforce-national-award-sources.json).

| Clause | What to check for each appointment |
| --- | --- |
| 23.2(a)(i)–(iii) | Employer measurement, service at this site before 8 August 1991, artificial heat, shade and over one hour of work. Assess the separate paid rest provision above 46°C independently of the cash conditions. |
| 23.3(d) | Board and lodging supplied by the employer, full adult rate or trainee basis, and any additional purchase at ruling cafeteria rates. |
| 23.3(e) | Required overtime after the usual finish or on a shift, supply of an adequate meal with facilities, ability to return home and the further meal review. Record any same-day payment request. |
| 23.3(g) | Chef or cook lacking necessary tools. Preserve the July 2024 rate reference separately from the common comparison window. |
| 23.3(h)(i) | Required, authorised use of a personal vehicle on duty. The comparison uses the minimum rate. |

Review grouping and the treatment of exact rest boundaries and supplied
meals before applying a result. Actual fares, accommodation and meals
under 23.3(h)(ii)–(iii) need separate evidence of the agreed standard
and reasonable expense. No eligibility, payment or safety decision
follows from the fictional comparisons.

For clause 23.2(a), check the timing of each measured change across
40°C or 46°C. Keep consecutive work in the same band together before
rounding. Record the boundary between bands so each rate and the
time above 46°C can be checked independently.

### Health industry expense evidence — 19 December 2026

Checked the retained text of clause 23.3 in the
[registered MA000027 consolidation](../../reviews/workforce-national-award-sources.json)
for the [assignment comparison](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-expense-replay--19-december-2026).
These expenses use the reviewed cost incurred. No Schedule D unit price
substitutes for the underlying account.

| Clause | Evidence to review |
| --- | --- |
| 23.3(a) | Radiation hazard at work, need for the blood count and expense left to the employee. |
| 23.3(b)(v) | Required purchase of rubber gloves, special clothing or safety equipment. Exclude items supplied by the employer. |
| 23.3(c)(i)–(ii) | Work damage or soiling, immediate notice and no employee negligence. Check the exclusion for female hosiery and the cost of replacement, repair or cleaning. |
| 23.3(f) | On-call requirement and receipted installation or rental. |
| 23.3(h)(ii)–(iii) | Duty travel without suitable employer transport, reasonable cost within the agreed mode or standard, and receipts or other evidence accepted by the employer. |

The calculations require separate confirmation of the appointment,
scope, amount and supporting evidence. Keep private accounts outside
the repository. The public source record remains unresolved.

### Health industry annual leave evidence — 19 December 2026

Rechecked the [retained MA000027 consolidation](../../reviews/workforce-national-award-sources.json)
for the [annual leave comparison](../workforce-conditions-costing-v2_20261106/plan.md#health-industry-annual-leave-replay--19-december-2026).
Confirm the applicable scope, classification, first full pay period
and roster before using any figures. The record remains unresolved.

| Reference | Evidence for the comparison |
| --- | --- |
| Definition of shiftworker and 13.2 | Check regular work outside the applicable day-worker span. Record the reviewed status used for 27.3. The additional-week test in 27.2 is separate. |
| 26.1(a), 26.3(a) and (c) | Review the original shift start and finish. The weekend column replaces the weekday shift column. Keep public holidays separate. |
| 27.3(a)–(b) and note | Keep any higher base in ordinary leave pay. Apply 17.5% to the minimum. For a shiftworker compare that amount once against the weekend and shift premiums forgone during the period. |
| C.1.1, general support Level 3 | Minimum AUD 29.11, weekend AUD 43.67 and weekday shift AUD 33.48 per hour. The printed and exact percentage methods can differ. |

Review the choice of penalty basis, any contractual offsets and the
holiday calendar independently. The fictional comparisons do not
establish additional leave, holiday pay or an entitlement to payment.

### Health professional wage evidence — 19 December 2026

Checked [MA000027](../../reviews/workforce-national-award-sources.json)
against the [installed selector](../workforce-conditions-costing-v2_20261106/plan.md#health-professional-wage-replay--19-december-2026).
The held edition remains unresolved for actual appointments.

- A.2.1, B.2 and B.3 require review of the profession, the applicable
  entry qualification and any higher employer requirement. Record the
  resulting AQF level. A person's highest credential alone is insufficient.
- Clause 17.1(a)–(e) has five AQF levels, each with four experience
  bands. Zero completed Level 1 years selects the first year, one or two
  selects years two to three, three to five selects years four to six,
  and six or more selects year seven onward. The support services hours
  threshold in 16.1 does not apply to this comparison.
- PR814029 gives a first full pay period trigger on or after 1 October
  2026. Check Schedule J.4 translation and the retained minimum before
  pricing employees classified as health professionals on 30 September.
- Schedules C.2.1 and C.2.3 give the ordinary, weekend, holiday and
  weekday shift columns. The review compared all 160 printed cells.
  Levels 2 to 4 under 17.2 require separate classification evidence.

### Health professional retained minimum evidence — 19 December 2026

The [held MA000027 edition](../../reviews/workforce-national-award-sources.json)
contains a previous classification table in J.4.3(b). The private
extraction verified its original HTML file against the registered
SHA-256. The two printed columns for each of 12 points matched the
prior text extraction. The weekly column is for full-time employees.
The [candidate comparison](../workforce-conditions-costing-v2_20261106/plan.md#health-professional-retained-minimum-replay--19-december-2026)
keeps those rows separate from the 45 ordinary wage rows.

| September classification | Evidence needed for translation |
| --- | --- |
| Level 1 points 1–6 or Level 2 points 1–4 | Review Schedule B and professional experience under J.4.1. The 14 examples (a)–(n) have 118 mappings. J.4.1(n) gives two outcomes for Level 2 point 4. |
| Level 3 point 5 | Review the duties and experience in J.4.2 before selecting Level 2.1, Level 2.2 or Level 3. |
| Level 4 point 4 | Check the Level 4 translation under J.4.2. |

For the [minimum comparison](../../../docs/condition_release_history.md#compare-a-retained-health-professional-minimum),
use J.4.3(a) and (b) and record the first full pay period on or after
1 October 2026 under PR814029. Check for a continuing clause 22
arrangement under J.4.4 for a previous Level 2 employee. The replay
provides computational evidence only. Actual duties, appointment
history, pay cycle and instrument applicability remain unresolved.

### Credited progression evidence — 19 December 2026

The [held editions](../../reviews/workforce-national-award-sources.json)
support six candidate links for this [hours comparison](../workforce-conditions-costing-v2_20261106/plan.md#credited-progression-replay--19-december-2026).
The source bytes matched their registered digests. The exercise checked
the printed conditions and pay points without determining individual
employment coverage.

| Instrument | Selected pay points | Part-time or casual threshold |
| --- | --- | ---: |
| MA000027, 16.1 and 16.2(a) | Support services Levels 8 and 9, points 1 to 2 and 2 to 3 within each level | 1,824 hours of similar experience |
| MA000031, 16.2 | Resident medical practitioner point 1 to 2 | 1,824 hours of similar experience |
| MA000034, 15.2 | Non-aged-care nursing Level 1 point 1 to 2 | 1,786 hours of experience |

The four new private links matched the existing six support-services
rows, including each destination's weekly and hourly amounts. No step
between levels was created. These clauses use annual movement for
full-time staff. Check acquired and used skills and, for the nursing
case, knowledge gained in practice. Preserve any employer-specific
evidence about credited service and the effective date.

### Annualised wage evidence — 19 December 2026

The retained [MA000027 edition](../../reviews/workforce-national-award-sources.json)
matched its registered HTML digest. The review covered clauses 22.1,
22.2 and J.4.4 for the [cycle and comparison checks](../../../docs/annualised_pay.md#separate-cycle-limits).
The following are evidence requirements for this edition's replay.

- Check the written arrangement, parties, components, covered provisions,
  calculation assumptions and the separate limits for ordinary penalty
  hours and overtime. Check full-time status and the specified support
  services Levels 8–9 or health professional Levels 2–4.
- For J.4.4 check the existing arrangement and previous Level 2
  classification by 30 September 2026. The candidate supports cycles from
  1 October 2026. Review a cycle crossing the transition separately.
- Verify actual starts, finishes, unpaid breaks and acknowledgement each
  pay period or roster cycle. Record extra hours and separate payments.
- Check each 12-month interval from commencement or the shorter interval
  to the first applicable end. Retain evidence for any termination date.
  Review clause 22.2(b)'s 14-day shortfall payment requirement separately.

The [replay](../workforce-conditions-costing-v2_20261106/plan.md#annualised-wage-replay--19-december-2026)
used fictional appointments. Neither the source's unresolved applicability
nor the agreement-specific evidence requirements changed.

### NT community language evidence — 19 December 2026

The private replay checked the registered digests for the
[general agreement](../../reviews/workforce-nt-public-role-sources.json)
and the [Aboriginal Health Practitioner agreement](../../reviews/workforce-public-sector-sources.json).
Poppler and MuPDF agreed on the ten annual amounts per agreement and
the printed dates. The first columns differ, starting on 15 August 2024
and 13 October 2024 respectively. The remaining four dates and both
five-value series agree. Eight of the 20 entries carry column dates
earlier than the registered starts of these agreements.

| Agreement | Rate table | Eligibility text | Review for 2026 |
| --- | --- | --- | --- |
| NTPS general | Schedule 11 Part B, PDF p. 242 | Clause 47, PDF pp. 52–54 | Registered from 6 February. Check 35.3(b) and 35.8 on PDF pp. 39–40 and the payroll calendar. |
| Aboriginal Health Practitioner | Schedule D, PDF p. 124, printed reference 52 | Clause 53, PDF pp. 46–48 | Registered from 31 March. Check 37.7 on PDF p. 34 and the Schedule D adjustment note linking to Schedule 11 Part B. |

Preserve both practitioner references. Review the clause 53.1 direction
and 53.5 approval with the employer. Verify the applicable language
scope, additional duties, willingness, competence assessment and local
tier decision. Check paid leave and changed responsibilities separately.
Expired recognition, alternative tests, discretionary continuation and
pending assessments need individual review.

The [worked example](../../../docs/unit_quote_cli.md#community-language-allowance)
uses a fictional appointment. The [replay](../workforce-conditions-costing-v2_20261106/plan.md#nt-community-language-replay--19-december-2026)
retains both unverified appointment scopes and all comparison flags.

### NT health duty evidence — 19 December 2026

Checked the retained [NT general agreement](../../reviews/workforce-nt-public-role-sources.json)
against its registered digest. Schedule 3 (PDF p. 165) requires Department
of Health employment, United Workers Union membership or eligibility,
and a listed classification. Keep actual appointment coverage unresolved.

- Schedule 3 clause 8.10 (PDF p. 175) requires sonographer duties and a
  minimum fifth P2 increment. Confirm the row interpretation and current
  progression independently. Skills count as salary, including under
  clause 12.1 (PDF p. 178). Verify overtime eligibility, ceilings and
  any other inclusions separately.
- Clause 8.8(b) (PDF p. 174) requires a Post Mortem Assistant with the
  Diploma in Mortuary Hygiene and Technology from the Royal Institute
  of Public Health and Hygiene, London, or an equivalent recognised by
  the Commissioner. Verify income-based, non-lump treatment before using
  35.5. Keep the separate events in 8.7 and 8.8(a) out of this amount.
- Poppler and MuPDF agreed on the 24 professional rows across five
  columns and both five-column annual amounts in Schedule 11 (PDF
  pp. 237 and 243). For 2026 review clauses 35.3(b), 35.5 and 35.8
  (PDF pp. 39–40). Reconcile 13 August with the supplied first full
  fortnight on or after 10 August.

The [worked example](../../../docs/unit_quote_cli.md#nt-health-duties)
uses synthetic reviews. The [installed checks](../workforce-conditions-costing-v2_20261106/plan.md#nt-health-duty-replay--19-december-2026)
preserve the published comparison rows without granting applicability.

### NT health event evidence — 19 December 2026

Poppler and MuPDF agreed on five dates and all 20 amounts across four
rows of the [NT general agreement](../../reviews/workforce-nt-public-role-sources.json),
Schedule 11 Part B, PDF p. 243. Apply the [Schedule 3 scope](#nt-health-duty-evidence--19-december-2026)
and review the operative text on PDF pp. 173–174 separately.

| Clause | What the reviewer must verify |
| --- | --- |
| 8.3(a) | A cleaner worked outside a multi-storey building on scaffolding or similar equipment. Count a day or part once. Exclude the alternative high-cleaning payment in 8.3(b). |
| 8.5 | An agency PH2 orderly worked a required shift in patient contact areas of a hospital security mental health unit. Check the all-purpose treatment separately when combining costs. |
| 8.7 | A listed employee had to handle the body. The examining pathologist determined that the exceptional condition applied. Payment requires approval and is limited to once per employee per body. |
| 8.8(a) | The employee had to help prepare for examination or for burial afterwards and was not performing post mortem assistant duties. Count each examination once. |

The schedule prints 8.7(a) beside **both** the body and the examination
rates. Retain that citation and require a documented decision connecting
the second rate with 8.8(a). If unresolved, omit the affected price.
Keep the qualified assistant’s 8.8(b) annual allowance separate.
The [example](../../../docs/unit_quote_cli.md#nt-health-events) and
[replay](../workforce-conditions-costing-v2_20261106/plan.md#nt-health-event-replay--19-december-2026)
use fictional approval records. The source register remains unresolved.

### NT hourly and weekly evidence — 19 December 2026

The retained [NT general agreement](../../reviews/workforce-nt-public-role-sources.json)
matched its registered digest. Poppler and MuPDF agreed on the five
column dates and all 40 prices for the eight hourly and weekly rows on
PDF p. 243. Use the [Schedule 3 scope](#nt-health-duty-evidence--19-december-2026)
and split the 2026 quotes at 13 August. Keep each printed denominator.

- PDF p. 173, clauses 8.2 and 8.3. Review the PH2 leading hand
  appointment and team size for the full week. Check any all-purpose
  and overtime consequences separately. Exclude window entitlement
  before applying the high cleaning rate. The additional height rule
  covers any part of a further nine metres. Check the part-hour
  treatment for grease traps and work behind stoves separately.
- PDF p. 175, clauses 8.11 and 8.12. Obtain an agency decision covering
  the unusually dirty or offensive work, or required toxic substance
  handling, outside normal duties. Their units differ.

The [calculator](../../../docs/unit_quote_cli.md#nt-hourly-groups-and-weeks)
requires an explicit day grouping or verified week. These choices and
the independent [synthetic replay](../workforce-conditions-costing-v2_20261106/plan.md#nt-hourly-and-weekly-replay--19-december-2026)
leave actual payroll conventions and appointment eligibility open.

### NT special functions evidence — 19 December 2026

The [registered agreement](../../reviews/workforce-nt-public-role-sources.json)
remains unresolved for an actual appointment. The two independent
extractions of Schedule 11 Part A (PDF p. 239) agreed across 30
salary cells, three points per grade over five columns. The
[comparison](../../../docs/unit_quote_cli.md#nt-special-functions)
uses the first two applicable 2026 rates for each point. Verify
coverage, direction, placement and calendar before use.

- Clauses 35.3(b), 35.5 and 35.8 (pp. 39–40) give the August change
  and fortnight conversion. Check the first full pay period on or
  after 10 August. Use the prescribed week under 56.1 (p. 59).
- Schedule 3 clauses 5, 8.4 and 12.1 (pp. 172–173, 178) distinguish
  a competent temporary higher-class assignment from directed
  functions after assessment. Apply the higher salary once to the
  day or just the eligible time respectively. Exclude other salary
  inclusions, including 8.2 and 8.10, from this comparison.
- Check direction and actual continuous time under 59.4–5
  (pp. 61–62). Use the 38-hour overtime divisor except for a
  36.75-hour week on Sunday or outside ordinary hours on a holiday.
  Under 68.2(b) (pp. 69–70) the first two hours Monday to Saturday
  attract 1.5 then 2. Review the separate five-day wording in
  Schedule 3 clause 12.5 (p. 179) before selecting 1.5 on weekdays
  or three hours at 1.5 then 2 on Saturday. Record the selection.
- General Sunday and ordinary shift overtime attract 2, holidays
  2.5. For 74.7(e) (pp. 72–73) review the unrelieved shift and
  exclude employee arrangements, roster rotation and late relief
  before applying 1.5 for the first eight hours then 2.

The [synthetic replay](../workforce-conditions-costing-v2_20261106/plan.md#nt-special-functions-replay--19-december-2026)
does not decide entitlement or exceptions for a real roster.

### NT separate attendance evidence — 19 December 2026

Poppler and MuPDF agreed on 12 pages of the [retained NTPS agreement](../../reviews/workforce-nt-public-role-sources.json)
after normalising whitespace and moving the running page label.
Use the [PH2 salary checks](#nt-special-functions-evidence--19-december-2026)
with these additional decisions for the [same-day comparison](../../../docs/unit_quote_cli.md#nt-separate-overtime).

- Check actual time, continuity across midnight and the weekly divisor
  under clauses 59.5–6 (PDF pp. 62–63). Under 59.8 (pp. 63–64) review
  the four-hour floor and the continuous span for repeated returns.
  Disregard meal breaks when deciding whether visits are separate.
  Exclude customary returns and assess emergency duty and travel
  independently under 61 (pp. 64–65).
- Check the restriction decision, exceptions and any variation under
  62 (pp. 65, 67). Clauses 62.5(e)–(h) distinguish return to work
  from remote work. Review the three-hour or one-hour minimum and
  the repeated attendance cap together with Schedule 3 clause 14
  (pp. 180–181), including 14.5(c). Do not add standby for time
  already paid.
- Select a constant rate under 68.2(b), 74.7 or Schedule 3 clause
  12.5 (pp. 69–70, 73, 179). Check rest separately under 12.2–4,
  including the under-three-hour actual-work test, and review crib
  breaks and Sunday or holiday treatment (pp. 178–179).

The [two comparison bases](../workforce-conditions-costing-v2_20261106/plan.md#nt-separate-attendance-replay--19-december-2026)
differ on short returns. Record which basis applies before using an
amount. The register still leaves actual appointments unresolved.

### Price checks against page images — 19 December 2026

- [x] Verify all OCR and image exceptions and check the 45 added amounts.

At `dca1ecf10b0f`, 99 source files matched their registered hashes.
The [installed selection](../workforce-conditions-costing-v2_20261106/plan.md#price-comparison-with-the-same-options--19-december-2026)
uses 82 of them for 5,221 wage and allowance amounts. Each of the
[previous 5,176 amounts](#price-source-check--18-december-2026)
retained its source hash, row identifier, trigger, unit, value and citation.

Codex transcribed the 511 OCR results and 62 other image exceptions
from 36 pages rendered with MuPDF. All 573 matched as decimals in
row order. For example, the South Australian technical table prints
the same figure for two different adult steps. The Tasmanian ambulance
table separates December 2025 salaries from those triggered by
registration. Both distinctions matter when selecting a rate.

The other 4,603 amounts retain their earlier source checks. A fresh
extraction of the held MA000027 HTML confirmed 13 weekly and hourly
pairs and 19 Schedule D amounts against the cited rows, units and
dates. Twelve pairs are [retained minimum comparisons](#health-professional-retained-minimum-evidence--19-december-2026).
The tool allowance retains its July 2024 trigger. Board and lodging
entries are deductions.

The private record links the originals, page images, transcriptions,
method and unresolved conditions. Its manifest SHA-256 is
`47fbdb6c6bd90121daac0b20b41c66217ad03e8918d225feb7b0d50f3449469a`.
This was an AI-assisted source check. Individual eligibility, pay
periods and wider rule review remain open. No rate changed.

### NT overnight attendance evidence — 19 December 2026

Poppler and MuPDF reproduced the same 12 pages used for the
[separate attendance review](#nt-separate-attendance-evidence--19-december-2026).
The [installed comparison](../workforce-conditions-costing-v2_20261106/plan.md#nt-overnight-attendance-replay--19-december-2026)
addresses two different questions in the retained NTPS agreement.

- Under clauses 59.5 and 59.6 (PDF pp. 62–63), check actual hours,
  the weekly divisor and continuity across midnight. The model carries
  the higher opening multiplier forward and counts pre-midnight hours
  towards the next tier. Salary and divisor follow the date of work.
- Under 59.8 (pp. 63–64) and 62.5 (p. 67), check the guarantee for
  one return and the cap over repeated returns. For an overnight
  attendance the comparison applies the higher daily guarantee once.
  For mixed restrictive visits, verify the longest applicable minimum.

Starting a new tier for each separate return and pricing a minimum
through that tier are explicit modelling choices. Verify these choices,
the daily pay basis and the relevant schedule under 68.2(b) (pp. 69–70),
74.7 (p. 73) or Schedule 3 clause 12.5 (p. 179) before operational use.
The comparison covers up to two consecutive dates. It leaves standby
offsets, meal breaks, rest and individual eligibility for separate review.

### NT roster evidence — 19 December 2026

Poppler and MuPDF reproduced the earlier 12 page comparisons for the
[NTPS agreement](#nt-separate-attendance-evidence--19-december-2026).
Use these checks with the [PH2 roster](../../../docs/unit_quote_cli.md#nt-health-roster).

- Both readers also agreed on PDF p. 176. Schedule 3 clause 9.2(c)
  includes a 30-minute paid meal in the ordinary eight-hour shift.
  Keep it in the paid intervals. Review any additional unpaid gap
  and any agreed change to the shift separately.
- Schedule 3 clauses 12.2–4 (PDF p. 178) concern consecutive time
  off between ordinary duties. Test each 59.8 recall against three
  actual hours. If all are shorter, exclude the series. For a mixed
  series this comparison uses every visit once any reaches three
  hours. Verify that interpretation and all off-duty gaps. Employee
  arrangements are exempt. Use eight hours only for rotating shifts
  on a roster change or a missing shiftworker. Otherwise use ten.
  Preserve ordinary pay during relief. An instructed resumption pays
  double until release and rest starts again at release.
- Clause 12.6 (p. 179) covers the pre-overtime meal and paid cribs.
  The [standard comparison](../../../docs/unit_quote_cli.md#standard-breaks-after-ordinary-duty)
  assumes full ordinary duty, no agreed variation, active minutes
  for the four-hour test and continuous paid minutes for tiers.
- Under 14.2–5 (pp. 180–181), verify the [standby conditions](#nt-health-standby-evidence--18-december-2026)
  and the applicable minimum under 14.5(c), 59.8 and 62.5. Check
  other payments for the same time. A monetary guarantee alone
  cannot identify a paid interval. Review its treatment explicitly.

No real appointment, By-law 38 ceiling, holiday interaction or
additional allowance was approved. The next roster comparison ends
with that roster even if the required rest extends beyond it.

### NT ordinary shift evidence — 19 December 2026

Two readers agreed on eight pages of the [retained NTPS agreement](#nt-special-functions-evidence--19-december-2026)
after normalising whitespace, running labels and the position of the
Port Service Workers heading. Both reproduced all three PH2 rows on
PDF p. 239. The [shift comparison](../../../docs/unit_quote_cli.md#nt-ordinary-shift-premiums)
requires the following checks.

- Check 35.5–6 (p. 39) and 69–72 (pp. 70–71). Use the dated annual
  point times 6 divided by 313 and weekly hours. Keep the 38-hour
  salary allowance separate. Confirm the shiftworker roster, other
  penalties and any consolidated arrangement. The weekend additions
  are 50% Saturday and 100% Sunday. The holiday addition is 150%,
  with a four-hour minimum for that addition per attendance. Verify
  the applicable declarations under 91 (p. 118).
- Schedule 3 clause 9 (pp. 175–176) distinguishes starts from 06:00
  to before 10:00 and from 10:00 to before 18:00. The latter adds
  15%. A strict night majority overrides the start band and adds
  25%. Review continuity exceeding four weeks for 30%, including
  the provision for a break of up to two shifts. Check rotation,
  ordinary hours, the paid half-hour meal and any variation.
- Under 13.1 (p. 179) retain one attendance over a meal. At least
  half on a Sunday or holiday qualifies the whole shift, limited to
  one selection for that date. Check both shifts together. Review
  competing special dates or more than two shifts separately.

Clause 13.1(d) points to 8.10(b), which concerns sonographers on
p. 175. Clause 72.1(d) points to Schedule 3 clause 9 for shift rates.
The explicit comparison uses one addition per portion, holiday before
Sunday, and uses credited holiday hours for the minimum. It counts
paid time for the duration tests. Resolve the cross-reference, competing
payments and actual roster facts before any payroll use. No appointment
or real holiday calendar was approved.

### NT short-notice evidence — 19 December 2026

Two text readers agreed on 13 pages of the [retained NTPS agreement](#nt-special-functions-evidence--19-december-2026)
using the [ordinary shift checks](#nt-ordinary-shift-evidence--19-december-2026).
The [change comparison](../../../docs/unit_quote_cli.md#nt-short-notice-shift-changes)
covers full-time PH2 shiftworkers within the same 2026 salary scope.

- Schedule 3 clauses 10.1–4 (PDF p. 176) require review of the regular
  hours, the week of notice and the essential direction. Compare each
  changed duty with its original start and finish. For this calculation
  measure seven elapsed days to the earlier start. The absence exception
  depends on the agency's own notice. Keep the usual rate inside the
  original span. Outside it, substitute the overtime rate while notice
  remains short. Deduct base salary already paid for that time.
- Check 59.4–6 (pp. 61–63) and 74.1–2, 74.7 (pp. 72–73), including
  direction or written approval and the applicable roster. Use double
  time or 2.5 times on a holiday. Use 38 hours for the divisor except
  for a 36.75-hour employee on actual Sunday or holiday portions.
  Carry a higher opening multiplier over midnight. Treat each side
  of the roster as a separate period, continuing across an unpaid
  meal without paying for the gap. Price each date at its salary.
- Review the interpretation of usual weekday pay and the holiday
  minimum under 72 and Schedule 3 clauses 9 and 13 (pp. 71, 175–176
  and 179). Credit either all holiday hours or just those still paid
  at the holiday premium when this changes the balance. Date the
  balance on retained actual holiday work first, otherwise on the
  first retained portion deemed to be holiday work.

These are explicit comparison assumptions. Check any same-week
alteration, agency variation, other salary inclusions, mixed claims
and the actual direction and roster before operational use. This
review establishes neither appointment coverage nor payroll approval.

### NT dental duty evidence — 19 December 2026

Two text readers agreed on seven pages of the [retained NT agreement](#nt-dental-assistant-qualification-and-salary-points--18-december-2026).
The [roster comparison](../../../docs/unit_quote_cli.md#nt-dental-assistant-duty-times)
uses the T1 base salary and full-time coverage checks on PDF pp. 39
and 165. Keep the qualification, point and pay-period review.

- Schedule 3 clause 11.2(c), p. 177, gives 405 minutes per weekday
  and 180 on Saturday. A CEO determination may change the times
  within 07:30–17:30 on weekdays or 07:30–13:00 on Saturday. This
  comparison keeps the daily totals fixed.
- Clause 57, p. 59, excludes meal time. Check one internal unpaid
  meal of at least 30 minutes where needed and a maximum of five
  continuous hours on each side. Refer authorised exceptions for
  separate pricing. The two 15-minute tea breaks under Schedule 3
  clause 15, p. 181, count as duty.
- Read clauses 63.3 and 67–68, pp. 68–69, together with Schedule 3.
  The Saturday rate in 67.2 names Schedules 1 and 7. Check the
  interaction of the Saturday span and overtime separately for T1.
  The ordinary comparison requires a review reference on Saturday
  and adds no premium. No actual payroll decision was made.

### General cap evidence — 19 December 2026

At `beee4b4`, rechecked all eight held editions against
`conductor/reviews/workforce-historical-super-sources.json` and the two
ATO records under `superannuation.commonwealth` in
`conductor/reviews/workforce-national-award-source-rates.json`.
Two text readers confirmed tables 21 and 24 on PDF pages 41 and 44 of
the retained federal thresholds. Both historical pairs agree with the
successor [general rate and cap tables](../../../docs/period_contributions.md#price-the-australian-general-super-guarantee).

| Financial year | General rate | Maximum base (AUD) | Period |
| --- | ---: | ---: | --- |
| 2022–23 | 10.5% | 60,220 | Quarter |
| 2023–24 | 11% | 62,270 | Quarter |
| 2024–25 | 11.5% | 65,070 | Quarter |
| 2025–26 | 12% | 62,500 | Quarter |
| 2026–27 | 12% | 270,830 | Financial year |

The qualifying earnings guidance and the rates table place the change
on 1 July 2026. The [installed comparison](../workforce-conditions-costing-v2_20261106/plan.md#payments-across-cap-windows--19-december-2026)
used local payment dates. All ten source records retain unresolved
applicability. No workbook year label establishes a payday or identifies
an employee's scheme.

### Queensland adjustment evidence — 19 December 2026

The [July 2023 update](../../reviews/psa-prior-provenance-20261106.md#why-the-queensland-figures-cannot-be-added)
is the held `qld-top-up` record. At `64dbab9`, two text readers produced
the same passage after removing whitespace on PDF page 31. Verify the
one-off paragraph separately from the recurring arrangement on that page.
The [historical comparison](../../../docs/period_contributions.md#queensland-one-off-contribution-comparison)
uses the non-police example only. The total target is 12.75% of 2022–23
ordinary time earnings. The possible adjustment year is 2023–24.

The source gives no appointment-specific eligibility, exact settlement
date or evidence of payment. Require the earnings statement, disjoint
employer and adjustment credits, scheme and appointment review, and
evidence for any assumed dates. Keep all eight historical sources and
both successor records unresolved for actual workers.

### NT advice and Second Roster evidence — 19 December 2026

Rechecked the [NT medical allowance schedules](#northern-territory-medical-allowance-schedules--3-december-2026)
against the retained AE534347 text and prior extraction. All 352 amounts
agree with those derivatives across 147 wage, 45 callback and 160 other
allowance entries. The registered PDF remains unavailable. Keep all
three grids unresolved and 2025 for comparison only.

* PDF pp. 66–68, clauses 51.8(c), 51.9(c) and 51.10(a), (e)–(f),
  and p. 146, paragraph 3.1.3 distinguish a directed advice period from
  exceptional workplace returns. Use the published whole-dollar Night
  or Day/Night rate on p. 139 once per period. Confirm approval, the
  restriction and absence of a different approved payment arrangement.
* PDF pp. 61–63, clauses 48.4, 48.15–16 and 48.20–23 distinguish the
  salary-based return guarantee and ceiling from specialist First Roster
  fees. Keep the [advice calculation](../workforce-conditions-costing-v2_20261106/plan.md#nt-clinical-advice-replay--19-december-2026)
  separate from both the fixed fee and Second Roster.
* For Second Roster, clauses 51.8(d) and 51.9(d) cover advice, returns,
  travel and incidentals in the annual allowance. Subtracting 20% of
  SMO1.1 (p. 138) from the printed amount (p. 139) gives AUD +1.00,
  +0.80, +0.40, 0.00 and +0.20 for 2025 through 2029 respectively.
  Retain both bases for review. Do not infer a rounding rule, add a
  telephone or overtime payment, or assume a CEO variation.

The missing edition and individual appointment checks stay open.

### ANU professional engagement evidence — 19 December 2026

Verified the registered hashes of the [ANU agreement](../../reviews/workforce-anu-psychology-sources.json)
and [notice 564034](../../reviews/workforce-research-appointments-sources.json).
The notice quotes ANU Officer 7 at AUD 75.68–79.47 per hour including
25% casual loading. Apply each quoted rate once. Clause 22.11 (PDF p. 27)
distinguishes this professional engagement from casual sessional teaching.

Two PDF readers agreed on clauses 14.15–19 (p. 17). Check the three-hour
case and the one-hour provisions for a student expected to attend or a
worker with a primary occupation. Check the teaching calendar and public
holidays for the student provision. A shorter arrangement under 14.19
requires a request and supervisor agreement. Resolve overlapping facts
before selecting a minimum. The advertisement establishes none of these
personal circumstances.

The notice lists 12.5% superannuation separately. Clause 25.1(b) (p. 30)
compares that percentage with the statutory minimum. The
[worked comparison](../workforce-conditions-costing-v2_20261106/plan.md#direct-hourly-minimum-replay--19-december-2026)
excludes superannuation. The agreement's operation, engagement, rate step
and other terms remain unresolved. No default price changed.

### Dated Queensland allowance evidence — 19 December 2026

Implementation `369cff67d449`. Poppler and MuPDF confirmed the nine
HPDO3 amounts in clause 64 (pp. 25–26) against the [June 2022 C42 table](#historical-queensland-development-table--18-december-2026)
in section 1.1. Section 1.3 gives the annual part-time calculation
for the $1,781 amount from 17 October 2021. This identifies the basis
for one amount in the row for other eligible employees. The next
printed change on 17 April 2022 ends that column.

Of ten amounts checked, eight others in HPDO3 and the separate
October 2024 policy's Category D amount lack this dated evidence.
All ten remain excluded from direct pricing. The [two-source replay](../workforce-conditions-costing-v2_20261106/plan.md#dated-allowance-example-replay--19-december-2026)
also refused selection when either source lacked verified coverage.
The registered scopes and their eligibility decisions are unchanged.

### Queensland period salary evidence — 19 December 2026

At `307b2db` Poppler and MuPDF confirmed the relevant definitions and
table entries in 13 PDF pages. The [historical source records](../../reviews/workforce-historical-super-sources.json)
pin the Queensland 2023 regulation as made and the federal rates table.

* Read sections 2, 4 and 5 on pp. 4–5 for commencement, the two bases
  and the termination exceptions. Check the employer list, scheme and
  period under sections 6–10 (pp. 6–7). Sections 11–18 (pp. 8–10)
  cover nomination, compensation and agreements that may change the result.
* Read Schedule 1 pp. 90–93 by column. The part 1 comparison covers
  eligible casuals in item 2 and employees under 75 outside items 1–4
  in item 5. The part 2 scenarios use the scheme's basic or comprehensive
  accumulation arrangement under 75. Establish the actual contribution
  percentage separately for comprehensive members.
* Schedule 2 p. 94 identifies the charge percentage. Table 21 p. 41 of
  the federal thresholds gives 11% in the 2023–24 general column.
  Do not substitute a capped quarterly OTE base for period salary.

The [installed replay](../workforce-conditions-costing-v2_20261106/plan.md#queensland-period-salary-replay--19-december-2026)
used fictional verified scopes. The original eight historical records
remain unresolved for actual workers. Confirm the applicable notice,
amendments, membership and employer terms before any real use.

### Queensland employer rows — 19 December 2026

At `d2d23bf` two PDF readers checked the [pinned editions](../../reviews/workforce-historical-super-sources.json)
on 21 pages including the [rate evidence](#queensland-period-salary-evidence--19-december-2026).
Section 35 of the as-made regulation replaces the 2021 Notice's
Schedule 2. Read the key on p. 19, part 1 on p. 20 and part 2 from
p. 35. A blank compulsory column establishes no individual membership.
Check the initial arrangement and subsequent transfers on pp. 15–16.

| Later employer label | Scopes | Schedule page | Evidence to obtain for a historical scenario |
| --- | ---: | ---: | --- |
| Queensland Ambulance Service | 46 | 26 | Service officer status and casual status |
| Metro South Health | 2 | 20 | Legal employer established under the Hospital and Health Boards Act 2011 |
| Griffith University | 7 | 62 | Employer approval of scheme membership |
| CQUniversity | 1 | 52 | Confirm Central Queensland University and approval or qualifying transfer |

The transfer path requires non-casual employment since 1 July 2014
and both scheme membership and employment by the Department of
Education, Training and Employment immediately beforehand. Check
the employee category independently. Fixed term alone cannot decide it.

The 46 ambulance scopes start in September 2026. The other ten lack
an effective start. Three missing originals affect five of the 56
scopes, covering Griffith dental public health and paramedicine
at two grades each and one nursing role at CQUniversity. Even recovery
would leave the dated appointment, fund, category, actual arrangement
and rate to establish. The [accumulation check](../../../docs/period_contributions.md#check-a-queensland-accumulation-row)
promotes none of these later references.

### Development balances — 19 December 2026

At `d60d5af` four primary files matched the hashes used by the
[development comparison](../../../docs/condition_release_history.md#compare-development-claims-with-workbook-limits).
Poppler and MuPDF checked 11 pages. The additional scanned SA page
was checked visually against its retained OCR.

* R8. The [Victorian specialist agreement](https://amavic.com.au/media/rppjzdei/amavic_medical-specialists-enterprise-agreement-2022-2026.pdf#page=65)
  operated from 3 November 2022. Read clauses 41.1–2, 41.4–6
  (PDF pp. 65–67, 69–70) with Table 2.1 on p. 133. The March 2022
  column gives AUD 29,000.16 at 35 hours. Reconcile earlier support
  within this benchmark. A fractional appointment earns one
  thirty-fifth per contracted hour. The separate device limit sits
  inside the benchmark and cannot roll forward. General carry requires
  qualifying circumstances and evidence. Check repeat restrictions
  for fractional staff and the overall two-year full-time limit.
* R14. The [SA agreement](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=29)
  clauses 45.1.2–5 on PDF p. 29 distinguish annual limits of AUD
  22,000 and 11,000 and two-year limits of AUD 44,000 and 22,000.
  Confirm non-casual status, nominal half days, first full pay period
  and manager approval. The illustrative year uses the 14 April
  anniversary. Clause 45.1.5 prints an end date of 13 April 2018
  despite the 2022 approval. No transitional amount was inferred.
* R20. The rescinded [NSW bulletin](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/IB2022_037.pdf#page=2)
  pp. 2–3 updates the device amount. The [policy](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/PD2019_043.pdf#page=15)
  pp. 15–16 and 18 separates the Level 1 funding ceiling from the
  three-year device cycle. Verify the private-practice election, part-time
  fraction, annual allocation date and employer purchase conditions.

All three comparisons require separate evidence of balances and spending.
The [installed checks](../workforce-conditions-costing-v2_20261106/plan.md#development-claim-replay--19-december-2026)
qualify the calculation only.

### Specialist pay sources — 19 December 2026

At `aece73d` the [installed comparison](../../../docs/condition_release_history.md#compare-specialist-salary-and-development-pay)
uses seven [registered editions](../../reviews/workforce-public-sector-sources.json)
for verification. Two PDF readers checked 27 pages including 96 printed
annual entries. The comparison selects only the editions for the date.

* Queensland, 1 July 2022 through 30 June 2023. Compare the 12 staff
  specialist points MO1-1 through MO4-1 in clause 13.6 on PDF p. 20
  of each award. Switch from September 2021 to September 2022 on
  1 September, then to the unchanged March reprint on 1 March 2023.
  MOCA5 pp. 9, 12–13, 22, 40–42 and MOCA6 pp. 1, 11, 17–18, 33,
  55–56 and 59 give the grade, floor, salary and AUD 21,500 allowance.
  Use the higher printed annual figure. Switch agreements on certification
  on 2 June 2023. Preserve the July 2022 date of the MOCA6 column
  separately. Check retrospective entitlement and pay cycles before use.
  The MOCA5 L21 fortnightly entry reads `7,818,20`. Its annual entry
  is distinct and no fortnightly rate was inferred.
* The [grade conflict](../../reviews/qld-eb11-workbook-reconciliation-20261106.md#staff-specialist-pay-points-and-award-floors)
  remains at E26. The upper amount matches L29 in the September 2022
  award and exceeds L27 by AUD 23,063. C2-1 and MO1-1 also have equal
  L18 amounts. Only the latter is a staff specialist.
* WA, 2 September 2022 registration through 30 June 2023. Use the five
  named Schedule 1 employers in the example API. Check the increment,
  pay period, election and any alternative terms. Clauses 26–30 and
  Tables 2–3 of the registered text cover the comparison. On PDF p. 31
  clause 27(13) requires actual absence of an election to deem A.
  Missing records cannot prove this. A includes private practice income
  in salary. Do not add it again. B requires written employer agreement.
  The annual amounts on pp. 36–37 are AUD 28,909 for A and 3% of the
  Year 6 base for B. Tables on pp. 77–78 supply all nine increments.
  The 2024 variation pp. 79–80 corroborates the July 2022 columns.

Country schedules, alternative terms, clinical academics, executive
appointments, private earnings, facility charges and actual payments
remain outside this comparison. No new appointment was verified.

### Specialist review targets — 19 December 2026

Commit `2e67367` links the [specialist comparisons](#specialist-pay-sources--19-december-2026)
to the [public review targets](../../reviews/workforce-public-sector-fine-scopes.json).
Queensland retains the original L18, L27 and L29 references. The nine
additional full-time scenarios cover L19–L26 and L28 from 1 July 2022
through 30 June 2023. Each links to the three awards and two agreements.
Their separate identifiers keep them out of the historical workbook
endpoint set. C2-1 remains separate from the staff specialist stream.

The new WA target covers a full-time Arrangement B consultant from
2 September 2022 through 30 June 2023. It shares the registration,
registered text and variation with A. Actual employer, increment, work
pattern, written agreement and pay period still require review.

The 41 portfolio tests passed. Using the clean Python 3.15.2 installation,
the [file check](../../../docs/source_candidate_links.md#check-the-retained-source-files)
matched 289 of 321 originals. It returned 1 for the same 32 missing
files affecting 40 targets. The 505 existing targets were unchanged.
The report now has 515 targets and 787 links. Only the two public medical
screens gained dependencies. All 462 comparisons mapped to exactly one
of 14 review targets and retained their required source editions. All
576 broad screens remain excluded from default costing.

### Victorian pharmacy table — 19 December 2026

The [award](https://awards.fairwork.gov.au/MA000157.html) captured on
19 December consolidates changes through 1 July. Clause 12.4(f) lists
five Grade I, four Grade 2 and six in-charge rows. The
[review targets](../../reviews/workforce-vic-public-role-fine-scopes.json)
keep the two equal weekly amounts at the grade boundary separate.
The in-charge groups are separate labels. Check clauses 3 and 4,
Schedule C.5, any applicable agreement, employer, role, classification,
work pattern and actual pay cycle before applying a rate. The Bendigo
advertisement remains independent. Group labels do not establish
automatic progression. Student and intern percentages and allowances
are outside this weekly table.

The [register](../../reviews/workforce-vic-public-role-sources.json)
preserves the 2 December capture on the first-year target. Its original
bytes are still missing. The new capture has a different digest.
The separate PR799436 PDF returned HTTP 403. The consolidated award
identifies the variation and the [annual review](https://www.fairwork.gov.au/about-us/workplace-laws/annual-wage-review/annual-wage-review-2026)
explains the timing used for the [comparison](../workforce-conditions-costing-v2_20261106/plan.md#victorian-pharmacy-replay--19-december-2026).

The installed file check matched 290 of 322 fingerprints across 329
source records. It returned 1 for the same 32 missing originals and
40 affected targets. The 14 new targets brought the total to 529 with
801 links. Only the Victorian public pharmacy screen changed.
All 576 broad screens remain excluded from default costing.

### Pharmacy training references — 19 December 2026

The [19 December capture](#victorian-pharmacy-table--19-december-2026)
also supports two conditional training roles. Schedule C.5.1 and C.5.2
of [MA000157](https://awards.fairwork.gov.au/MA000157.html) use the
first Grade I rate. The [two review targets](../../reviews/workforce-vic-public-role-fine-scopes.json)
have no independent published pay point. Confirm the appointment, training
status and rounding provision separately. Clause 12.4(f) does not give a
separate student definition in this capture. Higher qualifications also
require evidence of the recognised qualification and the applicable band.
No automatic equivalence or choice among qualifications is assumed.

The installed source check retained all 529 earlier targets and added
two, bringing the total to 531 targets and 803 links. Only the Victorian
public pharmacy screen changed. All 576 broad screens remain excluded.
File verification returned 1 with 290 of 322 fingerprints matched.
The same 32 missing originals affect 40 targets.

### Costing file reconciliation — 19 December 2026

The [combined check](../../../docs/source_candidate_links.md#keep-the-candidate-and-report-together)
matched 100 of 101 required files across 94 batches. The 19 December
capture of MA000157 supports all 15 new weekly entries. The main
register still has 32 missing originals, including the 2 December
capture. The narrower costing check covers only selected dependencies
and includes separate superannuation records.

The missing NT medical agreement AE534347 accounts for three source
IDs and three batches. Schedule 1.1 contributes 147 wage amounts,
Schedule 1.2 adds 160 allowance amounts and nine callback rows add
45 amounts. Removing these three batches explicitly left 91 batches
with all 100 files matched. The export did not filter missing inputs.
The [comparison](../workforce-conditions-costing-v2_20261106/plan.md#paired-costing-export--19-december-2026)
preserved every other dependency and all 25 historical salary results.
Retain the gap until the registered original matches its fingerprint.

### South Australian pay points — 19 December 2026

Rechecked the two [retained editions](#south-australian-adjacent-columns--18-december-2026).
The 2021 salaried agreement, clause 7.2 on PDF page 11, specifies the
August triggers. The signed 2022 medical agreement, clause 6.1 on
page 8, specifies the April triggers. Both specify the first full pay
period commencing on or after the trigger.

| PDF page | Schedule | Pay points | Dated amounts |
| --- | --- | ---: | ---: |
| 53 | Administrative services and managers | 37 | 148 |
| 72 | Medical scientists | 27 | 108 |
| 78 | Professional officers | 20 | 80 |
| 79 | Technical services | 38 | 152 |
| 44 and 47 | Consultants under two salary sacrifice schemes | 18 | 72 |

The four dated columns cover 2021 through 2024. Exclude the undated
current column and the separate management allowances. The page review
corrected a shift in three PO5 increments before import. All 560 amounts
then agreed with a separate OCR pass over the rendered rows, including
the 15 already in the historical file. The additional 477 salaried and
68 consultant records remain private candidates. None matched a
workbook endpoint directly in the corresponding stream. The
[pay cycle comparison](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#check-the-timing-assumption)
leaves the appointments, grading, protected pay and actual dates open.

### SA salary protection — 19 December 2026

Visual review of ET-21-05787 PDF page 11 confirmed the separate
[catch-up and equality rules](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#protected-salary--19-december-2026).
The private comparison used four dated amounts from each of 122 pay
points on pages 53, 72, 78 and 79. All 18 consultant pay points from
the other agreement failed the edition check. No source or employee
was newly accepted. The [administration comparison](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#what-the-administration-cells-can-tell-us)
has multiple solutions for every cycle. Only independent worker and
payroll records could establish the original rate and dates.

### Scientist overtime evidence — 19 December 2026

Poppler and MuPDF read the same retained November 2025 award identified
in the [schedule review](#south-australian-scientist-schedule-dates--18-december-2026).
Both confirmed the three-hour and weekend provisions, holiday rate,
actual-work minimum and time-off clause on PDF page 13. Page 14
separates recall, breaks and part-time conditions. All 11 MS1 and
MS2 rows on page 38 agreed with the private wage batch, including
the sixth MS1 increment used for MS2 overtime. The
[daily calculation](../../reviews/sa-scientist-overtime-capability-20261106.md#daily-scientist-overtime--19-december-2026)
requires an independently reviewed appointment and calendar. The
registered edition remains unresolved for actual worker coverage.

### Scientist recall evidence — 19 December 2026

The two retained readings of the [November 2025 award](#scientist-overtime-evidence--19-december-2026)
agree on clauses 6.2.7–8 on PDF page 13 and 6.2.9–11 on page 14.
The three-hour recall minimum and repeat exclusion concern payment.
The rest threshold uses accumulated actual work. At exactly three
hours, check the full gap between shifts for eight consecutive hours
off. The [worked example](../../reviews/sa-scientist-overtime-capability-20261106.md#workplace-recall-and-recovery--19-december-2026)
records the choice of repeat anchor, guarantee placement, rounding,
directed basis and treatment after release. These require case review.
No appointment or current applicability was established. Part-time
consent and daily thresholds in 6.2.12 remain separate.

### Scientist part-time evidence — 19 December 2026

Poppler and MuPDF agreed on clause 4.2.4 on PDF page 6 of the
[November 2025 award](#scientist-overtime-evidence--19-december-2026).
The same retained edition links actual hours to the full-time rate.
On page 14, clause 6.2.12 requires agreement for overtime, provides
for ordinary extensions through 7½ hours and sets a payment trigger
above eight hours. The daily rates and cash minimum are on page 13.

The [two costing conventions](../../reviews/sa-scientist-overtime-capability-20261106.md#part-time-scientist-days--19-december-2026)
keep the treatment of the intervening half-hour visible. Confirm the
applicable instrument, employee agreement, conversion basis and
treatment of short excess time before using a real appointment.

### Scientist duty evidence — 19 December 2026

Both retained text readings of the [November 2025 award](#scientist-overtime-evidence--19-december-2026)
agree on the standard hours and meal interval on PDF page 13.
Page 14 separates the five-hour weekend and holiday break check in
6.2.10 from the ordinary shift provisions in 6.3.1.1 to 6.3.1.5.
The [combined example](../../reviews/sa-scientist-overtime-capability-20261106.md#combined-scientist-duty--19-december-2026)
records how it treats a block crossing a holiday boundary and how
ordinary premiums interact. Confirm those choices, roster approvals,
permanent night history, eligibility and any separate meal allowances
before assessing a real appointment. The comparison establishes no
individual payroll outcome.

### Scientist meal and holiday evidence — 19 December 2026

Both text readings of the [retained November 2025 edition](#scientist-overtime-evidence--19-december-2026)
agree on clauses 5.3.1.1 to 5.3.1.4 on PDF page 8. They distinguish
the two-hour extension from exceptional work across an unpaid
meal break, limit payment for supplied meals and preserve overtime.
Page 15, clauses 6.4.1 to 6.4.3, ties the additional payment to the
usual hours on that weekday or an agreed replacement day.

The [historical comparison](../../reviews/sa-scientist-overtime-capability-20261106.md#scientist-meals-and-rostered-holidays--19-december-2026)
requires review of the governing terms, actual roster, direction,
meal necessity, supply, payment basis and any agreement. The clauses
alone do not establish the appointment, the components of a day's
pay or that leave was taken. Earlier editions remain separate.

### Scientist certificate evidence — 19 December 2026

Both retained readings of [page 8](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf#page=8)
in the [November 2025 edition](#scientist-overtime-evidence--19-december-2026)
distinguish required initial training in 5.3.2.1 from an agreed
officer renewal in 5.3.2.2. Clause 5.3.2.3 excludes the cost of
gaining a qualification held before the requirement arose.
The opportunity to train in ordinary hours depends on availability.
The [expense example](../../../docs/assignment_costing.md#sa-scientist-first-aid-courses)
keeps that decision separate from the availability allowance
in 5.3.2.4. Confirm the applicable terms, role, training requirement,
dates, agreement and unreimbursed expense for each appointment.
