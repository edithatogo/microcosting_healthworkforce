# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Compare column J and price explicit historical contribution scenarios."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from typing import Literal, Self

from pydantic import model_validator

from microcosting_healthworkforce.adjustment_settlement import (
    AdjustmentBalance,
    AdjustmentLine,
    AdjustmentSettlement,
    reconcile_adjustment,
)
from microcosting_healthworkforce.config import LABOUR_PRICES_SHEET
from microcosting_healthworkforce.costing import CostRelease
from microcosting_healthworkforce.period_contributions import (
    ContributionAlternative,
    ContributionFactor,
    ContributionPayment,
    ContributionPeriod,
    ContributionRule,
    PaidContributionCost,
    contribution_rates,
    cost_contribution_payments,
)
from microcosting_healthworkforce.source_registry import SourceRecord, SourceRegistry
from microcosting_healthworkforce.unit_quotes import NonnegativeQuantity, QuoteModel
from microcosting_healthworkforce.workbook_profile import (
    PRICE_ROLES,
    load_candidate_profile,
)
lazy from microcosting_healthworkforce.workbook_catalog import Scalar, WorkbookCatalog

# Reviewed edition set, including the Act, regulations and explanatory notes.
_SOURCES = "977583452c188d52d258b49ea66230e07ffbe18bf385ba673137bd753b11099c"
_BLOCKS = ((4, "VIC"), (10, "SA"), (16, "NSW"), (22, "QLD"), (28, "WA"))
# ATO tables 21 and 24. The workbook year alone cannot select a payment window.
_GENERAL = (
    ("2022-23", "2022-07-01", 1050, 60220),
    ("2023-24", "2023-07-01", 1100, 62270),
)
_QLD_BP = 1275


def _historical_sources(raw_sources: bytes) -> SourceRegistry:
    if sha256(raw_sources).hexdigest() != _SOURCES:
        msg = "Superannuation comparison requires the reviewed historical sources"
        raise ValueError(msg)
    return SourceRegistry.model_validate_json(raw_sources)


@dataclass(frozen=True)
class QueenslandTopUpComparison:
    """Historical scenario only. Keep the signed difference and the source edition."""

    scenario: QueenslandTopUp
    source: SourceRecord
    balance: AdjustmentBalance

    @property
    def remaining(self) -> Fraction:
        """Return the uncredited part of the target without assuming a recovery."""
        return max(Fraction(0), self.balance.net_difference)


class QueenslandTopUp(QuoteModel):
    """Complete annual amounts for one hypothetical Queensland appointment.

    Exclude the one-off adjustment from employer credits and declare its
    already credited amount separately. Use explicit zero for known absence.
    """

    case_id: str
    coverage: Literal["eligible_non_police_scenario"]
    complete: bool
    ote_2022_23_aud: NonnegativeQuantity
    employer_credits_2022_23_aud: NonnegativeQuantity
    top_up_already_credited_aud: NonnegativeQuantity
    crystallised_on: date
    planned_payment_on: date | None
    reviewed_on: date
    eligibility_evidence: str
    earnings_evidence: str
    credit_evidence: str

    def compare(self, raw_sources: bytes) -> QueenslandTopUpComparison:
        """Reconcile one 2022-23 total against credits, using the July 2023 update."""
        case = type(self).model_validate(dict(self))
        if not case.complete:
            msg = "Require complete annual earnings and all employer credits"
            raise ValueError(msg)
        sources = _historical_sources(raw_sources)
        source = next(s for s in sources.records if s.source_id == "qld-top-up")
        source.require_retrieved_by(case.reviewed_on)
        start = date(2023, 7, 1)
        end = date(2024, 7, 1)
        if not start <= case.crystallised_on < end or (
            case.planned_payment_on is not None and case.planned_payment_on >= end
        ):
            msg = "Use the 2023-24 adjustment window"
            raise ValueError(msg)
        line = AdjustmentLine(
            line_id="prior-year-ote",
            component="superannuation",
            starts_on=date(2022, 7, 1),
            ends_on=start,
            entitled=Fraction(case.ote_2022_23_aud) * _QLD_BP / 10000,
            credited=Fraction(case.employer_credits_2022_23_aud)
            + Fraction(case.top_up_already_credited_aud),
            entitlement_evidence=case.earnings_evidence,
            credit_evidence=case.credit_evidence,
        )
        settlement = AdjustmentSettlement(
            case_id=case.case_id,
            currency="AUD",
            crystallised_on=case.crystallised_on,
            reviewed_on=case.reviewed_on,
            as_known_on=case.reviewed_on,
            planned_payment_on=case.planned_payment_on,
            review_evidence=case.eligibility_evidence,
            lines=(line,),
        )
        return QueenslandTopUpComparison(case, source, reconcile_adjustment(settlement))


