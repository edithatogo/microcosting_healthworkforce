# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""The successor candidate preserves its bound data and is published once."""

import json
from datetime import date
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from pydantic import JsonValue, TypeAdapter, ValidationError

from microcosting_healthworkforce.candidate_source_files import CandidateSourceFiles
from microcosting_healthworkforce.condition_candidates import (
    PublishedAllowanceCandidates,
    PublishedFundingCandidate,
    PublishedWageCandidate,
    PublishedWageCandidates,
)
from microcosting_healthworkforce.reimbursement import (
    nsw_level_one_tesl_available_funding,
    nsw_level_one_tesl_funding,
)
from microcosting_healthworkforce.source_coverage_handoff import load_coverage_handoff
from microcosting_healthworkforce.source_registry import SourceRegistry
from microcosting_healthworkforce.successor_bundle import main
from microcosting_healthworkforce.workbook_input_lineage import WorkbookInputLineage
from tests.checks import assert_that
from tests.test_source_registry import source

_OBJECT = TypeAdapter(dict[str, JsonValue])


if TYPE_CHECKING:
    from collections.abc import Callable


def _check_multiple_funding(
    extracted: Path,
    funding: str,
    output: Path,
    run: Callable[[Path, tuple[str, ...], tuple[str, ...], tuple[str, ...]], None],
) -> None:
    funding_raw = (extracted / funding).read_bytes()
    candidate = PublishedFundingCandidate.model_validate_json(funding_raw)
    alternate = extracted / "alternate-funding.json"
    alternate.write_text(
        candidate.model_copy(
            update={"candidate_id": "second-funding"},
        ).model_dump_json(),
        encoding="utf-8",
    )
    run(output, (), (), (funding, alternate.name))
    data = _OBJECT.validate_python(_OBJECT.validate_json(output.read_bytes())["data"])
    rows = TypeAdapter(list[dict[str, JsonValue]]).validate_python(
        data["published_funding_candidates"],
    )
    assert_that(
        [row["candidate_id"] for row in rows]
        == [candidate.candidate_id, "second-funding"],
    )


def test_successor_bundle_binds_reviewed_data_and_preserves_existing_file(
    tmp_path: Path,
) -> None:
    """Exercise the full historical crosswalk and the current metadata handoff."""
    root = Path(__file__).resolve().parents[1]
    output = tmp_path / "candidate.json"
    args = [
        "--root",
        str(root),
        "--workbook",
        str(root / "data" / "Labour Model - v3, 20240328.xlsx"),
        "--output",
        str(output),
    ]
    main(args)
    original = output.read_bytes()
    bundle = _OBJECT.validate_json(original)
    data = _OBJECT.validate_python(bundle["data"])
    assert_that("development_crosswalk" not in data)
    assert_that("superannuation_crosswalk" not in data)
    assert_that("published_funding_candidates" not in data)
    lineage = TypeAdapter(WorkbookInputLineage).validate_python(data["v1_to_v2"])
    coverage = _OBJECT.validate_python(data["source_coverage"])
    published = _OBJECT.validate_python(data["published_wages"])
    source_bytes = (
        root / "conductor/reviews/workforce-national-award-source-rates.json"
    ).read_bytes()
    assert_that(
        published
        == {
            **PublishedWageCandidates.model_validate_json(source_bytes).model_dump(
                mode="json",
            ),
            "input_sha256": sha256(source_bytes).hexdigest(),
        },
    )
    expected_addresses = 2516
    expected_pointers = 69
    assert_that(bundle["schema_version"] == 1)
    assert_that(bundle["status"] == coverage["status"] == "candidate")
    assert_that(bundle["condition_method_id"] == "annual_salary_components_v1")
    assert_that(bundle["workbook_lineage_sha256"] == lineage.sha256())
    assert_that(len(lineage.cells_by_address()) == expected_addresses)
    assert_that(
        sum(len(item.links) for item in lineage.configurations) == expected_pointers,
    )
    encoded = json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    assert_that(bundle["data_release_sha256"] == sha256(encoded).hexdigest())
    with pytest.raises(FileExistsError):
        main(args)
    assert_that(output.read_bytes() == original)
    assert_that(set(tmp_path.iterdir()) == {output})


