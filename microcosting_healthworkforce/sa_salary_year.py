# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Test a financial-year hypothesis for the 2022-23 SA workbook salaries."""

import argparse
import json
from datetime import date
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from pydantic import TypeAdapter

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

_ADJACENT = "4a0e542b2598c47093f2dea150bc35c46aa210ee3da7bc5a699f9c89bd263099"
_START = date(2022, 7, 1)
_END = date(2023, 7, 1)
_INCREASE = Fraction(3, 200)


def _adjacent(path: Path) -> dict[str, int]:
    """Bind a private transcription keyed by the historical comparison IDs."""
    amounts = TypeAdapter(dict[str, int]).validate_json(path.read_bytes(), strict=True)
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
    adjacent: Path,
) -> dict[str, object]:
    """Keep every grade and schedule, including contrary comparisons."""
    catalog = read_workbook_catalog(workbook, sheet_names=(LABOUR_PRICES_SHEET,))
    salaries = review_salaries(
        catalog,
        (root / HISTORICAL_WAGES).read_bytes(),
        load_coverage_handoff(root).portfolio.sources,
    )
    columns = _adjacent(adjacent)
    salaried_sha = sha256(salaried.read_bytes()).hexdigest()
    medical_sha = sha256(medical.read_bytes()).hexdigest()
    results = [
        _comparison(ep, wage, columns[wage.candidate_id], salaried_sha, medical_sha)
        for row in salaries.values()
        if row.jurisdiction == "SA"
        for ep in (row.lower, row.upper)
        for wage in (ep.selected, *ep.alternatives)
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
    for name in ("root", "workbook", "salaried", "medical", "adjacent", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args(argv)
    receipt = replay(
        args.root,
        args.workbook,
        args.salaried,
        args.medical,
        args.adjacent,
    )
    content = json.dumps(receipt, indent=2, sort_keys=True)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(content + "\n")


if __name__ == "__main__":
    main()
