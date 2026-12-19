# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Historical superannuation rates are comparisons only."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce import workbook_superannuation as historical
from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.successor_bundle import main
from microcosting_healthworkforce.workbook_catalog import (
    WorkbookCatalog,
    read_workbook_catalog,
)
from microcosting_healthworkforce.workbook_superannuation import review_superannuation
from tests.checks import assert_that

_ROOT = Path(__file__).resolve().parents[1]
_WORKBOOK = _ROOT / "data/Labour Model - v3, 20240328.xlsx"
_REVIEWS = _ROOT / "conductor/reviews"
_SOURCES = (_REVIEWS / "workforce-historical-super-sources.json").read_bytes()
_QLD_BP = 1275
_LATER_YEAR = 2023
_OBJECT = TypeAdapter(dict[str, JsonValue])
_ROWS = TypeAdapter(list[dict[str, JsonValue]])


@pytest.fixture(scope="module")
def catalog() -> WorkbookCatalog:
    """Read the original inputs for rejection checks."""
    return read_workbook_catalog(_WORKBOOK, sheet_names=("Labour - Prices",))


def test_compare_historical_rates(tmp_path: Path) -> None:
    """Separate numeric matches, annual adjustment targets and ongoing terms."""
    output = tmp_path / "review.json"
    main(
        [
            "--root",
            str(_ROOT),
            "--workbook",
            str(_WORKBOOK),
            "--superannuation-crosswalk",
            "--output",
            str(output),
        ],
    )
    data = _OBJECT.validate_python(_OBJECT.validate_json(output.read_bytes())["data"])
    review = _OBJECT.validate_python(data["superannuation_crosswalk"])
    assert_that(review["default_costing"] == "excluded")
    rows = _ROWS.validate_python(review["rows"])
    assert_that(
        [r["cell"] for r in rows]
        == [f"J{i}" for i in range(4, 33) if i not in (9, 15, 21, 27)],
    )
    assert_that(
        [r["cell"] for r in rows if r["workbook_year"] == _LATER_YEAR] == ["J5"],
    )
    assert_that(
        [r["cell"] for r in rows if r["jurisdiction"] == "QLD"]
        == ["J22", "J23", "J24", "J25", "J26"],
    )
    for row in rows:
        qld = row["jurisdiction"] == "QLD"
        assert_that(row["applicability"] == "unresolved")
        assert_that(row["workbook_bp"] == (1275 if qld else 1050))
        assert_that(
            row["minus_general_bp"]
            == (
                {"2022-23": 225, "2023-24": 175}
                if qld
                else {"2022-23": 0, "2023-24": -50}
            ),
        )
        assert_that(row["minus_qld_example_bp"] == (0 if qld else None))
    cases = _ROWS.validate_python(review["qld_examples"])
    assert_that(
        [r["basis"] for r in cases]
        == [
            "deed_payday_salary",
            "prior_year_ote_total_target",
            "regulation_period_salary",
        ],
    )
    assert_that(all(r["rate_bp"] == _QLD_BP for r in cases))
    sources = _ROWS.validate_python(review["sources"])
    ids = [r["source_id"] for r in sources]
    assert_that(all(r["source_id"] in ids for r in cases))
    assert_that(
        all(
            r["holding"] == "held"
            and r["authority"] == "primary"
            and r["applicability"] == "unresolved"
            for r in sources
        ),
    )
    national = PublishedWageCandidates.model_validate_json(
        (_REVIEWS / "workforce-national-award-source-rates.json").read_bytes(),
    ).superannuation
    if national is None:
        pytest.fail("Missing published contribution schedule")
    general = _ROWS.validate_python(review["general"])
    assert_that([r["year"] for r in general] == ["2022-23", "2023-24"])
    for item in general:
        (rate,) = (
            r
            for r in national.commonwealth.rates
            if r.financial_year_start.isoformat() == item["start"]
        )
        assert_that(
            rate.earnings_basis == "ordinary_time_earnings"
            and rate.cap_window == "calendar_quarter",
        )
        assert_that(rate.fraction * 10000 == item["rate_bp"])
        assert_that(rate.maximum_base_aud == item["quarterly_cap_aud"])


def test_reject_unreviewed_inputs(catalog: WorkbookCatalog) -> None:
    """Reject different workbooks, ambiguous addresses and changed primary sources."""
    with pytest.raises(ValueError, match="workbook"):
        review_superannuation(replace(catalog, sha256="a" * 64), _SOURCES)
    with pytest.raises(ValueError, match="sources"):
        review_superannuation(catalog, _SOURCES.replace(b"unresolved", b"verified"))
    (sheet,) = catalog.sheets
    missing = tuple(c for c in sheet.cells if c.coordinate != "J4")
    for cells in (
        missing,
        sheet.cells + tuple(c for c in sheet.cells if c.coordinate == "J4"),
    ):
        with pytest.raises(ValueError, match="J4"):
            review_superannuation(
                replace(catalog, sheets=(replace(sheet, cells=cells),)),
                _SOURCES,
            )


