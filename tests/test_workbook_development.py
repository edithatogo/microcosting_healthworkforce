# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Verify workbook evidence without promoting a reimbursement or funding limit."""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.successor_bundle import main
from microcosting_healthworkforce.workbook_catalog import (
    WorkbookCatalog,
    read_workbook_catalog,
)
from microcosting_healthworkforce.workbook_development import review_development
from tests.checks import assert_that

_ROOT = Path(__file__).resolve().parents[1]
_WORKBOOK = _ROOT / "data/Labour Model - v3, 20240328.xlsx"
_OBJECT = TypeAdapter(dict[str, JsonValue])


@pytest.fixture(scope="module")
def catalog() -> WorkbookCatalog:
    """Read only the price sheet for input rejection checks."""
    return read_workbook_catalog(_WORKBOOK, sheet_names=("Labour - Prices",))


@pytest.fixture(scope="module")
def sources() -> SourceRegistry:
    """Exercise the real source registry, including both agreement editions."""
    return load_coverage_handoff(_ROOT).portfolio.sources


def test_pathologist_development_comparison(tmp_path: Path) -> None:
    """Four numeric matches leave one annual cap conflict and five open scopes."""
    output = tmp_path / "candidate.json"
    main(
        [
            "--root",
            str(_ROOT),
            "--workbook",
            str(_WORKBOOK),
            "--development-crosswalk",
            "--output",
            str(output),
        ],
    )
    data = _OBJECT.validate_python(_OBJECT.validate_json(output.read_bytes())["data"])
    assert_that("published_allowance_batches" not in data)
    assert_that("published_funding_candidates" not in data)
    all_rows = TypeAdapter(list[dict[str, JsonValue]]).validate_python(
        data["development_crosswalk"],
    )
    assert_that(
        [r["cell"] for r in all_rows]
        == [f"R{i}" for first in (4, 10, 16, 22, 28) for i in range(first, first + 5)],
    )
    rows = [r for r in all_rows if r["personnel"] == "Pathologists"]
    assert_that(
        [
            (
                r["cell"],
                r["jurisdiction"],
                r["basis"],
                r["workbook_aud"],
                r["reference_aud"],
                r["difference_aud"],
                r["comparison"],
            )
            for r in rows
        ]
        == [
            ("R8", "VIC", "reimbursement_cap", "29000.16", "29000.16", "0.00", "equal"),
            (
                "R14",
                "SA",
                "reimbursement_cap",
                "26000.00",
                "22000.00",
                "4000.00",
                "different",
            ),
            (
                "R20",
                "NSW",
                "funding_allocation",
                "38000.00",
                "38000.00",
                "0.00",
                "equal",
            ),
            ("R26", "QLD", "paid_allowance", "21500.00", "21500.00", "0.00", "equal"),
            ("R32", "WA", "paid_allowance", "28909.00", "28909.00", "0.00", "equal"),
        ],
    )
    assert_that(
        all(
            r["sheet"] == "Labour - Prices"
            and r["unit"] == "AUD/year"
            and r["default_costing"] == "excluded"
            and r["applicability"] == "unresolved"
            and r["evidence_needed"]
            and r["sources"]
            for r in rows
        ),
    )
    agreements = TypeAdapter(list[dict[str, str]]).validate_python(rows[3]["sources"])
    assert_that(
        [ref["source_id"] for ref in agreements]
        == [
            "qld-medical-officers-agreement-5-reprint-2020",
            "qld-medical-officers-agreement-6-2022",
        ],
    )


def test_wa_development_requires_both_editions_and_an_arrangement_review(
    sources: SourceRegistry,
    catalog: WorkbookCatalog,
) -> None:
    """The same printed amount is one reference, with a conditional pay basis."""
    rows = [r for r in review_development(catalog, sources) if r["cell"] == "R32"]
    (wa,) = rows
    editions = TypeAdapter(list[dict[str, str]]).validate_python(wa["sources"])
    original, varied = editions
    assert_that(
        original["source_id"]
        == "wa-health-ama-medical-practitioners-agreement-2022-registered",
    )
    assert_that(
        original["sha256"]
        == "b5875a85dce3b21fde75f23950fd122356ec1a67bcbc5fdeeb9fcd0957d0de16",
    )
    assert_that("36" in original["citation"] and "38" in varied["citation"])
    assert_that(original["sha256"] != varied["sha256"])
    assert_that("27(13)" in str(wa["evidence_needed"]))
    assert_that("no election" in str(wa["evidence_needed"]))
    for edition in editions:
        altered = SourceRegistry(
            records=tuple(
                r.model_copy(update={"sha256": "0" * 64})
                if r.source_id == edition["source_id"]
                else r
                for r in sources.records
            ),
        )
        with pytest.raises(ValueError, match="R32"):
            review_development(catalog, altered)


