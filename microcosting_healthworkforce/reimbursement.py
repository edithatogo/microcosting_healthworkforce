# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Cost approved expense claims within one explicitly reviewed accounting period."""

from calendar import monthrange
from dataclasses import dataclass, field
from datetime import UTC
from fractions import Fraction
from typing import Annotated, Literal, Self
lazy from datetime import date
lazy from zoneinfo import ZoneInfo

from pydantic import (
    AwareDatetime,
    BeforeValidator,
    Field,
    StrictBool,
    TypeAdapter,
    model_validator,
)

from microcosting_healthworkforce.unit_quotes import (
    NonnegativeQuantity,
    QuoteModel,
    price_units,
)
lazy from microcosting_healthworkforce.assignment_costing import AssignmentTimeline
lazy from microcosting_healthworkforce.health_overtime import (
    HEALTH_AWARD_ID,
    HEALTH_AWARD_SHA256,
)
lazy from microcosting_healthworkforce.sa_scientist_overtime import scientist_salary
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


# A bare boolean literal also accepts 0 and 1 as equal in Python.
_CHECK_BOOL = BeforeValidator(TypeAdapter(StrictBool).validate_python)
type _Confirmed = Annotated[Literal[True], _CHECK_BOOL]
type _Excluded = Annotated[Literal[False], _CHECK_BOOL]


class DatedExpense(QuoteModel, revalidate_instances="always"):
    """One unreimbursed invoice line bound to an assignment instant."""

    expense_id: str
    state_id: str
    incurred_at: AwareDatetime
    out_of_pocket: NonnegativeQuantity


class SaFirstAidExpense(DatedExpense):
    """One reviewed certificate acquisition or agreed officer renewal."""

    clause: Literal["5.3.2.1", "5.3.2.2"]
    attained_at: AwareDatetime
    training_review: str
    required_from: AwareDatetime | None = None
    renewal_agreement: str | None = None

    @model_validator(mode="after")
    def check_training(self) -> Self:
        """Exclude certificates already held when the duty requirement arose."""
        if self.clause == "5.3.2.1":
            if (
                self.renewal_agreement is not None
                or self.required_from is None
                or self.attained_at.astimezone(UTC) < self.required_from.astimezone(UTC)
            ):
                msg = "Require first aid acquisition on or after the duty requirement"
                raise ValueError(msg)
        elif self.required_from is not None or self.renewal_agreement is None:
            msg = "Require the first aid officer's agreement to renew"
            raise ValueError(msg)
        return self

    def check_scope(self, timeline: AssignmentTimeline, charged_on: date) -> None:
        """Bind both cost and completion to the same reviewed Adelaide assignment."""
        state = timeline.state_at(self.incurred_at)
        if (
            state.state_id != self.state_id
            or state.timezone != "Australia/Adelaide"
            or timeline.state_at(self.attained_at).state_id != self.state_id
            or charged_on > timeline.as_known_on
        ):
            msg = "Require one SA first aid assignment and a known charge"
            raise ValueError(msg)
        zone = ZoneInfo(state.timezone)
        for day in {
            v.astimezone(zone).date() for v in (self.incurred_at, self.attained_at)
        }:
            if day > charged_on:
                msg = "Charge the first aid claim only after expense and completion"
                raise ValueError(msg)
            scientist_salary(state.release, day)


class HealthExpense(DatedExpense):
    """One reviewed, unreimbursed expense line under MA000027 clause 23.3."""

    def check_scope(self, timeline: AssignmentTimeline, charged_on: date) -> None:
        """Resolve the assignment when the employee incurred the expense."""
        state = timeline.state_at(self.incurred_at)
        day = self.incurred_at.astimezone(ZoneInfo(state.timezone)).date()
        release = state.release
        known = release.as_known_at or timeline.as_known_on
        record = (
            release.sources.require_applicable(
                HEALTH_AWARD_ID,
                day,
                release.jurisdiction,
                release.employer,
                release.classification,
            )
            .require_published_by(known)
            .require_retrieved_by(known)
        )
        if (
            state.state_id != self.state_id
            or record.sha256 != HEALTH_AWARD_SHA256
            or not day <= charged_on <= timeline.as_known_on
        ):
            msg = "Require the MA000027 edition, dated assignment and known expense"
            raise ValueError(msg)


