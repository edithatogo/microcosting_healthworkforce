# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reviewed wage selection under MA000027 clauses 17, 22 and J.4."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import date, timedelta
from fractions import Fraction
from typing import Literal, Self

from pydantic import Field, model_validator

from microcosting_healthworkforce.condition_candidates import (
    PublishedWageCandidate,
    PublishedWageCandidates,
    ReviewedWageStart,
    published_wage_quote,
)
from microcosting_healthworkforce.health_overtime import (
    HEALTH_AWARD_ID,
    HEALTH_AWARD_SHA256,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import (
    NonnegativeQuantity,
    QuoteModel,
    UnitQuote,
)

_BANDS = ("1st year", "2nd \u2013 3rd year", "4th \u2013 6th year", "7th year+")
_LEVEL_ONE = {
    f"AQF Level {aqf}—{label}": f"ma000027-17-1{letter}-{band:02d}-20261001"
    for aqf, letter in enumerate("abcde", start=5)
    for band, label in enumerate(_BANDS, start=1)
}
_TRANSLATIONS = {
    1: _LEVEL_ONE,
    2: _LEVEL_ONE,
    3: {
        label: f"ma000027-17-2-{index:02d}-20261001"
        for index, label in enumerate(("Level 2.1", "Level 2.2", "Level 3"), start=1)
    },
    4: {"Level 4": "ma000027-17-2-04-20261001"},
}
_PREVIOUS_POINTS = {1: range(1, 7), 2: range(1, 5), 3: (5,), 4: (4,)}


def _wage(
    batch: PublishedWageCandidates,
    sources: SourceRegistry,
    label: str,
    expected: str,
    clause: str,
) -> PublishedWageCandidate:
    """Check one unique classification in the held October 2026 tables."""
    batch = PublishedWageCandidates.model_validate_json(batch.model_dump_json())
    batch.check_sources(sources)
    rows = [
        row
        for row in batch.records
        if row.source_id == HEALTH_AWARD_ID and row.classification == label
    ]
    if len(rows) != 1:
        msg = f"Expected one matching clause {clause} wage row"
        raise ValueError(msg)
    row = rows[0]
    if (
        row.candidate_id != expected
        or row.source_sha256 != HEALTH_AWARD_SHA256
        or row.trigger_on != date(2026, 10, 1)
        or row.date_basis != "first_full_pay_period"
        or set(row.amounts_aud) != {"hour", "week"}
    ):
        msg = f"Check clause {clause} row, October 2026 edition and wage units"
        raise ValueError(msg)
    return row


class HealthProfessionalLevelOne(QuoteModel):
    """Record the applicable Schedule B level and experience in this profession."""

    applicable_aqf: int = Field(ge=5, le=9)
    completed_level_one_years: int = Field(ge=0)
    classified_on_30_september_2026: bool
    evidence: str

    def select_wage(
        self,
        batch: PublishedWageCandidates,
        sources: SourceRegistry,
    ) -> PublishedWageCandidate:
        """Select one candidate before the payroll boundary and price reviews."""
        review = HealthProfessionalLevelOne.model_validate(dict(self))
        if review.classified_on_30_september_2026:
            msg = "Review translation and retained minimum under Schedule J.4"
            raise ValueError(msg)
        band = bisect_right((1, 3, 6), review.completed_level_one_years)
        label = f"AQF Level {review.applicable_aqf}—{_BANDS[band]}"
        return _wage(batch, sources, label, _LEVEL_ONE[label], "17.1")


class HealthProfessionalTransition(QuoteModel):
    """One reviewed September classification and its explicitly translated grade."""

    previous_level: int = Field(ge=1, le=4)
    previous_pay_point: int = Field(ge=1)
    translated_classification: str
    employment_type: Literal["full_time", "part_time", "casual"]
    continuing_annualised_arrangement: bool
    evidence: str
    reviewed_on: date
    translated_start: ReviewedWageStart
    retained_start: ReviewedWageStart
    period: tuple[date, date]
    known_from: date
    unit: Literal["hour", "week"]

    @model_validator(mode="after")
    def valid_translation(self) -> Self:
        """Limit destinations to the reviewed group without inferring a role."""
        if self.previous_pay_point not in _PREVIOUS_POINTS[self.previous_level]:
            msg = "No J.4.3 minimum for this previous level and pay point"
            raise ValueError(msg)
        if self.translated_classification not in _TRANSLATIONS[self.previous_level]:
            msg = "Unsupported J.4 translation for this previous level"
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def comparable_minima(self) -> Self:
        """Require one eligible basis, payable period and knowledge date."""
        if self.continuing_annualised_arrangement:
            msg = "Review the continuing annualised arrangement under J.4.4"
            raise ValueError(msg)
        if self.unit == "week" and self.employment_type != "full_time":
            msg = "The weekly comparison requires full-time employment"
            raise ValueError(msg)
        if self.reviewed_on > self.known_from:
            msg = "Classification review exceeds the knowledge date"
            raise ValueError(msg)
        if self.period[0] >= self.period[1]:
            msg = "A nonempty comparison period is required"
            raise ValueError(msg)
        if self.translated_start.effective_on != self.retained_start.effective_on:
            msg = "Both minima must start at the same payroll boundary"
            raise ValueError(msg)

        return self

    def compare(
        self,
        current: PublishedWageCandidates,
        retained: PublishedWageCandidates,
        sources: SourceRegistry,
    ) -> HealthMinimumComparison:
        """Compare two printed minima before loading, proration or acceptance."""
        review = HealthProfessionalTransition.model_validate(dict(self))
        target = _TRANSLATIONS[review.previous_level][review.translated_classification]
        sources = SourceRegistry.model_validate(sources.model_dump())
        level, point = review.previous_level, review.previous_pay_point
        translated = _wage(
            current,
            sources,
            review.translated_classification,
            target,
            "17",
        )
        floor = _wage(
            retained,
            sources,
            f"J.4.3 Level {level} pay point {point}",
            f"ma000027-j4-3-{level}-{point}-20261001",
            "J.4.3",
        )
        source = next(s for s in sources.records if s.source_id == HEALTH_AWARD_ID)
        source.require_published_by(review.known_from).require_retrieved_by(
            review.known_from,
        )

        def minimum(row: PublishedWageCandidate, start: ReviewedWageStart) -> UnitQuote:
            return published_wage_quote(
                row,
                review.unit,
                component=f"ma000027-minimum-{review.unit}ly",
                period=review.period,
                known_from=review.known_from,
                pay_period_review=start,
            )

        return HealthMinimumComparison(
            review,
            minimum(translated, review.translated_start),
            minimum(floor, review.retained_start),
        )


@dataclass(frozen=True)
class HealthMinimumComparison:
    """Keep both candidate prices and select the translated row on a tie."""

    review: HealthProfessionalTransition
    translated: UnitQuote
    retained: UnitQuote

    @property
    def tied(self) -> bool:
        """Identify both winning candidates without adding their amounts."""
        return self.translated.amount == self.retained.amount

    @property
    def selected(self) -> UnitQuote:
        """Return one unaccepted minimum in the requested unit."""
        return (
            self.retained
            if self.retained.amount > self.translated.amount
            else self.translated
        )


class HealthCycleHours(QuoteModel):
    """Acknowledged totals for one complete pay period or roster cycle."""

    record_id: str
    cycle: Literal["pay_period", "roster_cycle"]
    arrangement_id: str
    starts_on: date
    ends_before: date
    penalty_hours: NonnegativeQuantity
    overtime_hours: NonnegativeQuantity
    acknowledged: bool
    records_complete: bool


class HealthAnnualisedLimits(QuoteModel):
    """Independent limits from one reviewed MA000027 written agreement."""

    arrangement_id: str
    commenced_on: date
    ends_before: date | None
    employment_type: Literal["full_time"]
    classification: Literal[
        "support_8",
        "support_9",
        "professional_2",
        "professional_3",
        "professional_4",
        "previous_professional_2",
    ]
    previous_level_two_on: date | None
    written_agreement_reviewed: bool
    cycle: Literal["pay_period", "roster_cycle"]
    penalty_hours: NonnegativeQuantity
    overtime_hours: NonnegativeQuantity
    basis: str

    @model_validator(mode="after")
    def reviewed_scope(self) -> Self:
        """Keep the J.4.4 route separate from current classification evidence."""
        if not self.written_agreement_reviewed:
            msg = "Require a reviewed written annualised agreement"
            raise ValueError(msg)
        if self.ends_before is not None and self.ends_before <= self.commenced_on:
            msg = "Require a nonempty agreement term"
            raise ValueError(msg)
        prior = self.previous_level_two_on
        if (self.classification == "previous_professional_2") != (
            prior is not None
        ) or (prior is not None and max(self.commenced_on, prior) > date(2026, 9, 30)):
            msg = "Check the continuing Level 2 arrangement by 30 September 2026"
            raise ValueError(msg)
        return self

    def check(
        self,
        records: tuple[HealthCycleHours, ...],
        sources: SourceRegistry,
        *,
        as_known_on: date,
    ) -> tuple[HealthCycleExcess, ...]:
        """Keep excess hours separate for upstream pricing, without netting."""
        limits = HealthAnnualisedLimits.model_validate(dict(self))
        sources = SourceRegistry.model_validate(sources.model_dump())
        source = next(
            (s for s in sources.records if s.source_id == HEALTH_AWARD_ID),
            None,
        )
        if (
            source is None
            or source.sha256 != HEALTH_AWARD_SHA256
            or source.holding != "held"
            or source.applicability in {"not_applicable", "conflicting"}
        ):
            msg = "Require the held MA000027 edition for the cycle check"
            raise ValueError(msg)
        source.require_published_by(as_known_on).require_retrieved_by(as_known_on)
        rows = tuple(HealthCycleHours.model_validate(dict(r)) for r in records)
        if not rows or len({row.record_id.strip() for row in rows}) != len(rows):
            msg = "Require distinct cycle records"
            raise ValueError(msg)
        result: list[HealthCycleExcess] = []
        for row in rows:
            if (
                row.arrangement_id != limits.arrangement_id
                or row.cycle != limits.cycle
                or row.starts_on < limits.commenced_on
                or (
                    limits.ends_before is not None
                    and row.ends_before > limits.ends_before
                )
                or (
                    limits.previous_level_two_on is not None
                    and row.starts_on < date(2026, 10, 1)
                )
            ):
                msg = "Cycle outside the reviewed agreement or transition"
                raise ValueError(msg)
            if not row.acknowledged or not row.records_complete:
                msg = "Require complete acknowledged time and unpaid break records"
                raise ValueError(msg)
            if row.ends_before <= row.starts_on or (
                result and result[-1].record.ends_before != row.starts_on
            ):
                msg = "Require consecutive nonempty cycles in date order"
                raise ValueError(msg)
            if row.ends_before - timedelta(days=1) > as_known_on:
                msg = "Cycle exceeds the knowledge date"
                raise ValueError(msg)
            result.append(
                HealthCycleExcess(
                    limits,
                    row,
                    as_known_on,
                    source.source_id,
                    source.sha256,
                ),
            )
        return tuple(result)


@dataclass(frozen=True)
class HealthCycleExcess:
    """Hours outside the annualised arrangement. No amount or payment is inferred."""

    limits: HealthAnnualisedLimits
    record: HealthCycleHours
    as_known_on: date
    source_id: str
    source_sha256: str

    @property
    def penalty_excess(self) -> Fraction:
        """Ordinary hours attracting penalty rates above the agreed limit."""
        return max(
            Fraction(0),
            Fraction(self.record.penalty_hours) - Fraction(self.limits.penalty_hours),
        )

    @property
    def overtime_excess(self) -> Fraction:
        """Overtime hours above their own independent limit."""
        return max(
            Fraction(0),
            Fraction(self.record.overtime_hours) - Fraction(self.limits.overtime_hours),
        )