@pytest.mark.parametrize(
    ("address", "value"),
    [
        ("A22", "SA"),
        ("B22", "Doctor"),
        ("I22", 2023),
        ("J22", True),
        ("J22", float("nan")),
        ("J22", 12.75),
        ("J22", 0.105),
        ("J22", "0.1275"),
    ],
)
def test_check_inputs(
    catalog: WorkbookCatalog,
    address: str,
    value: str | float,
) -> None:
    """A valid workbook digest alone does not validate an edited catalog."""
    (sheet,) = catalog.sheets
    cells = tuple(
        replace(c, value=value) if c.coordinate == address else c for c in sheet.cells
    )
    with pytest.raises(ValueError, match="J22"):
        review_superannuation(
            replace(catalog, sheets=(replace(sheet, cells=cells),)),
            _SOURCES,
        )


def _scenario() -> historical.QueenslandTopUp:
    return historical.QueenslandTopUp(
        case_id="fictional",
        coverage="eligible_non_police_scenario",
        complete=True,
        ote_2022_23_aud=Decimal(100000),
        employer_credits_2022_23_aud=Decimal(10500),
        top_up_already_credited_aud=Decimal(250),
        crystallised_on=date(2023, 8, 1),
        planned_payment_on=date(2024, 6, 30),
        reviewed_on=date(2026, 12, 18),
        eligibility_evidence="Hypothetical appointment",
        earnings_evidence="Annual earnings statement",
        credit_evidence="Employer statement including prior adjustments",
    )


def test_top_up_credits_employer_amounts_once() -> None:
    """Separate the prior-year earnings period from the following payment year."""
    comparison = _scenario().compare(_SOURCES)
    assert_that(comparison.source.source_id == "qld-top-up")
    assert_that(comparison.source.applicability == "unresolved")
    settlement = comparison.balance.request
    (line,) = settlement.lines
    assert_that((line.starts_on, line.ends_on) == (date(2022, 7, 1), date(2023, 7, 1)))
    assert_that(settlement.planned_payment_on == date(2024, 6, 30))
    assert_that((line.entitled, line.credited) == (12750, 10750))
    assert_that(
        comparison.balance.net_difference == comparison.remaining == Fraction(2000),
    )
    assert_that(comparison.scenario == _scenario())


def test_top_up_preserves_excess_without_assuming_recovery() -> None:
    """Count partial settlement without inferring a recovery."""
    scenario = _scenario().model_copy(
        update={"top_up_already_credited_aud": Fraction(2250)},
    )
    assert_that(scenario.compare(_SOURCES).remaining == 0)
    extra = scenario.model_copy(update={"top_up_already_credited_aud": Fraction(2251)})
    result = extra.compare(_SOURCES)
    assert_that(result.balance.net_difference == -1 and result.remaining == 0)


def test_top_up_accepts_exact_zero_and_unplanned_payment() -> None:
    """Keep fractional cents and preserve unknown timing of settlement."""
    scenario = _scenario().model_copy(
        update={
            "ote_2022_23_aud": Fraction(1, 3),
            "employer_credits_2022_23_aud": Decimal(0),
            "top_up_already_credited_aud": Decimal(0),
            "crystallised_on": date(2023, 7, 1),
            "planned_payment_on": None,
        },
    )
    result = scenario.compare(_SOURCES)
    assert_that(result.remaining == Fraction(17, 400))
    assert_that(result.balance.request.planned_payment_on is None)
    with pytest.raises(ValueError, match="historical sources"):
        scenario.compare(_SOURCES.replace(b"unresolved", b"verified"))


@pytest.mark.parametrize(
    ("field", "invalid", "message"),
    [
        ("coverage", "police", "coverage"),
        ("complete", False, "complete annual"),
        ("complete", 1, "complete"),
        ("ote_2022_23_aud", Decimal("NaN"), "ote_2022_23_aud"),
        ("employer_credits_2022_23_aud", Decimal(-1), "employer_credits"),
        ("top_up_already_credited_aud", None, "top_up_already"),
        ("credit_evidence", "  ", "blank"),
        ("reviewed_on", date(2026, 12, 16), "retrieval"),
        ("crystallised_on", date(2023, 6, 30), "2023-24"),
        ("crystallised_on", date(2024, 7, 1), "2023-24"),
        ("planned_payment_on", date(2023, 7, 31), "precede"),
        ("planned_payment_on", date(2024, 7, 1), "2023-24"),
    ],
)
def test_top_up_requires_complete_supported_scenario(
    field: str,
    invalid: object,
    message: str,
) -> None:
    """Recheck copied inputs and keep unreviewed cases out of the calculation."""
    with pytest.raises(ValueError, match=message):
        _scenario().model_copy(update={field: invalid}).compare(_SOURCES)
