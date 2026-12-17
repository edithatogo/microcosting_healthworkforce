# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
# src/psa_analysis.py
"""Simulate workforce costs using declared parameter distributions."""

import json
import logging
from hashlib import sha256
from pathlib import Path
from typing import Any, NotRequired, TypedDict, Unpack, cast
lazy from collections.abc import Callable, Iterator, Mapping

import polars as pl
from pydantic import ConfigDict, Field, TypeAdapter, with_config

from microcosting_healthworkforce.contracts import parameter_mapping
from microcosting_healthworkforce.formula_engine import apply_formulas, prepare_formulas
from microcosting_healthworkforce.numeric import numeric
from microcosting_healthworkforce.psa_simulation import (
    Distribution,
    DrawScope,
    DrawSharing,
    ProductiveTime,
    SimulationSpec,
    StrictPSAModel,
    complete_mean_cost,
    parameter_draws,
    prepare_row_weights,
)

logger = logging.getLogger(__name__)


def parse_psa_scenarios(data: str | bytes) -> list[dict[str, Any]]:
    """Reject duplicate JSON fields before one action can replace another."""

    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result = dict(pairs)
        if len(result) != len(pairs):
            message = "Duplicate PSA JSON field"
            raise ValueError(message)
        return result

    return cast("list[dict[str, Any]]", json.loads(data, object_pairs_hook=unique))


def load_psa_scenarios(file_path: str) -> list[dict[str, Any]]:
    """Load the PSA scenario definitions from a specified JSON file."""
    try:
        with Path(file_path).open() as f:
            return parse_psa_scenarios(f.read())
    except FileNotFoundError as error:
        message = f"PSA scenarios file not found at: {file_path}"
        raise FileNotFoundError(message) from error
    except json.JSONDecodeError as error:
        message = f"Invalid JSON format in PSA scenarios file: {file_path}"
        raise ValueError(message) from error


class StatisticalWeight(StrictPSAModel):
    """One workforce identity's share of the aggregate cost."""

    model_config = ConfigDict(frozen=True)
    jurisdiction: str = Field(pattern=r"\S")
    personnel_type: str = Field(pattern=r"\S")
    share: float = Field(ge=0, le=1, allow_inf_nan=False)


class PSAWeighting(StrictPSAModel):
    """Resolved statistical weights in identity order for one analysis."""

    model_config = ConfigDict(frozen=True)
    basis: str = Field(pattern=r"\S")
    rows: tuple[StatisticalWeight, ...] = Field(min_length=1)

    def digest(self) -> str:
        """Bind the stated basis and resolved shares independently of file layout."""
        payload = json.dumps(
            self.model_dump(),
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        )
        return sha256(payload.encode("utf-8")).hexdigest()


@with_config(ConfigDict(strict=True, extra="forbid", arbitrary_types_allowed=True))
class PSAOptions(TypedDict):
    """The optional seed, audit callbacks and explicit aggregation weights."""

    seed: NotRequired[int]
    record_draw: NotRequired[Callable[[int, Mapping[str, float]], None] | None]
    record_scope: NotRequired[Callable[[str, DrawScope, pl.Series], None]]
    record_time: NotRequired[Callable[[ProductiveTime], None]]
    record_sharing: NotRequired[Callable[[str, DrawSharing, tuple[str, ...]], None]]
    record_weights: NotRequired[Callable[[PSAWeighting], None]]
    row_weights: NotRequired[pl.DataFrame | None]
    weight_basis: NotRequired[str | None]


PSA_OPTIONS = TypeAdapter(PSAOptions)


def _aggregation_weights(
    expected_identity: pl.DataFrame | None,
    settings: PSAOptions,
) -> dict[tuple[str, str], float] | None:
    """Keep draw selection independent from the final row weights."""
    row_weights = settings.get("row_weights")
    basis = settings.get("weight_basis")
    if row_weights is None:
        if basis is not None:
            message = "PSA weight basis requires row weights"
            raise ValueError(message)
        return None
    if basis is None or not basis.strip():
        message = "PSA row weights require an explicit basis"
        raise ValueError(message)
    normalized = prepare_row_weights(expected_identity, row_weights)
    if "record_weights" in settings:
        rows = tuple(
            StatisticalWeight(jurisdiction=state, personnel_type=role, share=share)
            for (state, role), share in sorted(normalized.items())
        )
        settings["record_weights"](PSAWeighting(basis=basis, rows=rows))
    return normalized


