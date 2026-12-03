# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify the reviewed SA procedural recall item calculation."""

from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.sa_medicare_recall import (
    SaMedicareItem,
    SaMedicareRecallRequest,
    price_sa_medicare_recall,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import SaMedicareRecallRun, main
from tests.checks import assert_that
from tests.test_source_registry import source
from tests.test_unit_quotes import quote
from tests.test_unit_quotes_cli import inputs

_AGREEMENT_HASH = "13912dc0b0198c72e8a91420ca058abac4dd547a608b220b0417ecea65b8c530"
_AGREEMENT_ID = "fictional-sa-medical-agreement-scope"
_ARGUMENT_ERROR = 2


def _release() -> UnitQuoteRelease:
    scope = {
        "jurisdiction": "SA",
        "effective_from": date(2022, 2, 2),
        "verified_through": date(2023, 1, 1),
    }
    return UnitQuoteRelease(
        release_id="fictional-sa-medicare-items",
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
        quotes=tuple(
            quote(
                quote_id=f"item-{number}",
                component=f"fictional-item-{number}",
                unit="item",
                amount=Decimal(amount),
                starts_on=date(2022, 2, 2),
                ends_on=date(2023, 1, 1),
                known_from=date(2022, 2, 2),
            )
            for number, amount in enumerate(("100", "80", "60"), start=1)
        ),
    )


def _request() -> SaMedicareRecallRequest:
    return SaMedicareRecallRequest(
        agreement_source_id=_AGREEMENT_ID,
        recall_id="fictional-recall",
        valued_on=date(2022, 5, 1),
        evidence_known_on=date(2022, 5, 1),
        immediate_call_verified=True,
        recall_authorised=True,
        medicare_election_verified=True,
        items_and_order_verified=True,
        items=tuple(
            SaMedicareItem(item_id=f"fictional-{number}", quote_id=f"item-{number}")
            for number in range(1, 4)
        ),
        quantity_kind="analyst_assumption",
        basis="Fictional reviewed procedural items and ordering",
    )


def test_cli_retains_one_actual_item_per_quote_and_exact_item_terms(
    tmp_path: Path,
) -> None:
    """The first item receives 130%; the next two receive 97.5% each."""
    request = _request().model_dump_json()
    argv, output = inputs(tmp_path, request, _release())
    assert_that(main(argv) == 0)
    run = TypeAdapter(SaMedicareRecallRun).validate_json(output.read_bytes())
    result = run.result
    assert_that(run.request_sha256 == sha256(request.encode()).hexdigest())
    assert_that(result.agreement.sha256 == _AGREEMENT_HASH)
    assert_that(result.request.items == _request().items)
    assert_that(
        tuple(row.quantity.quantity for row in result.base_prices.rows) == (1, 1, 1),
    )
    assert_that(
        result.item_factors == (Fraction(13, 10), Fraction(39, 40), Fraction(39, 40)),
    )
    assert_that(result.item_amounts == (Fraction(130), Fraction(78), Fraction(117, 2)))
    assert_that(result.item_terms_total == Fraction(533, 2))


def test_documented_fictional_example_is_runnable(tmp_path: Path) -> None:
    """Verify the fictional source bytes and the documented installed contract."""
    examples = Path("examples/unit_quotes")
    release_path = examples / "sa_medicare_release.json"
    release = UnitQuoteRelease.model_validate_json(release_path.read_bytes())
    fee_source = next(
        record
        for record in release.sources.records
        if record.source_id == "fictional-procedural-payments"
    )
    fee_source.verify_bytes(examples / "sa_medicare_fictional_rates.txt")
    output = tmp_path / "result.json"
    assert_that(
        main(
            [
                "--release",
                str(release_path),
                "--request",
                str(examples / "sa_medicare_request.json"),
                "--output",
                str(output),
            ],
        )
        == 0,
    )
    result = TypeAdapter(SaMedicareRecallRun).validate_json(output.read_bytes()).result
    assert_that(result.item_terms_total == Fraction(533, 2))


@pytest.mark.parametrize("count", [1, 2])
def test_item_order_and_shorter_reviewed_lists(count: int) -> None:
    """Position is explicit; an absent later item is not invented."""
    request = _request()
    result = price_sa_medicare_recall(
        _release(),
        request.model_copy(update={"items": request.items[:count]}),
    )
    assert_that(result.item_factors == (Fraction(13, 10), Fraction(39, 40))[:count])
    assert_that(len(result.base_prices.rows) == count)


@pytest.mark.parametrize(
    "flag",
    [
        "immediate_call_verified",
        "recall_authorised",
        "medicare_election_verified",
        "items_and_order_verified",
    ],
)
def test_unreviewed_eligibility_election_or_items_are_rejected(flag: str) -> None:
    """Do not infer designation, authorisation, election or item selection."""
    with pytest.raises(ValueError, match="reviewed"):
        price_sa_medicare_recall(
            _release(),
            _request().model_copy(update={flag: False}),
        )


def test_unknown_extra_and_invalid_nested_items_fail_closed(tmp_path: Path) -> None:
    """Reject missing, excess, duplicated or invalid copied item identities."""
    request = _request()
    for items in (
        (),
        (*request.items, request.items[0]),
        (request.items[0], request.items[0]),
    ):
        with pytest.raises(ValueError, match=r"at least 1|at most 3|unique"):
            price_sa_medicare_recall(
                _release(),
                request.model_copy(update={"items": items}),
            )
    copied = request.items[0].model_copy(update={"quote_id": ""})
    with pytest.raises(ValueError, match="Quote fields must not be blank"):
        price_sa_medicare_recall(
            _release(),
            request.model_copy(update={"items": (copied,)}),
        )
    with pytest.raises(ValueError, match="valid tuple"):
        price_sa_medicare_recall(_release(), request.model_copy(update={"items": None}))
    unknown_item = request.items[0].model_copy(update={"quote_id": "unknown"})
    unknown = request.model_copy(update={"items": (unknown_item,)})
    argv, output = inputs(tmp_path, unknown.model_dump_json(), _release())
    with pytest.raises(SystemExit) as error:
        main(argv)
    assert_that(error.value.code == _ARGUMENT_ERROR and not output.exists())


def test_source_and_knowledge_boundaries_are_not_inferred() -> None:
    """The agreement, item quote and evidence must cover the reviewed date."""
    request = _request()
    with pytest.raises(ValueError, match="held 2022"):
        price_sa_medicare_recall(
            _release(),
            request.model_copy(update={"agreement_source_id": "synthetic-award-1"}),
        )
    with pytest.raises(ValueError, match="knowledge"):
        price_sa_medicare_recall(
            _release(),
            request.model_copy(update={"evidence_known_on": date(2027, 1, 1)}),
        )
    with pytest.raises(ValueError, match="source coverage"):
        price_sa_medicare_recall(
            _release(),
            request.model_copy(update={"valued_on": date(2023, 1, 1)}),
        )
    with pytest.raises(ValueError, match="predates"):
        price_sa_medicare_recall(
            _release(),
            request.model_copy(
                update={
                    "quantity_kind": "observed_use",
                    "evidence_known_on": date(2022, 4, 30),
                },
            ),
        )
