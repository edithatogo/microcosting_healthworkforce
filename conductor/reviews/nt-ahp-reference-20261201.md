# NT Aboriginal health practitioner allowance reference

On 1 December 2026, a local copy of the [NTPS Aboriginal Health Practitioner
2025–2029 agreement and approval](https://ocpe.nt.gov.au/__data/assets/pdf_file/0008/1604663/northern-territory-public-sector-aboriginal-health-practitioner-2025-2029-enterprise-agreement.PDF)
was recovered and checked. It has 125 PDF pages and SHA-256
`17b61be4eb2ff28f6484c22a40fbbc74d843de9e817754fbf22da5faa3a726e3`.
The local download metadata names that official URL. Its decision identifies
agreement AE532390, matter AG2026/305 and [2026] FWCA 749, with operation
from 31 March 2026. The public indexed decision and schedules corroborate the
identity and selected values. A fresh CLI download returned HTTP 403, so this
is not a byte-for-byte comparison against a newly retrieved publisher copy.
The agreement and rendered page evidence remain outside this public repository.

## Undertaking and scope

PDF page 3 reproduces Annexure A as an image; the same undertaking appears
again on page 125. Visual review shows that it concerns agreement clause 11
and the workplace-delegate rights in award clause 24A. It does not modify
the exemplary-practice allowance in clause 46 or the leave provisions in
clause 80.19. The approval makes the undertaking a term of the agreement.
This reading does not rule out other variations, appointment-specific terms
or interactions outside the reviewed clauses.

The agreement identifies the Commissioner for Public Employment as employer,
the Department of Health as the agency and Schedule B practitioner
classifications as its employee scope. Clause 46 restricts the allowance to
approved, non-casual AHP2/AHP3 practitioners and defines separate AHP3
alternatives. It sets further eligibility, reassessment, leave, higher-duties,
superannuation and overtime conditions. Those conditions are not inferred by
the direct-quote calculator.

## Dated source reference and replay

Schedule C on PDF page 122 gives the fourth-point AHP2 and AHP3 annual salaries
for the 13 August 2026 column as AUD 79,082 and 96,692. The official
[NTPS pay table](https://ocpe.nt.gov.au/employment-terms-and-conditions/rates-of-pay/aboriginal-health-practitioner)
corroborates those figures. Schedule D on PDF page 123 gives these annual
exemplary-practice amounts:

| Classification and alternative | Annual reference |
| --- | ---: |
| AHP2 EP1 | AUD 4,745 |
| AHP3 EP1 | AUD 5,802 |
| AHP3 EP2 | AUD 12,570 |

The source specifies 6%, 6% and 13% of the relevant fourth salary point.
Those products are AUD 4,744.92, 5,801.52 and 12,569.96; each rounds to
the printed whole-dollar annual amount. This comparison does not establish
the employer's payroll rounding stage. Clause 37 uses first-full-pay-period
triggers, while the cited tables print the 13 August 2026 column. The replay
is deliberately bounded to that single reference day; it does not establish
later source coverage or a particular worker's pay calendar.

With the matching private PDF and an installed Workforce package, run:

```sh
.venv/bin/python scripts/replay_nt_ahp_reference.py \
  --agreement /private/path/to/nt-ahp-agreement.pdf \
  --output /private/path/to/new-nt-ahp-replay.json
```

The script checks the exact source hash and constructs annual unit quotes.
For hypothetical quantities it returns 4,745 for one AHP2 EP1 annual
equivalent, 2,901 for half an AHP3 EP1 annual equivalent and 6,285 for half
an AHP3 EP2 annual equivalent. It rejects overlapping EP1/EP2 allocations
for the same synthetic resource. The quantities and eligibility assertions
are supplied scenarios, not observed employment, accrued leave or payments.
The eight-hour windows demonstrate overlap only; they do not determine the
selected annual-equivalent quantities.
The script refuses an existing output path and does not copy the PDF.

A real case still needs an actual appointment, verified eligibility and
complete exposure history before a case can use these prices. Fortnightly
conversion, higher-duties interactions, later amendments and other sources
remain separate evidence requirements. The annual examples do not imply 26
fortnights per year or establish cash savings.
