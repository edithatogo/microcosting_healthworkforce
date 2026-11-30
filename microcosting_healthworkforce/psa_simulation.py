# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Shared finite, ordered sampling contracts for workforce PSA entry points."""

import math
from typing import Annotated, Literal, Self
lazy from collections.abc import Iterator

import numpy as np
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    TypeAdapter,
    model_validator,
)
lazy import polars as pl

from microcosting_healthworkforce.numeric import numeric


class StrictPSAModel(BaseModel):
    """Reject coercion and undeclared fields at a simulation boundary."""

    model_config = ConfigDict(strict=True, extra="forbid")


class SimulationSpec(StrictPSAModel):
    """Require an actual positive run length and a nonnegative integer seed."""

    iterations: int = Field(gt=0)
    seed: int = Field(ge=0)


class NormalDistribution(StrictPSAModel):
    """Retain finite normal parameters, including a deterministic zero scale."""

    kind: Literal["normal"] = Field(alias="type")
    mean: FiniteFloat
    std_dev: FiniteFloat = Field(ge=0)


class UniformDistribution(StrictPSAModel):
    """Retain ordered finite uniform endpoints without changing their units."""

    kind: Literal["uniform"] = Field(alias="type")
    lower: FiniteFloat = Field(alias="min")
    upper: FiniteFloat = Field(alias="max")

    @model_validator(mode="after")
    def validate_bounds(self) -> Self:
        """Reject reversed endpoints before any parameter is drawn."""
        if self.upper < self.lower:
            message = "Uniform minimum must not exceed maximum"
            raise ValueError(message)
        return self


class GammaDistribution(StrictPSAModel):
    """Accept explicit finite positive gamma shape and scale parameters."""

    kind: Literal["gamma"] = Field(alias="type")
    shape: FiniteFloat = Field(gt=0)
    scale: FiniteFloat = Field(gt=0)


class TriangularDistribution(StrictPSAModel):
    """Retain ordered finite triangular endpoints and mode."""

    kind: Literal["triangular"] = Field(alias="type")
    lower: FiniteFloat = Field(alias="min")
    mode: FiniteFloat
    upper: FiniteFloat = Field(alias="max")

    @model_validator(mode="after")
    def validate_bounds(self) -> Self:
        """Reject a zero-width triangle or a mode outside its support."""
        if not self.lower <= self.mode <= self.upper or self.lower == self.upper:
            message = "Triangular support must contain its mode and have positive width"
            raise ValueError(message)
        return self


Distribution = Annotated[
    NormalDistribution
    | UniformDistribution
    | GammaDistribution
    | TriangularDistribution,
    Field(discriminator="kind"),
]


class PSAScenario(StrictPSAModel):
    """Name one independently drawn parameter in the declared source order."""

    parameter_to_vary: str = Field(min_length=1)
    distribution: Distribution


SCENARIO_ADAPTER = TypeAdapter(Annotated[list[PSAScenario], Field(min_length=1)])


def sample_distribution(distribution: Distribution, rng: np.random.Generator) -> float:
    """Use the unchanged NumPy scalar distributions and reject nonfinite draws."""
    if isinstance(distribution, NormalDistribution):
        value = float(rng.normal(distribution.mean, distribution.std_dev))
    elif isinstance(distribution, UniformDistribution):
        value = float(rng.uniform(distribution.lower, distribution.upper))
    elif isinstance(distribution, GammaDistribution):
        value = float(rng.gamma(distribution.shape, distribution.scale))
    else:
        value = float(
            rng.triangular(
                distribution.lower,
                distribution.mode,
                distribution.upper,
            ),
        )
    if not math.isfinite(value):
        message = "PSA produced a nonfinite parameter draw"
        raise ValueError(message)
    return value


def parameter_draws(
    scenarios: object,
    mapping: dict[str, str],
    columns: set[str],
    spec: SimulationSpec,
) -> Iterator[dict[str, float]]:
    """Validate the entire joint specification before yielding ordered draws."""
    declared = SCENARIO_ADAPTER.validate_python(scenarios)
    names = [scenario.parameter_to_vary for scenario in declared]
    if len(set(names)) != len(names):
        message = "PSA parameter definitions must be unique"
        raise ValueError(message)
    if set(names) - mapping.keys():
        message = "PSA contains an unmapped parameter"
        raise ValueError(message)
    targets = [mapping[name] for name in names]
    if len(set(targets)) != len(targets) or set(targets) - columns:
        message = "PSA target columns must exist and be unambiguous"
        raise ValueError(message)
    rng = np.random.default_rng(spec.seed)
    for _ in range(spec.iterations):
        yield {
            column: sample_distribution(scenario.distribution, rng)
            for column, scenario in zip(targets, declared, strict=True)
        }


