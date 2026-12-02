# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep public salary examples bounded to their synthetic appointments."""

import json
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple, cast

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.dapane_adapter import (
    DapaneQuoteBinding,
    evaluate_dapane,
    export_dapane_quotes,
)
from microcosting_healthworkforce.unit_quotes import (
    QuoteQuantity,
    UnitQuoteRelease,
    price_units,
)
from microcosting_healthworkforce.unit_quotes_cli import UnitQuoteRun, main
from tests.checks import assert_that
lazy from microcosting_healthworkforce.dapane_adapter import JsonObject

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "dapane"
_KNOWN_ON = date(2026, 12, 1)


class ReferenceCase(NamedTuple):
    """One source-backed synthetic release and its exact valuation."""

    filename: str
    valued_on: date
    quote_id: str
    amount: int
    expected: Fraction
    nominal_expiry: date | None


_CASES = [
    pytest.param(
        ReferenceCase(
            "sa-nursing-2025-reference.json",
            date(2025, 2, 3),
            "sa-rnm1-first-20250203",
            74831,
            Fraction(224493, 4),
            date(2025, 7, 31),
        ),
        id="sa-nursing",
    ),
    pytest.param(
        ReferenceCase(
            "wa-medical-general-2026-reference.json",
            date(2026, 11, 30),
            "wa-rmo1-general-20261130",
            102377,
            Fraction(307131, 4),
            date(2027, 9, 2),
        ),
        id="wa-general",
    ),
    pytest.param(
        ReferenceCase(
            "wa-medical-north-2026-reference.json",
            date(2026, 11, 30),
            "wa-rmo1-north-20261130",
            128760,
            Fraction(96570),
            date(2027, 9, 2),
        ),
        id="wa-north",
    ),
    pytest.param(
        ReferenceCase(
            "nsw-health-professional-2026-reference.json",
            date(2026, 11, 30),
            "nsw-health-professional-l1y1-20261130",
            79419,
            Fraction(238257, 4),
            None,
        ),
        id="nsw-health-professional",
    ),
    pytest.param(
        ReferenceCase(
            "nsw-aboriginal-health-worker-2026-reference.json",
            date(2026, 11, 30),
            "nsw-aboriginal-health-worker-y1-20261130",
            67612,
            Fraction(50709),
            None,
        ),
        id="nsw-aboriginal-health-worker",
    ),
]


def _quantity(quote_id: str, when: date) -> QuoteQuantity:
    return QuoteQuantity(
        quantity_id="synthetic-three-quarter-annual-unit",
        quote_id=quote_id,
        unit="year",
        quantity=Decimal("0.75"),
        valued_on=when,
        quantity_kind="analyst_assumption",
        basis="A synthetic valuation quantity, not an elapsed payroll period",
    )


@pytest.mark.parametrize("case", _CASES)
def test_public_reference_preserves_unit_scope_and_boundary(
    case: ReferenceCase,
) -> None:
    """A selected annual amount is not a current hourly or loaded wage."""
    release = UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / case.filename).read_bytes(),
    )
    source = release.sources.records[0]
    (quote,) = release.quotes
    assert_that(source.kind == "synthetic")
    assert_that(source.nominal_expiry == case.nominal_expiry)
    assert_that(quote.quote_id == case.quote_id)
    assert_that(quote.unit == "year" and quote.amount == Decimal(case.amount))
    assert_that(
        price_units(release, (_quantity(case.quote_id, case.valued_on),)).total
        == case.expected,
    )
    with pytest.raises(ValueError, match="outside"):
        price_units(
            release,
            (_quantity(case.quote_id, case.valued_on + timedelta(days=1)),),
        )


