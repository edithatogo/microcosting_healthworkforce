# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Test a financial-year hypothesis for the 2022-23 SA workbook salaries."""

import argparse
import json
from datetime import date
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.config import LABOUR_PRICES_SHEET
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_salaries import (
    HISTORICAL_WAGES,
    HISTORICAL_WAGES_SHA256,
    SalaryComparison,
    SalaryEndpoint,
    review_salaries,
)
lazy from microcosting_healthworkforce.condition_candidates import (
    PublishedWageCandidate,
)
lazy from microcosting_healthworkforce.source_registry import SourceRegistry

_ADJACENT = "4a0e542b2598c47093f2dea150bc35c46aa210ee3da7bc5a699f9c89bd263099"
_START = date(2022, 7, 1)
_END = date(2023, 7, 1)
_INCREASE = Fraction(3, 200)


def adjacent_amounts(
    wages: list[SalaryComparison],
    rows: list[PublishedWageCandidate],
) -> dict[str, int]:
    """Read the preceding August or following April for each reviewed pay point."""
    dates = {"2022-08-01": date(2021, 8, 1), "2022-04-14": date(2023, 4, 14)}
    amounts: dict[str, int] = {}
    for wage in wages:
        matches = [
            row
            for row in rows
            if row.source_id == wage.source_id
            and row.source_sha256 == wage.source_sha256
            and row.classification == wage.classification
            and row.trigger_on == dates.get(wage.trigger_on)
        ]
        if len(matches) != 1:
            msg = f"Expected exactly one adjacent row for {wage.candidate_id}"
            raise ValueError(msg)
        row = matches[0]
        if row.date_basis != "first_full_pay_period" or "year" not in row.amounts_aud:
            msg = "Expected an adjacent annual salary with a full pay period trigger"
            raise ValueError(msg)
        amount = Fraction(row.amounts_aud["year"])
        if not amount.is_integer():
            msg = "Expected an adjacent salary in whole dollars"
            raise ValueError(msg)
        amounts[wage.candidate_id] = int(amount)
    return amounts


def _adjacent(
    path: Path | list[Path],
    wages: list[SalaryComparison],
    sources: SourceRegistry,
) -> dict[str, int]:
    """Require the same reviewed values in either input format."""
    if isinstance(path, Path):
        amounts = TypeAdapter(dict[str, int]).validate_json(
            path.read_bytes(),
            strict=True,
        )
    else:
        rows: list[PublishedWageCandidate] = []
        for file in path:
            batch = PublishedWageCandidates.model_validate_json(file.read_bytes())
            batch.check_sources(sources)
            rows.extend(batch.records)
        amounts = adjacent_amounts(wages, rows)
    encoded = json.dumps(amounts, sort_keys=True, separators=(",", ":")).encode()
    if sha256(encoded).hexdigest() != _ADJACENT:
        msg = "Expected the reviewed adjacent salary columns"
        raise ValueError(msg)
    return amounts


def compare_year(
    opening: Fraction,
    following: Fraction,
    trigger: date,
) -> tuple[int, int]:
    """Round once after applying either a nominal increase or printed difference."""
    if not _START <= trigger < _END:
        msg = "Trigger outside the proposed financial year"
        raise ValueError(msg)
    share = Fraction((_END - trigger).days, (_END - _START).days)
    nominal = opening * (1 + _INCREASE * share)
    printed = opening + (following - opening) * share
    return round(nominal), round(printed)


def _comparison(
    ep: SalaryEndpoint,
    wage: SalaryComparison,
    amount: int,
    salaried: str,
    medical: str,
) -> dict[str, object]:
    """Use the April comparison as the opening rate and August as the later one."""
    trigger = date.fromisoformat(wage.trigger_on)
    retained = Fraction(wage.annual_aud)
    if trigger < _START:
        trigger = trigger.replace(year=_END.year)
        before, after = retained, Fraction(amount)
        expected = medical
    else:
        before, after = Fraction(amount), retained
        expected = salaried
    if wage.source_sha256 != expected:
        msg = f"Wrong source edition for {ep.cell}"
        raise ValueError(msg)
    nominal, printed = compare_year(before, after, trigger)
    target = Fraction(ep.workbook_aud)
    return {
        "cell": ep.cell,
        "candidate_id": wage.candidate_id,
        "classification": wage.classification,
        "selected": wage == ep.selected,
        "source_id": wage.source_id,
        "calendar_trigger": trigger.isoformat(),
        "days": (_END - trigger).days,
        "workbook_aud": ep.workbook_aud,
        "nominal_aud": nominal,
        "printed_mix_aud": printed,
        "nominal_match": nominal == target,
        "printed_mix_match": printed == target,
    }


def replay(
    root: Path,
    workbook: Path,
    salaried: Path,
    medical: Path,
    adjacent: Path | list[Path],
) -> dict[str, object]:
    """Keep every grade and schedule, including contrary comparisons."""
    catalog = read_workbook_catalog(workbook, sheet_names=(LABOUR_PRICES_SHEET,))
    sources = load_coverage_handoff(root).portfolio.sources
    salaries = review_salaries(
        catalog,
        (root / HISTORICAL_WAGES).read_bytes(),
        sources,
    )
    pairs = [
        (ep, wage)
        for row in salaries.values()
        if row.jurisdiction == "SA"
        for ep in (row.lower, row.upper)
        for wage in (ep.selected, *ep.alternatives)
    ]
    columns = _adjacent(adjacent, [w for _, w in pairs], sources)
    salaried_sha = sha256(salaried.read_bytes()).hexdigest()
    medical_sha = sha256(medical.read_bytes()).hexdigest()
    results = [
        _comparison(ep, wage, columns[wage.candidate_id], salaried_sha, medical_sha)
        for ep, wage in pairs
    ]
    return {
        "status": "calendar_hypothesis_only",
        "workbook_sha256": catalog.sha256,
        "historical_sha256": HISTORICAL_WAGES_SHA256,
        "adjacent_sha256": _ADJACENT,
        "salaried_sha256": salaried_sha,
        "medical_sha256": medical_sha,
        "nominal_increase": str(_INCREASE),
        "year_days": (_END - _START).days,
        "comparisons": results,
    }


def main(argv: list[str] | None = None) -> None:
    """Save a private comparison without changing any candidate or workbook."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "workbook", "salaried", "medical", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--adjacent", type=Path, help="reviewed salary mapping")
    inputs.add_argument(
        "--wage-candidates",
        type=Path,
        action="append",
        help="published wage batch containing adjacent salary columns (repeatable)",
    )
    args = parser.parse_args(argv)
    receipt = replay(
        args.root,
        args.workbook,
        args.salaried,
        args.medical,
        args.adjacent or args.wage_candidates,
    )
    content = json.dumps(receipt, indent=2, sort_keys=True)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(content + "\n")


if __name__ == "__main__":
    main()
