# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check fictional qualified ACP rosters against the September 2026 reference."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.qas_ordinary import (
    Pattern,
    QasEngagement,
    QasFortnight,
    QasOrdinaryRequest,
    price_qas_ordinary,
)
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import QasOrdinaryRun, main
from tests.checks import assert_that
from tests.test_unit_quotes_cli import inputs

_ROOT = Path(__file__).resolve().parents[1]
_START = date(2026, 9, 7)
_RATE = Fraction(3582, 76)


def _release() -> UnitQuoteRelease:
    path = _ROOT / "examples/dapane/qas-acp-qualified-release.json"
    return UnitQuoteRelease.model_validate_json(path.read_bytes())


def _shift(day: int, minutes: int = 480, *, holiday: bool = False) -> QasEngagement:
    start = datetime(2026, 9, 6, 22, tzinfo=UTC) + timedelta(days=day)
    return QasEngagement(
        starts_at=start,
        ends_at=start + timedelta(minutes=minutes),
        public_holiday=holiday,
    )


def _request(*periods: QasFortnight) -> QasOrdinaryRequest:
    return QasOrdinaryRequest(
        mode="qas_ordinary",
        quote_id=_release().quotes[0].quote_id,
        basis="Fictional single appointment with separately reviewed ordinary hours.",
        review="complete_day_rosters_no_aggregation",
        periods=periods,
    )


def test_two_full_time_rosters(tmp_path: Path) -> None:
    """Equal fortnight pay, with four hours banked only on the 40-hour pattern."""
    weekdays = (0, 1, 2, 3, 4, 7, 8, 9, 10, 11)
    first = QasFortnight(
        starts_on=_START,
        pattern="full_time_40",
        engagements=tuple(_shift(day) for day in weekdays),
    )
    second = QasFortnight(
        starts_on=_START + timedelta(weeks=2),
        pattern="requested_38",
        engagements=tuple(_shift(day + 14, 456) for day in weekdays),
    )
    request = _request(first, second)
    result = price_qas_ordinary(_release(), request)
    assert_that([p.worked_hours for p in result.periods] == [80, 76])
    assert_that([p.paid_hours for p in result.periods] == [76, 76])
    assert_that([p.accrued_hours for p in result.periods] == [4, 0])
    assert_that([row.cost for row in result.ledger.rows] == [3582, 3582])
    raw = request.model_dump_json()
    args, output = inputs(tmp_path, raw, _release())
    assert_that(main(args) == 0)
    run = TypeAdapter(QasOrdinaryRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(raw.encode()).hexdigest())
    assert_that(run.result == result)


def _period(*shifts: QasEngagement, pattern: Pattern = "casual") -> QasFortnight:
    return QasFortnight(starts_on=_START, pattern=pattern, engagements=shifts)


def test_casual_penalty_bases() -> None:
    """Each call stands alone, Saturday compounds and Sunday replaces."""
    morning = _shift(0, 30)
    afternoon = QasEngagement(
        starts_at=morning.starts_at + timedelta(hours=6),
        ends_at=morning.starts_at + timedelta(hours=7),
        public_holiday=False,
    )
    period = _period(
        morning,
        afternoon,
        _shift(5, 180),
        _shift(6, 150),
    )
    result = price_qas_ordinary(_release(), _request(period))
    row = result.periods[0]
    assert_that(row.worked_hours == Fraction(7))
    assert_that(row.paid_hours == Fraction(19, 2))
    assert_that(row.accrued_hours == 0)
    assert_that(row.loading_equivalent_hours == Fraction(7, 4))
    assert_that(row.penalty_equivalent_hours == Fraction(35, 8))
    assert_that(result.ledger.total == _RATE * (5 + Fraction(45, 8) + 5))


def test_part_time_elected_hours() -> None:
    """The written election can reach 76 without accruing or paying twice."""
    regular = tuple(_shift(day) for day in (0, 1, 2, 3, 4, 7, 8, 9, 10))
    election = _shift(11, 240).model_copy(update={"written_additional": True})
    result = price_qas_ordinary(
        _release(),
        _request(
            _period(*regular, election, pattern="part_time"),
        ),
    )
    row = result.periods[0]
    assert_that((row.additional_hours, row.paid_hours) == (4, 76))
    assert_that(row.accrued_hours == 0 and result.ledger.total == _RATE * 76)
    with pytest.raises(ValueError, match="regular and additional"):
        price_qas_ordinary(
            _release(),
            _request(
                _period(*regular, _shift(11, 240), pattern="part_time"),
            ),
        )


