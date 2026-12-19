# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Keep historical comparisons, competing grades and gaps separate from prices."""

import sys
from dataclasses import replace
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from microcosting_healthworkforce import source_coverage_handoff
from microcosting_healthworkforce.condition_candidates import PublishedWageCandidates
from microcosting_healthworkforce.source_coverage_handoff import (
    load_coverage_handoff,
)
from microcosting_healthworkforce.source_coverage_handoff import (
    main as coverage_main,
)
from microcosting_healthworkforce.successor_bundle import main
from microcosting_healthworkforce.workbook_catalog import (
    WorkbookCatalog,
    read_workbook_catalog,
)
from microcosting_healthworkforce.workbook_salaries import (
    HISTORICAL_WAGES,
    SalaryRow,
    SalarySearch,
    find_salary_matches,
    review_salaries,
    salary_match_weights,
)
from tests.checks import assert_that
lazy from microcosting_healthworkforce.source_registry import SourceRegistry

_ROOT = Path(__file__).resolve().parents[1]
_BOOK = _ROOT / "data" / "Labour Model - v3, 20240328.xlsx"
_INPUT = (_ROOT / HISTORICAL_WAGES).read_bytes()
_DOC = TypeAdapter(dict[str, JsonValue])


@pytest.fixture(scope="module")
def catalog() -> WorkbookCatalog:
    """Use only the price sheet from the reviewed workbook."""
    return read_workbook_catalog(_BOOK, sheet_names=("Labour - Prices",))


@pytest.fixture(scope="module")
def sources() -> SourceRegistry:
    """Read the reviewed source editions."""
    return load_coverage_handoff(_ROOT).portfolio.sources


