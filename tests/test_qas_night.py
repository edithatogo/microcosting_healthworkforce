# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check standalone QAS clause 26.2 against the held Increment 5 reference."""

from datetime import UTC, datetime, timedelta
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.qas_ordinary import (
    QasNightRequest,
    QasNightShift,
    price_qas_night_coverage,
)
from microcosting_healthworkforce.started_units import TimedExposure
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import QasNightRun, main
from tests.checks import assert_that
from tests.test_unit_quotes_cli import inputs

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "dapane"
_START = datetime(2026, 9, 12, 10, tzinfo=UTC)  # 20:00 in Brisbane.


def _release() -> UnitQuoteRelease:
    return UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / "qas-night-reference-release.json").read_bytes(),
    )


def _request(*shifts: QasNightShift) -> QasNightRequest:
    return QasNightRequest(
        mode="qas_night_coverage",
        review="complete_rosters_and_ordinary_work",
        pattern="part_time",
        basis="Fictional reviewed shifts",
        quote_id=_release().quotes[0].quote_id,
        shifts=shifts,
    )


def _shift(start: datetime = _START, minutes: int = 480) -> QasNightShift:
    end = start + timedelta(minutes=minutes)
    worked = TimedExposure(starts_at=start, ends_at=end)
    return QasNightShift(starts_at=start, ends_at=end, ordinary_worked=(worked,))


def test_cli_example_uses_one_standalone_increment_five_amount(
    tmp_path: Path,
) -> None:
    """Combine ordinary fragments per shift and never pool across shifts."""
    raw = (_EXAMPLES / "qas-night-request.json").read_bytes()
    args, output = inputs(tmp_path, raw.decode(), _release())
    assert_that(main(args) == 0)
    run = TypeAdapter(QasNightRun).validate_json(output.read_bytes())
    assert_that(run.request_sha256 == sha256(raw).hexdigest())
    assert_that(
        run.result
        == price_qas_night_coverage(
            _release(),
            QasNightRequest.model_validate_json(raw),
        ),
    )
    first, second = run.result.shifts
    assert_that(first.worked_hours == Fraction(17, 2))
    assert_that(second.worked_hours == Fraction(239, 60))
    assert_that([first.paid_hours, second.paid_hours] == [8, 0])
    assert_that([r.cost for r in run.result.ledger.rows] == [Fraction(3941, 190), 0])
    assert_that(run.result.ledger.total == Fraction(3941, 190))


@pytest.mark.parametrize(
    ("minutes", "paid"),
    [(240, 0), (241, 4), (720, 12), (721, 0)],
)
def test_local_rostered_finish(minutes: int, paid: int) -> None:
    """Use the following Brisbane day, strictly after midnight through 08:00."""
    result = price_qas_night_coverage(_release(), _request(_shift(minutes=minutes)))
    assert_that(result.shifts[0].paid_hours == paid)
    assert_that(result.ledger.total == Fraction(3941 * paid, 1520))


def test_actual_finish_does_not_reclassify_or_pay_an_absence() -> None:
    """The four hours can end at midnight on an eligible roster."""
    roster = _shift()
    partial = _shift(minutes=240)
    worked = roster.model_copy(update={"ordinary_worked": partial.ordinary_worked})
    absent = _shift(_START + timedelta(days=1)).model_copy(
        update={"ordinary_worked": ()},
    )
    result = price_qas_night_coverage(_release(), _request(worked, absent))
    assert_that([s.paid_hours for s in result.shifts] == [4, 0])


def test_night_coverage_rejects_wrong_increment() -> None:
    """A valid ordinary wage cannot substitute for the allowance benchmark."""
    other = UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / "qas-acp-qualified-release.json").read_bytes(),
    )
    request = _request(_shift()).model_copy(
        update={"quote_id": other.quotes[0].quote_id},
    )
    with pytest.raises(ValueError, match="Increment 5"):
        price_qas_night_coverage(other, request)


def test_night_coverage_rejects_duplicate_or_uncontained_work() -> None:
    """Require a single coherent timeline before evaluating thresholds."""
    shift = _shift()
    for work in (
        shift.ordinary_worked * 2,
        _shift(_START - timedelta(minutes=1)).ordinary_worked,
        _shift(minutes=481).ordinary_worked,
    ):
        invalid = shift.model_copy(update={"ordinary_worked": work})
        with pytest.raises(ValueError, match="ordinary work"):
            price_qas_night_coverage(_release(), _request(invalid))
    with pytest.raises(ValueError, match="rosters"):
        price_qas_night_coverage(_release(), _request(shift, shift))


def test_night_coverage_requires_whole_shift_in_window() -> None:
    """Reject a roster outside the reference even with no work after expiry."""
    shift = _shift(datetime(2026, 12, 1, 10, tzinfo=UTC))
    with pytest.raises(ValueError, match="reference"):
        price_qas_night_coverage(_release(), _request(shift))
