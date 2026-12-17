# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Load a versioned candidate workbook profile without accepting its values."""

from dataclasses import dataclass
from importlib.resources import files
from typing import TYPE_CHECKING

from openpyxl.worksheet.cell_range import CellRange
from pydantic import BaseModel, ConfigDict, Field

from microcosting_healthworkforce.workbook_tables import (
    ColumnMeaning,
    TableDefinition,
    TableExtraction,
    extract_tables,
)

if TYPE_CHECKING:
    from microcosting_healthworkforce.workbook_catalog import WorkbookCatalog


PRICE_ROLES = (
    "Lab technician",
    "Medical scientist",
    "Admin staff",
    "Bioinformatics staff",
    "Pathologists",
)


@dataclass(frozen=True)
class RegionCoverage:
    """Connect one physical region to its candidate section identities."""

    sheet: str
    area: str
    table_ids: tuple[str, ...]


@dataclass(frozen=True)
class CandidateReconciliation:
    """Preserve the extracted tables and their verified physical coverage."""

    extraction: TableExtraction
    regions: tuple[RegionCoverage, ...]


class CandidateColumn(BaseModel):
    """One provisional column meaning; absent units remain unresolved."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    column: str
    name: str
    unit: str | None
    role: str


class CandidateTable(BaseModel):
    """One explicitly scoped physical or candidate semantic section."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    table_id: str
    sheet: str
    area: str
    status: str
    purpose: str
    columns: list[CandidateColumn]
    header_rows: list[int]

    def definition(self) -> TableDefinition:
        """Convert metadata into the lossless table extraction contract."""
        return TableDefinition(
            self.table_id,
            self.sheet,
            self.area,
            self.status,
            self.purpose,
            tuple(ColumnMeaning(**column.model_dump()) for column in self.columns),
            tuple(self.header_rows),
        )


class CandidateProfile(BaseModel):
    """A candidate coordinate profile, distinct from an accepted release."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    workbook_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    definitions: list[CandidateTable]
    empty_sheets: list[str]
    unassigned: list[list[str]]
    limitations: str

    def table_definitions(self, workbook_sha256: str) -> tuple[TableDefinition, ...]:
        """Apply coordinates only to the exact source workbook."""
        if workbook_sha256 != self.workbook_sha256:
            msg = "Candidate profile requires the reviewed workbook SHA-256"
            raise ValueError(msg)
        return tuple(table.definition() for table in self.definitions)

    def reconcile(self, catalog: WorkbookCatalog) -> CandidateReconciliation:
        """Check the pinned profile against the actual cells and physical regions."""
        extraction = extract_tables(catalog, self.table_definitions(catalog.sha256))
        expected_unassigned = tuple(tuple(cell) for cell in self.unassigned)
        expected_empty_sheets = tuple(self.empty_sheets)
        if (
            extraction.empty_sheets != expected_empty_sheets
            or extraction.unassigned != expected_unassigned
        ):
            msg = "Candidate profile cell or empty-sheet dispositions have changed"
            raise ValueError(msg)

        areas = {
            sheet.name: {area: CellRange(area) for area in sheet.regions}
            for sheet in catalog.sheets
        }
        sections: dict[tuple[str, str], list[str]] = {
            (sheet, area): [] for sheet, regions in areas.items() for area in regions
        }
        for table in extraction.tables:
            definition = table.definition
            scope = CellRange(definition.area)
            parents = [
                area
                for area, bounds in areas[definition.sheet].items()
                if scope.issubset(bounds)
            ]
            if len(parents) != 1:
                msg = (
                    "Candidate section must belong to one physical region: "
                    f"{definition.table_id}"
                )
                raise ValueError(msg)
            if any(
                not (cell.role and cell.column_name)
                and cell.source.row not in definition.header_rows
                for cell in table.cells
            ):
                msg = f"Missing column disposition: {definition.table_id}"
                raise ValueError(msg)
            sections[definition.sheet, parents[0]].append(definition.table_id)
        if any(not table_ids for table_ids in sections.values()):
            msg = "Every physical region requires a candidate section"
            raise ValueError(msg)

        return CandidateReconciliation(
            extraction,
            tuple(
                RegionCoverage(sheet, area, tuple(table_ids))
                for (sheet, area), table_ids in sections.items()
            ),
        )


def load_candidate_profile() -> CandidateProfile:
    """Read bundled metadata; raw workbook contents are not included."""
    content = (
        files("microcosting_healthworkforce")
        .joinpath("workbook_candidate_profile.json")
        .read_text(
            encoding="utf-8",
        )
    )
    return CandidateProfile.model_validate_json(content)
