# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Cost approved expense claims within one explicitly reviewed accounting period."""

from calendar import monthrange
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Literal, Self
lazy from datetime import date

from pydantic import Field, model_validator

from microcosting_healthworkforce.unit_quotes import (
    NonnegativeQuantity,
    QuoteModel,
    price_units,
)
lazy from microcosting_healthworkforce.unit_quotes import (
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
)


class LeaveSchemeReconciliation(QuoteModel):
    """One matched leave payment, replacement cost and scheme credit."""

    case_id: str
    paid_leave: NonnegativeQuantity
    paid_leave_oncost: NonnegativeQuantity
    replacement_cost: NonnegativeQuantity
    scheme_credit: NonnegativeQuantity
    review_evidence: str

    @model_validator(mode="after")
    def credit_within_paid_leave(self) -> Self:
        """Exclude replacement labour from the maximum scheme offset."""
        paid = Fraction(self.paid_leave) + Fraction(self.paid_leave_oncost)
        if Fraction(self.scheme_credit) > paid:
            msg = "Scheme credit exceeds the matched paid leave and on-costs"
            raise ValueError(msg)
        return self


def net_leave_scheme_cost(case: LeaveSchemeReconciliation) -> Fraction:
    """Value the reviewed credit against gross employer cost in one currency."""
    case = LeaveSchemeReconciliation.model_validate_json(case.model_dump_json())
    return (
        Fraction(case.paid_leave)
        + Fraction(case.paid_leave_oncost)
        + Fraction(case.replacement_cost)
        - Fraction(case.scheme_credit)
    )


class SaRegistrationExpense(QuoteModel, revalidate_instances="always"):
    """Reviewed ET-21-05787 cl 21 expense for a covered professional.

    Record the compulsory activity, agency requirement, successful completion
    and continuing registration. Cleared means no adverse finding.
    """

    clause: Literal["21"]
    qualification_basis: str
    compulsory_registration: str
    agency_requirement: str
    completion: str
    registration_status: Literal["active", "cleared"]
    incurred: NonnegativeQuantity
    during_duties: NonnegativeQuantity
    part_approval: str | None = None

    @model_validator(mode="after")
    def employment_share(self) -> Self:
        """Require agency agreement for any mixed-period charge."""
        if not 0 < self.during_duties <= self.incurred:
            msg = "The share during covered duties must fit the incurred expense"
            raise ValueError(msg)
        if self.during_duties < self.incurred and self.part_approval is None:
            msg = "A mixed charge requires agency part approval"
            raise ValueError(msg)
        return self


class SaDirectedNonattendance(QuoteModel, revalidate_instances="always"):
    """Reviewed ET-21-05787 cl 22.4 cost after an instruction not to attend."""

    clause: Literal["22.4"]
    participation_approval: str
    agreed_contribution: str
    employer_direction: str
    request_evidence: str
    item: Literal["travel", "accommodation", "conference_fee"]
    incurred_in_request: NonnegativeQuantity


class ReimbursementClaim(QuoteModel):
    """An approved eligible amount and its assigned cap accounting date."""

    claim_id: str
    charged_on: date
    eligible_amount: NonnegativeQuantity
    approval_evidence: str
    sa_salaried_2021: SaRegistrationExpense | SaDirectedNonattendance | None = Field(
        default=None,
        discriminator="clause",
        exclude_if=lambda value: value is None,
    )

    @model_validator(mode="after")
    def check_sa_expense(self) -> Self:
        """Keep a reasonable approved share distinct from a full incurred cost."""
        review = self.sa_salaried_2021
        if (
            isinstance(review, SaRegistrationExpense)
            and self.eligible_amount > review.during_duties
        ):
            msg = "Approved development expense exceeds the covered share"
            raise ValueError(msg)
        if (
            isinstance(review, SaDirectedNonattendance)
            and self.eligible_amount != review.incurred_in_request
        ):
            msg = "Reimburse the incurred item from the original request in full"
            raise ValueError(msg)
        return self


