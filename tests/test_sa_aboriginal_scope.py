# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Retain one advertised SA Aboriginal health role as a conditional scope."""

from datetime import date
from json import dumps
from pathlib import Path

from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce.pay_period_effective import (
    FirstFullPeriodRule,
    PeriodCalendar,
    first_full_period,
)
from microcosting_healthworkforce.source_fine_scopes import (
    FineScopeInventory,
    review_fine_scopes,
)
from microcosting_healthworkforce.source_gaps import GapTarget, load_scope_review
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.unit_quotes_cli import HighestQuoteRun, main
from tests.checks import assert_that


def test_sa_wchn_role_and_salary_endpoints_are_review_routes() -> None:
    """Employer, temporary basis and salary steps do not prove an appointment."""
    reviews = Path(__file__).resolve().parents[1] / "conductor" / "reviews"
    inventory = FineScopeInventory.model_validate_json(
        (reviews / "workforce-sa-aboriginal-fine-scopes.json").read_text(),
    )
    sources = SourceRegistry.model_validate_json(
        (reviews / "workforce-sa-aboriginal-sources.json").read_text(),
    )
    decisions = load_scope_review(
        reviews / "workforce-source-gap-screening-20261106.csv",
        reviews / "workforce-costing-scope-20261130.csv",
    )
    report = review_fine_scopes(decisions, inventory, sources)
    assert_that({target.pay_point for target in inventory.targets} == {"1", "4"})
    assert_that(
        {link.broad for link in inventory.links}
        == {GapTarget("SA", "aboriginal_torres_strait_islander_health", "public")},
    )
    for target in inventory.targets:
        assert_that(target.employer == "Women's and Children's Health Network")
        assert_that(target.employment_type == "full-time fixed-term")
        assert_that(target.effective_from is None)
        assert_that("effective_from" in report.missing_dimensions[target.scope_id])
        assert_that(
            set(target.source_ids)
            == {
                "sa-salaried-2026",
                "sa-wchn-job-949158",
                "sa-wchn-role-949158",
                "sa-salaried-interim-award-2026-floor",
            },
        )
    assert_that(
        all(
            record.holding == "held" and record.applicability == "unresolved"
            for record in sources.records
        ),
    )
    assert_that(all(item.default_costing == "excluded" for item in decisions.values()))


def test_sa_wchn_same_step_comparison_after_the_first_pay_period(
    tmp_path: Path,
) -> None:
    """Exercise both commencement citations and each same-step annual comparison."""
    example = (
        Path(__file__).resolve().parents[1]
        / "examples/dapane/sa-wchn-aso5-synthetic.json"
    )
    objects = TypeAdapter(dict[str, JsonValue])
    fixture = objects.validate_json(example.read_bytes())
    release = objects.validate_python(fixture["release"])
    sources = SourceRegistry.model_validate_json(dumps(release["sources"]))
    calendar = PeriodCalendar.model_validate_json(dumps(fixture["calendar"]))
    rules = TypeAdapter(tuple[FirstFullPeriodRule, ...]).validate_json(
        dumps(fixture["commencement_rules"]),
    )
    effective = date(2026, 7, 6)
    assert_that(
        {first_full_period(rule, calendar, sources).effective_date for rule in rules}
        == {effective},
    )

    rows = TypeAdapter(list[dict[str, JsonValue]])
    amounts = rows.validate_python(fixture["increments"])
    templates = rows.validate_python(release["quotes"])
    assert_that(all(quote["starts_on"] == effective.isoformat() for quote in templates))
    agreement = (92122, 95410, 98937, 102456)
    award = (86081, 88598, 91298, 93997)
    release_path, request_path = tmp_path / "release.json", tmp_path / "request.json"
    request_path.write_text(dumps(fixture["request"]))
    for step, (row, salary, floor) in enumerate(
        zip(amounts, agreement, award, strict=True),
        start=1,
    ):
        assert_that(row["step"] == step)
        quotes = [
            quote
            | {
                "amount": row[str(quote["component"])],
                "citation": f"{quote['citation']}, adult increment {step}",
            }
            for quote in templates
        ]
        release_id = f"{release['release_id']}-step{step}"
        case_release = release | {"release_id": release_id, "quotes": quotes}
        release_path.write_text(dumps(case_release))
        output = tmp_path / f"step-{step}.json"
        assert_that(
            main(
                [
                    "--release",
                    str(release_path),
                    "--request",
                    str(request_path),
                    "--output",
                    str(output),
                ],
            )
            == 0,
        )
        result = TypeAdapter(HighestQuoteRun).validate_json(output.read_bytes()).result
        (choice,) = result.selections
        assert_that(
            {quote.component: quote.amount for quote in choice.eligible_quotes}
            == {"agreement_annual": salary, "award_annual": floor},
        )
        assert_that(choice.selected_quote_id == "agreement_annual")
        assert_that(result.scenario and result.prices.total == salary)
