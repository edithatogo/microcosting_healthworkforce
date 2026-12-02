# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify held allied-health sources and a fictional salary-floor comparison."""

import json
from datetime import date
from decimal import Decimal, localcontext
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from typing import cast

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.highest_quotes import price_highest_quotes
from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import UnitQuoteRelease
from microcosting_healthworkforce.unit_quotes_cli import (
    HighestQuoteRun,
    QuoteHighestRequest,
    main,
)
from tests.checks import assert_that

_ROOT = Path(__file__).resolve().parents[1]
_EXAMPLES = _ROOT / "examples/dapane"
_RELEASE = _EXAMPLES / "sa-aha-floor-synthetic-reference.json"
_REQUEST = _EXAMPLES / "sa-aha-floor-synthetic-request.json"


def test_allied_sources_are_narrow_conditional_references() -> None:
    """Held documents and named disciplines do not establish worker coverage."""
    reviews = _ROOT / "conductor/reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-sa-wa-allied-fine-scopes.json").read_bytes(),
    )
    registry = SourceRegistry.model_validate_json(
        (reviews / "workforce-sa-wa-allied-sources.json").read_bytes(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, registry)
    expected = {
        GapTarget("SA", "allied_health", "public"),
        GapTarget("SA", "dental", "public"),
        GapTarget("SA", "pharmacy", "public"),
        GapTarget("SA", "technical_assistant", "public"),
        GapTarget("WA", "administrative_managerial", "public"),
        GapTarget("WA", "allied_health", "public"),
        GapTarget("WA", "dental", "public"),
        GapTarget("WA", "pharmacy", "public"),
        GapTarget("WA", "health_science_pathology", "public"),
        GapTarget("WA", "technical_assistant", "public"),
    }
    assert_that({link.broad for link in inventory.links} == expected)
    assert_that(all(decisions[item].scoped_reference is not None for item in expected))
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))
    assert_that(all(item.holding == "held" for item in registry.records))
    assert_that(all(item.applicability == "unresolved" for item in registry.records))
    assert_that(all(report.missing_dimensions.values()))
    assert_that("pay_point" in report.missing_dimensions["sa-allied-health-assistant"])
    source = next(
        record
        for record in registry.records
        if record.source_id == "wa-pacts-2024-agreement"
    )
    assert_that(source.effective_from == date(2025, 3, 19))
    assert_that(source.nominal_expiry == date(2027, 6, 30))
    for scope_id in (
        "wa-pacts-dentist",
        "wa-pacts-pharmacist",
        "wa-pacts-medical-scientist",
    ):
        missing = set(report.missing_dimensions[scope_id])
        assert_that({"employer", "classification", "pay_point"} <= missing)
    with pytest.raises(ValueError, match="No verified source coverage"):
        registry.require_applicable(
            "wa-pacts-2024-agreement",
            date(2026, 12, 1),
            "WA",
            "PathWest Laboratory Medicine WA",
            "P-1.1",
        )


def test_assumed_floor_is_a_single_exact_annual_quote() -> None:
    """An assumed eligible floor is compared once and retains the lower quote."""
    release = UnitQuoteRelease.model_validate_json(_RELEASE.read_bytes())
    request = QuoteHighestRequest.model_validate_json(_REQUEST.read_bytes())
    with localcontext() as context:
        context.prec = 2
        result = price_highest_quotes(request.rule, release, request.cases)
    selection = result.selections[0]
    assert_that(release.sources.records[0].kind == "synthetic")
    assert_that(result.scenario)
    assert_that(selection.selected_quote_id == "aha2-3-undertaking-floor")
    assert_that(
        {quote.amount for quote in selection.eligible_quotes}
        == {Decimal(52382), Decimal(67979)},
    )
    assert_that(len(result.prices.rows) == 1)
    assert_that(result.prices.total == Fraction(67979, 5))
    assert_that(result.prices.rows[0].quantity.quantity == Fraction(1, 5))
    assert_that(result.prices.rows[0].quantity.quantity_kind == "analyst_assumption")
    with pytest.raises(ValueError, match="No verified source coverage"):
        UnitQuoteRelease.model_validate(
            release.model_dump() | {"employer": "South Australian public agency"},
        )


def test_negative_floor_assumption_retains_the_scheduled_quote() -> None:
    """Explicit negative eligibility is different from missing or unknown."""
    release = UnitQuoteRelease.model_validate_json(_RELEASE.read_bytes())
    request = QuoteHighestRequest.model_validate_json(_REQUEST.read_bytes())
    case = request.cases[0]
    negative = case.alternatives[1].model_copy(
        update={"eligible": False, "quote_id": None},
    )
    result = price_highest_quotes(
        request.rule,
        release,
        (case.model_copy(update={"alternatives": (case.alternatives[0], negative)}),),
    )
    assert_that(result.scenario)
    assert_that(result.selections[0].selected_quote_id == "aha1-1-schedule")
    assert_that(result.prices.total == Fraction(52382, 5))


def test_highest_cli_preserves_result_and_input_identity(tmp_path: Path) -> None:
    """The file interface calls the same calculator and cannot overwrite a result."""
    release = UnitQuoteRelease.model_validate_json(_RELEASE.read_bytes())
    request = QuoteHighestRequest.model_validate_json(_REQUEST.read_bytes())
    output = tmp_path / "highest.json"
    args = [
        "--release",
        str(_RELEASE),
        "--request",
        str(_REQUEST),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    run = TypeAdapter(HighestQuoteRun).validate_json(output.read_bytes())
    assert_that(run.mode == "highest" and run.as_of is None)
    assert_that(run.request_sha256 == sha256(_REQUEST.read_bytes()).hexdigest())
    assert_that(
        run.result == price_highest_quotes(request.rule, release, request.cases),
    )
    before = output.read_bytes()
    with pytest.raises(FileExistsError):
        main(args)
    assert_that(output.read_bytes() == before)


@pytest.mark.parametrize("defect", ["missing", "unknown", "source_scope"])
def test_incomplete_or_unqualified_highest_request_writes_nothing(
    tmp_path: Path,
    defect: str,
) -> None:
    """Missing facts, unknown eligibility and mismatched scope fail closed."""
    request = cast("dict[str, object]", json.loads(_REQUEST.read_bytes()))
    cases = cast("list[dict[str, object]]", request["cases"])
    alternatives = cast("list[dict[str, object]]", cases[0]["alternatives"])
    if defect == "missing":
        alternatives.pop()
    elif defect == "unknown":
        alternatives[1]["eligible"] = None
    else:
        rule = cast("dict[str, object]", request["rule"])
        selection = cast("dict[str, object]", rule["selection"])
        selection["employer"] = "South Australian public agency"
    path = tmp_path / "request.json"
    output = tmp_path / "result.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    with pytest.raises(SystemExit, match="2"):
        main(
            [
                "--release",
                str(_RELEASE),
                "--request",
                str(path),
                "--output",
                str(output),
            ],
        )
    assert_that(not output.exists())