@pytest.mark.parametrize(
    ("period", "message"),
    [
        (_period(_shift(0), pattern="requested_38"), "full-time roster"),
        (_period(_shift(1, 90), pattern="part_time"), "ordinary weekdays"),
        (_period(_shift(6), pattern="part_time"), "ordinary weekdays"),
        (_period(_shift(0, holiday=True), pattern="part_time"), "Public holiday"),
        (_period(_shift(0), _shift(0)), "positive gap"),
        (_period(_shift(-1)), "Brisbane daytime"),
        (_period(_shift(14)), "Brisbane daytime"),
        (_period(_shift(0, 601)), "Brisbane daytime"),
        (
            _period(_shift(0).model_copy(update={"written_additional": True})),
            "election",
        ),
        (_period(*(_shift(day) for day in range(10))), "regular and additional"),
        (_period(_shift(5, 60, holiday=True)), "Public holiday"),
    ],
)
def test_unsupported_rosters(period: QasFortnight, message: str) -> None:
    """No silent extrapolation to shifts, overtime or incompatible assumptions."""
    with pytest.raises(ValueError, match=message):
        price_qas_ordinary(_release(), _request(period))


def test_period_sequence() -> None:
    """Apply exclusive horizons to the whole period and keep appointments apart."""
    first = _period(_shift(0))
    late = first.model_copy(update={"starts_on": date(2026, 11, 19)})
    second = QasFortnight(
        starts_on=_START + timedelta(weeks=2),
        pattern="part_time",
        engagements=(_shift(14),),
    )
    for periods, message in (
        ((first, first), "disjoint"),
        ((late,), "Whole fortnight"),
        ((first, second), "employment bases"),
    ):
        with pytest.raises(ValueError, match=message):
            price_qas_ordinary(_release(), _request(*periods))


def test_reject_foreign_references_and_modified_rates(tmp_path: Path) -> None:
    """Recheck copied objects and fail before CLI output for the annual quote."""
    release = _release()
    request = _request(_period(_shift(0)))
    wrong = release.quotes[0].model_copy(update={"amount": Decimal(3583)})
    for other in (
        release.model_copy(update={"quotes": (wrong,)}),
        release.model_copy(update={"currency": "USD"}),
    ):
        with pytest.raises(ValueError, match="fortnight reference"):
            price_qas_ordinary(other, request)
    annual = request.model_copy(update={"quote_id": release.quotes[1].quote_id})
    args, output = inputs(tmp_path, annual.model_dump_json(), release)
    with pytest.raises(SystemExit):
        main(args)
    assert_that(not output.exists())


def test_packaged_example_and_editions() -> None:
    """Match the example to published instrument digests and exact pay."""
    raw = (_ROOT / "examples/dapane/qas-acp-ordinary-request.json").read_bytes()
    request = QasOrdinaryRequest.model_validate_json(raw)
    result = price_qas_ordinary(_release(), request)
    sources = SourceRegistry.model_validate_json(
        (_ROOT / "conductor/reviews/workforce-qas-instruments.json").read_bytes(),
    )
    digests = {source.source_id: source.sha256 for source in sources.records}
    assert_that(result.agreement_sha256 == digests["qas-2025-certified-agreement"])
    assert_that(result.award_sha256 == digests["qas-2016-award-20260901-reprint"])
    assert_that(result.ledger.total == _RATE * Fraction(97, 8))


def test_exact_last_fortnight_and_fractional_minute() -> None:
    """The last included day and a nonterminating unit fraction stay exact."""
    shift = _shift(85, 125)
    period = QasFortnight(
        starts_on=date(2026, 11, 18),
        pattern="part_time",
        engagements=(shift,),
    )
    result = price_qas_ordinary(_release(), _request(period))
    assert_that(result.ledger.total == _RATE * Fraction(25, 12))
    assert_that(result.periods[0].ends_on == date(2026, 12, 2))
