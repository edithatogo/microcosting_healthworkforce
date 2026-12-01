# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Candidate mapping for the original workbook's Medicare weighting inputs."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import TYPE_CHECKING

from microcosting_healthworkforce.workbook_tables import (
    ColumnMeaning,
    TableDefinition,
    extract_tables,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog
    from microcosting_healthworkforce.workbook_tables import ExtractedTable, TableCell

WORKBOOK_SHA256 = "c72a5f9d8a232ee559516978537a7efdd1aea6df55738e9d851840fff837ddca"


def weight_table_definitions(workbook_sha256: str) -> tuple[TableDefinition, ...]:
    """Identify historical observations and formulas, not workforce weights."""
    if workbook_sha256 != WORKBOOK_SHA256:
        msg = "Weight mapping requires the reviewed workbook SHA-256"
        raise ValueError(msg)
    sheet = "Medicare Enrolments"
    jurisdictions = ("NSW", "VIC", "QLD", "SA", "WA", "TAS", "ACT", "NT", "Australia")

    def measures(unit: str, role: str) -> tuple[ColumnMeaning, ...]:
        return (
            ColumnMeaning("A", "measure", None, "label"),
            *(
                ColumnMeaning(chr(ord("B") + i), name, unit, role)
                for i, name in enumerate(jurisdictions)
            ),
        )

    return (
        TableDefinition(
            "medicare_metadata",
            sheet,
            "A1:A3",
            "archived_candidate",
            "Original source and date labels",
        ),
        TableDefinition(
            "medicare_card_distribution",
            sheet,
            "A5:J17",
            "archived_candidate",
            "Cards by persons on card",
            measures("cards", "historical_reference"),
            (5,),
        ),
        TableDefinition(
            "medicare_total_cards",
            sheet,
            "A18:J18",
            "archived_candidate",
            "Total cards",
            measures("cards", "historical_reference"),
        ),
        TableDefinition(
            "medicare_persons",
            sheet,
            "A19:J21",
            "archived_candidate",
            "Eligible persons and persons on cards, distinguished by row label",
            measures("persons", "historical_reference"),
        ),
        TableDefinition(
            "medicare_persons_per_card",
            sheet,
            "A22:J22",
            "archived_candidate",
            "Average persons per card",
            measures("persons/card", "historical_reference"),
        ),
        TableDefinition(
            "medicare_method_notes",
            sheet,
            "A23:A28",
            "archived_candidate",
            "Method and historical caveats",
        ),
        TableDefinition(
            "medicare_system_change",
            sheet,
            "A29:B37",
            "archived_candidate",
            "Signed eligible-person count change for September 2005; note A28",
            (
                ColumnMeaning("A", "jurisdiction", None, "identity"),
                ColumnMeaning(
                    "B",
                    "eligible_persons_method_change",
                    "persons",
                    "historical_method_change",
                ),
            ),
            (29,),
        ),
        TableDefinition(
            "medicare_disclaimer",
            sheet,
            "A38:A41",
            "archived_candidate",
            "Historical source and disclaimer notes",
        ),
        TableDefinition(
            "weight_headers",
            "Weightings",
            "A1:H1",
            "archived_candidate",
            "Original display labels",
        ),
        TableDefinition(
            "weight_all_jurisdictions",
            "Weightings",
            "A2:B9",
            "archived_candidate",
            "Eligible persons in all eight jurisdictions",
            (
                ColumnMeaning("A", "jurisdiction", None, "identity"),
                ColumnMeaning(
                    "B",
                    "eligible_persons",
                    "persons",
                    "historical_reference",
                ),
            ),
        ),
        TableDefinition(
            "weight_five_state_formulas",
            "Weightings",
            "C2:D6",
            "archived_candidate",
            "Five-state selection and normalised fractions",
            (
                ColumnMeaning("C", "selected_eligible_persons", "persons", "formula"),
                ColumnMeaning("D", "five_state_fraction", "fraction", "formula"),
            ),
        ),
        TableDefinition(
            "weight_totals",
            "Weightings",
            "A10:C10",
            "archived_candidate",
            "Australia count and distinct five-state denominator",
            (
                ColumnMeaning("A", "label", None, "label"),
                ColumnMeaning(
                    "B",
                    "australian_eligible_persons",
                    "persons",
                    "historical_reference",
                ),
                ColumnMeaning("C", "five_state_denominator", "persons", "formula"),
            ),
        ),
        TableDefinition(
            "weight_reordered",
            "Weightings",
            "F2:H6",
            "archived_candidate",
            "Reordered five-state observations and fractions",
            (
                ColumnMeaning("F", "jurisdiction", None, "identity"),
                ColumnMeaning(
                    "G",
                    "eligible_persons",
                    "persons",
                    "historical_reference",
                ),
                ColumnMeaning("H", "five_state_fraction", "fraction", "formula"),
            ),
        ),
        TableDefinition(
            "weight_fraction_sum",
            "Weightings",
            "H7:H7",
            "archived_candidate",
            "Sum of reordered fractions",
            (ColumnMeaning("H", "fraction_sum", "fraction", "formula"),),
        ),
    )


@dataclass(frozen=True)
class EnrolmentCountComparison:
    """Keep the compared literal cells without claiming how they were copied."""

    jurisdiction: str
    enrolment: TableCell
    original: TableCell
    reordered: TableCell | None

    @property
    def original_matches(self) -> bool:
        """Compare the original weighting literal to its enrolment counterpart."""
        return self.enrolment.source.value == self.original.source.value

    @property
    def reordered_matches(self) -> bool | None:
        """Compare a selected literal, or retain absence for an unselected state."""
        if self.reordered is None:
            return None
        return self.enrolment.source.value == self.reordered.source.value


@dataclass(frozen=True)
class EnrolmentWeightComparison:
    """Historical count comparisons and original, unevaluated formula cells."""

    workbook_sha256: str
    counts: tuple[EnrolmentCountComparison, ...]
    original_five_state_jurisdictions: tuple[str, ...]
    reordered_five_state_jurisdictions: tuple[str, ...]
    original_five_state_total: int
    reordered_five_state_total: int
    eight_state_total: int
    australia_total: int
    selection_formulas: tuple[TableCell, ...]
    original_fraction_formulas: tuple[TableCell, ...]
    reordered_fraction_formulas: tuple[TableCell, ...]
    denominator_formula: TableCell
    fraction_sum_formula: TableCell


def _cell(
    tables: dict[str, ExtractedTable],
    table_id: str,
    coordinate: str,
) -> TableCell:
    matches = [item for item in tables[table_id].cells if item.coordinate == coordinate]
    if len(matches) != 1:
        msg = "Required historical weighting cell is missing or duplicated"
        raise ValueError(msg)
    return matches[0]


def _label(item: TableCell) -> str:
    value = item.source.value
    if (
        item.source.excel_type != "s"
        or not isinstance(value, str)
        or not value.strip()
        or value != value.strip()
    ):
        msg = "Historical weighting identity is not a literal label"
        raise ValueError(msg)
    return value


@dataclass(frozen=True)
class MedicareObservation:
    """An archived measure with its original row, header and value cells."""

    measure: str
    jurisdiction: str
    unit: str
    status: str
    measure_cell: TableCell
    jurisdiction_cell: TableCell
    value_cell: TableCell


@dataclass(frozen=True)
class MedicareObservations:
    """A workbook-bound, identity-keyed view of the historical source table."""

    workbook_sha256: str
    observations: Mapping[tuple[str, str], MedicareObservation]


def extract_medicare_observations(catalog: WorkbookCatalog) -> MedicareObservations:
    """Expose labelled counts and ratios without calculating or accepting them.

    The pinned workbook's jurisdiction headers and measure labels retain their
    source cells. Value cells, including any errors, formulas or absent caches,
    are returned as captured rather than converted into assumed observations.
    """
    extraction = extract_tables(catalog, weight_table_definitions(catalog.sha256))
    tables = {table.definition.table_id: table for table in extraction.tables}
    jurisdictions = ("NSW", "VIC", "QLD", "SA", "WA", "TAS", "ACT", "NT", "Australia")
    headers = tuple(
        _cell(tables, "medicare_card_distribution", f"{column}5")
        for column in "BCDEFGHIJ"
    )
    if tuple(_label(header) for header in headers) != jurisdictions:
        msg = "Historical Medicare jurisdiction identities have changed"
        raise ValueError(msg)

    sections = (
        ("medicare_card_distribution", range(6, 18), "cards"),
        ("medicare_total_cards", range(18, 19), "cards"),
        ("medicare_persons", range(19, 22), "persons"),
        ("medicare_persons_per_card", range(22, 23), "persons/card"),
    )
    observations: dict[tuple[str, str], MedicareObservation] = {}
    measures: set[str] = set()
    for table_id, rows, unit in sections:
        for row in rows:
            measure_cell = _cell(tables, table_id, f"A{row}")
            measure = _label(measure_cell)
            if measure.casefold() in measures:
                msg = "Duplicate historical Medicare measure identity"
                raise ValueError(msg)
            measures.add(measure.casefold())
            for column, jurisdiction, header in zip(
                "BCDEFGHIJ",
                jurisdictions,
                headers,
                strict=True,
            ):
                value_cell = _cell(tables, table_id, f"{column}{row}")
                if value_cell.unit != unit:
                    msg = "Historical Medicare measure unit has changed"
                    raise ValueError(msg)
                observations[measure, jurisdiction] = MedicareObservation(
                    measure=measure,
                    jurisdiction=jurisdiction,
                    unit=unit,
                    status=tables[table_id].definition.status,
                    measure_cell=measure_cell,
                    jurisdiction_cell=header,
                    value_cell=value_cell,
                )
    return MedicareObservations(catalog.sha256, MappingProxyType(observations))


def _count(item: TableCell) -> int:
    value = item.source.value
    if item.source.excel_type != "n" or type(value) is not int or value < 0:
        msg = "Historical enrolment count is not a nonnegative integer literal"
        raise ValueError(msg)
    return value


def _formula(
    tables: dict[str, ExtractedTable],
    table_id: str,
    coordinate: str,
) -> TableCell:
    item = _cell(tables, table_id, coordinate)
    if item.source.excel_type != "f" or not isinstance(item.source.value, str):
        msg = "Historical weighting formula is missing or not a formula"
        raise ValueError(msg)
    return item


def _selection_formula(tables: dict[str, ExtractedTable], row: int) -> TableCell:
    item = _formula(tables, "weight_five_state_formulas", f"C{row}")
    if item.source.value != f"=B{row}":
        msg = "Historical five-state selection formula has changed"
        raise ValueError(msg)
    return item


def _labelled_counts(
    tables: dict[str, ExtractedTable],
    label_table: str,
    value_table: str,
    coordinates: tuple[tuple[str, str], ...],
) -> dict[str, TableCell]:
    result: dict[str, TableCell] = {}
    for label_coordinate, value_coordinate in coordinates:
        name = _label(_cell(tables, label_table, label_coordinate))
        if name.casefold() in {existing.casefold() for existing in result}:
            msg = "Duplicate historical weighting jurisdiction"
            raise ValueError(msg)
        value = _cell(tables, value_table, value_coordinate)
        _count(value)
        result[name] = value
    return result


def compare_enrolment_weight_literals(
    catalog: WorkbookCatalog,
) -> EnrolmentWeightComparison:
    """Compare labelled counts in the pinned workbook without evaluating Excel.

    Equal literal values are a historical consistency check, not proof of
    copying, an accepted weighting method or an individual workforce exposure.
    Formulas and their cached values are returned exactly as recorded.
    """
    extraction = extract_tables(catalog, weight_table_definitions(catalog.sha256))
    tables = {table.definition.table_id: table for table in extraction.tables}
    if _label(_cell(tables, "medicare_persons", "A19")) != "Total eligible persons":
        msg = "Unexpected historical enrolment measure"
        raise ValueError(msg)
    enrolments = _labelled_counts(
        tables,
        "medicare_card_distribution",
        "medicare_persons",
        tuple((f"{column}5", f"{column}19") for column in "BCDEFGHIJ"),
    )
    originals = _labelled_counts(
        tables,
        "weight_all_jurisdictions",
        "weight_all_jurisdictions",
        tuple((f"A{row}", f"B{row}") for row in range(2, 10)),
    )
    australia = _label(_cell(tables, "weight_totals", "A10"))
    if australia != "Australia" or australia in originals:
        msg = "Unexpected historical Australia total identity"
        raise ValueError(msg)
    originals[australia] = _cell(tables, "weight_totals", "B10")
    _count(originals[australia])
    if set(enrolments) != set(originals):
        msg = "Enrolment and weighting jurisdictions do not match"
        raise ValueError(msg)
    reordered = _labelled_counts(
        tables,
        "weight_reordered",
        "weight_reordered",
        tuple((f"F{row}", f"G{row}") for row in range(2, 7)),
    )
    if australia in reordered or not set(reordered) <= set(originals):
        msg = "Invalid reordered weighting jurisdiction"
        raise ValueError(msg)
    counts = tuple(
        EnrolmentCountComparison(name, enrolments[name], original, reordered.get(name))
        for name, original in originals.items()
    )
    return EnrolmentWeightComparison(
        workbook_sha256=catalog.sha256,
        counts=counts,
        original_five_state_jurisdictions=tuple(originals)[:5],
        reordered_five_state_jurisdictions=tuple(reordered),
        original_five_state_total=sum(
            _count(item) for item in tuple(originals.values())[:5]
        ),
        reordered_five_state_total=sum(_count(item) for item in reordered.values()),
        eight_state_total=sum(
            _count(item) for name, item in originals.items() if name != australia
        ),
        australia_total=_count(originals[australia]),
        selection_formulas=tuple(
            _selection_formula(tables, row) for row in range(2, 7)
        ),
        original_fraction_formulas=tuple(
            _formula(tables, "weight_five_state_formulas", f"D{row}")
            for row in range(2, 7)
        ),
        reordered_fraction_formulas=tuple(
            _formula(tables, "weight_reordered", f"H{row}") for row in range(2, 7)
        ),
        denominator_formula=_formula(tables, "weight_totals", "C10"),
        fraction_sum_formula=_formula(tables, "weight_fraction_sum", "H7"),
    )