@pytest.mark.parametrize("case", _CASES)
def test_public_reference_replays_in_dapane(
    case: ReferenceCase,
) -> None:
    """Dapane receives the same price and explicitly synthetic provenance."""
    pytest.importorskip("dapane", reason="Dapane is an optional installed consumer")
    release = UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / case.filename).read_bytes(),
    )
    assert_that(release.quotes[0].amount == Decimal(case.amount))
    assert_that(release.sources.records[0].nominal_expiry == case.nominal_expiry)
    binding = DapaneQuoteBinding(
        provider_quote_id=case.quote_id,
        quote_id=case.quote_id,
        target="hypothetical-worker",
        unit="year",
        per_quantity="1",
        components=("base_salary",),
        component_basis="Published annual base amount only",
        price_year=case.valued_on.year,
    )
    artifact = export_dapane_quotes(release, (binding,))
    exported = cast("list[JsonObject]", artifact["quotes"])
    source = cast("JsonObject", exported[0]["source"])
    assert_that(source["evidence"] == "synthetic")
    assert_that(source["validation"] == "unvalidated")
    report = evaluate_dapane(
        json.dumps(artifact, allow_nan=False),
        (_quantity(case.quote_id, case.valued_on),),
        expected_sha256=str(artifact["artifact_sha256"]),
        run_id="hypothetical-worker",
        knowledge_cutoff=_KNOWN_ON,
    )
    totals = cast("JsonObject", report["totals"])
    assert_that(
        totals["exact"]
        == {
            "numerator": str(case.expected.numerator),
            "denominator": str(case.expected.denominator),
        },
    )


def test_wa_reference_quotes_do_not_cross_geographic_scopes() -> None:
    """Neither schedule may be selected by the other schedule's identity."""
    general = UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / "wa-medical-general-2026-reference.json").read_bytes(),
    )
    north = UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / "wa-medical-north-2026-reference.json").read_bytes(),
    )
    when = date(2026, 11, 30)
    with pytest.raises(ValueError, match="No quote with the requested identity"):
        price_units(general, (_quantity(north.quotes[0].quote_id, when),))
    with pytest.raises(ValueError, match="No quote with the requested identity"):
        price_units(north, (_quantity(general.quotes[0].quote_id, when),))


def test_nsw_health_worker_retains_distinct_scope_and_salary_sources() -> None:
    """The salary table does not replace the separate classification award."""
    release = UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / "nsw-aboriginal-health-worker-2026-reference.json").read_bytes(),
    )
    salary, scope = release.sources.records
    assert_that(release.quotes[0].source_id == salary.source_id)
    assert_that(salary.uri.endswith("health-professionals-salaries.pdf"))
    assert_that(scope.uri.endswith("hsu-nsw-health-ahw.pdf"))
    assert_that(scope.sha256 != salary.sha256)
    assert_that(scope.kind == salary.kind == "synthetic")


def _nsw_pharmacist() -> tuple[UnitQuoteRelease, QuoteQuantity]:
    release = UnitQuoteRelease.model_validate_json(
        (_EXAMPLES / "nsw-pharmacist-grade1-2026-reference.json").read_bytes(),
    )
    quantity = QuoteQuantity(
        quantity_id="synthetic-three-quarter-week-unit",
        quote_id="nsw-pharmacist-g1y1-weekly-20261130",
        unit="week",
        quantity=Decimal("0.75"),
        valued_on=date(2026, 11, 30),
        quantity_kind="analyst_assumption",
        basis="Synthetic valuation quantity, not an elapsed payroll period",
    )
    return release, quantity


def test_nsw_pharmacist_weekly_reference_is_narrow_and_exact() -> None:
    """The weekly rate is not an hourly rate or a real appointment."""
    release, quantity = _nsw_pharmacist()
    (quote,) = release.quotes
    assert_that(release.sources.records[0].kind == "synthetic")
    assert_that("outside County of Yancowinna" in release.employer)
    assert_that(quote.unit == "week" and quote.amount == Decimal("1668.95"))
    assert_that(price_units(release, (quantity,)).total == Fraction(100137, 80))
    with pytest.raises(ValueError, match="outside"):
        price_units(
            release,
            (quantity.model_copy(update={"valued_on": date(2026, 12, 1)}),),
        )


