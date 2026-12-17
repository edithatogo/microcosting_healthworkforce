# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise the optional historical role target through existing PSA weights."""

from pathlib import Path

import polars as pl
import pytest

from microcosting_healthworkforce.psa_simulation import (
    complete_mean_cost,
    prepare_row_weights,
)
from microcosting_healthworkforce.workbook_role_weights import main, role_weights
from tests.checks import assert_that

_SOURCE = Path("data/Labour Model - v3, 20240328.xlsx")
_ROLE = "Lab technician"
_COUNTS = {"VIC": 6796743, "SA": 1847762, "NSW": 8429163, "QLD": 5585238, "WA": 2883796}


def test_historical_role_target(tmp_path: Path) -> None:
    """Keep all 25 identities, even when only one role contributes."""
    path = tmp_path / "weights.csv"
    args = [str(_SOURCE), _ROLE, str(path)]
    main(args)
    raw = path.read_bytes()
    frame = pl.read_csv(path)
    keys = frame.select("Jurisdiction", "Personnel type").reverse()
    assert_that(keys.shape == (25, 2))
    selected = frame.filter(pl.col("weight") > 0)
    assert_that(set(selected["Personnel type"]) == {_ROLE})
    assert_that(dict(selected.select("Jurisdiction", "weight").iter_rows()) == _COUNTS)
    normalized = prepare_row_weights(keys, frame)
    result = keys.with_columns(
        pl.when(pl.col("Personnel type") != _ROLE)
        .then(999)
        .when(pl.col("Jurisdiction") == "VIC")
        .then(100)
        .otherwise(0)
        .alias("Calculated_Cost_Mid_Y0"),
    )
    observed = complete_mean_cost(
        result,
        25,
        expected_identity=keys,
        row_weights=normalized,
    )
    assert_that(observed == pytest.approx(100 * _COUNTS["VIC"] / sum(_COUNTS.values())))
    with pytest.raises(FileExistsError):
        main(args)
    assert_that(path.read_bytes() == raw)


def test_reject_unknown_role_and_wrong_edition(tmp_path: Path) -> None:
    """A mistyped target or different input must not generate usable weights."""
    output = tmp_path / "result.csv"
    with pytest.raises(ValueError, match="personnel type"):
        main([str(_SOURCE), "Unknown", str(output)])
    assert_that(not output.exists())
    other = tmp_path / "copy.xlsx"
    other.write_bytes(_SOURCE.read_bytes() + b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        role_weights(other, _ROLE)