class HealthBloodCount(HealthExpense):
    """Necessary count after occupational exposure to radiation."""

    clause: Literal["23.3(a)"]
    radiation_exposure: str
    blood_count_necessary: _Confirmed


class HealthEquipment(HealthExpense):
    """Required purchase where the employer did not supply the item."""

    clause: Literal["23.3(b)(v)"]
    item: Literal["rubber_gloves", "special_clothing", "safety_equipment"]
    required: _Confirmed
    employer_supplied: _Excluded


class HealthDamage(HealthExpense):
    """Immediately notified damage or soiling at work, excluding female hosiery."""

    clause: Literal["23.3(c)"]
    item: Literal["clothing_except_female_hosiery", "other_personal_effects"]
    action: Literal["replacement", "repair", "cleaning"]
    work_incident: str
    immediate_notice: _Confirmed
    employee_negligence: _Excluded


class HealthTelephone(HealthExpense):
    """Receipted installation or rental required for on-call duties."""

    clause: Literal["23.3(f)"]
    item: Literal["installation", "rental"]
    on_call_requirement: str
    receipted: _Confirmed


class HealthTravel(HealthExpense):
    """Duty travel within the agreed mode or standard, separate from mileage."""

    clause: Literal["23.3(h)(ii)-(iii)"]
    item: Literal["fare", "meal", "accommodation"]
    on_duty: _Confirmed
    transport_unavailable: _Confirmed
    reasonable: _Confirmed
    proof: Literal["receipt", "employer_accepted"]
    agreed_standard: str
    within_standard: _Confirmed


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

    sa_first_aid: SaFirstAidExpense | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
    )
    health_2026: (
        HealthBloodCount
        | HealthEquipment
        | HealthDamage
        | HealthTelephone
        | HealthTravel
        | None
    ) = Field(
        default=None,
        discriminator="clause",
        exclude_if=lambda value: value is None,
    )

    @property
    def dated_expense(self) -> SaFirstAidExpense | HealthExpense | None:
        """Return the single invoice line requiring a dated assignment."""
        return self.sa_first_aid or self.health_2026

    @model_validator(mode="after")
    def check_expense(self) -> Self:
        """Keep a reasonable approved share distinct from a full incurred cost."""
        review = self.sa_salaried_2021
        expense = self.dated_expense
        if expense is not None and (
            (self.sa_first_aid is not None and self.health_2026 is not None)
            or review is not None
            or self.eligible_amount <= 0
            or self.eligible_amount != expense.out_of_pocket
        ):
            msg = "Use only the full positive MA000027 or first aid expense"
            raise ValueError(msg)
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


def _check_dated_expenses(
    period: ReimbursementPeriod,
    timeline: AssignmentTimeline | None,
) -> None:
    items = {
        c.claim_id: (item, c.charged_on)
        for c in period.claims
        if (item := c.dated_expense) is not None
    }
    if not items:
        return
    if timeline is None:
        msg = "MA000027 and first aid expenses require an assignment timeline"
        raise ValueError(msg)
    if (
        period.currency != "AUD"
        or period.cap is not None
        or any(items.keys() & cap.claim_ids for cap in period.subcaps)
    ):
        msg = "MA000027 and first aid expenses require an uncapped AUD ledger"
        raise ValueError(msg)
    timeline = AssignmentTimeline.model_validate(timeline.model_dump())
    seen: set[str] = set()
    for item, charged_on in items.values():
        if item.expense_id.strip() in seen:
            msg = "Check for duplicate expense lines"
            raise ValueError(msg)
        seen.add(item.expense_id.strip())
        item.check_scope(timeline, charged_on)


def build_reimbursement_ledger(
    period: ReimbursementPeriod,
    *,
    timeline: AssignmentTimeline | None = None,
) -> ReimbursementLedger:
    """Keep the reviewed period and its applicability evidence with the costs."""
    period = ReimbursementPeriod.model_validate(
        {
            **dict(period),
            "claims": tuple(dict(claim) for claim in period.claims),
            "subcaps": tuple(dict(subcap) for subcap in period.subcaps),
        },
    )
    _check_dated_expenses(period, timeline)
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
