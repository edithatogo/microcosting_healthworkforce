# South Australian 2022 workbook source reconciliation — 6 November 2026

The [South Australian Public Sector Enterprise Agreement: Salaried 2021](https://www.saet.sa.gov.au/app/uploads/2021/12/SA-Public-Sector-EA-Salaried-2021-ET-21-05787.pdf)
and the [Medical Scientists award schedule](https://www.saet.sa.gov.au/app/uploads/2023/07/279p-Award-July-2023.pdf)
are retained privately. Their SHA-256 hashes are respectively
`a9f6609303ee5591868a7203894d735a969375dcbee748662989ac9aa4eb1b32`
and `5707e28c1bd8d851fd98d6e40f86dd58c69bc52894a8d684a6fb48cd3ef1d7c5`.
The agreement is scanned; the salary table images on PDF pages 53, 72, 78 and
79 were inspected visually. The columns below apply from the first full pay
period on or after 1 August 2022, subject to actual coverage and pay cycle.

| Workbook row and label | Workbook endpoints | Selected agreement comparison |
| --- | --- | --- |
| 10, technical, TGO0–TGO3 | $54,364–$100,982 | $54,432 occurs at TGO0 fifth adult year and TGO1 first adult year; $101,109 is TGO5 increment 3. TGO3 increment 3 is $86,245. |
| 11, medical scientist, MS1–MS4 | $66,386–$142,090 | MeS1 three-year degree is $66,469; MeS4 scientific excellence is $127,744; MeS5 scientific excellence is $142,269. |
| 12, administration, ASO2/1–ASO3/3 | $56,916–$69,832 | ASO2/1 is $56,987 and ASO3/3 is $69,919. |
| 13, professional, PO1–PO4 | $66,386–$116,789 | PO1 three-year degree is $66,469 and PO4 increment 4 is $116,936. |

These are selected close comparisons, not exact matches or proof of the source,
intent or error. Similar salary values may occur elsewhere. The upper comparisons
for rows 10 and 11 sit outside the workbook's labelled upper classifications;
resolve classification and source before selecting a condition. The award's
Schedule 4 on PDF page 38 explicitly gives *minimum* annual salaries effective
from the first pay period on or after 1 July 2022, separately from the enterprise
agreement's August schedule. Do not equate an award minimum with an applicable
agreement salary or infer that either applies to a particular employee.

The agreement, award, page renders and a private structured cell comparison
`sa-salaried-2021-workbook-review.json` are retained with their hashes. The
original workbook is unchanged. The SA Health salaried medical officers 2022
agreement was also retrieved as a scanned PDF. The initial review left the
medical schedule open. See the consultant comparisons below. Source reuse rights,
actual employer, appointment, pay cycle and successor instruments remain
unresolved. No current-pay or accepted-entitlement claim is made.

## Salaried interim award editions recovered — 4 December 2026

The workbook also names the S.A. Public Sector Salaried Employees Interim
Award. A complete [archive capture](https://web.archive.org/web/20210316122149id_/https://www.saet.sa.gov.au/app/uploads/2020/05/427P-Award-June-2020.pdf)
matches the historical June 2020 filename and the archive's SHA-1 digest; its
SHA-256 is `6493c42b68e66dee494ea2b527038ef864842e2c21845e8d8d273a066a58789e`.
The original study copy is absent, so its byte identity is unknown. Separate
official catalogue files are held for [June 2022](https://www.saet.sa.gov.au/app/uploads/2022/06/427p.pdf)
and [June 2023](https://www.saet.sa.gov.au/app/uploads/2023/06/427p-Award-June-2023.pdf).
Their SHA-256 values are respectively
`fb28213a643ad15d67f5785d41336dc853c902077e837df70ec44b314aa9ddac`
and `6354b1c0dcaea852c5c2f9fddeeebc2027ed50980287b4953805c22cb4ce30b3`.
The original 2022 file has PDF linearization warnings; a separate repaired
copy passed `qpdf --check` and produced identical layout text. The original
bytes remain the registered source.

The salary schedules on PDF pages 77–80 state the first pay period on or after
1 July 2019, 2021 and 2022 respectively. These are schedule triggers, not
blanket effective dates for the consolidated awards. The printed wording does
not explicitly say *first full* pay period. None of the six workbook endpoints
for the technical, administrative and professional rows exactly matched a
printed amount in the corresponding checked stream tables of these editions.
The private, hash-bound comparison is not evidence of the study's source,
classification, calculation or any employee's applicability. Award minimums
must not be substituted for an agreement rate without review. Source reuse
rights and the actual payroll boundary remain open.

The 2022-trigger schedule from the June 2023 file was imported privately as
125 unaccepted annual award-minimum candidates across administrative,
operational, technical and professional streams, including management and
junior rows. Independent `pdftotext` and MuPDF extractions agreed on each
row's page, classification label, printed order and amount. Junior restrictions
and the printed professional entry-point labels are retained. Ordered rates
are not asserted to be appointment steps. The source, extracted values and
receipts remain private pending reuse-rights review; import does not establish
worker eligibility, a payroll boundary or an agreement wage.

The same private import was then applied to the 2019- and 2021-trigger
schedules: each produced 125 unaccepted rows. Poppler and MuPDF agreed on
the page, classification label, printed order and amount of every row.
The installed successor handoff retained three separate source-bound batches
of 125 rows each; its private SHA-256 is
`66ad1d2b8e53aa2f0c5d71600c6dd938c2fbeba09f25b3f8ad4eeafd75978198`.
Import does not resolve the archived file's identity with the study copy,
the 2022 catalogue PDF's linearization warnings, worker applicability,
payroll interpretation or reuse rights.

## Salaried medical-officer agreement edition and salary basis

The earlier note that an SA Health 2022 agreement was retrieved requires a
correction: the downloaded file at the Attorney-General's 2022-named URL is
visibly labelled `SMOEA 2025` and must not be treated as the 2022 edition. Its
private hash `8df168f4554b8bd047063f268b9c3b469af46f415d49f383fdfef7a8bf9ef05f`
is retained to identify the actual bytes. The tribunal's [dated 2022 signed
agreement](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf)
is separately held with hash
`13912dc0b0198c72e8a91420ca058abac4dd547a608b220b0417ecea65b8c530`.
Its scanned PDF pages 44 and 47 were rendered and visually inspected.

`Labour - Prices` row 14 labels the range MD0201–MD029G and records $221,622 to
$292,019. In the 2022 agreement's Schedule 1, for employees with access to the
general public-sector salary-sacrifice scheme, consultant step 1 and senior
consultant step 9 are $220,914 and $291,086 from the first full pay period
commencing on or after 14 April 2022. The workbook's amounts are close, but not
exact. Schedule 2 has separate amounts for employees with access to the medical
officer-specific scheme: $185,139 and $243,948 at the same selected steps and
date. This distinction matters to salary and on-cost interpretation; do not
combine the schedules or assume which scheme applies. The row's codes, actual
source, classification, employer, pay period and any other remuneration terms
remain to be established; no correction or employee entitlement is inferred.
The private `sa-smo-2022-workbook-review.json` records both document hashes,
workbook coordinates and selected source-page comparisons.

## Casual consultant costing and the workbook salary comparison

The signed order approved the agreement and put it in force on 2 February
2022. Clause 1.3 gives a nominal three-year term, ending 2 February 2025.
Clause 6.1 places the April 2022 schedule at the first full pay period
commencing on or after 14 April 2022. The source register records the
approval and term separately from the assumed pay-period date in the
example. [Approval order](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=1)
· [Term](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=6)
· [Salary and casual clauses](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=8)

Clause 7.3 uses Consultant Step 2 for this casual hourly rate. Clause
7.4 limits use of the step to that calculation. Clause 7.2.2 gives the
three-hour minimum and 25% casual loading. The two examples declare
ordinary work on 15 August 2022 and apply the loading to the three-hour
guarantee. Each uses the award's 38-hour weekly basis and an explicitly
declared 52 model weeks. The second example declares continuing eligibility
for the medical officer-specific scheme. [Casual clauses](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=8)
· [Salary-sacrifice scheme clauses](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=9)
· [Award hourly definition](https://www.saet.sa.gov.au/app/uploads/2026/10/0394p.pdf#page=4)

| Selected scheme | April 2022 Step 2 (AUD/year) | Exact nominal cost for three payable hours (AUD) |
| --- | ---: | ---: |
| General public-sector | 229,578 | `1721835/3952` |
| Medical officer-specific | 192,401 | `2886015/7904` |

The installed static and dated pricing paths reproduced these totals.
The dated ordinary result prices two worked hours. The existing
minimum-engagement calculator adds the third paid hour from the selected
components. An actual costing still needs the applicable appointment,
scheme, payroll divisor, pay period and any penalty interactions.
[Schedule 1](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=44) · [Schedule 2](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=47)

In the original workbook, `Labour - Prices!V14` and `X14` store
AUD 221,622 and AUD 292,019 as literals. Multiplying the signed
Schedule 1 Step 1 and Step 9 amounts by `313/312` and rounding to the
nearest dollar reproduces both values. The award uses the different
factor `12/313` within its fortnightly continuous duty allowance
formula. The exact calculation used to create the workbook’s salary
literals remains unresolved. The eight salaried-agreement comparisons
above have no common scaling factor that reproduces every workbook
amount under nearest-dollar rounding. [Signed Schedule 1](https://www.saet.sa.gov.au/app/uploads/2022/02/ET-22-00216-Orders-and-signed-EA.pdf#page=44)
· [Award clause 4.3.3.2](https://www.saet.sa.gov.au/app/uploads/2026/10/0394p.pdf#page=12)

## Financial year hypothesis — 18 December 2026

One calculation reproduces all ten bounds **if two higher grades are
allowed**. This is a retrospective fit. The workbook stores literals
and the calculation that produced them remains unknown.

Start with the annual salary at 1 July 2022. Assume a nominal 1.5%
increase applies for the remaining calendar days from the next schedule
date through 30 June 2023 inclusive. Round to the nearest whole dollar
only at the end. There were no half-dollar ties in the replay.

```text
nominal = round(opening × (1 + 3/200 × days/365))
printed_mix = round(opening + (following − opening) × days/365)
```

| Cells | Opening and following columns | Days | Nominal matches | Printed mix matches |
| --- | --- | ---: | ---: | ---: |
| V10–V13 and X10–X13 | August 2021 to August 2022 | 334 | 8/8 | 6/8 |
| V14 and X14 | April 2022 to April 2023 | 78 | 2/2 | 2/2 |

- The printed mix falls one dollar short at both V12 and X12.
  At the assumed nominal rate, testing every whole-day count from
  zero through 365 yielded only the day counts above for the matching
  candidates. The consultant results also fit the earlier `313/312`
  calculation. Matching rounded values cannot distinguish all methods.
- The selected comparisons reproduce only eight cells with the nominal
  method. TGO3 and MeS4 fall short at X10 and X11 by AUD 14,845 and
  AUD 14,506. TGO5 and MeS5 reproduce the values but exceed the stated
  ranges. Both reviewed entry grades reproduce V10.
- Schedule 1 reproduces both consultant values. Schedule 2 misses both.
  Neither the salary sacrifice scheme nor an actual appointment follows
  from these results.

The [salaried agreement](https://www.saet.sa.gov.au/app/uploads/2021/12/SA-Public-Sector-EA-Salaried-2021-ET-21-05787.pdf#page=11)
clause 7.2 and the [medical schedules](#salaried-medical-officer-agreement-edition-and-salary-basis)
use the first full pay period starting on or after the trigger. This
comparison uses 1 August 2022 and 14 April 2023 directly. Neither
calendar proration nor the assumed 1.5% is a payroll rule inferred from
those clauses. The ten cells remain unmatched as direct published rates.

### Reproduce the comparison privately

Use the installed package, the extracted source root, the original
workbook and the two signed PDFs identified above. For `adjacent` use
a private JSON object keyed by the 15 South Australian `candidate_id`
values in the [historical table](workforce-historical-wage-source-rates.json).
Enter whole-dollar integers for the same grades and steps from the
following pages. Keep every alternative.

| Source | PDF pages | Column | Entries |
| --- | --- | --- | ---: |
| Salaried 2021 | 53, 72, 78, 79 | 1 August 2021 | 11 |
| Signed SMOEA 2022 | 44, 47 | 14 April 2023 | 4 |

The command checks the original workbook, wage file, source editions
and a digest of the sorted transcription. Use a new private output path.

```sh
python -m microcosting_healthworkforce.sa_salary_year \
  --root "$root" --workbook "$book" --salaried "$salaried" \
  --medical "$medical" --adjacent "$adjacent" --output "$out/replay.json"
```

Read `comparisons` by cell, keeping `selected` separate from
`nominal_match` and `printed_mix_match`. Multiple matching grades count
once per cell. No workbook or wage data is updated.

## Dated scientist and medical officer awards — 18 December 2026

The [April 2022 scientist edition](https://web.archive.org/web/20221018160447id_/https://www.saet.sa.gov.au/app/uploads/2022/05/279p-Award-April-2022.pdf)
records the 2021 State Wage Case named in HIST-038. The
[July 2023 copy](https://web.archive.org/web/20231020173014id_/https://www.saet.sa.gov.au/app/uploads/2023/07/279p-Award-July-2023.pdf)
matches the SHA-256 recorded above. Its original linearization warnings
remain in the receipt. A validation copy passed `qpdf --check` with
identical layout text. The [November 2025 edition](https://www.saet.sa.gov.au/app/uploads/2025/11/279p.pdf)
also contains later changes. All three registered hashes cover the
unaltered files. The study copy of HIST-038 remains unidentified.

Schedule 4 (PDF p. 38) gives annual minimums from the first pay period
starting on or after 1 July in 2021, 2022 and 2025 respectively. Check
coverage under clauses 1.3 and 1.5, excellence under 5.1.2 and Schedule 2,
and working arrangements under 6.1. Check the agreement's clauses 3.2
and 3.3 before selecting an instrument. The MeS table in Schedule 1.11
of the agreement uses a separate August **first full** period. The MS
and MeS labels alone cannot select the step or an annual conversion.

The [May 2022 medical officer edition](https://web.archive.org/web/20221018160829id_/https://www.saet.sa.gov.au/app/uploads/2022/05/394p-Award-May-2022.pdf)
matches the filename in HIST-035. The original study bytes remain unknown.
Schedule 1 (PDF pp. 38–41) has a July 2021 trigger. Part III requires a
separate assessment for Level 9. Clause 1.6 uses a weekly equivalent
including an applicable qualification allowance and 38 hours. Clause
4.3.3.2 concerns continuous duty. It does not establish a general conversion
for the consultant workbook row. Keep the agreement's casual Step 2
reference separate from these minima and the award's own casual table.

## Earlier scientist schedules — 18 December 2026

The [28 September 2020 capture](https://web.archive.org/web/20200928090318id_/https://www.saet.sa.gov.au/app/uploads/2020/06/279P-Award-June-2020.pdf)
has the June filename listed in HIST-034. Its original study hash remains
unknown. The [November 2020 consolidation](https://web.archive.org/web/20210116171559id_/https://www.saet.sa.gov.au/app/uploads/2020/11/279P-Award-Nov-2020.pdf)
includes the scope review ET-19-00603 with a separate 1 October 2019
date. Schedule 4 on PDF page 38 retains the July 2019 salary trigger.
The 29 annual minima and six selected allowances on PDF pages 8–9 and
38 agree across the two files. Keep both sources for coverage review
and count the shared rate schedule once.

The [May 2021 consolidation](https://web.archive.org/web/20211123033309id_/https://www.saet.sa.gov.au/app/uploads/2021/05/279p-Allowances-Final.pdf)
records ET-21-00552. All 29 minima, the weekly and hourly first aid
rates and both on-call rates changed with the first pay period starting
on or after 1 July 2020. The two meal amounts in clause 5.3.1 keep their
19 December 2019 trigger across all three editions and the April 2022
copy. Neither salary schedule reproduces V11 or X11. The worker's
classification, applicable agreement and actual pay dates remain open.

## First aid allowance comparison — 18 December 2026

Page 8, clause 5.3.2.4, uses the same three-day threshold in the five
[earlier](#earlier-scientist-schedules--18-december-2026) and
[later](#dated-scientist-and-medical-officer-awards--18-december-2026)
price schedules. The two prices are alternatives. The application checks
the name and file digest of the selected award edition. Prices still
come from the reviewed release.

| Award copy | Weekly AUD | AUD per hour or part |
| --- | ---: | ---: |
| June 2020 | 16.90 | 0.46 |
| May 2021 | 17.20 | 0.47 |
| April 2022 | 17.65 | 0.48 |
| July 2023 | 18.55 | 0.50 |
| November 2025 | 21.05 | 0.57 |

Each pair matched its retained PDF and candidate grid. The copy date
does not determine the start of pay. The appointment, actual first pay
period and required availability still need review. Clause 5.3.2.4
leaves the grouping of separate part-hours unresolved in this reading.
The [unit quote interface](../../docs/unit_quote_cli.md#sa-medical-scientist-first-aid)
therefore records the hourly grouping as a scenario. Training and
certificate reimbursements in clauses 5.3.2.1–3 are outside this rule.

## Matching schedules to pay triggers — 18 December 2026

Two different copies have July 2023 in their names. Schedule 4 on
PDF page 38 of the [earlier copy](https://web.archive.org/web/20231020173014id_/https://www.saet.sa.gov.au/app/uploads/2023/07/279p-Award-July-2023.pdf)
still uses 1 July 2022. The [later copy](https://web.archive.org/web/20240317221941id_/https://www.saet.sa.gov.au/app/uploads/2024/02/279p-July-2023.pdf)
uses 1 July 2023. Check the printed trigger and the actual start of
the first pay period on or after it. The same date applies to clauses
5.3.2 and 5.3.3 on pages 8–9 in each copy.

| Schedule and variation | Trigger | First aid, AUD per week | First aid, AUD per hour or part |
| --- | --- | ---: | ---: |
| July 2023, ET-23-005990 | 1 July 2023 | 19.60 | 0.53 |
| [July 2024](https://web.archive.org/web/20250316013228id_/https://www.saet.sa.gov.au/app/uploads/2024/12/279p-July-2024.pdf), ET-24-05140 | 1 July 2024 | 20.35 | 0.55 |
| [July 2025](https://web.archive.org/web/20251127042855id_/https://www.saet.sa.gov.au/app/uploads/2025/08/279p.pdf), ET-25-02729 | 1 July 2025 | 21.05 | 0.57 |

Each revision changed all 29 annual minima, both first aid rates
and both on-call rates. The two meal prices retain their separate
9 April 2022 trigger. July and November 2025 agree on all 35 prices.
The November review ET-25-02349 changes scope and other clauses.
Keep both editions and verify coverage at the relevant appointment
date before selecting a price. Neither copy establishes the study
worker's classification.

## Medical officer award prices by pay period — 18 December 2026

Schedule 1, Parts VI and VII on PDF page 41 list these AUD unit prices.
Use the first pay period starting on or after the trigger. The date on
the cover can be several months later. The casual columns are for a
Consultant. The remote call columns apply to the separate appointments
and duties in clauses 5.5.2.2 and 5.5.2.3.

| Award copy | Trigger | First hour | Each later half hour | Night or part day | Full day |
| --- | --- | ---: | ---: | ---: | ---: |
| [May 2022](https://web.archive.org/web/20221018160829id_/https://www.saet.sa.gov.au/app/uploads/2022/05/394p-Award-May-2022.pdf#page=41) | 1 July 2021 | 96.80 | 40.70 | 25.25 | 40.10 |
| [May 2023](https://web.archive.org/web/20231020173130id_/https://www.saet.sa.gov.au/app/uploads/2023/05/394p-Award-May-2023.pdf#page=41) | 1 July 2022 | 101.80 | 42.80 | 26.55 | 42.20 |
| [July 2023](https://web.archive.org/web/20240317222142id_/https://www.saet.sa.gov.au/app/uploads/2024/02/394p-July-2023.pdf#page=41) | 1 July 2023 | 107.70 | 45.30 | 28.10 | 44.65 |
| [July 2024](https://web.archive.org/web/20250316013353id_/https://www.saet.sa.gov.au/app/uploads/2024/12/394p-July-2024.pdf#page=41) | 1 July 2024 | 111.70 | 47.00 | 29.15 | 46.30 |
| [July 2025](https://web.archive.org/web/20251127043024id_/https://www.saet.sa.gov.au/app/uploads/2025/08/394p.pdf#page=41) | 1 July 2025 | 115.60 | 48.60 | 30.15 | 47.90 |
| [October 2026](https://www.saet.sa.gov.au/app/uploads/2026/10/0394p.pdf#page=41) | 1 July 2026 | 121.10 | 50.90 | 31.60 | 50.20 |

Check the appointment and any overriding agreement before selecting
a table. The consultant agreement example above uses its own Step 2
calculation. Combining that loading or minimum with Part VII would
mix two pricing rules.

Across the six editions, none of the 270 annual minima on PDF pages
38–41 equals either salary in `V14` and `X14` on the two pricing sheets.
The comparisons leave both the original calculation and the identity of
the study copy open.

## Pay cycle sensitivity — 19 December 2026

No single fortnightly cycle reproduced all ten workbook amounts in
this comparison. This matters because the [earlier calendar fit](#financial-year-hypothesis--18-december-2026)
applied both increases on the printed dates. Different payroll calendars
could give different results.

### Reuse the wage imports

Use the two held editions identified above. The 2021 salaried agreement
has August columns in Appendix 2 on PDF pages 53, 72, 78 and 79. The signed
2022 medical agreement has April consultant columns on pages 44 and 47.
For each pay point, [import the four dated amounts](../../docs/condition_release_history.md#import-a-private-wage-table)
for 2021 through 2024 with `date_basis=first_full_pay_period` and unit
`year`. Retain the printed step, scheme and source page. Omit from the
additional batches the 15 rows already in the [historical input](workforce-historical-wage-source-rates.json).
Match the classification labels in that input exactly.

Use the existing [private replay inputs](#reproduce-the-comparison-privately)
with the two additional batches in place of the manual mapping.

```sh
python -m microcosting_healthworkforce.sa_salary_year \
  --root "$root" --workbook "$book" --salaried "$salaried" \
  --medical "$medical" --wage-candidates "$salaried_batch" \
  --wage-candidates "$medical_batch" --output "$out/from-batches.json"
```

The command requires exactly one corresponding row per reviewed point,
from the same source ID, edition and classification. It checks the
1 August 2021 and 14 April 2023 annual amounts against the original
transcription digest. The output retains the calendar hypothesis.
The separate timing comparison below uses all six tables.

### Check the timing assumption

For each of 14 fictional cycles, let the first boundary in August 2022
fall on day 1 through 14. Place all other boundaries 14 days apart
at Adelaide midnight. For each role, count days from the first boundary
on or after the printed change to 1 July 2023 exclusive. Apply the
two formulas above and compare each result to both workbook endpoints
within the corresponding stream. Count a matched endpoint once.

| First August boundary | Nominal increase | Mix of printed columns |
| --- | ---: | ---: |
| 1 August | 8 of 10 | 6 of 10 |
| 5 August | 2 of 10 | 2 of 10 |
| Each of the other 12 starts | 0 of 10 | 0 of 10 |

Only the 5 August cycle puts a boundary on 14 April 2023. The 1 August
cycle reproduces the eight salaried endpoints under the nominal assumption
only by including TGO5 and MeS5 at X10 and X11. Restricting those two
upper grades to the stated ranges leaves six nominal matches. V12 and
X12 still miss under the printed mix. No other step in these tables
resolves those discrepancies.

This sensitivity assumes uniform calendar-day shares, unchanged grades
and uninterrupted cycles for comparison. There is no evidence here
that the two agreements shared a payroll cycle. The analysis cannot
identify the original calculation, actual pay periods, retrospective
authority, individual classification or scheme.

## Protected salary — 19 December 2026

An existing protected rate could reproduce the two one-dollar differences
in the administration row. The workbook gives no evidence that either
employee had such a rate. Keep this as a sensitivity analysis.

The 2021 salaried agreement linked above (ET-21-05787, PDF page 11,
printed page 9, clauses 7.2 to 7.4.2) distinguishes the scheduled salary
from the rate of a person whose salary is pegged. Hold their rate while
the schedule is lower. Equality ends protection with no increase. If
the schedule goes above the protected rate, pay only the difference.
Subsequent changes follow the schedule for the unchanged pay point.

### Price an existing peg

Use `microcosting-healthworkforce-units --release release.json --request request.json --output result.json`.
The [CLI inputs](../../docs/unit_quote_cli.md#request-and-release-dictionaries)
use one reviewed SA release in AUD for a single employer and pay point.
Supply only accepted `salary` quotes per `year` for the held edition
`sa-public-salaried-agreement-2021`. Start with a reviewed opening
balance between January and July 2022 inclusive. Include each subsequent
step through the chosen horizon, at most 31 December 2024 inclusive.
Quote end dates are exclusive. Follow the [wage import](#reuse-the-wage-imports)
and verify the price and applicability of each column separately.

Set the request mode to `sa_pegged_salary`. Supply `opening_on` as the
first quote date, `pegged_rate` as a positive decimal string above the
first quote, and `review_basis` giving the evidence or assumption for
eligibility, amount and unchanged classification. Pass a `calendar`
with a `calendar_id`, `complete` set to true and ordered timezone-aware
`boundaries` covering each relevant 1 August trigger and the complete
period that follows. Change dates must match the first qualifying
period at Adelaide midnight. Give `quantities` as explicit shares of
a year at named quotes and dates. For a late snapshot, keep the earlier
quotes even if only one quantity is priced.

The result records each quote and change in `history`. The `scheduled`
ledger retains the unadjusted cost. Add the `supplement` in each
quantity's adjustment once to obtain `total`. Personal rates stay
outside the source schedule. Check step progression, breaks in service,
allowances, backpay and actual payroll coverage separately.

### What the administration cells can tell us

Use the [printed mix](#financial-year-hypothesis--18-december-2026)
with the first full period starting 1 August 2022. Give the opening
column 31/365 of the year and the next column 334/365. For each cell
test every whole-dollar peg above the opening amount through the next
amount. Larger pegs would exceed the target. Round only the final cost
to the nearest whole dollar.

| Cell | Unprotected mix (AUD) | Workbook (AUD) | Extra annual AUD at opening that match |
| --- | ---: | ---: | ---: |
| V12 | 56,915 | 56,916 | 1 through 11 |
| X12 | 69,831 | 69,832 | 3 through 14 |

For example, adding AUD 10 to each opening rate changes each annual
mix by only 310/365 AUD. Both round to the workbook values. Repeating
the calculation for each of the [14 starts](#check-the-timing-assumption)
gives eight to twelve possible extra amounts per cell and start.
The study's original method and appointments remain unknown. Do not
replace the workbook prices or infer a protected salary from this fit.
