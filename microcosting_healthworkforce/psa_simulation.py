# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Shared finite, ordered sampling contracts for workforce PSA entry points."""

import json
import math
from operator import itemgetter
from typing import Annotated, Literal, Self, TypedDict, Unpack
lazy from collections.abc import Callable, Iterator

import numpy as np
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    TypeAdapter,
    model_validator,
    with_config,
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


def _support(distribution: Distribution) -> tuple[float, float]:
    """Return closed support endpoints, including a constant normal draw."""
    if isinstance(distribution, UniformDistribution | TriangularDistribution):
        return distribution.lower, distribution.upper
    if isinstance(distribution, GammaDistribution):
        return 0.0, math.inf
    if distribution.std_dev == 0:
        return distribution.mean, distribution.mean
    return -math.inf, math.inf


class RowDecision(StrictPSAModel):
    """Choose one action for one exact workforce identity."""

    jurisdiction: str
    personnel_type: str
    action: Literal["draw", "baseline"]


class DrawApplication(StrictPSAModel):
    """Bind an explicit interpretation to its period and rationale."""

    version: int = Field(ge=1, le=1)
    period: str = Field(pattern=r"\S")
    basis: str = Field(pattern=r"\S")


class ProductiveTime(DrawApplication):
    """Apply a draw as a fraction or a change to each prepared fraction."""

    mode: Literal["absolute_fraction", "baseline_multiplier"]

    def check_support(self, distribution: Distribution, baseline: pl.Series) -> None:
        """Check every possible effective fraction before starting a run."""
        lower, upper = _support(distribution)
        if not math.isfinite(upper):
            message = "Explicit productive time requires bounded support"
            raise ValueError(message)

        if self.mode == "baseline_multiplier":
            message = "Baseline productive time must be a fraction in (0, 1]"
            if (
                not baseline.dtype.is_numeric()
                or baseline.is_empty()
                or baseline.null_count()
            ):
                raise ValueError(message)
            fractions = baseline.cast(pl.Float64)
            if not fractions.is_between(0, 1, closed="right").all():
                raise ValueError(message)
            lower *= numeric(fractions.min())
            upper *= numeric(fractions.max())
        if not 0 < lower <= upper <= 1:
            message = (
                "Effective productive time must stay in (0, 1] over the full support"
            )
            raise ValueError(message)


class DrawScope(DrawApplication):
    """Declare who receives the sampled value and why."""

    rows: list[RowDecision] = Field(min_length=1)

    def mask(self, frame: pl.DataFrame, column: str) -> pl.Series:
        """Align the complete declaration once to the original row order."""
        if not set(_WORKFORCE_KEYS).issubset(frame.columns):
            message = "PSA scope requires both workforce identity columns"
            raise ValueError(message)
        keys = _workforce_identities(frame)
        selected = {
            (row.jurisdiction, row.personnel_type): row.action == "draw"
            for row in self.rows
        }
        if len(selected) != len(self.rows) or set(selected) != set(keys):
            message = "PSA scope must cover each workforce identity exactly once"
            raise ValueError(message)
        if not any(selected.values()):
            message = "PSA scope must apply the draw to at least one row"
            raise ValueError(message)
        mask = pl.Series([selected[key] for key in keys])
        retained = frame[column].filter(~mask)
        if (
            not retained.dtype.is_numeric()
            or retained.null_count()
            or not retained.is_finite().all()
        ):
            message = "PSA scope requires finite numeric baseline values"
            raise ValueError(message)
        return mask


SCOPE_UNITS = {
    "super_rate": "fraction",
    "professional_development_allowance": "AUD/year",
}


class DrawSharing(DrawApplication):
    """Choose which workforce rows receive the same draw of one parameter."""

    by: Literal["jurisdiction", "personnel_type", "row"]

    def keys(
        self,
        frame: pl.DataFrame,
        column: str,
        mask: pl.Series | None,
    ) -> tuple[str | None, ...]:
        """Encode each active group without delimiter or row-order ambiguity."""
        if frame.is_empty() or not set(_WORKFORCE_KEYS).issubset(frame.columns):
            message = "PSA sharing requires complete workforce identities"
            raise ValueError(message)
        keys: list[str | None] = []
        for i, identity in enumerate(_workforce_identities(frame)):
            if mask is not None and not mask[i]:
                keys.append(None)
                continue
            group = identity
            if self.by == "jurisdiction":
                group = identity[:1]
            elif self.by == "personnel_type":
                group = identity[1:]
            keys.append(json.dumps([column, self.by, *group], separators=(",", ":")))
        return tuple(keys)


