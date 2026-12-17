# Dapane quotation consumer and namespace migration

The canonical import is now microcosting_healthworkforce. Existing console
command names are retained. The former src imports are explicit compatibility
aliases of canonical modules, preserving class identity and old pickle names.
New callers should use the canonical package, especially when another project
also has a package named src. No employment calculation is changed by the rename.

This provider owns source admission and quotations. Dapane owns valuation and
allocation arithmetic. The adapter exports a bounded, source-selected public
quote and invokes the independently installed native Dapane package. Dapane is
optional; the provider's existing pinned dependencies and Python 3.15.2 requirement
remain unchanged. Genomics consumes the exported JSON in its separately pinned
environment, without importing this provider or relaxing either Python pin.

## Bounded source release

The example in ../examples/dapane/qld-hp3p1-release.json selects the Queensland
Health HP3 pay point 1 published hourly reference of AUD 46.0658, in the table
effective 1 September 2026. The page identifies the hourly column as a reference
value. It is copied directly, without deriving an hourly amount from the
fortnightly or annual columns.

Source: [Queensland Health wage table](https://www.health.qld.gov.au/hrpolicies/wage-rates/health-practitioners#table36083),
last updated 9 October 2026. The complete HTML was obtained and the classification,
pay point, hourly column, effective-date heading and reference-purpose note were
checked. Its SHA-256 is
6948663378e34af05b8dbf91d8799ad1dc14ee831136dc57165d3241d1af17ff.
The full HTML is not redistributed. The release records the public source,
its digest, selected cell, observation and knowledge dates, and interpretation.

Only base_salary is included. Employer superannuation, allowances, casual and
leave loadings, overtime, productive-time conversion and worker classification
decisions are excluded. This is a source-selected reference quote for an explicit
research scenario, not a fully loaded labour rate or payroll eligibility decision.
The example's target laboratory-scientist is an explicit analytic role mapping;
the wage table does not establish the classification of a particular employee.

The quote's exclusive end and source verification horizon are 16 November 2026,
limiting this snapshot to the observation period. This date is not an asserted
legal expiry. Knowledge begins on 15 November 2026. A later observation requires
a new release, source identity check and independent artifact pin.

[The HP3 pay point 2 example](../examples/dapane/qld-hp3p2-release.json) adds
AUD 48.6842 per hour from the same table, observed on 29 November 2026. Its
source digest identifies a retained extract of the rendered table. Both pay
points use the existing static quote export and dated activity ledger. The
[source-coverage checkpoint](../conductor/tracks/workforce-source-coverage_20261106/plan.md#queensland-health-hp3-pay-point-2--29-november-2026)
records the award clauses, dates and exact replay totals.

The [national nursing reference](../examples/dapane/ma000034-rn1p1-reference.json)
uses the published MA000034 non-aged-care registered nurse Level 1 pay point 1
minimums: AUD 1,219.50 per week and AUD 32.09 per hour. It assumes an NSW
employer covered by the award and a pay period beginning on 30 November 2026.
The single-day quote window selects that assumed period start; it does not
establish a real employer's calendar, coverage or rate. The independently
published weekly and hourly columns are retained without conversion: 38 times
the displayed hourly value is AUD 1,219.42, not the displayed weekly minimum.
Do not add both prices for the same work. Superannuation, allowances, penalties,
leave and other costs are outside the example.

The source is the [Nurses Award](https://awards.fairwork.gov.au/MA000034.html),
consolidated through 1 August 2026 and captured on 1 December. Its retained HTML
has SHA-256 `7f8a0c3732106698bdb60d7f0586c71396d135c8ffc90a00c3f487f6100cc18f`;
the HTML is not redistributed. Clause 15.1(c)(i) cites the variation effective
from the first full pay period on or after 1 July 2026. Coverage, actual
classification, period and any applicable agreement require separate review.

Three further source-backed examples use the same bounded approach for a
hypothetical NSW employer and a pay period assumed to start on 30 November
2026. Their knowledge date is 1 December 2026. The one-day quote interval is
an example boundary, not an award expiry or a real employer's pay calendar.

| Example | Published weekly minimum | Published hourly minimum |
| --- | ---: | ---: |
| [MA000012 community pharmacist](../examples/dapane/ma000012-pharmacist-reference.json) | AUD 1,586.30 | AUD 41.74 |
| [MA000098 Ambulance Officer Year 1](../examples/dapane/ma000098-ambulance-reference.json) | AUD 1,309.50 | AUD 34.46 |
| [MA000115 Generalist Health Worker Grade 3 Level 1](../examples/dapane/ma000115-health-worker-reference.json) | AUD 1,244.80 | AUD 32.76 |

The amounts come from the [Pharmacy Industry Award](https://awards.fairwork.gov.au/MA000012.html),
[Ambulance and Patient Transport Industry Award](https://awards.fairwork.gov.au/MA000098.html)
and [Aboriginal and Torres Strait Islander Health Workers and Practitioners
and Aboriginal Community Controlled Health Services Award](https://awards.fairwork.gov.au/MA000115.html).
Their source fingerprints and clause references are in the releases; the held
HTML is not redistributed. The selected variations apply from the first full
pay period starting on or after 1 July 2026. Weekly and hourly prices are
alternatives for the same work, not amounts to add together. The examples
cover ordinary minimums only, without superannuation, allowances, penalties or
other employment costs. Their `verified` and `accepted` fields apply only to
the fictional scope. Actual employer coverage, classification, pay period and
any overriding instrument require separate review.

The hypothetical award releases retain the actual published source URLs and
fingerprints, but mark the selected scenario as `synthetic`. Dapane exports
therefore report synthetic evidence and unvalidated status for the scenario.
The quote model's required `verified` field applies only to that constructed
scope; it does not verify a real appointment. This change alters release and
artifact hashes. Preserve earlier outputs for historical replay and re-export
with a new pin when using the revised examples.

The [South Australian historical nursing example](../examples/dapane/sa-nursing-2025-reference.json)
uses the 2025 annual salary of AUD 74,831 for a hypothetical Registered
Nurse/Midwife Level 1 first-increment appointment. The one-day quote horizon
and the employer, classification and pay-period assumptions are fictional.
The selected 2022 agreement's Appendix 6 states the 2025 annual amount; its
nominal expiry and the unresolved later interim-pay authority are separate.
A fractional annual unit is a valuation quantity, not evidence of service
throughout an employment period. The example includes no hourly conversion,
allowances, superannuation or other employment costs.
[Agreement](https://www.agd.sa.gov.au/industrial-relations/current-agreements/Nursing-midwifery-EA-2022.pdf#page=52)

Two hypothetical WA Resident Medical Officer Year 1 releases keep distinct
2026 annual salary schedules separate: the [general example](../examples/dapane/wa-medical-general-2026-reference.json)
uses AUD 102,377 and the [northern WA Country Health Service example](../examples/dapane/wa-medical-north-2026-reference.json)
uses AUD 128,760. The northern schedule applies to specified appointments north
of 26 degrees south and replaces inconsistent provisions. These are alternatives,
not additive amounts. Each uses a fictional appointment and a one-day valuation
window; Dapane marks the example synthetic and unvalidated. A fractional annual
unit is a valuation quantity, not a payroll period or service duration. Neither
example proves actual coverage, location, classification or payroll timing, and
neither includes allowances, superannuation or other employment costs.
[Agreement](https://pch.health.wa.gov.au/~/media/Corp/Documents/Health-for/Industrial-relations/Awards-and-agreements/Doctors/Medical-practitioners-AMA-industrial-agreement-2024.pdf)

The [NSW public pharmacist example](../examples/dapane/nsw-pharmacist-grade1-2026-reference.json)
selects the award's Grade 1 Year 1 weekly amount of AUD 1,668.95 for a
fictional NSW Health Service appointment outside the County of Yancowinna.
Its one-day valuation window assumes the 2026 first-full-pay-period condition
has been met. Three-quarters of a weekly valuation unit gives exactly AUD
100137/80; it is not an assertion about a real payroll period or service. The
quote excludes other costs. Confirm the actual employer, registration, grade,
applicable instrument and payroll calendar before costing.
[Award, clause 8 and Table 1](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-he-pharmacists.pdf#page=5)

Two further NSW examples use published annual base salaries for fictional
Health Service appointments outside the County of Yancowinna: an
[occupational therapist Level 1 Year 1](../examples/dapane/nsw-health-professional-2026-reference.json)
at AUD 79,419 and an [Aboriginal Health Worker Year 1](../examples/dapane/nsw-aboriginal-health-worker-2026-reference.json)
at AUD 67,612. Each assumes the relevant 2026 first-full-pay-period condition
and uses a one-day valuation window. Three-quarters of an annual unit yields
AUD 238257/4 and AUD 50,709 respectively; it does not establish a period of
service or payroll proration. The health-professional award excludes the
County of Yancowinna. The health-worker example's separate scope award and
salary award are both recorded; its qualification and prior-service rules
can affect entry and progression. The Dapane quote binds the salary source;
retain the Workforce release for the separate scope-award citation. Neither
example includes other employment costs or establishes a real appointment.
[Health professionals award](https://www.health.nsw.gov.au/careers/conditions/Awards/health-professional.pdf#page=15)
· [Aboriginal health workers award](https://www.health.nsw.gov.au/careers/conditions/Awards/hsu-nsw-health-ahw.pdf)
· [Salary award](https://www.health.nsw.gov.au/careers/conditions/Awards/health-professionals-salaries.pdf#page=5)

Two additional hypothetical NSW releases use the same assumed 30 November
pay-period start and 1 December knowledge date:

| Example | Published alternative | Published hourly minimum |
| --- | ---: | ---: |
| [MA000031 resident medical practitioner, pay point 1](../examples/dapane/ma000031-resident-reference.json) | AUD 1,356.33/week | AUD 35.69 |
| [MA000006 academic Level A, step 6](../examples/dapane/ma000006-academic-reference.json) | AUD 81,432/year | AUD 41.08 |

The medical award covers specified settings and has conditional on-hire
coverage. The academic award applies to its defined higher-education industry
and covered classifications; it does not automatically cover an independent
research institute. A relevant doctoral qualification or specified coordination
duties also trigger the step-6 floor. Use the independently published unit
prices as alternatives. A fractional annual unit is a valuation quantity, not
proof of coverage throughout a real employment period. Employer, award,
classification, pay period, agency order and additional costs remain
case-specific.

Two more hypothetical releases use the [Higher Education General Staff
Award](https://awards.fairwork.gov.au/MA000007.html) HEW 5.1 annual minimum of
AUD 66,928.49, with the published hourly price selected by staff category:
[PACCT staff](../examples/dapane/ma000007-pacct-reference.json) use AUD 35.02
and [other staff](../examples/dapane/ma000007-other-reference.json) use
AUD 33.87. The award's hourly columns use 36.75 and 38 weekly hours
respectively. These are alternatives for a reviewed classification, not
amounts to combine. The employer is hypothetical, and the same date, source,
eligibility and additional-cost limitations apply.

## Historical salary references

The installed exporter reads the frozen GHA salary snapshot, checks its
manifest and source document digests, and emits the existing unit-quote
release format. Use the reviewed snapshot dated 6 November 2026. Run the
export with the selected Workforce environment.

```sh
python -m microcosting_healthworkforce.gha_salary_references \
  "$GHA_SNAPSHOT" --rate-id VICSCI2021EMPLOYER-RX1-2023-12-01 > "$PRIVATE_RELEASE"
microcosting-healthworkforce-units \
  --release "$PRIVATE_RELEASE" --request "$REQUEST" --output "$RESULT"
```

Omit `--rate-id` to list the 608 releases with their date basis, conditions
and candidate workbook rows. Quote selection requires the exact instrument,
classification and unit for the declared case. For a pay-period-based
quote, supply the applicable pay-period start as the valuation date. Supply
partial weeks or years explicitly. The archived source documents and the
original exact decimal inputs remain in the held snapshot.

The exporter uses the exact input amounts. The derived GHA CSV rounded 189
NSW and Victorian weekly prices to whole dollars. The cited pages of the
held schedules corroborate the cents retained in the export.
[Coverage and qualification](../conductor/tracks/workforce-source-coverage_20261106/plan.md#source-backed-quote-coverage--30-november-2026)

## Export and consumer API

DapaneQuoteBinding connects one admitted UnitQuote to an explicit target.
Identity-unit bindings use per_quantity 1. The only nonidentity conversion is
source hour to output minute with per_quantity 60. In both cases amount remains
46.0658: no Python division or rounding occurs. Components must exactly retain
the source quote's one component; the adapter rejects inferred loaded components
and renamed synonyms.

The adapter supports source kind published_wage_reference or synthetic only.
The former preserves the provider's held-primary/scoped admission as an observed,
public, source_verified declaration. Synthetic fixtures stay unvalidated.
Neither declaration is empirical validation; Dapane itself does not fetch source
bytes or decide whether a worker is eligible.

Public functions in microcosting_healthworkforce.dapane_adapter:

- export_dapane_quotes(release, bindings) revalidates provider models and returns
  an independent JSON-compatible dictionary.
- load_dapane_quotes_json(text, expected_sha256=pin) verifies an externally selected
  pin and regenerates every quote from the complete source snapshot and bindings.
- build_dapane_request(text, quantities, expected_sha256=pin, run_id=...,
  knowledge_cutoff=date(...)) constructs a core 0.1 request. Quantities are existing
  QuoteQuantity models whose quote_id identifies an exported quote.
- evaluate_dapane(...) has the same arguments and delegates the request to
  installed dapane.evaluate. There is no fallback Python valuation formula.

For long identifiers, keep the complete source key in `provider_quote_id`.
Use `dapane_identifier(quote.quote_id)` as the exported `quote_id` and copy
that ID to the corresponding quantities. For multiple bindings to one price,
give each binding a distinct key before calling the helper. Use
`dapane_identifier(item.quantity_id)` for each exposure and retain the
originals alongside the request to match results back to the input.

The helper preserves valid IDs up to 128 UTF-8 bytes. Longer IDs become
`sha256:` plus the lowercase digest of the complete UTF-8 bytes. Blank,
untrimmed and control-bearing IDs fail before hashing. Exported quote IDs
and quantity IDs must each be unique. The adapter never shortens fields
implicitly. Choose a concise component when constructing a new quote.
An oversized component on an existing quote requires a new reviewed
release, since the binding must retain the exact component.

For the example, output IDs are qld-hp3p1-hour-20260901 and
qld-hp3p1-minute-20260901. The complete release, bindings, resulting artifact and
independent pin are adjacent JSON/text files under examples/dapane.

## Artifact contract: workforce-dapane-quotes/1

The envelope contains schema_version, provider, release_id, as_known_on,
release_snapshot, release_sha256, bindings, quotes and artifact_sha256.
The complete provider release snapshot includes each source record and original
quote. The bindings retain explicit unit/component interpretation and price year.

Canonical serialization is UTF-8 JSON with sort_keys=True, ensure_ascii=False,
separators=(",", ":"), and allow_nan=False. release_sha256 hashes the complete
release_snapshot. artifact_sha256 hashes the entire envelope except its own field.
These are lowercase hexadecimal SHA-256 values without a prefix. Dapane source
content_digest retains the separate original source byte digest with sha256: prefix.

The parser rejects duplicate object keys at every level, floating and nonfinite
numeric tokens, unknown or substituted envelope fields, missing pins, inconsistent
source/quote projections, excessive nesting and payloads above 2 MB. Price year is
a strict integer. Amounts and quantities never traverse binary floating point.
Before fixed-point or rational string conversion, transport enforces Dapane's
96-digit numeric and 36-place decimal-scale limits. Compact huge exponents cannot
expand into unbounded strings.
A new internally consistent hash alone does not authorize a source: callers pin
the chosen release independently.

The new canonical release hash is deliberately distinct from legacy price_units'
unchanged hash of release.model_dump_json(). Do not compare these hash schemes
as if they were the same identity contract. Preserve the method and algorithm
beside each pin.

## Compatibility, comparison and rollback

Existing price_units, condition costing, workbook compatibility and console
commands remain explicit alternatives. Select the old engine by calling it
directly, or reinstall the previous qualified provider revision. The Dapane path
never silently replaces a historical engine or changes a stored result.

A one-hour public reference exposure is exactly 230329/5000 AUD. A one-third
minute exposure is exactly 230329/900000 AUD; half-even line rounding at two
decimal places yields 0.26. The dated workforce and genomic examples use the
same Rust implementation. These resource quantities are synthetic acceptance
inputs, not measured laboratory staffing.

Historical workbook comparisons keep mechanical extraction, expected method
differences and source-specific repairs separate. Legacy rate denominators,
missing-column behavior, workbook source assertions and original output artifacts
remain under their existing contracts. Namespace-induced engine-file fingerprints
change; numerical history must not be relabelled as a new source edition.

## Verification

The provider CI runs the full suite with LibreOffice Calc, locked dependencies and
exact Python 3.15.2. It also checks formatting, lint, strict types and Bandit before
building and exercising the wheel outside the checkout. The installed check
includes historical console names, shared legacy/canonical model identity and
the bundled workbook profile. Source-only adapter and namespace checks can be
run with:

```sh
uv run --no-sync pytest tests/test_dapane_adapter.py tests/test_namespace_compatibility.py --disable-socket --allow-unix-socket --timeout=120
```

The coordinating Dapane track records exact provider commits and installed-wheel
evidence for the separate Python 3.15.2 and 3.15.1 environments. Its checks compare
the provider artifact with the independent genomic consumer and native Rust
valuation. These bounded checks do not complete the broader workforce research
tracks.

## Dated quantity ledger

`evaluate_dated_dapane(release, quantities, DapaneDatedPolicy(run_id, cutoff, price_year))`
returns the workforce dated ledger and the native report. It reuses the
provider's rate and source selection, elapsed-time segmentation and optional
absence-hour limits. The request carries exact hours and reviewed component
rates. Native valuation prices each component once per segment, then the
provider builds its rows and totals from those exact amounts. The native
report separately shows half-even line rounding.

The existing `cost_dated_quantities` entry point is available for comparison.
An installed native replay of the synthetic intraday rate change is available
with `python -m pytest tests/test_dapane_dated.py -q` in the provider's
qualified environment with Dapane installed. The exact total is `190/3` AUD,
with native line-rounded total `63.33` AUD.

## ANU salary-only example

The [fictional ANU psychology release](../examples/dapane/anu-psychology-synthetic-reference.json)
uses the published ANUO8 step-one annual amount with an explicitly hypothetical
appointment and a two-day fixture horizon. The employment, payroll date and
superannuation are not qualified for any individual. From a repository checkout,
run either example to write a new result file:

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/anu-psychology-synthetic-reference.json \
  --request examples/dapane/anu-psychology-synthetic-request.json \
  --output anu-snapshot.json
microcosting-healthworkforce-units \
  --release examples/dapane/anu-psychology-synthetic-reference.json \
  --request examples/dapane/anu-psychology-synthetic-events.json \
  --output anu-events.json
```

Each request explicitly supplies an annual-equivalent quantity of 0.2 and
produces AUD 24,878.40 of base salary. The dated request allocates that quantity
across two dates; neither command derives a roster, employment duration, actual
pay, superannuation or savings. Confirm the employer, classification, pay point,
operative instrument and pay-period boundary before valuing a real appointment.


## SA salary-floor example

The [fictional assistant release](../examples/dapane/sa-aha-floor-synthetic-reference.json)
and [request](../examples/dapane/sa-aha-floor-synthetic-request.json) use the
published AHA1.1 and AHA2.3 annual salary amounts and an explicit assumed
award-equivalent classification. From a checkout, run:

```sh
microcosting-healthworkforce-units \
  --release examples/dapane/sa-aha-floor-synthetic-reference.json \
  --request examples/dapane/sa-aha-floor-synthetic-request.json \
  --output sa-aha-highest.json
```

The `highest` result selects the floor once and values an assumed 0.2 annual
unit at AUD 13,595.80. The dates limit the example fixture, not the agreement's
legal duration. No actual appointment, entitlement, pay period or on-cost is
established; the supplied annual quantity is not derived from the exposure window.
