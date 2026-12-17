# NSW 2022 workbook source reconciliation — 6 November 2026

The previously timed-out 4 November 2022 gazette is held through the
[NSW Industrial Relations Commission mirror](https://irc.nsw.gov.au/documents/industrial-gazette/2022/041122ig.pdf).
The retained 326-page PDF SHA-256 is
`08f4491b6c71d003144195b5ca99e11cc235a1dd7e9eb559e6e73e5791951334`;
the earlier failed retrieval remains recorded separately. Salary table pages
were rendered and checked against the text and column header.

`Labour - Prices` row 16 identifies a laboratory technician, labels the range
“Tech Assistant G1-3” and annualises $1,154.19 and $1,831.87 per week. The
2022 Health Employees Technical award's table has those amounts in its column
for the first full pay period on or after 1 July 2022: Technical Officer Grade 1
year 1 (PDF page 109) and Senior Technical Officer year 3 (page 110). The
latter figure also occurs under another technical classification, so amount
matching alone does not establish the author's intended classification. The
award's coverage includes NSW Health Service employees in its classifications
and excludes the County of Yancowinna. Neither the shorthand “Tech Assistant
G1-3” nor an individual employee's appointment is resolved by the amounts.

Row 17 annualises $1,292.77 and $2,664.91 per week and refers to the Hospital
Scientists award. The gazette's 2022 Health Professional and Medical Salaries
award lists those figures for Hospital Scientist year 1 and Senior or Chief
Hospital Scientist year 8 respectively (PDF page 140), effective from the first
full pay period on or after 1 July 2022. Its column header and coverage appear
on page 132. The same gazette's Hospital Scientists award clause 2 refers to
the salary award as varied or replaced; the two instruments must be considered
together. Several classifications share identical amounts, and the workbook's
“1-3” label does not identify a particular appointment or year of service.

These findings resolve historical holding and identify exact candidate salary
sources for two rows. They do not prove the workbook author's source, employer,
classification, first-full-pay-period date, present-day rate, or other
conditions. Retain both rows as historical candidates and do not promote them
to an accepted individual condition release. The structured private record
`nsw-2022-workbook-classification-review.json` retains cell, page, hash, scope
and source lineage; original workbook bytes were unchanged. Source reuse rights
remain unassessed.

## Six salary columns checked on 18 December 2026

Both `Labour - Prices` and `Labour - Prices (WM)` use the same inputs.
The following comparisons keep the workbook's original units and dates.

| Row | Columns V and X | Column K | Interpretation |
| --- | --- | --- | --- |
| 17 | Weekly figures multiplied by 52 | 38 | Both weekly prices match the July 2022 column. |
| 19 | Annual literals | 40 | The lower endpoint matches July 2021 and the upper endpoint matches July 2022 in the transferred staff series. |

On both sheets, AB through AD divide Y through AA by 52 and the row's
K value. None of the six dated columns reproduces both row 19 endpoints
at those two pay points. Preserve the mixed dates and leave the choice
of divisor and classification open.

The [Commission's award index](https://irc.nsw.gov.au/industrial-instruments/awards/current-awards/770---health-professional-salaries-state-award.html)
links C9400, C9688 and C9901. Their 2021, 2023 and 2024 prices agree with
archived NSW Health tables. The 2022 Gazette and the corresponding archive
agree on both printed columns. The
[2025 award](https://www.health.nsw.gov.au/careers/conditions/Awards/health-professionals-salaries.pdf)
contains the 2025 and 2026 columns. The [source register](workforce-nsw-public-sources.json)
records the separate file identities. The original file used to build the
workbook remains unidentified.

## Bioinformatics candidate and date mismatch

`Labour - Prices` row 19 labels the role bioinformatics, cites the Hospital
Scientists award, gives the year as 2022 and uses literal annual salary endpoints
$66,106 and $114,763. An adjacent table in the same gazette's 2022 salary award
(PDF page 133, column header page 132) provides a plausible *numeric* match under
“Analyst, Chemist, Microbiologist, & Scientific Officer” for transferred Division
of Analytical Laboratories staff. The comparison uses two points within
the five grades. In that table, $66,106 is Grade 1
year 1 in the 2021 rate column; its corresponding 2022 rate is $67,778. The
$114,763 figure is Grade 3 year 3 in the 2022 rate column; its 2021 counterpart
is $111,931. Thus these two values match different dated columns under this
candidate interpretation.

This is not proof that the author used that table: $66,106 also appears for other
classifications. Nor does the transferred-staff table establish coverage for
bioinformaticians generally, or that the 2022 salary-column start applied at a
particular employer on a particular date. Preserve the original literals, record
the date/qualification ambiguity, and obtain the actual worker classification,
source and pay-period evidence before selecting conditions. The private
`nsw-2022-bioinformatics-candidate-review.json` records page and cell lineage.
A search of the same gazette's extracted text did not find the NSW administration
row's exact weekly endpoints; that is not a finding that no matching source exists.

## Administration and staff-specialist candidates

The [20 October 2022 gazette](https://irc.nsw.gov.au/documents/industrial-gazette/2022/201022ig.pdf)
contains the Health Employees Administrative Staff (State) Award 2022.
Its PDF pages 16–17 identify Administration Officer Level 1 year 1 at $926.56
per week *before* the first full pay period on or after 1 July 2022, and Level 4
year 2 at $1,302.02 *from* that pay period. These match the annualised endpoint
formulas in `Labour - Prices!V18` and `X18`, respectively. For comparison the
other column gives $950.00 and $1,269.89 for the respective classifications.
The source and grade cells for this workbook row are blank, and another general
administrative award also exists. This is a plausible historical numeric match,
not proof of the original source or a particular employee's coverage. The award
applies to its listed NSW Health Service classifications and excludes the County
of Yancowinna; individual appointment and pay-period timing remain necessary.

The [16 August 2022 gazette](https://irc.nsw.gov.au/documents/industrial-gazette/2022/160822ig.pdf)
contains the Staff Specialists (State) Award 2022. On PDF page 39, Schedule 1
shows $179,078 for Staff Specialist 1, $220,986 for Staff Specialist 5, and
$241,940 for Senior Staff Specialist. These are annual rates from the first full
pay period on or after 1 July 2022. `Labour - Prices` row 20 names that award and
labels the range SS1–SS5, but its upper endpoint is $241,940, the separate Senior
rate rather than SS5. The label/value discrepancy requires author intent and
individual classification evidence; it must not be silently corrected.

The two source PDFs, hashes, inspected page renders and structured candidate
records are retained privately in `nsw-2022-admin-specialist-review.json` and
its sibling files. The original workbook is unchanged; redistribution rights and
individual source applicability remain unassessed.

### NSW Health source counterparts — 4 December 2026

NSW Health's archive identifies `IB2022_033` as the Staff Specialists salary
bulletin and `IB2022_037` as the Staff Specialists' training, education and
study leave (TESL) funding bulletin. The linked [policy directive `PD2019_043`](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/PD2019_043.pdf)
governs TESL for Staff Specialists. The earlier source map described the first
bulletin more broadly, called the second a salary increase and labelled the
policy as recognition of prior service. These three official counterparts are
rescinded; their byte identity with the original historical copies is unknown.
The [candidate register](source-candidate-register-20261106.json) records their
distinct titles, links and fingerprints without changing the original-copy or
applicability status.

The TESL bulletin also links to the [2015 Staff Specialists determination](https://www.health.nsw.gov.au/careers/conditions/Awards/ss_determination.pdf).
NSW Health separately provides a [2022 award with 2023 variations](https://www.health.nsw.gov.au/careers/conditions/Awards/staff-specialists-award.pdf).
Those two held counterparts match historical filenames, but their current
status and original-copy byte identities are unverified. The varied award's
monetary rates must not replace the 2022 gazette rates above.

### Archived standalone award editions — 4 December 2026

Three Internet Archive captures preserve NSW Health's same-named standalone
award URLs. The downloaded bytes match the archive catalogue's payload digests;
their SHA-256 fingerprints and separate capture and retrieval times are in the
[candidate register](source-candidate-register-20261106.json). The later
2023–2025 counterparts remain recorded separately.

- The [2022 Health Professional and Medical Salaries award](https://web.archive.org/web/20230128205856id_/https://www.health.nsw.gov.au/careers/conditions/Awards/he-profmed-salaries.pdf)
  was captured on 28 January 2023. Its pages 4 and 13 show the 1 July 2022
  first-full-pay-period trigger and the hospital-scientist endpoints
  AUD 1,292.77 and 2,664.91 per week, consistent with the 2022 gazette.
- The [2022 Administrative Staff award](https://web.archive.org/web/20230108162155id_/https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-administrative.pdf)
  was captured on 8 January 2023. Its pages 5–6 reproduce the administration
  endpoints above in different columns and state the same pay-period trigger.
- The [2021 Health Professionals award](https://web.archive.org/web/20220303124334id_/http://www.health.nsw.gov.au/careers/conditions/Awards/health-professional.pdf)
  was captured on 3 March 2022. Its page 5 states its own commencement,
  covered classifications and County of Yancowinna exclusion. It is a
  separate instrument from the 2022 Hospital Scientists award.

These standalone copies were captured before the 2025 source-map commit, but
their identity with the study's original files is unknown. The archive does not
prove their contents were selected by the workbook, or establish an appointment,
later variations or redistribution rights. The captured PDFs and page renders
remain private; no original holding or individual applicability is promoted.

Five further same-named archived copies were captured in 2022–2023 and have
matching archive payload digests. The [2022 Health Employees award](https://web.archive.org/web/20230602145105id_/https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-state.pdf#page=13)
states its scope and first-full-pay-period trigger. The [2022 Technical award](https://web.archive.org/web/20230209123245id_/https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-technical.pdf#page=5)
pages 5–6 reproduce the technician candidate endpoints of AUD 1,154.19 and
1,831.87 per week. The [2022 Hospital Scientists award](https://web.archive.org/web/20230108161636id_/http://www.health.nsw.gov.au/careers/conditions/Awards/hsu-hospital-scientists.pdf#page=4)
page 4 states 152 ordinary hours over 28 days for day workers and a separate
roster-cycle average for shift workers.

The [2022 Staff Specialists award](https://web.archive.org/web/20231107002533id_/https://www.health.nsw.gov.au/careers/conditions/Awards/staff-specialists-award.pdf#page=42)
page 42 prints AUD 179,078 for Step 1, AUD 220,986 for Step 5 and AUD 241,940
for Senior, consistent with the earlier gazette comparison. Its November 2023
capture date does not establish that those rates were operative then or exclude
later variations. The [2021 Public Hospital Medical Officers award](https://web.archive.org/web/20220125013207id_/https://www.health.nsw.gov.au/careers/conditions/Awards/ph-medical-officers.pdf#page=33)
is an earlier edition; its 2021 commencement does not establish the applicable
2022 instrument. These copies preserve the same original-file, eligibility and
rights limitations as the first batch.

Seven further same-named NSW Health files identify later award editions:
the 2023 Health Professional and Medical Salaries award; 2025 Health
Professionals, administrative, Health Employees, technical and Hospital
Scientists awards; and the 2023 Public Hospital Medical Officers award varied
in 2024. Their current status and identity with the historical copies remain
unverified. They do not establish the 2022 rates or appointment applicability.
The held Medical Officers PDF produced qpdf linearization and hint-table
warnings; its diagnostics remain with the private source evidence.

The [salary bulletin, PDF page 2](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/IB2022_033.pdf#page=2)
separately confirms the Staff Specialist 1, Staff Specialist 5 and Senior
amounts above and the first-full-pay-period trigger. It names a 17.4% special
allowance for private-practice Levels 1–4 and a 20% private-practice allowance
for Level 1. The workbook's `O20` and `P20` values match those percentages, but
the heading for `P20` calls it attraction and retention. The bulletin calls it
a special allowance; do not silently treat the labels as equivalent or infer
an individual's private-practice level.

The [TESL bulletin, PDF page 2](https://www1.health.nsw.gov.au/pds/ArchivePDSDocuments/IB2022_037.pdf#page=2)
gives a $38,000 Level 1 funding entitlement for 2022/23. The workbook's `R20`
contains the same amount under professional development allowance. A funding
entitlement is not evidence that this amount was spent or paid. Salary grade
and private-practice level are separate dimensions; appointment, applicable
pay period and source interpretation remain required.

The private cell-level comparison is bound to workbook SHA-256
`c72a5f9d8a232ee559516978537a7efdd1aea6df55738e9d851840fff837ddca`
and report SHA-256
`2e97c7043e8393b4eaf18df00e24f8d2cfeffd9d59ae27f2a49ae3361b472fe6`.
The PDF table and TESL passage were also inspected in rendered pages.

### Installed administration and specialist replay

The [29 October 2021 gazette](https://irc.nsw.gov.au/documents/industrial-gazette/2021/291021ig.pdf)
contains predecessor C9326. PDF pages 143–144 confirm both amounts in the
2021 award's new weekly column. C9522 clause 8(ii) identifies that edition as
its predecessor. C9499 clause 32 and Schedule 1 give the 2022 specialist
trigger and annual rates. The [NSW source register](workforce-nsw-public-sources.json)
records the three held fingerprints, dates of publication and instrument
commencement. The [scope inventory](workforce-nsw-public-fine-scopes.json)
links the five historical reference classes.

One installed Python 3.15.2 replay used a fictional eligible NSW Health
Service employer and fortnight boundaries on 20 June, 4 July and 18 July
2022 at midnight in Sydney. The existing first-full-pay-period selector
chose 4 July for the 1 July trigger. The costing inputs used the workbook's
40 nominal hours per week and 52 weeks as research assumptions. The scoped
snapshot and dated activity paths returned exact amounts.

| Administration class | Prior weekly AUD | Weekly AUD from 4 July | Two-hour activity across the transition, AUD |
| --- | ---: | ---: | ---: |
| Level 1 Year 1 | 926.56 | 950.00 | 46.914 |
| Level 4 Year 2 | 1,269.89 | 1,302.02 | 64.29775 |

The two workbook endpoints annualise to AUD 48,181.12 and AUD 67,705.04.
The specialist snapshots returned annual amounts of AUD 179,078,
AUD 220,986 and AUD 241,940 for Steps 1 and 5 and Senior respectively.
The original upper endpoint in `X20` is AUD 20,954 above Step 5. The
workbook still has blank source and grade cells at `D18` and `E18` and
the `SS1-SS5` label at `E20`. The actual appointments, starting pay
periods and hours basis still need evidence.

## Hospital scientist ordinary hours

The 2022 Hospital Scientists award in the recovered gazette, clause 4(i)–(ii)
(PDF page 156), states 152 ordinary hours over 28 calendar days for day workers
and no more than an average 38 ordinary hours per week per roster cycle for
shift workers, excluding meal times. The day-worker figure averages 38 hours
per week; this does not mean every week or every paid hour is identical.
`Labour - Prices!K17` records 38 for the medical-scientist row, consistent with
that average. The bioinformatics row `K19` records 40 while also citing the
Hospital Scientists award. If that award and ordinary-hours measure were intended
for that worker, the values differ; the workbook does not establish the role's
award coverage, roster or whether its 40-hour input represents a different
measure. Preserve both values and resolve that basis before accepting a rate.

This comparison concerns the 2022 edition; it does not determine the later 2025
award's separate employer-notice implementation condition. The private
`nsw-2022-scientist-hours-review.json` retains the source hash, clause, page and
workbook coordinates. The original workbook was not modified.

## Technical and administrative ordinary hours

Clause 4 of both the 2022 Technical award and Administrative Staff award
incorporates the Health Employees Conditions of Employment award as varied or
replaced. The 2022 conditions award, clause 3(ii)–(iii), specifies an average
38 ordinary hours per roster-cycle week for day workers and at most that average
for shift workers, excluding meals. Its clause 3 also contains classification
exceptions and a mechanism for agreed variation. The relevant incorporation and
hours pages were visually checked in the two gazettes.

The NSW laboratory and administration workbook rows `K16` and `K18` both use
40 hours per week. The salary-table matches identify plausible instruments but
do not prove that those instruments or the ordinary-hours measure apply to the
workbook's hypothetical workers. In particular, 40 rostered hours in one week
cannot simply be equated with a 28-day ordinary-hours average. Retain 40 in the
original, and establish appointment, roster cycle, any permitted variation and
the intended denominator before selecting a source-backed condition. The
private `nsw-2022-technical-admin-hours-review.json` records both award hashes,
clause and page references, and workbook coordinates.

## Consequence of the hours assumption

For rows 16, 18 and 19, all nine hourly output formulas in columns AB–AD divide
the corresponding annual cost by 52 and the row's column K value. A read-only
formula trace verified those nine exact references and confirmed all three K
values are 40. If the same annual cost were divided by 38 rather than 40, the
hourly output would be multiplied by 40/38 (20/19), an increase of approximately
5.26%. This is a one-variable arithmetic sensitivity, not a recalculated award
cost, an instruction to change the workbook or evidence that 38 is the right
input for the hypothetical workers. The denominator basis and source
applicability still require resolution. The private
`nsw-hours-denominator-effects.json` retains coordinates, formulas and workbook
hash; the original bytes were unchanged.