class RankPairing(DrawApplication):
    """Reorder existing common draws against one reference parameter."""

    directions: dict[str, Literal["same", "reverse"]] = Field(min_length=1)

    def reorder(
        self,
        reference: str,
        mapping: dict[str, str],
        samples: list[dict[str, float]],
    ) -> None:
        """Keep iteration order and use original iteration to break rank ties."""
        key = mapping[reference]
        order = sorted(samples, key=itemgetter(key))
        message = "PSA rank pairing requires distinct values for each parameter"
        if order[0][key] == order[-1][key]:
            raise ValueError(message)
        for name, direction in self.directions.items():
            column = mapping[name]
            values = sorted(
                (row[column] for row in samples),
                reverse=direction == "reverse",
            )
            if values[0] == values[-1]:
                raise ValueError(message)
            for row, value in zip(order, values, strict=True):
                row[column] = value


class PSAScenario(StrictPSAModel):
    """Name one sampled parameter in the declared source order."""

    parameter_to_vary: str = Field(min_length=1)
    distribution: Distribution
    application: DrawScope | ProductiveTime | Literal["all"] = "all"
    sharing: DrawSharing | Literal["common"] = "common"
    rank_pairing: RankPairing | None = None

    def baseline_support(self, selected: pl.Series) -> dict[str, int]:
        """Compare selected inputs with the distribution, never its sampled extrema."""
        lower, upper = _support(self.distribution)
        if not selected.dtype.is_numeric():
            return {"below": 0, "within": 0, "above": 0, "unknown": len(selected)}
        values = selected.cast(pl.Float64)
        finite = values.filter(values.is_finite())
        if (
            isinstance(self.application, ProductiveTime)
            and self.application.mode == "baseline_multiplier"
        ):
            # A multiplier of one preserves each validated positive fraction.
            finite = pl.repeat(1.0, len(finite), eager=True)
        below = int((finite < lower).sum())
        above = int((finite > upper).sum())
        return {
            "below": below,
            "within": len(finite) - below - above,
            "above": above,
            "unknown": len(selected) - len(finite),
        }

    @model_validator(mode="after")
    def validate_scope(self) -> Self:
        """Limit the opt-in to parameters with a reviewed unit."""
        if (
            isinstance(self.sharing, DrawSharing)
            and self.parameter_to_vary not in SCOPE_UNITS
            and self.parameter_to_vary != "productive_time_factor"
        ):
            message = "Unsupported PSA sharing parameter"
            raise ValueError(message)
        if (
            isinstance(self.application, DrawScope)
            and self.parameter_to_vary not in SCOPE_UNITS
        ):
            message = "Unsupported PSA scope parameter"
            raise ValueError(message)
        if (
            isinstance(self.application, ProductiveTime)
            and self.parameter_to_vary != "productive_time_factor"
        ):
            message = "Explicit productive time requires productive_time_factor"
            raise ValueError(message)
        return self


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


@with_config(ConfigDict(strict=True, extra="forbid"))
class DrawCallbacks(TypedDict, total=False):
    """Prepare each explicitly declared application before the first draw."""

    on_scope: Callable[[str, DrawScope], None] | None
    on_time: Callable[[ProductiveTime, Distribution], None] | None
    on_sharing: Callable[[str, DrawSharing], tuple[str, ...]] | None


DRAW_CALLBACKS = TypeAdapter(DrawCallbacks)


