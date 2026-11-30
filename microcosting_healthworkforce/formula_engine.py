# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
# src/formula_engine.py
"""Compile configured arithmetic into Polars expressions."""

import ast
import json
import logging
import math
import operator
from functools import lru_cache
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import TYPE_CHECKING, cast

import polars as pl

from microcosting_healthworkforce.contracts import (
    FORMULA_ADAPTER,
    FormulaDefinition,
    FormulaDocument,
    OutputDefinition,
)

if TYPE_CHECKING:
    from collections.abc import Callable

logger = logging.getLogger(__name__)


def load_formulas(file_path: str) -> FormulaDocument:
    """Load and validate formula definitions from a JSON file.

    Args:
        file_path: The absolute path to the JSON file containing the formulas.

    Returns:
        A dictionary containing the parsed formula definitions.

    Raises:
        FileNotFoundError: If the specified file does not exist.
        ValueError: If the JSON file is malformed or missing required keys.

    """
    try:
        with Path(file_path).open() as f:
            source: object = json.load(f)
    except FileNotFoundError as error:
        message = f"Formula file not found at: {file_path}"
        raise FileNotFoundError(message) from error
    except json.JSONDecodeError as error:
        message = f"Invalid JSON format in file: {file_path}"
        raise ValueError(message) from error

    if isinstance(source, dict):
        raw = cast("dict[object, object]", source)
        if {"formulas", "outputs"} <= raw.keys():
            document, _, _ = _validate_document(raw)
            return document
    message = f"'{file_path}' is missing required keys: 'formulas' and/or 'outputs'."
    raise ValueError(message)