def test_successor_bundle_keeps_funding_separate_and_source_bound(
    tmp_path: Path,
) -> None:
    """Freeze funding and its ceiling without turning either into a payment."""
    root = Path(__file__).resolve().parents[1]
    relative = "conductor/reviews/workforce-nsw-tesl-funding-source-candidates.json"
    raw = (root / relative).read_bytes()
    candidate = PublishedFundingCandidate.model_validate_json(raw)
    handoff = load_coverage_handoff(root)
    candidate.check_sources(handoff.portfolio.sources)
    sources = {item.source_id: item for item in handoff.portfolio.sources.records}
    assert_that(sources[candidate.source_id].applicability == "unresolved")
    assert_that(sources[candidate.policy_source_id].applicability == "unresolved")
    output = tmp_path / "funding.json"
    args = [
        "--root",
        str(root),
        "--workbook",
        str(root / "data" / "Labour Model - v3, 20240328.xlsx"),
        "--funding-candidates",
        relative,
        "--output",
        str(output),
    ]
    main(args)
    data = _OBJECT.validate_python(_OBJECT.validate_json(output.read_bytes())["data"])
    assert_that(
        data["published_funding_candidates"]
        == [
            {
                **candidate.model_dump(mode="json"),
                "input_sha256": sha256(raw).hexdigest(),
            },
        ],
    )
    assert_that(candidate.status == "candidate")
    assert_that(candidate.allocation_unit == "AUD/year")
    assert_that(candidate.ceiling_unit == "AUD")
    assert_that("published_allowances" not in data)
    credit = nsw_level_one_tesl_funding(
        Fraction(candidate.annual_allocation_aud),
        Fraction(3, 5),
    )
    expected_credit = Fraction(22800)
    expected_ceiling = Fraction(76000)
    assert_that(credit == expected_credit)
    assert_that(
        nsw_level_one_tesl_available_funding(
            credit,
            Fraction(55000),
            accumulation_ceiling=Fraction(candidate.accumulation_ceiling_aud),
        )
        == expected_ceiling,
    )
    bad_source = candidate.model_copy(update={"policy_source_sha256": "0" * 64})
    with pytest.raises(ValueError, match="held primary source"):
        bad_source.check_sources(handoff.portfolio.sources)
    outside = candidate.model_copy(update={"ends_on": date(2023, 7, 2)})
    with pytest.raises(ValueError, match="source interval"):
        outside.check_sources(handoff.portfolio.sources)
    with pytest.raises(ValueError, match="nonempty"):
        PublishedFundingCandidate.model_validate(
            candidate.model_dump() | {"ends_on": candidate.starts_on},
        )
    for invalid in (
        {"status": "accepted"},
        {"ceiling_unit": "AUD/year"},
        {"annual_allocation_aud": "NaN"},
    ):
        with pytest.raises(ValidationError):
            PublishedFundingCandidate.model_validate(candidate.model_dump() | invalid)
    for unit in ("allocation_unit", "ceiling_unit"):
        missing_unit = candidate.model_dump()
        del missing_unit[unit]
        with pytest.raises(ValidationError):
            PublishedFundingCandidate.model_validate(missing_unit)
    duplicate = tmp_path / "duplicate.json"
    with pytest.raises(ValueError, match="unique across batches"):
        main([*args[:-2], "--funding-candidates", relative, "--output", str(duplicate)])
    assert_that(not duplicate.exists())


