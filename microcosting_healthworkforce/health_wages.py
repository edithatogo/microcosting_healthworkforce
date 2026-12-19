# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reviewed wage selection under MA000027 clause 17.1."""

from bisect import bisect_right
from datetime import date

from pydantic import Field

from microcosting_healthworkforce.condition_candidates import (
    PublishedWageCandidate,
    PublishedWageCandidates,
)
from microcosting_healthworkforce.health_overtime import (
    HEALTH_AWARD_ID,
    HEALTH_AWARD_SHA256,
)
from microcosting_healthworkforce.unit_quotes import QuoteModel
lazy from microcosting_healthworkforce.source_registry import SourceRegistry

_BANDS = ("1st year", "2nd \u2013 3rd year", "4th \u2013 6th year", "7th year+")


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
        batch = PublishedWageCandidates.model_validate_json(batch.model_dump_json())
        batch.check_sources(sources)
        band = bisect_right((1, 3, 6), review.completed_level_one_years)
        clause = "abcde"[review.applicable_aqf - 5]
        expected = f"ma000027-17-1{clause}-{band + 1:02d}-20261001"
        label = f"AQF Level {review.applicable_aqf}—{_BANDS[band]}"
        rows = [
            row
            for row in batch.records
            if row.source_id == HEALTH_AWARD_ID and row.classification == label
        ]
        if len(rows) != 1:
            msg = "Expected one matching clause 17.1 wage row"
            raise ValueError(msg)
        row = rows[0]
        if (
            row.candidate_id != expected
            or row.source_sha256 != HEALTH_AWARD_SHA256
            or row.trigger_on != date(2026, 10, 1)
            or row.date_basis != "first_full_pay_period"
            or set(row.amounts_aud) != {"hour", "week"}
        ):
            msg = (
                "Expected the October 2026 clause 17.1 row, held edition and wage units"
            )
            raise ValueError(msg)
        return row