class ReimbursementSubcap(QuoteModel):
    """A reviewed limit shared by explicitly identified claims in this period."""

    subcap_id: str
    cap: NonnegativeQuantity
    prior_use: NonnegativeQuantity
    claim_ids: tuple[str, ...]
    applicability_evidence: str

    @model_validator(mode="after")
    def validate_subcap(self) -> Self:
        """Reject overused limits and ambiguous or blank claim identities."""
        if (
            self.prior_use > self.cap
            or any(not claim_id.strip() for claim_id in self.claim_ids)
            or len(set(self.claim_ids)) != len(self.claim_ids)
        ):
            msg = "Invalid reimbursement subcap or claim identities"
            raise ValueError(msg)
        return self


class ReimbursementPeriod(QuoteModel):
    """Reviewed claims for one assignment and accounting period."""

    currency: str = Field(pattern=r"^[A-Z]{3}$")
    starts_on: date
    ends_on: date
    cap: NonnegativeQuantity | None
    prior_use: NonnegativeQuantity
    applicability_evidence: str
    claims: tuple[ReimbursementClaim, ...]
    subcaps: tuple[ReimbursementSubcap, ...] = Field(
        default=(),
        exclude_if=lambda value: not value,
    )

    @model_validator(mode="after")
    def validate_period(self) -> Self:
        """Require a usable cap and unique claims in declared accounting order."""
        dates = [claim.charged_on for claim in self.claims]
        claim_ids = {claim.claim_id for claim in self.claims}
        if (
            self.starts_on >= self.ends_on
            or self.prior_use > (self.cap if self.cap is not None else 0)
            or any(not self.starts_on <= day < self.ends_on for day in dates)
            or dates != sorted(dates)
            or len(claim_ids) != len(self.claims)
            or len({subcap.subcap_id for subcap in self.subcaps}) != len(self.subcaps)
            or any(
                claim_id not in claim_ids
                for subcap in self.subcaps
                for claim_id in subcap.claim_ids
            )
        ):
            msg = "Invalid reimbursement period, cap consumption, claim order or subcap"
            raise ValueError(msg)
        return self


@dataclass(frozen=True)
class ReimbursementRow:
    """Cost and remaining cap after one approved claim."""

    claim: ReimbursementClaim
    cost: Fraction
    remaining: Fraction | None


@dataclass(frozen=True)
class ReimbursementSubcapBalance:
    """Remaining balance for a reviewed subcap after the ordered claims."""

    subcap_id: str
    remaining: Fraction


def _no_subcap_balances(balances: tuple[ReimbursementSubcapBalance, ...]) -> bool:
    return not balances


@dataclass(frozen=True)
class ReimbursementLedger:
    """Reviewed accounting period, ordered claim costs and exact total."""

    period: ReimbursementPeriod
    rows: tuple[ReimbursementRow, ...]
    total: Fraction
    subcaps_remaining: tuple[ReimbursementSubcapBalance, ...] = field(
        default=(),
        metadata={"exclude_if": _no_subcap_balances},
    )


def cost_reimbursements(
    period: ReimbursementPeriod,
) -> tuple[ReimbursementRow, ...]:
    """Apply supplied caps to approved expenses in the declared order.

    Supply a null cap only for a reviewed uncapped rule.
    The caller determines coverage, proration, eligible costs and the period
    to charge. Subcaps apply only to their explicitly identified claims.
    A cap alone creates no cost.
    """
    return build_reimbursement_ledger(period).rows


