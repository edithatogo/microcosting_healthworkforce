# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Trace historical costing inputs to successor fields and evidence gaps."""

import json
from dataclasses import asdict, dataclass
from hashlib import sha256
from types import MappingProxyType
from typing import TYPE_CHECKING, Literal

from openpyxl.utils.cell import column_index_from_string

from microcosting_healthworkforce.config import (
    EXPECTED_STATE_ROLE_ROWS,
    LABOUR_PRICES_SHEET,
)
from microcosting_healthworkforce.contracts import (
    FORMULA_ADAPTER,
    dsa_changes,
    validate_dsa_scenarios,
)
from microcosting_healthworkforce.psa_simulation import SCENARIO_ADAPTER
from microcosting_healthworkforce.workbook_profile import load_candidate_profile

if TYPE_CHECKING:
    from pathlib import Path

    from microcosting_healthworkforce.workbook_catalog import (
        CellRecord,
        WorkbookCatalog,
    )
    from microcosting_healthworkforce.workbook_tables import TableExtraction

type Disposition = Literal[
    "source_required",
    "scenario_only",
    "historical_only",
    "unresolved",
]
type CellState = Literal[
    "blank",
    "literal",
    "cached",
    "uncached_formula",
    "excel_error",
]
_PRIMARY_TABLES = frozenset(f"WS01-R{number:02d}-inputs" for number in range(1, 6))
_PRIMARY_HEADERS = 3


@dataclass(frozen=True)
class FieldReview:
    """State what can use a field and which evidence is still required."""

    disposition: Disposition
    successor: str
    evidence_needed: str
    parameter: str | None = None


_FIELDS = {
    "D": FieldReview(
        "source_required",
        "SourceRecord",
        "Instrument edition and clause",
    ),
    "E": FieldReview(
        "source_required",
        "SourceRecord",
        "Employer, grade and pay point",
    ),
    "F": FieldReview(
        "historical_only",
        "Workbook rationale",
        "Scientific prior evidence",
    ),
    "G": FieldReview(
        "source_required",
        "SourceRecord",
        "Held source and applicable clause",
    ),
    "H": FieldReview(
        "source_required",
        "Condition",
        "Dated pay basis and applicability",
    ),
    "I": FieldReview("historical_only", "Workbook projection", "Source effective date"),
    "J": FieldReview(
        "source_required",
        "ContributionRule",
        "Dated rate, earnings basis and cap",
        "super_rate",
    ),
    "K": FieldReview(
        "source_required",
        "Condition.paid_hours",
        "Ordinary hours, employment fraction and paid period",
        "hours_per_week",
    ),
    "L": FieldReview(
        "scenario_only",
        "CapacityScenarioInputs",
        "Productive time and non-overlapping losses",
        "productive_time_factor",
    ),
    "M": FieldReview(
        "scenario_only",
        "Roster costing scenario",
        "Eligible shifts, quantities and applicable rules",
        "avg_penalties",
    ),
    "N": FieldReview(
        "scenario_only",
        "Holiday costing scenario",
        "Applicable calendar, worked hours and penalty rule",
        "pub_holiday_penalty",
    ),
    "O": FieldReview(
        "source_required",
        "PrivatePracticeComparison",
        "Eligible appointment, option and calculation basis",
        "private_practice_loading",
    ),
    "P": FieldReview(
        "source_required",
        "Condition",
        "Eligibility, rate basis and included components",
        "retention_allowance",
    ),
    "Q": FieldReview(
        "scenario_only",
        "CapacityScenarioInputs",
        "Observed leave and separately declared cover",
        "sick_leave",
    ),
    "R": FieldReview(
        "source_required",
        "Condition",
        "Dated amount, employment basis and eligibility",
        "professional_development_allowance",
    ),
    "S": FieldReview(
        "source_required",
        "PaidLeavePolicy",
        "Applicable leave entitlement and debit convention",
        "annual_leave_weeks",
    ),
    "T": FieldReview(
        "source_required",
        "Leave costing policy",
        "Eligible earnings, loading and any alternative",
        "annual_leave_loading",
    ),
    "U": FieldReview(
        "scenario_only",
        "Workbook projection",
        "Applicable wage schedule and change date",
    ),
    "V": FieldReview(
        "source_required",
        "Condition.salary",
        "Verified lower endpoint and instrument scope",
    ),
    "W": FieldReview(
        "historical_only",
        "Legacy salary midpoint",
        "Selected salary condition for the actual pay point",
        "base_salary",
    ),
    "X": FieldReview(
        "source_required",
        "Condition.salary",
        "Verified upper endpoint and instrument scope",
    ),
}
ASSUMPTION_ROWS = MappingProxyType({"N": 2, "Q": 3, "U": 4, "S": 5, "R": 6})
_VARIANT_ROLES = frozenset(
    {
        "archived_aggregate_input",
        "archived_scenario_input",
        "assumption_note",
        "enrolment_weight",
        "historical_method_change",
        "sensitivity_input",
        "source_description",
        "source_reference",
        "unresolved_historical_value",
    },
)
_VARIANT_VALUE_SHEETS = frozenset(
    {
        "Labour - Prices (Fixed header)",
        "Labour - Prices (WM)",
        "Sum Cost Comp",
    },
)
_HISTORICAL_VARIANT = FieldReview(
    "historical_only",
    "Workbook variant",
    "Applicable source, units and calculation basis for any successor use",
)
_UNRESOLVED_VARIANT = FieldReview(
    "unresolved",
    "Historical evidence gap",
    "Original purpose and calculation or source",
)


