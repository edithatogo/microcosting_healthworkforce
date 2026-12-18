# Workforce costing coverage — 30 November 2026

The [decision register](workforce-costing-scope-20261130.csv) covers the
same 576 unique targets as the [original screen](workforce-source-gap-screening-20261106.csv).
It records the industrial-system route, evidence for a specific scope where
available, and the reason to exclude a default price for each target. An
employee cost release needs the employer, occupation and classification,
employment basis, operative instrument and valuation date. A purchased-service
case needs its own provider terms, approved item, valuation date and fee basis.
A broad target can contain several such scopes. Review these scopes individually.

| Sector | Targets | Targets with a narrow conditional reference | Required decision |
| --- | ---: | ---: | --- |
| Public | 96 | 96 | Select the public employer, appointment and dated instrument chain. |
| Private | 96 | 96 | Match the employer and classified duties to the applicable agreement or award. |
| Not-for-profit | 96 | 96 | Identify the employing entity and service. Check any tax exemption for its own scope. |
| Research and academic | 96 | 96 | Identify the appointing university, hospital or institute and the staff stream. |
| Agency and on-hire | 96 | 96 | Use the agency employment instrument and check the host, placement dates and any protected-pay order. Price the agency fee from its contract. |
| Contracted service | 96 | 96 | Exclude genuine purchased services from employee costing. Price the service from its contract and check employment status and deemed-worker rules. |

A narrow conditional reference is recorded for every one of the 576 targets.
This includes 480 employment targets and 96 contracted-service targets.
Use the specified scope and obtain case-specific evidence before costing.
Eighty private and not-for-profit links reuse five classification groups from the national
MA000027 schedule; sixteen reuse one MA000034 nursing reference, and 48 reuse
three other national award references. Fifty-six medical-practitioner and
higher-education academic links reuse two further conditional award references;
55 of those targets had no prior reference. Ninety-six links reuse a separate
higher-education general-staff reference; 46 of those targets had no prior
reference. Sixty-four on-hire links reuse existing national award references,
subject to the specific coverage clauses below. The
Victorian advertisements below are role comparators, not accepted
employment costs. The NT nursing reference below has unresolved dates and is
not an accepted price. All 576 broad defaults are excluded. The 1,329
previously replayed quote records remain a separate count of source values
and cases, including the NT general
professional stream, whose exact occupational subtype must be supplied.

### Contracted community nursing and dental services — 3 December 2026

