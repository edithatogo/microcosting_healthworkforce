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
agreement was also retrieved as a scanned PDF, but its salary schedule has not
yet been visually qualified; the medical row remains open. Source reuse rights,
actual employer, appointment, pay cycle and successor instruments remain
unresolved. No current-pay or accepted-entitlement claim is made.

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
