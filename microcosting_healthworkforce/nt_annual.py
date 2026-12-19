# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""NTPS annual references, expenses and recreation leave loading."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from fractions import Fraction
from hashlib import sha256
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import BeforeValidator, Field, StrictBool, TypeAdapter, model_validator

from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    first_full_period,
)
from microcosting_healthworkforce.reimbursement import (
    ReimbursementClaim,
    ReimbursementLedger,
    ReimbursementPeriod,
    ReimbursementSubcap,
    build_reimbursement_ledger,
)
from microcosting_healthworkforce.unit_quotes import (
    NonnegativeQuantity,
    QuoteModel,
    UnitQuote,
    UnitQuoteRelease,
)
lazy from microcosting_healthworkforce.source_registry import SourceRecord

_AGREEMENT = "nt-general-2025-2029-schedule-11"
_PRACTITIONER = "nt-ahp-2025-2029-approved-agreement"
_LANGUAGE_CHANGE = date(2026, 8, 13)
_RATES = "nt-allowances-determination-reissued-held"
_PRIOR = "nt-general-ae515498-loading"
_BENCHMARK = "abs-nt-a85005414w-may-2025"
_JANUARY = date(2026, 1, 1)
_EDITIONS = {
    _PRACTITIONER: "17b61be4eb2ff28f6484c22a40fbbc74d843de9e817754fbf22da5faa3a726e3",
    _PRIOR: "8be8063622f008de821b2bfdf81f425815a85f67563a6d38e86c3eb0a701a33e",
    _BENCHMARK: "f8b66678dcb48a9ace5d64f223f4f84c84bbcdc9fd18555964021c47326d5ffe",
    _AGREEMENT: "893ac4e32e5078581d40dca32bfa438efcedf2ebfb943c3e9f4fa24ec55616ec",
    _RATES: "7a57e3845c210e1977c2c4d3b25c6f2504d1206569bff4eb0ccc2b701d9ced08",
}
# Determination 1 (reissued), pp. 3-4. No default or substitute band.
_ANNUAL_AUD = {
    "nt-2026-electricity-basic-special": 863,
    "nt-2026-electricity-basic-1": 1724,
    "nt-2026-electricity-basic-2": 2589,
    "nt-2026-electricity-basic-3": 3455,
    "nt-2026-electricity-dependant-after-hours-special": 1079,
    "nt-2026-electricity-dependant-after-hours-1": 2159,
    "nt-2026-electricity-dependant-after-hours-2": 3237,
    "nt-2026-electricity-dependant-after-hours-3": 4319,
    "nt-2026-development-lower": 1000,
    "nt-2026-development-upper": 2000,
    "nt-2026-preserved-nta": 960,
    # AE515498 cl 88.1 and ABS Table 13G, May 2025, Data1!D72.
    "nt-2026-recreation-loading": 1811,
}
type _Verified = Annotated[
    Literal[True],
    BeforeValidator(TypeAdapter(StrictBool).validate_python),
]
_SIGNED = date(2026, 4, 9)
_NEXT_YEAR = date(2027, 1, 1)
_ONE_YEAR = 12
_THREE_YEARS = 36


class NTElectricity(QuoteModel):
    """A reviewed remote dwelling and one qualifying band for a full fortnight."""

    kind: Literal["electricity"]
    category: Literal["special", "1", "2", "3"]
    basis: Literal["basic", "dependant", "shiftworker", "after_hours"]
    meter_and_charges_verified: _Verified
    contracted_hours: Annotated[Fraction, Field(gt=0)]
    full_time_hours: Annotated[Fraction, Field(gt=0)]
    nonservice_unpaid_hours: NonnegativeQuantity
    periods_per_year: Annotated[Fraction, Field(gt=0)]
    divisor_evidence: str

    @model_validator(mode="after")
    def allocation(self) -> Self:
        """Keep service and absence within contracted hours."""
        if (
            not self.nonservice_unpaid_hours
            <= self.contracted_hours
            <= self.full_time_hours
        ):
            msg = "Invalid electricity subsidy hours"
            raise ValueError(msg)
        return self

    @property
    def component(self) -> str:
        """Select the higher alternative once, never as a supplement."""
        band = "basic" if self.basis == "basic" else "dependant-after-hours"
        return f"nt-2026-electricity-{band}-{self.category}"


class NTDevelopment(QuoteModel):
    """One substantiated claim for an approved professional stream appointment."""

    kind: Literal["development"]
    service_months_at_january_1: int = Field(ge=6)
    contracted_share: Annotated[Fraction, Field(gt=0, le=1)]
    other_approved: NonnegativeQuantity
    conference_airfare: NonnegativeQuantity
    sole_claim: _Verified
    approval_evidence: str

    @property
    def component(self) -> str:
        """Apply the two service bands for 2026."""
        band = "lower" if self.service_months_at_january_1 < _THREE_YEARS else "upper"
        return f"nt-2026-development-{band}"


