# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Qualify a narrow ANU source and an explicitly hypothetical salary replay."""

import json
from datetime import date, datetime
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo

import pytest

from microcosting_healthworkforce.dapane_adapter import (
    DapaneQuoteBinding,
    export_dapane_quotes,
)
from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    RetrospectiveAuthority,
    first_full_period,
)
from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes import (
    QuoteQuantity,
    UnitQuoteRelease,
    price_units,
)
from microcosting_healthworkforce.unit_quotes_cli import main
from tests.checks import assert_that
lazy from microcosting_healthworkforce.dapane_adapter import JsonObject

_ROOT = Path(__file__).resolve().parents[1]
_SCOPE = "act-anu-ehealth-clinical-psychologist-anuo8"
_RELEASE = _ROOT / "examples/dapane/anu-psychology-synthetic-reference.json"
_REQUEST = _ROOT / "examples/dapane/anu-psychology-synthetic-request.json"


def test_source_link_identifies_only_an_advertised_appointment() -> None:
    """The position and agreement do not establish an individual's conditions."""
    reviews = _ROOT / "conductor/reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-anu-psychology-fine-scopes.json").read_text(),
    )
    registry = SourceRegistry.model_validate_json(
        (reviews / "workforce-anu-psychology-sources.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, registry)
    target = GapTarget("ACT", "allied_health", "research_academic")
    assert_that(inventory.links[0].broad == target)
    assert_that(inventory.targets[0].occupation == "Clinical psychologist")
    assert_that(inventory.targets[0].classification == "ANU Officer 8 (Specialist)")
    assert_that(
        {"pay_point", "work_pattern", "effective_from", "effective_to"}
        <= set(
            report.missing_dimensions[_SCOPE],
        ),
    )
    assert_that(decisions[target].scoped_reference is not None)
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))
    assert_that(all(item.holding == "held" for item in registry.records))
    assert_that(all(item.applicability == "unresolved" for item in registry.records))


def test_hypothetical_annual_quantity_does_not_establish_a_wage() -> None:
    """The explicit 0.2 unit exposure is not a duration, pay or payroll claim."""
    release = UnitQuoteRelease.model_validate_json(_RELEASE.read_text())
    quote = release.quotes[0]
    quantity = QuoteQuantity(
        quantity_id="hypothetical-annual-equivalent",
        quote_id=quote.quote_id,
        unit="annum",
        quantity=Decimal("0.2"),
        valued_on=date(2026, 12, 2),
        quantity_kind="analyst_assumption",
        basis="A hypothetical 0.2 annual unit; no employment duration implied",
    )
    assert_that(quote.amount == Decimal(124392))
    assert_that(release.sources.records[0].kind == "synthetic")
    assert_that(price_units(release, (quantity,)).total == Fraction(124392, 5))
    pieces = (
        quantity.model_copy(
            update={
                "quantity_id": "part-1",
                "quantity": Decimal("0.08"),
                "valued_on": date(2026, 12, 1),
            },
        ),
        quantity.model_copy(
            update={"quantity_id": "part-2", "quantity": Decimal("0.12")},
        ),
    )
    assert_that(
        price_units(release, pieces).total == price_units(release, (quantity,)).total,
    )
    with pytest.raises(ValueError, match="No verified source coverage"):
        UnitQuoteRelease.model_validate(
            release.model_dump() | {"employer": "Australian National University"},
        )
    with pytest.raises(ValueError, match="outside"):
        price_units(
            release,
            (quantity.model_copy(update={"valued_on": date(2026, 12, 3)}),),
        )
    with pytest.raises(ValueError, match="unit"):
        price_units(release, (quantity.model_copy(update={"unit": "hour"}),))
    binding = DapaneQuoteBinding(
        provider_quote_id=quote.quote_id,
        quote_id=quote.quote_id,
        target="hypothetical-anu-worker",
        unit="annum",
        per_quantity="1",
        components=("base_salary",),
        component_basis="Schedule 3.1 salary only; superannuation excluded",
        price_year=2026,
    )
    artifact = export_dapane_quotes(release, (binding,))
    exported = cast("list[JsonObject]", artifact["quotes"])
    source = cast("JsonObject", exported[0]["source"])
    assert_that(source["evidence"] == "synthetic")
    assert_that(source["validation"] == "unvalidated")


def test_synthetic_snapshot_example_uses_the_unit_cli(tmp_path: Path) -> None:
    """A user can run the checked-in request without silently overwriting output."""
    destination = tmp_path / "result.json"
    arguments = [
        "--release",
        str(_RELEASE),
        "--request",
        str(_REQUEST),
        "--output",
        str(destination),
    ]
    assert_that(main(arguments) == 0)
    result = json.loads(destination.read_text())
    assert_that(result["mode"] == "snapshot")
    assert_that(Fraction(result["result"]["total"]) == Fraction(124392, 5))
    with pytest.raises(FileExistsError):
        main(arguments)
    event_output = tmp_path / "events.json"
    event_input = _ROOT / "examples/dapane/anu-psychology-synthetic-events.json"
    event_arguments = [
        "--release",
        str(_RELEASE),
        "--request",
        str(event_input),
        "--output",
        str(event_output),
    ]
    assert_that(main(event_arguments) == 0)
    event_result = json.loads(event_output.read_text())
    assert_that(event_result["mode"] == "events")
    assert_that(Fraction(event_result["result"]["total"]) == Fraction(124392, 5))


def test_agreement_first_full_period_uses_only_supplied_calendar() -> None:
    """June 18 resolves differently when fictional payroll boundaries differ."""
    release = UnitQuoteRelease.model_validate_json(_RELEASE.read_text())
    source = release.sources.records[0].model_copy(
        update={"effective_from": date(2026, 6, 1)},
    )
    sources = SourceRegistry(records=(source,))
    zone = ZoneInfo("Australia/Sydney")
    rule = FirstFullPeriodRule(
        rule_id="hypothetical-anu-first-full-period",
        jurisdiction="ACT",
        employer=release.employer,
        classification=release.classification,
        timezone="Australia/Sydney",
        trigger_at=datetime(2026, 6, 18, tzinfo=zone),
        source_id=source.source_id,
        source_sha256=cast("str", source.sha256),
        citation="ANU agreement clause 22.3; fictional payroll calendars",
        reviewed=True,
        retrospective=RetrospectiveAuthority(
            entitlement_from=date(2026, 6, 18),
            entitlement_to=date(2026, 7, 14),
            known_from=date(2026, 12, 1),
            as_known_at=date(2026, 12, 2),
            citation="Fictional reviewed earlier effect after capture",
            reviewed=True,
        ),
    )
    fortnight = PeriodCalendar(
        calendar_id="fictional-payroll-a",
        boundaries=tuple(
            datetime(2026, month, day, tzinfo=zone)
            for month, day in ((6, 15), (6, 29), (7, 13))
        ),
        complete=True,
    )
    exact = PeriodCalendar(
        calendar_id="fictional-payroll-b",
        boundaries=tuple(
            datetime(2026, month, day, tzinfo=zone) for month, day in ((6, 18), (7, 2))
        ),
        complete=True,
    )
    assert_that(
        first_full_period(rule, fortnight, sources).effective_date == date(2026, 6, 29),
    )
    assert_that(
        first_full_period(rule, exact, sources).effective_date == date(2026, 6, 18),
    )
    incomplete = fortnight.model_copy(update={"boundaries": fortnight.boundaries[:2]})
    with pytest.raises(ValueError, match="next complete pay period"):
        first_full_period(rule, incomplete, sources)
