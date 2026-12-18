# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check the NT Schedule 3 dental assistant rules with fictional evidence."""

from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.nt_dental import (
    NTDentalCase,
    NTDentalRequest,
    price_nt_dental,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import NTDentalRun, main
from tests.checks import assert_that
from tests.test_unit_quotes import quote
from tests.test_unit_quotes_cli import inputs

_START = date(2026, 8, 13)
_KNOWN = date(2026, 12, 1)
_SOURCE = "nt-general-2025-2029-schedule-11"
_ROLE = "Dental Assistant T1"


def dental_rates() -> UnitQuoteRelease:
    """Build a reviewed fictional T1 release from the published schedule."""
    folder = Path(__file__).resolve().parents[1] / "conductor/reviews"
    records = SourceRegistry.model_validate_json(
        (folder / "workforce-nt-public-role-sources.json").read_bytes(),
    )
    wages = PublishedWageCandidates.model_validate_json(
        (folder / "workforce-held-public-wage-source-rates.json").read_bytes(),
    )
    agreement = next(s for s in records.records if s.source_id == _SOURCE)
    held = agreement.model_copy(
        update={
            "employers": ("Fictional Health",),
            "classifications": (_ROLE,),
            "applicability": "verified",
            "verified_through": _KNOWN,
        },
    )
    return UnitQuoteRelease(
        release_id="fictional-dental",
        currency="AUD",
        as_known_on=_KNOWN,
        jurisdiction="NT",
        employer="Fictional Health",
        classification=_ROLE,
        sources=SourceRegistry(records=(held,)),
        quotes=tuple(
            quote(
                quote_id=w.candidate_id,
                component=f"T1.{w.classification[-1]}",
                unit="year",
                amount=Decimal(w.amounts_aud["year"]),
                starts_on=_START,
                ends_on=_KNOWN,
                known_from=_KNOWN,
                source_id=w.source_id,
                source_sha256=w.source_sha256,
                citation=w.citation,
            )
            for w in wages.records
            if w.candidate_id.startswith("nt-schedule-11-t1-salary-row-")
            and w.trigger_on == date(2026, 8, 10)
        ),
    )


def dental_case(**changes: object) -> NTDentalCase:
    """Create one dated fictional service assessment."""
    return NTDentalCase.model_validate(
        {
            "quantity_id": "one",
            "valued_on": _START,
            "known_on": _KNOWN,
            "ordinary_minutes": 405,
            "quantity_kind": "analyst_assumption",
            "baseline_point": 1,
            "credential": "none",
            "recognised_years": 4,
            "post_qualification_years": 0,
            "evidence_id": "Fictional completed service review",
            "reviewed": True,
            **changes,
        },
    )


def dental_request(*cases: NTDentalCase) -> NTDentalRequest:
    """Collect the reviewed appointment and calendar evidence."""
    return NTDentalRequest(
        mode="nt_dental",
        appointment_evidence="Fictional covered NT Health Schedule 3 day worker",
        calendar_evidence="Fictional 13 August cycle and salary review",
        cases=cases,
    )


def test_point_floors_and_barrier() -> None:
    """Neither service alone nor an existing increment replaces certification."""
    cases = (
        dental_case(),
        dental_case(recognised_years=5),
        dental_case(credential="certificate", recognised_years=0),
        dental_case(credential="recognised_equivalent", post_qualification_years=1),
        dental_case(credential="certificate", post_qualification_years=2),
        dental_case(baseline_point=5),
        dental_case(baseline_point=7, credential="recognised_equivalent"),
    )
    rates = dental_rates()
    request = dental_request(
        *(c.model_copy(update={"quantity_id": str(i)}) for i, c in enumerate(cases)),
    )
    answer = price_nt_dental(rates, request)
    assert_that(
        [row.quote.component for row in answer.prices.rows]
        == ["T1.1", "T1.3", "T1.3", "T1.3", "T1.5", "T1.5", "T1.7"],
    )
    for invalid in (
        {"baseline_point": 6},
        {"post_qualification_years": 1},
        {
            "credential": "certificate",
            "recognised_years": 1,
            "post_qualification_years": 2,
        },
        {"reviewed": False},
        {"known_on": date(2026, 12, 2)},
        {"known_on": date(2026, 8, 12)},
    ):
        with pytest.raises(ValueError, match=r"review|qualification|experience|point"):
            price_nt_dental(rates, dental_request(dental_case(**invalid)))


def test_dental_cli_transition(tmp_path: Path) -> None:
    """Preserve exact day costs and evidence through a qualification change."""
    first = dental_case(recognised_years=5)
    second = dental_case(
        quantity_id="two",
        valued_on=date(2026, 8, 14),
        credential="certificate",
        post_qualification_years=2,
        recognised_years=5,
    )
    request = dental_request(first, second)
    body = request.model_dump_json()
    rates = dental_rates()
    args, path = inputs(tmp_path, body, rates)
    main(args)
    run = TypeAdapter(NTDentalRun).validate_json(path.read_bytes())
    assert_that(run.request_sha256 == sha256(body.encode()).hexdigest())
    assert_that(run.result == price_nt_dental(rates, request))
    assert_that(run.result.request == request)
    assert_that(
        run.result.prices.total == Fraction((66575 + 69309) * 12 * 405, 313 * 4410),
    )


def test_dental_requires_correct_point_date_and_edition() -> None:
    """Decline stale rates, an absent step and cross-edition substitutions."""
    rates = dental_rates()
    request = dental_request(dental_case())
    q, *other = rates.quotes
    wrong = "a" * 64
    source = rates.sources.records[0].model_copy(update={"sha256": wrong})
    for override in (
        {"quotes": tuple(other)},
        {"quotes": (q.model_copy(update={"amount": q.amount + 1}),)},
        {"quotes": (q.model_copy(update={"starts_on": date(2026, 8, 10)}),)},
        {
            "sources": SourceRegistry(records=(source,)),
            "quotes": (q.model_copy(update={"source_sha256": wrong}),),
        },
        {
            "classification": "Pharmacy Technician",
            "sources": SourceRegistry(
                records=(
                    rates.sources.records[0].model_copy(
                        update={"classifications": ("Pharmacy Technician",)},
                    ),
                ),
            ),
        },
        {"currency": "USD"},
    ):
        with pytest.raises(ValueError, match=r"salary|AUD"):
            price_nt_dental(rates.model_copy(update=override), request)