@dataclass(frozen=True)
class CellLink:
    """Keep the original cell address and the state of its raw or cached value."""

    sheet: str
    coordinate: str
    state: CellState


@dataclass(frozen=True)
class WorkbookField:
    """Group one reviewed field's pinned workbook locations and intended use."""

    column: str
    name: str
    role: str
    unit: str | None
    review: FieldReview
    cells: tuple[CellLink, ...]
    rationale: tuple[CellLink, ...]


@dataclass(frozen=True)
class ConfigurationLink:
    """Identify a record or input by JSON Pointer within a bound file."""

    pointer: str
    use: str
    parameter: str | None = None
    unit: str | None = None


@dataclass(frozen=True)
class ConfigurationLineage:
    """Trace records without copying the calculation or source values."""

    filename: str
    sha256: str
    links: tuple[ConfigurationLink, ...]


@dataclass(frozen=True)
class WorkbookInputLineage:
    """Private input crosswalk. It contains no approved costing values."""

    workbook_sha256: str
    fields: tuple[WorkbookField, ...]
    variants: tuple[WorkbookField, ...]
    configurations: tuple[ConfigurationLineage, ...]
    schema_version: Literal[1] = 1

    def cells_by_address(self) -> dict[tuple[str, str], tuple[WorkbookField, CellLink]]:
        """Index each reviewed field cell, rejecting ambiguous interpretations."""
        cells: dict[tuple[str, str], tuple[WorkbookField, CellLink]] = {}
        for field in (*self.fields, *self.variants):
            for cell in field.cells:
                key = (cell.sheet, cell.coordinate)
                if key in cells:
                    msg = "Duplicate cell in workbook input crosswalk"
                    raise ValueError(msg)
                cells[key] = (field, cell)
        return cells

    def sha256(self) -> str:
        """Fingerprint the complete reviewed crosswalk and configuration links."""
        encoded = json.dumps(
            asdict(self),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        return sha256(encoded).hexdigest()


def _cell_state(cell: CellRecord | None) -> CellState:
    if cell is None:
        return "blank"
    if cell.excel_type == "e" or cell.cached_type == "e":
        return "excel_error"
    if cell.excel_type == "f":
        return "uncached_formula" if cell.cached is None else "cached"
    return "literal"


def _workbook_fields(
    extraction: TableExtraction,
) -> tuple[WorkbookField, ...]:
    primary = [
        table
        for table in extraction.tables
        if table.definition.table_id in _PRIMARY_TABLES
    ]
    rows = [
        cell.source.row
        for table in primary
        for cell in table.cells
        if cell.column_name == "jurisdiction_or_aggregate"
    ]
    if (
        len(set(rows)) != EXPECTED_STATE_ROLE_ROWS
        or len(rows) != EXPECTED_STATE_ROLE_ROWS
    ):
        msg = "Primary workforce fields require 25 distinct source rows"
        raise ValueError(msg)
    cells = {
        (table.definition.sheet, cell.coordinate): cell.source
        for table in extraction.tables
        if table.definition.sheet in {LABOUR_PRICES_SHEET, "Assumptions"}
        for cell in table.cells
    }
    # The profile supplies units even for genuinely blank cells.
    columns = {
        column.column: column
        for table in extraction.tables
        if table.definition.table_id in {"WS01-R01-inputs", "WS01-R01-year0"}
        for column in table.definition.columns
    }

    def link(sheet: str, coordinate: str) -> CellLink:
        return CellLink(sheet, coordinate, _cell_state(cells.get((sheet, coordinate))))

    result: list[WorkbookField] = []
    for column, review in _FIELDS.items():
        meaning = columns[column]
        note_row = ASSUMPTION_ROWS.get(column)
        rationale = (
            (link("Assumptions", f"A{note_row}"), link("Assumptions", f"B{note_row}"))
            if note_row is not None
            else ()
        )
        result.append(
            WorkbookField(
                column=column,
                name=meaning.name,
                role=meaning.role,
                unit=meaning.unit,
                review=review,
                cells=tuple(
                    link(LABOUR_PRICES_SHEET, f"{column}{row}") for row in rows
                ),
                rationale=rationale,
            ),
        )
    return tuple(result)


def _retained_variants(extraction: TableExtraction) -> tuple[WorkbookField, ...]:
    """Use the profile's units and source roles for other input variants."""
    fields: list[WorkbookField] = []
    for table in extraction.tables:
        definition = table.definition
        if definition.table_id in _PRIMARY_TABLES:
            continue
        for meaning in definition.columns:
            historical_value = (
                definition.sheet in _VARIANT_VALUE_SHEETS
                and meaning.role in {"value", "historical_literal"}
            )
            if not historical_value and meaning.role not in _VARIANT_ROLES:
                continue
            column = column_index_from_string(meaning.column)
            cells = tuple(
                CellLink(definition.sheet, cell.coordinate, _cell_state(cell.source))
                for cell in table.cells
                if cell.source.column == column and cell.role == meaning.role
            )
            if cells:
                fields.append(
                    WorkbookField(
                        column=meaning.column,
                        name=meaning.name,
                        role=meaning.role,
                        unit=meaning.unit,
                        review=(
                            _UNRESOLVED_VARIANT
                            if meaning.role == "unresolved_historical_value"
                            else _HISTORICAL_VARIANT
                        ),
                        cells=cells,
                        rationale=(),
                    ),
                )
    return tuple(fields)


def _formula_links(
    data: bytes,
    bindings: dict[str, str],
    units: dict[str, str],
) -> tuple[ConfigurationLink, ...]:
    document = FORMULA_ADAPTER.validate_json(data)
    links = [
        ConfigurationLink(f"/formulas/{index}", "historical_formula")
        for index, _ in enumerate(document["formulas"])
    ]
    midpoint = [
        output
        for output in document["outputs"]
        if output["name"] == "Calculated_Cost_Mid"
    ]
    if len(midpoint) != 1 or midpoint[0].get("parameter_mapping") != bindings:
        msg = "Legacy midpoint bindings do not match the reviewed workbook fields"
        raise ValueError(msg)
    for index, output in enumerate(document["outputs"]):
        links.append(ConfigurationLink(f"/outputs/{index}", "historical_output"))
        for parameter, column in output.get("parameter_mapping", {}).items():
            if bindings.get(parameter) != column:
                msg = f"Unreviewed workbook binding for {parameter}"
                raise ValueError(msg)
            links.append(
                ConfigurationLink(
                    f"/outputs/{index}/parameter_mapping/{parameter}",
                    "workbook_binding",
                    parameter,
                    units[parameter],
                ),
            )
    return tuple(links)


def _parameter_unit(parameter: str, units: dict[str, str]) -> str:
    if parameter not in units:
        msg = f"Scenario parameter has no reviewed workbook binding: {parameter}"
        raise ValueError(msg)
    return units[parameter]


def _scenario_links(
    dsa_data: bytes,
    psa_data: bytes,
    units: dict[str, str],
) -> tuple[tuple[ConfigurationLink, ...], tuple[ConfigurationLink, ...]]:
    dsa: list[ConfigurationLink] = []
    for index, scenario in enumerate(validate_dsa_scenarios(json.loads(dsa_data))):
        dsa.append(ConfigurationLink(f"/{index}", "historical_sensitivity"))
        for position, (parameter, change) in enumerate(dsa_changes(scenario)):
            path = f"variations/{position}" if "variations" in scenario else "variation"
            unit = _parameter_unit(parameter, units)
            dsa.append(
                ConfigurationLink(
                    f"/{index}/{path}/value",
                    change["type"],
                    parameter,
                    "fraction" if change["type"] == "percentage" else unit,
                ),
            )
    psa: list[ConfigurationLink] = []
    for index, scenario in enumerate(SCENARIO_ADAPTER.validate_json(psa_data)):
        parameter = scenario.parameter_to_vary
        unit = _parameter_unit(parameter, units)
        distribution = scenario.distribution
        psa.append(
            ConfigurationLink(f"/{index}", "exploratory_distribution", parameter, unit),
        )
        for name, info in type(distribution).model_fields.items():
            if name == "kind":
                continue
            psa.append(
                ConfigurationLink(
                    f"/{index}/distribution/{info.alias or name}",
                    distribution.kind,
                    parameter,
                    "dimensionless" if name == "shape" else unit,
                ),
            )
    return tuple(dsa), tuple(psa)


def trace_workbook_inputs(
    catalog: WorkbookCatalog,
    configuration_dir: Path,
) -> WorkbookInputLineage:
    """Bind the reviewed workbook and original configuration fields by hash."""
    extraction = load_candidate_profile().reconcile(catalog).extraction
    fields = _workbook_fields(extraction)
    primary = next(
        sheet for sheet in catalog.sheets if sheet.name == LABOUR_PRICES_SHEET
    )
    headers = {
        cell.coordinate: cell.value
        for cell in primary.cells
        if cell.row == _PRIMARY_HEADERS
    }
    bindings: dict[str, str] = {}
    units: dict[str, str] = {}
    for field in fields:
        parameter = field.review.parameter
        if parameter is None:
            continue
        if field.unit is None:
            msg = f"Missing reviewed unit for workbook parameter: {parameter}"
            raise ValueError(msg)
        bindings[parameter] = (
            "Base Salary_Mid-point"
            if field.column == "W"
            else f"Grade(s)_{headers[f'{field.column}{_PRIMARY_HEADERS}']}"
        )
        units[parameter] = field.unit
    names = ("formulas.json", "dsa_scenarios.json", "psa_scenarios.json")
    formula, dsa, psa = ((configuration_dir / name).read_bytes() for name in names)
    dsa_links, psa_links = _scenario_links(dsa, psa, units)
    return WorkbookInputLineage(
        catalog.sha256,
        fields,
        _retained_variants(extraction),
        tuple(
            ConfigurationLineage(name, sha256(data).hexdigest(), links)
            for name, data, links in zip(
                names,
                (formula, dsa, psa),
                (_formula_links(formula, bindings, units), dsa_links, psa_links),
                strict=True,
            )
        ),
    )
