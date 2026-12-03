# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify private-vehicle recall distances and their exact quoted costs."""

from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.sa_recall_vehicle import (
    SaDeemedRecallDistance,
    SaRecallVehicleCase,
    SaRecallVehicleRequest,
    price_sa_recall_vehicle,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import SaRecallVehicleRun, main
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote
from tests.test_unit_quotes_cli import inputs

_AGREEMENT_HASH = "13912dc0b0198c72e8a91420ca058abac4dd547a608b220b0417ecea65b8c530"
_AGREEMENT_ID = "sa-medical-agreement-for-fictional-appointment"
_ARGUMENT_ERROR = 2


def _rates() -> UnitQuoteRelease:
    scope = {
        "jurisdiction": "SA",
        "effective_from": date(2022, 2, 2),
        "verified_through": date(2023, 1, 1),
    }
    return UnitQuoteRelease(
        release_id="fictional-sa-travel",
        currency="AUD",
        as_known_on=date(2026, 2, 1),
        jurisdiction="SA",
        employer="Synthetic employer",
        classification="Synthetic grade",
        sources=SourceRegistry(
            records=(
                source(**scope),
                source(source_id=_AGREEMENT_ID, sha256=_AGREEMENT_HASH, **scope),
            ),
        ),
        quotes=(
            quote(
                quote_id="before-july",
                component="private-vehicle-km",
                unit="km",
                amount=Decimal("0.90"),
                starts_on=date(2022, 2, 2),
                ends_on=date(2022, 7, 1),
            ),
            quote(
                quote_id="from-july",
                component="private-vehicle-km",
                unit="km",
                amount=Decimal("1.10"),
                starts_on=date(2022, 7, 1),
                ends_on=date(2023, 1, 1),
            ),
        ),
    )


def _deemed() -> SaDeemedRecallDistance:
    return SaDeemedRecallDistance(
        round_trip_km=Fraction(17, 2),
        employer_notified=True,
        mutually_agreed=True,
        worker_elected=True,
        vehicle_declared=True,
        left_site_when_recalled=True,
    )


def _case() -> SaRecallVehicleCase:
    return SaRecallVehicleCase(
        case_id="fictional-recall-a",
        valued_on=date(2022, 5, 1),
        rate_quote_id="before-july",
        actual_shortest_km=Decimal(12),
        deemed=None,
        recall_eligibility_verified=True,
        private_vehicle_used=True,
        quantity_kind="analyst_assumption",
        evidence_known_on=date(2022, 5, 1),
        basis="Fictional reviewed shortest practical route",
    )


def _request(*cases: SaRecallVehicleCase) -> SaRecallVehicleRequest:
    return SaRecallVehicleRequest(
        agreement_source_id=_AGREEMENT_ID,
        cases=cases or (_case(),),
    )


def test_cli_prices_actual_and_deemed_distances_across_rate_change(
    tmp_path: Path,
) -> None:
    """Keep each decision, evidence, dated quote and exact fractional amount."""
    actual = _case()
    elected = actual.model_copy(
        update={
            "case_id": "fictional-recall-b",
            "valued_on": date(2022, 8, 1),
            "rate_quote_id": "from-july",
            "actual_shortest_km": Decimal(99),
            "deemed": _deemed(),
        },
    )
    request = _request(actual, elected).model_dump_json()
    argv, output = inputs(tmp_path, request, _rates())
    assert_that(main(argv) == 0)
    run = TypeAdapter(SaRecallVehicleRun).validate_json(output.read_bytes())
    result = run.result
    assert_that(run.request_sha256 == sha256(request.encode()).hexdigest())
    assert_that(result.agreement.sha256 == _AGREEMENT_HASH)
    assert_that(result.request.cases == (actual, elected))
    assert_that(result.distance_bases == ("actual_shortest", "deemed"))
    assert_that(
        tuple(row.quantity.quantity for row in result.prices.rows)
        == (Fraction(12), Fraction(17, 2)),
    )
    assert_that(result.prices.total == Fraction(403, 20))


def test_documented_fictional_example_is_runnable(tmp_path: Path) -> None:
    """The public example identifies its fictional rate bytes and exact output."""
    examples = Path(__file__).resolve().parents[1] / "examples" / "unit_quotes"
    release_path = examples / "sa_recall_vehicle_release.json"
    request_path = examples / "sa_recall_vehicle_request.json"
    release = UnitQuoteRelease.model_validate_json(release_path.read_bytes())
    rate_source = next(
        record
        for record in release.sources.records
        if record.source_id == "fictional-vehicle-rates"
    )
    rate_source.verify_bytes(examples / "sa_recall_vehicle_fictional_rate.txt")
    output = tmp_path / "example-result.json"
    assert_that(
        main(
            [
                "--release",
                str(release_path),
                "--request",
                str(request_path),
                "--output",
                str(output),
            ],
        )
        == 0,
    )
    result = TypeAdapter(SaRecallVehicleRun).validate_json(output.read_bytes()).result
    assert_that(result.distance_bases == ("actual_shortest", "deemed"))
    assert_that(result.prices.total == Fraction(403, 20))


@pytest.mark.parametrize(
    "missing_condition",
    [
        "employer_notified",
        "mutually_agreed",
        "worker_elected",
        "vehicle_declared",
        "left_site_when_recalled",
    ],
)
def test_unmet_deeming_condition_requires_actual_distance(
    missing_condition: str,
) -> None:
    """An inapplicable election never creates a distance or a zero claim."""
    deemed = _deemed().model_copy(update={missing_condition: False})
    case = _case().model_copy(update={"deemed": deemed})
    result = price_sa_recall_vehicle(_rates(), _request(case))
    assert_that(result.distance_bases == ("actual_shortest",))
    assert_that(result.prices.total == Fraction(54, 5))
    with pytest.raises(ValueError, match="actual shortest practical distance"):
        price_sa_recall_vehicle(
            _rates(),
            _request(case.model_copy(update={"actual_shortest_km": None})),
        )


def test_explicit_zero_and_missing_or_unverified_evidence() -> None:
    """Keep a declared zero while rejecting unknown eligibility or future evidence."""
    case = _case()
    zero = case.model_copy(update={"actual_shortest_km": Decimal(0)})
    result = price_sa_recall_vehicle(_rates(), _request(zero))
    assert_that(result.prices.total == 0 and len(result.prices.rows) == 1)
    with pytest.raises(ValueError, match="deemed"):
        SaRecallVehicleCase.model_validate(case.model_dump(exclude={"deemed"}))
    with pytest.raises(ValueError, match="reviewed recall and private vehicle"):
        price_sa_recall_vehicle(
            _rates(),
            _request(case.model_copy(update={"private_vehicle_used": False})),
        )
    with pytest.raises(ValueError, match="knowledge cutoff"):
        price_sa_recall_vehicle(
            _rates(),
            _request(case.model_copy(update={"evidence_known_on": date(2026, 2, 2)})),
        )
    with pytest.raises(ValueError, match="predates the observed journey"):
        price_sa_recall_vehicle(
            _rates(),
            _request(
                case.model_copy(
                    update={
                        "quantity_kind": "observed_use",
                        "evidence_known_on": date(2022, 4, 30),
                    },
                ),
            ),
        )


def test_rule_source_rate_and_unique_journeys_are_required() -> None:
    """A different instrument, non-km quote or duplicate cannot price the case."""
    rates = _rates()
    agreement = rates.sources.records[1].model_copy(update={"sha256": "b" * 64})
    wrong_source = rates.model_copy(
        update={
            "sources": SourceRegistry(records=(rates.sources.records[0], agreement)),
        },
    )
    with pytest.raises(ValueError, match="held 2022 SA medical agreement"):
        price_sa_recall_vehicle(wrong_source, _request())
    with pytest.raises(ValueError, match="Duplicate quantity identity"):
        price_sa_recall_vehicle(rates, _request(_case(), _case()))
    bad_quote = rates.quotes[0].model_copy(update={"unit": "hour"})
    bad_rates = rates.model_copy(update={"quotes": (bad_quote, rates.quotes[1])})
    with pytest.raises(ValueError, match="quoted denominator"):
        price_sa_recall_vehicle(bad_rates, _request())
    with pytest.raises(ValueError, match="outside the selected quote"):
        price_sa_recall_vehicle(
            rates,
            _request(_case().model_copy(update={"rate_quote_id": "from-july"})),
        )


def test_unchecked_nested_case_is_revalidated() -> None:
    """A copied request cannot bypass the nested distance evidence contract."""
    raw_case = dict(_case(), deemed={"round_trip_km": Fraction(-1)})
    unchecked = _request().model_copy(update={"cases": (raw_case,)})
    with pytest.raises(ValueError, match="round_trip_km"):
        price_sa_recall_vehicle(_rates(), unchecked)


def test_cli_rejects_missing_actual_distance_without_creating_output(
    tmp_path: Path,
) -> None:
    """A failed source-specific decision cannot leave an apparently paid receipt."""
    invalid = _case().model_copy(update={"actual_shortest_km": None})
    argv, output = inputs(tmp_path, _request(invalid).model_dump_json(), _rates())
    with pytest.raises(SystemExit) as error:
        main(argv)
    assert_that(error.value.code == _ARGUMENT_ERROR)
    assert_that(not output.exists())
