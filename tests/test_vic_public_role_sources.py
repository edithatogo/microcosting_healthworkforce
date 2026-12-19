# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep Victorian public role references separate from individual prices."""

from datetime import date
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_candidates import (
    PublishedWageCandidates,
    published_wage_quote,
)
from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes_cli import UnitQuoteRun, main
from tests.checks import assert_that

_PHARMACY_SOURCE = "vic-fwo-ma000157-20261219"
_PHARMACY_WEEKS = {
    "Pharmacist Grade I, First year of experience after registration": "1187.90",
    "Pharmacist Grade I, Second year": "1241.20",
    "Pharmacist Grade I, Third year": "1308.10",
    "Pharmacist Grade I, Fourth year": "1359.30",
    "Pharmacist Grade I, Fifth year and thereafter": "1411.10",
    "Pharmacist Grade 2, On appointment": "1411.10",
    "Pharmacist Grade 2, Second year": "1472.40",
    "Pharmacist Grade 2, Third year": "1531.70",
    "Pharmacist Grade 2, Fourth year and thereafter": "1596.30",
    "Pharmacist in Charge, On appointment": "1668.10",
    "Pharmacist in Charge, 2nd year": "1717.70",
    "Pharmacist in Charge, 3rd year and thereafter": "1755.80",
    "Pharmacist in Charge, Group 2": "1873.80",
    "Pharmacist in Charge, Group 1B": "1908.90",
    "Pharmacist in Charge, Group 1A": "1996.00",
}
_REVIEWS = Path(__file__).resolve().parents[1] / "conductor" / "reviews"


def test_victorian_roles_are_conditional_and_dated_by_their_sources() -> None:
    """Advertisements identify role examples, not actual workers or pay points."""
    inventory = FineScopeInventory.model_validate_json(
        (_REVIEWS / "workforce-vic-public-role-fine-scopes.json").read_text(),
    )
    sources = SourceRegistry.model_validate_json(
        (_REVIEWS / "workforce-vic-public-role-sources.json").read_text(),
    )
    decisions = load_scope_review(
        _REVIEWS / "workforce-source-gap-screening-20261106.csv",
        _REVIEWS / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    expected = {
        "vic-state-reference-pharmacy-student": (
            "Student Pharmacist",
            "pharmacy",
            "Student Pharmacist",
            _PHARMACY_SOURCE,
        ),
        "vic-state-reference-pharmacy-intern": (
            "Pharmacist Intern",
            "pharmacy",
            "Pharmacist Intern",
            _PHARMACY_SOURCE,
        ),
        "vic-monash-ot-grade2": (
            "Occupational Therapist",
            "allied_health",
            "Occupational Therapist Grade 2",
            "vic-monash-ot-9995-2026",
        ),
        "vic-av-triage-paramedic": (
            "Triage Practitioner, paramedic pathway",
            "ambulance_paramedic",
            None,
            "vic-av-triage-1957499-2026",
        ),
        "vic-alfred-aboriginal-trainee": (
            "Aboriginal Mental Health Trainee",
            "aboriginal_torres_strait_islander_health",
            None,
            "vic-alfred-trainee-76305-2025",
        ),
        "vic-awh-wodonga-dental-assistant-grade2": (
            "Dental Assistant",
            "dental",
            "Dental Assistant Grade 2",
            "vic-awh-dental-assistant-pd0491",
        ),
        "vic-bendigo-hospital-pharmacist": (
            "Hospital Pharmacist",
            "pharmacy",
            "Pharmacist Grade 1 or Grade 2 (SW5 to SX5 range)",
            "vic-bendigo-pharmacy-4890-2026",
        ),
    }
    awards = [
        item
        for item in inventory.targets
        if item.instrument_family == "MA000157" and item.pay_point is not None
    ]
    assert_that(len(awards) == len(_PHARMACY_WEEKS))
    assert_that(
        {f"{row.classification}, {row.pay_point}" for row in awards}
        == set(_PHARMACY_WEEKS),
    )
    assert_that(
        {item.scope_id for item in inventory.targets}
        == set(expected) | {row.scope_id for row in awards},
    )
    for item in inventory.targets:
        if item in awards:
            family, source_id = "pharmacy", _PHARMACY_SOURCE
            assert_that(item.occupation == "Pharmacist")
        else:
            occupation, family, classification, source_id = expected[item.scope_id]
            assert_that(
                item.occupation == occupation and item.classification == classification,
            )
        target = GapTarget("VIC", family, "public")
        assert_that(source_id in item.source_ids)
        assert_that(
            any(
                link.scope_id == item.scope_id and link.broad == target
                for link in inventory.links
            ),
        )
        assert_that(decisions[target].scoped_reference is not None)
        assert_that(decisions[target].default_costing == "excluded")
        assert_that(
            {
                "employer",
                "employment_type",
                "effective_from",
                "effective_to",
            }.issubset(report.missing_dimensions[item.scope_id]),
        )
    historical = next(
        item
        for item in inventory.targets
        if item.scope_id == "vic-alfred-aboriginal-trainee"
    )
    assert_that(historical.instrument_family is None)
    by_id = {item.scope_id: item for item in inventory.targets}
    bendigo = by_id["vic-bendigo-hospital-pharmacist"]
    award = by_id["vic-state-reference-pharmacist-grade1"]
    for term in ("student", "intern"):
        trainee = by_id[f"vic-state-reference-pharmacy-{term}"]
        assert_that(
            trainee.instrument_family == "MA000157" and trainee.pay_point is None,
        )
        assert_that(trainee.source_ids == (_PHARMACY_SOURCE,))
    assert_that(bendigo.instrument_family is None and bendigo.pay_point is None)
    assert_that(bendigo.source_ids == ("vic-bendigo-pharmacy-4890-2026",))
    assert_that(award.instrument_family == "MA000157")
    assert_that(award.source_ids == ("vic-fwo-ma000157-20261202", _PHARMACY_SOURCE))
    assert_that(
        all(row.source_ids == (_PHARMACY_SOURCE,) for row in awards if row != award),
    )
    assert_that(award.pay_point == "First year of experience after registration")
    assert_that(
        all(
            item.holding == "held"
            and item.authority == "primary"
            and item.applicability == "unresolved"
            for item in sources.records
        ),
    )
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))