def test_successor_bundle_binds_selected_published_rates(
    tmp_path: Path,
) -> None:
    """A reviewed mixed input retains its units, date bases and exact bytes."""
    root = Path(__file__).resolve().parents[1]
    extracted = tmp_path / "archive"
    handoff = load_coverage_handoff(root)
    default_path = "conductor/reviews/workforce-national-award-source-rates.json"
    allowance_path = (
        "conductor/reviews/workforce-nt-medical-allowance-source-rates.json"
    )
    for name in (
        *handoff.input_sha256,
        default_path,
        allowance_path,
        "data/formulas.json",
        "data/dsa_scenarios.json",
        "data/psa_scenarios.json",
    ):
        destination = extracted / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((root / name).read_bytes())
    national = PublishedWageCandidates.model_validate_json(
        (extracted / default_path).read_bytes(),
    )
    source = next(
        item
        for item in handoff.portfolio.sources.records
        if item.source_id == "qld-general-employees-award-20220901"
    )
    source_hash = source.sha256
    if source_hash is None:
        pytest.fail("The selected table must have a retained source hash.")
    comparison = PublishedWageCandidate(
        candidate_id="test-calendar-fortnight",
        classification="Synthetic reference",
        source_id=source.source_id,
        source_sha256=source_hash,
        citation="Synthetic comparison for preserving distinct published units",
        trigger_on=date(2022, 9, 1),
        date_basis="calendar",
        amounts_aud={"fortnight": "1250.07", "year": "30000.00"},
    )
    first_period = comparison.model_copy(
        update={"candidate_id": "test-first-period", "date_basis": "first_pay_period"},
    )
    mixed = national.model_copy(
        update={"records": (*national.records, comparison, first_period)},
    )
    selected = "mixed-source-wages.json"
    raw = mixed.model_dump_json(indent=2).encode("utf-8")
    (extracted / selected).write_bytes(raw)
    output = tmp_path / "mixed-candidate.json"
    main(
        [
            "--root",
            str(extracted),
            "--workbook",
            str(root / "data" / "Labour Model - v3, 20240328.xlsx"),
            "--wage-candidates",
            selected,
            "--allowance-candidates",
            allowance_path,
            "--output",
            str(output),
        ],
    )
    bundle = _OBJECT.validate_json(output.read_bytes())
    published = _OBJECT.validate_python(
        _OBJECT.validate_python(bundle["data"])["published_wages"],
    )
    assert_that(
        published
        == {**mixed.model_dump(mode="json"), "input_sha256": sha256(raw).hexdigest()},
    )
    raw_allowances = (extracted / allowance_path).read_bytes()
    published_allowances = _OBJECT.validate_python(
        _OBJECT.validate_python(bundle["data"])["published_allowances"],
    )
    assert_that(
        published_allowances
        == {
            **_OBJECT.validate_json(raw_allowances),
            "input_sha256": sha256(raw_allowances).hexdigest(),
        },
    )
    assert_that(
        bundle["status"]
        == published["status"]
        == published_allowances["status"]
        == "candidate",
    )
    changes = TypeAdapter(list[str]).validate_python(bundle["change_log"])
    assert_that(
        changes[1:4]
        == [
            "Bind published wage candidates and their pay-period triggers.",
            "Bind published wage candidates with pay-period wording awaiting review.",
            "Bind published wage candidates and their stated calendar dates.",
        ],
    )