def test_other_development_inputs(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Four repeated numbers and sixteen zeros supply no automatic costs."""
    rows = review_development(catalog, sources)
    remaining = {r["cell"]: r for r in rows if r["personnel"] != "Pathologists"}
    assert_that(
        all(
            r["default_costing"] == "excluded"
            and r["applicability"] == "unresolved"
            and r["difference_aud"] is None
            and r["reference_unit"] is None
            and r["evidence_needed"]
            for r in remaining.values()
        ),
    )
    for k, marker in {
        "R22": "clinical assistant",
        "R23": "HP2",
        "R24": "administration",
        "R25": "bioinformatics",
    }.items():
        r = remaining.pop(k)
        assert_that(marker in str(r["evidence_needed"]))
        assert_that("C42" in str(r["evidence_needed"]))
        assert_that(r["reference_aud"] == r["workbook_aud"] == "1826.00")
        assert_that(
            r["comparison"] == "same_number" and r["basis"] == "allowance_table",
        )
        refs = TypeAdapter(list[dict[str, str]]).validate_python(r["sources"])
        assert_that(
            [row["source_id"] for row in refs]
            == ["qld-health-hpdo-agreement-3-2019", "qld-health-c42-2022-06"],
        )
    assert_that(
        all(
            r["workbook_aud"] == "0.00"
            and r["reference_aud"] is None
            and r["sources"]
            and r["basis"] == "recorded_zero"
            and r["comparison"] == "unassessed"
            for r in remaining.values()
        ),
    )


def test_zeros_trace_conditions_without_using_them_as_cash(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Check edition and stream boundaries, including the two unconfirmed jobs."""
    refs = {
        r["cell"]: [
            s["source_id"]
            for s in TypeAdapter(list[dict[str, str]]).validate_python(r["sources"])
        ]
        for r in review_development(catalog, sources)
        if r["basis"] == "recorded_zero"
    }
    assert_that("vcgs-2022-technician-comparator" in refs["R4"])
    assert_that("vcgs-2021-bioinformatics-comparator" in refs["R7"])
    assert_that(refs["R5"] == ["vic-medical-scientists-agreement-2021-2025"])
    assert_that(refs["R6"] == ["vic-health-allied-admin-agreement-2021-2025"])
    assert_that(
        refs["R10"]
        == refs["R12"]
        == refs["R13"]
        == ["sa-public-salaried-agreement-2021"],
    )
    assert_that(refs["R11"] == [*refs["R10"], "sa-medical-scientists-swc-2022"])
    policy = "nsw-pd2022-006-leave"
    assert_that(
        refs["R16"]
        == refs["R17"]
        == refs["R19"]
        == ["nsw-industrial-gazette-2022-11-04", policy],
    )
    assert_that(refs["R18"] == [*refs["R16"], "nsw-health-admin-award-2022"])
    assert_that(
        all(
            refs[f"R{i}"] == ["wa-pacts-2020-agreement", "wa-pacts-2022-agreement"]
            for i in range(28, 32)
        ),
    )
    without_policy = sources.model_copy(
        update={"records": tuple(r for r in sources.records if r.source_id != policy)},
    )
    with pytest.raises(ValueError, match="R16 requires"):
        review_development(catalog, without_policy)


def test_development_comparison_requires_the_dated_policy(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """A newer C42 example cannot stand in for the workbook period."""
    without_policy = sources.model_copy(
        update={
            "records": tuple(
                r for r in sources.records if r.source_id != "qld-health-c42-2022-06"
            ),
        },
    )
    with pytest.raises(ValueError, match="R22 requires"):
        review_development(catalog, without_policy)


def test_medical_agreement_changeover(sources: SourceRegistry) -> None:
    """Keep nominal expiry, replacement and retrospective rate dates separate."""
    records = {r.source_id: r for r in sources.records}
    old = records["qld-medical-officers-agreement-5-reprint-2020"]
    new = records["qld-medical-officers-agreement-6-2022"]
    assert_that(old.nominal_expiry == date(2022, 6, 30))
    assert_that(
        old.effective_to == new.approved_on == new.effective_from == date(2023, 6, 2),
    )
    assert_that(new.supersedes == (old.source_id,))
    assert_that(old.applicability == new.applicability == "unresolved")


@pytest.mark.parametrize(
    "change",
    [
        {"sha256": "0" * 64},
        {"authority": "secondary"},
        {"jurisdiction": "NSW"},
    ],
)
def test_reject_source_drift(
    sources: SourceRegistry,
    catalog: WorkbookCatalog,
    change: dict[str, str],
) -> None:
    """A matching amount from the earlier agreement cannot mask a changed edition."""
    altered = SourceRegistry(
        records=tuple(
            r.model_copy(update=change)
            if r.source_id == "qld-medical-officers-agreement-6-2022"
            else r
            for r in sources.records
        ),
    )
    with pytest.raises(ValueError, match="primary"):
        review_development(catalog, altered)


def test_reject_unreviewed_workbook(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Even a plausible cell must belong to the reviewed study."""
    with pytest.raises(ValueError, match="workbook"):
        review_development(replace(catalog, sha256="0" * 64), sources)
    (sheet,) = catalog.sheets
    cells = tuple(
        replace(c, value=1) if c.coordinate == "R4" else c for c in sheet.cells
    )
    with pytest.raises(ValueError, match="R4"):
        review_development(
            replace(catalog, sheets=(replace(sheet, cells=cells),)),
            sources,
        )
    for address, value in (
        ("R14", True),
        ("A14", "VIC"),
        ("B14", "Scientists"),
        ("R14", "26000"),
        ("R14", 26000.001),
    ):
        cells = tuple(
            replace(c, value=value) if c.coordinate == address else c
            for c in sheet.cells
        )
        with pytest.raises(ValueError, match="R14"):
            review_development(
                replace(catalog, sheets=(replace(sheet, cells=cells),)),
                sources,
            )
