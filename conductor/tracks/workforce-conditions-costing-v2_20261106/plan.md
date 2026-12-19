# Versioned extraction and static/dynamic costing — implementation plan

Status: in progress. Raw workbook intake, scoped source contracts and a limited
flat-hourly costing foundation are implemented; semantic extraction, source-backed
conditions and the remaining phases are not complete. See the receipt below.

The [minimum/overtime interaction review](../../reviews/minimum-overtime-interaction-20261106.md)
documents the double-counting hazard and the isolated implementation of one
explicitly selected interaction. Source commits `232edfe` and `6752a03` require
separate reviewed interaction evidence and preserve all rule provenance. Local
validation passed 152 tests, Ruff, strict basedpyright and Bandit on Python
3.15.2 using the existing qualified dependencies. A source distribution and wheel built; the wheel imported outside the checkout.
Outgoing-history Gitleaks and Presidio were reviewed; [PR #49](https://github.com/edithatogo/microcosting_healthworkforce/pull/49) passed exact-head checks and merged as `009dad2`. Receiving-main CI and Security passed; the merged source lane was retired. The synthetic scenario does
not establish an applicable real-world entitlement or complete other rule
interactions.

The [Victorian scientist reconciliation](../../reviews/victorian-scientist-source-reconciliation-20261106.md)
now traces the historical salary endpoints to the cited agreement's salary
circular and confirms the internal RX1/RX4 label conflict. The row remains an
unaccepted candidate pending grade intent and employer applicability.











## Tasmanian public-sector discovery — 6 November 2026

The [Tasmanian discovery review](../../reviews/tas-public-source-discovery-20261106.md) identifies later allied-health, ambulance, nursing and rural-medical leads and a documented distinction between ambulance decision and commencement dates. Direct decision downloads returned HTTP 403; source bytes, scope, variations and actual worker applicability remain unverified.

## Reviewed retrospective pay-period authority — 6 November 2026

[PR #62](https://github.com/edithatogo/microcosting_healthworkforce/pull/62), commit `bf5ba84`, adds an explicit reviewed retrospective interval and knowledge cutoff to first-full-period resolution. Synthetic tests preserve rejection without authority and check date bounds, source hash and employer scope. Local CI passed 178 tests, Ruff, strict basedpyright and Bandit on Python 3.15.2; outgoing Gitleaks and reviewed Presidio passed. PR #62 passed exact-head checks and merged as `4281e48`; receiving-main CI and Security passed. The clean worktree and local branch were retired; the remote branch was already absent. This does not infer retrospective legal effect or implement retrospective condition-release pricing, backpay or cash timing.

## Retrospective source boundary — 6 November 2026

The [source-boundary review](../../reviews/retrospective-source-boundary-20261106.md) records an ACT pay trigger predating the agreement's operation and a synthetic fail-closed reproduction. The current pay-period and source contracts cannot yet represent a verified later source as retrospective authority for an earlier entitlement date. Keep source operation, reviewed retrospective scope, knowledge date and cash timing distinct; do not change an operative date to force acceptance.

The isolated `codex/workforce-retrospective-conditions` worktree combines the
unmerged release-history source with commits `c17e8b5` and `6774222`: explicit
reviewed retrospective source coverage and a history guard against selection or
replay before the release's knowledge date. Synthetic static/dynamic and forged
early-replay checks pass. The combined local tree passed 185 tests, full Ruff,
basedpyright and Bandit on Python 3.15.2 using the integrator's existing
environment. This is local evidence only; PR #59, outgoing privacy review,
exact-head Actions and receiving-main integration remain outstanding. Follow-up
`b6d8c57` preserves original hashes for releases without the new fields and
includes reviewed authority in new hashes. Nine affected history/retrospective
tests, focused Ruff and basedpyright pass, including a comparison with the
original PR #59 hash. PR #59 passed its updated head `2ec7251` and merged as
`2b0f78b`; receiving-main CI and Security passed. Its clean worktree and local
branch were retired, and the remote branch was absent. No real-world
retrospective applicability, backpay or cash timing is established.

The source-only retrospective integration branch is now [PR #64](https://github.com/edithatogo/microcosting_healthworkforce/pull/64),
head `795fddc`. Nineteen focused tests, Ruff and basedpyright passed against
current main; all three outgoing commits passed Gitleaks and reviewed Presidio.
Updated head `e34c3e8` passed Actions and Codecov and merged as `6c3fd82`;
receiving-main checks and worktree retirement remain pending.

## Derived component interactions — 6 November 2026

[PR #61](https://github.com/edithatogo/microcosting_healthworkforce/pull/61), commit `cca138a`, adds source-linked ordered fractional dependencies to static and dynamic condition costs, retaining the base ledger and exact additive amounts. Synthetic checks cover an allowance and its incremental superannuation without double counting, parity and expiry during a shift. Local CI passed 176 tests, Ruff, strict basedpyright and Bandit on Python 3.15.2 before rebase; eight affected tests passed after rebase. Outgoing Gitleaks and reviewed Presidio passed; hosted checks and integration are pending. The ACT advanced-skill allowance illustrates the need but individual eligibility, approval, on-cost rates and effective rules remain unverified. Source worktree: `[local worktree]`.

PR #61's updated head `1687aea` passed hosted Actions and merged as `1088ce2`.
Receiving-main CI and Security passed; its clean worktree and local branch were
retired and the remote branch was absent.

The isolated `codex/workforce-retro-derived` worktree combines PR #64's source
with PR #61 and adds `a30f3bb`, requiring separate reviewed retrospective
authority for a derived allowance. Ten focused synthetic tests, Ruff and
basedpyright pass, including static/dynamic parity and failure on missing or
out-of-scope authority. The lane depends on PR #64 and still needs outgoing
privacy review and hosted integration. The source-only successor is [PR #65](https://github.com/edithatogo/microcosting_healthworkforce/pull/65)
at `f56806b`: fourteen focused tests, Ruff, basedpyright, Gitleaks and reviewed
Presidio passed; hosted checks are pending. It does not infer an allowance from
a retrospective salary or determine individual entitlement.

## First-full-pay-period resolver — 6 November 2026

[PR #60](https://github.com/edithatogo/microcosting_healthworkforce/pull/60), commit `74e838a`, resolves an explicitly reviewed first-full-period rule using a complete caller-supplied payroll calendar and source scope. A synthetic dynamic shift verifies that the old and new rates split at the resolved boundary. The retained ACT administrative, support, technical and ambulance editions each contain first-full-period wording at C2.2.2; actual eligibility, payroll boundaries and source selection remain unverified. Local CI passed 176 tests, Ruff, strict basedpyright and Bandit on Python 3.15.2; outgoing Gitleaks and reviewed Presidio passed. PR #60 passed exact-head checks and merged as `8aa4aff`; receiving-main checks are pending. Backpay, cash timing and inferred calendars are not implemented. Source worktree: `[local worktree]`.

## ACT public-sector source batch — 6 November 2026

The [ACT batch review](../../reviews/act-public-sector-source-batch-20261106.md) records six retrieved and hash-verified primary source files with separate candidate SourceRecords. The medical file is a determination with a retrospective variation. The batch review now traces each instrument’s coverage clause and classification schedule, including historical employer wording. Seven held ACT candidates are linked to ten ACT/public screening targets in a versioned 576-row private register; links remain applicability-unassessed. Worker-specific scope, later changes, rights and accepted conditions remain unresolved.

## Knowledge-dated release history — 6 November 2026

[PR #59](https://github.com/edithatogo/microcosting_healthworkforce/pull/59), commit `f47275b`, adds a linear, scope-bound condition release history, explicit knowledge-date selection and content-hash pins for replay. Synthetic static and dynamic cases demonstrate a later-known retrospective correction and unchanged frozen earlier results. Local CI passed 176 tests, Ruff, strict basedpyright and Bandit on Python 3.15.2; outgoing Gitleaks and reviewed Presidio passed. Hosted checks and integration remain pending. Knowledge dates are caller assertions; legal pay periods, backpay, cash timing and real-world source acceptance remain open. Source lane: `[local worktree]`.

## ACT health-professional source — 6 November 2026

The [source review](../../reviews/act-health-professionals-source-20261106.md)
now documents that sequentially indexing the 2022 pay-point gap reproduces all
five published level-3 allowance figures on whole-dollar rounding. This is an
arithmetic hypothesis with retained official sources, not a decision about
author intent, classification transition or worker eligibility.

The [ACT source review](../../reviews/act-health-professionals-source-20261106.md) records a hash-verified official agreement edition, scoped candidate coverage, position-specific weekly hours and a retrospective 2026 correction. A private 32-record successor preserves the previous 17 candidates and adds dated professional-lead table amounts and calculation lineage. The percentages use a separately calculated allowance, not salary; displayed amounts differ from direct percentage arithmetic by up to $0.60 per annum. A separate comparison found that obvious Annex A pay-point differences do not reproduce the Annex C level-3 figure; commencement, payroll and classification-transition basis remain unresolved. Employer/position eligibility, rights and later variations remain unverified; no condition was accepted.

## Northern Territory public-sector discovery — 6 November 2026

The [NT discovery review](../../reviews/nt-public-source-discovery-20261106.md) identifies five official instrument leads and selected approval/operation/nominal-expiry evidence. The selected direct agreement downloads returned HTTP 403, and the [held-source batch](../../reviews/nt-tas-held-source-batch-20261107.md) records subsequent internal-browser retrieval with verified hashes. Coverage, variations and individual applicability remain open.

## Queensland applicability cross-check — 6 November 2026

The [historical instrument comparison](../../reviews/qld-workbook-applicability-20261106.md) distinguishes indicative occupational groupings from agreement coverage and the different award relationship for clinical assistants. It identifies the employer, appointment, stream and date evidence needed to resolve the conflicting workbook classification. A separately retrieved 1 September 2022 HPDO award expressly lists medical laboratory scientists and technicians and specifies a 38-hour average ordinary week for covered employees; the workbook uses 36.25 for those two roles. Coverage and denominator intent remain unverified. The later HP agreement also lists these disciplines; the general award's 36.25-hour pathology provision has specific employment and continuity conditions. Four workbook rows use 36.25 hours; a 38-hour comparison changes their hourly denominator by about 4.83%, holding annual cost fixed. No individual entitlement is inferred.

## Candidate profile availability — 6 November 2026

[PR #58](https://github.com/edithatogo/microcosting_healthworkforce/pull/58), commit `0691e0c`, packages and loads the hash-bound 262-section provisional profile. Its integration test assigns all 27,929 populated cells and retains the empty sheet without accepting historical values. Full local CI passed 168 tests on Python 3.15.2 before rebasing, and the profile loaded from an extracted wheel; wheel and source distribution both contain the metadata. Outgoing Gitleaks and reviewed Presidio passed. PR #58 passed exact-head checks and merged as `3740785`; receiving-main CI and Security passed. Its clean worktree and local branch were retired; the remote branch was already absent. Candidate units and source applicability still require semantic qualification.

## Candidate semantic type audit — 6 November 2026

The [ALL component basis review](../../reviews/workbook-all-component-basis-20261106.md)
checks 40 primary-workbook formulas that average jurisdiction inputs and multiply
them by the first jurisdiction's salary. All 31 nonzero comparisons differed
from the alternative unweighted mean of jurisdiction-specific components; nine
were zero in both. Preserve the original basis and flag the choice for semantic
review rather than assuming either aggregation represents intended practice.
The source-only branch `codex/workforce-all-component-basis`, commit `0715862`,
now encodes that salary basis and the separate fixed-allowance and salary means
in the candidate profile. A focused test checks all 60 ALL formulas and their
roles. Four profile tests, Ruff and basedpyright passed on Python 3.15.2.
Outgoing Gitleaks and reviewed Presidio also passed; [PR #67](https://github.com/edithatogo/microcosting_healthworkforce/pull/67)
is open with hosted checks and integration pending.

The isolated `codex/workforce-component-lineage` branch at `d754551` maps ten
primary-workbook amount and share blocks to named historical components and
identifies lower and upper salary bounds as alternatives. A focused test
verifies all 600 exact source formulas across 25 jurisdiction-role rows and
their candidate units and meanings. Three profile tests, focused Ruff and
basedpyright passed locally on Python 3.15.2. The formulas describe workbook
proxies and midpoint-cost denominators; they do not accept actual entitlements
or resolve the other semantic sections. The source-only lane still needs
integration, privacy review and exact-head Actions.

The source-only packet was cherry-picked onto current main in isolated branch
`codex/workforce-component-integration` at `c339950`; focused profile tests,
basedpyright and outgoing Gitleaks passed. Presidio's 223 PERSON flags were
reviewed as workbook metadata, coordinates, model terms or retained copyright
attribution; positive controls passed. [PR #63](https://github.com/edithatogo/microcosting_healthworkforce/pull/63)
passed its updated head and merged as `9e9ae85`; receiving-main CI and Security
passed and both clean source/integration worktrees and branches were retired.
The same patch was also committed
as `1cbd6f4` in the Conductor checkout; avoid reintegrating it there.

The [candidate unit audit](../../reviews/workbook-candidate-unit-audit-20261106.md) identified and corrected 120 formatted component values and 16 repeated comparison headers that had numeric units attached to literal text. The retained 262-section successor covers all 27,929 populated cells with no literal-text/unit findings. A separate trace checked all 120 publication-comparison formulas and identified both BI and BS display labels as references to the bioinformatics numerator block; original labels are retained. These are narrow checks, not complete semantic or entitlement acceptance.

## Archived sensitivity mapping — 6 November 2026

[PR #55](https://github.com/edithatogo/microcosting_healthworkforce/pull/55), source commit `206a654`, adds reviewed-hash candidate mappings for 7,139 populated cells in four long-form archived sheets. Annual and hourly values, identities and source cells are preserved; PSA-labelled historical bounds are not probabilistic draws. All 330 rows of the paired hourly archives match by source cell values. Full local CI passed 159 tests, Ruff, strict basedpyright and Bandit on Python 3.15.2; outgoing Gitleaks and reviewed Presidio passed. PR #55 passed exact-head checks and merged as `35bf409`; receiving-main CI and Security passed. Its clean worktree and local branch were retired; the remote branch was already absent.

## Medicare weighting mapping — 6 November 2026

Isolated worktree `[local worktree]`, branch `codex/workforce-weight-mapping`, commit `fb95baa` (rebased from `cdf3e7c`), maps all 263 populated cells in the Medicare enrolments and weighting sheets with original lineage. Card counts, persons, persons per card, the five-state denominator and fractions are distinct; a historical system-change quantity remains explicitly unresolved. The mappings require the reviewed workbook hash and do not accept enrolments as workforce weights. Four focused tests and full local CI (157 tests, Ruff, strict basedpyright and Bandit on Python 3.15.2) passed before rebasing. Gitleaks and reviewed Presidio screening passed for the outgoing commit. [PR #54](https://github.com/edithatogo/microcosting_healthworkforce/pull/54) passed Actions and merged as `4e7e162`; its Codecov patch check subsequently passed, as did receiving-main CI and Security. The clean worktree and local branch were retired; the remote branch was already absent.

## Component worksheet mapping — 6 November 2026

Isolated branch `codex/workforce-component-mapping`, commit `1701ba3` (rebased from `e8a487f`), maps
the 870 populated cells in `Components $ and %` as jurisdiction dollar values,
shares, and separate formatted ALL rows. The mapping requires the reviewed
workbook SHA-256 and preserves cell lineage and candidate status. Four focused
workbook tests and the full local CI (157 tests, Ruff, strict basedpyright and
Bandit) passed on repo-local Python 3.15.2 before the source-only rebase.
Outgoing commit Gitleaks and Presidio checks passed after review. [PR #53](https://github.com/edithatogo/microcosting_healthworkforce/pull/53) passed all hosted checks and merged as `3ea04f0`; receiving-main CI and Security passed. The clean worktree and local branch were retired; the remote branch was already absent; this does not complete semantic mapping or
accept historical values as entitlements. The isolated worktree is
`[local worktree]`.

## Comparative costing templates — 6 November 2026

Restricted NSW and Queensland costing workbooks provide candidates for a
component and interaction comparison: pay-point progression, roster and
overtime, leave backfill, allowances and on-costs. The Queensland copies also
distinguish FTE and headcount. Their formulas and rates have not been qualified
for this library; compare source-specific assumptions and effective dates with
the versioned model before implementing or asserting parity. Exact source
identities and hashes are retained outside tracked files.

## Hosted CI download timeout — 6 November 2026

Static-costing PR #52 had two terminal CI attempts cancelled at the 20-minute job limit while downloading LibreOffice from the Ubuntu mirror; neither reached the test step. [PR #57](https://github.com/edithatogo/microcosting_healthworkforce/pull/57), commit `e7a4de8`, raises the job timeout to 60 minutes without removing the loader, tests or existing gates. Actionlint and outgoing Gitleaks/Presidio review passed. PR #57 passed exact-head checks and merged as `df49675`; receiving-main CI and Security passed. Its clean worktree and local branch were retired; the remote branch was already absent. Other jobs with the original timeout are updated after their terminal status.

## Capped daily overtime adjustment — 6 November 2026

[PR #56](https://github.com/edithatogo/microcosting_healthworkforce/pull/56), source commits `5f9101b` and `bdb8f48`, introduce explicit daily tier and hourly cap arithmetic that subtracts salary already included in the base ledger and permits a signed adjustment. Synthetic checks reproduce the $260 worked example, negative adjustment, tier history and segmentation, and reject uncovered or unsupported inputs. Six focused tests also check unchanged allowance and salary-fraction components and reject unreviewed or out-of-date rules. Local CI passed 161 tests at `5f9101b`, Ruff, strict basedpyright and Bandit on Python 3.15.2; outgoing Gitleaks and reviewed Presidio passed. PR #56 passed its exact-head hosted checks and merged as `4dca1d1`; receiving-main CI and Security passed. Its clean worktree and local branch were retired; the remote branch was already absent. Eligibility, historical award applicability, holiday/recall interactions, rounding and time-off choices remain unresolved; this method does not implement the full SA award.

## SA scientist overtime rule gap — 6 November 2026

The [source-backed overtime review](../../reviews/sa-scientist-overtime-capability-20261106.md)
identifies daily tiers, an MS2 salary cap, calendar and recall interactions,
rounding and time-off choices not represented by the current cumulative method.
A hand-calculated example demonstrates the signed adjustment needed when base
pay has already been counted. These are outstanding capabilities, not an
accepted real-worker rule.

## South Australian historical salary reconciliation — 6 November 2026

The [SA source comparison](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md)
visually checks four scanned salaried-agreement schedules and separately the
medical-scientist award minimum. Workbook endpoints are close but not identical;
two upper labels differ from the selected close classifications. Applicability,
source intent and individual applicability remain unresolved. The dated 2022 medical-officer schedules were visually compared; their salary-sacrifice schemes differ and neither matches the workbook endpoints exactly. A 2022-named AGD URL delivered a 2025-labelled document and is not used as 2022 evidence.

The [SA casual consultant replay](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#casual-consultant-costing-and-the-workbook-salary-comparison)
uses the same minimum-engagement calculator for both Step 2 salary
schedules. The two reviewed fictional cases price two hours of ordinary
work with three payable hours and a 25% loading. The signed schedules,
historical workbook comparisons and scenario assumptions support separate
inputs to costing.

## Queensland EB11 salary reconciliation — 6 November 2026

The [EB11 source trace](../../reviews/qld-eb11-workbook-reconciliation-20261106.md)
links Queensland laboratory and administrative endpoints to the certified
agreement's 1 September 2022 schedules. Identical laboratory amounts occur in
multiple streams; worker scope and the 2023 certification/2022 wage-date
distinction remain explicit. Practitioner-row amounts match General Employees professional Level 2–6 reference salaries, while the HP2–HP3 label belongs to a different health-practitioner scale; worker applicability remains unresolved. The Queensland medical-officer upper workbook endpoint matches L29 in a 2023 reprint, while its grade label ends at L27; dates and individual applicability remain separate.

The [installed Queensland replay](../../reviews/qld-eb11-workbook-reconciliation-20261106.md#installed-2022-column-replay)
prices the published fortnight and annual units separately. The same nominal
hours input gives exact agreement between static and dated pricing and
retains the 36.25-hour and 38-hour assumptions as separate scenarios.

## Static condition snapshot — 6 November 2026

Source commit `36f0c7e` adds a nominal-hours static snapshot for the versioned
annual-salary conditions method. It returns scoped component totals, exact
rational total and the accepted condition/source citations used. Synthetic
checks demonstrate parity with a constant-date activity, an exact nonterminating
rate, zero and invalid quantities, and uncovered dates. Local Python 3.15.2
validation passed 158 tests, Ruff, strict basedpyright and Bandit. Integration
preflight and full outgoing Gitleaks/Presidio review passed. [PR #52](https://github.com/edithatogo/microcosting_healthworkforce/pull/52)
had two CI attempts cancelled during Ubuntu package downloads. After updating onto the longer timeout, PR #52 passed exact-head checks and merged as `49c6a26`; receiving-main CI and Security passed. The clean source worktree and local branch were retired; the remote branch was already absent. No overtime, leave, cover or real-world eligibility
is inferred; the broader static/dynamic and source tracks remain open.

## NSW historical salary reconciliation — 6 November 2026

The [NSW 2022 review](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md)
records recovery of the previously unavailable official gazette and matches
both endpoints for the laboratory and scientist workbook rows to specific
salary tables. Individual classifications, employer and pay-period applicability
remain unresolved; the historical matches are not accepted entitlements. A further bioinformatics candidate matches a restricted transferred-staff table across different 2021/2022 rate columns; its source and applicability remain unresolved. Administration endpoints also match different pay-period columns in a 2022 award; the staff-specialist upper amount matches Senior rather than the labelled level 5. These are candidate matches, not individual applicability. A 2022 Hospital Scientists clause supports a 38-hour average for its ordinary-hours measures; the workbook bioinformatics row records 40, with basis and coverage unresolved. Technical and administrative candidates also have 40-hour inputs versus a conditional 38-hour roster average under their incorporated 2022 conditions award; individual roster basis remains unresolved. Nine original hourly formulas directly divide by the 40-hour inputs; a 38-hour denominator would increase those outputs by 5.26% with annual cost held constant, a sensitivity only.

The [installed NSW replay](../../reviews/nsw-2022-workbook-source-reconciliation-20261106.md#installed-administration-and-specialist-replay)
reuses first-full-pay-period selection and exact snapshot and dated pricing.
It verifies two administration transitions and three specialist rates under
stated research assumptions. The recorded source scopes await appointment
and payroll evidence for real use.

## Component summary mapping — 6 November 2026

The [component summary trace](../../reviews/workbook-component-summary-lineage-20261106.md)
maps both table orientations, checks 55 numeric fields against their five
jurisdiction inputs and the `ALL` formulas, and preserves salary ranges as
display text. A versioned private profile assigns all 27,929 populated cells
across 260 candidate sections; this does not complete other semantic mappings
or qualify historical values as entitlements.

## Explicit activity allocations — 6 November 2026

Isolated source commits `fca3f5a` and `c0e1c37` add optional opaque allocation
identities to flat-hourly activities and cost rows. The dynamic method rejects
overlapping activities for an explicitly identified worker, including across
rate categories, while preserving parallel aggregate category costing when no
identity is supplied. Complete detection requires the caller to identify all
activities for that worker; no identities or availability are inferred.

Source commit `8e1353b` additionally rejects distinct or partially identified
workers in one overtime period, including tiered overtime through its shared
primitive. The full local suite passed 155 tests on Python 3.15.2 at that
commit, alongside Ruff, strict basedpyright and Bandit. Integration preflight,
Gitleaks and reviewed Presidio passed. [PR #51](https://github.com/edithatogo/microcosting_healthworkforce/pull/51)
passed all exact-head checks and merged as `5ccb214`. Receiving-main CI and
Security passed; the private scan receipt was retained and the merged worktree
and local branch retired. The remote branch was already absent. This does not implement rostering capacity,
industrial eligibility, source resolution or all costing interactions.

## Interaction ledger continuation — 6 November 2026

Source commit `fea7457` in the isolated `codex/workforce-interaction-ledger`
lane retains the complete minimum-engagement and overtime results inside the
combined result, including activity, condition and segment provenance. The full
local suite passed 152 tests on Python 3.15.2 using the qualified existing
dependencies; affected Ruff checks, strict basedpyright and Bandit passed. Source-packet preflight, Gitleaks and reviewed Presidio passed;
[PR #50](https://github.com/edithatogo/microcosting_healthworkforce/pull/50)
passed exact-head checks and merged as `a2b396e`; receiving-main CI and
Security passed. The private scan receipt was retained and the merged source
worktree and local branch were retired; the remote branch was already absent.
It does not qualify the source applicability or other interaction methods.

## Workbook weighting trace — 6 November 2026

The [coordinate-level weight trace](../../reviews/workbook-weight-lineage-20261106.md)
verifies the eight copied enrolment counts, five selected weights and ten
weighted midpoint formulas against the unchanged original workbook. This
qualifies their historical lineage, not the weighting assumption or other
semantic mappings.

## Source integration — 6 November 2026

The bounded implementation through `073c3d3` was integrated by
[PR #46](https://github.com/edithatogo/microcosting_healthworkforce/pull/46),
merged as `5e82c56`. Exact-head checks and receiving-main CI and Security passed;
local `make ci` passed 142 tests on Python 3.15.2. The integrator reconciled
completed ownership and raw-intake subtasks with their receipts. This merge does
not complete semantic qualification, an accepted condition release, general
rule interactions, or the remaining source and applicability work.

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
extraction, historical NSW acquisition timeout and source commits `30da372`
and `f9fdb44` for bounded cumulative overtime and explicit paid-capacity
scenarios. Full `make ci` passed with 127 tests on Python 3.15.2. One isolated
workbook cell is explicitly unresolved and broader
semantic, applicability and costing-rule qualification remains open. Neither
track is complete and no accepted national condition bundle is implied.

## Continuation receipt — 6 November 2026

Source commits `87d08a7` and `b63014f` add a separate v2 CLI, explicit table
segmentation, candidate condition
releases, limited annual-salary rules, dated activity costing and scoped source
gap screening. The full repository `make ci` passed on Python 3.15.2 with 120
tests; a later CLI gate passed with 121 tests and a synthetic installed-wheel
CLI run outside the source checkout. The private [implementation review](../../reviews/workforce-v2-implementation-20261106.md)
records extraction reconciliation, the initial NSW instrument batch, remaining
semantic/source gaps and boundaries. Both tracks remain in progress; raw or
keyword discovery coverage is not reviewed economic or industrial coverage.

## Implementation receipt — 6 November 2026

Source commit `3622856` in the isolated `codex/workforce-costing-v2` worktree
adds raw workbook cataloguing, source evidence contracts and explicit static and
activity-based `flat_hourly_v1` costs. On the original workbook, intake independently
matched 20 sheets, 27,929 nonempty cells, 94 physical regions and 9,299 formulas
with absent caches; the input SHA-256 was unchanged. This is raw inventory, not
semantic table incorporation or recalculated formula results. The new method
rejects unsupported rules and uncovered dates; it does not interpret awards,
calculate overtime or leave, or establish a real-world condition release.

`make ci` passed on Python 3.15.2: formatting, lint, strict type checking, 111
tests and Bandit. Synthetic tests cover source qualification, source byte hash,
exclusive evidence horizon, static/dynamic agreement, rate-boundary splitting
and missing coverage. The existing calculator and PSA assumptions are unchanged.
The CLI, semantic mappings, accepted condition release and planned rule families
remain to be implemented and qualified.

## Starting evidence, ownership and release boundaries

Read the [approved specification](./spec.md), [source-coverage plan](../workforce-source-coverage_20261106/plan.md)
and canonical [workflow](../../workflow.md). Qualified main is 11df8b3, with 100
tests on Python 3.15.2. Original workbook hashes, the 20-sheet/94-region register,
9,299 absent formula caches, one sheet-local name, and source/assumption gaps are
already documented. Reuse unchanged parity/package/CLI receipts with exact blob
checks; do not repeat the former migration review or GHA native replays.

The integrator owns dependency/runtime promotion, main and Conductor. Implement
source in a separately owned clean worktree. Proposed modules/interfaces below
are responsibilities to resolve against the actual checkout, not files already
implemented. Preserve original CLI behaviour, workbook/configuration editions,
GHA reporting/scenario ownership and genomics independence.

Keep three versions distinct: schema version, immutable condition-data release,
and costing-method version. Raw or workbook-reported candidate data is not an
accepted primary-source entitlement release. Private source documents, extracted
real-world values and receipts must not enter public source distributions.

## Phase 0: Freeze contracts and establish scoped implementation

- [x] Task: Pin the implementation packet and inherited evidence.
  - [x] Inspect actual worktrees, branch/dirty/staged paths, ownership and active
    operations; create/select the isolated source lane and record scope.
  - [x] Verify actual repo-local Python 3.15.2 and locked package identity; preserve
    existing environments until their operations reach a terminal checkpoint.
  - [x] Hash original workbook/configurations and legacy numerical-core blobs;
    inventory current API/CLI/output contracts and baseline evidence to reuse.
- [x] Task: Define schemas and acceptance boundaries.
  - [x] Write the raw-cell, semantic-table, source-citation, condition, release,
    quantity/event and cost-ledger contracts with explicit units and identity keys.
  - [x] Define accepted versus candidate/unresolved release states, cost perspective,
    paid/productive capacity, unknown/zero/not-applicable semantics and failure modes.
  - [x] Assign module/test responsibilities without duplicating the source register
    or the modernization track's performance/reader experiments.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Inspect inherited receipts and contract examples and record exact scope,
    source dependencies and unresolved scientific choices without changing priors.

The workbook catalogue owns raw coordinates, values and cache state. The candidate
profile adds table roles and units. The source register owns documentary evidence
and applicability. Condition releases require explicitly accepted, source-linked
records. Cost ledgers preserve the declared resource quantity, price method and
effective interval. Capacity contracts track paid, productive and replacement
hours separately. Scientific assumptions remain in the modernization plan.
[Costing contracts](../../../docs/costing_v2_foundation.md) · [Release history](../../../docs/condition_release_history.md)

## Phase 1: Lossless workbook/configuration intake

- [x] Task: Write failing intake and integrity tests first.
  - [x] Cover all 20 sheet identities, 94 regions, 27,929 nonempty-cell inventory,
    empty/label-only regions, merged headers, formulas, missing caches, hyperlinks
    and the sheet-local IDX name. Treat these as pinned-workbook expectations,
    not universal dimensions for future editions.
  - [x] Cover changed-sheet/header/shape rejection or explicit new-edition intake,
    source-byte preservation, duplicate cells and exact source-coordinate lineage.
  - [x] Use small synthetic fixtures publicly; keep original-workbook assertions
    and derived values in the existing private qualification lane.
- [x] Task: Implement bounded raw intake and manifest export.
  - [x] Use current openpyxl/Polars contracts; preserve raw literals/formulas and
    cached-value state without saving the original or filling unknowns with zero.
  - [x] Record workbook/configuration/source hashes, headers/names/links and cell
    provenance in portable private artifacts; no parallel generic document system.
  - [x] Use the retained copy/recalculation route only if evaluated results are
    needed, with one native owner and a frozen readback consumed by verifiers.
- [x] Task: Reconcile every physical region and raw configuration record.
  - [x] Map all cells once to source inventory; report uncovered, duplicated or
    newly introduced regions as explicit discrepancies.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Review original-byte/hash preservation and selected raw/formula/empty cases;
    run exact affected tests and full gates at the code milestone.

[Verified intake checkpoint](#raw-workbook-intake-and-supplement-reconciliation--29-november-2026)

## Phase 2: Semantic tables and complete parameter/assumption extraction

### Identity-keyed component records — 1 December 2026

The historical component worksheet now exposes 60 archived records keyed by
table, jurisdiction and personnel label. Their 840 data cells retain their
original values, types, units, roles and coordinates. The 25 annual-amount and
25 share rows stay separate from the five formatted ALL rows for each measure;
display ranges are not parsed as numeric observations. Incomplete rows,
duplicate or padded identities, Excel errors and wrong source types fail this
adapter; the raw catalogue remains available for examination. The record map
is read-only and its columns follow the reviewed definitions. This is one
qualified worksheet mapping, not complete workbook semantics or source-backed
pricing. Five focused tests passed on Python 3.15.2. An installed wheel outside
the checkout read the pinned workbook and returned the same 25, five, 25 and
five rows without converting their source values.

### Preprint component comparison — 4 December 2026

The retained version 3 preprint supplement's Table 2 matches all 300 numeric
component cells from the 25 state-personnel workbook rows at whole-dollar
precision, using decimal half-up on workbook values. Its five `ALL` rows match
all 60 workbook display cells as text. The 75 salary-bound cells are part of
the 300, not an additional set. A separate OpenXML and read-only workbook-cell
readback checked every source value in the private fingerprint-bound report.
The held final journal supplement's Table S2 also matches all 300 numeric cells
at whole-dollar precision and all 60 ALL display cells after whitespace and
dash normalization. A separate MuPDF extraction agreed with all 360 PDF cells.
The [comparisons and source identities](../../../docs/workbook_candidate_profile.md#compare-preprint-component-amounts)
do not establish independent source rates or applicable conditions.

### Archived component-share reconciliation — 2 December 2026

The component-share audit joins the 25 archived amount and share rows to an
explicit Year 0 base-case output by jurisdiction and personnel. Dividing each
archived amount by the supplied midpoint cost reproduced 300 archived shares:
79 exactly and 221 within relative and absolute `1e-9`. The private report
retains original cell addresses, rational differences and fingerprints of both
inputs. It rejects invalid or missing cells, Excel errors, duplicate or
unmatched identities and nonpositive denominators. The ALL display rows remain
text; salary bounds are alternatives. This relationship does not establish the
original generation procedure, source applicability or scientific acceptance.
Nine focused mapping and comparator tests passed on Python 3.15.2; the final
four comparator tests were rerun after tightening the empty-row check. The
four comparator tests also passed from an extracted source archive without the
workbook. An installed wheel outside the checkout reproduced the complete
private report byte for byte.

### Archived component-amount reconciliation — 2 December 2026

An opt-in amount comparison reuses the same reviewed component rows and
base-case identities. Three explicit patterns reproduce all 300 archived
amount cells: 266 exactly and 34 within the existing tolerance. The shared
rate pattern, direct-field pattern and annual-leave scaling preserve the
original cell and model-input identities in a private fingerprint-bound
report. The archived salary-times-loading proxy differs from the larger
loading contribution in the full annual model for 13 of 25 rows. Do not sum
the proxies into a full cost or interpret them as accepted conditions. Seven
focused amount and existing-share tests passed on Python 3.15.2, including a
zero midpoint in amount mode and rejected missing inputs. Seven focused tests
also passed from the extracted source archive without the workbook. An
installed wheel outside the checkout reproduced the amount report and the
unchanged share report byte for byte.

### Annual formula and archive bridge — 2 December 2026

The [annual bridge](../../../docs/workbook_candidate_profile.md#reconcile-the-annual-calculation-with-archived-proxies)
joins the reviewed archived component values to the supplied Year 0 midpoint.
It exposes two terms in the historical raw formula that are not present in the
sum of the ten midpoint proxies: another salary-sized term and a salary, leave
weeks and loading interaction. The full raw amount is divided by productive
time. All 25 retained state-role rows reconcile: two exactly and 23 within the
existing `1e-9` tolerance; the interaction is nonzero in 13 rows. The report
retains each component address and fingerprints of the workbook, output and
exact reviewed formula edition. It rejects changed formula bytes and unresolved
or zero productive time rather than applying a fallback.

This bridges historical arithmetic to source cells. It does not establish that
the extra term is intended, that the workbook's values are applicable or that
the successor should count salary or leave cover twice. The existing legacy
formula is unchanged; source-backed costing and scientific review remain open.
The original 25 midpoint formula cells also use the same relative formula
pattern. Eleven affected bridge and existing component tests passed on Python
3.15.2 after the shared comparison helpers were exposed. An offline-built
wheel, installed outside the checkout, reproduced the private
bridge report byte for byte. Its module matched the source, both the wheel and
source archive included the licence, and neither carried workbooks or PDFs.

### Shared identity-row index — 1 December 2026

The component adapter and other candidate sections now share one index for
explicit, complete literal identity labels. It retains populated source cells,
including formula text, absent caches and Excel errors in value fields; an
unpopulated cell is not filled with zero. Keys preserve source spelling and
whitespace, reject blank labels and whitespace- or case-equivalent duplicates,
and follow the declared column order. The index is read-only. For the pinned
workbook, 110 sections and 2,237 rows can be indexed. Ten identity-bearing
sections fail closed for further review,
including formula-derived or missing labels; 147 have no declared identity
columns. This does not establish complete workbook semantics or accepted prices.
Ten focused tests passed on Python 3.15.2. An installed wheel reproduced the
same section counts outside the checkout. The complete 60-row component-record
output matched the prior installed wheel's output fingerprint.

### Direct-reference identity lineage — 1 December 2026

An opt-in, catalogue-bound index traces 990 identity formulas in two
publication sections directly to nonblank literal cells on the same sheet.
The 330 resulting rows retain both the original formula cells and the literal
source cells; missing formula caches remain missing. Expressions, formula
chains, missing/error targets, conflicting caches and mismatched workbook
fingerprints fail closed. This is source-reference lineage, not an Excel
recalculation or scientific acceptance. With the literal index, 112 sections
and 2,567 rows are indexable; eight identity-bearing sections remain open and
147 sections declare no identity columns. Fourteen focused tests passed on
Python 3.15.2, including both complete original sections and the existing
literal and component contracts.

### Separated workbook layouts — 1 December 2026

The candidate profile separates the five reordered Medicare enrolment rows
from their fraction-sum formula, and separates flattened base-salary display
rows from the adjacent wide display. The wide view retains its original
headers and five jurisdiction display columns plus ALL. All 30 flat and wide
display strings match by personnel, jurisdiction or ALL, and sensitivity
label; the weight cells match the existing targeted mapping. The revised
profile still assigns all 27,929 populated cells exactly once across 268
sections and 94 physical regions. The literal and direct-reference indexes now
cover 115 sections and 2,607 rows; six identity-bearing sections remain
unresolved. The historical displays are not accepted prices or statistical
intervals. Fourteen affected tests passed on Python 3.15.2, and an installed
wheel reproduced the inventory and the 30 display comparisons.

### Publication block context — 1 December 2026

The jurisdiction display is separated into its original headers and five
personnel blocks. Each block retains its one original personnel label as
context and indexes its eleven sensitivity rows by their literal labels.
Five ratio blocks similarly retain one denominator label as context and index
six jurisdiction or ALL rows. No missing label is filled. All 330 wide
displays match the separate archive or base-salary display by block label,
variable and jurisdiction or ALL. The profile reconciles all 27,929 populated
cells in 273 sections and 94 physical regions. Literal and direct-reference
indexes cover 125 sections and 2,692 rows; 148 sections declare no identity
columns. These figures do not establish complete semantic or source-backed
acceptance. Thirteen affected workbook tests passed on Python 3.15.2.
An installed wheel reproduced the inventory, all 330 display comparisons and
the source lineage of all 120 ratio formulas.

### Same-row output links — 1 December 2026

The [catalogue-checked row link](../../../docs/workbook_candidate_profile.md#link-a-selected-output-section-to-row-identities)
associates explicitly selected sections on the same worksheet without copying
source cells. For the pinned workbook, 137 selected Year 0–4, DSA and archived
output sections link to 955 identity rows and retain 6,555 populated output
cells. All 4,425 formulas in those linked cells still have absent caches; no
calculation or replacement value is inferred. Eleven of the 148 sections
without declared identity columns are outside the selected set. The caller
must review each relationship and its meaning; structural alignment is not
source-backed pricing or scientific acceptance.

### Historical Year 0–4 projection comparison — 1 December 2026

The [address-level projection audit](../../../docs/workbook_candidate_profile.md#compare-the-historical-projection-cache)
binds the delivered workbook and the first retained cached edition. All 3,029
raw cells and selected-sheet defined names match; the delivered edition has
no caches for the 750 selected output formulas. Reusing the declared midpoint
formula with the lower and upper salary inputs and the existing projection,
307 outputs equal the older cached values exactly and 443 agree within
relative and absolute tolerance `1e-9`. The largest absolute difference is
approximately `2.33e-10`. The historical salary midpoint remains a cached
formula input. This is a comparison with an earlier saved edition, not a
recalculation of the delivered workbook, an ALL or weighted-row check, or
acceptance of source applicability and scientific assumptions.

### Five-year ALL projection crosswalk — 2 December 2026

The installed projection audit now has a separate `--all` mode for the
unweighted ALL rows on `Labour - Prices (WM)`. It verifies the two workbook
fingerprints and all 3,129 source cells/names in that worksheet, checks each
original state identity and `MIN`, `AVERAGE` or `MAX` formula, and retains the
150 aggregate addresses and 750 state-source addresses. The delivered edition
has no caches for the selected 150 formulas. Against the earlier saved edition,
72 aggregate results match exactly and 78 within relative and absolute `1e-9`;
the 750 source comparisons have 307 exact and 443 within-tolerance matches.
Excel errors, missing caches and differences remain distinct failure statuses.
An independent private LibreOffice recalculation also matched the same 150
aggregates within that tolerance. This is historical numerical evidence, not
acceptance of the workbook's scientific assumptions or real-world salaries;
the ALL means are distinct from the Medicare-weighted Year 0 rows.

Eight focused projection tests passed on Python 3.15.2. The final installed
wheel reproduced the complete ALL receipt byte for byte outside the checkout;
the receipt records Python 3.15.2, Polars 2.1.0 and both model fingerprints.
Seventeen source-review and synthetic comparison tests also passed from the
extracted source archive without the workbook. The qualified wheel SHA-256 is
`1ff60f3d216a03c59592d5815356583cffd918934abcba27cdb6ef6429069ffb` and the
source archive SHA-256 is
`e7d55882b2e86ce7d3cfd604623d4d880292f8e3cf15287fee951bb37338f54f`.

### Historical Medicare weighting literals — 1 December 2026

The [workbook comparison](../../../docs/workbook_candidate_profile.md#compare-historical-enrolment-literals)
matches eight jurisdiction counts and the Australia total to the corresponding
historical Medicare eligible-person cells. The separately reordered selection
contains the same five states; the two sums of their literal counts are both
25,542,702. The result retains source coordinates, numeric mismatches and
unevaluated formula cells; missing labels, duplicate identities, Excel errors
and non-integer counts fail. The five original selection references are checked
against their corresponding literal rows. Five focused workbook tests passed
on Python 3.15.2; an offline-built wheel reproduced the comparison outside
the checkout. Matching values do not prove how they were copied or establish a
scientifically appropriate workforce weight. The PSA's estimand, weights and
original annual inputs remain open in modernization.

### Medicare measure identities — 1 December 2026

The historical Medicare table now exposes a read-only semantic view of all
153 measure-by-jurisdiction observations: 117 card counts, 27 person counts
and nine persons-per-card ratios. Each record retains the original measure and
jurisdiction labels and the value cell, its unit, Excel type, formula, cache
and archive status. The candidate profile also treats the five summary measure
labels as identities, bringing the literal and direct-reference row indexes to
128 sections and 2,697 rows; 145 sections have no declared identity columns.
Missing value cells and changed, missing or duplicate
identities fail; source error cells remain errors. This is a bound archival
crosswalk, not a new calculation, accepted rate, individual eligibility or
validation of the original weighting assumption. Fifteen focused observation,
profile, row-link, weighting and cell-disposition tests passed on Python 3.15.2;
focused lint, formatting and strict type checks also passed. An offline-built
wheel reproduced all 153 observations and five indexed summary rows outside
the checkout.

### Workbook structural crosswalk — 1 December 2026

The [candidate row crosswalk](../../../docs/workbook_candidate_profile.md#reconcile-the-candidate-row-crosswalk)
now assembles the existing reviewed mappings into one fingerprint-bound view.
All 273 sections have an explicit structural disposition: 128 identity-indexed,
137 linked to selected same-row identities and eight context, header, formula
or unresolved sections. The indexes contain 2,697 rows, and the output links
retain 955 row associations and 6,555 populated cells. The 4,425 linked output
formulas still have no saved caches; the two unresolved historical values stay
unresolved. This is structural accounting, not completed semantic, source or
scientific qualification. Five focused row-link tests, lint, formatting and
strict type checks passed on Python 3.15.2. An offline-built wheel reproduced
the section, row, cell and absent-cache counts outside the checkout.

### Assumption-to-field reconciliation — 1 December 2026

The five original assumption labels and rationales now have indexed row
identities and a fingerprint-bound reconciliation with the existing reviewed
input fields. The links retain the original cells, field units, proposed
successors and separate `scenario_only` or `source_required` dispositions;
they do not establish empirical values, an entitlement or an accepted price.
This brings the structural crosswalk to 129 indexed sections and 2,702 rows,
137 linked output sections and seven other sections. Twelve focused bridge,
existing assumption/input lineage, profile and row-link tests passed on Python
3.15.2, along with focused lint, formatting and strict type checks. An
offline-built wheel reproduced all five links and section counts outside the
checkout.

### Address-level DSA cost replay — 2 December 2026

The [installed replay](../../../docs/workbook_dsa_aggregate.md#replay-state-and-all-costs-against-the-earlier-workbook)
binds both workbook editions and checks all 4,460 DSA source cells and their
defined names. It maps the candidate profile's ten axes, three bounds and
two units to the 25 state and five ALL rows. It reuses the existing
arithmetic compiler for 51 distinct expressions. The original inputs and
formula coordinates remain traceable. The final state axis varies leave
loading and the final ALL axis varies salary.

All 1,800 computations exactly match the earlier saved workbook.
The delivered edition has an absent cache at each selected address.
The only blank operand is `AK34` under the reviewed `CW34` formula. It
remains blank in the extraction. The replay uses the original arithmetic
zero for that formula and leaves `AK39` outside the calculation. It uses
recomputed annual values for hourly results and preserves failed cache
comparisons. The prior 900 publication literals and 17 historical flags
retain their separate qualification.

Seventeen affected tests passed on Python 3.15.2, and all four new tests
also passed from the extracted source archive. The installed wheel
reproduced the full DSA receipt outside the checkout. The five-year
ALL projection receipt matched the preceding installed wheel byte for
byte after the cache comparison helpers were shared.

- [x] Task: Verify the semantic mapping and unit tests.
  - [x] Cover primary/source metadata, Year 0–4 outputs, ALL and WM variants,
    component dollars/shares, Medicare data/method notes and assumptions.
  - [x] Cover DSA inputs and wide/long/publication outputs, PSA-labelled archived
    bounds, fixed-header inputs, summaries, empty percentage sheet and scalar archive.
  - [x] Verify the 1,800 historical DSA state and ALL output formulas by address,
    including the original blank input and the distinct final axes.
  - [x] Cover 1.5 versus 0.015 indexation, currency under reused percentage labels,
    display versus numeric columns, state/order variants and duplicate identities.
- [x] Task: Implement typed semantic tables with explicit archive status.
  - [x] Split adjacent/stacked semantic subtables beyond the physical-row regions;
    attach schemas, identity keys, units, roles and source-cell/formula lineage.
  - [x] Keep nominal/weighted/component variants separate. WM midpoints are weighted;
    MIN/MAX bounds and 95% CI display labels are not new statistical intervals.
  - [x] Preserve original DSA baseline/axes and all 17 false archived diagnostics;
    do not relabel them as passing checks or force both signs onto one midpoint.
  - [x] Trace the original JSON parameters, formulas and distributions and the
    workbook conditions and assumptions to candidate successor uses. Keep
    each retained variant in its original units. Condition and assumption
    admission to a source-backed release remains in Phase 3.
- [x] Task: Document and qualify complete semantic incorporation.
  - [x] Reconcile semantic coverage to all 20 sheets/94 regions and record the
    original Year 0–4 versus current default Year 0–5 horizon distinction.
  - [x] Export lossless candidate records privately, retaining archive and
    unresolved dispositions.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Manually trace representative tables/units/aggregates back to exact cells;
    retain unresolved semantics and independent source acceptance boundaries.

### Workbook semantic verification — 2 December 2026

The installed Python 3.15.2 package reconciled all 20 sheets, 94 physical
regions, 273 sections and 27,929 populated cells in the pinned workbook.
The 99 files in the main package matched the source and installed copies. The row
crosswalk assigned 129 indexed sections, 137 linked output sections and
seven explicit context, header, formula or unresolved sections. Indexing the
five Assumptions rows moved `WS19-R01` from the earlier context group into the
indexed group. This accounts for the change from 128 indexed and eight other
sections at the structural checkpoint. The verification retained
all 9,299 absent formula caches and the empty `Labour - BY (%)` sheet.
[Candidate profile and row crosswalk](../../../docs/workbook_candidate_profile.md#reconcile-the-candidate-row-crosswalk)

- The audit traced 30 representative cells across all 19 populated sheets.
  It checked source aliases, Year 0–4, the distinct ALL and WM outputs,
  component dollars and shares, the Medicare counts and notes, assumption
  rationales, sensitivity inputs and archived views. The raw percentage
  headings at `Components $ and %!C2` and `Labour - BY ($)!C1` retain their
  original wording. Their data columns carry the reviewed currency units.
  Summary and label-only blocks have explicit roles.
  [Aggregate inputs and display conventions](../../../docs/workbook_aggregate_inputs.md)
- The input crosswalk binds 525 primary cell links, five assumption rationales
  and 69 pointers into the three pinned configuration files. It verifies
  `Labour - Prices!U4` at 0.015 per year and the fixed-header `O2` at
  1.5 percent per year. The current count is 1,991 variant links.
  `Weightings!H7` accounts for the difference from the initial 1,992.
  It remains in the row crosswalk as `=SUM(H2:H6)`.
  [Input crosswalk](../../../docs/workbook_candidate_profile.md#trace-the-inputs-into-a-successor-review)
- The retained installed replays verify 1,800 DSA formula outputs and
  900 publication bounds. The 17 original failed archive diagnostics
  match their entries in the 19-flag report that also checks both Leave
  Loading scenarios. The recalculated workbook report separately passes all
  20 configured scenarios. The two unresolved values, `AK39` on the DSA
  sheet and `A2` on the PSA validation sheet, retain their original cells
  and unknown units. Phase 3 owns admission into source-backed releases.
  [DSA formula replay](../../../docs/workbook_dsa_aggregate.md#replay-state-and-all-costs-against-the-earlier-workbook) ·
  [Publication and archive comparisons](../../../docs/workbook_publication_dispositions.md#compare-the-sensitivity-baselines)

The receiving CI at `11740da` passed the profile, input-lineage, archive,
weighting and identity-key tests. The installed audit reused the same
runtime source and pinned data.

### Workbook input dispositions

The installed input crosswalk binds the workbook and all three configuration
files by SHA-256. It links the 21 primary fields across 25 state and profession
rows, the five assumption rationales, all 29 original configuration records,
12 model bindings, 21 DSA operations and seven PSA arguments. Source notes,
archived and weighted inputs, fixed-header units and the two unresolved cells
remain separately traceable. The receipt identifies the evidence a successor
review needs for each field and preserves blank cells and absent formula caches.
The initial CPython 3.15.2 wheel replay from outside the checkout resolved 69
configuration pointers and 1,992 variant cell links. It confirmed that primary
indexation stores 0.015 as a fraction per year and the fixed-header variant
stores 1.5 as a percentage per year. The regression rejects a changed mapping
between a parameter and its reviewed source column.
[Input crosswalk and replay](../../../docs/workbook_candidate_profile.md#trace-the-inputs-into-a-successor-review)

## Phase 3: Source-backed condition registry and immutable successor bundle

### Conditional CPI uplift comparison — 3 December 2026

The [conditional wage-increase calculator](../../../docs/condition_release_history.md#compare-conditional-wage-increases)
uses one exact formula for a declared increase, capped index uplift and later
compounding. It begins with a caller-supplied pre-increase amount and leaves
eligibility, award floors, rounding, payment and the source of each input for
separate review. It does not adjust the previously imported nursing grid.

For the held nursing agreement and [Queensland Health FAQ](https://www.careers.health.qld.gov.au/__data/assets/pdf_file/0021/450552/NMEB12-CUA-Frequently-asked-Questions-FAQs-and-Visual-Aids.pdf),
three employer-supplied worked salary rows matched the unrounded conditional
calculation. The [ABS March 2026 release](https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/mar-2026)
contains different monthly and quarterly Brisbane series: the held quarterly
table 17, series `A2325816R`, gives 4.2% year-on-year when the published
March 2025 and 2026 index numbers are compared and rounded to one decimal;
the monthly March figure is 4.7%. The user must select and substantiate the
applicable series. The FAQ, workbook and detailed checks stay in private
evidence. No 2027 observation is asserted.

Twenty-one focused calculation and source-portfolio tests passed on Python
3.15.2, as did strict type checks. A clean installed wheel outside the checkout
reproduced the documented synthetic receipt and the three source examples.

- [x] Task: Write failing condition/release contract tests before implementation.
  - [x] Cover source/hash/citation identity, employer/classification applicability,
    currency and units, genuine zero versus missing, overlap/gap and conflict rejection.
  - [x] Cover separate approval/commencement/pay-effective/knowledge dates,
    pay-period qualifications, retrospective changes and nominal expiry handling.
  - [x] Cover declarative rule interactions, caps, exclusions and unsupported rules;
    no arbitrary code/eval from documents or uploaded configuration.
- [~] Task: Re-extract relevant verified source batches from the acquisition track.
  - [x] Carry [calendar-dated annual allowances](../../../docs/condition_release_history.md#select-an-annual-allowance-by-calendar-date)
    into periodic costing. Commit `bb86a28` shares column selection with
    direct prices and keeps the annual basis and unresolved questions.
    On 18 December 2026 the candidate and periodic allowance suites passed
    57 tests on Python 3.15.2. Ruff and strict type checks passed.
    All 78 direct allowance cells in the file-matched selection kept their
    identifiers, amounts, dates and units. All 293 excluded cells stayed
    outside direct pricing.

    All nine [Queensland development amounts](../../reviews/qld-hpdo-current-chain-20261107.md#declared-annual-unit-interpretation-for-the-shared-pda-table)
    matched the agreement on page 31 and C42 on page 2. The installed CLI
    reproduced six fictional half-pay leave cases at 30.4 of 76 hours
    with 26 assumed fortnights. Only category C in 2023 has an explicit
    annual worked example. The other five use the shared-table assumption.
    The installed API matched three separate rate changes with 15.2 hours
    on either side of 17 October 2024. The three unsplit periods, three
    historical comparisons and six attempts using unresolved employment
    coverage failed as expected. Category D, appointment eligibility and
    actual payroll dates remain separate.
  - [x] Check the [NT nursing schedules](#calendar-allowance-quotes--18-december-2026)
    and bind calendar-dated allowances to unit quotes.
  - [x] Carry a [published annual allowance](../../../docs/condition_release_history.md#review-the-first-fortnight-of-an-annual-allowance)
    into the first full fortnight with a reviewed rule and calendar.
    The candidate keeps the exact annual amount and all gaps. On
    17 December 2026, 25 candidate tests and 24 calendar and periodic
    allowance tests passed. A regression first reproduced selection of
    a stale rate. A newer column taking effect in the same fortnight
    now prevents that selection. The [installed check](#tasmanian-medical-allowance-review--17-december-2026)
    covered all four private Tasmanian medical schedules.
  - [x] Bind [first full pay periods](../../../docs/condition_release_history.md#bind-a-first-full-pay-period-to-a-wage)
    to optional wage reviews. On 17 December 2026 the two affected suites
    passed 33 tests. In a clean Python 3.15.2 install, all 114 fictional
    wage rows across three calendars selected the expected boundaries
    and rejected starts one day early. The 342 corresponding attempts
    with unresolved NT sources were rejected, as were all 54 calendar rows.
    No amount, instrument or commencement was accepted for real payroll.
  - [x] Bind the [column J comparisons](../../reviews/psa-prior-provenance-20261106.md#historical-superannuation-comparison--17-december-2026)
    to the candidate with `--superannuation-crosswalk`. On 17 December
    2026, 35 focused tests passed across the two comparisons, profile and
    successor bundle. All ten new tests passed again after making the
    missing-value rejection explicit. Ruff and basedpyright passed.
    Installed Python 3.15.2 CLI and API agreed on 25 rows. Both options
    work together and the default bundle matched the prior wheel byte
    for byte. No employer contribution was priced.
  - [x] Apply the [QAS holiday and weekend provisions](../../../docs/unit_quote_cli.md#queensland-ambulance-holiday-calendar)
    to non-casual ordinary day work. On 17 December 2026 the focused
    selection passed 57 tests. All 32 QAS costing tests passed together
    after consolidating the fixtures. The installed Python 3.15.2 API
    and CLI matched 14 independent comparisons across the seven increments
    and both leave arrangements. Six unsupported requests wrote no output.
    The 21 ordinary CLI receipts from 8ca28f9 stayed byte-identical.
    Casual holiday rates and minima under clauses 42 and 51 still need
    an authoritative interpretation. Split holiday duties remain outside
    this calculation.
  - [x] Qualify [QAS ordinary fortnights](../../../docs/unit_quote_cli.md#queensland-ambulance-ordinary-fortnights)
    on 17 December 2026. Fifty focused tests passed on Python 3.15.2,
    including exact accrual, part-time elections, separate casual minimums,
    weekend interaction, dates and the existing NT overtime CLI. The clean
    wheel and source-distribution examples outside the checkout reproduced
    21 API and CLI comparisons over 28 fictional periods for seven increments
    against independent fractions from the source intake. Five invalid CLI
    requests wrote no output. Public holidays require resolution of the
    general four-hour minimum and specific casual terms before use. No
    accrued hours were cashed out. Real payroll and PSA remain outside scope.
  - [x] Test [three Queensland staff specialist levels](../../reviews/qld-eb11-workbook-reconciliation-20261106.md#staff-specialist-pay-points-and-award-floors)
    against successive award floors. On 17 December 2026 all 24 source
    portfolio tests passed. The source distribution supplied the same
    review files and 112 runtime files matched the installed wheel. Its CSV
    importer bound 15 additional private wage rows with 30 printed amounts.
    The combined candidate now carries 3,281 rows and 3,651 prices in 28
    wage batches. The prior workbook comparisons, prices and 576 decisions
    stayed unchanged. All nine fictional pricing comparisons selected one
    rate. The original appointment and any actual back pay remain open.
  - [x] Account for the remaining 20 development inputs. On 17 December
    2026 the isolated Python 3.15.2 wheel and extracted source distribution
    reproduced all 25 cell values and role identities. The [column review](../../../docs/condition_release_history.md#freeze-the-successor-candidate)
    preserves the five pathologist comparisons. Four Queensland cells
    numerically match HPDO3, with units and coverage unresolved. Sixteen
    recorded zeros have no inferred reference. The review verified eight
    source fingerprints, unchanged prices and screening decisions, and no
    automatic costing. All 39 focused tests passed.
  - [x] Compare the [five historical pathologist development cells](../../../docs/condition_release_history.md#freeze-the-successor-candidate)
    with dated sources. On 17 December 2026 the source review checked the
    extracted tables and the scanned SA clauses against PDF page 29. Four
    amounts match. SA exceeds the annual cap by AUD 4,000. The original SA
    calculation and individual eligibility remain open.
    The three affected test files passed 38 tests. After CLI cleanup and
    adding fractional-cent rejection, both affected bundle files passed 15
    tests. An isolated Python 3.15.2 installation used the extracted source
    distribution and retained workbook. The comparison bound seven primary
    editions and preserved the previous 25 wage, four allowance and one
    funding batches, 576 screening decisions, 431 scopes, 660 links and
    workbook lineage. No comparison authorises a payment or PSA prior.
  - [x] Link the MA000027 ordinary-hour and penalty tables to five pay points.
    See the [installed replay](#health-industry-ordinary-hours--19-december-2026).
  - [x] Price MA000027 overtime and eligible after-departure recalls in the API and CLI.
    See the [installed calculations](#health-industry-overtime-and-recall--19-december-2026).
  - [x] Price MA000027 rest after overtime, directed work and protected ordinary hours.
    See the [rest replay](#health-industry-rest-after-overtime--19-december-2026).
  - [x] Value agreed MA000027 time off, outstanding hours and payment triggers.
    See the [agreement replay](#health-industry-time-off--19-december-2026).
  - [x] Price MA000027 on-call periods, mixed days and separately eligible recalls.
    See the [roster replay](#health-industry-on-call-replay--19-december-2026).
  - [x] Apply MA000027 weekly allowance limits and uniform leave history.
    See the [weekly calculations](#health-industry-weekly-allowance-replay--19-december-2026).
  - [x] Bind MA000027 Schedule D units and isolate weekly limits and deductions.
    See the [installed grid](#health-industry-schedule-d-import--19-december-2026).
  - [x] Compare MA000027 heat, meal, tool, travel and board amounts.
    See the [activity replay](#health-industry-activity-replay--19-december-2026).
  - [x] Check MA000027 expense evidence at the assignment in effect when incurred.
    See the [installed expense comparison](#health-industry-expense-replay--19-december-2026).
  - [x] Compare MA000027 annual leave loading with forgone penalties for the whole period.
    See the [installed leave comparison](#health-industry-annual-leave-replay--19-december-2026).
  - [x] Select MA000027 Level 1 professional wages from reviewed qualification and experience.
    See the [installed wage comparison](#health-professional-wage-replay--19-december-2026).
  - [x] Compare retained and translated MA000027 minimum rates under J.4.3.
    See the [installed minimum comparison](#health-professional-retained-minimum-replay--19-december-2026).
  - [x] Check credited hours against the published threshold for the current pay point.
    See the [installed progression check](#credited-progression-replay--19-december-2026).
  - [x] Compare annual and shortened pay windows and check the two cycle limits under MA000027.
    See the [installed review](#annualised-wage-replay--19-december-2026).
  - [x] Check the two NT community language allowance references with separate tier and date evidence.
    See the [installed community language replay](#nt-community-language-replay--19-december-2026).
  - [x] Check NT Schedule 3 sonographer and post mortem assistant annual allowances.
    See the [installed health duty replay](#nt-health-duty-replay--19-december-2026).
  - [x] Check NT Schedule 3 rates per shift, body, examination and window cleaning day.
    See the [installed health event replay](#nt-health-event-replay--19-december-2026).
  - [x] Check NT Schedule 3 hourly and weekly payments across the eight remaining rows.
    See the [installed hourly and weekly replay](#nt-hourly-and-weekly-replay--19-december-2026).
  - [x] Check NT PH2 special functions, mixed duty days and salary inclusion on continuous overtime.
    See the [special functions replay](#nt-special-functions-replay--19-december-2026).
  - [x] Check NT PH2 separate attendance, restrictive duty minima and repeat return ceilings.
    See the [separate attendance replay](#nt-separate-attendance-replay--19-december-2026).
  - [x] Price repeated PH2 overtime across tiers and Darwin midnight.
    See the [overnight comparison](#nt-overnight-attendance-replay--19-december-2026).
  - [x] Reconcile NT PH2 standby, next-roster rest and paid breaks with overtime.
    See the [roster comparison](#nt-roster-replay--19-december-2026).
  - [x] Check NT PH2 ordinary shift premiums, weekends and holiday minima.
    See the [ordinary shift comparison](#nt-ordinary-shift-replay--19-december-2026).
  - [x] Check NT PH2 short-notice changes against the original roster.
    See the [short-notice comparison](#nt-short-notice-replay--19-december-2026).
  - [x] Check NT dental assistant ordinary time against dated day duties.
    See the [duty comparison](#nt-dental-duty-replay--19-december-2026).
  - [x] [Reconcile dated general superannuation payments across cap windows](#payments-across-cap-windows--19-december-2026).
  - [x] [Reconcile the one-off Queensland adjustment after employer credits](#queensland-adjustment-replay--19-december-2026).
  - [x] [Price Queensland period salary on the applicable contribution bases](#queensland-period-salary-replay--19-december-2026).
  - [x] [Check Queensland accumulation arrangements against the employer schedule](#queensland-accumulation-check--19-december-2026).
  - [x] [Cost approved development expenses against three historical limits](#development-claim-replay--19-december-2026).
  - [x] [Compare paid development and salary together for R26 and R32](#specialist-pay-replay--19-december-2026).
  - [x] [Compare all 15 Victorian pharmacy weekly rates across both modes](#victorian-pharmacy-replay--19-december-2026).
  - [x] [Derive two training wages and four qualification amounts](#pharmacy-percentages--19-december-2026).
  - [x] [Price NT clinical advice periods and assess exceptional workplace returns](#nt-clinical-advice-replay--19-december-2026).
  - [x] [Price a reviewed minimum engagement directly from an hourly quote](#direct-hourly-minimum-replay--19-december-2026).
  - [x] [Bind a dated annual example to one allowance amount](#dated-allowance-example-replay--19-december-2026).
  - [~] Extract salary/pay points, ordinary hours/employment fractions, leave/loading,
    superannuation, penalties/overtime, on-call/recall/minimum engagements, allowances,
    progression and date rules with exact clause/page/table evidence.
    - [x] [Reconcile first aid acquisition and renewal costs once per invoice](#sa-first-aid-expenses--19-december-2026).
    - [x] [Price directed-duty meals and rostered holiday alternatives](#sa-scientist-meals-and-days-off--19-december-2026).
    - [x] [Reconcile ordinary duty, shift premiums, overtime and breaks](#sa-scientist-duty-costs--19-december-2026).
    - [x] [Price part-time ordinary hours, extensions and agreed overtime](#sa-scientist-part-time-costs--19-december-2026).
    - [x] [Link repeat recall guarantees, actual work and next-shift recovery](#sa-scientist-recall-costs--19-december-2026).
    - [x] [Combine SA scientist overtime bouts, calendar rates and daily rounding](#sa-scientist-daily-cash--19-december-2026).
    - [x] [Price one protected SA salary through equality and catch-up](#sa-protected-salary-pricing--19-december-2026).
    - [x] [Replay the SA salary tables and test pay-period timing](#south-australian-cycle-replay--19-december-2026).
  - [~] Preserve original wording/context privately, verify OCR against the page
    where needed, and record method/reviewer/uncertainty and ambiguous eligibility.
    - [x] Check every OCR and image exception in the 99-file selection and
      record the [source context](../workforce-source-coverage_20261106/plan.md#price-checks-against-page-images--19-december-2026).
    - [ ] Review the remaining rule wording and eligibility against each
      appointment before treating the corresponding rate as applicable.
  - [x] Reuse frozen GHA evidence after hash/rights checks; category-specific QLD
    development allowance and WA Arrangement A evidence do not establish universal
    eligibility. No empirical prior/dependence calibration is inferred.
    On 17 December the private review verified all eight retained GHA
    public-source hashes, preserved three unavailable entries and matched
    the QLD HPDO3 and WA 2022 PDF hashes against the role review. No right
    to redistribute the documents was established. Source bytes and private
    records stayed outside the release. The
    [registered WA and QLD comparisons](../../../docs/condition_release_history.md#registered-wa-agreement-and-queensland-role-checks)
    preserve the separate evidence requirements for each role.

    Thirteen focused tests passed on Python 3.15.2. With the installed wheel
    and extracted source archive, the registered WA text reproduced exactly
    163333/1040 and 12982/65 AUD for one fictional ordinary hour on 1 November
    2022 at consultant years 1 and 9. Static and dated calculations agreed
    with the retained variation results under the same 52-week assumption.
    The candidate retained 67 wage references and 25 development rows. All
    576 broad defaults and all development rows remain excluded.
  - [x] Keep entitlements, observed utilisation, analyst assumptions, statistical
    weights and uncertainty distributions as different typed record classes.
    The [capacity and weighting example](../../../docs/costing_v2_foundation.md#paid-capacity-and-replacement-cover-scenarios)
    separates leave policy, observed records, assumed hours, row shares and
    PSA distributions. The installed synthetic receipt retained 5,030/99 AUD
    per productive hour. The assumption-only request gave byte-identical
    results and receipts against the preceding installation. The focused
    capacity, receipt, workbook and CLI checks passed (40 tests). Source
    applicability and observed totals remain the caller's responsibility.
- [x] Task: Build the versioned successor candidate and accepted-subset machinery.
  - [x] Freeze schema/data/method versions, manifests, lineage and complete v1-to-v2
    changes; never overwrite earlier inputs/releases or silently revise a published ID.
  - [x] Admit only verified applicable records to an accepted costing subset.
    Retain unknown or unresolved records in the candidate and review.
  - [x] Define correction, supersession and reproducible rollback/re-selection
    without implying nationwide source completion or accepting unresolved assumptions.

The [published wage intake](../../../docs/condition_release_history.md#published-wage-candidates)
retains printed calendar dates and fortnight amounts alongside the existing
first-full-pay-period, weekly, annual and hourly records. The installed
successor command accepts repeatable explicitly selected wage and allowance
files, binding their bytes to the held source registry and workbook crosswalk.
The private CSV importer can prepare another source-bound candidate file from
one held edition without adding that edition or its extracted values to the
repository. It checks the source bytes and retains each supplied amount and
unit; source transcription, eligibility and application dates still need review.
The published-wage quote adapter copies one selected amount, unit, source hash
and citation into an unaccepted direct-unit quote without conversion. The caller
supplies the interval and evidence knowledge date and retains the originating
candidate, payroll calendar and appointment review. The first-full-period
trigger is a lower bound, not proof of a payroll boundary. Python 3.15.2 passed
the focused candidate and unit-quote tests (42 cases); an independently installed
wheel also priced a reviewed synthetic quote exactly and preserved the later-source
retrospective case.

### Retrospective quote knowledge — 4 December 2026

The direct-unit quote's `known_from` is a caller assertion. A release checks
the cited source's recorded publication, approval and retrieval against the
release knowledge cutoff, and may use a later-published source for earlier
work. It does not establish that the quote was known on the earlier asserted
date. Retain separate contemporaneous evidence when that claim matters; this
does not change source applicability or accept an individual's rate. A focused
Python 3.15.2 check retained the earlier quote and work dates and the exact
cost when the source was published and held by the later release cutoff.

### Calendar-dated wage quote start — 4 December 2026

The published-wage adapter rejects quote intervals starting before a
calendar-dated wage candidate's stated trigger. Previously, the lower-bound
check covered first-full-pay-period candidates only. The NT AO3 calendar
candidate exposed the gap: the installed provider emitted a candidate quote
for the day before its 17 November 2025 trigger. The trigger remains a source
boundary, not evidence of an actual appointment or legal applicability; a
reviewed calendar and any retrospective source terms still require separate
assessment. Six focused boundary cases and strict typing passed on Python
3.15.2. A clean installed wheel rejected both a pre-trigger interval and one
spanning the trigger; a valid quote was byte-identical to the prior installed
provider. The inspected wheel and source archive included the licence and no
PDF or workbook payloads.

### Published wage quote boundary — 4 December 2026

The published-wage adapter rejects a candidate quote extending beyond an
explicit last published table day. That day is inclusive and the quote end is
exclusive. A table without a stated last day retains its prior behavior;
the guard does not invent an expiry or establish legal coverage. A modified
quote and any actual appointment, variation or pay-period boundary require
separate review.

The two MA000027 transitional wage candidates record 31 December 2026 as
their last published day. Previously the adapter could create a candidate
quote entirely in January 2027. Focused checks now cover both transitions,
the final-day boundary, a calendar-based leap day, unchanged unbounded behavior
and the maximum representable date. A clean installed Python 3.15.2 wheel
reproduced both bounded cases; an unbounded quote's JSON matched the earlier
installed provider byte for byte. This is a conversion safeguard, not
acceptance of either rate or proof of any worker's entitlement.

### Historical national-award wage candidates — 4 December 2026

A private source-linked batch uses the existing wage importer for 128
ordinary minimum wage rows from 25 matched 2022 determination tables:
32 health-professionals/support, 42 medical and 54 nursing rows. It retains
the classification hierarchy, source and row citations, the stated
first-full-pay-period trigger, and independently printed annual, weekly and
hourly columns where present. The two nursing entry-qualification rows retain
their source footnote. Rates are not converted between units or accepted
as an actual worker's entitlement.
[Determinations and source limits](../workforce-source-coverage_20261106/plan.md#2022-national-award-wage-determinations--4-december-2026)

An installed Python 3.15.2 provider imported the batch and built a private
successor candidate using the retained workbook. All rows and source hashes
matched their extraction traces; the previously qualified workbook lineage
and all 576 broad default-costing exclusions were unchanged. Three earlier
fictional two-hour examples match the corresponding rows. The actual employer,
classification, pay-period boundary, later variations and reuse rights remain
separate review requirements. This does not complete the source or scientific
uncertainty phases.

### Tasmanian medical predecessor candidates — 4 December 2026

The installed Python 3.15.2 wage importer created 178 private source-linked
annual candidates from the general medical agreement chain. The held 2019
agreement supplies 36 historical classifications for each of the 2020, 2021
and 2022 first-full-pay-period triggers; the held 2022 agreement supplies 35
each for 2023 and 2025. Twenty-nine 2022 amounts match corresponding rows in
the later agreement's transition column; seven older classifications remain
distinct. The 2025 classifications and amounts match the 2025 agreement's
reprint row by row. The printed annual increases also reconcile the adjacent
2020–2022 columns and the 2023–2025 columns under whole-dollar rounding.
These arithmetic checks are not independent payroll evidence. Two later
quotes with hypothetical payroll boundaries remained candidates, and the
release constructor rejected their unaccepted status.

The source-bound successor candidate retained the previously qualified
workbook lineage and all 576 broad default-costing exclusions. No payroll date,
worker eligibility or rate has been accepted. Source and derived values
remain private pending reuse-rights review. For the preceding source-holding
change, seven focused source and bundle checks passed: six initially and the
remaining check after updating the held-source fingerprint count. The installed
import and successor checks used the same source fingerprint recorded in the
registry. Eight focused source and bundle checks passed after adding the 2019
agreement and decision to that registry.
[Predecessor and source limits](../workforce-source-coverage_20261106/plan.md#tasmanian-medical-wage-schedules--3-december-2026)

### Tasmanian medical allowance candidates — 4 December 2026

The existing installed allowance candidate and successor interfaces retained
48 printed amounts across 14 rows from the held 2019 and 2022 general medical
agreements. They preserve the annual pro-rata, fortnightly payment basis and
first-full-pay-period triggers, as well as the later career-medical-officer
registration distinction. The July 2019 columns are comparison-only, and the
printed 2021 senior-registrar discrepancy remains an explicit review gap.
Five overlapping 2022 comparison amounts agree across the schedules; that
does not resolve individual classification or transition terms.

The private successor candidate retained the 178 wage candidates, workbook
lineage and all 576 broad default-costing exclusions unchanged. The source
copies and allowance amounts remain private pending reuse-rights review; no
worker, actual pay-period boundary, pro-rata fraction, entitlement or accepted
release was selected. Retaining these candidates required no new calculator.
[Source and applicability limits](../workforce-source-coverage_20261106/plan.md#tasmanian-medical-wage-schedules--3-december-2026)

The held 2017 agreement adds a private six-row, 24-amount allowance candidate
to the same successor interface. Its January 2016 column is comparison-only.
All six July 2019 amounts agree with the later schedule, while one underlying
classification label differs. The later agreement's July 2019 column remains
comparison-only; neither match resolves a person's classification or payroll
period. The expanded candidate retains 20 allowance rows and 72 printed
amounts, the earlier 178 wage candidates, workbook lineage and all 576 broad
default exclusions. Its source and derived values remain private pending
reuse-rights review. The differing agreement and decision wording remains an
explicit gap, and no condition or release has been accepted.

### Tasmanian medical allowance review — 17 December 2026

The private 2025 candidate adds eight annual pro-rata rows with fortnightly
payment under clause 7.4 and Schedule 2, PDF pages 4 and 19. All eight
July 2025 comparison amounts match the 2022 schedule. The July 2026
column has a first-full-period trigger. Keep the two career medical
officer cohorts separate at 19 December 2023. Schedule 2 does not name
Level 4A. The new wage level confers no automatic allowance mapping.
[Agreement and source limits](../workforce-source-coverage_20261106/plan.md#tasmanian-medical-wage-schedules--3-december-2026)

The isolated Python 3.15.2 wheel and extracted archive matched all 113
runtime files. With fictional scope and calendars, 68 of the four
editions' 88 amounts reproduced the exact half-time payment using 26
periods per year. The other 20 comparison amounts were rejected. No
selection succeeded with the actual unresolved sources. The assumptions
exercise the calculation only. Retain the source copies, grids and
receipts privately.

The combined successor candidate preserves 28 wage batches with 3,281
rows and 3,651 amounts, one funding batch, both 25-row workbook comparisons
and all 576 default exclusions. Eight allowance batches now hold 75 rows
and 304 amounts. Original files match 3,134 wage and 31 allowance rows
in this combined selection. The outstanding original files for these
rates are the NT medical agreement and allowance determination. Actual
coverage, payroll periods and release acceptance remain separate checks.

### NSW TESL funding candidate — 4 December 2026

The successor command accepts separately selected funding candidates. Each
keeps an annual allocation, an accumulated-balance ceiling, explicit units,
the funding period and separate held primary bulletin and policy fingerprints.
Source interval mismatches, invalid units and duplicate candidate identities are
rejected. The output remains a candidate and cannot become an automatic wage,
allowance or expense. The NSW 2022/23 reference records AUD 38,000 annual
full-time funding and a separate AUD 76,000 maximum balance. The historical
bulletin was published during that financial year; appointment applicability,
knowledge date, approved use and any executive exception remain separate.
[Funding candidate](../../../docs/condition_release_history.md#freeze-published-funding-candidates)

Six affected successor and source-portfolio tests passed on Python 3.15.2;
the two funding and multiple-batch cases passed again after extending their
boundary checks. Ruff, strict typing and actionlint passed. An offline-built
wheel, installed outside the checkout, and the extracted source archive
reproduced the reviewed-source candidate JSON byte for byte using the retained
workbook. The archive includes the three model configurations and excludes
workbooks and source PDFs. A fictional 3/5 appointment produced AUD 22,800
annual credit and AUD 76,000 available funding after the ceiling; its declared
claims cost AUD 2,000, while no claims cost zero. This is arithmetic evidence,
not an actual entitlement or payment.

### Reviewed reimbursement sub-limits — 4 December 2026

The existing ordered reimbursement ledger accepts explicitly selected
sub-limits as well as its overall cap. A claim consumes the shared balance and
each applicable sub-limit once; the result retains the inputs, per-claim costs
and exact closing sub-limit balances. The same period input works through the
assignment API and CLI. Requests without sub-limits retain their previous JSON
shape. Unknown claim IDs, duplicate IDs and overused starting balances are
rejected.

The held, rescinded NSW bulletin and policy describe a device allocation within
Level 1 TESL expenses. A fictional review of AUD 4,000 overall headroom and
AUD 2,000 device headroom prices interleaved course/device/course claims at
AUD 1,000/2,000/1,000. This is a calculation check, not an appointment,
approval, payment or conclusion about the device amount's operative start.
The caller supplies balances and splits periods at changes; the ledger does
not accrue allocations or grant advances. [Sources and example](../../../docs/condition_release_history.md#reimbursements-with-a-shared-sub-limit)

The affected reimbursement and assignment-request suites passed 53 tests on
Python 3.15.2; focused Ruff, format and strict type checks passed. The prior
single-cap ledger JSON was also compared byte for byte. A clean installed wheel
priced a separate fictional assignment and the same shared-cap interaction at
AUD 1,010, including AUD 900 in expenses. The wheel and source archive contain
the reviewed runtime bytes and exclude source PDFs and workbooks. Outgoing-history
and hosted qualification are separate checkpoints.

- [~] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [~] Independently inspect sampled and material numeric/rule citations and full
    release diffs; report source verification separately from model-method acceptance.
  - [x] [Check the optional salary match counts against both exports](#salary-match-weight-replay--19-december-2026).
  - [x] [Bind the candidate and its source report in one optional export](#paired-costing-export--19-december-2026).


### Combined source candidates — 3 December 2026

The successor command accepts several explicitly selected wage or allowance
files. Each source remains a separate fingerprint-bound batch. A repeated
source and candidate identity fails before publication, while separate sources
may use the same identity. A single selected file retains the prior output and
was reproduced byte for byte. Eight focused successor tests passed on Python
3.15.2, including the Queensland and NT allowance files together and national
and historical wage files together. An installed wheel outside the checkout
produced the four-file candidate from the reviewed source root and retained
workbook. Its data fingerprint is
`dce76f58edb04f222a5813f006f44b66ae48182b661862ef70c6be5fabee4019`.
The source distribution contains the Queensland metadata. The command reads
the three workbook configuration files from the supplied source root.
[Command and output contract](../../../docs/condition_release_history.md#freeze-the-successor-candidate)

The same installed path now binds three further privately extracted national
award grids alongside the corrected health-service candidates. Its five input
batches retain separate source fingerprints and candidate status; the 127 new
rows were also replayed through the existing weekly and hourly quote adapter.
The source review retains the dates, classifications and rights limits.
[National wage-grid qualification](../workforce-source-coverage_20261106/plan.md#national-pharmacy-ambulance-and-aboriginal-health-grids--3-december-2026)

### Condition and release contract tests — 2 December 2026

Seven regressions exposed unnamed or padded cost keys, an unnamed release,
and the missing approval date. Accepted condition and release identities now
require nonblank, unpadded names. The optional `approved_on` source field
retains the approval separately from publication and operation. An explicit
knowledge cutoff rejects approval later than the cutoff.

The tests exercise held source identity and scope, AUD units, explicit zero
versus missing allowance, refused rule and expression inputs, effective-date
gaps, overlaps, retrospective authority, actual first full pay-period
selection, nominal expiry, capped pay and recall exclusions. The reviewed
fixture separates commencement, publication, approval, pay effect and the
review cutoff. All 72 focused cases passed on Python 3.15.2.

The installed CLI rejected the early approval and unnamed input, preserved
the zero line at an exact total of AUD 67.56, and matched the retained source
coverage and substituted roster outputs byte for byte. The source extraction
and independent inspection tasks below retain their own scope.
[Snapshot contract](../../../docs/condition_snapshot_cli.md) ·
[Package evidence](../../reviews/workforce-package-qualification-20261202.md#condition-and-release-contract-checkpoint)

### Historical wage input

The [historical salary replay](../../reviews/workforce-package-qualification-20261202.md#five-state-historical-salary-references)
exercises the existing successor command with 67 reviewed salary references covering
five workbook jurisdictions. Candidate wage references, original workbook inputs
and appointment-specific release approval retain their own provenance.

### Frozen successor candidate — 2 December 2026

A single JSON candidate combines the existing workbook input crosswalk and
source coverage handoff. The manifest records schema version 1, the
`annual_salary_components_v1` condition method and data SHA-256
`5500e2bc511b96d4f19203d4681e88c8fcf4e7f57151abb126c3f47f429f7417`.
It preserves 2,516 historical input addresses, 69 configuration pointers,
reviewed source scope and explicit missing applicability. The existing
condition review still governs admission to an accepted release.

The wheel ran outside the checkout on Python 3.15.2 against versioned
metadata and the separately supplied original workbook. The installed result
matched the prior workbook crosswalk and coverage payload fingerprints and
verified all 38 source metadata input hashes. The output SHA-256 was
`0996c57e6a7fab2459097e7c84418876bef1c7aa9fe201be2916df6a5e3994e4`.
The focused regression checks the data fingerprint and existing-output protection.
[Reproduction](../../../docs/condition_release_history.md#freeze-the-successor-candidate)

The [published wage candidate intake](../../reviews/workforce-package-qualification-20261202.md#published-wage-candidates-and-installed-handoff)
re-extracts the eight held national award editions. It retains the 12 named
rows, separately printed units and first-full-pay-period triggers in the
successor bundle. Appointment coverage, calendars and additional conditions
remain open where the evidence is still needed.

The [ordinary-hours and pay-period verification](../../reviews/workforce-package-qualification-20261202.md#ordinary-hours-and-pay-period-verification)
links all 12 wage rows to nine cited ordinary-hours bases. It reuses the
existing first-full-pay-period selector and exact unit pricing for
fictional appointments. Employment fractions, actual rosters, recognised
paid capacity and additional conditions retain their individual evidence
requirements.

The [leave-loading qualification](../../reviews/workforce-package-qualification-20261202.md#annual-leave-loading-and-comparison-caps)
links the eight held clauses to their 12 wage rows. The existing exact
leave-pricing interface handles both ordinary comparisons and the capped
percentage branch across a change of wage quote. Employer-specific
coverage, available leave, benchmark editions and prior cap consumption
remain review inputs.

The [superannuation qualification](../../reviews/workforce-package-qualification-20261202.md#general-super-guarantee-and-award-continuations)
reuses the exact paid contribution path for both the quarterly and
financial-year cap windows. The source intake keeps the eight award
clauses and five ATO rows. Actual eligibility and payroll component
bases, any award continuation or scheme and additional contributions
still require appointment-specific evidence.

The [national award overtime qualification](../../reviews/workforce-package-qualification-20261202.md#national-award-overtime-profiles)
links 11 wage rows across seven held award editions to four shared
profiles. All 41 supported wage and day combinations preserve their
source clause and hourly basis. The existing tiered roster interface
prices the four profiles. Review actual overtime triggers, day
classification, roster history and overlapping entitlements before
admitting any payroll rule. The academic row and unsupported health
worker day types retain their source review requirements.

The [on-call allowance qualification](../../reviews/workforce-package-qualification-20261202.md#national-award-on-call-quote-qualification)
reuses the unit-quote API for nine fixed amounts and two percentage terms
from five held awards. It retains the hourly or 24-hour unit and the
daily or annual percentage base. The cases price explicitly selected
payable quantities. Individual eligibility, mixed-day grouping,
interactions with recall and allowances already included in salary
retain their case-specific review requirements.

The [pay-point qualification](../../reviews/workforce-package-qualification-20261202.md#national-award-pay-point-progression)
replays 1,786- and 1,824-hour thresholds using a fictional credit history.
The previously included MA000027 physiotherapist hours threshold was incorrect:
the October 2026 classification uses qualification and years of professional
experience. Its candidate and citations are corrected, and the earlier replay
is retained as arithmetic evidence only. The generalist health-worker case
retains the continuous-employment and performance requirements. Verify actual
eligibility and the operative pay change before selecting the next price.

An installed successor candidate now carries all 11 reviewed on-call
terms and four next pay points. It retains the existing wage, ordinary
hours, leave-loading, superannuation and overtime records and the
workbook and source coverage payloads. The archived metadata keeps cash
units, fractional bases, pay-period markers and progression thresholds.
The senior salary provision has its own source link. Sixteen affected
tests passed. [Candidate contract](../../../docs/condition_release_history.md#published-wage-candidates)

### WCHN ASO5 annual award comparison — 2 December 2026

The installed unit-quote calculator compared two published annual rates at
each of the four hypothetical ASO5 steps. The existing pay-period rule
resolved both instrument references to 6 July 2026 under the declared
calendar. One template and one comparable-quote rule cover every step.
A real rate still requires the applicable appointment, pay point, hours,
payroll boundaries and later variations.
[Runnable comparison](../../../docs/unit_quote_cli.md#wchn-aso5-annual-salary-comparison)

### Salary and paid-hours condition overlap — 2 December 2026

The accepted-release validator now identifies overlapping salary or paid-hours
conditions even when their component labels differ. Review can retain competing
candidates and select one for the covered date. Both conflict regressions
failed on the previous validator. The selected synthetic basis prices at AUD
100 for two hours. All 34 affected condition, candidate, snapshot,
bundled-salary and pay-period cases passed on Python 3.15.2. The validator
retains the existing duplicate-inclusion diagnostic.

The installed CLI rejected both conflicting releases before writing a result.
The valid synthetic dental snapshot and dated activity each returned exactly
AUD 11145900000/99139283 for two hours. Both output files matched the preceding
wheel byte for byte.
[Review contract](../../../docs/condition_release_history.md#review-candidate-conditions)

### Royal Perth patient transport wage transition — 2 December 2026

The existing unit-quote interface carries the two clause 19.1 weekly rates
for a fictional covered Royal Perth Transport Officer at Level 7, first year.
It prices half a week on 5 August 2026 at exactly AUD 707.23. Supplying a
quarter-week on each side of the 5 August change gives exactly AUD 690.98.
The caller supplies each exposure and its dated quote. The examples cover
weekly base salary. Confirm an individual appointment and any additional
conditions separately. [Reproduction](../../../docs/unit_quote_cli.md#royal-perth-transport-example)

### NSW clinical academic appointment base — 2 December 2026

The [NSW clinical academic example](../../../docs/unit_quote_cli.md#nsw-clinical-academic-example)
reuses the published Lecturer Year 1 base salary for a fictional eligible
secondary NSW Health appointment. PD2019_055 section 5.1 establishes that base
at 40% of the mapped Staff Specialist salary. The exact interim bulletin
columns already incorporate this basis. One quarter-year-equivalent costs
AUD 19,758.25 in the later column. Two equal eighth-year exposures across
the declared fictional transition price at AUD 19,470.50. The unit-quote
ledger retains both dated prices and the source edition. An actual appointment
calendar, university pay and separate allowances require their own evidence.

### Candidate and review checkpoint — 30 November 2026

A frozen candidate set binds each proposed condition to held source hashes and
retains unresolved gaps with their evidence and reasons. The review binds one
evidenced disposition per item to the exact candidate SHA-256. Accepted subsets
use the existing release checks for verified employer, class, dates, authority
and overlapping components. A source with a known publication date after the
review's knowledge date fails admission. A changed candidate requires its own
review.

Thirty focused tests passed on CPython 3.15.2. The fixture selected and replayed
both an original edition and a later correction. In a separately installed
wheel, the reviewed synthetic release produced the same exact AUD 100 for the
static snapshot and dated two-hour activity. Source batch extraction and the
remaining field-level legacy dispositions continue in this track.
[Candidate review and replay](../../../docs/condition_release_history.md#review-candidate-conditions)

### Source publication and knowledge cutoffs — 30 November 2026

Known source publication dates now constrain direct condition releases,
knowledge-dated history editions and assignment timelines as well as the
candidate-review builder. A source used by an accepted condition cannot be
published after the relevant explicit knowledge cutoff. Unknown publication
dates remain unknown, and unused sources do not set that cutoff. A later-known
source may still describe an earlier effective work date when separately
qualified; the check does not establish legal retrospectivity.

On CPython 3.15.2, 57 focused source, release, candidate, assignment and
retrospective tests passed. An installed wheel's CLI rejected a synthetic
future publication and priced the same release once its cutoff was later,
using qualified existing dependencies. Pin hashes for valid unchanged
releases remain unchanged. An old release or history with a known publication
date after its claimed cutoff now fails admission and requires a reconciled
successor edition.

### Cumulative overtime payroll basis — 30 November 2026

The salary-only cumulative overtime premium now uses the same declared salary
rate as the ordinary ledger, including a separately sourced rational payroll
divisor. Previously it used annual paid hours for the premium even when the
ordinary salary used the payroll divisor. The shared correction also affects
the tiered and minimum-engagement interaction methods. The rule's applicability
and salary basis still require review; capped overtime retained a separate
payroll-basis restriction at that checkpoint. Results with a payroll divisor
carry v2 cumulative or tiered method IDs; releases without a divisor retain the v1 IDs and
arithmetic. Historic v1 results with a divisor require their original code
revision for replay.

Thirty-two focused overtime, interaction and CLI tests passed on CPython
3.15.2. A wheel installed outside the checkout reproduced the rational-divisor
roster example through the v2 CLI, using qualified existing dependencies.
The example is synthetic and does not qualify a real entitlement or source.

### NT Professional Schedule 7 costing replay — 30 November 2026

The installed CPython 3.15.2 package constructed and replayed 24 separately
pinned releases for Schedule 11 Professional 1–3 and Senior Professional 1–2.
Each release selects the signed annual salary columns dated 17 November 2025
and 13 August 2026 at the same pay point. Clause 35.3(b) and the supplied
Darwin calendar resolve the change to 13 August. [Signed salary table](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=237)

The case declares an eligible full-time Schedule 7 day worker and uses the
36.75-hour week in clause 2.1. A declared 52-week budget gives 1,911 nominal
paid hours annually. Pricing two ordinary hours on 12 and 13 August produced
48 exact static and dated cost pairs that match independent rational
calculations. The installed CLI replay also matched both dates for the
first Professional 1 point. The 38-hour determination in clause 2.2 and
other employer or payroll conditions require separate evidence.
[Ordinary-hours clause](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=201)

The private receipt retains the source hashes, candidate decisions, release
pins, calendar and exact results. The other three signed columns remain
source references for their own qualified intervals. Further source batches
and employment conditions remain in scope for this phase.
[Acquisition and source comparison](../workforce-source-coverage_20261106/plan.md#nt-professional-pay-table--30-november-2026)

### NT Health Professional 2 day-shift replay — 30 November 2026

The installed CPython 3.15.2 package matched six exact static and dated
cost pairs against independent rational calculations. The case declares
a full-time Department of Health Professional 2 diagnostic radiographer
eligible for Schedule 3 and prices two ordinary hours within a 09:00
day shift in Darwin on 30 November 2026. It uses the signed salary
column effective 13 August, a declared 38-hour average roster within
clause 9.2 and a 52-week budget. The first and last pay points give
AUD 95,697/988 and 28,526/247.

The frozen release pins and the occupation evidence remain in the private
receipt. Verify eligibility and the roster for each appointment, including
the clause 11.2 limit on days wholly spent in work with continuous
irradiation and any separately applicable penalties or allowances.
[Employer scope](../workforce-source-coverage_20261106/plan.md#nt-health-professional-2-allied-health-scope--30-november-2026)
· [Schedule 3](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=177)

### Metro South Health registered nurse endpoint replay — 30 November 2026

The installed CPython 3.15.2 package reproduced both endpoints of the
employer's advertised full-time Nurse Grade 5 salary range. The declared
scenario prices two ordinary daytime hours on 30 November at each endpoint.
The certified agreement's clause 19.2 specifies a 38-hour weekly average;
the scenario uses a 52-week, 26-fortnight budget. Both static and dated
costs match an independent calculation from the fortnightly rate divided
by 76 hours: AUD 3,365/38 and 21,581/190, respectively.
[Agreement clause 19](https://www.qirc.qld.gov.au/sites/default/files/2025-10/2025_cb126.pdf#page=15)
· [Employer scope and source limits](../workforce-source-coverage_20261106/plan.md#metro-south-health-registered-nurse-scope--30-november-2026)

The result excludes penalties, allowances, leave and on-costs. The budget
conversion is a calculation assumption, not the employer's annual salary
figure or a verified payroll calendar. The advert and observed wage table
do not establish a particular worker's rate or entitlement.

### Tasmanian Schedule 1 salary and availability replay — 30 November 2026

The installed CPython 3.15.2 replay qualified 54 separate Schedule 1
allied-health pay points for declared full-time Department of Health
appointments. The supplied calendar selects 4 December 2025 for the
December salary column. Clause 18.1 and a declared 52-week budget give
1,976 nominal paid hours. All 54 two-hour static and dated costs on
1 June 2026 matched independent rational results. The first pay point
also matched through the installed CLI.
[Signed agreement and ordinary hours](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855133/Allied-Health-Professionals-Public-Sector-Union-Wages-Agreement-2025.pdf#page=12)

The hourly availability method prices the whole declared period and the
ordinary payment for each independently reviewed work group. It preserves
the actual hours separately from the nearest-hour rounding and one-hour
minimum. In the installed replay, six available hours and work groups of
15, 75 and 105 minutes yield payable groups of one, one and two hours.
The exact total is AUD 1,061,006/6,175 using the printed clause 16 fee as a
declared budget input. The actual date-adjusted fee under clause 17, group selection,
midpoint convention and other employer conditions retain separate review
requirements. [Hourly availability method](../../../docs/costing_v2_foundation.md#hourly-availability-and-work-from-home)

### DVA published payable services — 3 December 2026

The installed unit-quote path prices selected supervised follow-up services
and the eligible metropolitan GP access component using the November vendor
fields and published programme rules. Two coordinated-care cases retain
the GP and practice nurse basis, the completed 90-day period and its first
service date separately from the assessed submission date. Each uses a
declared approved item quantity. Direct Aboriginal and Torres Strait
Islander health items 10950 and 81300 retain their unresolved DVA fees.
[Exact cases and source links](../../../docs/unit_quote_cli.md#dva-supervised-follow-up-access-payments-and-coordinated-care)

Forty-four source tests passed on Python 3.15.2. Two XML forms and the
current workbook reconcile the selected fee cells. Nine new source hashes
match the held bytes. All 104 runtime modules in the inspected archive match
the qualified wheel used to replay the four exact totals outside the checkout.

## Phase 4: Static snapshot and quantity-based microcosting

### ANU casual clinical support — 2 December 2026

An ANU Officer 7 recruitment notice quotes AUD 75.68 to 79.47 an hour
inclusive of 25% casual loading. The supplied synthetic appointment chooses
the lower gross cash quote and 2.5 hours. The installed unit-quote CLI
returned exactly 946/5 AUD using the source archive's example inputs.
The example records the 2 December 2026 valuation and source fingerprint.
The appointment, actual rate step and superannuation basis need separate
evidence. [Exact snapshot example](../../../docs/unit_quote_cli.md#anu-casual-clinical-skills-support-example)


A [Victorian pharmacist scenario](../../../docs/unit_quote_cli.md#runnable-synthetic-examples)
uses the existing weekly quote method to price explicit exposure at one date
and across two dated events. Both give exactly `11879/20` AUD using the
MA000157 clause 12.4(f) first-year Grade I amount. The scenario assumes a
covered appointment and an applicable first full pay period. Employer-specific
pharmacy terms still require their own evidence.

Opt-in snapshot and activity receipts bind the existing results to the exact
request bytes and canonical resolved-release fingerprint. The complete resolved
release, including separately supplied workbook origins, is retained along with
the parsed request. An activity receipt also records the supplied timezone;
that timezone is separate from the request-file hash. The original output modes
remain byte-identical for the verified synthetic examples. Thirteen focused
receipt, existing CLI and capacity cases passed on Python 3.15.2. These receipts
do not establish source authenticity, applicability or a worker's entitlement.

The optional capacity receipt binds the existing calculation to the exact
request bytes and the canonical resolved condition-release fingerprint. It
includes the parsed scenario, complete resolved release and unchanged result,
including source citations and any accepted workbook origins. Identical release
IDs with changed contents therefore produce different fingerprints. The existing
`--capacity` result remains unchanged. This is input and calculation provenance,
not evidence that assumptions, source assertions or individual eligibility are
valid. [Capacity receipt](../../../docs/costing_v2_foundation.md#paid-capacity-and-replacement-cover-scenarios)
Five focused receipt and existing capacity CLI cases passed on Python 3.15.2,
including a changed release with the same ID, resolved workbook origins,
invalid mode combinations, invalid inputs and the unchanged calculation output.

Flat-hourly snapshots now require a real timezone-aware valuation instant even
when the resource list is empty. Previously a missing or naive instant could
produce an empty zero-cost result without validation. Valid empty snapshots
remain available; retain the prior revision and original inputs for historical
replay rather than inferring an instant.

Condition snapshots, dated activities and minimum engagements now project
Decimal amounts once from exact rational products. Previously, a rounded
hourly rate could make a three-hour AUD 100/3 calculation display 99.9999
while its exact total was 100. The change corrects the Decimal projections;
it does not change the retained exact total, add a monetary rounding rule,
or establish real-world eligibility. Projected components may still differ
slightly from an independently projected total under finite precision.

- [x] Task: Write failing static costing contracts and economic examples first.
  - [x] Cover explicit accepted release/date/employer/classification selection,
    missing/overlapping coverage, unit mismatches, positive/zero quantities and rounding.
  - [x] Demonstrate independently calculated component costs and proportional
    quantity scaling; distinguish annual/weekly/hourly and per-activity units.
  - [x] Retain nominal-hours baseline and paired productive-capacity/leave-cover
    examples with no salary/cover double counting; compare compatibility mode
    against unchanged legacy results with explicit tolerance and source identity.
- [x] Task: Implement the static library interface and auditable output ledger.
  - [x] Separate explicit resource quantities, accepted unit prices, component
    rules, paid cost and productive capacity; emit totals, currency/price date,
    method/release/source lineage and diagnostic decisions.
  - [x] Retain the declared appointment work pattern and FTE through candidate
    review, acceptance and nominal-hour valuation.
  - [x] Reuse the existing legacy calculation through an explicit compatibility
    adapter; introduce no silent change to its defaults, direct outputs or priors.
  - [x] Reject unresolved v2 inputs rather than applying legacy zero/neutral fallbacks.
- [x] Task: Qualify the static interface with source-backed and synthetic cases.
  - [x] Classify every successor difference as extraction, unit, effective-date,
    formula or declared method change. Do not tune parameters to recover old costs.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Inspect component-ledger arithmetic and source traces, targeted properties
    and applicable full checks; retain any unresolved method/coverage blockers.

The [exact-hour static evidence](../../reviews/workforce-package-qualification-20261202.md#exact-hour-static-costing)
qualifies the proportional and zero-hour contracts, the paired capacity
example and the compatibility basis for the retained workbook. The
[shared static audit](../../reviews/workforce-package-qualification-20261202.md#shared-release-candidate-and-static-dispositions)
classifies all 75 model-basis bridges and 50 historical salary comparisons.
Unresolved comparisons retain their source and appointment gaps in Phase 3.

The [deterministic pricing qualification](../../reviews/workforce-package-qualification-20261202.md#shared-exact-condition-pricing)
records the installed static and dated output comparisons. Source-specific
qualification and successor differences remain open below and in Phase 3.
The [workbook and dated cost-basis review](../../reviews/workforce-package-qualification-20261202.md#workbook-and-dated-cost-basis)
reconciles 75 Year 0 cases to the declared salary-only basis and verifies two
dated NSW reference scenarios through the installed static and dynamic APIs.
The [WA payroll and capacity comparison](../../reviews/workforce-package-qualification-20261202.md#western-australian-salaried-officer-cost-basis)
adds eight exact static and dated payroll calculations and their annual
capacity basis. The original appointments and wider successor
releases remain open.

The [Victorian salary qualification](../../reviews/workforce-package-qualification-20261202.md#victorian-historical-salary-schedules)
reuses the installed static and dated pricing and the existing bundled
component check. It verifies nine declared historical examples and the
four duplicate-availability rejections. Eligibility and payment for paid
recall still require a reviewed case.

## Phase 5: Effective-dated activity/roster dynamic costing

### Repeat-recall identity continuity — 4 December 2026

The repeat-recall planner now carries processed event and segment identities
in its returned history and rejects their reuse in a later batch. Previously,
the same duplicate was rejected when supplied together but accepted across a
batch boundary. Existing histories remain usable; identifiers omitted from an
older or externally supplied history cannot be checked retrospectively. This
does not choose a recall convention, establish an entitlement or reconcile
separate histories. The affected synthetic exclusion suite passed on Python
3.15.2, including both duplicate types and the existing whole-versus-split
comparison. [History contract](../../../docs/recall_exclusions.md)

### SA Consultant procedural Medicare election — 4 December 2026

The clause 38.4.1 path applies the first three procedural item terms to
explicitly reviewed and ordered, source-qualified payment quotes. It retains
one actual item per quote separately from the exact `13/10`, `39/40` and
`39/40` factors. The fictional example totals `533/2` AUD. The result is
not total recall pay: the three-hour minimum, consultation-only route,
additional items, eligibility and other payroll interactions remain open.
[Example and boundaries](../../../docs/recall_windows.md#sa-consultant-procedural-medicare-election)

Ten focused new cases passed on Python 3.15.2. The existing SA recall paths
and unit-quote CLI also passed their affected checks after dispatch was grouped.
A clean installed wheel read the fictional example from the source archive and
returned the same exact amount and item factors. The archive retained its
fictional inputs and excluded workbooks.

For consultation-only recall, the existing unit-quote snapshot priced a
fictional 45-minute ordinary-day example without a new calculation mode. Its
declared hourly basis and the held agreement's Schedule 4.4 rate produced
exact `3693/50` AUD in additions. The selected date, period and election are
reviewed assumptions; Schedule 4.4's caption, the minimum and total-pay
interactions remain open. [Example](../../../docs/recall_windows.md#sa-consultant-consultation-only-medicare-election)

### SA Consultant recall vehicle travel — 4 December 2026

The private-vehicle recall path selects the mutually deemed return distance
only when the reviewed notice, agreement, election, vehicle declaration and
off-site conditions are all met. Otherwise it requires the actual shortest
practical distance. It binds the held agreement to each dated case and reuses
the unit-quote ledger for separately selected, source-qualified kilometre
rates. The [fictional CLI example](../../../docs/recall_windows.md#sa-consultant-private-vehicle-recall-travel)
exercises actual and deemed journeys across a rate change. It does not use
real HR Manual rates or establish a worker's entitlement. Taxis, government
vehicles, parking and full payroll remain separate from the mileage ledger.

Forty focused private-vehicle, remote-contact and unit-quote CLI cases passed
on Python 3.15.2. An isolated installed wheel ran the fictional request outside
the checkout and returned the two selected distance bases and exact total
`403/20` AUD. The fictional rate fixture's hash and the separately held
agreement hash were checked; neither makes the fictional appointment real.
The source archive retains the three example files, excludes workbooks and
passed all 11 private-vehicle cases from its extracted source.

### SA Consultant recall parking — 4 December 2026

The existing uncapped reimbursement ledger can price an explicitly reviewed
necessary parking expense associated with a Consultant's recall journey.
An installed Python 3.15.2 fictional example priced AUD 110 of assignment
activity and AUD 17.25 of approved parking for exactly AUD 127.25; an empty
claim left the assignment at AUD 110. The installed API and assignment CLI
returned identical ledgers. No new calculation mode is needed.

The caller must establish the covered appointment, recall, necessary expense,
approval and source applicability. The generic reimbursement ledger records
those reviewed inputs; it does not itself determine eligibility under clause
39.1.4. Taxi paid by the employer, government-vehicle costs and full payroll
remain separate. [Parking example](../../../docs/recall_windows.md#sa-consultant-recall-parking)

### SA Consultant regular remote-call and recall

The periodic allowance ledger accepts an exact fractional period divisor.
The installed Python 3.15.2 replay applied the signed agreement's `12/313`
factor. The full eligible case matches the unit-quote result at
`13127043/15650` AUD. A split period retains its exact denominator and
pays `13127043/31300` AUD for the eligible half and zero for the leave half.
The same filed period reconciles to a declared cents-rounded posting.
[Periodic allowance example](../../../docs/periodic_allowance.md#sa-consultant-regular-remote-call-allowance)

The existing recall and unit-quote paths price the reviewed standard and
immediate weekday additions. A wholly excluded repeat keeps the actual
travel and work records. The replay uses an explicitly declared base rate.
Outstanding cases include a source-qualified total-pay basis, selected
rounding and additional recall eligibility.
[Recall examples](../../../docs/recall_windows.md#sa-consultant-recall-additions)

### SA Consultant telephone and telemedicine thresholds

The existing unit-quote command accepts a complete reviewed roster for
clause 40. It prices the fourth and subsequent calls ending without
recall and the full telemedicine duration once the cumulative threshold
is reached. The declared overnight case has four qualifying calls, one
call leading to recall and two telemedicine intervals of 10 and 20
minutes. The existing price ledger records four exact component rows
for total additions of AUD 59.43 at the declared hourly basis and
reviewed Steps 1–4 quote. The worked proof leaves payroll basis and
any unresolved rounding or overlapping entitlement decisions to source review.
[Unit quote command and evidence](../../../docs/unit_quote_cli.md#sa-consultant-telephone-and-telemedicine-additions)

### Declared appointment FTE transition — 2 December 2026

The candidate and release can identify a full-time, part-time or casual work
pattern with an exact declared FTE. The same validator rejects a condition
tagged for a different appointment basis. A reviewed change of basis uses
adjacent assignment states and separately pinned releases.

In the same-classification synthetic case, a half-time appointment prices an
hour at AUD 54 and the full-time appointment prices an hour at AUD 52.
The dated activity across the change costs exactly AUD 106. The release
includes the reviewed amounts for each appointment, while the request
supplies the worked hours. All 62 affected cases passed on Python 3.15.2.
The installed CLI reproduced the scoped snapshot and both dated rows and
rejected a mismatched condition before writing an output. Earlier candidate
and release fingerprints and three CLI outputs matched byte for byte.
[Worked example](../../../docs/assignment_costing.md#quantities-ledgers-and-replay)

### WA authorised senior-practitioner extension

The [actual-time example](../../../docs/recall_windows.md#wa-senior-practitioner-actual-time-extension)
states the fictional eligibility and authorisation conditions for the separate
clause 33(2)(a)(ii) case. Clause 33(2)(e) pays the actual time. The existing
dynamic API splits a 24-minute activity across 06:00 Perth time into two
12-minute intervals. The time-specific rates are AUD 330 and AUD 247.50 per
hour, for an exact total of 231/2 AUD. Each row retains the held source hash
and its rate citation.

Fifteen affected tests passed on Python 3.15.2, with one optional Dapane case
skipped in the provider-only environment. The example rejects a changed source
or a daytime rate outside the selected interval. An installed wheel returned
the same total from outside the checkout against the hash-matching agreement.
The default workplace guarantee replay matched the previous receipt byte for
byte. Real-world eligibility, work records and other premiums require their
own evidence.

Capped daily overtime can now use an explicit payroll salary divisor when a
separate review names the exact canonical condition-release hash and explains
the basis. A changed release invalidates that review. The method reuses the
ordinary ledger's rational salary rate, applies the supplied sourced hourly
cap, and retains non-salary components once. Existing rules without a divisor
retain their serialized form and arithmetic. Twenty-one focused capped-overtime
cases passed on Python 3.15.2, including a nonterminating divisor, capped and
uncapped rates, time-off cash, missing review and a changed release. The review
and source fields remain caller assertions, not evidence of a real worker's
eligibility or resolution of every award interaction.

Assignment-path overtime composes the existing reviewed cumulative salary
overtime calculation with dated assignment and local-calendar slices. It
retains one exact worked-hours accumulator across assignment changes and checks
the rule source against each state's classification and date. The caller must
explicitly review continuity and supply complete eligible work history. The
synthetic $50-to-$60 transition at a 1.5 multiplier totals $140; it is not
evidence of a real appointment or entitlement. A separate synthetic assignment
reuses the documented award fortnight example and its source pins, giving
AUD 51.48 with AUD 12.87 premium. Fifty affected assignment, roster and request
tests plus 23 existing interaction, tiered, payroll-divisor and CLI tests passed
on Python 3.15.2; focused lint, format and type checks passed. An offline-built
wheel exercised both the API and installed CLI outside the checkout, reproducing
the $140 result. The wheel and source archive contain the new module and licence
and no Excel workbooks. Minimum guarantees, recall, tiered and other interacting
rules remain separate. The v2 CLI accepts this path through an explicit
assignment-overtime request; no phase is closed by this bounded addition.

A separate assignment-tiered request now composes the existing assignment
and cumulative tier calculators. The caller supplies one reviewed tier rule,
complete eligible history and explicit continuity across all assignment changes;
the rule source must apply to every dated class. The fictional $50-to-$60
example with 1.55 and 2.05 tiers gives base AUD 110 and increments AUD 46.75
and 15, for the exact total `687/4` AUD. The API and v2 CLI retain each tier and
assignment slice while counting base once. This does not establish an actual
worker's entitlement, infer changing rule interpretations or compose minimum,
recall or other premiums. Thirty affected assignment, tier and CLI checks
passed, followed by the four final new checks including segmentation and
single-release reduction. Twenty-one source-review and synthetic tests passed
from the extracted source archive without the workbook; the installed wheel
reproduced the tiered CLI result outside the checkout. Both used Python 3.15.2.
The wheel SHA-256 is
`0bc6b2ef32079313680cd983ca0453767b272afa17adcdde4ba7fe31209f9a7b` and the
source archive SHA-256 is
`91bc372513ab2db4100859d1e86c1d4ef7e19f52286eda244c4f2b47c4e68ca5`.

The existing single-release tiered overtime method is also available through
`--release ... --roster ...` when the reviewed rule contains `tiers`. Its
versioned output retains the validated request, original request-byte hash,
normalized release hash and the existing exact total. A fictional one-release
example costs `615/4` AUD; existing single and dated-rule roster outputs keep
their prior shapes. This route does not infer source applicability or combine
additional premiums. Fourteen focused tier, CLI and existing-roster cases passed
on Python 3.15.2. Twenty-three source-review and synthetic tests passed from the
extracted source archive without the workbook; the installed wheel reproduced
the tiered roster outside the checkout. Wheel SHA-256
`b2643cafeaed67dad319a4f369ce9e4589ccffe2a8844b857a28c1e208550e9d`;
source archive SHA-256
`59261d68818e9a496e860b494ffc6e2804b954eb169ad79db0a8cfb57ce3da3d`.

The separate selected minimum-and-tiered interaction composes the existing
minimum/overtime and cumulative-tier methods for one local-day activity and
one release. Its fictional two-tier example is exactly `815/4` AUD: the
ordinary minimum is counted once and premiums apply only to actual work.
The v2 CLI preserves the request and release fingerprints and per-tier source
evidence. The interaction, minimum and overtime authorities and complete
history remain caller-supplied; other rule combinations are not inferred.
After preserving the existing interaction's JSON field order, 25 affected
interaction, source and CLI checks passed on Python 3.15.2. Six new checks
also passed from the extracted source archive without the workbook, and an
installed wheel reproduced the exact CLI result outside the checkout. Six
existing conditions CLI checks passed before the final interaction-only
adjustment. This is a bounded calculation, not completion of the dynamic phase
or proof of an actual worker's entitlement.

Tiered overtime now forms incremental multipliers exactly from the supplied
Decimal inputs and projects the base, each premium and total from rational
amounts. At Decimal precision two, the earlier calculation turned a 1.55
multiplier into 1.6 and could change even the reported exact total. Separate
row projections may still sum differently at finite precision. Retain the
original software for historical replay and review affected prior results.

The single-worker overtime period rejects prior eligible-work hours greater
than elapsed time before the supplied history boundary. The exact comparison
uses UTC elapsed time through daylight-saving changes. This guard also applies
to tiered and session overtime; it does not verify that work occurred or was
eligible, or model extra credited or guaranteed hours. Earlier revisions could
accept impossible histories: retain the original software for historical replay
and review the history before preparing a successor request.

The flat-hourly rate contract now requires an explicit IANA source timezone.
Previously an omitted timezone defaulted to UTC: a synthetic Brisbane source
could then price work after its local verification horizon. The focused
regression checks omission, the local-midnight boundary and a zero-quantity
activity crossing it. Historical inputs remain unchanged; a reviewed successor
must name the source calendar and use a new release ID. This does not qualify
individual sources, wider rule composition or the complete dynamic phase.

- [x] Task: Write failing temporal/rule-state tests before implementation.
  - [x] Cover wage/condition/classification/FTE transitions, uncovered/overlapping
    dates, pay-period boundaries, overnight shifts, explicit local calendars/timezones
    and duration/quantity units. Calendar/holiday inputs are versioned, not guessed.
  - [x] Cover ordering, cumulative overtime/eligibility history, exclusive/stacked
    rules, minimum engagements and state carry-over where the accepted rules need it.
  - [x] Check constant-rate/date reduction to static costing and segmentation/
    aggregation invariance where no threshold or approved rounding changes the result.
- [x] Task: Implement the deterministic dynamic costing interface.
  - [x] Split activity/resource segments at relevant boundaries and apply selected
    accepted rules in a stable chronological order; require necessary prior history.
  - [x] Keep retrospective wage entitlement, pay-effective period and cash/backpay
    timing distinct according to explicit cost perspective; do not silently reprice
    an uncovered period or apply knowledge from a later release to a frozen run.
  - [x] Emit event/time/resource/component ledgers with exact rule/source versions;
    allow fixed-quantity price scenarios and changed quantities/rosters separately.
  - [x] Validate duplicate/overlapping resource allocations where the input contract
    requires it. Use synthetic opaque identities; no patient/staff data acquisition.
- [x] Task: Qualify dynamic results independently of stochastic uncertainty.
  - [x] Demonstrate simple hand-calculated dated activities and nontrivial rule
    boundaries; report unsupported rules as capability gaps rather than approximating
    them with an undocumented average multiplier.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Review temporal splits, state transitions, totals and provenance; retain
    failing boundary cases and verify no hidden quantity/cash-saving assumptions.

The [installed overtime replay](../../reviews/workforce-package-qualification-20261202.md#exact-overtime-work-history)
verified exact carry-over across a 40-minute batch boundary, both an
assignment and a tier change, and a Brisbane midnight salary and rule
transition. The existing exclusive, minimum and recall checks cover the
reviewed interactions. The [versioned holiday replay](../../reviews/workforce-package-qualification-20261202.md#versioned-public-holiday-roster)
closes the full-day calendar and cash-precedence checkpoint. The supported
single-threshold roster carries work through local midnight and checks
the calendar and rule sources. Statutory substitution agreements and
employer-specific stacking, minimums or time credits retain their own
evidence and implementation needs.

### Timed public holidays — 2 December 2026

The existing holiday roster prices explicitly dated part-day intervals
through its exact salary and overtime calculator. It splits at the interval
start, end and local midnight, preserves cumulative actual-work hours and
rejects overlapping or out-of-scope calendar inputs.

The installed Python 3.15.2 wheel reproduced two source-backed synthetic
Christmas Eve cases. The Queensland and South Australian calendars differ
by local start time and UTC offset. Both comparisons total exactly AUD
147.7875 at the benchmark award rates. The previously qualified Townsville
full-day result matched byte for byte. Sixty-seven focused condition,
roster and assignment tests passed. Statutory substitutions and employer-
specific interactions retain their separate evidence needs.
[Calendar and replay](../../../docs/condition_snapshot_cli.md#part-day-public-holiday-pay)

### Agreed full-day and part-day substitutions — 2 December 2026

The roster applies explicitly declared substitutions for the scoped worker
before its existing holiday split. Each original occurrence and proposed
replacement retains the authority and worker-agreement fingerprints.
The installed Brisbane example moves Christmas Day to 22 December and the
Christmas Eve part-day to 23 December. The fictional agreement cites
MA000027 clauses 33.3(a) and (b) for the respective replacements.

Both comparisons use the same three hours of work and the same overtime
history. Under the agreed replacements, one holiday hour at AUD 84.45
and two weekday overtime hours at AUD 50.67 yield exactly AUD 185.79.
The published calendar comparison yields AUD 181.5675. The previously
qualified full-day case and both part-day replays matched byte for byte.
All 35 focused holiday, overtime and CLI tests passed on Python 3.15.2.
[Roster input contract](../../../docs/condition_snapshot_cli.md#reviewed-holiday-substitutions)

### Rolling recall and paid on-call time — 2 December 2026

The [combined WA replay](../../../docs/exclusive_quotes.md#price-a-rolling-recall-plan-with-an-on-call-roster)
uses a single worker and source-reviewed hourly quote pair. The API checks the
derived plan against its original events and passes its paid intervals to the
existing on-call ledger. The result retains 25 actual work minutes, 190 paid
recall minutes and two disjoint hours of paid on-call time. The exact total is
83579/100 AUD. A different worker identity or an altered plan is rejected.
A focused review replay priced the eligible roster with a complete empty
recall history and rejected an incomplete history.
The roster, eligibility, complete history, paid placement and rate selection
are scenario evidence.

Thirty-two focused tests passed on Python 3.15.2, with one optional Dapane
test skipped in the provider-only run. Offline-built archives included the
three modified runtime modules and the licence. The wheel replay outside
the checkout used the held agreement, and the installed Dapane evaluator
returned the same exact total for the selected quote quantities. The
previous standalone recall and senior-extension receipts matched byte for
byte. Travel, normal-duty boundaries and wider source-specific interactions
remain separate qualification items.

### WA workplace travel and normal duty — 2 December 2026

The [workplace travel replay](../../../docs/recall_windows.md#wa-workplace-travel-and-normal-duty)
tests an earlier eligible journey and a later journey inside the two-hour
normal-duty window. The previous-start decision reads the original work
start. The first call has a selected three-hour contiguous paid minimum
from 17:00 Perth time. The second pays 30 minutes from 20:15 to 20:45.
The plan records 55 observed work minutes and 210 paid recall minutes.
The source-bound example totals 3465/4 AUD. The exact two-hour rule takes
an explicit reviewed travel choice. The planner rejects overlapping
minimum placements and the cost API revalidates the retained source clocks.

Thirty-six affected Python 3.15.2 tests passed and one optional Dapane case
skipped in the provider-only environment. The installed wheel reproduced the
new result outside the checkout and matched the previous repeat, senior
extension and rolling on-call receipts byte for byte. The installed Dapane
evaluator agreed on the exact supplied interval costs. The package archives
contain the modified runtime and licence. Longer-chain source interpretation,
concurrent normal-duty payments and applicable rate changes stay subject to
their own qualification.

### Previous-call timing for on-call recalls — 3 December 2026

The [installed ambulance-award case](../../../docs/recall_windows.md#previous-call-commencement)
uses recorded call commencements to select the next minimum. It uses
actual work starts to place the selected paid intervals. The planner retains
both timestamps and reuses the previous-start decision and existing
effective-dated cost ledger. Missing timestamps, ambiguous simultaneous
calls and overlapping minimum placements fail validation.

For the held MA000098 clause 20.6(b) example, the first and third calls
qualify for 90-minute minima. The installed Python 3.15.2 wheel returns
40 worked minutes and 200 payable minutes, exactly AUD `1000/3` at
the fictional doubled rate. The previous work-start plan matches its
retained installed output byte for byte. Forty-three affected tests
passed. One optional Dapane comparison was skipped in this provider-only
environment and then passed with the qualified native wheel. The installed
Dapane 0.1.0 evaluator also priced the three new paid intervals at the
same exact total, using integer-minute quantities. Actual call eligibility,
payment placement and allowance interactions require scoped evidence.

## Phase 6: API/CLI integration, scenarios and documentation

### NT pharmacy retrospective adjustment — 2 December 2026

The [source-bound replay](../../../docs/pay_period_effective.md#nt-pharmacy-transition)
uses the existing adjustment subtraction with the reviewed 6 February to
13 May 2026 half-open transition. The amendment's operative date and the
later evidence and review dates remain distinct. The validator checks the
authorised interval, the exact held source digest and source applicability
on the crystallisation date.

The fictional Darwin pharmacist's comparison reconciles AUD 900 for market
and AUD 1,000 for retention. The case supplies its eligible salary base,
continuous service, matched credits and inclusion of both allowances. It
retains the payment date as unknown. The settlement also takes exact rational
amounts from other costing methods. An actual case needs its own appointment,
pay-period coverage, amounts and reviewed transition treatment.

Fifty-seven affected tests passed on Python 3.15.2. The final settlement
tests checked exact rational round-trip, the interval, the knowledge date,
source identity and worker scope. The built wheel reproduced the exact
comparison outside the checkout using the source archive inputs and the
held amendment. Both independently derived allowance amounts matched.

### Flinders casual academic teaching — 2 December 2026

Three dated teaching quantities exercise the existing unit quote interface.
The reviewed hypothetical assignment has one scripted tutorial, one
substantially identical tutorial four days later and a separate half-hour
marking assignment. Schedule 5 sets the initial TUT02 amount and values
the repeat's delivery and half-hour consultation at TA1. The marking uses
MRK02. The exact gross cash ledger retains the two half-cent lines and
totals AUD 216.75. The initial quote keeps the published cents, and
in-session marking is already included in the tutorial payment.

The provider preserves the supplied duty classification, dates and reviewed
quantities. A real engagement needs its own duty evidence and operative
instrument. This scenario values the three gross wage quantities.

Fifty unit-quote and CLI tests passed on Python 3.15.2. The two archived JSON
inputs matched the tracked source bytes. An installed Workforce 0.0.1 wheel
and Dapane 0.1.0 wheel reproduced all three exact values independently
outside the checkout. The Dapane quote snapshots retain synthetic provenance.
[Flinders example](../../../docs/unit_quote_cli.md#flinders-casual-academic-teaching-example)

- [x] Task: Write failing public-interface integration tests first.
  - [x] Cover explicit static/dynamic selection, input/release/method paths, invalid
    requests, output lineage and unchanged default legacy CLI behaviour.
  - [x] Verify new scenario wrappers call the same selected cost function; keep PSA
    optional and do not silently change old seeds, priors, dependence or estimand.
- [x] Task: Expose supported library and bounded CLI interfaces.
  - [x] Document all-input/accepted-release requirements, quantity and price units,
    capacity/leave-cover perspective, date/rule failures and immutable run identity.
  - [x] Provide synthetic static and dynamic examples, source/condition dictionaries,
    migration instructions, v1/v2 differences and unsupported-rule/source gaps.
  - [x] Cross-link source acquisition, workbook intake, modernization and GHA
    evidence without replacing their ownership or duplicating native mutations.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Inspect actual CLI outputs/examples and API errors; confirm every sheet's
    disposition and every candidate/accepted distinction is documented truthfully.

The [installed public-interface checkpoint](../../reviews/workforce-package-qualification-20261202.md#installed-public-interface-checkpoint)
binds the comparison, explicit release selection, rejects and workbook
dispositions to the built wheel. The legacy DSA and exploratory PSA use
their earlier exact replay evidence. Source-specific methods and the final
release and handoff have their own open checks.

### Queensland development allowance CLI — 3 December 2026

The `--periodic-allowance` mode calls the existing exact periodic allowance
calculator for a single reviewed release or a selected history edition.
It retains the source-linked condition, exact release fingerprint, submitted
period and separate accrued and payable amounts.

The [C42 worked case](../../../docs/periodic_allowance.md#price-a-reviewed-period-from-json)
uses the 17 October 2023 category C annual amount, the published 30.4/76 hour
proportion and 26 assumed pay periods. The supplied fictional half-pay leave
gives exact AUD `395/13` accrued and `395/26` payable. The three official
source downloads match the hashes in the [source review](../../reviews/qld-hpdo-development-interaction-20261106.md).
Appointment, facility category and actual pay-period eligibility remain review
inputs.

The 23 focused CLI and allowance cases passed on Python 3.15.2. The clean
installed wheel read both examples from the inspected source archive. Direct
release selection, knowledge-date selection and saved-pin replay gave the
same exact allowance result. The two history outputs were byte-identical.

## Phase 7: Installed qualification, source-only integration and handoff

- [x] Task: Run coherent final verification without weakening existing gates.
  - [x] Run affected/full strict tests, coverage, format/lint/type/security and
    applicable mutation checks; retain cacheprovider and default zero retries.
  - [x] Build/inspect wheel and sdist for source/licence correctness and absence
    of real documents, values, private receipts or raw workbook payloads.
  - [x] Exercise installed static/dynamic/legacy APIs and CLI outside the checkout.
    Arrange owner-run original-workbook parity only for changed numerical paths;
    otherwise reuse exact unchanged source/runtime/native evidence with attribution.
- [x] Task: Freeze candidate/accepted releases and source-integration packet.
  - [x] Record release/source/configuration/runtime identities, changed scope,
    acceptance evidence, rollback/re-selection and all unresolved source/scientific
    conditions. Technical completion does not imply a nationally complete dataset.
  - [x] Run source-integration preflight and full outgoing-range privacy review;
    merge only after exact-head Actions, then verify receiving main before pruning.
- [x] Task: Phase Verification & Checkpoint (refer to ../../workflow.md).
  - [x] Deliver one terminal handoff, update both tracks and the modernization
    dependency map, and retain blocked source/method tasks instead of false completion.

The [shared candidate qualification](../../reviews/workforce-package-qualification-20261202.md#shared-release-candidate-and-static-dispositions)
binds the inspected source archive, installed wheel, static differences,
approved-example inputs and pinned rollback to one technical candidate.
The unchanged workbook and exploratory PSA use the retained exact evidence.
The source and scientific outcomes remain open in their respective plans.

## Dependencies, safe parallel progress and stop conditions

Raw/semantic intake and schemas can proceed while sources are acquired. Accepted
conditions are gated per verified source batch. Static contracts precede dynamic
execution; documentation and independent source acquisition can proceed alongside
bounded implementation in separately owned lanes. Source-access/identity failures
block only dependent records; they do not justify speculative values or broad
access changes. Unsupported rule semantics and unapproved priors/weights remain
explicit acceptance blockers, not reasons to discard technical progress.

## Skill review

No missing Firebase/GCP skills match the approved Python/data/costing scope.
No skill installation or environment refresh is required. Existing document and
spreadsheet skills are used only when their actual extraction tasks begin; the
integrator retains runtime/dependency and shared Conductor ownership.

## Storage interruption — 6 November 2026

Continuation was interrupted by ENOSPC while creating a rule-interaction module; pytest could not create temporary files. The incomplete untracked test was removed and no new source change or passing validation is claimed. Both data volumes remain nearly full. See [ownership](../../ownership.md) for the exact recovery boundary. Recheck writable free space before resuming.

## Additional budgeting comparison — 6 November 2026

Compare the discovered restricted templates' costing categories and time bases
with this track's rule model using synthetic fixtures and source-backed decisions.
Structural discovery is not rule extraction or parity. See [template discovery](../../reviews/workforce-budget-template-discovery-20261106.md).

## Queensland dependent dropdown reconciliation

Both retained editions use a named blank fallback in the list validation
guard when dependent inputs are populated. The Labour edition has six
populated targets on this branch. Four of those targets are populated
in the FTE edition and resolve to the same guard. Preserve their stored
selections and the original rule. The blank fallback represents a guard
branch, while normal grade and award options are selected separately.

An isolated synthetic Calc replay distinguished the trailing-comma
VLOOKUP form from the three-argument form. The trailing-comma result
matched explicit zero in the probe. Applying that behavior to cached
values yields three provisional members in Labour and two in FTE
among the previously unresolved cases. Keep those dispositions
provisional pending native Excel lookup and manual-entry verification.
Private lineage v3 retains the original rule evidence and both review
dispositions by edition.

## Static, dynamic and CLI implementation checkpoint

At main 034ae07, the library exposes static and dated activity pricing,
assignment snapshots and activity ledgers, productive capacity costing,
and explicit roster overtime. The v2 CLI dispatches reviewed requests.
The focused costing, assignment, capacity, roster and CLI suites pass.
These checks cover the implemented contracts and synthetic cases.
Full source-backed releases, remaining rule interactions, workbook
runtime verification and final package acceptance remain open.

## Installed package checkpoint

At cc7e809, a wheel built from the source distribution contained 81 source
members matching the checkout byte for byte. Both archives carried the
licence and excluded workbook and PDF inputs. The wheel metadata declared
Apache-2.0. A fresh Python 3.15.2 environment installed the source
distribution and its 25 dependencies from the retained offline cache.
The dependency check passed.

Outside the checkout, the installed v2 CLI produced the expected synthetic
snapshot and dated-activity totals. The installed legacy CLI ran with
explicit external workbook and configuration inputs. Its base case, DSA
summary and detail, archived comparison and validation outputs matched
the source run byte for byte on the same interpreter and inputs.
This checkpoint qualifies the tested revision and retained dependency
cache. Native Excel behavior, source applicability and final release
acceptance remain open.

The 17 delivered validation diagnostics still report differences above a
cent. Identical diagnostics establish package parity for the tested outputs.
The archived workbook discrepancies retain their separate dispositions.

## DSA validation evidence boundaries

The installed-package run at cc7e809 passed 20 live scenario checks,
covering 500 state-role comparisons, with a maximum absolute difference
of about 5.82e-10 AUD. The live oracle changes workbook inputs and
recalculates the scenario before comparison.

The archived diagnostic reads the delivered DSA Values sheet. Direct
inspection confirmed that each of the nine matched column groups selects
its MP column. The Leave Loading (%) group is present at BK1 with two trailing tabs.
The legacy exact match skips both variants. The archive mapping can
identify that group by its reviewed coordinate and preserve its raw label. Preserve the
17 existing archived flags and the unmatched mapping as historical
evidence. Neither represents a failure of the live scenario oracle.

## Workbook and contribution validation checkpoint

The pinned historical workbook extraction assigns every populated cell
across 267 sections and 20 sheets, including one empty sheet. The isolated
AK39 zero stays outside costing inputs. AK34 stays missing in the extracted
bound. PRs #228 and #229 document the mapping and the independent replay of
all 300 aggregate DSA outputs against a private LibreOffice recalculation.
The evidence qualifies historical arithmetic. The scientific provenance of
the bounds remains open.

The Queensland vehicle diagnostic reconciled 96 downstream outputs over
24 positive vehicle months. PR #226 documents the historical bases and
the dated applicability questions. PR #227 tests the comparison of two
paid-earnings bases using synthetic postings. The actual payroll component
mapping is still required for a source-backed release.

The [primary component replay](../../../docs/workbook_primary_components.md)
matched 600 jurisdiction-role outputs, 60 aggregate amounts and 60 formatted
aggregate shares against the private recalculation. The workbook uses the
first jurisdiction's midpoint cost in the aggregate share displays.
The intended interpretation as a national aggregate remains open.

The [publication comparison replay](../../../docs/workbook_publication_dispositions.md)
matched all 120 ratios against the private recalculation within an absolute
difference of 0.000000000001. The formula-derived personnel roles and original
display labels remain separately traceable. This validates the ratios given
their scenario costs. It does not qualify the underlying sensitivity bounds.

The [archived PSA reference](../../../docs/workbook_aggregate_inputs.md)
was introduced in `8bb90f9` and retains its original value. The
introducing validator used an unweighted mean of result-row means.
The scalar remains a historical reference with unresolved generating
method and unit. Scientific PSA qualification remains separate.

### Contribution release evidence

Paid contribution pricing now preserves assignment identity and earning
intervals separately from posting dates. PRs #231–#233 verify those boundaries
and the shared source scope. PR #238 verifies that zero payments still require
valid factor evidence. This supports static and dynamic calculation checks
with synthetic inputs.

For a Queensland vehicle release, the next acceptance input is a dated
payroll example linking the assignment, earning interval, payment date and
component code to the applicable superannuation and levy bases. Where the
HHS receives a service recharge, verify the dated recharge schedule instead
of applying a direct insurer premium to that HHS ledger. Preserve the
historical workbook calculation under its own basis.

The [historical weighting replay](../../../docs/workbook_medicare_method_change.md)
matched all 17 normalisation outputs and ten weighted annual and hourly
labour costs. The cost formulas use the column H series. The evidence
establishes the workbook's arithmetic and selected denominator. Using
these weights for workforce estimates still requires evidence that the
underlying population represents the workforce being costed.

PR #242 adds a quarterly long-service leave levy deadline calculator.
It counts 12 working days after calendar quarter end using explicit daily
classifications and rejects missing dates. The March and September 2026
Queensland holiday scenarios yield 20 April and 19 October respectively.
Main CI and Security passed at 334f8eb. An actual deadline still requires
the applicable pay-office calendar, and the calculated date remains
separate from the actual remittance timestamp.

The NT half-pay regression checks full and half payment when one nominal
allowance period spans a rate change. It verifies exact accrued and payable
amounts and retains both condition IDs. All 14 periodic allowance tests
passed on Python 3.15.2. Actual payroll application remains open pending
the Annexure A and conversion evidence in the source-coverage track.

The pinned archive profile maps the leave-loading group at BK1:BP28.
Direct workbook inspection confirmed the raw BK1 label has two trailing
tabs and row 3 uses LL, MP and UL in both units. BL and BO are the
annual and hourly midpoint columns. The separate salary summary at
BK29:BP33 shares the group header. Preserve both regions and the legacy
unmatched result when comparing archived diagnostics.

The workbook profile regression now checks the raw BK1 header and both
midpoint mappings in the detail and summary regions. All six profile
tests passed on Python 3.15.2.

Archive regression also verifies all six lower, midpoint and upper column
meanings and units for both regions. The legacy comparison still reads its
original exact-match groups and retains the delivered diagnostic history.

The focused dynamic qualification passed 37 tests across assignment,
roster, recall and cost properties. Existing cases cover snapshot parity
at constant rates, wage and classification boundaries, elapsed time across
a repeated DST hour, prior-hours overtime and segmentation invariance.
These tests use synthetic releases. Source-backed rule interaction
qualification and the final package gate remain open.

A synthetic overnight roster test crosses the overtime threshold at a wage
boundary. The result is AUD 140 for one ordinary hour at AUD 50 and one
overtime hour at AUD 60 × 1.5. The ledger retains the later salary condition.
All nine roster tests passed on Python 3.15.2.

The levy calendar regression covers a December quarter rolling into the
next year. It excludes the quarter-end date, uses the supplied January
classifications and rejects a calendar missing the twelfth working day.
All 23 period contribution tests passed. Actual deadlines still require
the applicable pay-office calendar.

The levy deadline API now rejects a timestamp supplied as the quarter-end
date before reading the calendar. This prevents timestamp keys from silently
producing a timestamp deadline. All 24 period contribution tests passed.

The archive regression now verifies that the isolated AK39 zero has no
unit, retains the unresolved historical role and stays outside the DSA
aggregate table. Five archive and publication disposition tests passed.

The pinned extraction audit found zero populated nonheader cells without
a declared role. Exactly two cells have an unresolved historical role.
AK39 is the isolated DSA zero and A2 in WS20-R01 is the PSA reference
scalar with unknown unit and estimand. Keep both outside costing inputs
until their original purpose can be verified.

The workbook profile regression now requires a declared name and role for
every populated nonheader cell. All 11 affected tests passed.

Direct inspection of the pinned workbook found that PSA Validation A2
uses General formatting and has no comment or hyperlink. The sheet has
no local defined names, no workbook-scoped name refers to the sheet,
and the workbook has no external workbook links. The scalar remains
an archival comparison value pending the generating calculation, unit
and weighting evidence.

The legacy runner now logs configured archive comparisons skipped for a
missing exact header. It preserves the historical comparison outputs.
Three runner tests passed. Two native projection cases could not complete
because the local LibreOffice conversion exited with status 1.

Hosted main CI at 12c50e5 passed all 999 tests, including all nine legacy
compatibility cases and both workbook projections that failed to start
locally. This verifies the hosted LibreOffice path. The macOS conversion
failure remains open. [Hosted CI receipt](https://github.com/edithatogo/microcosting_healthworkforce/actions/runs/42429103464)

An explicit-calendar regression verifies that a hypothetical additional
weekday closure moves the September 2026 quarter deadline from 19 to
20 October. All 25 contribution tests passed. Actual office closure
classification still requires pay-office evidence.

The v2 CLI accepts `--release RELEASE.json --roster ROSTER.json
--output RESULT.json` for single-worker overtime costing. The roster JSON
contains `period`, `rule`, `activities` and `timezone`. It uses the existing
roster engine and its explicit history and source checks. The synthetic
CLI case yields AUD 125 and retains the rule ID in the output ledger.
All 14 affected CLI and roster tests passed.

A wheel built at 0a3dd16 ran the synthetic roster command outside the
checkout on Python 3.15.2. The CLI module loaded from the installed wheel
and the ledger returned AUD 125 and the expected rule ID. The isolated
installation reused dependencies from the qualified checkout environment.
Clean dependency installation for this revision and source-backed payroll
qualification remain separate gates.

The follow-up installed all 25 runtime dependencies from the hash-checked
lock export into the separate wheel environment. The dependency check
passed. With PYTHONPATH unset and the working directory outside the checkout,
the installed roster command produced byte-identical output. This qualifies
the synthetic roster invocation at 0a3dd16.

The same installed wheel returned AUD 100 for both the static snapshot
and the equivalent two-hour roster at a constant AUD 50 hourly rate
with no prior eligible hours. The roster reported zero overtime. This
checks static and dynamic agreement through the installed CLI.

The [roster CLI guide](../../../docs/condition_snapshot_cli.md#roster-overtime)
now documents the request fields, complete-history contract and synthetic
AUD 125 example. The documented invocation reproduced the installed-wheel
ledger byte for byte.

The public roster CLI regression also verifies that a mismatched rule
source hash raises an error before any output file is created.

Roster qualification now checks the exclusive overtime rule end at local
midnight. A shift ending exactly at the boundary prices successfully.
Extending it by one microsecond requires a rule for the new date and
is rejected by the single-rule engine. All ten roster tests passed.

The roster API and CLI now accept successive nonoverlapping dated rules.
The engine carries cumulative eligible hours across local midnight. A
synthetic shift priced one ordinary hour at AUD 50 and one successor-rule
overtime hour at AUD 100, preserving both rule IDs. Missing coverage and
overlapping rule dates are rejected. All 15 affected tests passed.

The roster guide documents the rule object and array forms. The public
CLI regression checks both forms and preserves single-rule compatibility.
All 16 affected tests passed.

Each roster ledger row now exposes the applied overtime threshold and
multiplier alongside its rule and source identifiers. Older serialized
rows remain readable with those fields absent. The successive-rule
regression verifies both multipliers. All 16 roster and CLI tests passed.

Roster results now retain the validated resource and allocation identities
for reconciliation. Older results can omit both fields. All 16 focused
roster and CLI tests passed.

Roster results now retain the validated pay period, prior-history boundary
and timezone. Older results may omit the new fields. All 16 focused roster
and CLI tests passed.

Roster results now retain the canonical hash of the validated condition
release, using the same hash as assignment costing. Older results may omit
it. All 16 focused roster and CLI tests passed.

The [SA scientist overtime review](../../reviews/sa-scientist-overtime-capability-20261106.md#implementation-follow-up)
now distinguishes the verified capped salary adjustment from the open
source and rule interaction requirements.

A synthetic integration test dates the overtime ceiling using the first
full payroll period resolver. A mid-period trigger resolves to the next
calendar boundary. The ceiling prices work on that date and rejects work
on the preceding day. All 14 focused commencement and capped-overtime
tests passed. Actual SA case applicability and payroll inputs remain open.

The daily capped overtime regression verifies an explicit midnight split
with successive ceilings and separate daily histories. The synthetic
segments cost AUD 80 and AUD 67.50. The single-day API rejects the unsplit
shift. All eight capped-overtime tests passed.

The SA source review now identifies a public-holiday overtime option
with both a time credit and additional cash. This interaction requires
a separate ledger treatment from the existing cash-only daily engine.

The capped daily engine can now price an explicitly reviewed time-off
choice with one credited hour per worked hour and an explicit cash
multiplier, including zero. It replaces the already-counted overtime
salary portion with that cash and retains other base components. The
synthetic four-hour cases yield four credited hours with AUD 0 or AUD 240
cash. All 17 focused tests passed. Actual SA use still requires agreement,
holiday status, cash basis, rounding and minimum-duration evidence.

The time-off result now exposes the exact cash entitlement separately
from the signed adjustment to pre-counted salary. Zero cash is retained
for an explicit time-off choice, while the standard cash-only path leaves
this field absent in meaning. All 17 focused tests passed.

The pinned workbook Assumptions A2:B2 describes the public-holiday
penalty as an average estimate and distinguishes it from actual work
and award penalties. A catalog scan found no populated text containing
overtime or time off in lieu. Retain the historical averaged penalty
for workbook replay. Date-specific cash and time credits require separate
roster inputs and reviewed conditions.

The pinned profile carries 37 annual currency and 37 annual weeks column
meanings marked assumed across the primary, weighted, DSA, component
summary and fixed-header sheets. These counts describe column definitions,
including repeated layouts. The assumed units preserve the workbook
interpretation while source-unit and applicability review remains open.

Resolved the workbook-context units for columns R and S in the five
primary Labour - Prices input blocks. The verified component formulas
carry R directly into annual dollars and divide S by 52 before applying
annual salary. This establishes the model interpretation for 25 rows.
External instrument units and the remaining repeated layouts still
require review. All six workbook profile tests passed.

All 25 weighted-layout midpoint formulas match their primary-layout
counterparts. The weighted input blocks now use the same workbook-context
units for professional development and annual leave. The weighted aggregate
input block retains its separate unit review.

The primary and weighted aggregate inputs preserve the component units.
In both layouts, R34:R38 and S34:S38 average the five corresponding
jurisdiction inputs without a unit conversion. The 12 reviewed column
definitions per unit leave 25 assumed definitions per unit in other layouts.
All nine workbook profile and weight mapping tests passed.

The DSA formula audit covered all 30 jurisdiction and aggregate rows.
Each AH:AJ bound is added as annual dollars and each AK:AM bound is
used in a weeks-per-year expression. The profile now records these
workbook-context units for all 36 DSA column definitions. AK34 remains
blank and AK39 remains separate. Seven focused tests passed.

All 25 fixed-header development and leave value pairs match the
primary layout in order, so the fixed-header profile now carries the
same workbook units. The component summary contains literal amounts.
Its five transposed development and leave values match the adjacent
summary table, but neither layout contains a formula or explicit annual
frequency. Six definitions per unit remain assumed in the summary.

The component summary unit audit reproduced all ten allowance and leave
literals from the five jurisdiction inputs per role. The sole formula
operand for this comparison is S32 (160 divided by 40). The transposed
summary repeats all ten values. This resolves the remaining twelve
assumed annual-unit definitions as workbook-context units. The original
instrument bases and scientific applicability remain separate.

The capped overtime API accepts explicit payable hours for the time-off
cash option. Four worked hours and 4.25 payable hours produce four hours
of leave credit and AUD 255 cash in the synthetic example. The base
ledger still uses the original worked interval. The standard tiered cash
path rejects this input. The API leaves rounding and minimum-duration
decisions to the reviewed payroll inputs. All 15 focused tests passed.

Added a cash-duration helper for the reviewed 30-minute actual-work
minimum and nearest-quarter-hour rule. It rejects exact midpoint ties
until a reviewed decision is supplied externally. It leaves tier
allocation and holiday time-off applicability to the caller. All 17
capped-overtime tests passed.

The flat cash overtime path accepts separately reviewed payable hours
for a single tier. The synthetic example prices 4.25 cash hours at
AUD 100/hour while subtracting only four hours of pre-counted salary.
Multiple tiers require a reviewed allocation and reject the override.
All 17 capped-overtime tests passed.

The capped daily API now accepts [reviewed cash hours by tier](../../reviews/sa-scientist-overtime-capability-20261106.md#reviewed-cash-hours-by-tier).
It uses actual work and preceding hours to subtract the salary already
counted in each tier, and uses reviewed payable hours for the replacement
cash. Other worked-hour components retain the original interval. The
synthetic two-tier case costs exactly AUD 4,262/15, including the worked-time
allowance. The reviewed allocation is an explicit input. Actual payroll
composition and the South Australian case's applicability remain open.
Thirty-five focused tests passed on Python 3.15.2. An installed wheel
reproduced the same exact total outside the checkout.

## NT nursing salary commencement comparison

[Clause 19 of the NT nursing and midwifery agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0003/1262595/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF)
uses a fixed retrospective date for the 2022 salary increase and a
first-full-pay-period trigger for each 2023–2025 increase. The existing
`first_full_period` selector can resolve the latter against an explicit
payroll calendar. The 2022 date belongs in a separate retrospective salary
event with entitlement and known-at dates. Keep both separate from the cash
settlement date. An accepted release still needs Schedule 3 pay-point
lineage, appointment scope and the payroll calendar. The [source review](../workforce-source-coverage_20261106/plan.md#nt-nursing-pay-date-discrepancy)
records the different dates in the annual table and its broader salary-date
undertaking; neither is silently selected as the payroll date. The [held-source batch](../../reviews/nt-tas-held-source-batch-20261107.md)
records custody of the agreement.

The resolved period now exposes the payroll-local effective date for dated
conditions. A synthetic Darwin midnight test verifies that a June 15
commencement stays June 15 even when its UTC timestamp falls on June 14.
All eight pay-period tests passed.

Clause 19.8 and the Schedule 3 notes give an ordinary payroll-hour basis
of annual salary times 12 divided by 313 and then by 76. On a synthetic
AUD 100,000 salary this gives AUD 50.445603 per hour. The legacy 52-week
conversion at 38 hours gives AUD 50.607287 per hour. Preserve the
workbook conversion for historical parity and keep the payroll conversion
as a separately sourced costing basis. Verify the applicable payroll
rounding stage before promoting a derived rate.

The equivalent payroll divisor is exactly 5947/3 hours per year. The
current conditions schema stores paid hours as a finite decimal, so it
cannot represent that divisor exactly even though the calculation uses
rational arithmetic. Exact payroll costing needs a sourced rational
conversion basis. A rounded divisor would change the rate before the
payroll rounding stage.

The capacity model uses paid hours as actual capacity and multiplies them
by hourly rates. Keep the payroll salary divisor separate from paid hours
so a payroll rate can never change productive capacity or annual budget
cost by implication. The capped overtime basis also needs explicit
qualification before it can use a payroll-derived salary rate.

The implemented optional rational salary divisor applies to salary and
salary-based fractions in static and dynamic costing. Annual capacity
uses paid hours. At that checkpoint capped overtime rejected the separate
payroll basis; the Phase 5 update describes the later review-bound support.
Existing release hashes omit the new field when absent.

### Annual allowances using the salary divisor — 17 December 2026

An explicitly selected [fixed annual allowance](../../../docs/costing_v2_foundation.md)
can now use the active payroll salary divisor for a snapshot or dated activity.
This supports a reference amount based on a different grade. The condition
carries the reviewed annual value and its source. Each priced date requires
the selected salary divisor. Other fixed allowances and capacity calculations
retain paid hours. Older releases omit the new field and retain their hashes.

The WA medical terminology example assumes a fictional eligible G-1/2.1
appointment. The annual amount uses 5.15% of G-2.2 in the same dated column.
The four registration dates bound the examples. No appointment, backpay,
increment, pay calendar or rounding rule is inferred.

| Agreement and PDF pages | Clauses | Columns checked | Conversion tested |
| --- | --- | --- | --- |
| [2018](https://downloads.wairc.wa.gov.au/agreements/wah024.pdf#page=43), 43 and 123 | 18.7–18.9 | 2018, 2019 | Fortnight |
| [2020](https://downloads.wairc.wa.gov.au/agreements/wah028.pdf#page=55), 55–56 and 152 | 18.7–18.9 | 2020, 2021 | Fortnight |
| [2022](https://downloads.wairc.wa.gov.au/agreements/wah036.pdf#page=49), 49–50 and 148 | 20.7–20.9 | 2022, 2023 | Fortnight and hour |
| [2024](https://fsfhg.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Salaried-officers/WA-HEALTH-SYSTEM---HSUWA---PACTS-INDUSTRIAL-AGREEMENT-2024.pdf#page=53), 53–54 and 158 | 21.7–21.9 | 2024–2026 | Fortnight and hour |

The rendered clauses confirmed the distinction. The earlier general conversion
clauses specify fortnightly or daily rates. Keep their hourly conversion open
for review. The later clauses specify fortnightly or hourly rates.

A clean Python 3.15.2 wheel outside the checkout matched all nine full
fortnights at 12/313 of the annual amount. For the five later columns, the
snapshot and one-hour activity matched the exact combined salary and allowance
at 1/76 of the fortnight. Three activities spanning a July change matched
half an hour at each rate with both condition identities. The period and
hourly ledgers are alternative checks on the same allowance. The 74 focused
tests also covered a changed or missing divisor, release identity and annual
capacity. No source candidate was approved for default costing.

## NT nursing pay-point progression

[Clause 23 of the approved agreement](https://ocpe.nt.gov.au/__data/assets/pdf_file/0003/1262595/ntps-nurses-and-midwives-2022-2026-enterprise-agreement.PDF)
uses service at the current pay point for ordinary advancement. It allows
12 months of continuous service or 12 months of broken service within the
preceding 24 months. Part-time and casual progression instead uses 1,976
hours at the current increment and excludes RUSON and RUSOM employees.
The assignment engine can price a declared pay-point change. Deriving its
date requires a verified service or credited-hours history, employment
basis, pay-point identity and applicable higher-duty or withholding decisions.
The 1,976-hour progression threshold is separate from the payroll conversion
divisor and must not populate that field.

The existing advancement resolver applies the later of application receipt
and the day after service completion. Clause 23 ties part-time and casual
advancement to the date the credited-hours threshold is completed. Route
a reviewed threshold date directly into a dated assignment for this path.
The application resolver would shift that date. Retain the approved
classification, prior pay point and evidence horizon with the assignment.

The credited-hours resolver now returns the payroll-local completion date
from reviewed daily credits for one pay point. Eligibility and the choice
of next pay point still require reviewed appointment evidence.

Credited-hours rules now declare eligible employment bases, and history
must identify its basis. A synthetic full-time history is rejected by a
part-time and casual rule. Classification and appointment review still
exclude undergraduate roles and resolve individual eligibility.

## Workbook profile reconciliation

At that checkpoint the profile assigned all 27,929 populated cells to 267 sections.
There were 67 workbook candidate sections, 199 archive candidate sections
and one unresolved physical section, the isolated DSA zero at AK39. The
PSA reference scalar remained unresolved within an archive candidate section.
The empty percentage sheet is retained separately. All 34 workbook tests
passed on the receiving source revision. Candidate section status describes
extraction and classification. Historical provenance and unresolved bounds
still require separate disposition before use as model inputs.

## Legacy JSON input disposition

The three configuration files at receiving revision 4388649 retain the
following candidate lineage. Array indices are zero-based.

| File and JSON path | Successor disposition |
| --- | --- |
| `data/formulas.json` /formulas/0–2 | Retain annual raw cost, Year 0 total and hourly rate as historical calculation definitions with their parameters and dependencies. |
| `data/formulas.json` /outputs/0–2 | Retain direct lower and upper workbook columns and the formula-driven midpoint with its source-column mapping. |
| `data/dsa_scenarios.json` /0–19 | Retain all 20 configured scenarios and ten distinct parameter names, including joint perturbations. Compare archived outputs against their own baselines. |
| `data/psa_scenarios.json` /0–2 | Retain the superannuation, productive-time and development-allowance distributions as exploratory assumptions. They require empirical qualification for scientific use. |

The [input crosswalk](#workbook-input-dispositions) supplies the rows, units and
evidence requirements for individual fields. Source admission remains subject
to the review of the applicable instrument, scope and period.

The 12 midpoint input keys at `/outputs/1/parameter_mapping` link to
`Labour - Prices` across the five jurisdiction blocks:

| Workbook column | Configuration key | Candidate unit |
| --- | --- | --- |
| W | base_salary | AUD/year |
| J | super_rate | fraction |
| M | avg_penalties | fraction |
| N | pub_holiday_penalty | fraction |
| O | private_practice_loading | fraction |
| P | retention_allowance | fraction |
| Q | sick_leave | fraction |
| R | professional_development_allowance | AUD/year |
| S | annual_leave_weeks | weeks/year |
| T | annual_leave_loading | fraction |
| L | productive_time_factor | fraction |
| K | hours_per_week | hours/week |

These units describe the historical workbook inputs. DSA variations and
PSA distribution arguments require their own operation and support
metadata before reuse as successor scenario inputs.

The 20 DSA scenarios contain 21 parameter operations. Seventeen are
relative multipliers applied as baseline times one plus the configured
value. Four are additive deltas, two in weeks per year for annual leave
and two in AUD per year for professional development. Preserve the joint
scenario as one scenario with two operations.

The PSA runner replaces the entire mapped column with one absolute draw
per parameter per iteration. The normal superannuation mean and standard
deviation are fractions. The uniform productive-time endpoints are
fractions with support from 0.95 to 1.05, including values above one.
The triangular development endpoints and mode are AUD per year. These
are exploratory inputs and retain their original support and operations.

An automated snapshot and activity comparison verifies the exact payroll
salary conversion alongside an annual allowance on the paid-hours basis.
All 12 snapshot and capacity tests passed.

A read-only cached-value scan of the five DSA sheets found no literal
Boolean FALSE values. The 17 archived flags are produced by the
comparison against the delivered DSA Values sheet. See the installed
package and DSA validation checkpoints above for the existing replay
evidence. The workbook cache alone cannot verify those outcomes.

## Tasmanian repeat-recall applicability

The [rural recall qualification](../../reviews/workforce-package-qualification-20261202.md#tasmanian-rural-medical-recall)
exercises the agreement's first-call travel cap, rounding and minimum,
its overnight phone fee and the separate repeat-time exclusion. The
worked cases reuse the installed quantity, exclusion and quotation APIs.
A partially eligible repeat's payable quantity and longer-chain treatment
still require the governing interpretation and a worked payroll schedule.

The [30 November coverage review](../../reviews/workforce-costing-scope-20261130.md)
verifies a different Tasmanian call-back rule under S099 cl. 37. The
synthetic case prices one three-hour minimum and 30 minutes of eligible
work after the minimum. The same review records exact calculations for
Queensland Health's published category C allowance example, a Tasmanian
first-full-pay-period trigger and the 2026–27 Payday Super contribution cap.
It records the exclusions and evidence required for the remaining employer
and payroll scopes, including the rural medical repeat-recall rule below.

The [held-source review](../../reviews/nt-tas-held-source-batch-20261107.md)
confirms a payment exclusion for worked and travelling time inside the
earlier recall window. The engine can preserve actual time while
partitioning payable time under a rolling previous-commencement method.
All 15 exclusion tests passed. An accepted release still needs authority
for the reference recall in chains of three or more calls and for the
order of exclusion, rounding and minimum payment.

The three-call regression distinguishes the selected rolling method from
a window anchored at the first recall. Calls starting at minutes 0, 45
and 90 each contain five minutes of work. The rolling method pays only
the first five minutes. A first-call anchor would also allow the third
call. The existing test qualifies the rolling calculation only.

The recall tests also cover grouped minimum windows, dated pricing of
eligible intervals and a standalone quantity method that caps each journey,
rounds the combined duration and then applies a minimum. All 36 recall
tests passed. The standalone method requires positive work and independent
recall eligibility. A fully excluded repeat call cannot be passed through
it to recreate a minimum. A combined Tasmanian rule still needs authority
for whether a partially eligible repeat call attracts any new guarantee
and how capped travel is allocated around the exclusion boundary.

The recall partitioner now supports a separately selected first-commencement
anchor. In the synthetic 0, 45 and 90 minute sequence it admits the first
and third calls and preserves the anchor across batches. Keep one convention
throughout a history. The rule’s treatment of a fully excluded call,
minimum composition and worker applicability still need qualification.

Resumable recall history now records the exclusion method and rejects
resumption with a different method when an anchor exists. Untagged
history with a prior commencement retains the legacy rolling meaning.
All 16 exclusion tests passed.

Recall history now retains the exclusion duration as well as its anchor
method. A resumed batch rejects a different duration. Older histories
without a stored duration use the caller-supplied value until a batch
records it. All 37 recall tests passed.

A synthetic reset test confirms that a new complete observation window
with no prior anchor admits a call that would be excluded under carry-over.
This uses an explicit caller-supplied boundary. Apply a reset only when
its governing rule and boundary are established. For the Tasmanian rural
agreement, qualify the elapsed-hour anchor and how clause 11.2 combines its
exclusion, travel cap, rounding and two-hour minimum. All 17 recall
exclusion tests passed at that checkpoint.
[Three-call source comparison](../../reviews/workforce-costing-scope-20261130.md#remaining-exclusions-from-automatic-costing)

### NSW Health workbook comparison targets

The [restricted budget template review](../../reviews/workforce-budget-template-discovery-20261106.md)
supports comparison cases for these parts of the model:

| HWCC group | Comparison target | Evidence needed for parity |
| --- | --- | --- |
| 02–03 | Classification-to-award lookup and dated rate selection | Governing instrument, grade and year crosswalk, and worked base and rated hours |
| 04 | Contract-period and public-holiday proration | Pay-calendar boundaries, employment type and expected prorated amounts |
| 06 | Contracted-hours and FTE conversion | Configured averaging period, ordinary hours denominator and worked FTE cases |
| 07–08 | Overtime, shift payments and budget loadings | Worked roster crossing thresholds with expected component amounts and payment bases |

Keep HWCC budget phasing, cost-centre enrichment and export orchestration
separate from workforce costing calculations. Group descriptions establish
which cases to compare. Source cells and expected values are required to test
parity. Queensland Health search hits are candidate comparators pending the
source-coverage track's checks.

The historical NSW extraction distinguishes position budget inputs from award
and specialist rate lookups, pay calendar and the formula catalogue. Its
traceability register leaves worked test cases open. Keep exact private source
locators with the restricted evidence. For public parity tests, use synthetic
inputs and independently derived expected results with documented rule bases.

The synthetic repeat-recall boundary case aligns the exclusion cutoff with an
effective-dated rate change. Ten excluded minutes remain in the evidence even
when the release has no payment rate for them. The ten eligible minutes price
at the successor rate, exactly AUD 35/3. All 18 focused exclusion tests passed
on Python 3.15.2. Tasmanian minimum, rounding and crossing-call applicability
still require a dated interpretation or worked payroll evidence.

### WA on-call and recall allocation — 1 December 2026

The [synthetic WA consultant example](../../../docs/exclusive_quotes.md#wa-on-call-and-recall-example)
uses the medical agreement's 2026 senior on-call allowance of AUD 26.02 per
hour and its Consultant Year 1 recall reference of AUD 165 per hour. On the
selected weekday, the 150% recall rate is AUD 247.50 per hour. Three explicit
recall hours followed by one separate on-call hour total AUD 19213/25. Clause
33(1)(c)(iii) excludes the on-call allowance for a period receiving recall
payment; the existing exclusive-quote interface rejects overlapping selections
within the supplied set. The source PDF's SHA-256 is
`1328d12a620336fbe609e67873b80779fc248a4af7c3ed7073b221f7f3649a25`.
The validated selection also replays to that exact total in the installed
Dapane consumer; the consumer does not itself enforce this exclusivity rule.

The roster, appointment, eligibility, complete history and absence of other
payments are synthetic assumptions. The example does not establish an
individual entitlement or a complete payroll cost. Further recall guarantees,
travel, cross-ledger reconciliation and boundary interactions remain open.

### Retained exclusive-quote history — 1 December 2026

An explicit [history extension](../../../docs/exclusive_quotes.md#extend-a-retained-allocation-history)
revalidates a previous result against the same policy and release, then prices
the complete prior and new allocations through the existing exclusive-quote
path. It rejects overlapping resource windows and reused allocation identities
across supplied batches, including overlaps with an earlier batch rather than
only the most recent one. Its total is cumulative. A forged prior ledger or
changed release is rejected.

The caller must supply the complete prior result and coordinate concurrent
writers; the function does not discover omitted histories, lock a shared ledger
or reconcile other payment streams. Source-specific eligibility, rolling caps,
travel and interactions with other conditions require separate evidence.

### WA workplace repeat-recall example — 1 December 2026

The [fictional two-call replay](../../../docs/recall_windows.md#wa-workplace-repeat-recall-example)
uses the existing synthetic Consultant Year 1 weekday quote and the selected
first-commencement window method. Two qualifying workplace calls within three
hours retain 25 minutes of actual work and one three-hour guarantee, priced at
AUD 247.50 per hour for exactly AUD 742.50. Clause 33(2)(d) provides the
selected minimum and addresses a further minimum for a subsequent call;
clause 33(2)(e) separately describes an actual-time-only case.

The appointment, eligibility, complete history, selected contiguous payment
window and rate are assumptions for this example. The replay does not decide
on-call payment during a guarantee or qualify travel, ordinary duty, exact
boundary or three-or-more-call interactions. It does not establish a real
entitlement or the complete WA recall rules.

### Previous-start recall comparison — 1 December 2026

The [separately selected method](../../../docs/recall_windows.md#previous-start-recall-payments)
uses each supplied qualifying start as the reference for the next call. It
requires an explicit complete-history assertion, retains original work and
decisions, and prices disjoint minimum and uncovered actual-work intervals
through the existing effective-dated ledger. It re-derives the plan before
pricing. A call exactly at the minimum boundary starts another minimum under
the selected half-open convention. No legal eligibility, travel, overtime or
on-call interaction is inferred.

In a synthetic WA three-call comparison, calls at 18:00, 20:00 and 22:00
retain 25 worked minutes and produce one 180-minute minimum plus ten later
actual minutes. At the existing AUD 247.50 hourly reference the exact total
is AUD 3135/4. The source-specific treatment of longer chains, exact boundaries
and minimum allocation remains unqualified; this is a selectable calculation,
not an accepted individual entitlement. The earlier first-anchor method and
its two-call replay are unchanged.

Twenty-five focused recall and source-example cases passed on Python 3.15.2,
including an independent small-minute-set comparison, a rate boundary, a
daylight-saving transition and tampered-plan rejection. An offline-built wheel
was installed outside the checkout; its 90 Python modules matched source bytes.
It verified the held agreement hash and reproduced the fictional three-call
result. Dapane independently returned the same exact amount for the selected
19/6 hours; it does not enforce the interval selection.

### Historical sensitivity input links

Each row below joins the archived scenario field to the same parameter key in
`formulas.json` at `/outputs/1/parameter_mapping`. The workbook column and
historical unit are defined in the midpoint mapping above. A dash indicates
that the archived configuration contains no scenario operation for that key.

| Parameter key | DSA operation pointers | PSA distribution pointer |
| --- | --- | --- |
| `base_salary` | — | — |
| `super_rate` | `/0/variations/0`, `/1/variations/0` | `/0/distribution` |
| `avg_penalties` | `/4/variation`, `/5/variation` | — |
| `pub_holiday_penalty` | `/6/variation`, `/7/variation` | — |
| `private_practice_loading` | `/8/variation`, `/9/variation` | — |
| `retention_allowance` | `/10/variation`, `/11/variation` | — |
| `sick_leave` | `/12/variation`, `/13/variation` | — |
| `professional_development_allowance` | `/14/variation`, `/15/variation` | `/2/distribution` |
| `annual_leave_weeks` | `/16/variation`, `/17/variation` | — |
| `annual_leave_loading` | `/18/variation`, `/19/variation` | — |
| `productive_time_factor` | `/0/variations/1`, `/2/variation`, `/3/variation` | `/1/distribution` |
| `hours_per_week` | — | — |

The first DSA scenario retains both operations in their configured order.
These links reconcile all archived scenario fields to workbook input
identities. Linking them to accepted successor conditions still requires a
reviewed condition release and, for PSA, scientific qualification.

### Half-pay leave and replacement exposure

A synthetic case matching the four-week salary exposure and eight-week
absence shape identified in the [S099 review](../../reviews/nt-tas-held-source-batch-20261107.md)
passed through the paid-leave and selected normal-hours pricing paths.
The schedule retains eight weeks of paid absence, four normal-pay
equivalent weeks and an unresolved entitlement debit. All 27 focused
paid-leave tests passed on Python 3.15.2. Use separately declared cover
quantities and confirm the applicable appointment and leave rules before
pricing an actual absence.

The paid-leave planner now rejects an absence when its known unpaid weeks
alone exceed the declared entitlement budget. An unresolved paid debit
still yields an unknown remaining balance for otherwise admissible inputs.
All 28 focused paid-leave tests, Ruff and basedpyright passed.

The paid-leave budget now also checks the minimum debit across its two
supported conventions. A half-pay example with 16 unpaid weeks and 18
normal-pay-equivalent weeks fails with a 33-week budget. With 34 weeks
it remains feasible under one convention, and the selected debit and
remaining balance stay unknown. All 29 focused paid-leave tests passed.

### Archived DSA Values crosswalk

The first jurisdiction and ALL block of the DSA formula sheet (rows 4–38,
excluding separator rows) joins one-to-one to DSA Values rows 4–33 on
jurisdiction and personnel type. All 30 keys are unique in the selected
blocks. Later repeated ALL blocks are outside this join. Position alone
would misalign 25 of the first 30 rows.

The 66 output columns AU:DH map to C:BP in Values. Unit and bound headers
match at all 66 positions. The scenario headers match except for the
Values-only Base Case label. Values contains 1,980 numeric cells across
these keys and columns. This checks alignment of the archived comparison
inputs. It does not reproduce the 17 flagged numeric discrepancies or
establish parity with the current scenario definitions.

Recalculated an isolated copy of the delivered XLSX using the existing
headless LibreOffice route. All 1,980 archived formula outputs matched the
corresponding Values cells at relative and absolute tolerances of 1e-9.
There were no missing or nonnumeric outputs in that block. This qualifies
the historical formula-to-Values crosswalk. The separate 17 flags compare
a different computation against those archived values and retain their
existing disposition.

Replayed the current scenario runner against the archived midpoint columns
using a fresh recalculated workbook copy. All 17 emitted comparisons
retained their false within-cent status. Both leave-loading variants
were skipped under the exact-header rule. This verifies preservation of
the legacy diagnostic alongside the independent 1,980-cell historical
recalculation. It does not qualify archived midpoint comparisons as a
current scenario oracle.

### DSA long and publication layouts

A keyed comparison of the delivered workbook found all 330 annual/hourly
long-form rows and all 330 hourly-only rows match the wide Values sheet
(relative and absolute tolerance 1e-9). The join uses jurisdiction, role
and sensitivity variable. The raw leave-loading header retains its tabs.

The publication numeric block has 300 rows, excluding Base Case. Two
explicit aliases join Hours worked and Superannuation to their longer
Values labels. All 300 midpoints match the hourly long-form archive.
Only five lower and five upper bounds match. Preserve publication bounds
as a separate archive variant until their derivation is verified. The
matching midpoints alone do not establish publication bound parity or
a statistical confidence interval.

The PSA-labelled hourly sheet contains 30 Base Case rows only. Joining
those rows by jurisdiction and role shows a repeated publication pattern:
all 25 jurisdiction rows on each of six axes copy the complete hourly
Base Case triplet numerically. The axes are annual leave, retention,
leave loading, private practice, development allowance and sick leave.
The other four axes do not share that complete-triplet pattern. Across
all 300 publication rows, 155 lower, 250 midpoint and 150 upper cells
match the corresponding hourly Base Case value at tolerance 1e-9.
This establishes repeated value equivalence, while the workbook literals
leave the generating procedure and remaining bounds unresolved.

The packaged candidate profile now describes the publication numeric block
as a distinct historical variant and records the separate bound lineage.
Eight focused workbook profile and archive mapping tests passed.

The publication display crosswalk also reconciles. In an isolated
LibreOffice recalculation, all 300 formula-formatted strings in L2:L301
match the archived strings in R by personnel type, variable and
jurisdiction. The jurisdiction pivot reproduces all 300 sensitivity
strings and 30 additional Base Salary strings. The latter match the
PSA-labelled hourly Base Case triplets formatted to whole dollars.
This verifies the display lineage and explains the pivot-only axis.
The historical display label does not establish statistical coverage.

### Local Conductor reconciliation

The partial-month regression verifies that a February service segment
uses its own rate when the following month posts at a different rate.
The related workbook intake, projection, inaccessibility and vehicle
changes are represented by their integrated implementations. The
reconciliation retains later intake and costing behavior on main.
All 38 focused tests passed on Python 3.15.2.

## Publication bounds and costing replay — 29 November 2026

The [publication bounds command](../../../docs/workbook_publication_dispositions.md)
checks all 900 numeric literals by address on the pinned original workbook.
Exact comparison found 310 sensitivity archive matches and 555 base case
matches, including 250 cells that match both. The other 285 bounds also
differ from the corresponding live DSA results after LibreOffice 26.8.3.1
recalculation. The original calculation for those literals remains open.
The recalculated copy preserved the publication values within
AUD 0.000000000000512 of the original.

The archive diagnostic now recognises the exact leave-loading group at
`BK1`, including its two trailing tabs, and continues to accept the
unadorned label. Both leave-loading variants now appear in the output.
The installed replay recorded 19 archived midpoint differences above a
cent. It reproduced the preceding live DSA and base case files byte for
byte. The fresh live comparison passed all 20 scenarios and 500 state-role
values. An independent check of all 150 primary annual and hourly base
values against the recalculated copy found a maximum absolute difference
below AUD 0.000000001.

The [fortnight case](../../../tests/test_roster_costing.py) uses a hypothetical
full-time Level 1 support-services roster within the July 2025 rate period.
The supplied history and 76-hour threshold leave half an ordinary hour
before the first overtime hour. Workforce's threshold ledger and Dapane's
independently declared segments agree on AUD 38.61 of base pay, AUD 12.87
of overtime premium and AUD 51.48 in total. The price references are
MA000027 clauses 13.1 and 25.1–25.2 and PR786565 part A items 1 and 14.
[Award](https://awards.fairwork.gov.au/MA000027.html) · [2025 determination](https://www.fwc.gov.au/documents/awardsandorders/pdf/pr786565.pdf)

Two further checks used the same installed packages and wage example. The
exclusive quote path returned AUD 38.61 including base pay for one declared
Saturday overtime hour and rejected overlapping weekend and overtime
premiums. Half an hour of declared paid absence retained the salary and
reduced productive time by half an hour. Separately priced replacement cover
added AUD 12.87 and used the full declared half-hour absence balance.

`make all` passed on Python 3.15.2 with 1,092 tests and two optional native
skips. A clean wheel install with Dapane 0.1.0 passed all 24 focused tests,
including the native replay, and reproduced the publication comparison JSON.

## Raw workbook intake and supplement reconciliation — 29 November 2026

The intake regression reproduces an intermediate workbook save using synthetic
files. Validation rules, formula text and cached values now come from the bytes
that supply the catalogue hash. A change still present at the final source check
causes the read to fail.

The pinned workbook matched every registered sheet name, dimension and region.
All 27,929 populated cells across 20 sheets and 94 physical regions were assigned
once to 267 candidate sections. Intake retained the empty percentage sheet,
88 merged ranges, one hyperlink and the sheet-local IDX name. All 9,299 formula
cells had absent caches in the supplied file. The original bytes passed the
before-and-after digest check.

The raw JSON inventory holds all 29 records from the three configuration files
with their original hashes. It covers three formulas, three output definitions,
20 DSA scenarios with 21 operations and three PSA distributions. The [legacy
input disposition](#legacy-json-input-disposition) retains their candidate
uses. Source-backed successor acceptance remains in the later phases.

On Python 3.15.2, `make all` passed with 1,095 tests and four optional
native-consumer skips. Fourteen focused tests passed outside the checkout
against a clean wheel install. That install reproduced the 900-cell publication
comparison JSON byte for byte. An independent decimal parse of the workbook
XML reproduced every equality flag and confirmed 615 matches.

Table 4 of the September 2024 preprint supplement matched all 330 displayed
cost triplets after joining by personnel type, sensitivity variable and
jurisdiction. This includes 30 base-salary triplets. The two available workbook
editions store the publication figures as literals. The 285 unmatched bounds
still require the original workbook or code that generated them.
[Supplement comparison](../../../docs/workbook_publication_dispositions.md#published-supplement-cross-check)

## Executable weighted workbook replay — 30 November 2026

A clean Python 3.15.2 wheel reproduced all ten annual and hourly midpoint
results in the original workbook's weighted sheet using the five recorded
state enrolment counts. The replay binds the base-case output and original
workbook by hash. It retains exact rational calculations and the original
cell addresses, using the documented AUD 0.00000001 comparison tolerance
for the recalculated workbook values.
[Installed weighted replay](../../../docs/workbook_medicare_method_change.md#replay-the-weighted-annual-and-hourly-costs)

The replay also checks the twenty lower and upper cells in the same five
personnel rows. These reproduce the minimum or maximum of five state bounds;
they are not enrolment-weighted estimates or statistical intervals. The ten
midpoint comparisons retain their existing output array, while a separate
bound array records cell addresses and aggregation methods. Overall acceptance
now requires all thirty values to pass the existing comparison tolerance.

## Publication calculation recovered — 30 November 2026

The replay from the original cached DSA inputs reproduces 900 of 900 cells at
`Labour - Prices (DSA, Pub)!D2:F301`, including the 285 bounds that differed
from both earlier comparators. The publication uses the matching salary
endpoint throughout. Superannuation, average penalties, public holiday
penalties and weekly hours also vary their own inputs. The six remaining axes
use the midpoint non-salary inputs. ALL uses its own DSA input row.

All 900 outputs also match the current workbook's 16-significant-digit
serialization. Both inputs are hash-pinned. The private output records the
source cells and the exact comparison for every published result.
[Reproduction command and formula](../../../docs/workbook_publication_dispositions.md#replay-the-recovered-publication-calculation)

## Installed candidate reconciliation — 30 November 2026

The installed Python 3.15.2 wheel reconciled all 27,929 populated cells across
20 sheets, 94 physical regions and 267 candidate sections. Each section fitted
exactly one physical region. Each populated non-header cell carried a semantic
role. The export retained raw and cached scalar types, all 9,299 absent formula
caches, the empty percentage sheet and the two unresolved cell identities.
Readback matched the exported typed cell records and the original workbook hash.
The wheel contains the profile metadata with workbook bytes kept in the retained
evidence location.

All 22 focused catalogue, profile, table, cell disposition and projection tests
passed. The regression also rejects stale empty-sheet and region declarations or
missing column roles. The workbook projection covers Years 0–4, and the default
compatibility projection covers Years 0–5. Each retained its own formula and
units. Later checkpoints add declared condition, gap and capacity-loss links;
other assumption-record links and source-backed acceptance remain open.
[Installed API](../../../docs/workbook_candidate_profile.md)

## Shared source publication cutoff — 30 November 2026

Separately sourced quotations, costing rules and combined availability checks
now reject a known publication after their explicit knowledge cutoff. Reviewed
retrospective authorities also check the asserted first-known date. Unknown
publication dates remain unknown, and the older interface without a knowledge
cutoff does not infer one from work dates. Seven synthetic regression cases
cover rejected and accepted dates; the affected 31-file batch passed 454 tests
on Python 3.15.2. Source applicability and the remaining track phases remain open.

## Candidate-to-workbook lineage — 30 November 2026

The candidate lineage API reconciles declared condition and gap origins against
the workbook input crosswalk, preserving cell state, field role, unit, review
disposition, source identity and workbook, crosswalk and candidate fingerprints.
It reports missing origins and rejects stale or ambiguous links. Eleven focused
tests passed on Python 3.15.2.
An installed wheel linked 50 synthetic candidate and gap records to the 25
lower-salary and 25 midpoint addresses in the retained workbook, including
30 uncached formulas. These links do not establish values or eligibility;
other assumption-record links and source-backed acceptance remain open.

## Workbook capacity-loss lineage — 30 November 2026

An explicit origin record links a capacity loss to one or more reviewed workbook
input cells and preserves the analyst's stated conversion basis. The receipt
binds the scenario, crosswalk and workbook fingerprints and lists losses without
origins. It does not infer or validate conversions or eligibility. The installed
wheel linked 25 synthetic losses to the 25 primary sick-leave cells and retained
one unlinked loss. Those cells have fraction units; the successor losses use
hours. The pre-existing crosswalk fingerprint was unchanged. Nineteen focused
tests passed on Python 3.15.2. Other scenario inputs and source acceptance remain
open.

## ACT payroll arithmetic and source candidates — 30 November 2026

The [nursing agreement, clause 12.3.1](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0007/2548897/ACTPS-Nursing-and-Midwifery-EA-2023-2026.pdf#page=19)
sets fortnightly pay as annual salary multiplied by 12 and divided by 313.
The selected ACT editions for administration, support, medical practitioners
and ambulance contain the same fortnightly formula. Source qualification and
selected salary columns are recorded in the [ACT source review](../../reviews/act-public-sector-source-batch-20261106.md#selected-salary-table-candidates--30-november-2026).

As an arithmetic demonstration, a **synthetic** 76-hour fortnight and the
nursing table's $82,993 annual amount gave an exact snapshot of 995916/313
AUD; a one-hour dynamic activity gave 248979/5947 AUD. The existing rational
payroll divisor 5947/3 reproduced both fractions without rounding. The
employer, date, hours and eligibility in the fixture are synthetic; this is
not an accepted real-world cost or a verified payroll period. Other ordinary
hours require the applicable source basis. Before a real release, establish
appointment, instrument chain, payroll calendar and rounding; preserve any
separate roster, allowance and retrospective rules.

## Source retrieval and frozen knowledge — 30 November 2026

An accepted condition release could previously declare a knowledge cutoff
before its held source was retrieved. An undated release could also be placed
in a history edition before the source capture, and separately sourced overtime,
minimum-engagement, capped-overtime, derived and interaction rules could use a
later capture. The same gap affected ordinary rates combined with a separately
dated availability quote and a retrospective pay-period authority.

The shared source guard now checks retrieval against each explicit release,
history-edition or applicable rule review cutoff. It checks only sources used
by core conditions at the release boundary; rule-only sources are checked when
the rule is used. Retrospective work can still precede source retrieval when
reviewed authority allows it. A retrospective authority's first-known date and
later review cutoff remain distinct. A missing publication date does not become
a guessed date, and an undated legacy release still has no inferred cutoff.
The original publication-date and source-scope checks remain in force.

The focused retrieval, publication, history, retrospective and candidate
selection passed 34 tests. The adjacent assignment, derived-component and
pay-period checks initially passed 45 of 46; the remaining synthetic example
was corrected to record source retrieval in 2024 before its 2024 review, and
its failure-only rerun passed. Older serialized releases with later retrievals
may now be rejected without changing their pin hashes; reconcile their actual
source evidence and review date instead of rewriting history. A frozen history
also checks every verified, in-scope source that a separate rule could select.
Later out-of-scope or unresolved leads remain permitted. The history pin does
not establish when a separately supplied rule definition was reviewed; retain
that decision evidence and use an explicit release cutoff for combined
calculations. Four targeted history cases and the existing history regression
selection passed.

## Sensitivity baseline reconciliation — 1 December 2026

The [address-level audit](../../../docs/workbook_publication_dispositions.md#compare-the-sensitivity-baselines)
compares the 25 primary and DSA midpoint input rows without filling missing
formula caches. Of 300 pairs, 231 match, 43 differ and 26 are unavailable in
the pinned edition. The differences cover 25 superannuation, 13 weekly-hours
and five private-practice inputs. The earlier cached edition preserves the
same 600 raw input addresses and makes the 26 unavailable pairs equal; it does
not supply caches to the pinned edition.

Each of the ten archived sensitivity midpoint columns equals the archived
base midpoint for all 25 jurisdiction-role rows, but differs for the five
`ALL` rows. The corresponding DSA `ALL` base formulas average state costs;
the sensitivity midpoint formulas calculate from the `ALL` row's inputs.
The earlier cached edition's 55 results agree with the pinned archive literals
within AUD 0.00000000003. The audit retains both formula addresses and the
archive cells without claiming a historical copy operation. The existing
archive diagnostic and flags remain intact. Its
configured-scenario versus stored-midpoint comparison is distinguished from
the separate recalculated scenario parity report. The two affected test files
passed 15 tests on Python 3.15.2, including missing-cache and Excel-error cases.
An installed wheel reproduced the address-level audit outside the checkout.
This does not establish historical copy operations, source applicability or
scientific acceptance.

### ANU salary and pay-period reference — 2 December 2026

The held ANU agreement Schedule 3.1 lists AUD 124,392 per full-time-equivalent
annum for ANUO8 step 1 in the 18 June 2026 column. The linked psychologist
advertisement specifies 0.2 FTE and a two-step range; no employee, individual
step or actual employment duration is established. The synthetic
[unit-quote release](../../../examples/dapane/anu-psychology-synthetic-reference.json),
[snapshot request](../../../examples/dapane/anu-psychology-synthetic-request.json)
and [dated-event request](../../../examples/dapane/anu-psychology-synthetic-events.json)
price an explicit assumed 0.2 annual unit at AUD 24,878.40. The event request
uses two explicitly allocated quantities. Neither example calculates a roster,
actual salary, cash payment or superannuation. The quote's
two-day validity is a fixture boundary, not a legal expiry. Clause 22.3's
first-full-pay-period rule is tested using supplied fictional calendars; the
real employer's period remains unknown. The advertised 17.5% superannuation
and the retained agreement's 17% remain separate until applicable terms and
contribution basis are verified.

A source-distribution inspection also found that the generated archive includes
source-review tests but omits their review metadata, example files and test
helpers. The installed wheel can be exercised with separately supplied inputs;
this source-review packaging gap is addressed in the following checkpoint.

The source and portfolio checks passed 41 focused tests on Python 3.15.2;
Ruff and focused strict type checking passed. Both synthetic requests were run
through an isolated installed wheel with copied inputs outside the checkout
and returned the exact fraction 124392/5. Both archives contained the Apache
license and no workbook. The wheel SHA-256 is
`6273ecfebb340f79afbd02efdb489058bc8e7d580857d6ed717674bbcbe7bce4`;
this is a bounded example, not final phase qualification.

### Source distribution correction — 2 December 2026

The source archive now includes the public source-review metadata, synthetic
Dapane examples and Python test helpers required by the source-review subset.
It excludes the original workbook. Seven focused source and portfolio checks
passed from an extracted archive using Python 3.15.2; the imported package was
verified to come from that extracted tree. The CI workflow now repeats this
bounded archive check and runs the two synthetic requests with an installed
wheel. The full workbook suite still requires the original workbook and its
existing qualification; the source-review subset does not close Phase 7.


### Source-linked assistant floor scenario — 2 December 2026

The South Australian agreement's approval undertaking identifies an AHA2.3
salary floor for a subset of allied-health assistants. The new highest-quote
CLI mode delegates to the existing same-unit comparison and requires explicit
eligibility, a reviewed comparison and a scoped release. The accompanying
synthetic release assumes an eligible AHA1.1 assignment and compares the
1 May 2026 schedule amounts of AUD 52,382 and 67,979; 0.2 annual-equivalent
units select the latter once for the exact result `67979/5` AUD. The fixture
horizon, employment, equivalence and quantity are assumptions. In particular,
the exposure window does not derive annual duration. This is not an accepted
worker rate, comprehensive award implementation or completion of phases 2–7.

The focused interface, comparison, source and portfolio checks passed after
correcting the overlapping-scope count. Fourteen source and example checks then
passed from an extracted source archive, with the import verified in that tree.
The installed wheel ran the snapshot, event and highest CLI examples outside the
checkout; the latter preserved the exact selected fraction. Both artifact steps
used Python 3.15.2. The wheel SHA-256 was
`dd0cda76dac303fa2db3450181a46802dabdba72a6e88a308b08e81a02dad074`;
the source archive SHA-256 was
`85a07eb5df3ac4559f27f1fec6abedf8b018792814291da0c4af2cf440bfa94d`.
These checks do not qualify the full workbook or whole workforce track.

### Independently sourced payroll divisor — 2 December 2026

The salary condition can retain separate reviewed citations for each source
used to establish an exact payroll divisor. Each source is checked for its
own scope, hash and knowledge dates, with separately supplied retrospective
authority if applicable. The existing source-less divisor representation and
release fingerprint remain unchanged. Validation checks the supplied
provenance; it does not interpret an award or derive an employee's eligibility.

The synthetic NSW dental release links the published salary, dental weekly-rate
definition and professional conditions as separate sources. It represents
`52.17857 * 38` exactly as `99139283/50000`. The permanent part-time hourly
clause also specifies a three-hour minimum for each start; the activity method
prices supplied task time and does not apply that rule. The fixture's full-time
equivalent capacity, appointment and pay-period commencement are assumptions.
Forty-six focused condition, history, overtime, capacity and example tests
passed on Python 3.15.2. This is one bounded source-backed example, not
completion of phases 2–7 or a real employee's entitlement.

### NSW dental minimum engagement — 2 December 2026

The [v2 CLI example](../../../docs/costing_v2_foundation.md#explicit-minimum-engagement)
now uses the existing minimum engagement method on one fictional eligible
permanent part-time start. It reuses the qualified salary and divisor above
and cites the professional conditions award for the separate three-hour rule.
The receipt records one worked hour, two additional guaranteed salary hours
and the exact total `16718850000/99139283` AUD, with request, release and
rule-source provenance. Eligibility and the pay period are fixture assumptions.
Sixteen focused CLI and minimum rule checks passed on Python 3.15.2, including
rejection of a mismatched rule-source hash before writing a receipt.

### Knowledge-dated costing CLI — 2 December 2026

The [v2 CLI](../../../docs/condition_release_history.md#select-or-replay-an-edition-from-the-cli)
now uses the existing condition history to select a release at a supplied
knowledge date or replay a saved release pin. Both choices run through the
same existing single-release calculation. The result retains the exact
submitted history fingerprint and selected pin. The selected edition keeps
its own source and workbook lineage.

In the fictional correction, two hours of February work give AUD 100 as
known in March, then AUD 110 as known from June. The original pin reproduces
the AUD 100 receipt after the correction is appended. Nineteen focused
history, CLI and minimum-engagement checks passed on Python 3.15.2. The
checks include rejection of altered edition content and invalid history
options before an output file is created.

### Hourly on-call and paid recall — 2 December 2026

The [paired allocation](../../../docs/exclusive_quotes.md#price-an-hourly-roster-around-paid-recall)
subtracts explicitly paid recall time from one reviewed hourly on-call
roster. It reuses the existing interval subtraction from recall planning
and sends the resulting disjoint windows to the exact quotation ledger.
The result preserves the original roster and the submitted paid recall
periods, including parts outside the roster.

For the held WA clause 33(1)(c)(iii) example, a fictional four-hour roster
around the supplied three-hour paid window leaves one hour of on-call pay.
The exact total is AUD `19213/25`. Eligibility, complete history and the
windows of paid recall come from the reviewed case. Sixty-seven focused
tests passed on Python 3.15.2, with one optional installed Dapane test
skipped in that environment. The checks cover complete exclusion, a
boundary overlap, incorrect hours and overlapping recall entries.

### ACT nursing mixed recall and standby — 3 December 2026

The [ACT worked example](../../../docs/recall_windows.md#act-nursing-workplace-and-remote-recall)
uses the existing first-anchored planner with three hours for a workplace
recall and one hour for a remote recall. Each new window uses the duration
of the recall that opens it. One test exercises both orders of overlap
through the effective-dated pricing entry point and rejects incomplete,
extra and nonpositive durations. The same API still accepts a shared
duration for all events.

Twelve focused source and recall tests passed on Python 3.15.2. An
offline-built wheel ran outside the checkout against the held agreement
hash and the new salary candidates. For the declared Sunday case it retained
one hour worked, four hours of paid recall and three hours of standby.
The static and dynamic condition calculations agreed exactly for both
the on-call and close-call scenarios. The result applies to the declared
appointment and complete event history in the worked example.

### ACT medical caregiver leave — 3 December 2026

The February 2026 variation applies the corrected 18-week combined cap
from 12 November 2025. In the fictional approved Registrar 1 case, two
full-pay-equivalent weeks of earlier paid bonding and personal leave
leave 16 available. Supply 16 as the reviewed balance for both
`full_pay_weeks` and `entitlement_budget_weeks` to `build_paid_leave`.
Use the full-pay-equivalent debit basis and the half-pay mode with a
32-week paid absence limit for this case. Leave accrual unquantified.
[Variation, paragraphs 3–8 and clauses 95.18, 95.25 and 96.3](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0006/2979537/ACT-Public-Sector-Medical-Practitioners-Determination-2023-2026-Variation.pdf#page=1)

The assessed absence covers 29 January to 26 February 2026, exclusive,
as known on 3 December 2026. The original salary candidate is AUD 125,473
per year, using 4 December 2025 as the reviewed first full pay period in
this example. Four paid weeks at half pay consume two weeks of normal-pay
exposure and leave 14 weeks available. For each schedule row, submit the
full-pay-equivalent weeks times `6/313` as the annual quantity to the
[unit quote CLI](../../../docs/unit_quote_cli.md). Clause 29.4.1 gives
`12/313` for one normal-pay fortnight. The installed static snapshot and
the dated rows split on 12 February both cost exactly AUD `1505676/313`.
The correction fails the source approval check at the earlier 29 January
knowledge date. Eligibility, approval, stable full-time hours and prior
paid leave are case inputs. This values salary exposure before payroll
rounding.
[Original salary and fortnight basis](https://www.fwc.gov.au/documents/agreements/approved/ag531082.pdf#page=36)

### ACT registered role fortnightly salary — 3 December 2026

The five [registered ACT role schedules](../workforce-source-coverage_20261106/plan.md#registered-act-role-wages--3-december-2026)
use clause C3.3.1 to price an ordinary fortnight as `12/313` of the annual
salary. Supply this exact quantity to the existing
[unit quote CLI](../../../docs/unit_quote_cli.md) for the selected annual base.

In a fictional reviewed Ambulance Paramedic 1 appointment on the 44-hour
roster, the first December 2025 salary row is AUD 91,571 per year. For the
declared 4–18 December fortnight, exclusive of 18 December, the installed
snapshot and two dated weekly entries both gave AUD `1098852/313`. Each
dated entry supplied `6/313` of the annual base. The cited table gives
roster penalties and overtime as separate amounts. The result values
the base salary alone before payroll rounding. The roster, appointment
and first full pay period are inputs to this example.
[Fortnight basis, clause C3.3.1](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0011/2410121/ACT-Public-Sector-Ambulance-Service-Enterprise-Agreement-2023-2026.pdf#page=46)
· [44-hour roster table](https://www.cmtedd.act.gov.au/__data/assets/pdf_file/0011/2410121/ACT-Public-Sector-Ambulance-Service-Enterprise-Agreement-2023-2026.pdf#page=199)

### Tasmanian December 2026 allied-health salary replay — 3 December 2026

The installed first-full-period selector applied the filed 1 December
2026 trigger to a declared Hobart payroll calendar and chose the
3 December boundary. The fictional full-time Schedule 1 day-worker
case uses the AHPA final base salary of AUD 75,063 from the
[shared wage candidates](../workforce-source-coverage_20261106/plan.md#tasmanian-nursing-and-allied-health-wages--3-december-2026).
The 38-hour ordinary week in clause 18.1 and the declared nominal
52-week year give 1,976 hours. The installed v2 CLI priced two hours
both as a snapshot and as one dated activity at exactly AUD
`75063/988`. The calculation is base salary exposure before
rounding, with the appointment, eligible work and pay calendar
supplied by the scenario.
[Schedule 5 Table 1](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855133/Allied-Health-Professionals-Public-Sector-Union-Wages-Agreement-2025.pdf#page=100)
· [Ordinary hours clause](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855133/Allied-Health-Professionals-Public-Sector-Union-Wages-Agreement-2025.pdf#page=12)

### Tasmanian ambulance fortnightly salary — 3 December 2026

The [same wage export](../workforce-source-coverage_20261106/plan.md#tasmanian-ambulance-wages--3-december-2026)
supplies AUD 108,766 annual salary for revised Intensive Care Paramedic 01.
The installed first-full-pay-period selector chose 3 December 2026 for a
declared full-time appointment with fortnight boundaries on 19 November,
3 December and 17 December. Part II clause 2(a) divides annual salary by
the 261 weekdays in the 2026–27 financial year and multiplies by ten.
The installed unit quote CLI gave exactly AUD `1087660/261` for a single
snapshot and the same total for two dated five-weekday quantities, each
AUD `543830/261`. This is regular base salary exposure before rounding.
Confirm actual appointment, roster, payroll calendar and any additional
pay components for use beyond this example.
[Award, normal fortnightly salary](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/929248/T15375-No-4-of-2026-Consolidated-Ambulance-Tasmania-Award-S004.pdf#page=15)

### NT administrative fortnightly salary — 3 December 2026

The [held public wage export](../workforce-source-coverage_20261106/plan.md#held-public-wage-schedules--3-december-2026)
supplies AUD 70,839 annual salary for the first AO3 row. For a fictional
full-time appointment the installed period selector applied the clause
35.3(b) trigger of 10 August 2026 to a declared 30 July, 13 August and
27 August payroll calendar. It chose 13 August, the date of that salary
column. Clause 35.5 gives a regular fortnight's salary as `12/313` of
the annual amount. One snapshot and two dated `6/313` quantities both
returned the exact base salary total of AUD `850068/313` in the installed
unit quote CLI. The calculation uses a declared appointment and payroll
calendar and values base salary before rounding.
[NT general agreement, Schedule 11 Part A](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=236)

### Queensland dental casual weekend award floor — 3 December 2026

The [held award export](../workforce-source-coverage_20261106/plan.md#recovered-sources-and-queensland-award-minimums--3-december-2026)
supplies the AUD 4,990 fortnightly minimum for Dentist L1 point 1. The
fictional award-floor case supplies two ordinary engagements on 5 and
6 December 2026. Clause 8.3(c) uses one seventy-sixth of the fortnightly
rate per ordinary hour. Clause 8.3(d) gives a two-hour minimum for each
casual engagement. Clauses 8.3(f) and (g) specify different weekend bases.
[Casual provisions, PDF p. 10](https://www.qirc.qld.gov.au/sites/default/files/2026-09/health_practitioners_010926.pdf#page=10)

| Engagement | Worked and paid hours | Multiplier | Exact AUD |
| --- | --- | --- | ---: |
| Saturday | 1.5 worked, 2 paid | `(1 + 0.25) × 1.5` | `37425/152` |
| Sunday | 3 worked and paid | `2`, with the Sunday casual loading excluded under clause 8.3(f) | `7485/19` |

The installed unit quote CLI prices the reviewed fractions `15/304` and
`3/38` of the cited fortnightly amount. The snapshot and two dated
quantities both total exactly AUD `97305/152` before payroll rounding.
Use the applicable award and agreement precedence, appointment and actual
worked intervals when reviewing a real case.

### Queensland Health support wage import and CPI difference — 3 December 2026

The existing successor-bundle CLI loaded all 339 exact rates from the
[packaged candidate batch](../../reviews/workforce-qld-support-wage-source-rates.json).
It preserved the workbook lineage fingerprint
`b77dcf75d3ee61842cd2febe40550912c5a80e948938ac55c9313ac8fe55b95b`.
The selected data fingerprint is
`b0bdf95e37e39b9bab487161ac5ef3c39a7f8d45a041f144bc63302d0a6603a0`.
The archive carried the JSON and source register. The 102 installed Python
source files matched the archive byte for byte. The exporter ran outside
the checkout using Python 3.15.2.

The existing settlement calculation compared the published AUD 2,719.40
with a fictional credit of AUD 2,706.30 for one HWF1.3 fortnight. Its exact
signed difference was AUD `131/10`. The example declares the covered
appointment and eligibility. Actual crystallisation and credit, pay-period
boundaries, applicable awards and payment evidence require case inputs.
[HWF source reconciliation](../workforce-source-coverage_20261106/plan.md#queensland-health-support-wage-schedules--3-december-2026)

The two affected test files passed 13 tests. Ruff and basedpyright passed
on both files.

### Queensland operational floor selection — 3 December 2026

The installed successor exporter read the
[67 parent-award values](../workforce-source-coverage_20261106/plan.md#queensland-operational-award-floors--3-december-2026)
from the new source archive and preserved every field. The installed Python
3.15.2 wheel matched all 102 archived module files byte for byte. The
candidate data fingerprint is
`766198e8fd8578ab79a2ca0d20752047f773793770fd421d9a60d9278ebe75d7`.
Its workbook lineage fingerprint is
`b77dcf75d3ee61842cd2febe40550912c5a80e948938ac55c9313ac8fe55b95b`.

The existing unit quote CLI applied the EB12 clause 2.2.4 maximum to three
fictional, separately scoped one-fortnight exposures. Each case used the
quoted amounts and declared comparable appointment and payroll basis. The
certified Schedule 1 comparison exercises the award-winning path before
the employer's published adjustments. The published comparison runs use
the employer page's observed rates.

| Operational case | Award AUD | Comparator AUD | Selected AUD |
| --- | ---: | ---: | ---: |
| Public service Level 4 point 2, certified base comparison | 3,059.00 | 3,030.50 | 3,059.00 |
| Public service Level 4 point 2, published amount | 3,059.00 | 3,059.00 | 3,059.00 |
| Hospital and Health Service Level 2 point 1, published amount | 2,497.00 | 2,519.00 | 2,519.00 |

The tied case retained both source quotes and one payable row. The scope
and corresponding level and pay point remain declared case inputs, including
the separate EB12 experience increment eligibility. Fourteen affected
source tests and focused Ruff and basedpyright checks passed.
[EB12 clause 2.2.4 and Schedule 1](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb157.pdf#page=55)

### Queensland EB12 experience increment — 3 December 2026

The installed unit-quote CLI selects the ordinary or 4E pay point for
each reviewed OO2 and OO3 quantity. One rule models the full-time and
part-time threshold and the three casual thresholds. The caller supplies
reviewed continuity after the EB12 contract-break and public-holiday
qualification, the applicable wage quote and the valuation date. All
pricing uses the existing exact unit-quote engine.
[EB12 clause 13.1, PDF p. 47](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb157.pdf#page=47)
· [CLI inputs](../../../docs/unit_quote_cli.md#queensland-eb12-experience-increment)

A clean wheel on Python 3.15.2 used the held agreement and the exact
published September 2026 amounts. Each fictional case priced two
explicit half-fortnight equivalents and selected the ordinary point
followed by 4E.

| Operational stream | Level | Reviewed work pattern | Exact AUD |
| --- | ---: | --- | ---: |
| Queensland Public Service | 2 | Full-time | `53963/20` |
| Queensland Public Service | 3 | Casual | `28691/10` |
| Hospital and Health Service | 2 | Part-time | `5425/2` |
| Hospital and Health Service | 3 | Casual | `14492/5` |

Forty focused checks passed, covering the boundary of each threshold,
an unavailable applicable quote, incomplete history, evidence dates and
source admission. The installed wheel matched all 102 source module
files. The two original snapshot and events fixtures produced
byte-identical installed outputs.

### Northern Territory medical salary transitions — 3 December 2026

The installed successor exporter preserved all 147
[NT medical salary records](../workforce-source-coverage_20261106/plan.md#northern-territory-medical-salary-spine--3-december-2026)
and their linked ordinary-hours reference. All 124 successive salary
figures also matched the clause 21.1 increments rounded to whole dollars
from the respective preceding printed figures. The export uses the actual
Schedule 1.1 amounts, including the transition-dependent groupings.
The data fingerprint is
`9bc87b37fb5d730c0c37c857fb47173bd3d3660aa69cf91fb246763cd02732ff`.

The installed first-full-pay-period selector used an explicitly declared
fictional fortnightly calendar. The existing unit-quote CLI priced each
comparable normal MO1 fortnight at `12/313` of the annual amount. The
March 2026 salary was valued after agreement commencement. The three later
salary changes took effect at the resolved period starts.

| Valuation date | Annual salary AUD | Exact fortnight AUD |
| --- | ---: | ---: |
| 31 December 2026 | 92,584 | `1111008/313` |
| 14 January 2027 | 95,084 | `1141008/313` |
| 13 January 2028 | 97,937 | `1175244/313` |
| 11 January 2029 | 100,875 | `1210500/313` |

The 102 installed Python files matched the source archive byte for byte.
Fifteen focused source and successor checks passed on Python 3.15.2, along
with Ruff and basedpyright. Actual payroll requires the approved
appointment, work pattern, dates and treatment of later changes.
[NT medical agreement, fortnight formula, PDF p. 32](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=32)

### Northern Territory medical allowance candidate — 3 December 2026

The successor export accepts the three
[Schedule 1.2 allowance grids](../workforce-source-coverage_20261106/plan.md#northern-territory-medical-allowance-schedules--3-december-2026)
through the existing candidate command. It verifies the source hash and the
shape of the date grids, retains unresolved rate references and hashes the
input bytes. Published Schedule 1.1 candidates keep their previous format and
input bytes. An allowance candidate can accompany the salary candidate.

Use the existing first-full-pay-period selector and exact unit pricing for
reviewed exposures. Clause 21.9 uses 12/313 of the applicable annual rate
for a full fortnight of qualifying income-related allowance. Clause 32.5
pays the reviewed retention lump sum on qualifying completion. Clause 51.9(c)
uses the applicable rate once for the directed restrictive duty period.
Appointment eligibility, the twelve-month transition, correctional service
and leave exclusions require the applicable facts and clause review.

Thirty-two focused source, candidate and successor checks passed on Python
3.15.2. Ruff and basedpyright passed on the affected code.

The installed Python 3.15.2 wheel exported all 163 allowance amounts and
147 salary records from the inspected source archive. The prior salary-only
candidate reproduced byte for byte with its original archive and inputs.
The new candidate data SHA-256 is
`0c5699a45adff3f166aa28ec8b5f1a5580bab78cab6c57c037e14d52f7dec020`.

The existing pricing CLI reproduced seven exact amounts for fictional
level 1 exposures. It used a declared Darwin calendar to resolve the first
full pay period after 1 January 2027 to **14 January 2027**.

| Fictional exposure | Exact AUD |
| --- | ---: |
| Attraction allowance for one eligible fortnight | `182844/313` |
| Earned retention lump sum | `22852` |
| Combined allowance for one eligible fortnight | `457068/313` |
| Telephone advice night duty | `195` |
| Telephone advice day/night duty | `235` |
| Combined allowance for the fortnight before the rate change | `457068/313` |
| Combined allowance at the resolved new rate | `469404/313` |

### NT determination meal and on-call units — 3 December 2026

The successor exporter can bind the
[reissued determination](../workforce-source-coverage_20261106/plan.md#nt-commissioner-determination-1-of-2026--3-december-2026)
as an allowance candidate. Meal breaks and hourly on-call quantities use the
existing exact unit pricer. The published restrictive-duty amount retains
the predecessor agreement scope, and the successor applicability follow-up
travels with the candidate. Quote selection requires the reviewed duty,
appointment, dates and any authorised agency rate. The existing retrospective
settlement method uses the January–April transition and matched paid credits.

The installed Python 3.15.2 wheel preserved both published figures and the
scope follow-up from the inspected archive. The earlier Schedule 1.2 export
reproduced byte for byte from its prior archive. The new data fingerprint is
`97ed139e97df7cc50b23491a5e6f85fc5ca74b117ebdd9e1c6d1c805851fb6f3`.

One reviewed fictional successor meal occasion priced at AUD 27.00. A
fictional 3.5-hour First Roster exposure under the predecessor agreement
priced at exact AUD 17.57. Quote validation rejected selecting that
predecessor quote on 20 October 2026. The installed retrospective method
returned AUD 2.57 from the two fictional credits and rejected transitional
work dated 9 April. Eighteen affected tests passed alongside Ruff and strict
basedpyright.

### NT medical rural retention transition — 3 December 2026

The existing units CLI now accepts the `nt_rural_retention` request for a
reviewed appointment, credited service history and one declared fortnight.
For ordinary cases it checks the twelve-month anniversary. For clause 32.9
it uses the reviewed protected due date. It prices attraction before that
date, the combined allowance from that date and one reviewed lump-sum
decision in the due fortnight.

Clause 31 and 32.10 correctional service counts toward the milestone.
Correctional duty replaces the recurring rural amount with the applicable
clause 31 amount when the full role is eligible. Other correctional duty and
study or sabbatical leave away from a qualifying location produce excluded
portions. The lump-sum decision retains the reviewed nominal share and
subtracts the separately reviewed correctional exclusion. Provide the
approved share inputs when allocating contracted hours or mixed duties.

The normal fortnight quantity is 12/313 of the annual rate times the
reviewed full-time-fortnight share. Each paid portion requires a quote from
the reviewed Schedule 1.2 edition covering its whole interval. Regional portions split at the switch date,
and portions at a new effective rate use that rate's quote. Source scope
and knowledge remain bound to the accepted release.

The fictional protected case credits 365 service days including five
correctional days. Its exact amounts are AUD 182844/2191 attraction,
2020470/2191 correctional, 228534/313 combined and 1645344/73 retention
after the reviewed correctional exclusion. The later fortnight produces
only the combined allowance. Thirty-two focused tests passed on Python 3.15.2.
The installed wheel reproduced the transition output byte for byte.
[NT medical agreement, PDF pp. 42–44](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=42)

### NT specialist workplace callbacks — 3 December 2026

The existing units CLI accepts a reviewed First Roster attendance series
and the approved hourly quotes from the
[callback candidate](../workforce-source-coverage_20261106/plan.md#nt-specialist-fixed-hourly-callbacks--3-december-2026).
The calculator splits actual time and hypothetical intervening time at
Darwin midnight. It applies the weekday, weekend and declared public-holiday
multipliers to the same source-bound hourly quote. For a required attendance
it takes one three-hour minimum at the higher applicable rate when the
attendance spans days.

The reviewed continuous-attendance comparator controls whether the
counterfactual uses continuous time alone or retains one applicable minimum.
The ledger prices the caps for each contiguous set of attendances and
limits the extra payment while preserving actual work. Retain the roster,
appointment, holiday and comparator evidence with the request.

In a fictional SMO2.1 case, a 30-minute Friday and 30-minute Saturday split
priced actual work at exact AUD 257.25 and the minimum at AUD 882. The
three-attendance case produced raw exact AUD 937.125 when the approved
comparator was actual continuous time and AUD 1,212.75 when it retained one
minimum. A weekend date declared a public holiday in a separate fictional
case produced one AUD 1,102.50 minimum for required attendance with zero
actual work. Forty-one focused tests passed on Python 3.15.2.
[NT medical agreement, PDF pp. 62–63](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=62)

The installed Python 3.15.2 wheel reproduced the midnight result byte for
byte. The successor bundle from the inspected archive matched all 45
printed amounts, enforced the hourly unit and recorded data SHA-256
`2646e2f96a31f66bdf12673445edfcd8f44cad7936e42632a1c66ca569002113`.

### NT salary-based overtime — 3 December 2026

Clause 48.15 values the annual salary at `6 / (313 × 38)` per hour.
The existing units CLI takes the accepted Schedule 1.1 quote and explicit
annual salary additions qualified under clause 48.6. The same Darwin
midnight split, date penalties and continuous-attendance caps price the
annual wage and fixed specialist callback paths. The caller supplies each
attendance's authorised category. Continuous overtime has no floor,
separate overtime has one four-hour floor, and qualifying restrictive-duty
attendance has one three-hour floor. Approved training has its single-time
basis. Mixed minimums use the declared comparator and retain each cap.

The held Schedule 1.1 source and the actual first full pay period support
the wage cutover. Workplace attendance and the separate standby payment
require their own eligibility evidence. Further cases include the clause
52 emergency travel and separate two-hour guarantee, the Immediate Roster
standby exclusions and the current First Roster standby amount.
[NT medical agreement, PDF pp. 61–63 and 68](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=61)
· [CLI request](../../../docs/unit_quote_cli.md#nt-medical-salary-based-overtime)

Sixty-six focused tests passed on Python 3.15.2. The installed wheel
reproduced the exact midnight case from the checkout. For the published
MO1 salary and fictional approved annual addition, the actual hour cost
`1004997/11894` AUD and the four-hour Saturday minimum cost
`2297136/5947` AUD. The cutover case used the published `92584` and
`95084` AUD annual salaries at the fictional January pay-period boundary.
Seven earlier CLI modes matched the prior wheel byte for byte. All 104
installed Python modules matched the source and both package archives.

### NT Immediate Roster standby and emergency duty — 3 December 2026

Clause 51.10(c) excludes Immediate Roster time that attracts another
payment. The calculator subtracts overlapping and partly outside payment
intervals once, then values the remaining eligible time under clauses
51.9(a) and 51.10(d). It uses the shared Darwin date split and a factor of
21% on the approved hourly salary and qualifying higher duties. A fully
covered standby period returns an explicit zero.

Clause 52 includes necessary travel to and from the emergency and uses
double time for actual eligible hours. The result keeps those periods
and the two-hour minimum as separate ledgers. The assessed local date of
the minimum is explicit when a case crosses a resolved salary change.
The caller qualifies the unexpected off-roster call, restriction status
and original shift start. The First Roster standby rate still requires
successor-specific authority.

Seventy-one focused checks passed on Python 3.15.2. In the fictional
pay-period change cases, the two eligible standby hours cost
`6148107/297350` AUD. The emergency's actual work and travel cost
`29566/313` AUD and its separate minimum gave `1141008/5947` AUD payable.
The installed console reproduced both new results byte for byte and
matched the prior wheel for the specialist callback and salary-based
overtime examples. All 104 installed Python modules matched the checkout
and both package archives.
[NT medical agreement, PDF pp. 66–68](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=66)
· [CLI inputs](../../../docs/unit_quote_cli.md#nt-immediate-roster-standby-and-emergency-duty)

### NT rural rate correction from the signed undertaking — 3 December 2026

The corrected rate selection follows the signed undertaking and uses the
stated effective dates. In a declared fictional Darwin calendar, the
first full pay periods began on 13 January 2028 and 11 January 2029.
The installed unit-quote CLI applied `12/313` to the corrected level 1
combined amounts of AUD 40,290 and AUD 41,499. The respective full
fortnight costs were exactly `483480/313` AUD and `497988/313` AUD.
[Source and installed evidence](../workforce-source-coverage_20261106/plan.md#signed-nt-medical-allowance-undertaking--3-december-2026)

### NT remote-community excess travel cash — 3 December 2026

The units CLI uses the approved cash alternative in clause 53.2 when the
reviewed claim cannot access time off in lieu. The input separates time on
duty spent travelling, excess time outside ordinary duty, and any excess
time that already attracted another payment. The reviewed pay period
supplies inclusive starts and exclusive ends.

The calculation evaluates the 30-minute daily and 2.5-hour period
thresholds on time on duty in travel. It prices the uncompensated excess
up to five hours per eligible day at the dated single-time salary rate.
The ledger retains the original quantities and the assessed cash hours.
[NT medical agreement, PDF pp. 68–69](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1648367/medical-officers-ntps-2026-2029-enterprise-agreement.pdf#page=68)
· [CLI input and output](../../../docs/unit_quote_cli.md#nt-remote-community-excess-travel-cash)

Forty-five focused checks passed on Python 3.15.2. In the fictional
pay period starting 14 January 2027, 9.75 recorded travel hours gave
6.25 payable hours after the daily threshold, cap and paid-time
exclusion. At the published MO1 annual salary of AUD 95,084, the
installed console returned exact AUD `1782825/5947`. The same console
matched the prior wheel byte for byte for the other four NT modes.
All 104 installed runtime modules matched the inspected archives.

### Historical retrospective review after supersession — 4 December 2026

The first-full-pay-period resolver, condition and payroll-divisor references,
and derived rules now separate a source's operative scope at its reviewed
retrospective authority date from the later knowledge cutoff. A historical
instrument may have ended before the review. Each source still needs verified
scope and a matching hash, any recorded publication by the authority date,
retrieval by the cutoff and a reviewed interval covering earlier entitlement
dates. Dates at or after the authority date retain ordinary source coverage.
The caller must review later variations and the actual appointment; the
calculation does not establish legal effect or payment timing.

Fifty-one focused pay-period, condition, divisor, derived-rule, publication
and retrieval checks passed on Python 3.15.2. A separately installed wheel
resolved a fictional June 2023 period at a December 2026 review and rejected
late retrieval, wrong hash or scope, an uncovered retrospective date and work
after expiry. With separately reviewed historical salary, divisor and derived
sources, its static and dynamic calculations both returned exact AUD 105.
The three changed installed modules matched the wheel and checkout; the wheel
SHA-256 is `ff514fcaf8969b86ee951c48c5db8c91add2d873d462a545520887264014e934`.

### Checked on-call major-portion dates — 4 December 2026

The grouped started-unit calculator now checks the selected local date for a
continuous reviewed period when one date contains strictly more than half of
its elapsed exposure. It retains exact microseconds by date and delegates unit
rounding and source-qualified pricing to the existing calculator. Ties, gaps
and periods without a strict majority fail for separate review. The caller
still selects the quote, holiday/non-rostered category, grouping and applicable
appointment; no recall or salary interaction is inferred.

The held Nurses Award edition matched SHA-256
`7f8a0c3732106698bdb60d7f0586c71396d135c8ffc90a00c3f487f6100cc18f`.
Clause 17.2(a) specifies the major-portion day and a 24-hour or part-period
amount. For a fictional eligible Friday 22:00–Saturday 06:00 case with the
reviewed Saturday quote, the installed API and CLI returned one unit at exact
AUD `4317/100`; a two-period series returned `4317/50`. The source, day
category, pay period and appointment must be reviewed for an actual case.
The wheel SHA-256 is
`c332ca44cf0f9815e0c9eedba0f79b2aa3125c88c1e122b7de14ccd7678c98c5`.
Fifty-three focused started-unit and CLI checks passed on Python 3.15.2;
the strengthened exact boundary case also passed. The installed changed
modules matched the wheel and source. [Usage and limits](../../../docs/started_units.md#checked-major-portion-date)

### First-pay-period wording — 4 December 2026

Published wage candidates can retain a first-pay-period trigger separately
from first-full-pay-period wording. A source-bound caller review of the
interpretation and actual payroll boundary is required to create a candidate
quote from the former. This preserves the original candidate and leaves
applicability, acceptance and source reuse to their existing review steps.
Focused candidate, importer, successor and source-follow-up checks passed on
Python 3.15.2. The separately installed wheel has SHA-256
`f1e29bf533478eb05a1658b14030c9006f64619a0f10f54f61f7e7bb051c9438`;
its private successor handoff matched the checkout byte for byte and kept all
125 award rows unaccepted. The wheel contains no workbook, PDF or private
candidate file. Hosted checks remain separate.

### WA PACTS schedules 1–3 — 17 December 2026

The installed wage importer and successor command preserved 468 dated
annual salary candidates across the general, professional and senior officer
divisions. Each batch links full-time ordinary hours to its own rows.
The schedules give 1 July column dates. Eligibility at registration,
retrospective payment, classification and actual hours require separate review.

| Agreement and PDF pages | Dated columns | Rows per column | Candidates | Hours and salary clauses |
| --- | --- | ---: | ---: | --- |
| [Corrected 2020](https://downloads.wairc.wa.gov.au/agreements/wah028.pdf#page=152), 152–155 | 2020, 2021 | 69 | 138 | 15.1(b), 18.1–2, 18.8(b)–(c) |
| [2022](https://downloads.wairc.wa.gov.au/agreements/wah036.pdf#page=148), 148–151 | 2022, 2023 | 69 | 138 | 16.1(b), 20.1–2, 20.8(b)–(c) |
| [2024](https://fsfhg.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Salaried-officers/WA-HEALTH-SYSTEM---HSUWA---PACTS-INDUSTRIAL-AGREEMENT-2024.pdf#page=158), 158–160 | 2024, 2025, 2026 | 64 | 192 | 16.1(b), 21.1–2, 21.8(b)–(c) |

Poppler and MuPDF agreed on page, row label, order and printed values.
The nine earlier WA PACTS references matched. The 2024 issuer file matched
the registered hash but produced optional-content and linearization warnings.
OCR of the rendered schedules and clause 21.10 matched all 266 amounts on
those four pages, including existing-rate columns. The five junior rows on
page 54 are transition evidence only. Existing-rate comparisons are excluded
from the dated candidates. Rendered pages 152 and 148 of the earlier editions
confirmed the [G-1/2.7 discrepancy](../workforce-source-coverage_20261106/plan.md#historical-source-links-and-wa-salary-schedules--17-december-2026).

A clean Python 3.15.2 install run from outside the checkout rejected all
468 candidate quotes for use in accepted releases. A separate fictional
full-time scenario used periods from registration or the later column date.
For each row a one-hour snapshot and dated activity matched the exact annual
amount times 12 divided by 313 and 76. All 266 within-edition changes matched
a half hour on either side of Perth midnight, including both condition IDs.
The 38-hour average week and assumed 52 weeks describe nominal hours only.

Private successor data SHA-256
`a517e35538004dd6673e51cce6c82076f3ec1635bea9dc141d88a1c719f48984`
binds the three candidate batches to the workbook crosswalk and source handoff.
The PDFs, transcriptions and fictional calculation receipts remain private.
These checks do not establish a real appointment, backpay, allowances or
permission to redistribute the salary tables.

### WA PACTS on-call recall transitions — 17 December 2026

For the [2024 on-call example](../../../docs/recall_windows.md#wa-pacts-2024-on-call-recalls),
the caller identifies attendance completing the original remote matter or a
new workplace recall. The derived minima feed the existing anchored planner
and dated prices. No rule activates from a job title or salary row. Other
editions, travel, normal-duty limits, real payroll and eligibility remain
outside this example.

On Python 3.15.2 the four affected test files passed 45 cases. The remaining
optional consumer case passed separately with the retained Dapane 0.1.0
wheel. A clean installed Workforce wheel outside the checkout matched 19
two-call prices across a rate change and rejected five late continuations.
A four-call example retained 40 worked and 275 paid minutes, including five
minutes of work beyond a replacement minimum. The wheel and source archive
matched all 108 Python modules and excluded the private PDFs and workbooks.

### NT medical meal occasions — 17 December 2026

- [x] Check the 2026 meal rate and both agreement routes, reject duplicate
  occasions and verify exact unit costs from the installed CLI.

The [NT meal request](../../../docs/unit_quote_cli.md#nt-medical-meal-occasions)
uses the shared exact unit ledger. Each Darwin date and meal period can
occur once per request. Clause 38 uses the reviewed return-home decision,
duty and break sequence. Clause 48.13 distinguishes a supplied meal from
an approved cash replacement. Both require the [reviewed source pair](../workforce-source-coverage_20261106/plan.md#nt-medical-meal-rate-for-the-successor-agreement--17-december-2026).
The caller still reviews approval, jurisdictional holidays, scope and
duplication across requests.

On Python 3.15.2, 45 focused tests passed across the meal module, units CLI
and determination unit check. Ruff and strict basedpyright passed. From
outside the checkout the installed wheel priced the documented fictional
occasion at AUD 27. A dated series returned AUD 27, zero and AUD 27.
Duplicate windows, an agency override, a different quote and a January 2027
date produced no output. The wheel and source archive matched the two
runtime modules and contained no source PDFs or spreadsheets. Earlier
annual PSA inputs and individual employee entitlements remain unverified.

### Queensland Ambulance base rate comparisons — 17 December 2026

The [September 2026 review](../workforce-source-coverage_20261106/plan.md#queensland-ambulance-qualified-acp-increments--17-december-2026)
compared each qualified Level 2 Band 2 increment with each of the three
qualified Advanced Care Paramedic award points. These 21 hypothetical
pairings test the clause 5.3 floor under alternative classification
assumptions. The existing highest-quote method selected one agreement
amount in every case, AUD 72–769 higher per fortnight. The installed
units CLI reproduced the closest comparison, AUD 3,582 against AUD 3,510.
The internship steps stay outside the comparison pending an award mapping.

The installed CSV importer retained 150 dated salary rows as private
candidates. The combined successor has 3,266 rows and 3,621 unit prices
across 25 wage batches. The complete data comparison preserved the earlier
prices, workbook crosswalk, source records, 576 screening decisions and
all unrelated scopes. Three focused checks passed on Python 3.15.2 and
the installed wheel retained the same runtime files. No real appointment,
progression decision or automatic award correspondence was established.

### Queensland Ambulance night coverage — 17 December 2026

- [x] Price the standalone clause 26.2 night allowance for a reviewed
  roster or dated series in the held September 2026 reference window.

The [units command](../../../docs/unit_quote_cli.md#queensland-ambulance-night-coverage)
uses the [Increment 5 reference](../workforce-source-coverage_20261106/plan.md#queensland-ambulance-night-allowance-benchmark--17-december-2026)
and the 76-hour fortnight basis from the existing ordinary comparison.
The roster determines night status. The comparison sums actual ordinary
time within each roster before applying the four-hour threshold and
counting full hours. It keeps the allowance separate from salary,
shift premiums, weekend penalties, casual loading and overtime.

On Python 3.15.2, 95 focused tests passed. The clean installed CLI and
API reproduced AUD 3941/190 for eight allowance hours. The API matched
for all four employment patterns. The prior ordinary and holiday examples
retained their output bytes using the respective knowledge dates.
The candidate preserved all 3,281 wage rows, 75 allowance rows, funding,
both workbook crosswalks and workbook lineage. No payroll appointment
or payment was authorised.

### Verify selected costing inputs — 17 December 2026

- [x] Bind private file checks to the exact successor data and workbook
  lineage without changing candidate or payment status.

The [source check](../../../docs/source_candidate_links.md#check-the-files-used-by-a-costing-candidate)
uses the same validated wage, allowance, funding and crosswalk inputs as
the successor export. It reports missing files by source and row without
publishing amounts, private paths or a new costing release.

On Python 3.15.2, 15 focused tests passed. A clean installation matched
the independent file trace for 3,281 wage rows, 75 allowance rows, both
references for the funding allocation, 12 development citations and ten
superannuation sources. The combined candidate remained byte-identical.
Of the wage rows, 3,134 had matching original files. Of the allowance
rows, 31 did. The two missing NT documents require original-file checks
before qualification. The retained 38-hour comparison covers 124 wage
rows and excludes 23 earlier comparison rows.

### Calendar allowance quotes — 18 December 2026

- [x] Use the [existing unit pricing path](../../../docs/condition_release_history.md#review-a-calendar-allowance-for-a-snapshot-or-dated-events)
  for measured and per-duty calendar rates. Preserve the printed units,
  source, date and candidate status across a change in prices.

The clean Python 3.15.2 installation reproduced the prior successor
candidate byte for byte. The [separate NT comparison](../workforce-source-coverage_20261106/plan.md#nt-allowance-determination-and-nursing-rates--18-december-2026)
adds five historical nursing rows and five determination rows in private
batches. The expanded selection has 3,281 wage and 85 allowance rows.
Of these, 3,134 wage and 43 allowance rows have matching source files,
including comparison rows. Three whole batches remain outside that
subset pending the NT medical agreement. Neither selection confers
employee eligibility.

All 64 focused tests passed. The installed helper retained the two
medical and five nursing units and amounts. It rejected 15 historical
comparison cells and seven premature starts. All seven quotes were
ineligible for release, including when a supplied status alone was
changed. With a fictional verified source, the installed API and CLI
agreed exactly on AUD 13.245 for a single duty and AUD 23.475 for two
hourly quantities on opposite sides of a price change. No real payment
or retrospective adjustment was selected.

### Measured expenses and health duties — 18 December 2026

- [x] Preserve nine additional units in the
  [calendar quote path](../../../docs/condition_release_history.md#review-a-calendar-allowance-for-a-snapshot-or-dated-events).
  Check the [NT health crosswalk](../workforce-source-coverage_20261106/plan.md#nt-health-allowance-crosswalk--18-december-2026)
  without converting printed quantities or selecting an employee rate.

The 88 focused tests passed. The clean Python 3.15.2 installation
reproduced the previous bundle byte for byte. With a fictional verified
source the API and CLI both returned AUD 23.0625 for nine quantities and
AUD 31.50 for 18 dated events across a price change. The API rejected
nine mismatched units.

The private review retained all 26 determination quotes as candidates.
The installed helper rejected premature dates, all 12 annual amounts and
106 agreement comparison cells. Release checks rejected each candidate,
including after changing its status alone. The expanded bundle contains
3,281 wage and 146 allowance rows. Of these, 3,134 wage and 104 allowance
rows have matching files, including comparisons. The missing medical
agreement still affects three batches. No appointment, retrospective
payment or default price was approved.

### Northern Territory health standby — 18 December 2026

- [x] Price reviewed standby net of competing payments in the NTPS health
  and Aboriginal health practitioner agreements. Keep on-call, attendance
  and the By-law 38 ceiling review separate.

The [standby calculator](../../../docs/unit_quote_cli.md#nt-health-standby)
uses the later ordinary-duty start, applies the two weights to actual
uncovered time and splits at Darwin midnight. It checks each day's
agreement and hourly price even if other payments cover the whole period.
The caller must establish the applicable ceiling and supply the
[reviewed hourly basis](../workforce-source-coverage_20261106/plan.md#nt-health-standby-evidence--18-december-2026).

Against base `c2fc727`, 51 focused tests passed. A clean Python 3.15.2
wheel reproduced AUD 36.50 in both the API and CLI for each fictional
appointment. The cost and uncovered time matched independent minute
counts for 12 cases. The installed CLI refused both unverified scopes.
No real roster, hourly ceiling or payment was approved.

### Annual standby basis — 18 December 2026

- [x] Price annual standby references without rounding intermediate hourly
  rates. Keep explicit hourly quotes available.

The [annual calculation](../../../docs/unit_quote_cli.md#use-a-reviewed-annual-salary-for-standby)
keeps the fortnight and week fractions exact. At 76 hours per fortnight
all 124 [practitioner salaries](../workforce-source-coverage_20261106/plan.md#nt-health-hours-and-schedule-d--18-december-2026)
give recurring decimals for the hourly rate. None needs to be rounded
to enter a quote.

Against base `f8562aa`, 60 affected tests passed. The installed wheel
matched the independent fractional result for each of the 124 amounts
at fixed fictional dates. The API and CLI matched for all four combinations
of agreement and week across midnight. Both hourly CLI results matched
the previous bytes. The CLI rejected three cases missing the selected
unit. These checks establish arithmetic only. Confirm the appointment,
effective salary, eligibility and ceiling before pricing real work.

### First full salary fortnight — 18 December 2026

- [x] Carry the published annual wage, first full pay period and reviewed
  conversion into a salary candidate for static and dated costing.

The [salary intake](../../../docs/condition_release_history.md#review-a-fortnightly-salary)
retains the annual amount through the last complete fortnight supplied.
It checks the boundary before a mid-period trigger, later boundaries,
the printed end and competing columns. An omitted boundary previously
delayed the synthetic increase by two weeks. The new check rejects it.

Against base `58a8ace`, 71 affected tests passed on Python 3.15.2,
including a fortnight across the Sydney clock change. In a clean install
the [ACT comparisons](../workforce-source-coverage_20261106/plan.md#act-fortnightly-salary-review--18-december-2026)
matched the earlier independent results at all 385 starts and all 270
changes within 115 salary sequences. Each change covered one hour on
each side of local midnight. The installed CLI matched the snapshot and
activity results for one example per agreement. All 385 attempts with
the unresolved register were refused. The successor export matched the
prior bytes. The fictional reviews establish arithmetic only.

### Salary across financial years — 18 December 2026

- [x] Bind a separate award to the salary divisor and check a change in
  the financial-year weekday count at a fortnight boundary.

The [two Tasmanian ambulance sources](../workforce-source-coverage_20261106/plan.md#tasmanian-ambulance-salary-divisor--18-december-2026)
exercise the [financial-year option](../../../docs/condition_release_history.md#use-a-financial-year-weekday-count).
The installed wheel used a fictional Hobart fortnight beginning
3 December 2026. On 1 July 2027 the divisor changed from 261 to 262
weekdays. The next salary began on 9 September 2027. Across 67 pay
points, all 201 full-fortnight results matched an independent monthly
calendar count. All 134 two-hour activities spanning the two changes
matched one hour at each applicable rate.

For Intensive Care Paramedic 01 the installed CLI reproduced
AUD `1087660/261`, `1087660/262` and `1117570/262` and both activity
receipts. The 76-hour comparison and 1,976 paid hours per year are
illustrative. Actual roster, coverage and loadings remain open.
The 385 fixed-share ACT results, 270 transitions and their saved
reviews and CLI receipts retained their previous values and hashes.

### Tasmanian salary schedule checks — 18 December 2026

- [x] Check the applicable salary calculations from an installed package
  with separate agreement and award references.

Use the [dated source table](../workforce-source-coverage_20261106/plan.md#tasmanian-salary-conversion-sources--18-december-2026)
with the [weekday calculation](../../../docs/condition_release_history.md#use-a-financial-year-weekday-count).
The installed comparison used consecutive Hobart fortnights anchored at
midnight on 20 November 2023. For each published trigger, take the first
full fortnight, keep the agreement's annual amount, and cite the award
separately. Supply a fictional 38-hour week and 1,976 paid hours per year.

All 291 salary snapshots matched ten times annual pay divided by the
Monday-to-Friday count from an independent monthly calendar. Each
two-hour activity matched 2/76 of its full-fortnight result. The 2023
nursing starts used 260 weekdays, the September 2027 allied-health
starts used 262 and the others used 261. The 162 alternate agency
comparisons retained distinct source hashes and produced the same
fortnightly totals. They do not add salary rows.

The first 183 cases used the corresponding historical orders. The
remaining 108 allied-health cases carry the 2025 rule forward for
comparison. All 291 unresolved agreement checks failed as expected.
Accepting only the fictional agreement still left all 291 awards
unverified and prevented release. The CLI matched the snapshot and
activity results for all eleven source and date combinations.
The source export retained the prior workbook lineage, wage and
allowance values and exclusions. All 35 focused tests passed.

Check employment type, later orders, roster and registration before
using these examples. The comparison excludes registrar training,
part-time and casual conversion, and actual progression decisions.

### Victorian specialist unit replay — 18 December 2026

- [x] Replay the [corrected weekly units](../workforce-source-coverage_20261106/plan.md#victorian-specialist-weekly-units--18-december-2026)
  through the installed direct unit calculator.

For HM33 and HM41, 52 weeks at the published price reproduce AUD 249,470
and AUD 343,025.80 respectively in both workbook pricing sheets. At
16 January 2023 the installed CLI priced two weeks at AUD 9,595 and
AUD 13,193.30. Two one-week entries dated 16 and 23 January returned
the same totals. The quote unit is independent of the payroll cycle.

A fictional Melbourne fortnight starting 21 February 2022 and an explicit
hypothetical retrospective interval gave a 7 March boundary. For each row
the review failed with unresolved coverage or missing retrospective
authority. The calculator also rejected the old unit and a mismatched
review. Actual appointment, payroll dates and backpay remain unresolved.

The Python 3.15.2 wheel and source distribution matched all 115 runtime
modules. Only the two rows and their batch fingerprint changed in the
3,281-row export and the 3,134-row subset. Workbook lineage, source
exclusions and the outstanding NT medical file were unchanged.

### SA first pay period allowances — 18 December 2026

- [x] Preserve the printed trigger and require a reviewed start for duty and measured rates.

The [allowance helper](../../../docs/condition_release_history.md#review-a-calendar-allowance-for-a-snapshot-or-dated-events)
now checks the allowance ID, grid digest, printed column, reviewed start
and knowledge date. The annual first-full-period route stays separate.
Keep eligibility, part-hour counting, meal caps, recall and on-call
interaction outside direct unit pricing.

On Python 3.15.2 the installed wheel and source distribution matched all
115 runtime modules. All 80 affected tests passed. The private comparison
used fictional fortnight starts and isolated each price. Two units in one
snapshot matched two dated one-unit entries for each of 132 annual minima
and 18 scientist allowances. The 450 row costs matched exactly. Missing
and stale reviews failed for all 150 prices. All seven unverified scope
checks failed as required. This does not establish a real payroll date.

The combined candidate contains 3,413 wage and 180 allowance rows. The
78 matching source files support 3,266 wage and 138 allowance rows.
The remaining 147 wage and 42 allowance rows still need the NT medical
source file. Earlier rows, workbook lineage and coverage decisions are
unchanged. The [source record](../workforce-source-coverage_20261106/plan.md#sa-medical-scientist-and-medical-officer-editions--18-december-2026)
distinguishes archive evidence from the missing study copies.

### SA historical scientist prices — 18 December 2026

- [x] Compare the earlier wage and allowance schedules without duplicating prices.

June and November 2020 share the July 2019 price schedule. May 2021
supplies the July 2020 revision. The private candidate adds 58 annual
minimums and eight first aid and on-call rates across the two schedules.
It retains the existing December 2019 meal entries once. The
[source comparison](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#earlier-scientist-schedules--18-december-2026)
records the separate scope dates.

The installed snapshot and dated CLI paths matched all 198 individual
costs for these 66 prices under fictional payroll dates. All 132 missing
or stale reviews and both unverified employment scopes were rejected.
The combined export contains 3,471 wages and 188 allowances. The 80
matching source files cover 3,324 wages and 146 allowances. The NT
medical agreement remains outstanding. The 115 runtime modules and
workbook lineage match the previous release candidate.

### Dapane identifiers for source-backed prices — 18 December 2026

- [x] Qualify long source identities for snapshot and dated quantities.

The adapter now offers explicit digest IDs for long quote and quantity
keys. It retains full provider IDs and rejects invalid native fields,
including oversized components, before evaluation. The existing public
example still matches its pinned digest.

On Python 3.15.2, 72 targeted tests passed with Dapane installed.
Outside the checkout, the Workforce wheel and Dapane 0.1.0 matched all
216 snapshot lines and 432 dated lines from the two South Australian
replays. This covered exact quantities, amounts, units, dates, component
bindings and all 18 totals. Of 216 original quote IDs, 164 exceeded
128 UTF-8 bytes. The replay used the same separate synthetic quote as
the previous native comparison for one oversized component. Its annual
minimum had a concise component at creation. No binding renamed it.
These checks qualify transport under fictional usage and payroll dates.
Employer applicability and the missing NT medical source remain open.

### SA medical scientists first aid — 18 December 2026

- [x] Check the weekly and hourly alternatives against the five held schedules.

All ten [weekly and hourly prices](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#first-aid-allowance-comparison--18-december-2026)
matched page 8 in their respective editions. The
[unit quote CLI](../../../docs/unit_quote_cli.md#sa-medical-scientist-first-aid)
checks one complete local week, the selected edition and the number of
distinct days of required availability. It applies either one weekly
charge or the explicitly grouped started hours. It retains part-hour
grouping as an assumption.

On Python 3.15.2, 57 focused tests passed. The installed wheel matched
the source tree and source distribution across 116 Python modules.
Outside the checkout, all 15 fictional cases matched the selected price
times the expected quantity and the native Dapane 0.1.0 valuation. The
API rejected the alternative price in all 15 cases. The documented
two-day example also returned exactly AUD 1.14. No employee, payroll
calendar or allowance eligibility was established.

### SA scientist schedule continuity — 18 December 2026

- [x] Check the two intermediate scientist schedules and the July 2025 comparison.

The private candidate includes 58 new annual minima and eight first
aid and on-call prices. The July 2025 copy is a separate comparison
with the same prices as November. The [source review](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#matching-schedules-to-pay-triggers--18-december-2026)
distinguishes two July 2023 filenames. The original workbook lineage,
previous price batches and scope decisions are unchanged.

On Python 3.15.2, 34 focused checks passed. The installed CLI and
Dapane 0.1.0 matched all 198 snapshot and dated costs for the two
new schedules. The API rejected 132 missing or stale start reviews
and both unresolved employment scopes. Across all three editions, nine
first aid scenarios matched the expected totals and all nine alternative
price selections failed. These checks used fictional appointments.

The successor export has 3,529 wages and 196 allowances. Of the 83
costing files, 82 matched, covering 3,382 wages and 154 allowances.
The remaining 147 wages and 42 allowances still need the original NT
medical agreement. Matching source files leaves applicability open.

### SA medical officer award editions — 18 December 2026

- [x] Qualify the published units and review restrictions against six Schedule 1 editions.

The installed export added 225 annual minima to the 45 already held,
18 casual rows with two rates each, 12 remote call rates and 30 annual
allowances for review. [Pricing units](../../../docs/condition_release_history.md#medical-officer-award-units)
preserve the first hour, later half hours and remote call duties.
All 30 annual allowances refused direct pricing.

For each of 318 quotable amounts, the installed CLI priced two units
at a snapshot and one unit on each of two dates. Dapane 0.1.0 agreed
on 954 line costs, dates and units and all 12 totals. The check rejected
636 missing or stale start reviews and six unresolved employment scopes.
These are independent fictional quantities, without automatic eligibility,
partial-hour rounding or agreement adjustments.

Of 88 costing files, 87 matched, covering 3,625 of 3,772 wage rows
and 196 of 238 allowance rows. The other 147 wages and 42 allowances
still need the original NT medical agreement. Source matching does
not establish entitlement.

### NSW laboratory salary schedules — 18 December 2026

- [x] Check the first full pay period for measured prices and compare
  snapshots with dated events for six July triggers.

The clean Workforce wheel on Python 3.15.2 and Dapane 0.1.0 agreed on
648 individual costs for 210 wage and six weekly allowance prices.
The 12 CLI runs compared two units at once with one unit on each of
two dates. These were separate price checks on fictional calendars.
The original sources failed the employee coverage check. The
[first full period rule](../../../docs/condition_release_history.md#review-a-calendar-allowance-for-a-snapshot-or-dated-events)
keeps the pay period, printed unit and column boundary explicit.
No qualification, actual appointment or combined salary is inferred.

Four existing 2022 wages were reused. The private candidate adds 206
wage rows and five allowance rows with six prices. The matched subset
contains 3,831 of 3,978 wage rows and 201 of 243 allowance rows. All 91
files in that subset matched. The full set still needs the original NT
agreement for 147 wages and 42 allowances. The workbook crosswalk retained
405 variants, 21 fields and both 25-row schedules.

### Senior and principal scientist progression — 18 December 2026

- [x] Separate advancement from the weekly qualification allowance.
  Refuse another mapped wage as an allowance. Keep the reviewed year
  and credential outcomes even if no allowance line is priced.

The [private source comparison](../workforce-source-coverage_20261106/plan.md#nsw-principal-hospital-scientists--18-december-2026)
used the first gated step of four for senior and five for principal
scientists. Each scenario supplied its own credential mapping. The
senior allowance also checked the year of the rate in receipt. The
principal comparison used no minimum year for that allowance.

Under fictional appointment and pay dates the installed Python 3.15.2
wheel rejected 132 of 444 proposals at the advancement barrier. Of
312 priced proposals, 114 included the allowance. The 24 CLI runs used
a one-week snapshot and two dated weeks for each role and July column.
Dapane 0.1.0 matched all 1,278 costs exactly. The 12 attempts with the
unresolved source records failed the employee scope check. These checks
do not decide actual service, credentials or appointment coverage.

The private candidate now holds 4,038 wage and 243 allowance rows.
The 91 matched files cover 3,891 wages and 201 allowances. The original
NT agreement still accounts for the other 147 wages and 42 allowances.
[Review and pricing example](../../../docs/condition_release_history.md#check-progression-and-a-weekly-qualification-allowance)

### NT annual allowance costing — 18 December 2026

- [x] Bind the reissue to the
  [agreement provisions](../workforce-source-coverage_20261106/plan.md#nt-annual-allowance-sources--18-december-2026).
  Commit `44ca961` adds the [annual allowance mode](../../../docs/unit_quote_cli.md#nt-annual-allowances)
  for one reviewed NTPS case. It keeps annual references separate from
  electricity payments and a claim with an airfare limit.

Two regressions first admitted a numeric confirmation and a mispriced
quote. Both now fail closed. The three affected suites passed 54 tests
on Python 3.15.2, with Ruff, strict type checks and the commit hooks.
An isolated wheel outside the checkout matched 32 fictional electricity
cases, 15 single-claim cases and one preserved reference. The installed
CLI agreed on one case for each of the eleven rates. All eleven attempts
to use the actual unresolved scopes were rejected. The source grid
remains under review. Advances, multi-year claims, payroll contributions,
agency overrides and the separate leave loading require their own evidence.

### January NT recreation loading — 18 December 2026

- [x] Use the [earlier agreement and ABS ceiling](../workforce-source-coverage_20261106/plan.md#january-nt-recreation-sources--18-december-2026)
  in the existing [annual CLI](../../../docs/unit_quote_cli.md#january-recreation-loading).
  Commit `8c59f0b` separates gross entitlement from cash payments.

The January request initially failed as an unknown case. The affected
annual and units CLI suites then passed 53 tests on Python 3.15.2.
The isolated wheel matched seven exact fictional results through the
API and CLI, including penalties below, equal to and above the ceiling.
The eleven previous CLI receipts matched byte for byte. The unresolved
register could not supply a price. No roster history, prior disbursement
or employer coverage was inferred.

### SA medical officer allowance interactions — 18 December 2026

- [x] Apply the [SA annual rules](../../../docs/condition_release_history.md#sa-annual-allowances-and-continuous-duty)
  to a reviewed snapshot or timed activity. Commit `6614121` uses
  the existing derived cost ledger for both. The 5% duty basis includes
  salary and any managerial amount. Apply 12/313 only to the annual
  duty amount to report a separate fortnightly reference.

The initial CLI request failed as unsupported. A further regression
showed that a group minimum could admit a lower salary step. The
implementation now checks the [declared grade](../workforce-source-coverage_20261106/plan.md#sa-medical-officer-allowance-criteria--18-december-2026).
On Python 3.15.2, 26 affected tests, Ruff, strict typing and Bandit
passed. A clean wheel matched all 30 previous eight-hour comparisons
as snapshots and as overnight activities. All 24 separate duty
instalments matched. The installed CLI preserved 30 exact results
and their request and release identities. All 78 grade floors passed.
Underpayments of one cent, 30 changed prices and 30 unreviewed scopes
were rejected. Actual applicability and leave pricing remain separate.

[Review of PR 598](https://github.com/edithatogo/microcosting_healthworkforce/pull/598#discussion_r4968337071)
identified a 29 February failure in both appointment and recognition
dates. Both regressions failed on `7424d40`. The calculation now uses the
last day of February for non-leap anniversaries. All seven focused tests
passed. The rebuilt wheel reproduced the 30 earlier results and the
installed CLI accepted both leap-day cases. This convention still needs
review for any particular employment decision.

### NT technical fortnightly salaries — 18 December 2026

- [x] Price the [technical salary scale](../workforce-source-coverage_20261106/plan.md#nt-technical-salary-sources--18-december-2026)
  in `dcfe0ce` using the existing [wage input](../../../docs/condition_release_history.md#nt-technical-salary-comparison).

Two focused tests initially failed. After the data change the 44
portfolio and standby tests passed on CPython 3.15.2. Ruff and strict
typing passed. The clean installed runtime matched the new wheel’s
118 modules. The successor ran against the new source archive. The
full export held 4,166 wage and 243 allowance rows. The selection with
91 matching documents held 4,019 and 201. Every previous row and the
workbook lineage matched the prior export. The 147 wages and 42
allowance rows still outside that selection require AE534347.

In a fictional period for each of 128 annual prices, Workforce and
Dapane 0.1.0 matched exactly on one 12/313 quantity and two dated
6/313 quantities. All 128 premature prices and 128 unverified release
attempts failed. The 96 period reviews using unresolved employment
scopes also failed. These checks exclude premiums, cash timing,
individual eligibility and any later adjustment.

### NT dental assistant advancement and ordinary time — 18 December 2026

- [x] Price dated full-time dental assistant minutes under Schedule 3
  in `ee62dab`. The [installed command](../../../docs/unit_quote_cli.md#nt-dental-assistant-progression)
  retains each reviewed assessment and reuses the annual salary quotes.

After reproducing the missing scope and calculator, 98 focused tests
passed on Python 3.15.2. Ruff, strict typing and Bandit passed. A stale
wheel was detected before replay and discarded from qualification.
The fresh installation matched all 119 Python modules. Full and
file-matched exports retained every price and the workbook lineage.
The selection still excludes 147 wages and 42 allowances for AE534347.

In a fictional review, the installed CLI, Workforce API and Dapane
0.1.0 matched exact independent amounts for seven points in each of
four columns, both as a single fortnight and two dated half-fortnights.
The checks used separate Dapane exports by price year. All 24 service
and qualification examples and both sides of the August 2026 change
matched. The calculator rejected 28 altered prices, eight unqualified
advancements and three intervals crossing a salary boundary. Release
creation also rejected the unresolved appointment.

Check [source coverage](../workforce-source-coverage_20261106/plan.md#nt-dental-assistant-qualification-and-salary-points--18-december-2026)
before any real use. The exercise assumes the printed future columns
hold and excludes back pay, later adjustments and individual eligibility.

### NT nursing and practitioner salary basis — 18 December 2026

- [x] Check the Nurse 4 research reference, full-time hours, annual share and salary calendars. `07aca68ced08`

The [annual salary helper](../../../docs/condition_release_history.md#review-a-fortnightly-salary)
now checks a published fortnightly share where supplied. AE520978
clauses 19 and 39 and AE532390 clauses 21.1, 37.4, 54.1 and 55.2
support the 38-hour week and 12/313 share for this full-time comparison.
The 1,976 hours in nursing clause 23 concern progression. The terms
link to 136 numbered nursing salaries outside schools and 124 Aboriginal
Health Practitioner salaries. The 34 fixed 2022 nursing rows stay
outside the first-full-period helper.

On a clean Python 3.15.2 install, two fictional nursing calendars each
covered 102 rows. The table dates were 22, 20 and 19 August for 2023,
2024 and 2025. The undertaking showed 17, 15 and 14 August respectively.
With 124 practitioner cases, all 328 snapshots matched annual salary
times 12/313 for 76 hours. All 229 two-hour activities across a change
matched the sum of the old and new hourly rates. All 387 overlapping
results matched the earlier calculation exactly.

The helper rejected all 328 unresolved selections, 31 practitioner
cases lacking retrospective authority and 656 conflicting weeks or
shares. The 102 focused tests passed. All 91 costing files in the
selected bundle matched for 4,019 wages and 201 allowances. The full
bundle still lacks AE534347 for 147 wages and 42 allowances. No salary
amount, eligibility decision or default changed. See the
[source review](../workforce-source-coverage_20261106/plan.md#nt-nursing-and-practitioner-salary-basis--18-december-2026)
before resolving the calendar or individual appointment.

### Fixed salary dates and the next increase — 18 December 2026

- [x] Check the 2022 nursing salaries and the transition to the first full pay period in 2023. `ce7b3b94f2cd`

The [fixed salary rule](../../../docs/condition_release_history.md#start-a-salary-on-a-fixed-date)
binds the printed row by hash and reuses the existing exact conversion.
A later first-full-period trigger within the interval requires the next
rule and payroll calendar. Review the [source dates](../workforce-source-coverage_20261106/plan.md#fixed-salary-dates-and-the-next-increase--18-december-2026)
and retrospective authority separately.

A clean Python 3.15.2 wheel replayed the 34 fixed points up to
17 August or 22 August 2023 in two fictional calendars. All 68 new
snapshots and 68 two-hour activities spanning the first change matched
independent fractions. All 557 previous results were unchanged. The
combined comparison covered 396 snapshots and 297 activities. For
Nurse 4 point 4.1 both calendars gave AUD 1,358,628/313 for 76 hours
at the earlier rate and AUD 689,505/5,947 for one hour either side of
the increase. The installed CLI reproduced all four example results.

For every new interval the helper refused unverified sources, missing
or incomplete retrospective cover, a missing next rule, an extra day
at the old price and conflicting hours or shares. The 68 focused tests
passed. All real appointments and salary releases remain unapproved.

### NT training, advanced practice and undergraduate rates — 18 December 2026

- [x] Verify the remaining NT nursing rates and keep annual and hourly pricing distinct. `52aa4fb030a4`

The [rate selection guide](../../../docs/condition_release_history.md#select-an-nt-nursing-rate)
now covers all 168 registered AE520978 wage rows. The 160 annual
references share the published full-time conversion. Eight hourly
casual rows retain their inclusive prices. See the
[source review](../workforce-source-coverage_20261106/plan.md#nt-training-advanced-practice-and-undergraduate-rates--18-december-2026)
for the printed amounts and limits.

In a clean Python 3.15.2 install, the annual comparison added 40
snapshots and 30 transitions to the preceding run. All 693 earlier
results stayed exact. The combined nursing and practitioner totals
were 436 snapshots and 327 two-hour activities. These are independent
rate comparisons. They do not represent a trainee staying in a
three-month program for years or a student's progression.

For casual students, the installed units CLI matched 14 allocated
hours across eight hourly prices and six changes. The earliest
column was tested from the agreement's operation on 9 August 2023
until the 17 August increase. The direct quotes rejected both
pre-operation starts, eight unresolved selections and eight uses
on the exclusive end date. Earlier casual service remains outside
this comparison. All 89 focused tests passed. The matched selection
still covers 4,019 wages and 201 allowances in 91 files.

### WA PACTS salary history and ordinary hours — 18 December 2026

- [x] Bind ordinary hours at import and check the salary history across four agreements. `0b688c83e286`

The [source review](../workforce-source-coverage_20261106/plan.md#wa-pacts-salary-history-and-ordinary-hours--18-december-2026)
links four editions. A clean Python 3.15.2 wheel loaded the private
successor bundle and priced two fictional histories per classification.
One starts each column at the later of registration and 1 July. The
second starts at the printed 1 July with explicit continuing-service
assumptions. Its knowledge boundary includes the later correcting orders.
The comparisons use an exclusive end, at latest 18 December 2026.

Each history matched 606 snapshots at 76 hours and 537 two-hour
activities across Perth midnight. Of those changes, 335 were within an
agreement and 202 crossed editions. Both hourly segments retained the
expected row IDs. The independent hourly reference was annual salary
times 12 divided by 313 and 76. The installed CLI matched both scenarios
at the final agreement change for G-1/2.1. The checks rejected all 606
unresolved selections, conflicting weeks and conflicting shares. Each
of the 271 early starts failed with missing or short authority.

For each of the 202 continuing rows the comparison reconciled one
fictional fortnight against the preceding dated amount. Separately,
clause 21.10 on PDF page 54 supplied five junior adjustment comparisons.
Each old grade stops at registration in the registration scenario.
The July scenario stops those grades on 1 July 2024. A separate check
compared a single fortnight of the printed increase and the switch to
G-1/2.1 on 19 March 2025. No automatic progression, actual credits or
back pay were inferred.

All five importer tests passed. The matched bundle retained 4,019 wage
and 201 allowance rows across 91 files. The full bundle still needs one
source. No published wage amount or date changed.

### SA interim award and reviewed pay periods — 18 December 2026

- [x] Review first pay period boundaries and check four minimum salary schedules. `ebe34b1e11ca`

The [salary calculation](../../../docs/condition_release_history.md#use-a-reviewed-first-pay-period-for-a-salary)
accepts a reviewed start for a first pay period without inferring a
full-period rule. The release retains the payroll review date and rejects
a knowledge date before that review.

The [four SA schedules](../workforce-source-coverage_20261106/plan.md#sa-interim-award-and-reviewed-pay-periods--18-december-2026)
provided 500 private salary candidates. For each row, the installed
Python 3.15.2 wheel used two fictional starts (the trigger and six days
later) and two ordinary weeks (37.5 and 38 hours). Across 2,000 cases
the one-hour and fortnight snapshots and two-hour Adelaide midnight
activities matched exact rational references. The installed CLI matched
the four pairs of snapshots and activities for the first 2026
Administrative Services Level V row.

All 500 rows rejected unresolved sources, missing or mismatched reviews,
early starts and premature release knowledge. All 2,000 cases rejected
the exclusive end date. The earlier WA comparison retained all 138
release hashes and identical CLI files. The 70 focused tests passed.

The full successor has 4,291 wages and 243 allowances. The selection
with 92 matched files has 4,144 wages and 201 allowances. The
NT medical source for the other 147 wages and 42 allowances is still
missing. All earlier wage and allowance records remain unchanged.

### Queensland operational rate comparisons — 18 December 2026

- [x] Check one whole fortnight and two half-fortnights for every
  operational point with a matching stream, level and numbered point.

The installed wheel at `d2be4d8155f0` used the existing
[highest comparable rate rule](../../../docs/unit_quote_cli.md) with
[66 matched points](../workforce-source-coverage_20261106/plan.md#queensland-operational-source-comparison--18-december-2026).
Each fictional September 2026 appointment had two comparisons with the
same award. The first used the certified EB12 schedule before later
adjustments. The second used the published employer amount.

| Comparator | Award higher | Equal | Comparator higher |
| --- | ---: | ---: | ---: |
| Certified schedule | 31 | 0 | 35 |
| Published employer rate | 0 | 20 | 46 |

Of the 31 points where the award exceeded the certified amount, the
published rate matched the award at 20 and exceeded it at 11. Every tie
retained both quotes and paid once per exposure. Across all 132 cases,
the two explicit half quantities in reverse input order gave the same
exact total as the whole fortnight. Eight installed CLI runs covered
each stream and observed outcome for both comparisons.

Each case rejected candidate status, a different classification,
incomplete date coverage, overlapping windows and a missing eligibility
fact. These checks assume comparability and eligibility for the example.
No live appointment, payroll credit or retrospective entitlement was
selected. The wider source and method review remains open.

### Allowances without a verified unit — 18 December 2026

- [x] Retain printed amounts without inventing a denominator or permitting a quote.

Implementation `5df004d0b0f7`. The workbook comparison for `Labour - Prices`
R22–R25 now checks both [HPDO3 clause 64](https://www.qirc.qld.gov.au/sites/default/files/2020_cb55.pdf#page=25)
and the [June 2022 C42 edition](../workforce-source-coverage_20261106/plan.md#historical-queensland-development-table--18-december-2026)
by digest. All four figures match $1,826 from 17 April 2022 numerically.
The policy's annual example concerns October 2021. Each comparison retains
`same_number`, a null reference unit and difference, unresolved applicability
and default exclusion. Check the duties and employment stream before
distinguishing the technician from a clinical assistant under clause 69.

The [worked-example comparison](../../../docs/condition_release_history.md#when-a-printed-allowance-has-no-verified-unit)
used four policy examples and three explicit divisors per example. All 12
fictional CLI and API calculations agreed with independent rational
arithmetic. Direct and calendar quoting each rejected all ten unqualified
amounts in the two private tables (nine HPDO3 entries and one Category D
entry). Eligibility, facility, protected amounts, ordinary hours, service
and the payroll denominator still require evidence.

On Python 3.15.2 the four new failing tests passed after the fix and 103
focused tests passed across condition candidates, development, portfolio
and bundle export. Ruff, strict type checks and Bandit passed. The clean
installed wheel exported the following candidate sets against the source
distribution. Counts are schedule rows, not distinct entitlements.

| Candidate | Wage rows | Allowance rows | Costing files | File check exit |
| --- | ---: | ---: | --- | ---: |
| Full | 4,291 | 247 | 94 matched, AE534347 absent | 1 |
| With matched files only | 4,144 | 205 | 94 matched | 0 |

Both exports returned 0 and retained workbook lineage. Recomputing each
data digest and comparing the payloads with the previous exports isolated
the four source records, their indexing and input hash, the four workbook
citations and the two allowance batches. The two additional costing files
are the 2022 and 2024 policies. Retain the earlier editions for comparison.

### Recorded zero development inputs — 18 December 2026

- [x] Keep leave and expense conditions distinct from an annual cash amount in the workbook comparison.

Implementation `552c0c5e3cad`. The [zero review](../workforce-source-coverage_20261106/plan.md#development-conditions-behind-recorded-zeros--18-december-2026)
added 28 links to 11 distinct documents. The 16 comparisons remain
unassessed. Removing the March 2022 policy stopped export at R16.
No reference amount, unit or cash difference was inferred.

The installed [WA hours calculation](../../../docs/condition_release_history.md#review-development-leave-in-hours)
matched 120 comparisons across two PACTS editions, three constant
fractions, five opening balances and four usage levels. With 12 hours
carried at half time, 5.5 approved hours left 10.5 hours. At a fictional
AUD 43.31 per hour, the snapshot and two dated events valued the used
time at AUD 238.205 before rounding. Changing the second rate to AUD
46.27 for the last 3.5 hours gave AUD 248.565. The unit quote CLI and API
agreed exactly. These values represent time already taken. They do not
increase salary or cash out the balance.

On Python 3.15.2, 125 focused tests passed along with Ruff, strict
type checks and Bandit. Both installed exports preserved the previous
workbook lineage, schedule rows, screening decisions and nine nonzero
comparisons. The two VCGS comparators and PD2022_006 join the costing
file check. The selected 4,144 wages and 205 allowances matched 97 files
(exit 0). The complete 4,291 wages and 247 allowances still require
AE534347 (97 matched and one missing, exit 1).

### South Australian salaried development costs — 18 December 2026

- [x] Separate the reviewed expense routes and time limits for R10–R13 and qualify expenses for both assignment modes.

Implementation `9d578bb0404e`. The [historical SA review](../../../docs/condition_release_history.md#south-australian-salaried-development)
keeps a qualifying registration expense separate from a directed withdrawal.
Leave uses a two-year balance. Travel uses a separate annual balance.
[Assignment costing](../../../docs/assignment_costing.md#expenses-for-a-single-assignment)
retains both ledgers, including when a cancelled event has zero hours.

On Python 3.15.2, 141 focused tests passed along with Ruff, strict type
checks and Bandit. A clean installed wheel matched the API and CLI on
four fictional cases. Two hours at AUD 60 with AUD 75.25 expenses cost
AUD 195.25 in both modes. A rate change reduced the dated result to
AUD 185.25. A withdrawal retained exactly AUD 471/7 in expenses only.
An independent calculation agreed for 1,080 travel and 41 leave inputs.

Both candidate exports preserved workbook lineage, the complete data
and source checks. R10–R13 remain unassessed and excluded. The selected
4,144 wage rows and 205 allowances matched all 97 files. The full export
still needs AE534347. No individual application or appointment was inferred.

### Weekly rates across changes — 18 December 2026

- [x] Check calendar and reviewed payroll changes across a sequence of published wage rows and qualify both NSW tables from an installed package.

Implementation `cd1e824ecc49`. The [wage series](../../../docs/condition_release_history.md#follow-a-pay-point-across-rate-changes)
uses the existing single-price method. On Python 3.15.2, 79 focused tests,
Ruff, strict type checks and Bandit passed. A clean wheel reproduced 252
[NSW weekly prices](../workforce-source-coverage_20261106/plan.md#nsw-nursing-and-pharmacist-salary-tables--18-december-2026)
at 91 pay points. The two fellowship amounts remained separate. All
42 pharmacist salary boundaries used a fictional fortnightly calendar.

| Fictional first-year example | Three quarters of a week at the new rate | One quarter at the old rate plus half at the new rate |
| --- | ---: | ---: |
| Registered nurse or midwife, change on 1 July 2026 | 1,175.025 | 1,163.625 |
| Grade 1 pharmacist, change on 8 July 2026 | 1,251.7125 | 1,235.665 |

These are unrounded AUD totals. The installed API and CLI agreed on
all four examples. For nursing, clause 3 on page 9 uses a weekly to
annual factor of 52.17857. Clause 29 Part I(iii) and Part II A(ii)
on pages 40–42 use a divisor of 38 on the weekly amount. Five ordinary
starts per employment basis checked the two-hour minimum below, at
and above the boundary. The 90-minute CLI cases returned exactly
AUD 15667/190 for permanent part-time work and AUD 172337/1900 with
the casual 10% addition. Keep the assumed capacity, uniform allowances,
penalties and overtime separate from this salary comparison.

Both successor exports preserved the previous rows and workbook lineage.
The private selection now matches all 99 files for 4,396 wage rows and
206 allowances. The full 4,543 wages and 248 allowances still require
AE534347 for 147 wage rows and 42 allowances. Neither candidate grants
an entitlement or changes the PSA.

### NSW nursing on-call payments — 18 December 2026

- [x] Price disjoint reviewed periods, rostered days off, meal breaks and approved telephone counselling through the API and installed CLI.

Implementation `d9ff64c522b78af3deca5f6de65b128196f464a0` adds
[NSW nursing on-call periods](../../../docs/unit_quote_cli.md#nsw-nursing-on-call-periods).
Clause 12(ii) prices each whole reviewed period once. Under 12(vii)
the actual roster duration selects the counselling supplement, even
when a minimum applies. At eight or sixteen hours both adjacent bands
touch, so require an explicit selection when calls occurred.
Keep actual call-outs and overtime under clause 25, travel under
12(ii)(d) and the rest rule under 25(ix)(d) outside these charge rows.

The 120 focused tests passed. A clean Python 3.15.2 wheel reproduced all
27 expected charge rows for 18 fictional periods across three columns
through the API and CLI. The exact AUD 1,826.77 total uses an assumed
AUD 37.12 ordinary hour. No real appointment or ordinary rate was approved.

Both exports retained prior data and workbook lineage. The verified
selection matches 99 files for 4,396 wage rows and 209 allowances.
The full candidate has 4,543 wages and 251 allowances. AE534347 remains
missing for 147 wages and 42 allowances. No PSA change.

### NSW nursing returns after departure — 18 December 2026

- [x] Derive individual recall minima, dated overtime units and prices from reviewed returns and verify the installed CLI.

Commit `1f0d08c6edd52ea434b393380a1cdca27dcef8a9` adds the
[NSW nursing recall calculation](../../../docs/unit_quote_cli.md#nsw-nursing-recall-after-leaving).
A fresh departure is required for another minimum. A return within
a previous guarantee can qualify independently. Midnight, changes of
salary and part-day holiday boundaries retain one minimum and one
two-hour threshold across each return. A short split return requires
a reviewed choice of rate for the remaining minimum.

On Python 3.15.2, 139 focused tests passed. The installed wheel's API
and CLI reproduced all 18 independently prepared weekly quantities and
charges for nine fictional pairs across the 2025, 2026 and 2027 rates.
Each pair retained 25 worked minutes and eight payable hours. A single
anchored window would have yielded four payable hours. Reusing a prior
departure failed without writing output. The earlier 27 availability
and counselling charges replayed byte for byte.

The previous workbook, release inputs and both source export receipts
matched their saved hashes. The comparison did not re-extract wages,
approve a payroll release or change the annual PSA.

### NSW nursing rest after recall — 18 December 2026

- [x] Assess continuous rest from duty and calculate reviewed release or directed-work payments after a short break.

Commit `04b488894558c702d8161fbc57aea8e55b2ddea4` adds the
[NSW nursing rest calculation](../../../docs/unit_quote_cli.md#nsw-nursing-rest-after-recall).
The installed wheel matched all 54 saved synthetic comparisons at one
microsecond below, exactly at and one microsecond above the eight-
and ten-hour thresholds. Of these, 36 qualified. Treating minimum pay
as actual work would have reversed all 36. In nine additional rostered
day off examples, an earlier 13-hour 50-minute break qualified despite
only nine hours since the final return.

On Python 3.15.2, 149 focused tests passed. The installed CLI and API
agreed on six boundary cases and three next-shift examples. For four
ordinary hours, release preserved four hours of pay. A directed half
hour followed by release yielded 4.5 hours of base pay and restarted
rest. An unpaid half hour spanning the rest deadline reduced an
eight-hour shift to 7.5 paid hours. Overlapping duty failed without
output. Both earlier recall and availability results were byte-identical.

Verified the workbook, unchanged release inputs and both export receipts
by hash. This comparison does not qualify special rosters, establish
payroll eligibility or change the annual PSA.

### Cost candidate comparison — 18 December 2026

- [x] Account for every change from the full candidate to the file-matched selection.

At `c5a3af3426d6`, the comparison checked each exported batch against
its original input, including the units, date rules, citations and gaps.
Count each printed amount once per row, unit and dated column. A wage row
can have more than one unit and an allowance row can span several dates.

| Selection | Wage rows | Wage amounts | Allowance rows | Allowance amounts |
| --- | ---: | ---: | ---: | ---: |
| Full | 4,543 | 4,931 | 251 | 597 |
| File-matched | 4,396 | 4,784 | 209 | 392 |
| Difference | 147 | 147 | 42 | 205 |

Three of the 91 input batches depend on the missing original NT medical
agreement AE534347. Schedule 1.1 accounts for 147 salaries and the
ordinary-hours reference for 124 of them. Schedule 1.2 accounts for 160
amounts in 33 rows. Nine specialist callback rows contribute 45 hourly
amounts. Of the 352 amounts, 23 salaries, 30 allowances and nine callback
amounts are historical comparisons.

Removing those batches and recomputing the data digest reproduced the
entire smaller candidate. Removing their three source references and
one missing file from the dependency report also reproduced the smaller
report after updating its status and data digest. The other 88 batches,
workbook lineage, funding, crosswalks and coverage decisions were unchanged.

The [source check](../workforce-source-coverage_20261106/plan.md#price-source-check--18-december-2026)
covers the file-matched candidate. Keep the full candidate incomplete
until the exact agreement is recovered. Continue to exclude the ten
[amounts without a verified unit](#allowances-without-a-verified-unit--18-december-2026)
from direct pricing. The payroll and scientific reviews remain open.

### NT service increments — 18 December 2026

- [x] Select dated ordinary pay points from credited service and price reviewed shares, including the dental barrier.

Commit `2265d8428a8aec91ae79ae4ee33f2e976988dd19` adds
[ordinary NT increments](../../../docs/unit_quote_cli.md#nt-ordinary-service-increments)
for AO2–AO7 and T1–T6. Each reviewed event selects one dated annual
quote. The full-time dental path can reuse the same service history
before applying qualification floors and the point-five barrier.
Month-end clamping is an explicit scenario assumption. Partial months
in broken service and interrupted deferrals require separate review.

On Python 3.15.2, 69 focused tests passed. The installed wheel priced
all 216 ordinary salary cells against the held table. The installed CLI
and API agreed on seven dates per grade (84 events) and three deferral
paths (15 events). All 308 broken-service comparisons matched on both
sides of the expected anniversary. Overlapping quotes failed without
output. Dental cases selected T1.5, T1.6 and T1.3. The earlier integer
request reproduced the previous CLI output byte for byte.

Verified the unchanged workbook and both export receipts by hash.
These fictional assessments leave payroll approval, special advancement,
employer-specific conditions and the annual PSA open.

### NT shiftworker salary allowance — 18 December 2026

- [x] Apply the 38-hour role allowance to reviewed salary shares once per fortnight.

Commit `2af87313bef44758121d77a122901a05b782da4a` reuses
[dated ordinary salary](../../../docs/unit_quote_cli.md#nt-shiftworker-salary-allowance)
and returns the allowance separately. Each share already reflects
the time allocated. The contract limits the sum of those shares.
The method assumes one regular fortnight and Schedule 11 base
salary alone. Other salary inclusions, roster cycles, penalties,
overtime and leave remain separate.

On Python 3.15.2, 50 focused tests passed. In the installed wheel
the CLI and API matched independent fractions for 12 fictional
two-rate fortnights across all supported grades. Twelve comparisons
covered the first and last days, zero and partial allocations and
contract boundaries. Four invalid requests produced no output.
Earlier ordinary, deferred and dental results matched byte for byte.
The guide example returned an allowance of exactly 1,664,079/78,250
AUD. Workbook and source export hashes were unchanged.

### QAS full-time increment — 18 December 2026

- [x] Cost one reviewed Band 2 step between complete full-time fortnights.

Commit `b83dc5733be857071cd8abb9700ddc80537a8fd1` reuses
[ordinary pricing for both rates](../../../docs/unit_quote_cli.md#queensland-ambulance-full-time-increment).
The request binds one calendar and two scoped releases. The
[service and assessment inputs](../workforce-source-coverage_20261106/plan.md#qas-increment-evidence--18-december-2026)
are assumptions for a fictional appointment. Split periods, backdating
and actual eligibility remain outside this method.

On Python 3.15.2, 70 focused tests passed. The installed CLI and API
matched independent fractions for all six adjacent steps under both
leave treatments. Each comparison priced three fortnights with a
holiday on the change date. Fourteen invalid CLI cases wrote no result.
The prior ordinary, holiday and night outputs remained byte-identical.
The installed package reproduced the 99-file report without changing
the workbook, source releases or screening decisions.

### Historical salary comparison — 18 December 2026

- [x] Compare both salary endpoints in every original row with the dated wage candidates.

Commit `d26ef2d0dd5f60cd0c09b90486b91e91cfc6cc40` connects the
[source report](../workforce-source-coverage_20261106/plan.md#salary-reference-dependencies--18-december-2026)
and [successor candidate](../../../docs/source_candidate_links.md#compare-historical-salary-endpoints)
to the same 25 salary rows. On Python 3.15.2, 54 focused tests
passed. The clean wheel and extracted source archive reproduced the
50 workbook amounts, selected annual comparisons and signed differences
from the earlier independent receipt exactly.

| Within the 67 dated wage candidates | Endpoints |
| --- | ---: |
| Only the selected amount matches | 22 |
| Selected and alternative amounts match | 8 |
| Only an alternative matches | 3 |
| Neither matches | 17 |

There were 76 comparisons including alternatives. The selected matches
were Victoria 4, South Australia 0, NSW 7, Queensland 9 and WA 10.
The alternative-only cases were V18 (earlier administration year),
X20 (Senior versus Step 5) and [X26](../../reviews/qld-eb11-workbook-reconciliation-20261106.md#medical-officer-classification-range)
(L29 versus L27). These candidates remain unresolved for actual use.

The crosswalk changes the candidate fingerprint. Removing that field
reproduced every previous data field, including the workbook lineage
and prices. All 99 files in the selected costing report matched.
Without the new options, both original file reports matched byte for byte.

### Salary matches across batches — 18 December 2026

- [x] Compare both workbook bounds against the selected wage batches.

The installed wheel from `3080765` reproduced the
[historical comparison](#historical-salary-comparison--18-december-2026)
and searched 54 [selected wage batches](../workforce-source-coverage_20261106/plan.md#additional-salary-sources--18-december-2026).
A separate decimal calculation checked every match and unmatched cell
against the retained workbook values. Eighteen focused tests passed on
Python 3.15.2. The existing candidate and file reports remained identical
byte for byte without the search option.

| Result for both bounds | Rows |
| --- | ---: |
| At least one shared source, trigger date and date basis | 14 |
| Matches only in different years | 3 |
| Neither amount matches | 8 |

The 55 matches cover 34 of 50 cells. Sixteen cells have several matches.
V19 is the only additional cell beyond the selected wages and their
reviewed alternatives. For D18 and D19 the lower amount matches July
2021 and the upper July 2022. D29 spans July 2022 and July 2023.
Both bounds remain unmatched for Victoria D4, D6 and D7 and South
Australia D10 through D14. None of these comparisons changes prices,
grade selection or eligibility.

### South Australian financial year replay — 18 December 2026

- [x] Compare nominal and printed changes across all ten workbook bounds.

The installed [calendar replay](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#financial-year-hypothesis--18-december-2026)
from `d12f39a` compared 15 candidates at ten cells. Applying a nominal
1.5% increase for 334 days (August) or 78 days (April) and rounding
once reproduced eight cells with the retained selections. Including
the higher grades at X10 and X11 reproduced all ten. Weighting the
two printed amounts instead reproduced eight including alternatives.

An independent integer calculation checked both methods at every
whole-day count from zero to 365. Both focused tests passed on Python
3.15.2. All 122 previous installed modules and the retained data inputs
were unchanged. The [adjacent sources](../workforce-source-coverage_20261106/plan.md#south-australian-adjacent-columns--18-december-2026)
support the comparison. It does not establish the original method or
change prices, classification, payment dates or the direct match count.

### Victorian advertised salary comparisons — 18 December 2026

- [x] Compare explicitly annual advertised amounts with the original salary cells.

The installed [follow-up command](../../../docs/source_candidate_links.md#compare-historical-salary-endpoints)
from `8ee0438` compared the 12 endpoints of six explicitly annual
advertisements against the workbook by state and exact cents. All
five matches across V4, V7 and X6 came from other jobs. Three ads
with no stated period stayed outside this comparison. See the
[retained source review](../workforce-source-coverage_20261106/plan.md#victorian-job-advertisements--18-december-2026)
for the outstanding evidence.

All 50 focused tests passed on Python 3.15.2. The 25 historical
comparisons stayed identical, including all selected grades and
alternatives. The source metadata changed the candidate hashes.
Removing only that metadata reproduced all other fields in both
exports. The file-verified selection retained 4,396 wage rows,
209 allowance rows and 99 matched files. The full candidate still
has one missing file. No wage or employment condition was approved.

### NSW nursing ordinary shifts — 18 December 2026

- [x] Price ordinary work across shift, weekend, holiday and July boundaries using the reviewed salary scope.

Implementation `bb591c6d3f3c` prices [ordinary shifts](../../../docs/unit_quote_cli.md#nsw-nursing-ordinary-shifts)
with the existing salary, holiday, meal and first-full-period checks.
The [source comparison](../workforce-source-coverage_20261106/plan.md#nsw-nursing-ordinary-shift-evidence--18-december-2026)
keeps eligibility open.

All 87 focused tests passed on Python 3.15.2, along with Ruff,
strict type checks and Bandit. The clean installed wheel agreed
exactly with a separate minute calculation on 1,176 two-hour shifts
across four employment cases, seven start dates, fourteen start times
and three salary years. All 154 weekday night comparisons matched
across fourteen fictional payroll calendars.

The installed CLI and API agreed on 36 roster entries, three holiday
cash cases and two shifts across July changes. Two, four and five
paid holiday hours used four, four and five premium hours respectively.
The second start on the same elected holiday failed without output.
Five prior availability, recall and rest outputs were byte-identical.
No historical workbook amount, source decision or PSA input changed.

### NSW nursing minimum payments — 18 December 2026

- [x] Separate worked time from the reviewed minimum balance and cancelled engagements across dated rates.

Implementation `364b5dd11925` separates [minimum payments](../../../docs/unit_quote_cli.md#nsw-nursing-minimum-payments)
from actual work and holiday premiums in the existing shift comparison.
The [source evidence](../workforce-source-coverage_20261106/plan.md#nsw-nursing-minimum-payment-evidence--18-december-2026)
leaves real eligibility and allocation decisions open.

All 93 focused tests passed on Python 3.15.2. Ruff, strict type
checks and Bandit passed. A clean installed wheel matched independent
calculations for 135 starts, 144 cancellation notices and four July
salary crossings. Notice checks covered the exact cutoff and one
microsecond on either side. All ten earlier ordinary minimum cases
matched for both worked value and pay.

The installed API and CLI agreed on seven fictional examples.
A missing allocation instant on a split short start failed without
output. Six previous shift results remained byte-identical.
The examples use the first two scheduled paid hours for a late
casual cancellation and require review of any unallocated balance.
No source, workbook or PSA input changed.

### NSW nursing worked overtime — 18 December 2026

- [x] Price actual full-time overtime before or after an ordinary shift and on rostered days off, carrying paid time through calendar changes.

Implementation `6ab66e751d89` adds [full-time cash overtime](../../../docs/unit_quote_cli.md#nsw-nursing-worked-overtime)
to the shift request. It reuses the recall calculation for elapsed
tiers, Sunday and holiday rates without the return minimum. The
[source review](../workforce-source-coverage_20261106/plan.md#nsw-nursing-worked-overtime-evidence--18-december-2026)
keeps eligibility and payroll decisions separate.

All 99 focused tests passed on Python 3.15.2. Ruff, strict type
checks and Bandit passed. Independent minute-by-minute calculations
matched every interval and total from the installed wheel across
482 fictional rosters. These comprised 210 paired extensions with
normal duty, 252 overnight day-off shifts, ten July salary changes,
two clock changes and eight part-day holiday cases. Each comparison
checked paid duration and absence of unworked additions.

The CLI and API agreed on nine examples. A post-shift extension with
no normal shift failed without output. Seven previous minimum and
cancellation files and one recall result remained byte-identical.
No workbook, PSA or source inputs changed.

### NSW nursing rest after worked overtime — 18 December 2026

- [x] Assess actual post-shift and day-off overtime, then price a reviewed response to a short break once.

Implementation `74fec897b94b` adds an optional
[rest window](../../../docs/unit_quote_cli.md#nsw-nursing-rest-after-worked-overtime)
to a full-time shift request. The
[award review](../workforce-source-coverage_20261106/plan.md#nsw-nursing-overtime-rest-evidence--18-december-2026)
covers the two windows and reviewed exceptions. The recall and
roster paths share the break and next-shift calculations.

All 98 focused tests passed on Python 3.15.2. Ruff, strict type
checks and Bandit passed. From a clean wheel, independent minute
counts agreed for 60 extensions across July salary changes, 24
day-off cases across both clock changes and two part-day holiday
cases. The checks included initial and revised deadlines, protected
time and the separate next-shift cost. All 86 original roster costs
and segments were unchanged by the assessment.

Ten CLI and API comparisons matched. A holiday confined to an unpaid
meal failed the holiday test without writing a result. Thirteen prior
CLI files for overtime, recall and rest remained byte-identical.
No workbook, PSA or source input changed.

### National award engagement comparisons — 18 December 2026

- [x] Link the national wage rows to reviewed engagement cases and distinguish roster and pay shortfalls.

Implementation `61b94ba60e1c` binds 21 named cases to the 12 national
wage rows across [eight held editions](../workforce-source-coverage_20261106/plan.md#national-award-engagement-evidence--18-december-2026).
The [comparison](../../../docs/condition_release_history.md#compare-engagement-length-and-paid-time)
keeps the duration and payment fields separate.

A clean Python 3.15.2 install matched the expected results one minute
below, at and one minute above each threshold, including every pairing
for cases with both measures. All 87 comparisons passed. For the six
cases with an explicit payment minimum, 24 separate fictional prices
matched the existing minimum engagement calculation at AUD 50 per hour
including the assumed loading.

The selected export verified 99 files for 4,396 wages and 209 allowance
rows. The full export still flagged the missing NT medical agreement.
Both exports preserved the prior wage and allowance entries, workbook
links and source decisions. Their data hashes changed with the additional
terms. After correcting Python round-trip handling of the loading,
all 72 focused tests, Ruff, strict types and Bandit passed. These
comparisons leave appointment eligibility and actual payments open.

### Health industry ordinary hours — 19 December 2026

Implementation `9eb6a5e7e917` joins the
[printed columns](../workforce-source-coverage_20261106/plan.md#health-industry-hourly-evidence--19-december-2026)
to the wage row. The [selector](../../../docs/condition_release_history.md#select-an-ordinary-hourly-rate)
chooses one inclusive amount. It leaves eligibility, day classification,
hours and payroll boundaries with the caller. Exact JSON revalidation
also preserves fractional leave terms during batch selection.

A clean Python 3.15.2 install matched 900 selections across the 45
private rows and five overlapping public cases, all 100 base amounts,
and rejected ten intervals past the transitional cutoffs. Fictional
three-hour weekday and weekend shifts reproduced AUD 109.17 for the
weekday snapshot and AUD 261.99 for both events through Python and the
CLI. All 76 focused tests passed. Private replay receipt SHA-256
`aba73074a28f333b0bdb109b3f3eea1b8cd394f3afa7b1285dbb77d631fb4186`.

The matched export verified 99 files for 4,397 wage references and 209
allowance rows. The full export has 4,544 and 251 respectively and
still flags the missing NT agreement AE534347. One extra receptionist
reference falls outside the workbook jurisdiction. All 25 salary
comparisons, source decisions and workbook links are unchanged.

Also compared full-time overtime profiles with the 180 prices in
C.1.4–C.1.6 and C.2.2. The four printed columns matched the tier
multipliers after rounding the hourly product to cents with half
cents rounded up. There were 52 half-cent ties across 26 rows.
This comparison leaves the exact ledger and payroll rounding policy
unchanged. No ordinary penalty was added to an overtime price.

### Health industry overtime and recall — 19 December 2026

Implementation `f0a1546ceec6` prices
[eligible overtime](../workforce-source-coverage_20261106/plan.md#health-industry-overtime-evidence--19-december-2026)
through the [Python and CLI interfaces](../../../docs/unit_quote_cli.md#health-industry-overtime-and-recall).
The NSW and national calculations share elapsed-time, holiday and tier
arithmetic. Each retains its source, wage basis and recall minimum.

On Python 3.15.2, 127 focused tests passed. A clean wheel reproduced
225 synthetic series of five duties across 45 pay points. Each series
included two separate returns, Saturday overtime, Sunday and a fictional
holiday. All 1,125 duty totals matched independent calculations. All five
CLI comparisons matched the API. The CLI rejected a casual request for
a printed table without creating output. Nineteen retained NSW CLI
outputs matched byte for byte.

For the two-hour weekday recall, 26 of 45 printed-price comparisons
were one cent higher than exact multiplication. The other 19 matched.
The selected grouping requires review of each fresh departure. Paid
shortfalls do not count as work. This does not resolve actual eligibility,
short-rest payments or the employer's rounding convention.
Private replay receipt SHA-256
`715a2596ec87c1dc3b09acc8474eb3059689a00fda268c10ad31751d3f650e78`.

### Health industry rest after overtime — 19 December 2026

Implementation `ae6dea2e0e0d` adds
[one following roster](../../../docs/unit_quote_cli.md#health-industry-rest-after-overtime)
to the cash overtime result. It uses the last actual duty end, checks
elapsed rest and separates directed, protected and ordinary time.
The [source review](../workforce-source-coverage_20261106/plan.md#health-industry-rest-evidence--19-december-2026)
identifies the limits of the ordinary pay assumption.

On Python 3.15.2, 37 focused tests passed. A clean wheel matched all
1,620 synthetic rosters across 45 pay points, three employment types,
four Schedule C columns and three rest outcomes. All four CLI examples
matched the API. A release in an unpaid gap failed without writing a
result. Five prior overtime CLI outputs matched byte for byte.
The replay does not decide individual entitlement, another interruption
of protected rest or arrangements for time off instead of payment.
Private replay receipt SHA-256
`74a925edb5161b1b742785e223b9fe4e985e68ad5eb4f8f3c309bf7d351fda3d`.

### Health industry time off — 19 December 2026

Implementation `8ec6755e2b43` reconciles
[one written agreement](../../../docs/unit_quote_cli.md#health-industry-time-off)
with the original cash comparator. The
[source review](../workforce-source-coverage_20261106/plan.md#health-industry-time-off-evidence--19-december-2026)
separates clause terms from allocation and expiry assumptions.

On Python 3.15.2, 43 focused tests passed. A clean wheel matched
1,125 synthetic agreements across 45 pay points, five employment and
price combinations, and five outcomes. The checks covered banked,
used, requested, expired and termination balances. Each case reconciled
cash, unused credits and used hours valued at the original rates.
All six CLI results matched the API. All nine previous rest and overtime
CLI outputs matched byte for byte. The CLI refused to bank the entire
two-hour minimum for a 30-minute recall without writing output.
The calculation excludes ordinary pay during leave and settlement
of past payments. Private replay receipt SHA-256
`54ccae21523c38e0513a8451c7e38af30a1c7fca6e0d86c40591a394c9d23469`.

### Health industry on-call replay — 19 December 2026

Implementation `8a0a470631fc` prices
[on-call periods and cash returns](../../../docs/unit_quote_cli.md#health-industry-on-call-allowance)
with the [reviewed allowance terms](../workforce-source-coverage_20261106/plan.md#health-industry-on-call-evidence--19-december-2026).
The Python 3.15.2 checks passed 49 focused tests and two additional
standby CLI cases. A clean installed wheel matched 450 synthetic rosters
across 45 pay points, five employment and price combinations and two
mixed-period choices. Each roster included four started blocks, five
separate returns, a Sunday and a fictional public holiday.

All 225 paired comparisons differed by AUD 26.22 in the allowance
alone. All six new CLI results matched the API. Fifteen previous cash,
rest and time-off CLI outputs matched byte for byte. A missing mixed
selection failed without creating a result. The grouping and interaction
remain scenario choices. Private replay receipt SHA-256
`1964a93cdd8166a7d78a7fc6bab74ec4138e098d072e8e1214aa44226be0ed64`.

### Health industry weekly allowance replay — 19 December 2026

Implementation `1e5d77551fe2` compares
[weekly prices and activity](../../../docs/unit_quote_cli.md#health-industry-weekly-allowances)
using [eight checked amounts](../workforce-source-coverage_20261106/plan.md#health-industry-weekly-allowance-evidence--19-december-2026).
All 54 focused tests passed on Python 3.15.2. A clean wheel matched
384 synthetic weeks covering eight shift counts, four interpreting
counts, six exposure histories and two rounding choices.

Separate periods of 301 minutes and one minute produced AUD 3.66
when rounded together and AUD 4.27 when rounded separately. The
four preceding weekly uniform payments averaged AUD 3.15 for the
21-day personal leave example. The 22-day and long service cases
excluded the allowance. All seven CLI examples matched the API, and
all 21 earlier health CLI results matched byte for byte. An activity
in the wrong week failed without creating output. The comparison
does not decide grouping or partial leave treatment for a worker.
Private replay receipt SHA-256
`3e315b3c49be1dcf1274924d0319d41287135286044288f071db5bf06e9d305b`.

### Health industry Schedule D import — 19 December 2026

Implementation `1ee8725d707a` retains the
[19 checked entries](../workforce-source-coverage_20261106/plan.md#health-industry-schedule-d-evidence--19-december-2026)
through the [existing allowance importer](../../../docs/condition_release_history.md#keep-weekly-conditions-separate-from-unit-prices).
Four regression cases reproduced the missing units and weekly bases.
The candidate and successor tests passed 69 cases on Python 3.15.2.
After splitting out a shared test fixture, all 16 affected cases passed.

In a clean installation, the fictional appointment reproduced the 12
unit prices with a reviewed first full period. Each attempt one day
early failed. The CLI matched the API for a snapshot and the dated
unit checks. The four weekly limits and three deductions could not
be quoted as positive payments. With the actual unresolved registry
none of the 19 entries yielded a direct quote.

| Private selection | Wage rows | Allowance rows | Matched files |
| --- | ---: | ---: | ---: |
| File-matched | 4,397 | 228 | 99 of 99 |
| All schedules | 4,544 | 270 | 99 of 100 |

The broader check returned the expected incomplete status. NT AE534347
remains missing. All earlier rows, 576 screening decisions, workbook
lineage and the default export stayed unchanged. The grid retains
rates and constraints. Heat and meal thresholds, tools, travel and
board still need appointment-specific decisions and rule checks.
Private comparison SHA-256
`7c00e99e65f2f732375b84f7d7b1dee2d3d3d20dac834c9f3d7ed2179abcc9cb`.

### Health industry activity replay — 19 December 2026

Implementation `4f639186de22` prices the
[reviewed activities](../../../docs/unit_quote_cli.md#health-industry-activity-and-board)
using [nine Schedule D entries](../workforce-source-coverage_20261106/plan.md#health-industry-activity-evidence--19-december-2026).
All 60 focused health and units CLI tests passed on Python 3.15.2.
The clean installation matched 159 independent comparisons using the
retained grid. These comprised 96 heat cases, 26 meal cases, 15 tool
and board combinations, 16 travel cases and six CLI comparisons.

The combined example produced AUD 61.125 in positive amounts and
AUD 59.76 in reductions, leaving AUD 1.365. The 20 minutes of paid
rest remained separate. A shift crossing the spring clock change
used elapsed time. All 28 earlier health CLI outputs matched byte
for byte. Three invalid CLI requests failed without creating output.
They covered unresolved meal provision, overlapping weeks and a
future observation. Workbook inputs, candidate eligibility and
historical payroll status are unchanged. Private replay SHA-256
`ad79722d289f6a190804ae288c0381a23e0c3c306784a42495a50e1b01addc11`.

Review found that adjacent heat groups failed even when the rate
changed. The regression failed before `d26c6d058510` and passed
afterwards. All eight selected activity tests passed. The corrected
installation reproduced the original 159 comparisons and 28 prior
CLI outputs. Two additional CLI checks brought the total to 161.
After two hours at 45°C, moving directly to 47°C for two hours
gave AUD 2.68 and no rest. One extra minute at 47°C gave AUD 3.41
and 20 minutes of paid rest. Overlaps, same-band splits and adjacent
meal groups still failed as required. Corrected private replay SHA-256
`81bc31d18a3e2ce0da611eb82d87475431149d40ffe00d8d383ce32558335d8f`.

### Health industry expense replay — 19 December 2026

Implementation `18b57ba6c285` checks
[five clause 23.3 expense types](../workforce-source-coverage_20261106/plan.md#health-industry-expense-evidence--19-december-2026)
through the existing [assignment expense ledger](../../../docs/assignment_costing.md#health-industry-expenses).
The original request failed on unknown claim evidence. Two more tests
exposed numeric values passing as booleans. All three passed after
the fixes. The focused assignment, request and reimbursement run passed
102 tests on Python 3.15.2.

The clean installation matched 18 variants in each of two modes.
The test changed the hourly rate from AUD 50 to AUD 60 at local
midnight. Only the second assignment had fictional award coverage.
All expenses arose at midnight and posted a day later. The snapshot
priced two hours at AUD 60. Dated activity priced one hour at each rate.

| Fictional claims | Expenses (AUD) | Snapshot total (AUD) | Dated total (AUD) |
| --- | ---: | ---: | ---: |
| One per clause group | 55/3 | 415/3 | 385/3 |
| All 18 variants | 66 | 186 | 176 |

All four CLI totals matched the API exactly. Five requests failed
without output for an uncovered instant, missing telephone receipt,
travel above the agreed standard, unequal amounts or early posting.
Four earlier assignment outputs and eight health activity outputs
matched byte for byte. This exercise covers declared expenses only.
Workbook lineage, source applicability and PSA assumptions are unchanged.
Private comparison SHA-256
`317857ca6c066b7d50e9aad3371bde7ce52f5924de844d93a965476657e30639`.

### Health industry annual leave replay — 19 December 2026

Implementation `7806f9d0f5b8` applies the
[reviewed leave inputs](../../../docs/unit_quote_cli.md#health-industry-annual-leave)
to [one complete period](../workforce-source-coverage_20261106/plan.md#health-industry-annual-leave-evidence--19-december-2026).
The new tests first failed on the missing request. After implementation,
64 focused tests passed and one caught changed wording on an overlapping
time-off agreement. Restoring the previous diagnostic cleared that test.
All six selected leave and agreement tests then passed on Python 3.15.2.

The clean install matched 88 comparisons across employment type,
ordinary pay basis, hourly rate basis and roster, plus five CLI cases.
Amounts below are exact AUD under fictional appointment assumptions.

| Case | Ordinary pay | 17.5% of minimum | Forgone penalties compared | Total |
| --- | ---: | ---: | ---: | ---: |
| Friday to Saturday, above award, printed | 130 | 20.377 | 37.86 | 167.86 |
| Same roster, exact percentages | 130 | 20.377 | 37.843 | 167.843 |
| Add eight ordinary hours and use minimum pay | 349.32 | 61.131 | 37.86 | 410.451 |
| Two weekend hours, non-shiftworker | 58.22 | 10.1885 | 0 | 68.4085 |
| Minimum pay, one Saturday holiday hour excluded | 87.33 | 15.28275 | 23.30 | 110.63 |

All 36 earlier health CLI outputs matched byte for byte. Six invalid
requests produced no output. They covered casual employment, overlap,
incomplete history, conflicting base evidence, future observation and
an inconsistent shiftworker declaration. No appointment, source status,
leave balance, workbook input or uncertainty assumption changed.
Private comparison SHA-256
`f4b682f6a020f0a56055c929da992aae83f300dac65f0c1ed3f03853e0e00cdc`.

### Health professional wage replay — 19 December 2026

The [selector](../../../docs/condition_release_history.md#select-a-level-1-health-professional-wage)
in commit `e1c0125` uses the reviewed Level 1 qualification and completed
years. It returns a candidate from the existing table. The
[source review](../workforce-source-coverage_20261106/plan.md#health-professional-wage-evidence--19-december-2026)
records the separate translation and payroll checks.

On Python 3.15.2 the 64 focused tests passed. A clean installation
outside the checkout matched the following private comparisons.

- Forty selections covered zero through seven completed years at each
  of five AQF levels and reached all 20 Level 1 rows.
- All 280 quotes matched exactly. Each row supplied two printed minimum
  amounts and four hourly columns for each of full-time, part-time and
  casual employment. Full-time and part-time used the same printed table.
- Five requests were rejected for transition review, missing payroll
  evidence, an early start, a knowledge date before retrieval or a
  mismatched row fingerprint.

The illustrative first full period began on 5 October. The example
does not establish an employer's pay calendar. The workbook, candidate
amounts, source decisions and uncertainty assumptions are unchanged.
Private comparison SHA-256
`e4b88048ee6417d7e42767335421d327687130ec899579222a4edff2a05da5ab`.

### Health professional retained minimum replay — 19 December 2026

Commit `c03cbea` compares the translated and previous minimum in one
[reviewed unit](../../../docs/condition_release_history.md#compare-a-retained-health-professional-minimum).
The [source check](../workforce-source-coverage_20261106/plan.md#health-professional-retained-minimum-evidence--19-december-2026)
covers the 12 previous points in Schedule J.4.3.

A clean Python 3.15.2 installation reproduced all 244 earlier
highest-quote comparisons. Each unit covered 118 printed examples and
four assumed J.4.2 translations. In each unit the translated amount won
99 times, the retained amount won 21 times and the two amounts tied
twice. Eight invalid or incomplete requests were rejected.

| J.4.1(n), previous Level 2 point 4 | Retained AUD | Translated AUD | Selected AUD |
| --- | ---: | ---: | ---: |
| Sixth year, hour | 43.98 | 43.67 | 43.98 |
| Seventh year onward, hour | 43.98 | 46.18 | 46.18 |
| Sixth year, full-time week | 1671.40 | 1659.30 | 1671.40 |
| Seventh year onward, full-time week | 1671.40 | 1755.00 | 1755.00 |

The installed wage importer added a separate private batch to the
successor export. The selection with 99 matched source files now has
4,409 wage rows including 12 retained minima and 228 allowance rows.
The full selection has 4,556 wage rows and 270 allowance rows. One of
100 source files remains unavailable. All 25 salary match rows were
unchanged. The other-jurisdictions count increased by 12 and the default
export remained byte-identical. No candidate was accepted for payroll.
Private comparison SHA-256
`8d8b3cdf384c8e758e625b91357fbb25a599641dea689c2e5abeb21889d9489e`.

### Credited progression replay — 19 December 2026

The [published hours check](../../../docs/condition_release_history.md#check-credited-hours-for-a-pay-point)
in commit `ca6edfc` shares the exact cumulative calculation with the
existing same-day commencement rule. It reports a threshold date.
The separate commencement rule retains its own applicability checks.

The clean Python 3.15.2 wheel exercised six [published steps](../workforce-source-coverage_20261106/plan.md#credited-progression-evidence--19-december-2026)
for part-time and casual appointments. The 36 fictional histories
covered 0.01 hours below, exactly at and 0.01 hours above the published
threshold. All 24 earlier support comparisons matched. For credits
starting on 1 January on weekdays only, the nursing threshold was
reached on 10 November and the other thresholds on 16 November.
The 22 refusals included wrong points, incomplete histories, full-time
service, final pay points and rules based on qualifications or continuous
service. No automatic promotion or change in wage was applied.

The private candidate adds four progression links. The previous 4,409
file-matched wage rows, 228 allowance rows and all salary matches stayed
unchanged. The full candidate retains the outstanding NT file gap.
The default export was byte-identical.
Private comparison SHA-256
`3788f7ad5edcbed71c4c95f34f414153a02c436d6f211e4f0afbc905f0f8e2cd`.

### Annualised wage replay — 19 December 2026

Commit `6ee86ee` applies the existing whole-window comparison to
[annual or shortened intervals](../../../docs/annualised_pay.md#annual-and-shortened-reviews).
The first regression check exposed the missing entry point. All 41
affected tests passed and the two affected tests passed again after
the cycle and end-date checks changed. Ruff, strict typing and Bandit passed.

An installed Python 3.15.2 wheel matched 48 independently grouped daily
fixtures across Brisbane and Sydney, two cycle types and two alignments.
They included 365 and 366 days, the fourth anniversary of a leap-day
start, both early-end causes and a one-day review. No period amount
was prorated. The fixed fortnight settlement convention stayed separate.

The [held-edition check](../workforce-source-coverage_20261106/plan.md#annualised-wage-evidence--19-december-2026)
matched 108 pairs of excess-hour results across six classification
routes and two cycle types. Explicit fictional unit prices reproduced
the exact separate amounts. The installed run rejected 20 unsupported
requests, including an attempt to price against the unresolved award.
The default export, both private successor exports and both source-file
reports were byte-identical to the preceding replay. Actual coverage,
allocation of excess hours to rates and settlement remain unverified.
Private comparison SHA-256
`73d306d3457f6a720d9b82d2fb940714e01e6824d7a688208935d04fc63eded6`.

### NT community language replay — 19 December 2026

Commit `b72a108` extends the [annual allowance command](../../../docs/unit_quote_cli.md#community-language-allowance)
with one tier selector and separate commencement checks for the
[two agreements](../workforce-source-coverage_20261106/plan.md#nt-community-language-evidence--19-december-2026).
The initial three regression cases reproduced the unsupported request.
After separating source and amount selection, the 32 annual allowance
tests, strict typing, Ruff and Bandit passed.

The installed Python 3.15.2 wheel matched 32 fictional annual references
across two tiers, two agreements, ordinary additional communication and
eligible paid leave. The dates were agreement commencement, 12 and
13 August and 31 December 2026. The CLI matched all eight API checks
across the August change. There was no inferred payment or claim.
The run rejected 34 unsupported cases including two CLI failures with
no output file. Direct and calendar pricing still rejected each of the
20 comparison entries. The default export, both private successor exports
and both file reports remained byte-identical. Actual payroll approval,
testing exceptions and coverage decisions remain outside this result.
Private comparison SHA-256
`0561186418a7d8976786564426b927a8b223b08e3e946455977ab472e80e050d`.

### NT health duty replay — 19 December 2026

Commit `2291d67` adds [two annual cases](../../../docs/unit_quote_cli.md#nt-health-duties)
with the same payroll calendar and price checks. See the
[Schedule 3 evidence](../workforce-source-coverage_20261106/plan.md#nt-health-duty-evidence--19-december-2026).
The three initial regression tests failed on unsupported case tags.
The updated file passed 36 tests, strict typing, Ruff and Bandit.

The clean Python 3.15.2 wheel matched both fortnights starting
30 July and 13 August. Per date, the synthetic run checked 12 salary
points with a P2 row 5 floor, 11 with a row 6 floor and two assistant
qualification routes. All 50 exact calculations matched. Ten CLI
results matched the API. Twenty invalid cases failed, including two
CLI partial periods with no output. Both pricing routes still refused
each of the ten comparison entries. Eight language examples, the
default export, both successor exports and both file reports remained
byte-identical. No progression, actual payroll, part-period treatment
or additional overtime was inferred.
Private comparison SHA-256
`17a986a29d8f7e70d91f401e571f304c0842cd4bee91c2f6ef179b7a05f437bb`.

### NT health event replay — 19 December 2026

Commit `114dd13` shares the NT payroll calendar and Schedule 3 scope
with the [annual calculation](#nt-health-duty-replay--19-december-2026).
The [event command](../../../docs/unit_quote_cli.md#nt-health-events)
maps each reviewed event to one quantity in the existing pricing ledger.
The [source review](../workforce-source-coverage_20261106/plan.md#nt-health-event-evidence--19-december-2026)
records the duplicate printed clause and the separate eligibility text.

The new test first reproduced the missing module. After implementation
68 event, annual and CLI tests passed, along with Ruff, strict typing and
Bandit. The clean Python 3.15.2 wheel matched 30 charges across ten
synthetic CLI runs, including the agreement start, both sides of the
August change and year end. It rejected 40 invalid requests, including
four duplicate CLI cases without output. Both original pricing paths
still rejected all 20 comparison entries. Eighteen prior CLI examples,
three exports and two file reports remained byte-identical.

Duplicate checks cover this request and the supplied prior IDs.
No persistent payroll history, salary interaction or high-cleaning
entitlement was inferred. Private comparison SHA-256
`ce89e709c2d9348a33045f41365adb19ce59171416bd906f680a4e1c4e5cb8c8`.

### NT hourly and weekly replay — 19 December 2026

Commit `688ecc7` extends [NT events](../../../docs/unit_quote_cli.md#nt-hourly-groups-and-weeks)
using the existing exposure interval, started-unit and quote calculators.
The [eight time rows](../workforce-source-coverage_20261106/plan.md#nt-hourly-and-weekly-evidence--19-december-2026),
[four occurrence rows](#nt-health-event-replay--19-december-2026)
and [two annual rows](#nt-health-duty-replay--19-december-2026)
now have bounded 2026 calculations for all 14 Schedule 3 rows in the
retained Schedule 11 Part B table. This count excludes salary top-ups,
other schedules and any broader interaction or payroll determination.

Seven initial cases failed before the change. After implementation
101 focused tests, strict typing, Ruff and Bandit passed. On Python
3.15.2 the clean wheel matched 35 amounts in 18 CLI runs across the
eight rows, including commencement, the August boundary and year end.
All 52 invalid requests failed, including four CLI duplicate cases
without output. Both comparison pricing routes still refused all 40
entries. The 28 prior annual, language and event CLI results, three
exports and two file reports remained byte-identical.
Private comparison SHA-256
`dbc3c374a4445317f05eb7cee2b7b93877a7136e1021056af73260efb3d095c5`.

### NT special functions replay — 19 December 2026

Commit `1d41820` adds an [installed PH2 comparison](../../../docs/unit_quote_cli.md#nt-special-functions)
with [point and rule checks](../workforce-source-coverage_20261106/plan.md#nt-special-functions-evidence--19-december-2026).
The usual cost, ordinary and overtime differences, and final cost
remain exact. Changing duties preserves elapsed overtime. A separate
mixed assignment replaces the day once. The comparison excludes
separate attendance, cross-midnight work and other salary additions.

The missing-module test failed first. After implementation 89
focused tests, strict typing, Ruff and Bandit passed. On Python
3.15.2 the clean wheel matched independent minute calculations for
61 cases, including all nine point pairs at four dates, and 21 CLI
runs. All 42 invalid requests failed. The 46 earlier CLI results,
three exports and two file reports remained byte-identical. The
existing missing-source report remains open.
Private comparison SHA-256
`9276ebe8180047f57d485a2ade305c7e2d7e149677417dfbac393fc709d5d7fd`.

### NT separate attendance replay — 19 December 2026

Commit `a638116` shares the calculation of overlapping attendance
caps with the medical comparator. The [PH2 command](../../../docs/unit_quote_cli.md#nt-separate-overtime)
uses its own [eligibility, salary, divisor and minimum rules](../workforce-source-coverage_20261106/plan.md#nt-separate-attendance-evidence--19-december-2026).
No minimum can reduce actual earnings. Every contiguous group limits
the total extra payment, so overlapping gaps cannot be paid twice.

The missing import failed first. All 65 focused tests passed with
strict typing, Ruff and Bandit. A clean Python 3.15.2 wheel agreed
with exhaustive allocation of half-hour units for 1,884 synthetic
series under both comparison bases. The bases differed for 166
series. Another 20 examples covered three points at four dates
and mixed restrictive returns across four rate settings. All 3,788
comparisons agreed with their selected basis. The installed check
included 20 CLI runs and rejected 21 invalid requests. The 67 prior
CLI outputs, three exports and two file reports were byte-identical.
Cross-midnight and tiered series still require review.
Private comparison SHA-256
`1dc6524cf3b35619bf11bf1f8c4db48f6cd513760172771eac6045b65d5b88f0`.

### Price comparison with the same options — 19 December 2026

- [x] Isolate missing sources from optional workbook comparisons.

At `dca1ecf10b0f`, the installed Python 3.15.2 command reproduced the
[earlier exclusion](#cost-candidate-comparison--18-december-2026).
With the same crosswalk options, removing the three batches for the
missing NT medical agreement AE534347 reproduced the selected data
exactly after recomputing the digest. Removing the corresponding
dependencies and updating the digest and status also reproduced the
file report. All 89 retained wage and allowance batches matched.

| Selection | Wage rows | Wage amounts | Allowance rows | Allowance amounts |
| --- | ---: | ---: | ---: | ---: |
| Full | 4,556 | 4,957 | 270 | 616 |
| File-matched | 4,409 | 4,810 | 228 | 411 |
| Excluded | 147 | 147 | 42 | 205 |

The file-matched data digest starts with `0b1f0cdf52e4`. Adding
`--salary-crosswalk --salary-matches` changes it to `55df4ba313a8`.
The two historical comparisons add workbook references to 18 existing
sources. They change no file status, wage or allowance. The
[price review](../workforce-source-coverage_20261106/plan.md#price-checks-against-page-images--19-december-2026)
covers both selections of the same 5,221 amounts. Continue to withhold
the ten [amounts with unresolved units](#allowances-without-a-verified-unit--18-december-2026)
from direct pricing.

### NT overnight attendance replay — 19 December 2026

Commit `84eb927f6787` adds [tiered and overnight returns](../../../docs/unit_quote_cli.md#tiered-and-overnight-returns)
to the PH2 comparison. The existing calculation still limits overlapping
minimum payments. When the [reviewed schedule](../workforce-source-coverage_20261106/plan.md#nt-overnight-attendance-evidence--19-december-2026)
changes, it reprices each continuous span from its start. Actual work
keeps its own dates and quotes. No appointment was approved.

Six initial cases failed on the previous interface. All 49 focused
tests passed on Python 3.15.2, including the August salary change
and a single microsecond above the first tier. Ruff, strict typing
and Bandit passed. The installed wheel reproduced 87 earlier CLI
results byte for byte.

An independent half-hour calculation matched 4,004 synthetic cases
across 11 pairs of schedules, two weekly hours bases, all three PH2
points and both comparators. It priced one to three visits and
bounded extra pay by the available room under the overlapping caps.
The comparison included 22 installed CLI runs.

- In 1,688 of 3,080 repeated series, adding the visits and gaps
  priced separately gave a different cost from uninterrupted work.
- The final payments differed between `actual_time` and `one_minimum`
  in 480 of 2,002 pairs. These counts describe the test inputs only.

Private comparison SHA-256
`69e8ad3222e9bb07f15f0bc5d4c135bbfbb598b2c2a77d05f8b5e29096d4d493`.

### NT roster replay — 19 December 2026

Commit `1459a090c63c` combines the [standby and next-duty comparison](../../../docs/unit_quote_cli.md#nt-health-roster)
with existing overtime limits. A separate option checks paid breaks
on continuous extensions. The [source review](../workforce-source-coverage_20261106/plan.md#nt-roster-evidence--19-december-2026)
records the exclusions. Appointment and operational review remain open.

Seven new cases failed before implementation. All 90 focused tests
passed on Python 3.15.2. Ruff, strict typing and Bandit passed. The
clean wheel reproduced 109 previous CLI outputs byte for byte.

- An independent half-hour calendar matched 75 synthetic roster
  comparisons, including a salary change, short and mixed returns,
  overlapping exclusions, directed work and unpaid time.
- A minute calculation matched 22 standard break cases at the
  ordinary and mixed-day rates. The 97 comparisons included 14 CLI
  runs. In the worked roster, direction until 09:00 added one base
  hour. The protected absence preserved the remaining seven hours.

Private comparison SHA-256
`4f5166132b9e4488bc6c77cb2f72fde639384b2dfb86c7a433fa0c8083c9d62e`.

### NT ordinary shift replay — 19 December 2026

Commit `e7b12033a0c7` adds [PH2 shift premiums](../../../docs/unit_quote_cli.md#nt-ordinary-shift-premiums)
using the existing calendar, interval and dated quote calculations.
The [source review](../workforce-source-coverage_20261106/plan.md#nt-ordinary-shift-evidence--19-december-2026)
records the conflicting cross-reference and assumptions. Operational
use remains subject to that review.

The CLI initially rejected the new mode. All 95 focused tests passed
on Python 3.15.2. Ruff, strict typing and Bandit passed. A clean wheel
reproduced 123 earlier CLI results byte for byte.

An independent minute calculation matched 21 shift patterns at all
three points and both weekly bases. The four-shift example and two
choices for competing Sunday shifts brought the count to 129 exact
comparisons, including 14 CLI runs. The two Sunday choices produced
13.75 and 14 equivalent base hours of additions respectively.
The calculator requires the decision and preserves paid hours.

Private comparison SHA-256
`598bbdd32e6bfdb1b63c0bc87ee6b26fcbc23f73dec3ee257b986bdccef72e80`.

### NT short-notice replay — 19 December 2026

Commit `4b788e308227` extends [ordinary shifts](../../../docs/unit_quote_cli.md#nt-short-notice-shift-changes)
with a comparison against the original roster. The [source review](../workforce-source-coverage_20261106/plan.md#nt-short-notice-evidence--19-december-2026)
sets out the decisions that still require confirmation.

Two change cases failed before implementation. A further test exposed
a holiday balance priced before a salary rise. The corrected calculation
uses the first retained actual holiday portion when available. All 102
focused tests passed on Python 3.15.2. Ruff, strict typing and Bandit
passed. A clean installation reproduced the 14 earlier ordinary shift
CLI results byte for byte.

An independent minute calculation matched prices and hours in 17
fictional scenarios at three salary points and two weekly bases.
The 102 comparisons included 17 CLI runs. They covered both sides
of a roster, an unpaid gap, successive changes, agency knowledge,
the seven-day boundary, midnight, weekend and holiday rates, a salary
change and both holiday minimum choices. The two-day example produced
three substituted hours on the first day and none on the second.

Private comparison SHA-256
`f91d957fe20186377411480401e9d9b959323e7111ea18b86ed722c83b4fadfb`.

### NT dental duty replay — 19 December 2026

Commit `693782de3712` accepts [dated duty times](../../../docs/unit_quote_cli.md#nt-dental-assistant-duty-times)
in the existing T1 comparison. The [source check](../workforce-source-coverage_20261106/plan.md#nt-dental-duty-evidence--19-december-2026)
keeps Saturday premiums and other entitlement decisions separate.

Two examples initially failed on duty input. Review of `187e21df0f36`
caught an alternative weekday duty that passed without a meal.
The regression reproduced it with a continuous 09:00–15:45 duty.
The fix checks the longest uninterrupted period even when no meal
is recorded. All 57 focused tests, Ruff, strict typing and Bandit
passed on Python 3.15.2. A clean wheel reproduced all ten previous
dental outputs byte for byte.

The 56 full-week comparisons covered seven salary points, four
columns and two timing patterns. Three additional weeks crossed
both the August salary change and a fictional advancement to point
three. All 354 daily costs matched a separate calculation using
27 quarter hours per weekday and 12 on Saturday, out of 147 per
week. Eleven of the 59 weeks also ran through the installed CLI.

Private comparison SHA-256
`b357dc4bb07bb250664c071decc46bf69562c2d763d3649d7090942ee6f637bf`.

### Payments across cap windows — 19 December 2026

The [general superannuation example](../../../docs/period_contributions.md#price-the-australian-general-super-guarantee)
uses the existing posted-payment ledger once per window. At `beee4b4`
a clean installation reproduced AUD 6, 7,500 and 32,499.60 across
the March, April and July windows. The opening balance applies only to
the first. The test retains earned dates, excluded postings and empty
windows. It rejects a repeated identity across quarters, padded component
names, absent scope, conflicting time zones and missing years or bases.

The [dated source comparison](../workforce-source-coverage_20261106/plan.md#general-cap-evidence--19-december-2026)
and [timing sensitivity](../workforce-modernization_20261106/plan.md#quarterly-payment-timing--19-december-2026)
used explicit fictional appointments. Each of 1,200 quarters agreed
exactly with both an independent rational calculation and the original
one-window API. The default bundle and the combined salary and super
crosswalk matched the prior installation byte for byte. The 62 focused
tests passed along with Ruff, strict typing and Bandit. Employer
provisions, actual payroll evidence and remittance deadlines remain
separate checks.

Private comparison SHA-256
`4926e3f8acf4b4a15ced0f6577a705e568b37e4b166b5d1bd4a64502f4a77ea7`.

### Queensland adjustment replay — 19 December 2026

At `64dbab9` the [prior-year comparison](../../../docs/period_contributions.md#queensland-one-off-contribution-comparison)
uses the existing adjustment ledger. It distinguishes earnings, employer
contributions and any earlier credit for the same adjustment. Two failing
cases first showed that the comparison was unavailable. Review also
found that a literal true field could accept the integer 1. The strict
Boolean check now rejects it. All 53 focused tests passed with Ruff,
strict typing and Bandit on Python 3.15.2.

The clean wheel used the [checked source](../workforce-source-coverage_20261106/plan.md#queensland-adjustment-evidence--19-december-2026)
and matched all [120 comparisons](../workforce-modernization_20261106/plan.md#prior-year-credit-sensitivity--19-december-2026)
exactly, even with decimal precision set to four digits. In all 90 cases
with credits at or below the target, adding the calculated remainder
as a prior credit gave a zero balance. All 30 excess cases retained the
negative difference and zero remaining. The default bundle and combined
salary and superannuation crosswalk were byte-identical to the previous
installation.

Private comparison SHA-256
`6e2786abfe8d32bf602a4cf6a348403461499b78066f1bc9ddb36c06c19203d5`.

### NT clinical advice replay — 19 December 2026

The [telephone mode](../../../docs/unit_quote_cli.md#nt-clinical-advice-by-telephone)
in `ad89e01358d5` prices one unit per reviewed period.
It delegates the complete series of workplace returns to the existing
medical overtime calculator. A review found that surrounding spaces
could disguise a duplicate attendance ID. The comparison now trims
spaces and preserves the submitted ID in the result.

The clean Python 3.15.2 wheel matched **744/744** exact comparisons
across 31 classifications, the four usable schedule columns and six
fictional attendance patterns. Each combines Night (zero calls) with
Day/Night (seven calls). Independently add the two printed rates to the
annual salary times `6 / (313 × 38)` times the following paid hours and
multipliers.

| Required return | Paid hours | Multiplier |
| --- | ---: | ---: |
| None | 0 | 1 |
| Weekday, no work | 3 | 1.5 |
| Two half hours within two hours, actual-time ceiling | 2 | 1.5 |
| Same returns, one minimum retained | 3 | 1.5 |
| Four hours Saturday | 4 | 2 |
| Quarter hour on an assumed public holiday | 3 | 2.5 |

Of these, 24 CLI runs matched the complete calculated results for MO1
and SMO9 across all four columns with no return and both repeat cases.
Three invalid requests (duplicate period, different digest and unrelated
duty) each failed without an output. Five existing NT command results
were byte-identical. The three affected test files passed 71 tests.

Private comparison SHA-256 `19efee12bb21d7f0d68cd572135e817bff2910ea7d6771805a75e7d4ece6b9f6`.
The [source comparison](../workforce-source-coverage_20261106/plan.md#nt-advice-and-second-roster-evidence--19-december-2026)
records the missing original and separate annual allowance. These
examples assume effective dates and eligibility. No default rate,
workbook result or real appointment was changed.

### Direct hourly minimum replay — 19 December 2026

Commit `f99576750237` shares source checks, the local-day
boundary and exact elapsed time with the existing annual salary path.
The [hourly quote example](../../../docs/unit_quote_cli.md#direct-hourly-minimum)
uses the published gross cash rate directly. Compare each endpoint with
both [assumed minimums](../workforce-source-coverage_20261106/plan.md#anu-professional-engagement-evidence--19-december-2026)
for 20, 60, 150, 180 and 240 minutes. For the last case finish at midnight.

The clean Python 3.15.2 wheel matched 20/20 CLI results using the greater
of elapsed and guaranteed seconds times the rate divided by 3,600.
For 150 minutes the unrounded lower and upper amounts were AUD 189.20
and 198.675 with a one-hour minimum, or AUD 227.04 and 238.41 with a
three-hour minimum. Eight invalid requests produced no output, including
one ending a microsecond into the next date. The earlier ANU snapshot
and events, NSW dental minimum and tiered minimum outputs matched their
previous installed versions byte for byte. All 38 focused tests passed.

Private comparison SHA-256 `eeb0c093e920ae12ef3fbbb7a64b01d4171bea53fe17b0316994188dd398578c`. The simulated eligibility
decisions cannot establish an actual worker's terms.

### Dated allowance example replay — 19 December 2026

Implementation `369cff67d449`. On a clean installation, a fictional
eligible appointment from 17 to 31 October 2021 (end excluded) used
the [dated example](../../../docs/condition_release_history.md#a-dated-annual-example-for-one-allowance).
The CLI and API both reproduced $712.40 a year for 30.4 of 76 hours.
With 26 payments the result displays as $27.40. Both 313/12 and
26.089 reproduce $27.31. The printed cents leave the divisor open.

The original export reproduced byte for byte. Adding the example
changed only its row and the input and data fingerprints. All 99
selected files matched and the verification report identified C42 as
the example source. The new data SHA-256 is
`66a422de4121dafccb147575cc7871af8e6c036c9b273f2ef65643521c4695a0`.
Workbook cells R22:R25 still match the later $1,826 numerically.
Their reference unit and appointment coverage remain unresolved.
The focused candidate, divisor, bundle and periodic tests passed
(106 cases). No live release was approved.

### Queensland period salary replay — 19 December 2026

Implementation `307b2db` reuses the [paid contribution ledger](../../../docs/period_contributions.md#queensland-contributions-on-period-salary).
For comprehensive membership compare both totals once per pay period.
Keep losing amounts, ties and excluded payments visible. A test caught
a later employer-scoped capture passing the register's knowledge check.
The calculation now checks both dates and only the sources used.

On a clean Python 3.15.2 installation all 2,520 period prices in the
[timing comparison](../workforce-modernization_20261106/plan.md#queensland-loading-timing--19-december-2026)
matched independent rational arithmetic. Twelve invalid requests failed,
including unresolved scope, changed source bytes or hashes and an
unclassified payment. Both the default and combined salary and
superannuation exports matched the prior installation byte for byte.
The 65 focused tests, Ruff, strict typing and Bandit passed.
No real appointment, employee contribution or payment was verified.

### Queensland accumulation check — 19 December 2026

At `d2d23bf` the [optional membership argument](../../../docs/period_contributions.md#check-a-queensland-accumulation-row)
checks the declaration against the payroll employer and the requested
arrangement. The existing ledger still checks dates, verified source
scope and the calculation. It does not infer a member's choice.

A clean Python 3.15.2 wheel crossed nine valid employee categories
with seven price scenarios. On $1,000 ordinary salary and a $100
shift loading the 24 compatible cases returned $140.25 for part 1,
$121 for basic and comprehensive rates through 4%, and $127.50 for
comprehensive at 5%. All 39 incompatible choices failed. A casual
transfer declaration failed before pricing. The [source check](../workforce-source-coverage_20261106/plan.md#queensland-employer-rows--19-december-2026)
retained the distinction between approval and election.

The two workbook exports matched the preceding installation byte
for byte. The 76 focused tests and one additional Griffith test passed
with Ruff, strict typing and Bandit. No appointment was qualified.

### Development claim replay — 19 December 2026

At `d60d5af` the [historical claims API](../../../docs/condition_release_history.md#compare-development-claims-with-workbook-limits)
reuses the ordered expense ledger and shared device limits. Review
caught an unrelated R4 source requirement when pricing R8. Each
comparison now requires only the selected editions. The existing
25-cell export still checks them all.

On a clean Python 3.15.2 wheel, 60 cases covered five Victorian
schedules, four SA appointments and three NSW fractions with two
device balances. Cross each with two prior-use and two carry amounts.
For each prefix of the three claims, cap eligible device spending
before combining it with the course. Apply the remaining overall
limit, then difference consecutive cumulative costs. All 180 claim
amounts and final device balances matched exactly. An initial AUD
6,000 prior-use input exceeded the seven-hour Victorian benchmark and
was rejected. The valid grid used AUD 100 and 5,500.

All 16 development tests and 31 existing reimbursement tests passed,
along with Ruff, strict typing and Bandit. Default, development-only
and combined exports matched the prior installation byte for byte.
No [historical appointment](../workforce-source-coverage_20261106/plan.md#development-balances--19-december-2026)
was approved. The [sensitivity comparison](../workforce-modernization_20261106/plan.md#development-expense-sensitivity--19-december-2026)
keeps annual allocation separate from spending.

### Specialist pay replay — 19 December 2026

At `aece73d` review caught a changed E26 label that left the amounts
intact. The [comparison](../../../docs/condition_release_history.md#compare-specialist-salary-and-development-pay)
now checks the grade, allowance, endpoints and midpoint formula.
All 31 workbook development tests passed with Ruff, strict typing
and Bandit. The default, development and combined exports matched
the earlier installation byte for byte.

A clean Python 3.15.2 wheel matched 462 comparisons against the
[printed tables](../workforce-source-coverage_20261106/plan.md#specialist-pay-sources--19-december-2026).
For Queensland cross 12 points and two employer types with the first
and last day of four intervals beginning 1 July and 1 September 2022,
1 March and 2 June 2023. For WA cross nine years, five employers and
three declaration types with the first and last reviewed day.

For the three Queensland changes at each grade and a fictional WA
A-to-B change on 1 March at each increment, assign the pair to a
synthetic release. Use 52 times 38 or 40 paid hours respectively.
All 90 one-hour snapshots matched the exact subtotal divided by
paid hours. All 45 two-hour activities across local midnight matched
the sum of the two snapshots. These illustrative divisors establish
neither pay-period rules nor private receipts. See the
[workbook effect](../workforce-modernization_20261106/plan.md#specialist-pay-sensitivity--19-december-2026).

### Victorian pharmacy replay — 19 December 2026

At `d58d88c`, 44 tests passed across `tests/test_vic_public_role_sources.py`
and `tests/test_source_portfolio.py`. With the clean Python 3.15.2 wheel
and extracted source distribution, supply the historical wage file and
the [pharmacy table](../../reviews/workforce-vic-pharmacy-wage-source-rates.json)
as separate `--wage-candidates` arguments to `successor_bundle`.
All 15 weekly values and their labels matched the issuer table.
The workbook lineage, 25 salary entries, 25 development entries and
six superannuation entries matched the previous candidate.

For each row, use a fictional covered employer with Melbourne pay
boundaries at midnight on 22 June, 6 July and 20 July 2026. The first
full period starting on or after 1 July began on 6 July. With knowledge
dated 19 December, price half a week that day and compare it to two
quarter weeks on 18 and 19 December. All 15 snapshots and 15 event
runs returned exactly half the published amount. No hourly conversion
or employer appointment was inferred.

Each row rejected the unresolved source at period review and release,
review before capture, a 5 July start, selection of an unpublished
hourly column and release of an unaccepted quote. Only the fictional
comparison used explicit acceptance. See the
[source limits](../workforce-source-coverage_20261106/plan.md#victorian-pharmacy-table--19-december-2026).

### Pharmacy percentages — 19 December 2026

The installed Python function `vic_pharmacy.pharmacy_weekly_candidate`
uses one of the first two rows from the [weekly table](../../reviews/workforce-vic-pharmacy-wage-source-rates.json).
Supply the exact row, the term below, a half-open date interval,
the knowledge date and that row's reviewed pay-period boundary.
The function returns an unaccepted weekly quote. Confirm
[eligibility](../workforce-source-coverage_20261106/plan.md#pharmacy-training-references--19-december-2026)
and review the release before pricing.

| Term | Schedule | Grade I basis | Share | Weekly AUD |
|---|---|---|---:|---:|
| `student` | C.5.1 | Year 1 | 27% | 320.70 |
| `intern` | C.5.2 | Year 1 | 80% | 950.30 |
| `certificate` | C.5.10(a)(i) | Year 2 | 4% | 49.648 |
| `diploma` | C.5.10(a)(ii) | Year 2 | 6.5% | 80.678 |
| `masters` | C.5.10(a)(iii) | Year 2 | 7.5% | 93.09 |
| `doctorate` | C.5.10(a)(iv) | Year 2 | 10% | 124.12 |

Apply C.5.2 ten-cent rounding to both training wages, with exact
five-cent ties down. The four allowance terms retain the full product
and share one component to prevent overlap under C.5.10(b).
The terms identify reviewed bands. They do not classify credentials.

At `4c195b5`, 51 focused tests passed. Using the clean Python 3.15.2
wheel and the [same fictional cycle](#victorian-pharmacy-replay--19-december-2026),
an independent fraction calculation using the six source percentages
matched every weekly amount. Six half-week snapshots matched six pairs
of quarter-week events exactly. All 40 rejection checks passed, including
four attempts to stack allowances. The workbook lineage, three historical
crosswalks and both published wage batches were unchanged.

### Paired costing export — 19 December 2026

At `73952ce`, 17 focused tests passed on Python 3.15.2. With the
installed wheel and extracted archive, run `successor_bundle` with the
three crosswalk options, `--salary-matches` and the
[combined file check](../../../docs/source_candidate_links.md#keep-the-candidate-and-report-together).
Both selections used the same pinned workbook and retained 75 private
inputs outside the distribution. The full selection used 57 wage batches,
36 allowance batches and one funding input. The smaller selection
omitted only the [three NT batches](../workforce-source-coverage_20261106/plan.md#costing-file-reconciliation--19-december-2026).

| Selection | Wage rows | Wage amounts | Allowance rows | Allowance amounts | Exit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 4,571 | 4,972 | 270 | 616 | 1 |
| File-matched | 4,424 | 4,825 | 228 | 411 | 0 |

For both selections, serialising the nested candidate and the remaining
report fields separately in canonical form reproduced the prior wheel's
two standalone outputs byte for byte. The workbook lineage and data
digest agreed within each pair. Removing the NT rows reduced
the search count outside the five states by 147. After that adjustment,
removing their dependencies and recomputing the data digest reproduced
the smaller result exactly. The ten amounts with unresolved units remain
outside direct pricing. No candidate became an accepted price.

### Salary match weight replay — 19 December 2026

At `4a9fc23` the clean Python 3.15.2 wheel reproduced both
[paired outputs](#paired-costing-export--19-december-2026) byte for byte.
With `--salary-matches enrolment`, both selections gave the same
[role counts](../workforce-modernization_20261106/plan.md#reproducing-the-role-counts--19-december-2026).
Of 25 rows, 14 shared a column, three matched in separate columns
and eight matched neither endpoint. Removing the optional summary
and its log entry and recomputing the digest restored the previous
bytes. The full selection still exited 1 for the missing NT original.
All 100 files in the smaller selection matched and the command exited 0.

The first focused run exposed a single-sheet fixture assumption.
After isolating the additional sheets, all eight salary tests passed,
including rejection of inconsistent counts and incomplete identities.
The other 15 bundle and role tests passed on the same implementation.
Ruff, strict typing and Bandit passed on the changed files.

### South Australian cycle replay — 19 December 2026

At `b4ea788`, the installed Python 3.15.2 wheel read two private
[agreement batches](../workforce-source-coverage_20261106/plan.md#south-australian-pay-points--19-december-2026).
The [batch replay](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#reuse-the-wage-imports)
and original mapping reproduced the previous receipt byte for byte.
Missing and repeated inputs failed before output. Ten focused tests,
Ruff, strict typing and Bandit passed.

For each of 140 pay points, use a fictional cycle anchored on 1 August
2022, the 2021 column only as a possible opening balance and the
[calendar rule](../../../docs/condition_release_history.md#bind-a-first-full-pay-period-to-a-wage)
for subsequent triggers. Repeat the 15 historical comparisons on the
other 13 cycles. All 335 pairs agreed with exact arithmetic for a
one-year unit snapshot on 1 October 2024 and the 2022–23 dated mix.
The 15 anchor cases also agreed through both CLI modes. A separate
integer calculation checked 1,960 pay point and cycle combinations.
The resulting [sensitivity](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#check-the-timing-assumption)
cannot establish payroll or retrospective entitlement.

The combined export kept 5,116 wage rows in 96 inputs and returned 1
for the missing NT original. With the three affected batches removed,
4,969 wage rows remained in 93 inputs and all 100 files matched.
The additional 545 rows changed neither the individual matches nor the
enrolment counts. Removing those rows and their uses, restoring the
annual search count and recomputing the digest restored both prior exports.

### SA protected salary pricing — 19 December 2026

At `04a69d8` the clean Python 3.15.2 wheel applied
[the protected rate](../../reviews/sa-2022-workbook-source-reconciliation-20261106.md#price-an-existing-peg)
to 122 fictional unchanged pay points and the other 13 fortnightly
offsets for ASO2 increment 1. Each path tested equality, a one-cent
crossing and protection above the final column. All 405 pairs of
dated costs and late snapshots agreed with independent exact totals
and state transitions. The historical scope comes from the
[source review](../workforce-source-coverage_20261106/plan.md#sa-salary-protection--19-december-2026).

All 22 new CLI cases agreed with the library. All 30 previous CLI
results were byte-identical. Two installed console runs reproduced
the AUD 10 sensitivity. Integer bounds and exhaustive whole-dollar
search agreed on all 28 cell and cycle combinations. The 33 focused
tests, Ruff, strict typing and Bandit passed. These checks establish
calculation behaviour only. Actual eligibility remains unresolved.

### SA scientist daily cash — 19 December 2026

At `d4639b7`, 22 focused tests, Ruff, strict typing and Bandit passed
on Python 3.15.2. A low-precision comparison exposed a difference
in the displayed base components. They now remain exact fractions.
The two capped calculators share the payroll review check. A missing
review and one bound to another release both fail.

The clean wheel priced 12 scenarios at each of the 11
[eligible schedule points](../workforce-source-coverage_20261106/plan.md#scientist-overtime-evidence--19-december-2026)
using fictional appointments, paid hours of 1,950 per year and an
extra AUD 1 per worked hour. All 132 static and dated base totals
matched the hand calculations. Overtime and leave also matched,
including both Adelaide clock changes, daily minimum, split bouts,
weekends, holiday cash and the two time-off conventions. All 18 other
grades failed the scope check. No employee or actual holiday was inferred.

All 11 [CLI cases](../../reviews/sa-scientist-overtime-capability-20261106.md#submit-one-complete-day)
matched the API. The installed console reproduced the MS2 increment 1
case from a direct release, knowledge date and saved pin. A stale pin,
early knowledge date, missing rounding decision and unverified scope
all failed before output.

### SA scientist recall costs — 19 December 2026

At `ef93452`, 24 focused tests, Ruff, strict typing and Bandit
passed on Python 3.15.2. One overnight case changed the salary
condition and introduced a two-hour partial holiday at midnight.
The obsolete quote failed and the new one priced both days exactly.

The clean wheel matched 121 hand-calculated examples across the 11
[pay points](../workforce-source-coverage_20261106/plan.md#scientist-recall-evidence--19-december-2026).
The cases covered alternative repeat anchors, the exact boundary,
partial extensions, 179 and 180 actual minutes, both directed
bases, an earlier eight-hour gap, the daily tier and a synthetic
holiday. All 55 invalid inputs failed. Appointments, paid hours,
calendars and scenarios were fictional. Each paid ordinary hour
retained the fixed component through protected absence.

The [recall CLI](../../reviews/sa-scientist-overtime-capability-20261106.md#workplace-recall-and-recovery--19-december-2026)
matched all 11 API results for the chained example. The prior daily
overtime outputs were byte-identical at all 11 points. Direct,
knowledge-date and pinned MS2 increment 1 results agreed. A stale
pin, early date, unnecessary release and unverified history failed
without producing output. Mixed duties and break compliance remain
outside this calculation.

### SA scientist part-time costs — 19 December 2026

At `4c9876b`, all 30 focused tests passed on Python 3.15.2. Ruff,
strict typing and Bandit passed. Five initial tests had confirmed
that the old input rejected part-time days.

The clean wheel matched 15 cases at each of 11 MS1 and MS2 pay
points. All 165 snapshot and dated base comparisons agreed with
the independently calculated components and adjusted totals.
The [threshold examples](../../reviews/sa-scientist-overtime-capability-20261106.md#part-time-scientist-days--19-december-2026)
include 450, 480 and 481 worked minutes, reversed intervals with an
unpaid gap, both overtime conventions, short cash decisions, holiday
leave and the three-hour tier. All 55 invalid cases were rejected.
The [source review](../workforce-source-coverage_20261106/plan.md#scientist-part-time-evidence--19-december-2026)
separates the evidence from the selected assumptions.

All 11 part-time CLI examples matched the API. All 22 prior full-time
daily and recall outputs were byte-identical. Direct, knowledge-date
and pinned results matched for MS2 increment 1. A stale pin, early
knowledge date, missing agreement and unverified window each failed
before output. All appointments, agreements and calendar cases were
synthetic. Mixed duties and break compliance still need separate work.

### SA scientist duty costs — 19 December 2026

At `624d785`, 37 focused tests passed on Python 3.15.2 along with
Ruff, strict typing and Bandit. Two initial cases reported a rounding
decision before the missing break. The combined timeline now checks
breaks first and shares the checked daily intervals and rates.

The installed wheel matched 176 hand calculations, with 16 scenarios
at each of 11 pay points. Snapshot and dated base charges agreed.
The [combined ledger](../../reviews/sa-scientist-overtime-capability-20261106.md#combined-scientist-duty--19-december-2026)
covered standard and split work, five hours exactly, holiday overlap,
agreed leave, ordinary and permanent night duty, part-time hours
and both Adelaide clock changes. All 66 invalid inputs failed.
The overnight regression also changed salary at midnight while
preserving the break clock.

All 11 CLI examples matched the API. All 33 earlier full-time,
part-time and recall outputs were byte-identical. Direct, dated
and pinned MS2 increment 1 output agreed. A stale pin, early knowledge
date, 29-minute gap and unverified history failed without output.
See the [source review](../workforce-source-coverage_20261106/plan.md#scientist-duty-evidence--19-december-2026)
for the remaining applicability checks. All rosters were synthetic.

### SA scientist meals and days off — 19 December 2026

At `895b6d4`, 45 focused tests passed on Python 3.15.2 along with
Ruff, strict typing and Bandit. A failing regression exposed a
holiday falling entirely inside an unpaid gap. Exceptional meals
now require qualifying work immediately before and after the gap.

The [installed examples](../../reviews/sa-scientist-overtime-capability-20261106.md#scientist-meals-and-rostered-holidays--19-december-2026)
matched 143 exact calculations at 11 pay points. Each included
seven duty comparisons with equal snapshot and dated activity
base costs and six day-off comparisons covering both cash bases,
shorter hours and three agreed dates. All 66 invalid inputs failed.
All 22 new CLI results agreed with the API and the previous 44
outputs remained byte-identical. Dated and pinned results matched
for both commands at MS2 increment 1 and reproduced the direct
outputs. A stale pin, premature date, missing election and unverified
window each failed without output. All appointments were synthetic.
See the [source limits](../workforce-source-coverage_20261106/plan.md#scientist-meal-and-holiday-evidence--19-december-2026).

### SA first aid expenses — 19 December 2026

At `e112fb8`, 148 tests passed across the assignment, reimbursement,
workbook development and scientist cases on Python 3.15.2. Ruff,
strict typing and Bandit passed. The [assignment ledger](../../../docs/assignment_costing.md#sa-scientist-first-aid-courses)
uses the active scientist salary source for the cost and completion
dates and retains the existing expense and labour totals.

The installed wheel matched 88 independent calculations and API
results across 11 pay points, full-time and part-time appointments,
initial and renewal fees, snapshots and dated activity. All 132
invalid cases failed. The executable reproduced four outputs byte
for byte and rejected six invalid requests without writing a result.
All 66 previous overtime, recall, duty, meal and day-off examples
remained byte-identical. The [source review](../workforce-source-coverage_20261106/plan.md#scientist-certificate-evidence--19-december-2026)
records the eligibility limits. The cases used fictional inputs.