def test_successor_bundle_binds_multiple_source_editions(
    tmp_path: Path,
) -> None:
    """Retain each source, reject duplicates and preserve source namespaces."""
    root = Path(__file__).resolve().parents[1]
    extracted = tmp_path / "archive"
    qld = "conductor/reviews/workforce-qld-hpdo-development-source-rates.json"
    nt = "conductor/reviews/workforce-nt-medical-allowance-source-rates.json"
    national = "conductor/reviews/workforce-national-award-source-rates.json"
    history = "conductor/reviews/workforce-historical-wage-source-rates.json"
    funding = "conductor/reviews/workforce-nsw-tesl-funding-source-candidates.json"
    for name in (
        *load_coverage_handoff(root).input_sha256,
        national,
        history,
        qld,
        nt,
        funding,
        "data/formulas.json",
        "data/dsa_scenarios.json",
        "data/psa_scenarios.json",
    ):
        destination = extracted / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((root / name).read_bytes())

    def run(
        output: Path,
        wages: tuple[str, ...] = (),
        allowances: tuple[str, ...] = (),
        funding_candidates: tuple[str, ...] = (),
    ) -> None:
        args = [
            "--root",
            str(extracted),
            "--workbook",
            str(root / "data" / "Labour Model - v3, 20240328.xlsx"),
            "--output",
            str(output),
        ]
        for option, values in (
            ("--wage-candidates", wages),
            ("--allowance-candidates", allowances),
            ("--funding-candidates", funding_candidates),
        ):
            for value in values:
                args.extend((option, value))
        main(args)

    output = tmp_path / "combined.json"
    run(output, (national, history), (qld, nt))
    bundle = _OBJECT.validate_json(output.read_bytes())
    data = _OBJECT.validate_python(bundle["data"])
    assert_that("published_wages" not in data and "published_allowances" not in data)
    for key, names, model in (
        ("published_wage_batches", (national, history), PublishedWageCandidates),
        ("published_allowance_batches", (qld, nt), PublishedAllowanceCandidates),
    ):
        batches = TypeAdapter(list[dict[str, JsonValue]]).validate_python(data[key])
        expected: list[dict[str, JsonValue]] = []
        for name in names:
            raw = (extracted / name).read_bytes()
            expected.append(
                {
                    **model.model_validate_json(raw).model_dump(mode="json"),
                    "input_sha256": sha256(raw).hexdigest(),
                },
            )
        assert_that(batches == expected)
    data_bytes = json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    assert_that(bundle["data_release_sha256"] == sha256(data_bytes).hexdigest())

    _check_multiple_funding(extracted, funding, tmp_path / "two-funding.json", run)

    qld_batch = PublishedAllowanceCandidates.model_validate_json(
        (extracted / qld).read_bytes(),
    )
    assert_that(qld_batch.schedules[0].columns[0].comparison_only)
    assert_that(
        [rate.amounts_aud for rate in qld_batch.schedules[0].rates]
        == [
            ("2534", "2635", "2714"),
            ("3169", "3296", "3395"),
            ("1899", "1975", "2034"),
        ],
    )
    duplicate = tmp_path / "duplicate.json"
    for wages, allowances in (((national, national), ()), ((), (qld, qld))):
        with pytest.raises(ValueError, match="unique across batches"):
            run(duplicate, wages, allowances)
        assert_that(not duplicate.exists())

    nt_batch = PublishedAllowanceCandidates.model_validate_json(
        (extracted / nt).read_bytes(),
    )
    table = nt_batch.schedules[0]
    matching_id = table.rates[0].model_copy(
        update={"allowance_id": qld_batch.schedules[0].rates[0].allowance_id},
    )
    table = table.model_copy(update={"rates": (matching_id, *table.rates[1:])})
    nt_batch = nt_batch.model_copy(
        update={"schedules": (table, *nt_batch.schedules[1:])},
    )
    modified = extracted / "modified-nt.json"
    modified.write_text(nt_batch.model_dump_json(), encoding="utf-8")
    run(tmp_path / "different-sources.json", allowances=(qld, modified.name))
    assert_that((tmp_path / "different-sources.json").exists())

    invalid = nt_batch.model_copy(update={"source_sha256": "0" * 64})
    modified.write_text(invalid.model_dump_json(), encoding="utf-8")
    invalid_output = tmp_path / "invalid-source.json"
    with pytest.raises(ValueError, match="requires its held primary source"):
        run(invalid_output, allowances=(qld, modified.name))
    assert_that(not invalid_output.exists())


def test_allowance_candidates_reject_unbound_amounts() -> None:
    """A grid cannot lose a column or refer to a different held edition."""
    root = Path(__file__).resolve().parents[1]
    path = root / "conductor/reviews/workforce-nt-medical-allowance-source-rates.json"
    allowances = PublishedAllowanceCandidates.model_validate_json(path.read_bytes())
    table = allowances.schedules[0]
    invalid_table = table.model_copy(update={"columns": table.columns[:-1]})
    invalid = allowances.model_copy(update={"schedules": (invalid_table,)})
    with pytest.raises(ValueError, match="must match the date columns"):
        PublishedAllowanceCandidates.model_validate_json(invalid.model_dump_json())
    mismatched = allowances.model_copy(update={"source_sha256": "0" * 64})
    with pytest.raises(ValueError, match="requires its held primary source"):
        mismatched.check_sources(load_coverage_handoff(root).portfolio.sources)


def test_nt_signed_undertaking_has_four_combined_allowance_dates() -> None:
    """Use amended future rates and leave the inapplicable earlier cells absent."""
    root = Path(__file__).resolve().parents[1]
    path = root / "conductor/reviews/workforce-nt-medical-allowance-source-rates.json"
    allowances = PublishedAllowanceCandidates.model_validate_json(path.read_bytes())
    combined = next(
        table
        for table in allowances.schedules
        if table.schedule_id == "regional-remote-combined"
    )
    assert_that(
        [column.trigger_on for column in combined.columns]
        == [date(2026, 3, 12), date(2027, 1, 1), date(2028, 1, 1), date(2029, 1, 1)],
    )
    assert_that(
        {row.allowance_id: row.amounts_aud[-2:] for row in combined.rates}
        == {
            "rural-combined-level-1": ("40290", "41499"),
            "rural-combined-level-2": ("72522", "74698"),
            "rural-combined-level-3": ("96692", "99592"),
        },
    )
    senior = next(
        row
        for table in allowances.schedules
        for row in table.rates
        if row.allowance_id == "senior-rural"
    )
    assert_that(
        senior.amounts_aud[-2:] == ("32233", "33200") and "RL4.6" in senior.scope,
    )