def _sample_inputs(
    base_inputs: pl.DataFrame,
    param_to_col_map: dict[str, str],
    scenarios: list[dict[str, Any]],
    spec: SimulationSpec,
    settings: PSAOptions,
) -> Iterator[tuple[pl.DataFrame, dict[str, float]]]:
    """Apply each raw draw to the same prepared inputs and retain it for audit."""
    masks: dict[str, pl.Series] = {}

    def prepare_scope(name: str, scope: DrawScope) -> None:
        column = param_to_col_map[name]
        mask = scope.mask(base_inputs, column)
        masks[column] = mask
        if "record_scope" in settings:
            settings["record_scope"](name, scope, mask.clone())

    scaled_column: str | None = None

    def prepare_time(application: ProductiveTime, distribution: Distribution) -> None:
        nonlocal scaled_column
        column = param_to_col_map["productive_time_factor"]
        application.check_support(distribution, base_inputs[column])
        if application.mode == "baseline_multiplier":
            scaled_column = column
        if "record_time" in settings:
            settings["record_time"](application)

    groups: dict[str, tuple[str | None, ...]] = {}

    def prepare_sharing(name: str, sharing: DrawSharing) -> tuple[str, ...]:
        column = param_to_col_map[name]
        labels = sharing.keys(base_inputs, column, masks.get(column))
        groups[column] = labels
        keys = tuple(sorted({label for label in labels if label is not None}))
        if "record_sharing" in settings:
            settings["record_sharing"](name, sharing, keys)
        return keys

    draws = parameter_draws(
        scenarios,
        param_to_col_map,
        set(base_inputs.columns),
        spec,
        on_scope=prepare_scope,
        on_time=prepare_time,
        on_sharing=prepare_sharing,
    )
    targets: list[str] = []
    for sampled in draws:
        if not targets:
            targets = [key for key in sampled if key in base_inputs]
            targets.extend(groups)
        replacements = (
            _draw_column(
                column,
                sampled,
                groups.get(column),
                masks.get(column),
                scaled_column=scaled_column,
            )
            for column in targets
        )
        yield base_inputs.with_columns(replacements), sampled


def _draw_column(
    column: str,
    sampled: dict[str, float],
    labels: tuple[str | None, ...] | None,
    mask: pl.Series | None,
    *,
    scaled_column: str | None,
) -> pl.Expr:
    """Apply a scalar or a row-aligned draw with the same baseline semantics."""
    if labels is None:
        draw = pl.lit(sampled[column], dtype=pl.Float64)
    else:
        values = [sampled[key] if key is not None else None for key in labels]
        draw = pl.lit(pl.Series(values, dtype=pl.Float64))
    if column == scaled_column:
        draw = pl.col(column).cast(pl.Float64) * draw
    if mask is not None:
        draw = pl.when(mask).then(draw).otherwise(pl.col(column))
    return draw.alias(column)


def run_psa_analysis(
    base_case_df: pl.DataFrame,
    formulas_data: dict[str, Any],
    calculation_pipeline: Callable[[pl.DataFrame, dict[str, Any]], pl.DataFrame],
    scenarios: list[dict[str, Any]],
    iterations: int,
    **options: Unpack[PSAOptions],
) -> pl.DataFrame:
    """Simulate costs and optionally record each successfully costed draw."""
    logger.info("--- Running %s PSA Iterations ---", iterations)
    settings = PSA_OPTIONS.validate_python(options)
    spec = SimulationSpec(iterations=iterations, seed=settings.get("seed", 20261103))
    record_draw = settings.get("record_draw")
    all_results: list[dict[str, int | float]] = []

    param_to_col_map = parameter_mapping(formulas_data)
    # A caller may pass the calculated base case, as the original CLI did.
    # Derived costs must be recalculated after sampling, rather than cached.
    derived = [
        output["name"] + "_Y0"
        for output in formulas_data.get("outputs", [])
        if "name" in output
    ]
    base_inputs = base_case_df.drop(derived, strict=False)
    keys = [key for key in ("Jurisdiction", "Personnel type") if key in base_inputs]
    expected_identity = base_inputs.select(keys) if keys else None
    normalized_weights = _aggregation_weights(expected_identity, settings)
    draws = _sample_inputs(base_inputs, param_to_col_map, scenarios, spec, settings)
    prepared: Callable[[pl.DataFrame], pl.DataFrame] | None = None
    for i, (iter_df, sampled) in enumerate(draws, start=1):
        if i % 100 == 0:
            logger.info("Running iteration %s/%s...", i, iterations)
        if calculation_pipeline is apply_formulas:
            if prepared is None:
                prepared = prepare_formulas(iter_df, formulas_data)
            result_df = prepared(iter_df)
        else:
            result_df = calculation_pipeline(iter_df, formulas_data)
        mean_cost = complete_mean_cost(
            result_df,
            base_inputs.height,
            expected_identity=expected_identity,
            row_weights=normalized_weights,
        )
        all_results.append({"iteration": i, "mean_cost": mean_cost})
        if record_draw is not None:
            record_draw(i, sampled)

    return pl.DataFrame(all_results)


def report_psa_results(psa_results_df: pl.DataFrame) -> None:
    """Print a summary report of the PSA results."""
    logger.info("--- PSA Results Summary ---")
    if psa_results_df.is_empty():
        logger.info("No PSA results to report.")
        return

    logger.warning(
        "Exploratory PSA: results are conditional on supplied assumptions and are "
        "not scientifically validated by this calculation.",
    )
    mean_cost = numeric(psa_results_df["mean_cost"].mean())
    logger.info("Number of Iterations: %s", len(psa_results_df))
    logger.info("Average Mean Cost: %s", format(mean_cost, ",.2f"))
    if psa_results_df.height == 1:
        logger.info("Standard Deviation: undefined for one iteration")
        logger.info("Simulation percentile interval: not estimated for one iteration")
        return
    std_dev = numeric(psa_results_df["mean_cost"].std())
    percentile_interval = (
        numeric(psa_results_df["mean_cost"].quantile(0.025, interpolation="linear")),
        numeric(psa_results_df["mean_cost"].quantile(0.975, interpolation="linear")),
    )

    logger.info("Standard Deviation: %s", format(std_dev, ",.2f"))
    logger.info(
        "95%% simulation percentile interval: (%s - %s)",
        format(percentile_interval[0], ",.2f"),
        format(percentile_interval[1], ",.2f"),
    )