def build_reimbursement_ledger(period: ReimbursementPeriod) -> ReimbursementLedger:
    """Keep the reviewed period and its applicability evidence with the costs."""
    period = ReimbursementPeriod.model_validate(
        {
            **dict(period),
            "claims": tuple(dict(claim) for claim in period.claims),
            "subcaps": tuple(dict(subcap) for subcap in period.subcaps),
        },
    )
    remaining = (
        None
        if period.cap is None
        else Fraction(period.cap) - Fraction(period.prior_use)
    )
    subcaps_remaining = {
        subcap.subcap_id: Fraction(subcap.cap) - Fraction(subcap.prior_use)
        for subcap in period.subcaps
    }
    rows: list[ReimbursementRow] = []
    for claim in period.claims:
        cost = Fraction(claim.eligible_amount)
        if remaining is not None:
            cost = min(cost, remaining)
        applicable = [
            subcap for subcap in period.subcaps if claim.claim_id in subcap.claim_ids
        ]
        for subcap in applicable:
            cost = min(cost, subcaps_remaining[subcap.subcap_id])
        if claim.sa_salaried_2021 is not None and (
            period.currency != "AUD" or cost != claim.eligible_amount
        ):
            msg = "SA salaried expenses require the full reviewed amount in AUD"
            raise ValueError(msg)
        if remaining is not None:
            remaining -= cost
        for subcap in applicable:
            subcaps_remaining[subcap.subcap_id] -= cost
        rows.append(ReimbursementRow(claim, cost, remaining))
    return ReimbursementLedger(
        period,
        tuple(rows),
        sum((row.cost for row in rows), Fraction(0)),
        tuple(
            ReimbursementSubcapBalance(subcap_id, balance)
            for subcap_id, balance in subcaps_remaining.items()
        ),
    )


class ReimbursementCarryDecision(QuoteModel):
    """Reviewed closing balances and the ceiling available for carry-over."""

    current_remaining: NonnegativeQuantity
    prior_remaining: NonnegativeQuantity
    carry_limit: NonnegativeQuantity
    eligible_balances: Literal["none", "current", "current_and_prior"]
    decision_evidence: str


def reimbursement_carry_amount(decision: ReimbursementCarryDecision) -> Fraction:
    """Value eligible carry using an explicit limit and reviewed balance split.

    The limit is the amount available for carry after any other allocations
    under the applicable accumulation ceiling. No claim allocation, employer
    transfer or cash payment is implied.
    """
    decision = ReimbursementCarryDecision.model_validate(dict(decision))
    if decision.eligible_balances == "none":
        return Fraction(0)
    eligible = Fraction(decision.current_remaining)
    if decision.eligible_balances == "current_and_prior":
        eligible += Fraction(decision.prior_remaining)
    return min(eligible, Fraction(decision.carry_limit))


def sa_consultant_development_caps(
    nominal_half_days_per_week: NonnegativeQuantity,
) -> tuple[Fraction, Fraction]:
    """Return annual and two-year FBT-inclusive limits for a covered consultant.

    Use the reviewed appointment under clause 45.1.2 of the 2022 agreement.
    Eligibility, accumulated balances and approved claims are separate inputs.
    """
    return _consultant_caps(nominal_half_days_per_week, 22000)


def sa_consultant_development_caps_2025(
    nominal_half_days_per_week: NonnegativeQuantity,
    effective_on: date,
) -> tuple[Fraction, Fraction]:
    """Select the expense caps under the reviewed 2025 agreement.

    Coverage as a non-casual consultant and any retrospective adjustment must
    be established separately. The date is the applicable entitlement date.
    """
    if effective_on < date(2025, 4, 14):
        msg = "Date precedes the first 2025 agreement development cap"
        raise ValueError(msg)
    full_annual_cap = 23000 if effective_on >= date(2026, 4, 14) else 22000
    return _consultant_caps(nominal_half_days_per_week, full_annual_cap)


def _consultant_caps(
    nominal_half_days_per_week: NonnegativeQuantity,
    full_annual_cap: int,
) -> tuple[Fraction, Fraction]:
    half_days = Fraction(nominal_half_days_per_week)
    if half_days <= 0:
        msg = "Consultant appointment must have positive nominal half-days"
        raise ValueError(msg)
    full_cap_threshold = 5
    annual_cap = Fraction(full_annual_cap)
    if half_days < full_cap_threshold:
        annual_cap /= 2
    return annual_cap, 2 * annual_cap


