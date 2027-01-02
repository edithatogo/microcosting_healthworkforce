# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Reconcile archived component proxies with the historical annual calculation."""

import argparse
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

from microcosting_healthworkforce.workbook_catalog import read_workbook_catalog
from microcosting_healthworkforce.workbook_component_mapping import (
    ComponentRecords,
    extract_component_records,
)
from microcosting_healthworkforce.workbook_component_shares import (
    DENOMINATOR_COLUMN,
    TOLERANCE,
    ComponentAmountComparison,
    ShareStatus,
    compare_component_amounts,
    component_comparison_status,
    read_component_base_rows,
)

# The calculation below describes this exact historical formula edition. A
# different edition needs a separate review before its terms can be labelled.
REVIEWED_FORMULAS_SHA256 = (
    "8f9f6d926e682c5c00ef8f3e3036579c5e07becd245ed28ea930c073d96b5fba"
)
_PRODUCTIVITY = "Grade(s)_Average productive time (%)"
_SALARY = "Base Salary_Mid-point"
_WEEKS = "Grade(s)_Annual Leave Entitlement (Weeks)"
_LOADING = "Grade(s)_Annual Leave Loading (%)"
_ALTERNATIVES = frozenset({"salary_lower", "salary_upper"})
_COMPONENTS = frozenset(
    {
        "salary_midpoint",
        "superannuation",
        "average_penalties",
        "public_holiday_penalty",
        "private_practice_loading",
        "retention_allowance",
        "sick_leave",
        "professional_development",
        "annual_leave",
        "leave_loading",
    },
)


@dataclass(frozen=True)
class AnnualBridgeComparison:
    """Retain a row's archive locations and the extra annual-model terms."""

    jurisdiction: str
    personnel: str
    component_cells: dict[str, str]
    adjusted_midpoint: str
    productive_time: str
    archived_total: str
    observed_extra: str
    extra_salary: str
    extra_leave_loading: str
    expected_extra: str
    absolute_difference: str
    status: ShareStatus


@dataclass(frozen=True)
class AnnualBridgeAudit:
    """Bind the comparison to the actual workbook, output and formula bytes."""

    workbook_sha256: str
    base_case_sha256: str
    formulas_sha256: str
    tolerance: str
    statuses: dict[str, int]
    comparisons: tuple[AnnualBridgeComparison, ...]
    passed: bool


def compare_annual_bridge(
    records: ComponentRecords,
    base_case: bytes,
    formulas: bytes,
) -> AnnualBridgeAudit:
    """Explain the historic bridge without accepting a rate or changing the model.

    The archive's ten midpoint proxies exclude alternative salary bounds. For
    the reviewed formula edition, its raw annual total also contains another
    salary-sized term and a salary-times-leave-times-loading interaction.
    Productive time adjusts the whole raw amount. This comparison does not
    decide whether either historical term is an appropriate personnel cost.
    """
    formula_hash = sha256(formulas).hexdigest()
    if formula_hash != REVIEWED_FORMULAS_SHA256:
        msg = "The supplied formula edition has not been reviewed for this bridge"
        raise ValueError(msg)
    amounts = compare_component_amounts(records, base_case)
    rows = read_component_base_rows(base_case, require_midpoint=True)
    grouped: dict[tuple[str, str], dict[str, ComponentAmountComparison]] = defaultdict(
        dict,
    )
    for item in amounts.comparisons:
        grouped[(item.jurisdiction, item.personnel)][item.component] = item
    comparisons: list[AnnualBridgeComparison] = []
    for (jurisdiction, personnel), components in sorted(grouped.items()):
        if components.keys() != _COMPONENTS | _ALTERNATIVES:
            msg = "Annual bridge requires all reviewed component columns"
            raise ValueError(msg)
        row = rows[(jurisdiction, personnel)]
        try:
            productivity = Fraction(row[_PRODUCTIVITY])
            adjusted = Fraction(row[DENOMINATOR_COLUMN])
            salary = Fraction(row[_SALARY])
            weeks = Fraction(row[_WEEKS])
            loading = Fraction(row[_LOADING])
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as error:
            msg = "Annual bridge requires finite cost, productive time and inputs"
            raise ValueError(msg) from error
        if productivity <= 0:
            msg = "Annual bridge requires positive productive time"
            raise ValueError(msg)
        selected = {name: components[name] for name in sorted(_COMPONENTS)}
        values = (Fraction(item.amount) for item in selected.values())
        archived_total = sum(values, Fraction())
        observed_extra = adjusted * productivity - archived_total
        extra_loading = salary * weeks * loading / 52
        expected_extra = salary + extra_loading
        status = component_comparison_status(observed_extra, expected_extra)
        if any(item.status == "different" for item in components.values()):
            status = "different"
        comparisons.append(
            AnnualBridgeComparison(
                jurisdiction=jurisdiction,
                personnel=personnel,
                component_cells={
                    name: item.amount_cell for name, item in selected.items()
                },
                adjusted_midpoint=str(adjusted),
                productive_time=str(productivity),
                archived_total=str(archived_total),
                observed_extra=str(observed_extra),
                extra_salary=str(salary),
                extra_leave_loading=str(extra_loading),
                expected_extra=str(expected_extra),
                absolute_difference=str(abs(observed_extra - expected_extra)),
                status=status,
            ),
        )
    statuses: dict[str, int] = dict(Counter(item.status for item in comparisons))
    return AnnualBridgeAudit(
        workbook_sha256=amounts.workbook_sha256,
        base_case_sha256=amounts.base_case_sha256,
        formulas_sha256=formula_hash,
        tolerance=str(TOLERANCE),
        statuses=statuses,
        comparisons=tuple(comparisons),
        passed="different" not in statuses,
    )


def main(argv: list[str] | None = None) -> int:
    """Write a private, fingerprint-bound report without replacing old output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--base-case", type=Path, required=True)
    parser.add_argument("--formulas", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    records = extract_component_records(read_workbook_catalog(args.workbook))
    report = compare_annual_bridge(
        records,
        args.base_case.read_bytes(),
        args.formulas.read_bytes(),
    )
    with args.output.open("x", encoding="utf-8") as target:
        json.dump(asdict(report), target, indent=2)
        target.write("\n")
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
