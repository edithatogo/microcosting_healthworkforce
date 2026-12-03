# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exact conditional wage increases with capped, retrospective uplifts."""

import json
from decimal import localcontext
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import ValidationError

from microcosting_healthworkforce.wage_increases import (
    WageIncreaseScenario,
    calculate_wage_increases,
    main,
)
from tests.checks import assert_that

SCENARIO = b"""{
  "amount": "10000", "unit": "year",
  "steps": [
    {"effective_on": "2025-04-01", "increase_fraction": "0.03",
     "cpi": {"annual_change_fraction": "0.042", "cap_fraction": "0.005"}},
    {"effective_on": "2026-04-01", "increase_fraction": "0.025",
     "cpi": {"annual_change_fraction": "0.032", "cap_fraction": "0.01"}},
    {"effective_on": "2027-04-01", "increase_fraction": "0.025", "cpi": null}
  ]
}"""


def test_compounded_increases_keep_exact_conditional_amounts() -> None:
    """The uplift joins the original increase before later steps compound."""
    request = WageIncreaseScenario.model_validate_json(SCENARIO)
    with localcontext() as context:
        context.prec = 2
        result = calculate_wage_increases(request)
    assert_that(
        [row.uplift_fraction for row in result.steps]
        == [
            Fraction(1, 200),
            Fraction(7, 1000),
            Fraction(0),
        ],
    )
    assert_that(
        [row.amount for row in result.steps]
        == [
            Fraction(10350),
            Fraction(53406, 5),
            Fraction(1094823, 100),
        ],
    )
    assert_that(result.unit == "year")
    assert_that(result.status == "conditional_scenario")
    assert_that(result.method_id == "capped_index_uplift_v1")


@pytest.mark.parametrize(
    ("index", "cap", "uplift"),
    [
        ("-0.01", "0.005", Fraction(0)),
        ("0.03", "0.005", Fraction(0)),
        ("0.033", "0.005", Fraction(3, 1000)),
        ("0.04", "0.005", Fraction(1, 200)),
    ],
)
def test_index_trigger_and_cap(index: str, cap: str, uplift: Fraction) -> None:
    """Below, at, between and above the threshold remain distinguishable."""
    data = {
        "amount": "10000",
        "unit": "fortnight",
        "steps": [
            {
                "effective_on": "2026-01-01",
                "increase_fraction": "0.03",
                "cpi": {"annual_change_fraction": index, "cap_fraction": cap},
            },
        ],
    }
    result = calculate_wage_increases(
        WageIncreaseScenario.model_validate_json(json.dumps(data)),
    )
    assert_that(result.steps[0].uplift_fraction == uplift)
    assert_that(result.steps[0].amount == 10000 * (1 + Fraction(3, 100) + uplift))


def test_unknown_cpi_and_ambiguous_steps_are_not_treated_as_zero() -> None:
    """Omitted CPI, negative caps and unordered dates cannot become a result."""
    for invalid in (
        SCENARIO.replace(b', "cpi": null', b""),
        SCENARIO.replace(b'"cap_fraction": "0.005"', b'"cap_fraction": "-0.005"'),
        SCENARIO.replace(b"2027-04-01", b"2025-04-01"),
        SCENARIO.replace(b'"amount": "10000"', b'"amount": "NaN"'),
    ):
        with pytest.raises(ValidationError):
            WageIncreaseScenario.model_validate_json(invalid)


def test_cli_binds_input_and_returns_exact_values(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The installed-style CLI reports the supplied input hash and exact result."""
    request = tmp_path / "scenario.json"
    request.write_bytes(SCENARIO)
    main([str(request)])
    receipt = json.loads(capsys.readouterr().out)
    assert_that(receipt["request_sha256"] == sha256(SCENARIO).hexdigest())
    assert_that(receipt["result"]["status"] == "conditional_scenario")
    assert_that(receipt["result"]["method_id"] == "capped_index_uplift_v1")
    assert_that(
        Fraction(receipt["result"]["steps"][-1]["amount"]) == Fraction(1094823, 100),
    )