_SUPERANNUABLE = ("ordinary", "paid_leave")
_SALARY = (*_SUPERANNUABLE, "over_award", "shift_loading", "commission")
_TERMINATION = (
    "termination_unused_sick_leave",
    "termination_unused_annual_leave",
    "termination_unused_long_service_leave",
)
_MEMBER_BP = {2: 975, 3: 1075, 4: 1175, 5: _QLD_BP}


type _Arrangement = Literal[
    "part1_casual",
    "part1_other",
    "part2_basic",
    "part2_comprehensive",
]

# Section 35 replaces the Notice's schedule 2. The HHS row names a statutory
# class, so the reviewer must identify the actual employer separately.
_UNITS = {
    "qas_service_officer": ("Queensland Ambulance Service", 26),
    "griffith_approved": ("Griffith University", 62),
    "cqu_approved": ("Central Queensland University", 52),
    "cqu_2014_transfer": ("Central Queensland University", 52),
}


class QueenslandAccumulation(QuoteModel):
    """A reviewed scheme member under 75 on ordinary accumulation terms.

    The basis declares the specific appointment evidence in coverage_evidence.
    Never derive statutory status, approval or a transfer from the wage label.
    """

    employer: str
    basis: Literal[
        "statutory_hhs",
        "qas_service_officer",
        "griffith_approved",
        "cqu_approved",
        "cqu_2014_transfer",
    ]
    casual: bool

    @model_validator(mode="after")
    def check_unit(self) -> Self:
        """Bind the declaration to one employer and a listed employee category."""
        if self.basis == "statutory_hhs":
            if any(self.employer == name for name, _ in _UNITS.values()):
                msg = "Named schedule employer conflicts with the statutory HHS row"
                raise ValueError(msg)
        elif self.employer != _UNITS[self.basis][0]:
            msg = "Use the exact schedule employer for this membership basis"
            raise ValueError(msg)
        if self.basis == "cqu_2014_transfer" and self.casual:
            msg = "The 2014 transfer requires non-casual employment"
            raise ValueError(msg)
        return self

    @property
    def arrangements(self) -> tuple[_Arrangement, ...]:
        """Return candidates only. Membership and actual choice need evidence."""
        if self.basis in ("statutory_hhs", "qas_service_officer"):
            return ("part1_casual",) if self.casual else ("part1_other",)
        if self.basis == "griffith_approved":
            if not self.casual:
                return ("part2_comprehensive",)
        elif self.casual:
            return ("part2_basic",)
        return ("part2_basic", "part2_comprehensive")

    def citation_for(self, employer: str, arrangement: _Arrangement) -> str:
        """Reject inconsistent pay scopes and retain the exact schedule row."""
        row = type(self).model_validate(dict(self))
        if employer != row.employer or arrangement not in row.arrangements:
            msg = "Employer or arrangement conflicts with the accumulation row"
            raise ValueError(msg)
        page = 20 if row.basis == "statutory_hhs" else _UNITS[row.basis][1]
        status = "casual" if row.casual else "non-casual"
        return f"s 35, Notice schedule 2, p {page} ({row.basis}, {status})"