def test_pharmacist_weekly_table_keeps_distinct_appointments_and_groups() -> None:
    """Equal rates at two grade boundaries must still select different rows."""
    sources = SourceRegistry.model_validate_json(
        (_REVIEWS / "workforce-vic-public-role-sources.json").read_bytes(),
    )
    wages = PublishedWageCandidates.model_validate_json(
        (_REVIEWS / "workforce-vic-pharmacy-wage-source-rates.json").read_bytes(),
    )
    wages.check_sources(sources)
    assert_that(len(wages.records) == len(_PHARMACY_WEEKS))
    assert_that({row.classification for row in wages.records} == set(_PHARMACY_WEEKS))
    known = date(2026, 12, 19)
    for row in wages.records:
        assert_that(row.source_id == _PHARMACY_SOURCE)
        assert_that(row.trigger_on == date(2026, 7, 1))
        assert_that(row.date_basis == "first_full_pay_period")
        assert_that(row.amounts_aud == {"week": _PHARMACY_WEEKS[row.classification]})
        quote = published_wage_quote(
            row,
            "week",
            component="base_salary",
            period=(known, date(2026, 12, 26)),
            known_from=known,
        )
        assert_that(quote.status == "candidate")
        assert_that(
            Fraction(quote.amount) == Fraction(_PHARMACY_WEEKS[row.classification]),
        )
        with pytest.raises(ValueError, match="No verified source coverage"):
            sources.require_applicable(
                row.source_id,
                known,
                "VIC",
                "Bendigo Health",
                row.classification,
            )


def test_hypothetical_pharmacist_quote_prices_explicit_weekly_units(
    tmp_path: Path,
) -> None:
    """A half-week snapshot and two allocated quarters have the same exact cost."""
    examples = Path(__file__).resolve().parents[1] / "examples" / "dapane"
    prefix = "vic-pharmacist-synthetic"
    for name, mode in (("request", "snapshot"), ("events", "events")):
        output = tmp_path / f"{mode}.json"
        assert_that(
            main(
                [
                    "--release",
                    str(examples / f"{prefix}-reference.json"),
                    "--request",
                    str(examples / f"{prefix}-{name}.json"),
                    "--output",
                    str(output),
                ],
            )
            == 0,
        )
        run = TypeAdapter(UnitQuoteRun).validate_json(output.read_bytes())
        assert_that(run.mode == mode and run.result.total == Fraction(11879, 20))
        assert_that(all(row.quote.unit == "week" for row in run.result.rows))