class NTPreserved(QuoteModel):
    """Only the later commencement cohort with uninterrupted eligibility."""

    kind: Literal["preserved"]
    commenced_on: date = Field(ge=date(1987, 8, 1), le=date(2018, 5, 29))
    continuous_receipt_since_2018_05_29: _Verified
    recognised_dependant: _Verified
    annual_review_evidence: str

    @property
    def component(self) -> str:
        """Do not substitute the earlier classification-dependent tables."""
        return "nt-2026-preserved-nta"


class NTRecreation(QuoteModel):
    """Gross January entitlement from a reviewed prior-year value in AUD."""

    kind: Literal["recreation"]
    prior_leave_value: NonnegativeQuantity
    accrual_evidence: str
    shiftworker: StrictBool
    shift_penalties: NonnegativeQuantity | None

    @model_validator(mode="after")
    def shift_record(self) -> Self:
        """Require a penalty value for shiftworkers, even if zero."""
        if self.shiftworker != (self.shift_penalties is not None):
            msg = "Supply reviewed shift penalties for shiftworkers only"
            raise ValueError(msg)
        return self

    @property
    def component(self) -> str:
        """The benchmark limits one entitlement, independently of cash-out."""
        return "nt-2026-recreation-loading"

    def entitlement(self, ceiling: Fraction) -> Fraction:
        """Compare penalties with the clause 88.1 ceiling."""
        if self.shift_penalties is not None and self.shift_penalties > ceiling:
            return Fraction(self.shift_penalties)
        return min(Fraction(self.prior_leave_value) * Fraction(7, 40), ceiling)


class NTLanguage(QuoteModel):
    """One reviewed community language tier under NTPS 47 or practitioner 53."""

    kind: Literal["community_language"]
    authority: Literal["general_direction", "practitioner_approval"]
    tier: Literal["base", "high"]
    service: Literal["additional_communication", "paid_leave_would_receive"]
    eligible_from: date
    review_before: date
    competence_expires_before: date
    language_and_duties_verified: _Verified
    commencement_eligibility_verified: _Verified
    decision_evidence: str
    calendar: PeriodCalendar | None

    @model_validator(mode="after")
    def correct_calendar(self) -> Self:
        """Only the general direction uses the clause 35.3(b) period rule."""
        if (self.authority == "general_direction") != (self.calendar is not None):
            msg = "Require a payroll calendar only for the NTPS general direction"
            raise ValueError(msg)
        return self

    @property
    def component(self) -> str:
        """Both schedules print the same two tiers."""
        return f"nt-2026-language-{self.tier}"


def _language_reference(
    case: NTLanguage,
    release: UnitQuoteRelease,
    day: date,
) -> tuple[str, int]:
    """Require agreement-specific commencement and a live tier decision."""
    general = case.authority == "general_direction"
    identity = _AGREEMENT if general else _PRACTITIONER
    commencement = date(2026, 2, 6) if general else date(2026, 3, 31)
    stop = min(case.review_before, case.competence_expires_before, _NEXT_YEAR)
    if not max(commencement, case.eligible_from) <= day < stop:
        msg = "Require current language authority, competence and tier review"
        raise ValueError(msg)
    if case.calendar is not None:
        zone = ZoneInfo("Australia/Darwin")
        rule = FirstFullPeriodRule(
            rule_id="ntps-language-2026",
            jurisdiction=release.jurisdiction,
            employer=release.employer,
            classification=release.classification,
            timezone=zone.key,
            trigger_at=datetime(2026, 8, 10, tzinfo=zone),
            source_id=identity,
            source_sha256=_EDITIONS[identity],
            citation="NTPS 35.3(b), Schedule 11 Part B",
            reviewed=True,
        )
        period = first_full_period(rule, case.calendar, release.sources)
        start = datetime.combine(_LANGUAGE_CHANGE, time.min, tzinfo=zone)
        if period.starts_at != start or period.ends_at != start + timedelta(
            days=14,
        ):
            msg = "Reconcile the printed language date with the first full fortnight"
            raise ValueError(msg)
    # Schedule 11 Part B and Schedule D. Use the printed amounts without indexation.
    old, new = (1545, 1591) if case.tier == "base" else (2472, 2546)
    return identity, new if day >= _LANGUAGE_CHANGE else old


class NTAnnualRequest(QuoteModel):
    """Use reviewed facts for one dated case in 2026."""

    mode: Literal["nt_annual"]
    as_of: date
    eligibility_evidence: str
    no_agency_override: _Verified
    case: NTElectricity | NTDevelopment | NTPreserved | NTRecreation | NTLanguage = (
        Field(
            discriminator="kind",
        )
    )

    @property
    def last_day(self) -> date:
        """A power subsidy spans fourteen local dates, other reviews one."""
        if isinstance(self.case, NTElectricity):
            return self.as_of + timedelta(days=13)
        return self.as_of