One DVA provider agreement chain supplies eight conditional state and
territory links for approved community nursing claims. NSW's dental voucher
scheme supplies the ninth link. Each retains the provider agreement,
eligibility, item, claimed or service date, and tax checks required for the
actual case. All 576 broad default costs remain excluded.
[Source batches](workforce-coverage-source-batches.json) ·
[Exact CLI examples](../../docs/unit_quote_cli.md#contracted-service-fees)

### DVA treatment and ambulance — 3 December 2026

Seven DVA service families add 56 links across the eight jurisdictions,
including a second source route for NSW dental. The links cover physiotherapy,
dental examinations, GP attendances, pathology, Aboriginal and Torres Strait
Islander health services, pharmacy dose administration aids and ambulance.
At that checkpoint, 32 contracted-service cells still needed a reference
across four families.
[Fee examples and source limits](../../docs/unit_quote_cli.md#dva-treatment-fees)

### Contracted support services and research — 3 December 2026

The four routes below supply 32 first references across eight jurisdictions.

| Family | Narrow route | Evidence needed to price a case |
| --- | --- | --- |
| Technical and assistant | Support at Home repair or maintenance of funded assistive equipment | Approved item and funding, warranty, responsible provider, qualified repairer and dated invoice |
| Administrative and managerial | AT-HM contracted home modification coordination and eligible equipment procurement administration | Approved project, binding terms, agreed charge and the applicable equipment or modification cap |
| Operational and support | Support at Home associated provider delivering general house cleaning | Eligible support plan, registered service, provider agreement, agreed inclusive fee and delivered hours |
| Research and academic | Commissioned health research or data collection through the Commonwealth MAS Panel | Eligible commissioning entity, approved panellist and scope, actual delivery jurisdiction, order and priced deliverables |

Support at Home allows an associated provider to deliver listed services.
The agreement holds the actual charge. Standard domestic assistance includes
administration and travel in the agreed unit price. AT-HM defines separate
eligible administration and coordination activities subject to distinct caps.
[Registered provider manual, sections 10 and 13](https://www.health.gov.au/sites/default/files/2026-09/support-at-home-program-manual-a-guide-for-registered-providers_0.pdf#page=130) ·
[AT-HM guidelines, pages 36 to 39](https://www.health.gov.au/sites/default/files/2025-10/at-hm-scheme-guidelines_0.pdf#page=36)

The Department of Health, Disability and Ageing is a non-corporate
Commonwealth entity. The MAS Research category includes eligible health
research suppliers. Supplier rates require the authorised quote or order
for the actual work. [Entity list, page 12](https://www.finance.gov.au/sites/default/files/2026-11/pgpa-bodies-list.pdf#page=12) ·
[MAS user guide, sections 3, 4, 14 and 15](https://www.finance.gov.au/sites/default/files/2026-10/mas-panel-user-guide-october-2026.pdf#page=4) ·
[Panellists](https://www.finance.gov.au/government/procurement/whole-australian-government-procurement/management-advisory-services-panel/mas-panellists)

#### Reproduce the AT-HM administration example

The manual's four items total AUD 562.80. The lower of 10% of that bundle
and AUD 500 is AUD 56.28. The manual separately records AUD 56.28 as the
agreed administration charge. The existing reimbursement ledger prices
that supplied eligible expense using the reviewed ceiling. An actual case
needs its own agreement, eligible cost and approved funding. [Manual, pages 177 to 179](https://www.health.gov.au/sites/default/files/2026-09/support-at-home-program-manual-a-guide-for-registered-providers_0.pdf#page=177)

```sh
.venv/bin/python -I - <<'PY'
import json
from fractions import Fraction
from pathlib import Path
from microcosting_healthworkforce.reimbursement import (
    ReimbursementPeriod,
    build_reimbursement_ledger,
)

sample = Path("examples/dapane/support-at-home-administration-example.json")
case = json.loads(sample.read_text())
period = ReimbursementPeriod.model_validate_json(json.dumps(case["period"]))
bundle = sum(map(Fraction, case["equipment_amounts_aud"].values()))
limit = case["administration_limit"]
assert period.cap is not None
assert Fraction(period.cap) == min(
    bundle * Fraction(limit["fraction_of_item_bundle"]),
    Fraction(limit["max_aud"]),
)
print(build_reimbursement_ledger(period).total)  # 1407/25 AUD
PY
```

### Research and university appointments — 2 December 2026

Nine held university notices describe 12 appointment scopes. Four additional
links reuse the existing public scopes for joint clinical academics in NSW
and WA and research nurses in the NT and Tasmania. The joint appointments
identify the health-service component. The UWA regional medical educator
notice has its own separate university scope. A combined calculation needs
the applicable university base, paid clinical loading and covered hospital
component for the same appointment and period.

| Jurisdiction | Newly referenced research cells | Appointment evidence |
| --- | ---: | --- |
| NSW | 3 | NSW Health's secondary Clinical Academic role and Charles Sturt University appointments in pharmacy practice and diagnostic imaging. |
| VIC | 2 | Deakin University Level C nursing and NIKERI Indigenous health academic roles. |
| QLD | 3 | Griffith University Level D and E paramedicine and dentistry academic appointments and a CQUniversity Level C nursing appointment. |
| WA | 2 | Joint clinical academics, the UWA regional medical educator and a UWA clinical psychology lecturer. |
| TAS | 1 | Department of Health Project/Research Nurse role. |
| NT | 1 | Department of Health Nurse Research Specialist at Nurse Level 4. |

The employer notices distinguish academic classifications and advertised base
salary from role qualifications and remuneration packages. The Charles Sturt
diagnostic imaging notice has incomplete digits for its Level B upper salary.
The review uses the separately stated Level C branch. The Deakin Level C
endpoints agree with the employer's current published salary table, whose exact
PDF bytes could not be retrieved through the CLI. The role references use
the held employer notices. Confirm the operative schedule, pay step, date and
employment basis for each cost release. All broad default prices are excluded.
[Deakin academic salary table](https://www.deakin.edu.au/__data/assets/pdf_file/0013/114502/2026-deakin-academic-salary-rates.pdf) ·
[Held source metadata](workforce-research-appointments-sources.json) ·
[Appointment scopes](workforce-research-appointments-fine-scopes.json)

### Research laboratories and health education support — 2 December 2026

Five employer notices add six scopes across five open research cells. The
Menzies notice offers Academic Levels D and E as separate alternatives.
The other scopes cover scientific work and laboratory or teaching support.

| Jurisdiction | Scope | Salary or classification evidence |
| --- | --- | --- |
| ACT | ANU clinical skills teaching support | ANU Officer 7, casual. The published hourly cash range of AUD 75.68–79.47 includes 25% casual loading. The university appointment is based at the Canberra Hospital campus. |
| NSW | Cancer Council NSW research laboratory operations | The June 2026 full-time laboratory manager vacancy identifies the employer and work. Its grade and salary table remain open. |
| NT | Menzies laboratory science research leadership | Advertised Academic Level D base AUD 162,446–178,015 and Level E base AUD 206,568, pro rata. Confirm the appointed level, step and fraction. |
| QLD | Griffith University nursing and midwifery simulation support | Continuing full-time HEW Level 4 in Logan. Advertised annual FTE base AUD 76,126–80,321. |
| VIC | Peter MacCallum clinical-trial testing project officer | Ongoing Medical Scientist Grade 3, RY9–RZ3, 80 hours per fortnight. Advertised annual base AUD 108,820–123,906. |

The university support and research laboratory entries each retain their own
staff stream. For costing, select the governing conditions and exact period.
The five originals are fingerprinted in the [source register](workforce-research-appointments-sources.json)
and linked in the [appointment inventory](workforce-research-appointments-fine-scopes.json).

### South Australian university appointment routes — 2 December 2026

Three Flinders University references cover different pay streams.

| Scope | Pay evidence and remaining inputs |
| --- | --- |
| Medical education | The continuing full-time Teaching Specialist at Academic Level B advertises AUD 115,871–137,122 annual base. The medical screen applies to an eligible medical practitioner in this university role. Confirm the appointment, step and any separate clinical loading. |
| Casual allied-health teaching | The South Australian register identifies an employment route. An actual engagement and its activity code, preparation and delivery quantities determine which Schedule 5 rates apply. |
| Medical-device research support | The full-time fixed-term FORGE role at Tonsley supports quality and regulatory operations. HEO6 advertises AUD 94,456–100,710 annual base. Confirm the appointed step and pay edition. |

The annual endpoints match Schedules 1 and 4 of the employer-held agreement
and the corresponding rows in the employer's salary table. The table is headed
18 April 2026. Clause 21 schedules the increase for 2 July 2026. Applying the
amounts before July requires evidence of the earlier payroll transition.
The approval records commencement on 27 July 2023 and nominal expiry on 3 July
2026. The employer's November update describes a proposed successor. Check its
operative date before using the current amounts for a later appointment.
[Agreement](https://staff.flinders.edu.au/content/dam/staff/pc/enterprise-agreement/enterprise-agreement-2023-2026/enterprise_agreement_2023-2026.pdf)
· [Salary table](https://staff.flinders.edu.au/content/dam/staff/pc/salary-rates/prof_and_acad_staff_salary_rates.pdf)
· [November bargaining update](https://news.flinders.edu.au/blog/2026/11/24/flinders-moves-to-reward-staff-sooner-with-18-per-cent-pay-rise-and-new-benefits/)

### Regional academic and research appointments — 2 December 2026

Eleven held primary editions support ten new research references. The
University of Tasmania expression of interest covers registered paramedics
at two campuses and shares one source fingerprint across those scopes.

| Jurisdiction | Scoped appointment evidence | Needed before costing |
| --- | --- | --- |
| NSW | Notre Dame Sydney Indigenous Health Lecturer at Level B, University of Tasmania Sydney casual paramedicine tutoring, and South Western Sydney Local Health District clinical trials nursing. | Select the academic pay step, tutoring activity and hours, or the actual nursing award classification and engagement. |
| SA | Flinders Riverland Aboriginal Health Lecturer at Level B and the Adelaide Level B nursing lecturer route. | Verify the relevant academic salary edition, pay step and appointment terms. |
| TAS | University of Tasmania Hobart casual paramedicine tutoring. | Verify the appointment, classified tutoring activity, hours and applicable pay schedule. |
| NT | Flinders Darwin Aboriginal and Torres Strait Islander Health and Paramedicine Level B lecturer roles, the Level C NT Medical Program clinical senior lecturer role, and Nhulunbuy Level B remote allied-health teaching and research. | Confirm the appointed discipline and applicable instrument, step and dates. Apply any hospital appointment under its own conditions. |

The NSW Health coding bulletin records the removal of the research suffix
from nursing classifications in 2014. The district careers page identifies
the nursing opportunity category and leaves the grade open. The Flinders
descriptions retain their printed update dates. Check the operative agreement
and any successor for the chosen valuation period. The held bytes and source
fingerprints are identified in the linked register.
[Employer sources](workforce-research-appointments-sources.json) ·
[Appointment scopes](workforce-research-appointments-fine-scopes.json)

### Research roles and historical trial budgeting — 2 December 2026

Seven primary sources support eight additional research and academic
references. The WA budget workshop supplies one fingerprint for its two
historical staff comparators.

| Jurisdiction | Scoped evidence | Open inputs for costing |
| --- | --- | --- |
| ACT | Canberra Health Services neonatal research nurse vacancy at Registered Nurse Level 2 in the August 2023 Gazette. | Appointed increment, employment basis, roster and governing instrument. |
| NSW | NSW Health Pathology's 2022 research programme identifies a Liverpool Hospital immunology research scientist role. | Grade, employment basis, operative instrument and period. |
| QLD | Griffith University Gold Coast clinical exercise physiology lecturer at Academic Level B and Nathan clinical bioinformatics Research Fellow at Grade 1. | Appointed discipline, pay step and operative schedule. |
| TAS | University of Tasmania Hobart GP rotation coordinator for a registered medical practitioner, continuing at 0.2 FTE. | Academic grade, pay step and operative schedule. |
| VIC | RMIT University Melbourne Senior Lecturer in Pharmacy at Academic Level C, full-time fixed term to 10 August 2029. | Appointed step and operative pay period. |
| WA | Department of Health 2015–2016 research-budget comparators for research nurse time at ANF Level 2.4 and Clinical Trials Coordinator time at HSU G-6.3. | Employing service, actual grade, operative schedule, quantity and cost inclusions. |

The WA workshop separates direct costs, on-costs and overheads. Its levels
describe budget comparators for the two roles. For a dated case, confirm the
applicable appointment and approved cost inclusions. The programme and
recruitment files stay with their original issuers and the held-source
evidence.
[Source register](workforce-research-appointments-sources.json) ·
[Appointment scopes](workforce-research-appointments-fine-scopes.json)

### Clinical academic and laboratory research sources — 2 December 2026

Seven primary records support seven additional research cells. Two Victoria
University posts share the paramedicine cell. The Metro South medical
director role links to medical research and the dedicated Indigenous health
service through the same appointment.

| Jurisdiction | Scoped evidence | Open inputs for costing |
| --- | --- | --- |
| VIC | Victoria University St Albans paramedicine teaching at Levels B and C. Monash Health's 2013 report records allied-health clinician research with Monash University. | Establish the appointment, applicable instrument, pay period and research activity. Confirm the Monash employing entity for the selected role. |
| SA | SA Pathology Bedford Park Medical Scientist in Bacteriology at MeS-2, with research alongside operational duties. | Confirm the appointment, research allocation, pay step and operative dates. |
| WA | UWA Indigenous health curriculum leadership in the Doctor of Medicine programme, tenurable Level C. | The notice gives both full-time and 0.5 FTE. Obtain the appointment fraction, pay step and term. |
| QLD | Princess Alexandra Hospital's Advanced Clinical Trials Pharmacist at HP5 and Metro South's Indigenous Health Service Medical Director. | Confirm the appointed pay step and periods. The medical director role lists alternative grades. Identify the research work separately from other responsibilities. |

The report and advertisements identify conditional routes for specific roles.
Confirm the assigned duties and operative pay instruments before calculating
any cost. [Source register](workforce-research-appointments-sources.json) ·
[Appointment scopes](workforce-research-appointments-fine-scopes.json)

### Clinical research and dental teaching appointments — 2 December 2026

Six primary records support five further research and academic cells. Each
scope retains the separate appointment and pay evidence it needs.

| Jurisdiction | Scoped evidence | Open inputs for costing |
| --- | --- | --- |
| ACT | Canberra Hospital Clinical Trials Pharmacist P71082, Pharmacist Level 2/3. ANU Indigenous health research fellow vacancy 564046, Academic Level C. | The pharmacist's legal employer, appointed step, employment terms and first full pay period. The fellow's actual contract, pay step and dates. |
| NSW | University of Sydney dentistry-qualified lecturer leading clinical teaching in dento-maxillofacial radiology, including dental research supervision. | Appointed grade, paid basis, instrument and dates. |
| SA | Adelaide Dental Hospital clinicians supervising University of Adelaide students in the 2019–2020 yearbook. Lyell McEwin Hospital clinical trial pharmacist in the 2023 site guide. | Dated employer and grade, paid basis and allocation to teaching or trials. |

ACT Gazette notice 02Q3C records AUD 99,336–128,816 annually. Its separate
AUD 135,130 personal upgrade matches step 3.5. The ordinary endpoints match
steps 2.1 and 3.4 in the held December 2025 agreement table. The position
description and Gazette refer to the same position number. ANU advertises
AUD 149,657–166,338 plus superannuation for a full-time fixed-term role
starting in January 2027. Both amounts are tied to their recruitment
editions. Case-level instrument and payroll date selection remains open.

[ACT role sources](workforce-act-role-sources.json) ·
[ACT role scopes](workforce-act-role-fine-scopes.json) ·
[Academic sources](workforce-research-appointments-sources.json) ·
[Academic scopes](workforce-research-appointments-fine-scopes.json)

### Clinical education and hospital research sources — 2 December 2026

Nine additional primary records and the existing ACT Pathology description
support ten research and academic screening cells.

| Jurisdiction | Scoped evidence | Open inputs for costing |
| --- | --- | --- |
| ACT | Canberra Hospital general medicine specialists with a potential unpaid ANU conjoint appointment. ACT Ambulance Service paramedic clinical educator. ACT Pathology HP3 genomics scientist with research duties. | Confirm the appointed grade, actual paid hospital activity, education or research allocation and operative pay dates. The pathology role shares its prior public-sector scope. |
| VIC | Monash Health gastroenterology group with hospital and university clinical academic roles. | Select the employer and terms for each role and establish the research allocation. |
| SA | Flinders University paramedicine teaching and research for registered paramedics. | Establish the academic appointment, grade, workload and dates. |
| WA | UWA paediatric dentistry research leadership and EMHS hospital clinical trials pharmacy. | Determine the declared role's employment stream, grade, allocation and paid terms. |
| TAS | Hospitals North West occupational therapy clinical education lead, AHP Level 4. Historical southern Tasmanian community pharmacy researcher. | Establish the chosen appointment, role, work pattern and operative terms separately. |
| NT | Historical regional hospital clinical trials pharmacy staffing. | Establish the individual workplace, employer, assigned pay point and paid trial time. |

The Tasmanian occupational therapy advertisement specifies permanent part-time
day work up to 38 hours per fortnight. Its summary endpoints and qualification
threshold match the December 2025 column of Schedule 5 Table 1. The prose
states a different lower amount and truncates the upper amount. Use the held
agreement and case-level payroll dates to determine the applicable rates.

| Tasmanian pay point | First full pay period on or after 1 December 2025 | First full pay period on or after 1 December 2026 |
| --- | ---: | ---: |
| AHP4-3 | AUD 131,122 | AUD 135,571 |
| AHP4-4 | AUD 135,445 | AUD 140,023 |
| AHP4-4 Qual | AUD 138,984 | AUD 143,669 |

[ACT scope register](workforce-act-role-fine-scopes.json) ·
[Tasmanian sources](workforce-tas-role-sources.json) ·
[Tasmanian scope register](workforce-tas-role-fine-scopes.json) ·
[Other research sources](workforce-research-appointments-sources.json) ·
[Other research scopes](workforce-research-appointments-fine-scopes.json)

### Dental education and pathology research sources — 2 December 2026

Eight held records support six further research and clinical education
cells. Two separate ACT dental scopes share one broad cell. The Tasmanian
pathology appointment reuses the held allied health agreement.

| Jurisdiction | Scoped evidence | Inputs still needed for costing |
| --- | --- | --- |
| ACT | Level 2 dentist position description with clinical supervision duties and a separate 2024 Gazette Level 1–2 vacancy, position 25853. | Confirm the role identity, appointed grade, agreement, work allocation and payroll period. The Gazette figures belong to the historical recruitment edition. |
| VIC | Royal Children's Hospital fractional fixed-term Junior Consultant Paediatric Dentist, with teaching and research duties. | Confirm the appointment fraction, classification, agreement edition and research allocation. |
| WA | PathWest QEII haematology staff presenting a clinical research collaboration with WA Country Health Service. | Confirm the participant's actual employer, classification, study duties and paid time. |
| TAS | Launceston General Hospital AHP Level 1–2 Medical Scientist research and education duties. Commonwealth report of supervised final-year dental placements in Hobart, Launceston and Devonport. | Select the science appointment's pay step and shift allocation. Establish the dental supervisor's occupation, appointment and paid duties independently of the placement fee. |
| NT | Menzies 2004 annual report and the published 2008 methods for Wave III of the Aboriginal Birth Cohort dental study. | Establish the historical joint appointment and paid research time. |

The Tasmanian science vacancy specifies permanent part-time shift work at
60.8 hours per fortnight. The dental placement report describes a bundled
historical institutional fee. Its supervision, assistant and supply costs
require independent employee rates and quantities before microcosting.

[Research sources](workforce-research-appointments-sources.json) ·
[Research scopes](workforce-research-appointments-fine-scopes.json) ·
[Tasmanian sources](workforce-tas-role-sources.json) ·
[Tasmanian scopes](workforce-tas-role-fine-scopes.json)

### Remaining research and academic source combinations — 2 December 2026

Six held records supply conditional references for the five remaining
research and academic combinations.

| Jurisdiction | Scoped evidence | Inputs still needed for costing |
| --- | --- | --- |
| VIC | WEHI Safety Advisor supporting research facilities, ongoing full-time at Professional Services Employee Level 6. The 2024 advertisement gives AUD 88,811–96,133 annually. | Confirm the appointed pay step, applicable instrument and chargeable time for the valuation period. |
| WA | Curtin PRECRU documents doctoral research by an employed St John WA paramedic. | Confirm the research appointment or stipend and any ambulance employment time allocated to research. |
| TAS | University of Tasmania College of Health and Medicine Aboriginal Research Fellow and a separate Hobart School of Medicine laboratory technical role. | Confirm each appointment, classification, paid work, allocation and operative pay dates. Establish secondment terms separately. |
| NT | Menzies Darwin research laboratory operations and a historical Laboratory Assistant position description at GSL 3 and 1.0 FTE. | Confirm the historical appointment, location for that edition, appointed pay step and applicable instrument. |

The Menzies description gives AUD 45,091–50,503 for its historical role.
The PDF creation date identifies the held file. The salary-effective date
remains unknown. All 576 default prices remain excluded. The two original
Victorian study wage records still require separate historical evidence.

[Research sources](workforce-research-appointments-sources.json) ·
[Research scopes](workforce-research-appointments-fine-scopes.json)

### Public hospital, ambulance and research appointments — 2 December 2026

The [source register](workforce-public-sector-sources.json) records 18 held
edition references. The [fine scopes](workforce-public-sector-fine-scopes.json)
connect 20 appointment or instrument scopes to 18 public targets across six
jurisdictions. Four of those scopes also link to the research cells above.

| Jurisdiction | New public cells | Narrow evidence |
| --- | ---: | --- |
| NSW | 1 | Clinical academics in secondary NSW Health appointments. PD2019_055 and the interim grade tables cover that component. |
| VIC | 2 | Monash Kingston food services and paediatric oncology research. The latter advertisement gives conflicting posting and closing dates. |
| SA | 2 | Salaried SA Ambulance Level 2 work and the two separately advertised Lyell McEwin clinical-trials streams. |
| WA | 5 | Royal Perth transport and the three-site All Purpose Orderly provision, patient-handling orderly, sterilisation technician, Level 1 Aboriginal Health Worker and joint clinical academic appointments. |
| TAS | 2 | Hospital Aboriginal Health Liaison Officer and the Department of Health's Project/Research Nurse in its re-entry program. |
| NT | 6 | Medical retrieval, Nurse Research Specialist, NT Health paramedic, Territory Pathology laboratory scientist, technical-stream Pharmacy Technician and Physical 2 health services support. |

The WA transport scope describes hospital patient transport. The regional
orderly allowance requires regular ambulance duties at Derby, Fitzroy Crossing
or Halls Creek. Registered paramedics and St John appointments require their
own evidence. The SA Ambulance approval began on 16 February 2026, with separate
first-full-pay-period wage and pay-point triggers. The 30 March variation
replaces the Emergency Operations Centre salary table.

The retained NT sources identify Department of Health paramedics separately
from St John employees, a technical-stream Pharmacy Technician under amended
Determination 1020 of 2026, and Physical 2 health services duties under Schedule
3. The Department's historical Professional 1 lab scientist description gives
a separate Territory Pathology scope. The NT retrieval salary and package
figures still need reconciliation. The Tasmanian re-entry register identifies
a Project/Research Nurse by role. Its Enrolled Nurse Grade 2 label applies to
the re-entry applicants, and the research nurse classification remains open.

All 96 public cells now have a narrow conditional reference. The actual
appointment, applicable instrument and valuation basis remain case-specific.
All 576 default prices remain excluded.

### NT Health administrative appointments

Two permanent full-time vacancies share the dated Schedule 11 salary table.
AO3 Emergency Department Receptionist endpoints of AUD 70,839 and 76,115
match the first and fourth AO3 rows. SAO2 Director NT Coding endpoints of
AUD 157,334 and 171,482 match the first and third SAO2 rows. All four
comparisons use the column headed 13 August 2026 on printed page 230.
The salary endpoints are distinct from the advertised remuneration packages.
Each appointment still needs its governing instrument, individual pay point
and operative pay period. The two fine scopes add one broad public reference.
[AO3 vacancy](https://jobs.nt.gov.au/Home/JobDetails?rtfId=361967) ·
[SAO2 vacancy](https://jobs.nt.gov.au/Home/JobDetails?rtfId=361693) ·
[Schedule 11](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1590713/ntps-2025-2029-enterprise-agreement.pdf#page=236)

Three further Victorian public references identify a Monash Health Grade 2
occupational therapist advertisement, an Ambulance Victoria triage practitioner
advertisement with a paramedic entry pathway, and an Alfred Health Aboriginal
mental-health trainee advertisement that closed in 2025. The last is historical;
its current employer and industrial instrument remain unconfirmed. The
Ambulance Victoria advertisement names AVEA 2024, and the employer's annual
report describes its commencement. These are conditional role references, not
evidence of an individual appointment, salary or complete instrument chain.

The Victorian batch now includes the Wodonga Dental Assistant Grade 2 position
description and Bendigo Health's Grade 1 or Grade 2 pharmacist advertisement.
The dental description names an agreement family and lists pay codes 2.1–2.5.
The applicable agreement edition and appointed pay point still require evidence.
Bendigo's advertised classification range has its own instrument and pay-point
questions. The pharmacy cell also links a separate state-reference award scope
limited by clauses 3 and 4, including the exclusion for constitutional
corporations covered by the national health professionals award.
[Wodonga position description](https://www.awh.org.au/Portals/0/PDs/Dental/PD0491%20Dental%20Assistant%20-%20Grade%20Two.pdf)
· [Bendigo advertisement](https://careers.lmhn.org.au/job/Pharmacist-Grade-1-or-Grade-2-Bend/1370700266/)
· [MA000157](https://awards.fairwork.gov.au/MA000157.html)

The South Australian Allied Health Professionals, Assistants and Psychologists
Enterprise Agreement 2025 names occupational therapists, dental therapists and
pharmacists. Its approval undertaking sets an AHA2 increment 3 salary floor
for certain allied-health assistants whose award classification would be OS1 or
the first two OS2 increments. Schedule 2.2 lists AHA1 increment 1 at AUD 52,382
and AHA2 increment 3 at AUD 67,979 for the first full pay period on or after
1 May 2026. The employer, covered agency, award equivalence, applicable payroll
period and later variations must be verified for an actual case. The [WA Country
Health Service salary page](https://www.wacountry.health.wa.gov.au/Our-workforce/Work-with-us/Allied-health-and-health-science-careers/Salaries-and-benefits---Allied-Health-Professionals)
lists a distinct allied-health classification stream; its [career page](https://www.wacountry.health.wa.gov.au/Our-workforce/Work-with-us/Allied-health-and-health-science-careers)
identifies physiotherapy among its roles. These references do not establish an
individual appointment or a universal rate. [SA agreement and undertaking](https://www.sahealth.sa.gov.au/wps/wcm/connect/7bf26112-eada-4777-a5b1-cdde7a344c41/Allied%2BHealth%2BProfessionals%2C%2BAssistants%2Band%2BPsychologists%2BEnterprise%2BAgreement%2B2025.pdf?MOD=AJPERES)

The [NSW dental-officer award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-dental-officers.pdf)
identifies a narrow public-hospital dental appointment. The [2026 HSU salary
attachment](https://www.health.nsw.gov.au/careers/conditions/Documents/health-services-union-attachments/hsu-pay-rates-2026.pdf)
lists dental-officer and hospital-assistant classifications. The [2026 NSW
Ambulance Paramedics award](https://lpab.nsw.gov.au/content/dam/dcj/ctsd/irc/documents/current-awards/008---nsw-ambulance-paramedics-state-award/20260805-008-AIRC-C10190.pdf)
identifies registered paramedic work levels and excludes employees located in
the County of Yancowinna. The salary attachment and paramedic award specify
first-full-pay-period triggers; the actual payroll calendar, employer,
appointment, qualification, classification and later variations remain
case-specific. These are conditional source references, not default prices.

Five Tasmanian Department of Health recruitment pages identify narrow role
references: an [oral-health therapist](https://careers.jobs.tas.gov.au/jobs/oral-health-therapist-dental-therapist-employment-register-north-tas-australia-north-west-south-statewide),
[dental assistant](https://careers.jobs.tas.gov.au/jobs/dental-assistant-employment-register-north-tas-australia-north-west-south-statewide),
[administrative assistant](https://careers.jobs.tas.gov.au/jobs/administrative-assistant-502206-north-west-tas-australia),
[asset maintenance officer](https://careers.jobs.tas.gov.au/jobs/tasequip-asset-officer-maintenance-511458-north-west-tas-australia)
and [intensive-care paramedic](https://careers.jobs.tas.gov.au/jobs/intensive-care-paramedic-fixed-term-and-casual-employment-register-statewide-tas-australia-south-north-north-west).
The advertised classifications and employment options are source references,
not individual appointments or accepted rates. Confirm the governing instrument,
classification, pay point, actual payroll period and any later variation before
pricing. The oral-health advertisement calls its agreement "No. 2 of 2025";
that wording has not been reconciled with the separately held 2025 agreement.
The latter's wage-effective dates and payroll-period rules remain distinct from
an advertisement's range or closing date.

The [NT Health allied-health recruitment register](https://jobs.nt.gov.au/Home/JobDetails?rtfId=360251)
names pharmacists and dental or oral-health therapists among the professions
considered for Professional 1–3 appointments. Selection is based on relevant
experience, and the register lists different employment bases. This recruitment
reference does not identify a particular worker's appointment, agreement, pay
point, roster or entitlement. It does not establish that the whole dental or
pharmacy family is covered.

The [WA PACTS 2024 agreement](https://fsfhg.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Salaried-officers/WA-HEALTH-SYSTEM---HSUWA---PACTS-INDUSTRIAL-AGREEMENT-2024.pdf)
identifies dentists, pharmacists and medical scientists as specified callings
under clause 21.5, subject to the covered employment and qualification
requirements. It was registered on 19 March 2025 and replaced the 2022
agreement. Schedule 2 supplies classification and increment references;
clause 21.2 limits retrospective salary entitlement for employees whose
employment ended before registration. Separate Dental Health Services
instruments also exist. Confirm the actual employer, appointment, applicable
instrument, classification, pay point and dates before pricing. These are
three conditional references, not default costs for all workers in the broad
families.

The ANU eHealth Clinical Psychologist advertisement identifies a fixed-term,
0.2 FTE ANU Officer 8 (Specialist) role with an annual full-time-equivalent
range of AUD 124,392–133,017. The 18 June 2026 column of the University's
agreement Schedule 3.1 contains those amounts at ANUO8 steps 1 and 2. Clause
22.3 specifies the first full pay period commencing on or after the stated date;
the actual payroll boundary and the position's individual pay point are not
established. The advertisement offers 17.5% superannuation; clause 25.1 of
the retained agreement states 17% for non-casual staff. An advertised benefit
can exceed an agreement rate, so this difference is not itself proof of an
error. Verify the current instrument, applicable contract and contribution
basis before valuing the additional amount. This one role does not establish an
appointment, a current universal university rate or the historical Victorian
study wages. [Advertisement](https://jobs.anu.edu.au/jobs/ehealth-clinical-psychologist-canberra-act-act-australia)
· [Agreement, clauses 22.3 and 25.1 and Schedule 3.1](https://services.anu.edu.au/files/2024-03/ANU%20Enterprise%20Agreement%202023-2026%20Approved.pdf)
· [Employer salary schedule](https://services.anu.edu.au/human-resources/enterprise-agreement/schedule-3-professional-staff-salaries)

The Tasmanian Department of Health's allied-health employment register lists
pharmacists and medical scientists among Level 1–2 professions and advertises
AUD 81,614–117,074 pro rata across several possible employment bases. Those
amounts match the first and qualified upper points in the agreement's December
2025 column. The agreement separately lists December 2026 amounts, effective
from the first full pay period commencing on or after 1 December 2026. The
register does not establish an individual's appointment, qualification,
payroll dates, casual loading or applicable current amount.
[Employer register](https://careers.jobs.tas.gov.au/jobs/allied-health-professional-fixed-term-and-casual-employment-register-2026-2028-north-tas-australia-north-west-south-statewide)
· [Agreement, Schedule 5 Table 1](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855133/Allied-Health-Professionals-Public-Sector-Union-Wages-Agreement-2025.pdf#page=100)

Three Canberra Health Services position descriptions identify a rotational
clinical pharmacist at Pharmacist Level 2/3, a senior diagnostic genomics
scientist at Health Professional Level 3, and a community Aboriginal Health
Worker at Professional Officer Class 2. The employer's agreement guide lists
pharmacists and health professionals under the health-professional agreement,
and professional officers under the technical-professional agreement. The
descriptions are role-specific references; confirm the employing entity,
appointment, pay point, employment basis, operative instruments and period
before costing. [Pharmacist](https://www.canberrahealthservices.act.gov.au/careers/position-descriptions/allied-health-and-corporate-pds/clinical-pharmacist-division-of-medicine-rotational-pharmacist-level-23-pharmacy)
· [Scientist](https://www.canberrahealthservices.act.gov.au/careers/position-descriptions/allied-health-and-corporate-pds/senior-genomics-scientist-health-professional-officer-level-3-diagnostic-genomics)
· [Aboriginal health worker](https://www.canberrahealthservices.act.gov.au/careers/position-descriptions/allied-health-and-corporate-pds/aboriginal-health-worker-community-professional-officer-class-2-aboriginal-and-torres-strait-islander-health-hub)
· [Agreement guide](https://www.canberrahealthservices.act.gov.au/careers/enterprise-agreeements)

For one South Australian public Aboriginal health role, the Women's and
Children's Health Network advertises an ASO5 Aboriginal Health Worker or
Aboriginal Clinical Health Practitioner as a full-time fixed-term position,
with an annual range of AUD 92,122–102,456. The 2026 salaried agreement's
ASO5 table has matching first and fourth increments for the first full pay
period on or after 1 July 2026. This is a particular advertised role, not a
default rate for all Aboriginal health work; appointment, step, pay-period
start, applicable award floor and later changes remain to be assessed.
[Employer role listing](https://careers.pageuppeople.com/532/cai/en/job/949158/myh-north-aboriginal-clinical-health-practitioner-aboriginal-health-worker)
· [Salaried 2026 agreement](https://www.agd.sa.gov.au/industrial-relations/current-agreements/South-Australian-Public-Sector-Enterprise-Agreement_-Salaried-2026-1.pdf)

For South Australian public health ancillary employees, the approved Weekly
Paid 2025 agreement lists Level 2 increment 2 at AUD 1,268.82 per week in
Schedule 2.8 and AUD 1,269.53 in the regional/direct-care Schedule 2.12 for
the first full pay period commencing on or after 1 July 2026. Clause 12.7
requires a greater-of comparison for regional/direct-care staff, including
applicable SCHADS and Aged Care Award rates and the Schedule 2.8 amount.
Confirm actual agency, duties, regional and direct-care status, classification,
pay period, relevant award minimums and existing wage before pricing.
[Approved agreement, clauses 12.7–12.9 and Schedules 2.8 and 2.12](https://www.saet.sa.gov.au/app/uploads/2025/12/ET-25-04997-EA-Order.pdf)

For Queensland public Aboriginal and Torres Strait Islander health work,
the HWF EB3 agreement identifies eligible roles and requires employees aged
21 or over in HWF1 to receive at least HWF1.3. Queensland Health's indexed
2026 table lists HWF1.3 at AUD 2,719.40 per fortnight. Its agreement table
predates the published CPI uplift. The relationship to the award's operational
pay points remains unresolved; this is a review reference, not an accepted
worker rate. [HWF EB3 clauses 4, 7 and 39](https://www.qirc.qld.gov.au/sites/default/files/2026-01/2026_cb159.pdf)
· [Employer wage table](https://www.health.qld.gov.au/hrpolicies/wage-rates/aboriginal-torres-strait-hw)

For a Queensland Health hospital and health service operational employee,
the award's September 2026 reprint lists OO2.1 at AUD 2,497 per fortnight;
the employer's indexed EB12 table lists AUD 2,519.00 for the same point and
76-hour table. Queensland Health says the higher corresponding award rate
applies where it exceeds the agreement rate. Its separate public-service
table uses 72.5 hours and must not be substituted for this stream. A cleaner
is an indicative operational occupation, not proof of OO2 classification.
Both indexed wage pages remain referenced rather than held; select the actual
appointment, governing instrument, age, classification, dates and employment
basis before costing. [HHS award, clause 12.3 and Schedule 2](https://www.qirc.qld.gov.au/sites/default/files/2026-09/hospital_health_010926.pdf)
· [Employer operational table](https://www.health.qld.gov.au/hrpolicies/wage-rates/operational)

For Queensland public ambulance work, the QAS 2025 agreement's Schedule 3
describes qualified Advanced Care Paramedics at Level 2 Band 2.
The employer's CPI-updated Schedule 1 lists AUD 3,582 per fortnight from
1 September 2026; the separately published annual reference is AUD 93,452.
The original agreement's table predates the CPI adjustment. The applicable
award, appointment, classification, dates, roster and employment basis must be
confirmed before costing a real worker. Neither reference includes allowances
or establishes a complete employment cost. The award's qualified ACP rates
range from AUD 3,352 to 3,510 per fortnight; the precise agreement-to-award
pay-point mapping still requires verification. The agreement's separate
internship reference is not qualified here.
[Certified agreement, Schedule 3](https://www.qirc.qld.gov.au/sites/default/files/2025-12/2025_cb140.pdf#page=53)
· [QAS updated wage schedule](https://www.ambulance.qld.gov.au/__data/assets/pdf_file/0034/484918/Schedule-1-Updated-Wage-rates-2026.pdf)

For WA public medical appointments, the 2024 medical practitioners agreement
lists Resident Medical Officer Year 1 annual base salary of AUD 102,377 in
Schedule 1 and AUD 128,760 in Schedule 3, both on and from 3 September 2026.
Schedule 3 applies to WA Country Health Service appointments north of 26 degrees
south and prevails over inconsistent agreement provisions. These are alternative
scopes, not amounts to combine. The agreement excludes clinical academics
employed under its named separate agreement or a replacement.
The agreement was registered on 28 November 2024 and has a nominal expiry of
2 September 2027; the commission register listed it in force at this review.
Confirm the actual employer, instrument, location, appointment, payroll period,
subsequent changes and additional costs before pricing.
[Agreement, Schedule 1](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf#page=85)
· [Schedule 3](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf#page=106)
· [Commission register](https://www.wairc.wa.gov.au/resources/agreements?id=WAH041)

For South Australian public nursing, Appendix 6 of the 2022 agreement lists
the 2025 annual amounts of AUD 74,831 and AUD 102,103 for the first and ninth
increments of Registered Nurse/Midwife Level 1. Its heading uses the first full
pay period after the cited date. The employer's 2022 advice separately describes
first-full-pay-period commencement; the approval order and agreement also retain
their previously recorded different operation dates. The agreement's nominal
expiry was 31 July 2025. These historical rows do not establish a current rate,
an actual pay calendar or an individual appointment. Current interim-pay
authority and subsequent instruments remain to be qualified.
[Agreement, Appendix 6](https://www.agd.sa.gov.au/industrial-relations/current-agreements/Nursing-midwifery-EA-2022.pdf#page=52)
· [Approval and date context](public-nursing-source-chain-20261107.md#sources-and-material-distinctions)

For NSW public pharmacy, the 2025 award's Table 1 lists Grade 1 Year 1 and
Year 5 at AUD 1,668.95 and AUD 2,171.37 per week in the 2026 column. The
column applies from the first full pay period on or after 1 July 2026. The
award covers specified NSW Health Service classifications and excludes the
County of Yancowinna. The Commission register records the award made on
14 October 2025, effective from 1 July 2025 and published on 21 January 2026.
The award says it remains in force for two years from 1 July 2025; subsequent
variations, the actual employer, registration, classification and pay calendar
still require review. The amounts are salary references, not complete costs.
[Award, clause 8 and Table 1](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-pharmacists.pdf#page=5)
· [Commission register, code 723](https://irc.nsw.gov.au/industrial-instruments/awards/IRC_procedures_legislation_awards_index_H.html)

The reviewed NT Health P2 diagnostic radiographer example uses the
employer's October 2026 position description and a declared full-time
Schedule 3 day-shift appointment. Use the applicable pay point, eligibility
and roster for each appointment.
[Employer position description](https://jobs.nt.gov.au/Home/DownloadAttachment/901885?rpFile=False)
· [Exact costing replay](../tracks/workforce-conditions-costing-v2_20261106/plan.md#nt-health-professional-2-day-shift-replay--30-november-2026)

For Queensland public nursing, a Metro South Health registered nurse Grade 5
advertisement supplies a full-time fortnightly salary range. Its endpoints
have synthetic ordinary-hours replays. Select the actual appointment, rate,
roster and other conditions before costing a worker.
[Role scope and limits](../tracks/workforce-source-coverage_20261106/plan.md#metro-south-health-registered-nurse-scope--30-november-2026)

For NT public nursing, the 2022–2026 agreement's annual Nurse 2 table and
its salary-date undertaking both list AUD 85,008 for point 2.2 and AUD
106,722 for point 2.7 in their respective 2025 columns. OCPE's rate page
repeats these amounts but labels them effective 19 August 2025; the undertaking
labels its 2025 column 14 August. Clause 19 also uses a first-full-pay-period
trigger. These are source observations, not an accepted dated cost release.
Resolve the undertaking, payroll calendar, applicable instrument and actual
appointment before pricing. The 2026 bargaining bulletin presents its
replacement agreement as an offer; it also lists a different current point 2.1
amount from the agreement and OCPE table. That difference remains unresolved.
[Agreement and undertaking](../tracks/workforce-source-coverage_20261106/plan.md#nt-nursing-pay-date-discrepancy)
· [OCPE table](https://ocpe.nt.gov.au/employment-terms-and-conditions/rates-of-pay/nurses-and-midwives)
· [Bargaining bulletin 7](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreement-negotiations/ntps-nurses-and-midwives-enterprise-agreement/bulletin-7)

For Tasmanian public nursing, Schedule 1 of the filed 2023 agreement lists
Grade 3 Year 1 at AUD 80,524 and Year 9 at AUD 102,295 in its base salary
column effective from the first full pay period commencing on or after
1 December 2025. The separate one-off low-income payment is not part of that
base salary column. A Department of Health employment register advertises
Grade 3–4 salaries per annum, pro rata. Select the employer, appointment,
grade, year, operative instrument and actual payroll period before using a
salary; a base salary alone is not a complete employment cost. The 2026
negotiations page describes its later salary table as an indicative offer,
not an approved replacement.
[Filed agreement, Schedule 1](https://www.tic.tas.gov.au/__data/assets/pdf_file/0011/738866/Nurses-and-Midwives-Tasmanian-State-Service-Agreement-2023.pdf#page=22)
· [Filing decision](https://www.tic.tas.gov.au/__data/assets/pdf_file/0012/738867/2023-TASIC-66-T15086-of-2023-Filing-of-the-Nurses-and-Midwives-Tasmanian-State-Service-Agreement-2023.pdf)
· [Department employment register](https://careers.jobs.tas.gov.au/jobs/acute-sub-acute-registered-nurse-registered-midwife-employment-register-statewide-tas-australia)
· [Government negotiations](https://www.tas.gov.au/tss-negotiations)

For private and not-for-profit nursing, the national Nurses Award's
non-aged-care registered nurse Level 1 table lists pay point 1 at AUD 1,219.50
per week and AUD 32.09 per hour, and point 8 and thereafter at AUD 1,465.50
per week and AUD 38.57 per hour. The relevant variation applies from the first
full pay period starting on or after 1 July 2026. These are published minimums
for a particular classification, not accepted prices for the broad cells.
Determine the employer's industrial system, applicable award or agreement,
work and classification. WA employers can be in either industrial system.
The award has separate aged-care rates and transition rules; it also excludes
some settings and nursing-assistant work. The weekly and hourly columns are
independently published values and must not be treated as exact conversions.
[Nurses Award, clauses 4 and 15](https://awards.fairwork.gov.au/MA000034.html)
· [2026 wage review](https://www.fairwork.gov.au/about-us/workplace-laws/annual-wage-review/annual-wage-review-2026)
· [Aged-care changes](https://www.fairwork.gov.au/about-us/workplace-laws/award-changes/major-award-changes/changes-to-minimum-pay-rates-in-the-nurses-award)

Three further national references are linked conditionally to private and
not-for-profit targets across the eight jurisdictions. Their selected adult,
ordinary minimums are shown below; weekly and hourly columns are independent
published amounts. The relevant 2026 variations use the first full pay period
starting on or after 1 July. These references do not establish an employer's
system, worker classification, applicable agreement, allowances or on-costs.

| Award and narrow classification | Weekly | Hourly | Scope limitation |
| --- | ---: | ---: | --- |
| [MA000012](https://awards.fairwork.gov.au/MA000012.html), community pharmacist | AUD 1,586.30 | AUD 41.74 | The award defines community pharmacy and excludes a business owned by a hospital or public institution or operated by government. The 1 December 2026 junior-rate change concerns pharmacy assistants. |
| [MA000098](https://awards.fairwork.gov.au/MA000098.html), Ambulance Officer Year 1 | AUD 1,309.50 | AUD 34.46 | The award covers its defined ambulance and patient-transport industry and classifications; it does not establish a public or contracted-service appointment. |
| [MA000115](https://awards.fairwork.gov.au/MA000115.html), Generalist Health Worker Grade 3 Level 1 | AUD 1,244.80 | AUD 32.76 | Coverage depends on the defined occupation or community-controlled health service, applicable exclusions and the actual classification. |

The three sources are reused across 48 broad targets, not 48 separate
acquisitions or verified employer decisions. WA requires its industrial-system
determination. Select the employer, instrument, work, classification, payroll
period and any other conditions before costing; all broad defaults remain
excluded.

The same references are also linked to 64 on-hire screening targets across
eight jurisdictions. They are conditional leads to the following particular
classifications, not a determination for each agency or placement:

| Award | On-hire clause and selected reference boundary |
| --- | --- |
| [MA000027](https://awards.fairwork.gov.au/MA000027.html) | Clauses 4.3–4.4 address covered health-industry and health-professional on-hire work, subject to exclusions and, for clause 4.4, any more appropriate modern award. The existing Schedule C health-professional, support, dental-assistant and pathology-collector references retain their original dates and transition boundaries; they do not price every profession in those broad families. |
| [MA000034](https://awards.fairwork.gov.au/MA000034.html) | Clause 4.5 addresses on-hire classifications where no more appropriate modern award covers the employer. The reference is the non-aged-care RN Level 1 minimum, not a general midwifery or aged-care price. |
| [MA000012](https://awards.fairwork.gov.au/MA000012.html) | Clause 4.3(a) addresses covered on-hire work in the defined community pharmacy industry. The reference is an adult community pharmacist minimum; the definition excludes a business owned by a hospital or other public institution or operated by government. |
| [MA000098](https://awards.fairwork.gov.au/MA000098.html) | Clause 4.4 addresses covered on-hire work in the ambulance and patient-transport industry. Clause 4.3 excludes employers bound by specified other awards. The reference is Ambulance Officer Year 1. |
| [MA000115](https://awards.fairwork.gov.au/MA000115.html) | Clause 4.3 addresses specified on-hire work in the Aboriginal community controlled health services industry or specified health-worker and practitioner work for a public or private medical practice. The reference is Generalist Health Worker Grade 3 Level 1. |

Each clause operates with its award's exclusions. Check the legal employer's
industrial system, actual duties and classification, host and placement dates,
agreement or applicable award, relevant protected-pay order and pay period.
WA can involve either industrial system. These employee references are not an
agency's complete charge: its fee and other terms require the contract. All
broad defaults remain excluded.

Two further national references apply only where their specific coverage and
classification requirements are met. The [Medical Practitioners Award](https://awards.fairwork.gov.au/MA000031.html)
lists a resident medical practitioner at pay point 1 at AUD 70,529 per year,
AUD 1,356.33 per week and AUD 35.69 per hour. Its definition is limited to
specified healthcare settings, and clause 4.3 addresses on-hire employees
subject to its conditions and exclusions. The [Higher Education Academic
Staff Award](https://awards.fairwork.gov.au/MA000006.html) lists Level A step 6
at AUD 81,432 per year and AUD 41.08 per hour. Its industry definition and
academic classification do not automatically cover an independent research
institute or every research worker; a relevant doctorate or specified
coordination duties also trigger the step-6 floor described in the award.

The selected rate variations apply from the first full pay period starting on
or after 1 July 2026. These are alternative published rate bases, not amounts
to add. Confirm the employer's industrial system, applicable instrument,
setting, duties, classification and payroll period. For on-hire work also
check any protected-pay order and the separate agency charge. These links do
not establish an actual appointment or a fully loaded cost, and broad default
costing remains excluded.

The [Higher Education General Staff Award](https://awards.fairwork.gov.au/MA000007.html)
lists HEW 5.1 at AUD 66,928.49 annually, AUD 35.02 per hour for professional,
administrative, clerical, computing and technical (PACCT) staff, and
AUD 33.87 per hour for other staff. The published hourly columns use 36.75
and 38 weekly hours respectively. They are alternative bases, not rates to
combine. The award covers only its defined higher-education industry and
general-staff classifications, with conditional on-hire coverage and
exclusions. Actual employer, duties, staff category, classification,
instrument and pay period remain unverified.

For NSW public nursing, the 2025 Public Health System Nurses' and Midwives'
State Award lists weekly salaries of AUD 1,566.70 for a first-year registered
nurse or midwife and AUD 2,199.60 for year eight and thereafter in its
1 July 2026 column. NSW Health's May 2026 information bulletin repeats those
amounts. Award clause 59 describes its nursing and midwifery scope and states
the general commencement and duration; the next displayed rate column begins
1 July 2027. A synthetic three-quarter-week exposure was checked against each
selected rate. Review the actual employer, appointment, year, instrument
variations and roster before using either price; the example does not establish
an employee's pay or calculate allowances.
[Award, Table 1](https://www.health.nsw.gov.au/careers/conditions/Awards/nurses.PDF#page=95)
· [NSW Health bulletin](https://www1.health.nsw.gov.au/pds/ActivePDSDocuments/IB2026_018.pdf#page=6)

For two NSW Health Service classifications, the 2026 annual salary column
lists AUD 79,419 for a Level 1 Year 1 health professional and AUD 67,612
for a first-year Aboriginal Health Worker. Both columns apply from the first
full pay period on or after 1 July 2026. The health-professional award lists
occupational therapists among its classifications and excludes the County of
Yancowinna. The Aboriginal health-worker award defines that role separately,
points to the salary award, and allows eligible qualified workers to commence
at Year 2. Its scope and applicable Broken Hill provisions require their own
review; the hypothetical examples select appointments outside that county.
These are narrow source references, not actual appointments or complete costs.
[Health professionals award, Table 1](https://www.health.nsw.gov.au/careers/conditions/Awards/health-professional.pdf#page=15)
· [Aboriginal health workers award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-nsw-health-ahw.pdf)
· [Health professional salaries award, Table 1](https://www.health.nsw.gov.au/careers/conditions/Awards/health-professionals-salaries.pdf#page=5)

For Victorian public nursing, Appendix 2 of the approved 2024–2028 agreement
lists weekly salaries on and from 30 November 2026 of AUD 1,619.00 for RN
Grade 2 Year 1 (Graduate Year, YP2) and AUD 2,089.40 for RN Grade 2 Year 8
(YP9). The employer-hosted copy includes the approval; the regulator's PDF
was unavailable in the earlier source review. The agreement names employers
and excludes employment solely or predominantly in public mental-health
services from its RN and EN definitions. Other table columns use a first-full-
pay-period convention, so their operative dates require separate review.
[Agreement, Appendix 2](https://westernhealth.org.au/sites/default/files/2025-08/Approved%20Nurses%20and%20Midwives%20Agreement%202024-2028.pdf#page=238)
· [Source scope and approval](public-nursing-source-chain-20261107.md)

For Western Australian public nursing, the 2024 ANF agreement lists RN/midwife
Level 1.1 at AUD 85,848 and Level 1.8 at AUD 112,644 on and from 12 October
2026. A public-employer advertisement identifies the same RN Level 1 range as
annual, pro rata. The agreement is limited by its named employers, occupations
and union membership or eligibility, with express exclusions including most
Director General employees; the Central Referral Service exception is specific.
[Agreement, clause 17](https://www.breastscreen.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Nurses-Registered-and-Enrolled-Mental-Health/WA-Health-ANF-Agreement-2024.pdf#page=29)
· [Employer advertisement](https://search.jobs.wa.gov.au/en/jobs/scgophcg-registered-nurse-enrolled-nurse-all-specialties-pool-western-australia-australia)

Separate synthetic three-quarter-unit exposures for each Victorian weekly and
WA annual reference were checked with exact arithmetic. These are alternative
illustrations, not a worker's payroll or proof of eligibility. Check the actual
employer, classification, coverage, any subsequent variations and roster before
using a price; no conversion between weekly and annual amounts is assumed.

For Victorian research roles, MCRI advertised a full-time bioinformatician
on 22 June 2022 at AUD 98,092–114,992 per year plus super. The associated
position description names Research Salaries Level A Step 6 to Level B Step 2.
A separate 20 July 2022 research-assistant advertisement gives AUD
79,920–97,330 plus super and its position description names Research Salaries
Level A Steps 1–5. These are two advertised roles on their respective dates;
they do not establish an actual appointment, an instrument's full salary table,
or the workbook's professional-and-administrative Level 5–8 amounts.
[Bioinformatician advertisement](https://www.ethicaljobs.com.au/members/mcrijobs/bioinformatician)
· [Position description](https://static.ethicaljobs.com.au/media/1655878914_BAKAF_.pdf)
· [Research-assistant advertisement](https://www.ethicaljobs.com.au/members/mcrijobs/research-assistant-bioinformatics)
· [Position description](https://static.ethicaljobs.com.au/media/1658296243_owhvZ_.pdf)

Two other MCRI advertisements show the published model's AUD 79,624 lower
annual amount in 2022: a part-time project officer range of 79,624–86,181
pro rata and a full-time finance analyst range of 79,624–91,460, both plus
super. Neither advertisement establishes the study's appointment or the
applicable classification step. The finance position-description link returned
404, and the project-officer advertisement does not provide a grade. Matching
an amount does not prove that either advertisement was the workbook's source.
[Project officer, 30 September 2022](https://www.ethicaljobs.com.au/members/mcrijobs/project-officer-7)
· [Finance analyst, 25 August 2022](https://www.ethicaljobs.com.au/members/mcrijobs/finance-analyst)

A separate 23 June 2021 VCGS software engineer or bioinformatician
advertisement gives AUD 112,982–131,815 plus super. The posting does
not state the pay period. Its position description names Professional
and Administrative Levels 8–9.
This earlier senior-role comparator does not supply the 2022 Level 5–8
salary schedule or either endpoint step for the study.
[Advertisement](https://www.ethicaljobs.com.au/members/MurdochVCGS/software-engineer-bioinformatician)
· [Position description](https://static.ethicaljobs.com.au/media/1624405276_2j6YL_.pdf)

VCGS advertised a full-time laboratory-technician role on 27 June 2022 at
AUD 61,845–72,921 per year plus super. Its linked position description names
Professional and Administrative Salaries Levels 3–4 in the Biochemical
Genetics Division. This is a comparator for that advertised role; it does not
identify the employer, classification or pay of the study's technician, whose
workbook row remains unresolved.
[Laboratory-technician advertisement](https://www.ethicaljobs.com.au/members/murdochvcgs/laboratory-technician)
· [Position description](https://static.ethicaljobs.com.au/media/1656291062_kDFQF_.pdf)

Two further VCGS advertisements link salary ranges to their own position
descriptions. A 24 January 2022 Clinical Genomics Specialist (Scientist)
role advertised AUD 117,826.80–136,344.00 per year plus super. Its position
description names Medical Scientist Grade 4 Years 1 and 2 at the lower amount
and Grade 4 Year 5 at the upper amount. An 11 March 2022 Communications
Coordinator role advertised AUD 82,030–97,063 per year plus super; its
position description names Professional and Administrative Levels 5–6, but
does not identify endpoint steps. Both roles were advertised full time.
[Scientist advertisement](https://www.ethicaljobs.com.au/members/MurdochVCGS/scientist-clinical-genomics-service-specialist)
· [Scientist position description](https://static.ethicaljobs.com.au/media/1642997107_FKoGw_.pdf)
· [Communications advertisement](https://www.ethicaljobs.com.au/members/MurdochVCGS/communications-coordinator)
· [Communications position description](https://static.ethicaljobs.com.au/media/1646961020_gpqjv_.pdf)

These are dated references for the advertised roles, not complete salary
schedules or evidence of an actual appointment. The medical-scientist scale is
distinct from the Professional and Administrative scale. Neither reference
resolves the study's technician employer or bioinformatics endpoint steps.
The captured source bytes and four exact price replays using synthetic
quantities remain in private evidence. Existing broad-cell defaults remain excluded.

## Victorian advertised ranges

The [advertised roles](workforce-victorian-fine-scopes.json) have
separate identities from the five study roles. The
[register](workforce-victorian-scope-sources.json) dates each posting
from its publication metadata. For the 14 new records, retrieval time
records when the retained copy was read for this review. A posting date
cannot establish a wage start date. Linked descriptions supply the
classification only where they identify it.

The [September 2021 VCGS lead software posting](https://www.ethicaljobs.com.au/members/MurdochVCGS/lead-software-engineer)
also links to [Professional and Administrative Levels 8–9](https://static.ethicaljobs.com.au/media/1631151850_3SCin_.pdf).
Its amounts differ from the June posting. Neither 2021 ad nor the 2022
research assistant ad identifies a pay period. These three ranges remain
available for review and are omitted from annual comparisons.

For the project officer, laboratory technician and communications
coordinator, the employer's stated range differs from the recruitment
site's search band. Use the employer text. The project officer figure
is subject to pro rata payment for 0.4 to 0.6 FTE. The comparison uses
the quoted figures before any adjustment or superannuation.

| Workbook cell | Role | Same amount in an annual posting |
| --- | --- | --- |
| V4 | Laboratory technician | Project officer and finance analyst, lower bound |
| V7 | Bioinformatics | Project officer and finance analyst, lower bound |
| X6 | Administration | Finance analyst, upper bound |

The other three unmatched Victorian cells (X4, V6 and X7) have no
corresponding endpoint in these six annual ads. The ads cannot
establish the original employer, classification or source. Recover
the study's position descriptions and salary schedules before
attributing a wage. See the [comparison command](../../docs/source_candidate_links.md#compare-historical-salary-endpoints).

## ACT salary-table candidates

Eight ACT public-sector targets now link to specific classification rows in
five held official editions. The table references are candidates only; they do
not establish an actual appointment, current instrument, pay point or payroll
period. A base salary is not a complete employment cost. The ambulance example
has a further roster restriction. The source review records table values,
dates, document hashes and qualification limits.
[ACT candidate table](act-public-sector-source-batch-20261106.md#selected-salary-table-candidates--30-november-2026)

## Source routes

The public routes below start from the named health employer or industrial
register. NSW, QLD, SA, TAS and WA state public employers use their state
system. ACT and NT public employers generally use the national system,
as do most Victorian public employers, subject to the stated exceptions.
For WA's other sectors, check the employer's legal structure and activities
before selecting a system. [Fair Work system coverage](https://www.fairwork.gov.au/about-us/legislation/the-fair-work-system/default)

| Jurisdiction | Public source route |
| --- | --- |
| NSW | [NSW Health awards and determinations](https://www.health.nsw.gov.au/careers/conditions/Pages/awards.aspx) |
| VIC | [Victorian public health enterprise agreements](https://www.health.vic.gov.au/health-workforce/enterprise-agreements) |
| QLD | [Queensland Health awards and agreements](https://www.careers.health.qld.gov.au/working-for-us/awards-agreements-and-orders) and [wage streams](https://www.health.qld.gov.au/hrpolicies/salary) |
| SA | [SA Employment Tribunal register](https://www.saet.sa.gov.au/awards-agreements-and-registers/enterprise-agreements/) |
| WA | [WA Health awards and agreements](https://www.healthywa.health.wa.gov.au/sitecore/content/Corporate/Articles/A_E/Awards-and-Agreements) |
| TAS | [Tasmanian Industrial Commission public sector agreements](https://www.tic.tas.gov.au/public_sector_agreements) |
| ACT | [ACTPS enterprise agreements](https://www.cmtedd.act.gov.au/employment-framework/for-employees/agreements) |
| NT | [NTPS current enterprise agreements](https://ocpe.nt.gov.au/employment-terms-and-conditions/current-enterprise-agreements/enterprise-agreements-current) |

The national award IDs are routes to particular coverage clauses.
For example, MA000027 dental assistant rates do not determine a dentist's
entitlement. The award's dental assistant and pathology collector
transition references retain their December 2026 source boundary.
Check employer agreements and appointment scope before selecting a price.
[Award coverage](https://www.fairwork.gov.au/employment-conditions/awards/about-awards)
· [MA000027](https://awards.fairwork.gov.au/MA000027.html)
· [National award list](https://www.fairwork.gov.au/employment-conditions/awards/list-of-awards)

An eligible labour-hire worker can have a protected rate by order. The
agency's own terms and the order matter even when the host's conditions
supply a comparator. Contracted-service rows require the applicable
employment-status test before excluding employee entitlements.
[Labour-hire protected pay](https://www.fairwork.gov.au/find-help-for/labour-hire-and-supply-chains/protected-pay-rates-for-labour-hire-employees)
· [Independent contractors](https://www.fairwork.gov.au/find-help-for/independent-contractors)

## Costing rule checks

The installed Python 3.15.2 provider reproduced the following exact results.
The published Queensland allowance example and Tasmania pay-date clause
were checked against the held instruments. The pay calendars, recall
events, hourly rate and contribution postings are illustrative.

| Rule | Reproduced result | Scope for use |
| --- | --- | --- |
| Queensland Health C42 professional development allowance | 30.4 of 76 ordinary hours against the 2023 category C annual amount gives AUD 790 per year and exactly AUD 395/13 per fortnight, displayed as AUD 30.38. Half-pay leave gives AUD 395/26 and unpaid leave gives zero payable. | HPDO4 cl. 6.2 and C42 §§1.1, 1.4. Check the HP or dental stream, facility, hours and service. Exclude the allowance from the agreement's leave-loading, overtime, penalty and super calculations for this case. [HPDO4](https://www.qirc.qld.gov.au/sites/default/files/2023-06/2023_cb43.pdf) · [C42](https://www.health.qld.gov.au/__data/assets/pdf_file/0037/395893/qh-pol-146.pdf) |
| Tasmanian allied health first full pay period | The 1 December 2026 trigger resolves to 14 December for a fortnight starting 30 November and 8 December for one starting 24 November. | Both calendars are illustrative. Use actual payroll boundaries for the appointment. Agreement operation, pay-effective periods and dates of cash payment remain separate. [T15332 decision](https://www.tic.tas.gov.au/__data/assets/pdf_file/0007/855043/2026-TASIC-18-T15332-of-2026-Filing-of-Allied-Health-Professionals-Agreement-2025.pdf) |
| Tasmanian S099 cl. 37 call-back | The three calls work 75 minutes in total. The case pays one three-hour minimum plus 30 minutes beyond it, exactly AUD 560 at an illustrative AUD 80 ordinary hourly rate and double time. | Use where this clause governs and the calls are outside rostered hours. The example uses continuous work within each call and zero travel. Separately check each journey's cap and the rounding rule when applicable. [S099 cl. 37](https://www.tic.tas.gov.au/__data/assets/pdf_file/0019/904402/T15353-No-2-of-2026-Consolidated-Medical-Practitioners-Public-Sector-S099.pdf#page=44) |
| Statutory Payday Super, 2026–27 | A covered employer with AUD 268,000 already paid in qualifying earnings and a new AUD 3,000 qualifying payment contributes 12% of the remaining AUD 2,830, exactly AUD 339.60. In the example an expense reimbursement is outside the base. | Use qualifying earnings by payment date and the AUD 270,830 financial-year base cap. Verify complete prior paid earnings and any separate employer obligation. [Payday Super](https://www.ato.gov.au/businesses-and-organisations/super-for-employers/about-payday-super) · [2026–27 base cap](https://www.ato.gov.au/businesses-and-organisations/super-for-employers/paying-super-on-payday/what-payments-are-qualifying-earnings/maximum-contributions-base) |

Queensland Health publishes a 14-day Monday-to-Sunday payroll period and
payment in arrears within ten calendar days of period end for employees on
its payroll. These rules qualify the period length and payment deadline.
Use an actual period anchor to apply the cycle and a posting record to
establish the payday. [Payment of salaries and wages](https://www.health.qld.gov.au/__data/assets/pdf_file/0040/395689/qh-pol-188.pdf)

For Queensland payroll tax, qualifying wages paid by a public hospital or
Queensland hospital and health service have a statutory exemption. Apply
the exemption to the covered wages of the identified entity. Agency-supplied
staff require the agency rules. Employer-specific WorkCover pricing needs
the premium or service-charge schedule and the applicable wage definition.
[QRO exempt wages](https://qro.qld.gov.au/payroll-tax/exemptions/wages/)
· [Government clients of employment agents](https://qro.qld.gov.au/payroll-tax/liability/employment-agents/government-clients/)
· [WorkCover wages definition](https://www.worksafe.qld.gov.au/__data/assets/pdf_file/0014/17240/wages-definition-manual.pdf)

## Remaining exclusions from automatic costing

- **Tasmanian rural medical repeat recalls.** Clause 11.2 measures the
  one-hour exclusion from recall commencement. It specifies time bands for
  pricing, a 15-minute travel cap each way, nearest-quarter-hour rounding
  and a two-hour minimum. Keep any separate reset tied to its own applicable
  authority. In one fictional chain at 10:00, 10:45 and 11:30, the second
  recall is wholly excluded. For the third recall, resetting from the second
  commencement retains 10 of 25 actual minutes. Retaining the first anchor
  keeps all 25. A dated interpretation or worked payroll example must resolve
  this difference and how the travel cap, exclusion, rounding and minimum
  apply together. Keep the S099 example as a separate rule.
  [Rural medical agreement, clause 11.2](https://www.tic.tas.gov.au/__data/assets/pdf_file/0006/855339/Rural-Medical-Practitioners-Tasmanian-State-Service-Agreement-2025.pdf#page=8)
  · [Source review](nt-tas-held-source-batch-20261107.md#repeat-recall-clause-and-further-conditions--7-november-2026)
- **Employer-specific allowances and on-costs.** Require the appointment
  and dated eligibility or approval, the location or scheme, pay codes,
  the applicable earnings base, caps and actual paid or earned quantity
  as specified by the rule. A service recharge, premium, exemption or
  greater-of contribution needs its own evidence.
- **Actual payroll periods and retrospective adjustments.** Require a dated
  employer calendar, the governing commencement or backdating authority, and
  earning and posting records before pricing affected worker payments.

The retained source hashes, exact calculations and decision-register
cross-check are available in the private evidence for this review.
Direct download of the S099 and rural medical PDFs returned HTTP 403.
The S099 example uses the Commission's indexed clause text. The rural
review uses the earlier retained page verification and leaves its
unresolved rule composition excluded.

### Award links and Victorian pay points

On 18 December 2026 the register named 361 award references across its
screening cells. Fifty references in 49 cells lacked a direct link to the
named award. The [national inventory](workforce-national-award-fine-scopes.json)
now reuses the technical role across research and technical work and keeps
the academic and health clerical alternatives separate.

| Award | Links added | Scope of the comparison |
| --- | ---: | --- |
| [MA000007](https://awards.fairwork.gov.au/MA000007.html) | 33 | Schedule A.2.5(g)(i) includes technical assistance on research programs. Reuse HEW 5.1 in 32 research cells and the Victorian research-sector technical cell. |
| [MA000006](https://awards.fairwork.gov.au/MA000006.html) | 1 | Schedule A.2.1 and clause 16.1 support a separate Level A step 6 comparison in the Victorian research cell. |
| [MA000027](https://awards.fairwork.gov.au/MA000027.html) | 16 | Schedule A.1.3(b)–(c) lists clerical duties and reception. Use the full-time Level 3 example under C.1.1 for the private and not-for-profit screens in each jurisdiction. |

Verify duties, industry, employment basis and the applicable instrument
before choosing a rate. The three award files matched their registered
hashes. Overall, 360 of 361 named references had matching bytes. The
remaining reference is MA000157 in Victorian public pharmacy. The
registered edition still needs its original file.

The [Victorian inventory](workforce-victorian-fine-scopes.json) now uses
the [historical wage candidate IDs](workforce-historical-wage-source-rates.json)
for eight agreement comparisons. Each points directly to its own edition.

- [Managers and administrative workers, Schedule 3B Part 1](https://westernhealth.org.au/sites/default/files/2025-08/Health%20Allied-%20Managers%20and%20Admin%20Enterprise%20Agreement%202021-2025.pdf#page=248)
  identifies HS5, HS7 and HS8.
- [Medical scientists, Schedule 2](https://moynehealth.vic.gov.au/wp-content/uploads/2023/07/2021-2025-Medical-Scientists-Pharmacists-and-Psychologists-Victorian-Public-Sector-Single-Interest-Employers-Enterprise-Agr.pdf#page=146)
  distinguishes RX1, RX4 and RZ7. The workbook's lower amount and its
  stated grade still point to different rows.
- [Medical specialists, Appendix 2 Table 1.1](https://amavic.com.au/media/rppjzdei/amavic_medical-specialists-enterprise-agreement-2022-2026.pdf#page=126)
  gives weekly HM33 and HM41 comparisons for full-time specialists
  without additional private practice income.

The dates in the wage identifiers refer to pay triggers. The new records
leave individual employers and effective intervals unset. All five study
roles retain their original evidence and unknown classification fields.