_WEIGHT_KEYS = ("Jurisdiction", "Personnel type")


def _weight_identities(frame: pl.DataFrame) -> list[tuple[str, str]]:
    """Require unique, nonblank identities in either input table."""
    message = "PSA row weights require unique, complete workforce identities"
    result: list[tuple[str, str]] = []
    for jurisdiction, role in frame.select(_WEIGHT_KEYS).iter_rows():
        if not (
            isinstance(jurisdiction, str)
            and jurisdiction.strip()
            and isinstance(role, str)
            and role.strip()
        ):
            raise ValueError(message)
        result.append((jurisdiction, role))
    if len(result) != len(set(result)):
        raise ValueError(message)
    return result


def prepare_row_weights(
    identity: pl.DataFrame | None,
    weights: pl.DataFrame,
) -> dict[tuple[str, str], float]:
    """Validate and normalize caller weights against unique workforce identities."""
    if (
        identity is None
        or identity.columns != list(_WEIGHT_KEYS)
        or identity.is_empty()
    ):
        message = "PSA row weights require unique, complete workforce identities"
        raise ValueError(message)
    if set(weights.columns) != {*_WEIGHT_KEYS, "weight"}:
        message = "PSA row weights require both identity columns and weight"
        raise ValueError(message)

    expected = _weight_identities(identity)
    actual = _weight_identities(weights)
    if set(actual) != set(expected):
        message = "PSA row weights must cover exactly the workforce identities"
        raise ValueError(message)
    column = weights["weight"]
    if not column.dtype.is_numeric() or column.null_count():
        message = "PSA row weights must be finite nonnegative numbers"
        raise ValueError(message)
    values = [float(value) for value in column]
    if not all(math.isfinite(value) and value >= 0 for value in values):
        message = "PSA row weights must be finite nonnegative numbers"
        raise ValueError(message)
    largest = max(values, default=0.0)
    if largest <= 0:
        message = "PSA row weights must include a positive weight"
        raise ValueError(message)
    scaled = [value / largest for value in values]
    total = math.fsum(scaled)
    return {key: value / total for key, value in zip(actual, scaled, strict=True)}


def complete_mean_cost(
    result: pl.DataFrame,
    expected_rows: int,
    *,
    expected_identity: pl.DataFrame | None = None,
    row_weights: dict[tuple[str, str], float] | None = None,
) -> float:
    """Reject incomplete costs before applying the selected aggregation."""
    column = "Calculated_Cost_Mid_Y0"
    if expected_rows <= 0 or result.height != expected_rows or column not in result:
        message = "PSA calculation must retain every workforce row and its cost"
        raise ValueError(message)
    if expected_identity is not None:
        keys = expected_identity.columns
        message = "PSA calculation must retain the original workforce row identities"
        if not set(keys).issubset(result.columns):
            raise ValueError(message)
        actual = result.select(keys)
        if not actual.equals(expected_identity) and not actual.sort(keys).equals(
            expected_identity.sort(keys),
        ):
            raise ValueError(message)
    costs = result[column]
    if (
        not costs.dtype.is_numeric()
        or costs.null_count()
        or not costs.is_finite().all()
    ):
        message = "PSA requires a complete finite numeric cost for every row"
        raise ValueError(message)
    if row_weights is None:
        mean = numeric(costs.mean())
    else:
        if expected_identity is None or expected_identity.columns != list(_WEIGHT_KEYS):
            message = "PSA row weights require the original workforce identities"
            raise ValueError(message)
        identities = _weight_identities(result)
        values = list(row_weights.values())
        if (
            set(identities) != set(row_weights)
            or not all(math.isfinite(value) and 0 <= value <= 1 for value in values)
            or not math.isclose(math.fsum(values), 1.0, rel_tol=1e-12, abs_tol=1e-12)
        ):
            message = "PSA normalized row weights must match the workforce identities"
            raise ValueError(message)
        mean = math.fsum(
            float(cost) * row_weights[identity]
            for identity, cost in zip(identities, costs, strict=True)
        )
    if not math.isfinite(mean):
        message = "PSA mean cost is nonfinite"
        raise ValueError(message)
    return mean