def test_historical_comparisons(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Compare both endpoints once, even when two grades give the same amount."""
    rows = review_salaries(catalog, _INPUT, sources)
    endpoints = [e for r in rows.values() for e in (r.lower, r.upper)]
    assert_that((len(rows), len(endpoints)) == (25, 50))
    assert_that(
        {e.cell for e in endpoints}
        == {
            f"{col}{n}"
            for start in (4, 10, 16, 22, 28)
            for n in range(start, start + 5)
            for col in "VX"
        },
    )
    all_ids = {c.candidate_id for e in endpoints for c in (e.selected, *e.alternatives)}
    matches = sum(e.selected.difference_aud == "0.00" for e in endpoints)
    assert_that((len(all_ids), matches) == (67, 30))
    for row in rows.values():
        assert_that(row.applicability == "unresolved" and bool(row.evidence_needed))
    admin = rows["Labour - Prices!D18"].lower
    assert_that(
        admin.selected.unit == "week" and admin.selected.trigger_on == "2022-07-01",
    )
    assert_that(admin.selected.difference_aud != "0.00")
    assert_that(admin.alternatives[0].difference_aud == "0.00")
    assert_that(rows["Labour - Prices!D8"].lower.selected.unit == "week")
    assert_that(rows["Labour - Prices!D29"].upper.selected.trigger_on == "2023-07-01")
    alternate = rows["Labour - Prices!D30"].upper
    assert_that(
        alternate.selected.difference_aud
        == alternate.alternatives[0].difference_aud
        == "0.00",
    )
    assert_that(
        alternate.selected.candidate_id != alternate.alternatives[0].candidate_id,
    )
    assert_that("employer" in rows["Labour - Prices!D4"].evidence_needed)
    assert_that("MCRI" in rows["Labour - Prices!D7"].evidence_needed)


def test_reject_changed_inputs(
    catalog: WorkbookCatalog,
    sources: SourceRegistry,
) -> None:
    """Never promote an edited wage file or a different workbook edition."""
    with pytest.raises(ValueError, match="reviewed workbook"):
        review_salaries(replace(catalog, sha256="0" * 64), _INPUT, sources)
    with pytest.raises(ValueError, match="historical wage"):
        review_salaries(catalog, _INPUT + b" ", sources)
    changed = tuple(
        record.model_copy(update={"jurisdiction": "NSW"})
        if record.source_id == "vic-medical-specialists-agreement-2022-2026"
        else record
        for record in sources.records
    )
    with pytest.raises(ValueError, match="source jurisdiction"):
        review_salaries(
            catalog,
            _INPUT,
            sources.model_copy(update={"records": changed}),
        )
    for cell, value in (
        ("B4", "Other"),
        ("A5", "NSW"),
        ("V5", "=1+2"),
        ("X12", True),
        ("X7", 1.234),
    ):
        (sheet,) = catalog.sheets
        cells = tuple(
            replace(c, value=value) if c.coordinate == cell else c for c in sheet.cells
        )
        other = replace(catalog, sheets=(replace(sheet, cells=cells),))
        with pytest.raises(ValueError, match="salary"):
            review_salaries(other, _INPUT, sources)


def test_same_salary_links_in_both_reports(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Both commands expose exactly the same crosswalk and source dependencies."""
    report = tmp_path / "follow.json"
    bundle = tmp_path / "bundle.json"
    follow = [
        "handoff",
        "--root",
        str(_ROOT),
        "--output",
        str(report),
        "--salary-workbook",
        str(_BOOK),
    ]
    monkeypatch.setattr(sys, "argv", follow)
    with pytest.raises(SystemExit):
        coverage_main()
    assert_that(not report.exists())
    monkeypatch.setattr(sys, "argv", [*follow, "--follow-up"])
    coverage_main()
    args = [
        "--root",
        str(_ROOT),
        "--output",
        str(bundle),
        "--workbook",
        str(_BOOK),
        "--salary-crosswalk",
    ]
    with pytest.raises(ValueError, match="historical wage"):
        main(args)
    assert_that(not bundle.exists())
    main([*args, "--wage-candidates", HISTORICAL_WAGES])
    follow_data = _DOC.validate_json(report.read_bytes())
    hits = TypeAdapter(list[dict[str, str]]).validate_python(
        follow_data["advertised_salary_matches"],
    )
    assert_that(
        sorted((m["cell"], m["scope_id"], m["bound"]) for m in hits)
        == [
            ("V4", "vic-mcri-finance-analyst", "lower"),
            ("V4", "vic-mcri-project-officer", "lower"),
            ("V7", "vic-mcri-finance-analyst", "lower"),
            ("V7", "vic-mcri-project-officer", "lower"),
            ("X6", "vic-mcri-finance-analyst", "upper"),
        ],
    )
    refs = TypeAdapter(list[dict[str, JsonValue]]).validate_python(
        follow_data["workbook_references"],
    )
    data = _DOC.validate_python(_DOC.validate_json(bundle.read_bytes())["data"])
    assert_that("salary_matches" not in data)
    crosswalk = TypeAdapter(dict[str, SalaryRow]).validate_python(
        data["salary_crosswalk"],
    )
    assert_that(set(crosswalk) == {str(row["cell"]) for row in refs})
    for row in refs:
        salary = crosswalk[str(row["cell"])]
        assert_that(row["depends_on"] == list(salary.source_ids))
        assert_that(TypeAdapter(SalaryRow).validate_python(row["salary"]) == salary)


def test_reject_wrong_screening_links(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A known address under an unrelated profession cannot inherit a salary."""
    handoff = load_coverage_handoff(_ROOT)
    output = tmp_path / "wrong.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "handoff",
            "--root",
            str(_ROOT),
            "--output",
            str(output),
            "--salary-workbook",
            str(_BOOK),
            "--follow-up",
        ],
    )
    target = next(
        t
        for t, row in handoff.decisions.items()
        if row.legacy_reference_cells == ("Labour - Prices!D18",)
    )
    original = handoff.decisions[target]

    def modified_handoff(_root: Path) -> source_coverage_handoff.SourceCoverageHandoff:
        return handoff

    monkeypatch.setattr(
        source_coverage_handoff,
        "load_coverage_handoff",
        modified_handoff,
    )
    for address, error in (
        ("Labour - Prices!D20", "profession differs"),
        ("Labour - Prices!D999", "screening register"),
    ):
        handoff.decisions[target] = replace(original, legacy_reference_cells=(address,))
        with pytest.raises(ValueError, match=error):
            coverage_main()
        assert_that(not output.exists())


def test_salary_search_options(tmp_path: Path) -> None:
    """The search requires the crosswalk and never fills a missing year."""
    path = tmp_path / "candidate.json"
    args = [
        "--root",
        str(_ROOT),
        "--workbook",
        str(_BOOK),
        "--output",
        str(path),
        "--wage-candidates",
        HISTORICAL_WAGES,
        "--salary-matches",
    ]
    with pytest.raises(SystemExit):
        main(args)
    assert_that(not path.exists())
    main([*args, "--salary-crosswalk"])
    data = _DOC.validate_python(_DOC.validate_json(path.read_bytes())["data"])
    assert_that("salary_match_weights" not in data)
    search = TypeAdapter(SalarySearch).validate_python(data["salary_matches"])
    assert_that(set(search.rows) == set(_DOC.validate_python(data["salary_crosswalk"])))
    assert_that((search.annual, search.weekly) == (51, 16))
    assert_that(search.other_units == search.other_jurisdictions == 0)
    assert_that(not search.rows["Labour - Prices!D19"].lower)
    admin = search.rows["Labour - Prices!D18"]
    assert_that(admin.lower[0].unit == "week")
    assert_that(admin.lower[0].column.trigger_on == "2021-07-01")
    assert_that(admin.upper[0].column.trigger_on == "2022-07-01")
    assert_that(not admin.shared_columns)
    wa = search.rows["Labour - Prices!D30"]
    assert_that((len(wa.upper), len(wa.shared_columns)) == (2, 1))


def test_exact_salary_search(catalog: WorkbookCatalog, sources: SourceRegistry) -> None:
    """Use synthetic collisions to check units, jurisdiction and trigger basis."""
    salaries = review_salaries(catalog, _INPUT, sources)
    cell = "Labour - Prices!D18"
    row = salaries[cell]
    historical = PublishedWageCandidates.model_validate_json(_INPUT)
    by_id = {w.candidate_id: w for w in historical.records}
    later = by_id[row.lower.selected.candidate_id]
    earlier = by_id[row.lower.alternatives[0].candidate_id]
    interstate = by_id[salaries["Labour - Prices!D4"].lower.selected.candidate_id]
    amount = row.lower.workbook_aud
    near = later.model_copy(
        update={"amounts_aud": {"year": amount + "1", **earlier.amounts_aud}},
    )
    same = later.model_copy(
        update={"candidate_id": "synthetic", "amounts_aud": {"year": amount}},
    )
    changed = same.model_copy(update={"date_basis": "calendar"})
    wrong = interstate.model_copy(update={"amounts_aud": {"year": amount}})
    hourly = later.model_copy(
        update={"candidate_id": "hourly", "amounts_aud": {"hour": amount}},
    )
    base = PublishedWageCandidates(
        records=(earlier, by_id[row.upper.selected.candidate_id]),
    )
    batches = {
        "original": base,
        "extra": PublishedWageCandidates(records=(near, changed, wrong, hourly)),
    }
    result = find_salary_matches({cell: row}, batches, sources)
    matched = result.rows[cell]
    assert_that((len(matched.lower), matched.shared_columns) == (2, ()))
    assert_that((result.other_units, result.other_jurisdictions) == (1, 1))
    assert_that(
        matched.lower[-1].input_sha256 == "extra"
        and matched.lower[-1].candidate_id == "synthetic",
    )
    batches["extra"] = PublishedWageCandidates(records=(same,))
    joined = find_salary_matches({cell: row}, batches, sources).rows[cell]
    assert_that(joined.shared_columns == (joined.upper[0].column,))
    assert_that(
        row.lower.selected.difference_aud != "0.00"
        and row.applicability == "unresolved",
    )


def test_salary_enrolment_export(tmp_path: Path) -> None:
    """Keep unmatched states and count repeated wage matches only once."""
    path = tmp_path / "weighted.json"
    main(
        [
            "--root",
            str(_ROOT),
            "--workbook",
            str(_BOOK),
            "--output",
            str(path),
            "--wage-candidates",
            HISTORICAL_WAGES,
            "--salary-crosswalk",
            "--salary-matches",
            "enrolment",
        ],
    )
    data = _DOC.validate_python(_DOC.validate_json(path.read_bytes())["data"])
    report = _DOC.validate_python(data["salary_match_weights"])
    denominator = 25_542_702
    roles = 5
    assert_that(report["denominator"] == denominator)
    groups = _DOC.validate_python(report["outcome_by_cell"])
    assert_that(set(groups) == set(_DOC.validate_python(data["salary_crosswalk"])))
    assert_that(groups["Labour - Prices!D18"] == "separate_columns")
    assert_that(groups["Labour - Prices!D19"] == "upper_only")
    totals = TypeAdapter(dict[str, dict[str, int]]).validate_python(
        report["counts_by_role"],
    )
    assert_that(
        len(totals) == roles
        and all(sum(v.values()) == report["denominator"] for v in totals.values()),
    )
    assert_that(
        totals["Bioinformatics staff"]
        == {
            "shared_column": 5_585_238 + 2_883_796,
            "separate_columns": 0,
            "lower_only": 0,
            "upper_only": 8_429_163,
            "neither": 6_796_743 + 1_847_762,
        },
    )


def test_salary_enrolment_identities(
    sources: SourceRegistry,
) -> None:
    """One-sided evidence still uses the whole population. Reject partial inputs."""
    catalog = read_workbook_catalog(
        _BOOK,
        sheet_names=("Labour - Prices", "Medicare Enrolments", "Weightings"),
    )
    rows = review_salaries(catalog, _INPUT, sources)
    cell = "Labour - Prices!D18"
    batch = PublishedWageCandidates.model_validate_json(_INPUT)
    wage = next(
        w
        for w in batch.records
        if w.candidate_id == rows[cell].lower.alternatives[0].candidate_id
    )
    search = find_salary_matches(
        rows,
        {"one": PublishedWageCandidates(records=(wage,))},
        sources,
    )
    report = salary_match_weights(catalog, rows, search)
    groups = _DOC.validate_python(report["outcome_by_cell"])
    assert_that(groups[cell] == "lower_only")
    with pytest.raises(ValueError, match="salary identities"):
        salary_match_weights(
            catalog,
            {**rows, cell: rows["Labour - Prices!D19"]},
            search,
        )
    weights = next(sheet for sheet in catalog.sheets if sheet.name == "Weightings")
    cells = tuple(
        replace(c, value=1) if c.coordinate == "G2" else c for c in weights.cells
    )
    changed = tuple(
        replace(sheet, cells=cells) if sheet is weights else sheet
        for sheet in catalog.sheets
    )
    with pytest.raises(ValueError, match="Medicare counts"):
        salary_match_weights(replace(catalog, sheets=changed), rows, search)
    del search.rows[cell]
    with pytest.raises(ValueError, match="salary identities"):
        salary_match_weights(catalog, rows, search)