def parameter_draws(
    scenarios: object,
    mapping: dict[str, str],
    columns: set[str],
    spec: SimulationSpec,
    **callbacks: Unpack[DrawCallbacks],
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
    handlers = DRAW_CALLBACKS.validate_python(callbacks)
    plan = _draw_plan(declared, targets, columns, handlers, spec.seed)
    draws = (
        {key: sample_distribution(distribution, rng) for key, distribution, rng in plan}
        for _ in range(spec.iterations)
    )
    yield from _apply_pairing(declared, mapping, draws)


def _apply_pairing(
    declared: list[PSAScenario],
    mapping: dict[str, str],
    draws: Iterator[dict[str, float]],
) -> Iterator[dict[str, float]]:
    """Only the explicit sensitivity comparison needs the whole sample."""
    requests = [
        (s.parameter_to_vary, s.rank_pairing)
        for s in declared
        if s.rank_pairing is not None
    ]
    if not requests:
        yield from draws
        return
    if len(requests) != 1:
        message = "Specify only one rank pairing per PSA run"
        raise ValueError(message)
    reference, pairing = requests[0]
    common = {s.parameter_to_vary for s in declared if s.sharing == "common"}
    members = {reference, *pairing.directions}
    if reference in pairing.directions or not members <= common:
        message = "PSA rank pairing requires distinct, declared common parameters"
        raise ValueError(message)
    samples = list(draws)
    pairing.reorder(reference, mapping, samples)
    yield from samples


def _draw_plan(
    declared: list[PSAScenario],
    targets: list[str],
    columns: set[str],
    handlers: DrawCallbacks,
    seed: int,
) -> list[tuple[str, Distribution, np.random.Generator]]:
    """Keep the parent stream intact and isolate extra groups per parameter."""
    on_scope = handlers.get("on_scope")
    on_time = handlers.get("on_time")
    on_sharing = handlers.get("on_sharing")
    rng = np.random.default_rng(seed)
    extra = (
        rng.spawn(len(declared)) if any(s.sharing != "common" for s in declared) else []
    )
    plan: list[tuple[str, Distribution, np.random.Generator]] = []
    for index, (column, scenario) in enumerate(zip(targets, declared, strict=True)):
        if isinstance(scenario.application, DrawScope):
            if on_scope is None:
                message = "PSA scope requires a row-aware calculation"
                raise ValueError(message)
            on_scope(scenario.parameter_to_vary, scenario.application)
        elif isinstance(scenario.application, ProductiveTime):
            if on_time is None:
                message = "Explicit productive time requires a row-aware calculation"
                raise ValueError(message)
            on_time(scenario.application, scenario.distribution)
        keys = (column,)
        if isinstance(scenario.sharing, DrawSharing):
            if on_sharing is None:
                message = "PSA sharing requires a row-aware calculation"
                raise ValueError(message)
            keys = on_sharing(scenario.parameter_to_vary, scenario.sharing)
            if not keys or columns.intersection(keys):
                message = "PSA group keys must be distinct from input columns"
                raise ValueError(message)
        plan.extend(
            (key, scenario.distribution, rng if i == 0 else extra[index])
            for i, key in enumerate(keys)
        )
    if len({key for key, _, _ in plan}) != len(plan):
        message = "PSA group keys must be unique"
        raise ValueError(message)
    return plan


_WORKFORCE_KEYS = ("Jurisdiction", "Personnel type")


def _workforce_identities(frame: pl.DataFrame) -> list[tuple[str, str]]:
    """Require unique, nonblank identities in either input table."""
    message = "PSA row weights or scope require unique, complete workforce identities"
    result: list[tuple[str, str]] = []
    for jurisdiction, role in frame.select(_WORKFORCE_KEYS).iter_rows():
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
        or identity.columns != list(_WORKFORCE_KEYS)
        or identity.is_empty()
    ):
        message = (
            "PSA row weights or scope require unique, complete workforce identities"
        )
        raise ValueError(message)
    if set(weights.columns) != {*_WORKFORCE_KEYS, "weight"}:
        message = "PSA row weights require both identity columns and weight"
        raise ValueError(message)

    expected = _workforce_identities(identity)
    actual = _workforce_identities(weights)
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
        if expected_identity is None or expected_identity.columns != list(
            _WORKFORCE_KEYS,
        ):
            message = "PSA row weights require the original workforce identities"
            raise ValueError(message)
        identities = _workforce_identities(result)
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
