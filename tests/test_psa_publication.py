# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check the fixed publication replay, its key joins and rounding tests."""

import json
from hashlib import sha256
from itertools import product
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.psa_publication import (
    PublishedCosts,
    compare_publication,
    main,
    replay_gamma,
)
from microcosting_healthworkforce.psa_simulation import GammaDistribution
from tests.checks import assert_that


def test_gamma_means_and_continued_bootstrap_stream() -> None:
    """Reference uses one unbatched draw of all resampling indices."""
    fit = GammaDistribution(type="gamma", shape=4.0, scale=25.0)
    result = replay_gamma(fit)
    assert_that(
        [result.mean, result.bootstrap_mean, result.lower, result.upper]
        == pytest.approx(
            [
                100.80563829095762,
                100.79179815892468,
                99.82412088265663,
                101.7455579180802,
            ],
            rel=1e-13,
        ),
    )


@pytest.mark.parametrize(
    ("published", "direct", "scale", "affine"),
    [
        ((1, 2, 3), True, True, True),
        ((10, 20, 30), False, True, True),
        ((10, 11, 12), False, False, True),
        ((1, 2, 10), False, False, False),
        ((2, 2, 4), False, False, True),
        ((3, 3, 5), False, False, False),
        ((1, 1, 1), False, False, True),
    ],
)
def test_display_diagnostics(
    published: tuple[int, int, int],
    *,
    direct: bool,
    scale: bool,
    affine: bool,
) -> None:
    """Exact display and two feasibility screens have distinct meanings."""
    lo, mid, hi = published
    cost = PublishedCosts(lower=lo, mean=mid, upper=hi)
    result = cost.compare(1.0, 2.0, 3.0)
    assert_that(
        (result.exact, result.scale_possible, result.affine_possible)
        == (direct, scale, affine),
    )


def test_scale_ties_and_invalid_rows() -> None:
    """At the only possible multiplier, ties must round to even dollars."""
    for low, high, expected in [(2, 8, True), (3, 11, False)]:
        cost = PublishedCosts(lower=low, mean=5 if expected else 7, upper=high)
        assert_that(cost.compare(1, 2, 3).scale_possible is expected)
    with pytest.raises(ValueError, match="order"):
        PublishedCosts(lower=1, mean=4, upper=3)
    with pytest.raises(ValueError, match="positive"):
        PublishedCosts(lower=1, mean=2, upper=3).compare(0, 2, 3)
    with pytest.raises(ValueError, match="overflow"):
        replay_gamma(GammaDistribution(type="gamma", shape=1000.0, scale=1e302))
    with pytest.raises(ValueError, match="positive"):
        replay_gamma(GammaDistribution(type="gamma", shape=1e-100, scale=1.0))


def _files() -> tuple[bytes, bytes]:
    roles = (
        "admin staff",
        "bioinformatics staff",
        "lab technician",
        "medical scientist",
        "pathologists",
    )
    ids = [
        {"table": t, "role": r, "jurisdiction": j}
        for t, r, j in product((5, 6), roles, ("NSW", "QLD", "SA", "VIC", "WA", "ALL"))
    ]
    rows = [
        entry | {"fit": {"type": "gamma", "shape": 4.0, "scale": 25.0}} for entry in ids
    ]
    refs = [
        entry
        | {
            "pdf_page": int(entry["table"]) + 9,
            "value": {"lower": 100, "mean": 101, "upper": 102},
        }
        for entry in reversed(ids)
    ]
    return json.dumps(
        {"workbook_sha256": "b" * 64, "method": "Fictional fits", "rows": rows},
    ).encode(), json.dumps({"source": {"doi": "fictional"}, "rows": refs}).encode()


def test_installed_format_and_incomplete_result(tmp_path: Path) -> None:
    """Join unordered tables by all three identifiers, preserving failure evidence."""
    fits, reference = _files()
    fp, rp, out = (tmp_path / k for k in ("fits.json", "reference.json", "report.json"))
    fp.write_bytes(fits)
    rp.write_bytes(reference)
    args = ["--fits", str(fp), "--reference", str(rp), "--output", str(out)]
    assert_that(main(args) == 0)
    report = json.loads(out.read_bytes())
    assert_that(report["fits_sha256"] == sha256(fits).hexdigest())
    assert_that(report["reference_sha256"] == sha256(reference).hexdigest())
    assert_that(report["exact_rows"] == {"5": 30, "6": 30})
    assert_that(len(report["rows"]) == len(json.loads(fits)["rows"]))
    original = out.read_bytes()
    with pytest.raises(FileExistsError):
        main(args)
    assert_that(out.read_bytes() == original)
    wrong = json.loads(reference)
    wrong["rows"][-1]["value"]["upper"] = 103
    rp.write_text(json.dumps(wrong))
    out2 = tmp_path / "different.json"
    assert_that(main([*args[:-1], str(out2)]) == 1)
    changed = json.loads(out2.read_bytes())
    assert_that(changed["exact_rows"] == {"5": 29, "6": 30})
    (mismatch,) = [r for r in changed["rows"] if not r["sample"]["exact"]]
    assert_that(mismatch["sample"]["delta"] == {"lower": 0, "mean": 0, "upper": -1})
    assert_that(
        (mismatch["table"], mismatch["role"], mismatch["jurisdiction"])
        == (5, "admin staff", "NSW"),
    )


def test_closed_panels_and_strict_fits() -> None:
    """Do not collapse duplicate rows or allow one jurisdiction to replace another."""
    fits, reference = _files()
    for flip in (True, False):
        data = json.loads(fits if flip else reference)
        data["rows"][0] = data["rows"][1]
        broken = json.dumps(data).encode()
        with pytest.raises(ValueError, match="duplicate"):
            compare_publication(broken if flip else fits, reference if flip else broken)
    for field, value in (
        ("table", 7),
        ("role", "unknown"),
        ("jurisdiction", "TAS"),
        ("fit", {"type": "gamma", "shape": -1, "scale": 1}),
    ):
        panel = json.loads(fits)
        panel["rows"][1][field] = value
        with pytest.raises(ValueError, match="validation"):
            compare_publication(json.dumps(panel).encode(), reference)
    ref = json.loads(reference)
    ref["rows"].pop()
    with pytest.raises(ValueError, match="60"):
        compare_publication(fits, json.dumps(ref).encode())


def test_diagnostic_match_cannot_pass_the_primary_comparison() -> None:
    """The sample and bootstrap point estimates differ at this scale."""
    fits, reference = _files()
    inputs = json.loads(fits)
    expected = json.loads(reference)
    for row in inputs["rows"]:
        row["fit"]["scale"] = 2500.0
    for row in expected["rows"]:
        row["value"] = {"lower": 9982, "mean": 10079, "upper": 10175}
    report = compare_publication(
        json.dumps(inputs).encode(),
        json.dumps(expected).encode(),
    )
    assert_that(report["matched"] is False)
    assert_that(report["exact_rows"] == {5: 0, 6: 0})
    assert_that(report["bootstrap_exact_rows"] == {5: 30, 6: 30})