def test_determination_rates_retain_break_and_hour_units() -> None:
    """A meal break and an on-call hour each retain their stated denominator."""
    root = Path(__file__).resolve().parents[1]
    path = (
        root / "conductor/reviews/workforce-nt-medical-determination-source-rates.json"
    )
    candidates = PublishedAllowanceCandidates.model_validate_json(path.read_bytes())
    candidates.check_sources(load_coverage_handoff(root).portfolio.sources)
    table = candidates.schedules[0]
    assert_that(table.columns[0].trigger_on == date(2026, 4, 9))
    assert_that(
        [(rate.unit, rate.amounts_aud) for rate in table.rates]
        == [("break", ("27.00",)), ("hour", ("5.02",))],
    )
    invalid_rate = table.rates[1].model_copy(update={"payment_basis": "per_duty"})
    invalid = table.model_copy(update={"rates": (invalid_rate,)})
    wrong = candidates.model_copy(update={"schedules": (invalid,)})
    with pytest.raises(ValueError, match="match its quoted unit"):
        PublishedAllowanceCandidates.model_validate_json(wrong.model_dump_json())


@pytest.mark.parametrize("option", ["--wage-candidates", "--allowance-candidates"])
def test_successor_bundle_rejects_unavailable_explicit_input(
    tmp_path: Path,
    option: str,
) -> None:
    """An invalid explicit input cannot be silently ignored."""
    root = tmp_path / "root"
    root.mkdir()
    path = tmp_path / "outside.json"
    path.write_text("{}", encoding="utf-8")
    output = tmp_path / "candidate.json"
    args = [
        "--root",
        str(root),
        "--workbook",
        str(tmp_path / "unused-workbook.xlsx"),
        "--output",
        str(output),
        option,
    ]
    with pytest.raises(ValueError, match="within the source root"):
        main([*args, str(path)])
    with pytest.raises(FileNotFoundError, match=r"missing\.json"):
        main([*args, "missing.json"])
    assert_that(not output.exists())


def test_file_report_traces_unlinked_rates_and_both_funding_documents(
    tmp_path: Path,
) -> None:
    """Missing original bytes must follow the selected rows, even without a scope."""
    root = Path(__file__).resolve().parents[1]
    reviews = "conductor/reviews/workforce-"
    options = [
        "--root",
        str(root),
        "--workbook",
        str(root / "data/Labour Model - v3, 20240328.xlsx"),
        "--wage-candidates",
        f"{reviews}nt-medical-wage-source-rates.json",
        "--wage-candidates",
        f"{reviews}national-award-source-rates.json",
        "--superannuation-crosswalk",
        "--development-crosswalk",
        "--allowance-candidates",
        f"{reviews}nt-medical-determination-source-rates.json",
        "--funding-candidates",
        f"{reviews}nsw-tesl-funding-source-candidates.json",
    ]
    candidate = tmp_path / "candidate.json"
    main([*options, "--output", str(candidate)])
    baseline = _OBJECT.validate_json(candidate.read_bytes())
    index = tmp_path / "private.csv"
    index.write_text("expected_sha256,verified_path\n")
    report = tmp_path / "result.json"
    verify = [*options, "--verify-files", str(index)]
    args = [*verify, "--output", str(report)]
    with pytest.raises(SystemExit) as failure:
        main(args)
    assert_that(failure.value.code == 1)
    result = _OBJECT.validate_json(report.read_bytes())
    assert_that(result["status"] == "incomplete_cost_sources")
    assert_that("data" not in result and str(tmp_path) not in report.read_text())
    assert_that("candidate" not in result)
    combined = tmp_path / "private-review.json"
    with pytest.raises(SystemExit) as incomplete:
        main([*verify, "--include-candidate", "--output", str(combined)])
    assert_that(incomplete.value.code == 1)
    assert_that(
        _OBJECT.validate_json(combined.read_bytes())
        == {**result, "candidate": baseline},
    )
    for key in ("data_release_sha256", "workbook_lineage_sha256"):
        assert_that(result[key] == baseline[key])
    uses = TypeAdapter(dict[str, dict[str, list[str]]]).validate_python(result["uses"])
    assert_that(
        uses["nt-allowances-determination-reissued-held"]["allowances"]
        == ["overtime-meal", "medical-first-roster-on-call"],
    )
    wages = uses["nt-medical-2026-schedule-1-1"]["wages"]
    expected = 147
    assert_that(len(wages) == expected)
    assert_that(
        uses["ma000031-official-award-source-20261201"]["on_call"] == ["2/2", "2/3"],
    )
    funding_id = "nsw-level1-tesl-funding-2022-23"
    assert_that(uses["nsw-ib2022-037-tesl-funding"]["funding"] == [funding_id])
    assert_that(uses["nsw-pd2019-043-tesl-policy"]["funding_policy"] == [funding_id])
    assert_that(uses["ato-general-sg-rates-20261202"]["superannuation"] == ["rates"])
    assert_that(uses["ato-sg-tables"]["superannuation"] == ["workbook"])
    for suffix in ("registered", "varied-2024"):
        key = f"wa-health-ama-medical-practitioners-agreement-2022-{suffix}"
        assert_that(uses[key]["development"] == ["R32"])
    assert_that(set(_OBJECT.validate_python(result["source_sha256"])) == uses.keys())
    statuses = _OBJECT.validate_python(result["file_status"])
    assert_that(set(statuses.values()) == {"not_supplied"})
    with pytest.raises(FileExistsError):
        main(args)