@dataclass(frozen=True)
class NTAnnualResult:
    """Keep a reviewed annual price distinct from a payment and a claim limit."""

    request: NTAnnualRequest
    release_id: str
    release_sha256: str
    agreement: SourceRecord
    quote: UnitQuote
    payment: Fraction | None
    claim: ReimbursementLedger | None
    loading_entitlement: Annotated[
        Fraction | None,
        Field(exclude_if=lambda v: v is None),
    ] = None


def _annual_terms(
    release: UnitQuoteRelease,
    request: NTAnnualRequest,
) -> tuple[str, str, int]:
    """Resolve rule and price editions together with the expected annual value."""
    case = request.case
    if isinstance(case, NTLanguage):
        identity, amount = _language_reference(case, release, request.as_of)
        return identity, identity, amount
    if isinstance(case, NTRecreation):
        if request.as_of != _JANUARY:
            msg = "This loading requires 1 January 2026"
            raise ValueError(msg)
        return _PRIOR, _BENCHMARK, _ANNUAL_AUD[case.component]
    if not _SIGNED <= request.as_of <= request.last_day < _NEXT_YEAR:
        msg = "Expected an NT annual review within the 2026 reissue window"
        raise ValueError(msg)
    return _AGREEMENT, _RATES, _ANNUAL_AUD[case.component]


def _annual_quote(
    release: UnitQuoteRelease,
    request: NTAnnualRequest,
) -> tuple[SourceRecord, UnitQuote]:
    if release.jurisdiction != "NT" or release.currency != "AUD":
        msg = "Expected an NT annual review in AUD"
        raise ValueError(msg)
    rule, prices, expected = _annual_terms(release, request)
    editions: dict[str, SourceRecord] = {}
    for key in dict.fromkeys((rule, prices)):
        for day in dict.fromkeys((request.as_of, request.last_day)):
            record = release.sources.require_applicable(
                key,
                day,
                release.jurisdiction,
                release.employer,
                release.classification,
            )
            record.require_published_by(release.as_known_on)
            record.require_retrieved_by(release.as_known_on)
            if record.authority != "primary" or record.sha256 != _EDITIONS[key]:
                msg = "NT annual review requires the selected primary editions"
                raise ValueError(msg)
            editions[key] = record
    for q in release.quotes:
        if (
            q.component == request.case.component
            and q.amount == expected
            and q.source_id == prices
            and q.unit == "year"
            and q.starts_on <= request.as_of
            and request.last_day < q.ends_on
        ):
            if (
                isinstance(request.case, NTLanguage)
                and q.starts_on < _LANGUAGE_CHANGE < q.ends_on
            ):
                msg = "Split the annual language quote at the printed change"
                raise ValueError(msg)
            return editions[rule], q
    msg = "No reviewed annual quote covers the selected case and dates"
    raise ValueError(msg)


def _claim(case: NTDevelopment, amount: Fraction, when: date) -> ReimbursementLedger:
    ceiling = amount * case.contracted_share
    if case.service_months_at_january_1 < _ONE_YEAR:
        ceiling /= 2
    airfare = ReimbursementSubcap(
        subcap_id="ntps-conference-airfare",
        cap=ceiling / 2,
        prior_use=Fraction(0),
        claim_ids=("airfare",),
        applicability_evidence="NTPS 38.3(c)(v)",
    )
    items = (("other", case.other_approved), ("airfare", case.conference_airfare))
    return build_reimbursement_ledger(
        ReimbursementPeriod(
            currency="AUD",
            starts_on=date(when.year, 1, 1),
            ends_on=_NEXT_YEAR,
            cap=ceiling,
            prior_use=Fraction(0),
            applicability_evidence=case.approval_evidence,
            claims=tuple(
                ReimbursementClaim(
                    claim_id=name,
                    charged_on=when,
                    eligible_amount=value,
                    approval_evidence=case.approval_evidence,
                )
                for name, value in items
            ),
            subcaps=(airfare,),
        ),
    )


def price_nt_annual(
    release: UnitQuoteRelease,
    request: NTAnnualRequest,
) -> NTAnnualResult:
    """Require accepted rates and independently reviewed eligibility."""
    request = NTAnnualRequest.model_validate(
        {**dict(request), "case": dict(request.case)},
    )
    release = UnitQuoteRelease.model_validate(release.model_dump())
    agreement, quote = _annual_quote(release, request)
    case = request.case
    amount = Fraction(quote.amount)
    payment = None
    claim = None
    if isinstance(case, NTElectricity):
        paid = case.contracted_hours - Fraction(case.nonservice_unpaid_hours)
        payment = amount * paid / case.full_time_hours / case.periods_per_year
    elif isinstance(case, NTDevelopment):
        claim = _claim(case, amount, request.as_of)
        payment = claim.total
    return NTAnnualResult(
        request,
        release.release_id,
        sha256(release.model_dump_json().encode()).hexdigest(),
        agreement,
        quote,
        payment,
        claim,
        case.entitlement(amount) if isinstance(case, NTRecreation) else None,
    )