class ReimbursementRecoveryDecision(QuoteModel):
    """Reviewed resignation reconciliation for one entitlement period."""

    reimbursed: NonnegativeQuantity
    prorated_entitlement: NonnegativeQuantity
    approved_recovery: NonnegativeQuantity
    decision_evidence: str

    @model_validator(mode="after")
    def validate_recovery(self) -> Self:
        """Limit the employer's decision to the excess reimbursement."""
        excess = max(0, Fraction(self.reimbursed) - Fraction(self.prorated_entitlement))
        if self.approved_recovery > excess:
            msg = "Approved recovery exceeds reimbursement above prorated entitlement"
            raise ValueError(msg)
        return self


def reimbursement_cost_after_recovery(
    decision: ReimbursementRecoveryDecision,
) -> Fraction:
    """Return net expense cost after the supplied reviewed recovery.

    The caller establishes eligibility, proration and the recovery decision.
    The result values that decision without changing claims or payroll.
    """
    decision = ReimbursementRecoveryDecision.model_validate(dict(decision))
    return Fraction(decision.reimbursed) - Fraction(decision.approved_recovery)


def sa_ordinary_study_fee_amount(
    compulsory_tuition: NonnegativeQuantity,
    examination_fees: NonnegativeQuantity,
    *,
    proof_of_passing: bool,
) -> Fraction:
    """Value the ordinary fee route in SA Health HR Manual 7/22 section 7-1-4.

    Supply only reviewed eligible tuition and examination fees. Withdrawal,
    apprenticeship and discretionary assistance require separate review.
    """
    tuition = Fraction(compulsory_tuition)
    exams = Fraction(examination_fees)
    if min(tuition, exams) < 0:
        msg = "Study fees must be nonnegative"
        raise ValueError(msg)
    return tuition + exams if proof_of_passing else Fraction(0)


def sa_residential_course_allowance(
    programme_days: int,
    eligible_course_days: int,
    *,
    short_course_daily_rate: Fraction,
    long_course_daily_rate: Fraction,
) -> Fraction:
    """Value reviewed course days under SA Salaried Interim Award clause 8.6.

    Programme duration is in calendar days. Eligible attendance excludes
    travel-only days. Supply both rates from the reviewed operative instrument.
    """
    short_course = _sa_short_residential_course(programme_days, eligible_course_days)
    if min(short_course_daily_rate, long_course_daily_rate) < 0:
        msg = "Course-day rates must be nonnegative"
        raise ValueError(msg)
    rate = short_course_daily_rate if short_course else long_course_daily_rate
    return eligible_course_days * rate


def _sa_short_residential_course(
    programme_days: int,
    eligible_course_days: int,
) -> bool:
    if programme_days < 1 or not 0 <= eligible_course_days <= programme_days:
        msg = "Eligible course days must fit the positive programme duration"
        raise ValueError(msg)
    two_weeks = 14
    return programme_days <= two_weeks


def price_sa_residential_course_days(
    release: UnitQuoteRelease,
    attendance: tuple[QuoteQuantity, ...],
    *,
    starts_on: date,
    ends_on: date,
) -> UnitQuoteResult:
    """Price one reviewed programme using one quantity per eligible course date.

    Use course_day quotes with the residential_course_short or
    residential_course_long component, according to the programme duration.
    The end date is exclusive. The caller reviews attendance and coverage.
    """
    short_course = _sa_short_residential_course(
        (ends_on - starts_on).days,
        len(attendance),
    )
    if any(not starts_on <= day.valued_on < ends_on for day in attendance):
        msg = "Attendance date is outside the reviewed programme"
        raise ValueError(msg)
    if len({day.valued_on for day in attendance}) != len(attendance) or any(
        day.quantity != 1 or day.unit != "course_day" for day in attendance
    ):
        msg = "Attendance requires one course day per distinct date"
        raise ValueError(msg)
    result = price_units(release, attendance)
    component = (
        "residential_course_short" if short_course else "residential_course_long"
    )
    if any(row.quote.component != component for row in result.rows):
        msg = "Course-day quote must match the programme duration band"
        raise ValueError(msg)
    return result


