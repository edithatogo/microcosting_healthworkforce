# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Replay a candidate for journal tables S5 and S6 from supplied gamma fits."""

import argparse
import json
import math
import platform
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from typing import Literal, Self

import numpy as np
from numpy.random import RandomState
from pydantic import Field, model_validator
lazy from numpy.typing import NDArray

from microcosting_healthworkforce.psa_simulation import (
    GammaDistribution,
    StrictPSAModel,
)

_SEED = 42
_DRAWS = 10_000
_RESAMPLES = 1_000
_BATCH = 50
_ROWS = 60


@dataclass(frozen=True)
class DisplayCheck:
    """Assess the original display separately from hypothetical transformations."""

    delta: dict[str, int]
    exact: bool
    scale_possible: bool
    affine_possible: bool


class PublishedCosts(StrictPSAModel):
    """One nearest-dollar mean and its two displayed limits."""

    lower: int = Field(ge=0)
    mean: int = Field(ge=0)
    upper: int = Field(ge=0)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        """Allow coinciding limits when the table has low precision."""
        if not self.lower <= self.mean <= self.upper:
            msg = "Require ordered published costs"
            raise ValueError(msg)
        return self

    def compare(self, lower: float, mean: float, upper: float) -> DisplayCheck:
        """Check positive scaling and positive scaling plus a common offset."""
        if not 0 < lower < mean < upper or not math.isfinite(upper):
            msg = "Require positive finite replay values with the mean between limits"
            raise ValueError(msg)
        raw = tuple(map(Fraction, (lower, mean, upper)))
        target = self.lower, self.mean, self.upper
        pairs = tuple(zip(raw, target, strict=True))
        low = max((2 * y - 1) / (2 * x) for x, y in pairs)
        high = min((2 * y + 1) / (2 * x) for x, y in pairs)
        # A singleton intersection must also satisfy ties-to-even rounding.
        scale = low < high or (
            low == high and all(round(x * low) == y for x, y in pairs)
        )

        # An affine change preserves where the mean falls between the limits.
        # Each end of the interpolated interval can move by half a dollar,
        # as can the mean. At a gap of exactly one all three ties must work.
        a, b, c = raw
        position = (b - a) / (c - a)
        gap = abs(self.lower + position * (self.upper - self.lower) - self.mean)
        affine = gap < 1 or (gap == 1 and all(y % 2 == 0 for y in target))
        delta = {
            name: round(x) - y
            for name, (x, y) in zip(("lower", "mean", "upper"), pairs, strict=True)
        }
        return DisplayCheck(delta, not any(delta.values()), scale, affine)


@dataclass(frozen=True)
class GammaReplay:
    """Two point estimates and one percentile interval for the simulated mean."""

    mean: float
    bootstrap_mean: float
    lower: float
    upper: float


def replay_gamma(fit: GammaDistribution) -> GammaReplay:
    """Restart the legacy stream per row and continue it through resampling."""
    fit = GammaDistribution.model_validate(fit.model_dump(by_alias=True))
    rng = RandomState(_SEED)
    draws = rng.gamma(fit.shape, fit.scale, size=_DRAWS)
    if not np.all(np.isfinite(draws) & (draws > 0)):
        msg = "Require finite positive gamma draws"
        raise ValueError(msg)
    try:
        with np.errstate(over="raise", invalid="raise"):
            return _bootstrap(draws, rng)
    except FloatingPointError as exc:
        msg = "Gamma replay overflow or invalid mean"
        raise ValueError(msg) from exc


def _bootstrap(
    draws: NDArray[np.float64],
    rng: RandomState,
) -> GammaReplay:
    means = np.empty(_RESAMPLES)
    for start in range(0, _RESAMPLES, _BATCH):
        block = means[start : start + _BATCH]
        indices = rng.randint(0, _DRAWS, size=(len(block), _DRAWS))
        block[:] = draws[indices].mean(axis=1)
    lower, upper = np.quantile(means, [0.025, 0.975], method="linear")
    return GammaReplay(
        float(draws.mean()),
        float(means.mean()),
        float(lower),
        float(upper),
    )


class _Row(StrictPSAModel):
    table: int = Field(ge=5, le=6)
    role: Literal[
        "admin staff",
        "bioinformatics staff",
        "lab technician",
        "medical scientist",
        "pathologists",
    ]
    jurisdiction: Literal["NSW", "QLD", "SA", "VIC", "WA", "ALL"]

    @property
    def identity(self) -> tuple[int, str, str]:
        return self.table, self.role, self.jurisdiction


class _FitRow(_Row):
    fit: GammaDistribution


class _ReferenceRow(_Row):
    pdf_page: int = Field(gt=0)
    value: PublishedCosts


class _Fits(StrictPSAModel):
    workbook_sha256: str = Field(pattern="^[0-9a-f]{64}$")
    method: str = Field(pattern=r"\S")
    rows: tuple[_FitRow, ...] = Field(min_length=_ROWS, max_length=_ROWS)


class _Reference(StrictPSAModel):
    source: dict[str, str] = Field(min_length=1)
    rows: tuple[_ReferenceRow, ...] = Field(min_length=_ROWS, max_length=_ROWS)


def compare_publication(fits: bytes, reference: bytes) -> dict[str, object]:
    """Join two complete panels by identity and retain the unadjusted differences."""
    inputs = _Fits.model_validate_json(fits)
    journal = _Reference.model_validate_json(reference)
    targets = {row.identity: row for row in journal.rows}
    if len(targets) != _ROWS or len({r.identity for r in inputs.rows}) != _ROWS:
        msg = "Reject duplicate table, role and jurisdiction identities"
        raise ValueError(msg)
    exact = {5: 0, 6: 0}
    bootstrap_exact = {5: 0, 6: 0}
    rows: list[dict[str, object]] = []
    simulated: dict[tuple[float, float], GammaReplay] = {}
    for row in inputs.rows:
        target = targets[row.identity]
        key = row.fit.shape, row.fit.scale
        if key not in simulated:
            simulated[key] = replay_gamma(row.fit)
        result = simulated[key]
        sample = target.value.compare(result.lower, result.mean, result.upper)
        bootstrap = target.value.compare(
            result.lower,
            result.bootstrap_mean,
            result.upper,
        )
        exact[row.table] += int(sample.exact)
        bootstrap_exact[row.table] += int(bootstrap.exact)
        rows.append(
            {
                **target.model_dump(),
                "fit": row.fit.model_dump(by_alias=True),
                "replay": asdict(result),
                "sample": asdict(sample),
                "bootstrap": asdict(bootstrap),
            },
        )
    return {
        "fits_sha256": sha256(fits).hexdigest(),
        "reference_sha256": sha256(reference).hexdigest(),
        "workbook_sha256": inputs.workbook_sha256,
        "method": inputs.method,
        "source": journal.source,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "stream": "RandomState MT19937 restarted per fit, continued for bootstrap",
        "seed": _SEED,
        "draws": _DRAWS,
        "resamples": _RESAMPLES,
        "interval": "linear 2.5 and 97.5 percentiles of bootstrap means",
        "exact_rows": exact,
        "bootstrap_exact_rows": bootstrap_exact,
        "matched": sum(exact.values()) == _ROWS,
        "rows": rows,
    }


def main(argv: list[str] | None = None) -> int:
    """Write the candidate comparison even if the sample means or limits differ."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fits", required=True, type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    report = compare_publication(args.fits.read_bytes(), args.reference.read_bytes())
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    return 0 if report["matched"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
