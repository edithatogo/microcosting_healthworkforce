# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise the calendar hypothesis with synthetic source bytes and salary columns."""

import json
from datetime import date
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce import sa_salary_year
from microcosting_healthworkforce.condition_candidates import PublishedWageCandidate
from microcosting_healthworkforce.workbook_salaries import (
    SalaryComparison,
    SalaryEndpoint,
    SalaryRow,
)
from tests.checks import assert_that

_ROOT = Path(__file__).resolve().parents[1]
_BOOK = _ROOT / "data" / "Labour Model - v3, 20240328.xlsx"


def test_fractional_change() -> None:
    """The nominal rate is three dollars per day here, with one final rounding."""
    for trigger, days in [(date(2022, 8, 1), 334), (date(2023, 4, 14), 78)]:
        value, mix = sa_salary_year.compare_year(
            Fraction(73000),
            Fraction(74085),
            trigger,
        )
        assert_that(value == 73000 + 3 * days)
        assert_that(mix == round(Fraction(73000) + Fraction(1085 * days, 365)))
    for trigger in [date(2022, 6, 30), date(2023, 7, 1)]:
        with pytest.raises(ValueError, match="financial year"):
            sa_salary_year.compare_year(Fraction(73000), Fraction(74085), trigger)


def _row(label: str, trigger: str, held: str, target: str) -> SalaryRow:
    def wage(key: str) -> SalaryComparison:
        return SalaryComparison(
            key,
            "Example",
            label,
            sha256(label.encode()).hexdigest(),
            "Synthetic table",
            trigger,
            "first_full_pay_period",
            "year",
            held,
            held,
            "0.00",
        )

    lower = SalaryEndpoint("V" + label, target, wage(label + "a"), (wage(label + "b"),))
    upper = SalaryEndpoint("X" + label, target, wage(label + "c"), ())
    return SalaryRow("SA", "Example", lower, upper, (label,), "Verify appointment")


def test_private_replay(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Check both schedules, conflicting alternatives and exact input binding."""
    rows = {
        "a": _row("a", "2022-08-01", "74094", "74002"),
        "b": _row("b", "2022-04-14", "73000", "73234"),
    }

    def synthetic_rows(*_: object) -> dict[str, SalaryRow]:
        return rows

    monkeypatch.setattr(sa_salary_year, "review_salaries", synthetic_rows)
    adjacent = tmp_path / "amounts.json"
    values = {
        "aa": 73000,
        "ab": 72500,
        "ac": 73000,
        "ba": 74094,
        "bb": 73900,
        "bc": 74094,
    }
    raw = json.dumps(values, sort_keys=True, separators=(",", ":")).encode()
    monkeypatch.setattr(sa_salary_year, "_ADJACENT", sha256(raw).hexdigest())
    output = tmp_path / "out.json"
    salaried = tmp_path / "salary"
    medical = tmp_path / "medical"
    args = [
        "--workbook",
        str(_BOOK),
        "--root",
        str(_ROOT),
        "--salaried",
        str(salaried),
        "--medical",
        str(medical),
        "--adjacent",
        str(adjacent),
        "--output",
        str(output),
    ]
    salaried.write_bytes(b"a")
    medical.write_bytes(b"incorrect")
    adjacent.write_text("{}")
    with pytest.raises(ValueError, match="adjacent"):
        sa_salary_year.main(args)
    adjacent.write_text(json.dumps(values, indent=2))
    with pytest.raises(ValueError, match="source edition"):
        sa_salary_year.main(args)
    assert_that(not output.exists())
    medical.write_bytes(b"b")
    sa_salary_year.main(args)
    content = output.read_bytes()
    doc = TypeAdapter(dict[str, JsonValue]).validate_json(content)
    items = TypeAdapter(list[dict[str, JsonValue]]).validate_python(doc["comparisons"])
    assert_that(doc["status"] == "calendar_hypothesis_only")
    assert_that([item["days"] for item in items] == [334] * 3 + [78] * 3)
    assert_that(
        [item["nominal_match"] for item in items]
        == [True, False, True, True, True, True],
    )
    assert_that([item["selected"] for item in items] == [True, False, True] * 2)
    assert_that(items[0]["printed_mix_match"] is False)
    with pytest.raises(FileExistsError):
        sa_salary_year.main(args)
    assert_that(output.read_bytes() == content)


def test_adjacent_wages() -> None:
    """Join exact schedule identities and retain whole-dollar amounts."""
    august = _row("a", "2022-08-01", "74094", "74002").lower.selected
    april = _row("b", "2022-04-14", "73000", "73234").upper.selected
    earlier = PublishedWageCandidate(
        candidate_id="earlier",
        classification=august.classification,
        source_id="a",
        source_sha256=august.source_sha256,
        citation="Synthetic example",
        trigger_on=date(2021, 8, 1),
        date_basis="first_full_pay_period",
        amounts_aud={"year": "73000.00"},
    )
    later = earlier.model_copy(
        update={
            "candidate_id": "later",
            "source_id": "b",
            "source_sha256": april.source_sha256,
            "trigger_on": date(2023, 4, 14),
            "amounts_aud": {"year": "74094"},
        },
    )
    wages = [august, april]
    assert_that(
        sa_salary_year.adjacent_amounts(wages, [later, earlier])
        == {"aa": 73000, "bc": 74094},
    )
    with pytest.raises(ValueError, match="exactly one"):
        sa_salary_year.adjacent_amounts(wages, [later, earlier, earlier])
    for invalid in (
        earlier.model_copy(update={"classification": "Other"}),
        earlier.model_copy(update={"source_sha256": april.source_sha256}),
        earlier.model_copy(update={"source_id": "b"}),
        earlier.model_copy(update={"date_basis": "calendar"}),
        earlier.model_copy(update={"trigger_on": date(2021, 8, 2)}),
        earlier.model_copy(update={"amounts_aud": {"week": "73000"}}),
        earlier.model_copy(update={"amounts_aud": {"year": "73000.01"}}),
    ):
        with pytest.raises(ValueError, match="adjacent"):
            sa_salary_year.adjacent_amounts(wages, [invalid, later])