def validate_vic_development_reimbursement(
    claim: ReimbursementClaim,
    *,
    returned_on: date,
    applied_on: date,
    receipt_evidence: str,
) -> ReimbursementClaim:
    """Check filing evidence under the later Victorian agreement's clause 75.

    The caller establishes instrument coverage, approved leave and the
    approved reasonable amount. The claim's accounting date is independent
    of its application date.
    """
    filing_limit_days = 14
    if not 0 <= (applied_on - returned_on).days <= filing_limit_days:
        msg = "Development expense application must be within 14 days of return"
        raise ValueError(msg)
    if not receipt_evidence.strip():
        msg = "Development expense application requires official receipt evidence"
        raise ValueError(msg)
    return ReimbursementClaim.model_validate(dict(claim))


def vic_specialist_cme_annual_cap(rate_column: date) -> Fraction:
    """Return the published annual CME cap for a reviewed table 2.1 column.

    The column date is the published first-full-pay-period trigger.
    Establish actual payroll dates, coverage and any proration separately.
    """
    caps = {
        date(2022, 3, 1): Fraction("29000.16"),
        date(2023, 9, 1): Fraction("29725.16"),
        date(2025, 3, 1): Fraction("30468.29"),
    }
    if rate_column not in caps:
        msg = "Select a published Victorian specialist CME rate column"
        raise ValueError(msg)
    return caps[rate_column]


def nsw_level_one_tesl_funding(
    full_time_allocation: Fraction,
    employment_fraction: Fraction,
) -> Fraction:
    """Prorate a reviewed historical Level 1 TESL funding allocation.

    Supply the applicable funding year and appointment fraction. This
    values the funding allocation. Approved claims and accumulated balances
    are handled separately through the reimbursement ledger.
    """
    if full_time_allocation < 0 or not 0 < employment_fraction <= 1:
        msg = (
            "TESL funding requires a nonnegative allocation and positive FTE up to one"
        )
        raise ValueError(msg)
    return full_time_allocation * employment_fraction


def nsw_level_one_tesl_available_funding(
    annual_credit: Fraction,
    unspent_balance: Fraction,
    *,
    accumulation_ceiling: Fraction,
) -> Fraction:
    """Apply the reviewed PD2019_043 section 5.1 accumulation ceiling.

    The ceiling uses full-time allocations or a reviewed executive approval.
    Annual credit can be prorated independently of that ceiling.
    """
    if min(annual_credit, unspent_balance, accumulation_ceiling) < 0:
        msg = "TESL credit, unspent balance and ceiling must be nonnegative"
        raise ValueError(msg)
    return min(annual_credit + unspent_balance, accumulation_ceiling)


def nsw_level_one_tesl_retained_funding_split(
    unspent_balance: Fraction,
    appointment_fractions: tuple[Fraction, ...],
    *,
    terminated_on: date,
    starts_on: tuple[date, ...],
) -> tuple[Fraction, ...]:
    """Allocate retained Level 1 entitlement after a reviewed continuous move.

    PD2019_043 section 3.5 allocates entitlement proportionately across
    receiving appointments. Match each fraction to its commencement date.
    The result represents entitlement balances without a cash transfer.
    """
    if (
        unspent_balance < 0
        or not appointment_fractions
        or any(not 0 < fraction <= 1 for fraction in appointment_fractions)
    ):
        msg = "TESL split needs nonnegative funds and positive appointment fractions"
        raise ValueError(msg)
    year_offset, month_index = divmod(terminated_on.month + 1, 12)
    year = terminated_on.year + year_offset
    month = month_index + 1
    deadline = date(year, month, min(terminated_on.day, monthrange(year, month)[1]))
    if len(starts_on) != len(appointment_fractions) or any(
        not terminated_on <= start <= deadline for start in starts_on
    ):
        msg = "Each receiving appointment must start within two months of termination"
        raise ValueError(msg)
    total_fraction = sum(appointment_fractions, Fraction(0))
    return tuple(
        unspent_balance * fraction / total_fraction
        for fraction in appointment_fractions
    )