def test_nsw_pharmacist_weekly_reference_replays_in_dapane() -> None:
    """The exact selected quantity retains synthetic provenance in Dapane."""
    pytest.importorskip("dapane", reason="Dapane is an optional installed consumer")
    release, quantity = _nsw_pharmacist()
    binding = DapaneQuoteBinding(
        provider_quote_id=quantity.quote_id,
        quote_id=quantity.quote_id,
        target="hypothetical-pharmacist",
        unit="week",
        per_quantity="1",
        components=("base_salary",),
        component_basis="Published weekly base amount only",
        price_year=2026,
    )
    artifact = export_dapane_quotes(release, (binding,))
    source = cast(
        "JsonObject",
        cast("list[JsonObject]", artifact["quotes"])[0]["source"],
    )
    assert_that(
        source["evidence"] == "synthetic" and source["validation"] == "unvalidated",
    )
    report = evaluate_dapane(
        json.dumps(artifact, allow_nan=False),
        (quantity,),
        expected_sha256=str(artifact["artifact_sha256"]),
        run_id="hypothetical-pharmacist",
        knowledge_cutoff=_KNOWN_ON,
    )
    totals = cast("JsonObject", report["totals"])
    assert_that(totals["exact"] == {"numerator": "100137", "denominator": "80"})


def test_royal_perth_transport_replays_both_weekly_rates(tmp_path: Path) -> None:
    """The base quote changes on 5 August and retains exact fractional cents."""
    prefix = "wa-rph-transport-synthetic"
    release_path = _EXAMPLES / f"{prefix}-reference.json"
    results: list[UnitQuoteRun] = []
    for request in ("request", "events"):
        output = tmp_path / f"{request}.json"
        assert_that(
            main(
                [
                    "--release",
                    str(release_path),
                    "--request",
                    str(_EXAMPLES / f"{prefix}-{request}.json"),
                    "--output",
                    str(output),
                ],
            )
            == 0,
        )
        results.append(TypeAdapter(UnitQuoteRun).validate_json(output.read_bytes()))
    snapshot, events = results
    assert_that(snapshot.mode == "snapshot")
    assert_that(snapshot.as_of == date(2026, 8, 5))
    assert_that(snapshot.result.total == Fraction(70723, 100))
    assert_that(events.mode == "events")
    assert_that(events.result.total == Fraction(34549, 50))
    earlier, later = events.result.rows
    assert_that(
        (earlier.cost, later.cost) == (Fraction(67473, 200), Fraction(70723, 200)),
    )
    assert_that(earlier.quote.ends_on == later.quote.starts_on == date(2026, 8, 5))
    release = UnitQuoteRelease.model_validate_json(release_path.read_bytes())
    assert_that(release.sources.records[0].kind == "synthetic")
    with pytest.raises(ValueError, match="outside"):
        price_units(
            release,
            (earlier.quantity.model_copy(update={"valued_on": date(2026, 8, 5)}),),
        )


def test_nsw_clinical_academic_uses_published_appointment_base(
    tmp_path: Path,
) -> None:
    """Price the two scoped annual amounts at their supplied exposures."""
    prefix = "nsw-clinical-academic-synthetic"
    release_path = _EXAMPLES / f"{prefix}-reference.json"
    adapter = TypeAdapter(UnitQuoteRun)
    for request, expected, amounts in (
        ("request", Fraction(79033, 4), (79033,)),
        ("events", Fraction(38941, 2), (76731, 79033)),
    ):
        output = tmp_path / f"clinical-academic-{request}.json"
        assert_that(
            main(
                [
                    "--release",
                    str(release_path),
                    "--request",
                    str(_EXAMPLES / f"{prefix}-{request}.json"),
                    "--output",
                    str(output),
                ],
            )
            == 0,
        )
        result = adapter.validate_json(output.read_bytes()).result
        assert_that(result.total == expected)
        assert_that(tuple(row.quote.amount for row in result.rows) == amounts)
        assert_that(
            all(
                row.quote.component == "base_salary" and row.quote.unit == "annum"
                for row in result.rows
            ),
        )


def test_anu_casual_support_prices_the_loaded_cash_rate(tmp_path: Path) -> None:
    """The advertised rate already includes the cash loading."""
    prefix = "act-anu-casual-support-synthetic"
    output = tmp_path / "anu-casual.json"
    assert_that(
        main(
            [
                "--release",
                str(_EXAMPLES / f"{prefix}-reference.json"),
                "--request",
                str(_EXAMPLES / f"{prefix}-request.json"),
                "--output",
                str(output),
            ],
        )
        == 0,
    )
    result = TypeAdapter(UnitQuoteRun).validate_json(output.read_bytes()).result
    assert_that(result.total == Fraction(946, 5))
    (row,) = result.rows
    assert_that(row.quote.component == "gross_cash_wage")
    assert_that(row.quote.amount == Decimal("75.68"))
