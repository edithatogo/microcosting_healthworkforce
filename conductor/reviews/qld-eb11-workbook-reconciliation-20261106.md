# Queensland EB11 workbook reconciliation — 6 November 2026

The [Queensland Industrial Relations Commission copy of the Queensland Public
Health Sector Certified Agreement (No. 11) 2022](https://www.qirc.qld.gov.au/sites/default/files/2023-06/2023_cb41.pdf)
has been retained privately, SHA-256
`e19751bdfcf5d5626cbb6f1d98f6a47bb49f1e81beb3916755664cd21b028651`.
The certificate records certification on 26 May 2023 and a schedule amendment
on 1 August 2023. Its wage schedules separately label rates payable from
1 September 2022, 2023 and 2024. The certification, amendment and wage dates
are distinct; do not infer that the 2023 certified text was known or operative
as a certified agreement on 1 September 2022.

The workbook's Queensland administrative row (`Labour - Prices!24`) cites the
2015 General Employees award, leaves its classification blank and records annual
salary endpoints $47,704 and $79,901. The certified agreement's administrative
stream schedule (PDF page 53) matches those figures to L1 pay point 1 and L3
pay point 4 in the 1 September 2022 column.

The laboratory row 22 records $48,552 and $91,840 with no classification. Both
amounts occur in the 1 September 2022 **technical** schedule (PDF page 55), at
L1/1 and L3/4, and in the **professional** schedule (page 54), at L1/1 and
L2/6. Thus salary alone cannot select a stream or classification. The table
pages were visually inspected. Matching amounts do not prove the workbook's
actual source, its worker's employer, duties or eligibility, or establish
conditions outside the relevant source and pay period.

The source hash, page-level matches and workbook cell values are recorded in
`qld-eb11-workbook-review.json` under the existing private source inventory.
The workbook remains unchanged; document reuse rights and individual
applicability are unassessed. Retain these as historical candidates, not an
accepted national release or current-pay claim.

## Practitioner label versus general-employee salary values

The medical-scientist row 23 labels its grade `HP2-3`; the bioinformatics row
25 leaves the grade blank. Both cite the General Employees award and use annual
salary endpoints $69,031 and $139,576. The [1 March 2023 General Employees
award reprint](https://www.qirc.qld.gov.au/sites/default/files/2023-03/hospital_health_010323.pdf)
lists those values as professional-stream Level 2 pay point 1 and Level 6 pay
point 4 (PDF pages 18–19). The table says its annual amounts are reference
values calculated from rounded fortnightly rates and include the September 2022
wage ruling. The reprint's operative date must not be collapsed into the wage
ruling date.

For comparison, the separately held [Health Practitioners and Dental Officers
certified agreement](https://www.qirc.qld.gov.au/sites/default/files/2023-06/2023_cb43.pdf)
Schedule 1 (PDF page 55) lists HP2.1 at $69,387 and HP3.8 at $111,858 for
rates payable from 17 October 2022; its pay-point footnotes also limit particular
eligibility. Those figures and the General Employees schedule are different
industrial instruments and effective-date statements. The General Employees
amounts match the workbook numerically, but they do not establish that an
`HP2-3` employee is on its professional Level 2–6 scale, nor prove which
classification or source the workbook author intended. Both rows remain
unaccepted candidates pending duty, employer, instrument and pay-point review.

A structured private comparison retains both source hashes, the exact pages,
workbook coordinates and the qualification above. The original workbook remains
unchanged. The previously retained HP agreement contains the salary table; an
attempt to retrieve a separate Queensland Health wage-sheet URL returned 404 and
is not used as evidence.

## Medical-officer classification range

The workbook's Queensland pathologist row 26 cites the Medical Officers award,
labels its classification range `L18-L27`, and records annual endpoints
$189,406 and $262,090. The [Medical Officers award reprint operative 1 March
2023](https://www.qirc.qld.gov.au/sites/default/files/2023-03/medical_officers_010323.pdf)
shows $189,406 at L18, $239,027 at L27, and $262,090 at L29 (PDF page 20,
visually inspected). Thus the upper workbook amount matches L29 in this table,
not the L27 described in its grade label. The reprint says its annual figures
are reference amounts based on rounded fortnightly rates and include a
1 September 2022 wage ruling. Reprint operation, wage-ruling date and any
certified-agreement or individual pay-effective dates are distinct.

This is an exact table comparison, not proof of author intent, a particular
pathologist's appointment, or the applicable pay agreement. Preserve the
original value and grade label as a conflicting historical candidate. A private
structured record retains the source hash, page, source dates and workbook
coordinates; redistribution rights remain unassessed.

## Installed 2022-column replay

The 1 September 2022 [General Employees reprint](https://www.qirc.qld.gov.au/sites/default/files/2022-09/hospital_health_010922.pdf)
and [Medical Officers reprint](https://www.qirc.qld.gov.au/sites/default/files/2022-09/medical_officers_010922.pdf)
confirm the six selected amounts in the later reprints, in both printed
units. The Medical Officers table has two L18 pay points, C2-1 and MO1-1,
at AUD 189,406 annually. L27 MO2-3 is AUD 239,027. The workbook's upper
value is AUD 262,090, the L29 MO4-1 rate and AUD 23,063 above L27.

The Health Practitioners agreement's 1 August 2023 Schedule 1 amendment and
the [23 September 2024 reprint](https://www.qirc.qld.gov.au/sites/default/files/2024-11/2023_cb43_reprint_230924.pdf)
carry the same selected HP2.1 and HP3.8 values in the 17 October 2022
column. Their certificates, fingerprints and page locations are recorded
separately. The 2024 reprint was certified by the Registrar on
19 November 2024 and identifies the original agreement's operative date as
26 May 2023. The annual amounts for these HP classifications are AUD 69,387
and AUD 111,858. The General Employees professional amounts used in the
workbook are AUD 69,031 and AUD 139,576.

One installed Python 3.15.2 replay checked 14 scoped references against the
held documents. The unit-quote interface priced one fortnight and one
annual reference independently. The two award reprints label their annual
values as references based on 26.089 times the rounded fortnightly rates.
The replay selected 2 September 2022 and 2 March 2023 for the respective
reprints and 2 August 2023 for the amended agreements. The agreement
comparisons used the stated 2022 wage columns.
The replay reproduced all ten annual endpoint literals in workbook rows
22–26, including both EB11 laboratory streams. It retained the published
differences at the practitioner and medical classification boundaries.

The same replay priced a two-hour fictional professional L2/1 activity
through the static and dated interfaces. With the annual reference held
at AUD 69,031 and 52 assumed weeks, the two results were **AUD 138,062/1,885**
using the workbook's 36.25-hour week and **AUD 69,031/988** using 38 hours.
The ratio is 152/145, approximately 4.83% higher with the shorter week.
The 2022 General Employees award's clause 15.1 and Schedule 8 distinguish
the usual 38-hour week from the 36.25-hour pathology continuity provision.
Actual appointment, duties, employer, pay period and continuity evidence
are needed to select the applicable instrument or hours.

The [source register](workforce-public-sector-sources.json) and
[scope inventory](workforce-public-sector-fine-scopes.json) retain the
edition links, conditional classifications and unresolved worker scope.