def test_selected_files_share_bytes_and_exclude_unused_editions(tmp_path: Path) -> None:
    """Allow the full inventory without requiring files for unrelated scopes."""
    digest = sha256(b"held").hexdigest()
    other = sha256(b"unused").hexdigest()
    held = source(source_id="wage", sha256=digest)
    registry = SourceRegistry(records=(held, source(source_id="unused", sha256=other)))
    files = CandidateSourceFiles(registry)
    files.link("wage", "wages", "w1")
    files.include(source(source_id="rate", sha256=digest), "rates")
    index = tmp_path / "index.csv"
    index.write_text(
        f"expected_sha256,verified_path\n{digest},held.pdf\n{other},absent.pdf\n",
    )
    path = tmp_path / "held.pdf"
    path.write_bytes(b"held")
    report = files.report(index)
    assert_that(report["status"] == "cost_sources_matched")
    assert_that(report["file_status"] == {digest: "matched"})
    assert_that(report["source_sha256"] == {"wage": digest, "rate": digest})
    path.write_bytes(b"changed")
    assert_that(files.report(index)["file_status"] == {digest: "mismatch"})
    files.include(source(source_id="wage", sha256=other), "rates")
    with pytest.raises(ValueError, match="Conflicting source editions"):
        files.report(index)


def test_on_call_source_required_even_without_a_wage_link(tmp_path: Path) -> None:
    """A verified wage file alone cannot cover an independent on-call term."""
    root = Path(__file__).resolve().parents[1]
    path = root / "conductor/reviews/workforce-national-award-source-rates.json"
    national = PublishedWageCandidates.model_validate_json(path.read_bytes())
    term = next(rule for rule in national.on_call if not rule.wage_candidate_ids)
    wage = next(row for row in national.records if row.source_id != term.source_id)
    digest = sha256(b"wage").hexdigest()
    batch = PublishedWageCandidates(
        records=(wage.model_copy(update={"source_sha256": digest}),),
        on_call=(term,),
    )
    registry = SourceRegistry(
        records=(
            source(source_id=wage.source_id, sha256=digest),
            source(source_id=term.source_id, sha256=term.source_sha256),
        ),
    )
    batch.check_sources(registry)
    files = CandidateSourceFiles(registry)
    files.wages(batch, batch_number=1)
    index = tmp_path / "index.csv"
    index.write_text(f"expected_sha256,verified_path\n{digest},wage.pdf\n")
    (tmp_path / "wage.pdf").write_bytes(b"wage")
    report = files.report(index)
    assert_that(report["status"] == "incomplete_cost_sources")
    assert_that(
        report["file_status"]
        == {digest: "matched", term.source_sha256: "not_supplied"},
    )


def test_include_candidate_requires_file_verification(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Reject a request for a paired report before reading any inputs."""
    output = tmp_path / "review.json"
    with pytest.raises(SystemExit):
        main(
            [
                "--root",
                str(tmp_path),
                "--workbook",
                str(tmp_path / "missing.xlsx"),
                "--output",
                str(output),
                "--include-candidate",
            ],
        )
    assert_that(
        "--include-candidate requires --verify-files" in capsys.readouterr().err,
    )
    assert_that(not output.exists())