class QueenslandPeriodSalary(QuoteModel):
    """One reviewed 2023-24 pay period under unmodified Queensland terms.

    Supply the applicable arrangement and actual contribution percentage for
    comprehensive accumulation. No eligibility follows from a workbook row.
    """

    arrangement: _Arrangement
    member_percent: int | None
    reviewed_on: date
    coverage_evidence: str

    @model_validator(mode="after")
    def check_member_rate(self) -> Self:
        """Only the comprehensive comparison uses a reviewed member rate."""
        member = self.member_percent
        if self.arrangement == "part2_comprehensive":
            if member not in _MEMBER_BP:
                msg = "Supply the reviewed comprehensive member percentage"
                raise ValueError(msg)
        elif member is not None:
            msg = "Only comprehensive accumulation uses the member percentage"
            raise ValueError(msg)
        return self

    def cost_payments(
        self,
        raw_sources: bytes,
        release: CostRelease,
        period: ContributionPeriod,
        payments: tuple[ContributionPayment, ...],
        *,
        membership: QueenslandAccumulation | None = None,
    ) -> PaidContributionCost:
        """Price disjoint salary components only, including explicit exclusions."""
        case = type(self).model_validate(dict(self))
        period = ContributionPeriod.model_validate(period.model_dump())
        release = CostRelease.model_validate(release.model_dump())
        zone = "Australia/Brisbane"
        rates = contribution_rates(release, period)
        if any(
            rate.jurisdiction != "QLD" or rate.local_timezone != zone for rate in rates
        ):
            msg = "Use Queensland rates on Brisbane payroll dates"
            raise ValueError(msg)
        sources = {s.source_id: s for s in _historical_sources(raw_sources).records}
        regulation = sources["qld-regulation-2023"]
        member = case.member_percent
        item = {
            "part1_casual": "part 1 item 2",
            "part1_other": "part 1 item 5",
            "part2_basic": "part 2 item 2",
            "part2_comprehensive": "part 2 item 3",
        }[case.arrangement]
        reference = f"SL 2023 No. 47, ss 4-10 and schedule 1, {item}"

        if membership is not None:
            reference += ", " + membership.citation_for(
                rates[0].employer,
                case.arrangement,
            )

        def alternative(
            name: str,
            bases: tuple[str, ...],
            bp: int,
            source: SourceRecord,
        ) -> ContributionAlternative:
            factor = ContributionFactor(
                factor_id=name,
                fraction=Decimal(f"{bp}e-4"),
                starts_at=period.starts_at,
                ends_at=period.ends_at,
                source_id=source.source_id,
                source_sha256=source.sha256 or "",
                citation=reference
                if source == regulation
                else "ATO table 21, 2023-24 general charge percentage",
                reviewed=True,
            )
            return ContributionAlternative(
                alternative_id=name,
                bases=bases,
                factors=(factor,),
            )

        if case.arrangement in ("part1_casual", "part1_other"):
            alternatives = (alternative("salary", _SALARY, _QLD_BP, regulation),)
        else:
            ato = sources["ato-sg-tables"]
            charge = next(bp for year, _, bp, _ in _GENERAL if year == "2023-24")
            alternatives = (alternative("charge", _SALARY, charge, ato),)
            if member is not None:
                alternatives += (
                    alternative(
                        f"member_{member}",
                        _SUPERANNUABLE,
                        _MEMBER_BP[member],
                        regulation,
                    ),
                )
        rule = ContributionRule(
            rule_id=f"qld-2023-24-{case.arrangement}",
            component="superannuation",
            alternatives=alternatives,
            source_id=regulation.source_id,
            source_sha256=regulation.sha256 or "",
            citation=reference,
            effective_from=date(2023, 7, 1),
            effective_to=date(2024, 7, 1),
            reviewed=True,
            local_timezone=zone,
            currency="AUD",
            requires_payment_dates=True,
        )
        result = cost_contribution_payments(release, period, rule, payments)
        if any(p.component not in (*_SALARY, *_TERMINATION) for p in result.payments):
            msg = "Unsupported Queensland salary component"
            raise ValueError(msg)
        # The register and the employer-scoped copy can have different capture dates.
        used = {rule.source_id, *(f.source_id for a in alternatives for f in a.factors)}
        for record in release.sources.records:
            if record.source_id in used:
                sources[record.source_id].require_retrieved_by(case.reviewed_on)
                record.require_published_by(case.reviewed_on)
                record.require_retrieved_by(case.reviewed_on)
        return result