def compile_expression(node: ast.AST, parameters: dict[str, pl.Expr]) -> pl.Expr:
    """Compile the supported arithmetic AST using explicit parameter bindings."""
    operations: dict[type[ast.operator], Callable[[pl.Expr, pl.Expr], pl.Expr]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: lambda a, b: a / b,
        ast.Pow: lambda a, b: a**b,
    }
    if isinstance(node, ast.Constant) and (
        type(node.value) is int
        or (type(node.value) is float and math.isfinite(node.value))
    ):
        return pl.lit(node.value)
    if isinstance(node, ast.Name) and node.id in parameters:
        return parameters[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in operations:
        return operations[type(node.op)](
            compile_expression(node.left, parameters),
            compile_expression(node.right, parameters),
        )
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = compile_expression(node.operand, parameters)
        return -value if isinstance(node.op, ast.USub) else value
    message = "Unsupported workforce formula expression"
    raise ValueError(message)


@lru_cache(maxsize=128)
def _checked_expression(expression: str, parameters: tuple[str, ...]) -> ast.expr:
    """Reuse checked syntax for identical declarations across repeated runs."""
    node = ast.parse(expression, mode="eval").body
    compile_expression(node, dict.fromkeys(parameters, pl.lit(1.0)))
    return node


def _required_bindings(
    formulas: dict[str, FormulaDefinition],
) -> dict[str, set[str]]:
    """Return each formula's external parameters in dependency order."""
    dependencies: dict[str, list[str]] = {}
    for key, definition in formulas.items():
        if "parameters" not in definition:
            message = f"Formula {key!r} has no parameter declaration"
            raise ValueError(message)
        parameters = definition["parameters"]
        if len(parameters) != len(set(parameters)):
            message = f"Formula {key!r} repeats a parameter"
            raise ValueError(message)
        declared = definition.get("dependencies", [])
        for dependency in declared:
            if dependency not in formulas:
                message = f"Formula {key!r} has unknown dependency {dependency!r}"
                raise ValueError(message)
            if dependency not in parameters:
                message = f"Formula {key!r} must declare {dependency!r} as a parameter"
                raise ValueError(message)
        dependencies[key] = declared

    bindings: dict[str, set[str]] = {}
    try:
        for key in TopologicalSorter(dependencies).static_order():
            required = set(formulas[key].get("parameters", []))
            required.difference_update(dependencies[key])
            for dependency in dependencies[key]:
                required.update(bindings[dependency])
            bindings[key] = required
    except CycleError as error:
        message = "Cyclic formula dependency"
        raise ValueError(message) from error
    return bindings


def _validate_outputs(
    outputs: list[OutputDefinition],
    bindings: dict[str, set[str]],
) -> None:
    """Require distinct outputs with complete source or formula declarations."""
    names: set[str] = set()
    for output in outputs:
        name = output["name"]
        if not name.strip() or name in names:
            message = f"Duplicate or blank formula output name: {name!r}"
            raise ValueError(message)
        names.add(name)
        if output["calculation_method"] == "direct":
            if not output.get("source_column", "").strip():
                message = f"Direct output {name!r} requires a source column"
                raise ValueError(message)
            continue
        if output["calculation_method"] != "formula":
            message = f"Unknown calculation method for output {name!r}"
            raise ValueError(message)
        formula_id = output.get("uses_formula")
        if formula_id is None or formula_id not in bindings:
            message = f"Output {name!r} references unknown formula {formula_id!r}"
            raise ValueError(message)
        mapping = output.get("parameter_mapping", {})
        missing = sorted(
            parameter
            for parameter in bindings[formula_id]
            if not mapping.get(parameter, "").strip()
        )
        if "parameter_mapping" not in output or missing:
            message = f"Output {name!r} has missing parameter mapping: {missing}"
            raise ValueError(message)


def _validate_document(
    source: object,
) -> tuple[FormulaDocument, dict[str, FormulaDefinition], dict[str, ast.expr]]:
    """Validate the graph and restricted expression grammar before valuation."""
    document = FORMULA_ADAPTER.validate_python(source)
    formulas = {definition["id"]: definition for definition in document["formulas"]}
    if len(formulas) != len(document["formulas"]):
        message = "Duplicate formula ID"
        raise ValueError(message)
    if any(not key.strip() for key in formulas):
        message = "Formula ID must not be blank"
        raise ValueError(message)
    _validate_outputs(document["outputs"], _required_bindings(formulas))
    expressions: dict[str, ast.expr] = {}
    for key, definition in formulas.items():
        try:
            expressions[key] = _checked_expression(
                definition["expression"],
                tuple(definition.get("parameters", [])),
            )
        except SyntaxError as error:
            message = f"Invalid expression for formula {key!r}"
            raise ValueError(message) from error
    return document, formulas, expressions


def _warn_default_productivity(data: pl.DataFrame, names: list[str | None]) -> None:
    """Report compatibility fallbacks using the actual values in this evaluation."""
    for name in names:
        if name is None or name not in data or (data[name] == 0).any():
            logger.warning("Productive time factor is 0 or missing; using 1.0")


def apply_formulas(
    data_df: pl.DataFrame,
    formulas_data: object,
) -> pl.DataFrame:
    """Compile and evaluate the declared formulas for these inputs."""
    return prepare_formulas(data_df, formulas_data)(data_df)


def prepare_formulas(
    data_df: pl.DataFrame,
    formulas_data: object,
) -> Callable[[pl.DataFrame], pl.DataFrame]:
    """Compile the declared outputs for repeated evaluation on the same columns."""
    document, formulas, expressions = _validate_document(formulas_data)
    columns = set(data_df.columns)
    outputs: list[pl.Expr] = []
    productive_columns: list[str | None] = []

    def column(name: str) -> pl.Expr:
        if name in columns:
            return pl.col(name).cast(pl.Float64)
        return pl.lit(0.0)

    def resolve(key: str, mapping: dict[str, str]) -> pl.Expr:
        definition = formulas[key]
        deps = definition.get("dependencies", [])
        args = {
            p: resolve(p, mapping) if p in deps else column(mapping[p])
            for p in definition.get("parameters", [])
        }
        if "productive_time_factor" in args:
            productive_columns.append(mapping.get("productive_time_factor"))
            value = args["productive_time_factor"]
            args["productive_time_factor"] = (
                pl.when(value == 0).then(1.0).otherwise(value)
            )
        return compile_expression(expressions[key], args)

    for output in document["outputs"]:
        name = str(output["name"]) + "_Y0"
        if name in columns:
            continue
        expr = _output_expression(columns, output, resolve)
        outputs.append(expr.alias(name))

    def calculate(data: pl.DataFrame) -> pl.DataFrame:
        if set(data.columns) != columns:
            message = "Prepared formulas require the same input columns"
            raise ValueError(message)
        _warn_default_productivity(data, productive_columns)
        return data.with_columns(outputs)

    return calculate


def _output_expression(
    columns: set[str],
    output: OutputDefinition,
    resolve: Callable[[str, dict[str, str]], pl.Expr],
) -> pl.Expr:
    """Select the declared output method without altering formula resolution."""
    if output["calculation_method"] == "direct" and "source_column" in output:
        source = output["source_column"]
        return pl.col(source) if source in columns else pl.lit(0.0)
    if (
        output["calculation_method"] == "formula"
        and "uses_formula" in output
        and "parameter_mapping" in output
    ):
        return resolve(output["uses_formula"], output["parameter_mapping"])
    message = "Unknown calculation method"
    raise ValueError(message)