def _row(
    cells: dict[str, Scalar],
    row: int,
    state: str,
    role: str,
) -> dict[str, object]:
    address = f"J{row}"
    year = 2023 if address == "J5" else 2022
    qld = state == "QLD"
    expected = _QLD_BP if qld else 1050
    raw = cells.get(address)
    bp = Fraction(str(raw)) * 10000 if isinstance(raw, float) and 0 < raw < 1 else None
    if (
        cells.get(f"A{row}") != state
        or cells.get(f"B{row}") != role
        or cells.get(f"I{row}") != year
        or bp is None
        or bp != expected
    ):
        msg = f"Expected reviewed {state} {role} superannuation input at {address}"
        raise ValueError(msg)
    bp = int(bp)
    return {
        "cell": address,
        "jurisdiction": state,
        "personnel": role,
        "workbook_year": year,
        "workbook_bp": bp,
        "minus_general_bp": {fy: bp - rate for fy, _, rate, _ in _GENERAL},
        "minus_qld_example_bp": bp - _QLD_BP if qld else None,
        "applicability": "unresolved",
    }


def review_superannuation(
    catalog: WorkbookCatalog,
    raw_sources: bytes,
) -> dict[str, object]:
    """Return workbook-minus-reference basis points for the pinned 25 rows."""
    if catalog.sha256 != load_candidate_profile().workbook_sha256:
        msg = "Superannuation comparison requires the reviewed workbook"
        raise ValueError(msg)
    sources = _historical_sources(raw_sources)
    cells: dict[str, Scalar] = {}
    for sheet in catalog.sheets:
        if sheet.name != LABOUR_PRICES_SHEET:
            continue
        for cell in sheet.cells:
            if cell.coordinate in cells:
                msg = f"Duplicate price input at {cell.coordinate}"
                raise ValueError(msg)
            cells[cell.coordinate] = cell.value
    return {
        "sheet": LABOUR_PRICES_SHEET,
        "default_costing": "excluded",
        "sources": [
            s.model_dump(mode="json", exclude_unset=True) for s in sources.records
        ],
        "general": [
            {
                "source_id": "ato-sg-tables",
                "year": fy,
                "start": start,
                "rate_bp": rate,
                "basis": "ordinary_time_earnings",
                "quarterly_cap_aud": cap,
            }
            for fy, start, rate, cap in _GENERAL
        ],
        "qld_examples": [
            {
                "source_id": "qld-deed",
                "basis": "deed_payday_salary",
                "rate_bp": _QLD_BP,
                "condition": "Non-police comprehensive accumulation with a 5% member "
                "rate. Check transition and exceptions.",
            },
            {
                "source_id": "qld-top-up",
                "basis": "prior_year_ote_total_target",
                "rate_bp": _QLD_BP,
                "condition": "Eligible one-off adjustment in 2023-24 to the total for "
                "2022-23. Credit existing contributions.",
            },
            {
                "source_id": "qld-regulation-2023",
                "basis": "regulation_period_salary",
                "rate_bp": _QLD_BP,
                "condition": "From July 2023 under schedule 1 part 1 item 5, "
                "subject to coverage and agreements.",
            },
        ],
        "rows": [
            _row(cells, row, state, role)
            for start, state in _BLOCKS
            for row, role in enumerate(PRICE_ROLES, start)
        ],
    }
