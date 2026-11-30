# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Shared, non-coercing contracts for workforce formula and scenario inputs."""

from typing import Literal, NotRequired, TypedDict

from pydantic import ConfigDict, FiniteFloat, TypeAdapter, with_config


@with_config(ConfigDict(extra="allow", strict=True))
class FormulaDefinition(TypedDict):
    """Describe arithmetic while retaining optional workbook metadata."""

    id: str
    expression: str
    parameters: NotRequired[list[str]]
    dependencies: NotRequired[list[str]]


@with_config(ConfigDict(extra="allow", strict=True))
class OutputDefinition(TypedDict):
    """Describe a direct or calculated output; execution checks required fields."""

    name: str
    calculation_method: str
    source_column: NotRequired[str]
    uses_formula: NotRequired[str]
    parameter_mapping: NotRequired[dict[str, str]]


@with_config(ConfigDict(extra="allow", strict=True))
class FormulaDocument(TypedDict):
    """Retain definitions and output declarations without coercion."""

    formulas: list[FormulaDefinition]
    outputs: list[OutputDefinition]


@with_config(ConfigDict(extra="allow", strict=True))
class ParameterOutput(TypedDict, total=False):
    """Read just the mapping needed by scenario orchestration."""

    parameter_mapping: dict[str, str]


@with_config(ConfigDict(extra="allow", strict=True))
class ParameterDocument(TypedDict, total=False):
    """Allow scenario-only callers without requiring a complete formula engine."""

    outputs: list[ParameterOutput]


@with_config(ConfigDict(extra="allow", strict=True))
class DSAVariation(TypedDict):
    """An arithmetic change to one input, with a finite numeric value."""

    type: Literal["absolute", "percentage"]
    value: int | FiniteFloat


@with_config(ConfigDict(extra="allow", strict=True))
class DSAScenario(TypedDict):
    """A sensitivity configuration in either supported declaration form."""

    name: str
    parameter_to_vary: NotRequired[str]
    parameters_to_vary: NotRequired[list[str]]
    variation: NotRequired[DSAVariation]
    variations: NotRequired[list[DSAVariation]]
    row_filter: NotRequired[dict[str, str | bool | int | FiniteFloat] | None]


FORMULA_ADAPTER = TypeAdapter(FormulaDocument)
PARAMETER_ADAPTER = TypeAdapter(ParameterDocument)
DSA_SCENARIOS_ADAPTER = TypeAdapter(list[DSAScenario])


def parameter_mapping(document: object) -> dict[str, str]:
    """Validate and combine output mappings in their original declaration order."""
    contract = PARAMETER_ADAPTER.validate_python(document)
    result: dict[str, str] = {}
    for output in contract.get("outputs", []):
        result.update(output.get("parameter_mapping", {}))
    return result


def dsa_changes(scenario: DSAScenario) -> list[tuple[str, DSAVariation]]:
    """Pair changes while preserving declaration order and explicit baselines."""
    name = scenario["name"]
    if ("parameter_to_vary" in scenario and "parameters_to_vary" in scenario) or (
        "variation" in scenario and "variations" in scenario
    ):
        message = f"DSA scenario {name!r} declares both singular and plural fields"
        raise ValueError(message)
    parameters = scenario.get(
        "parameters_to_vary",
        [scenario["parameter_to_vary"]] if "parameter_to_vary" in scenario else [],
    )
    variations = scenario.get(
        "variations",
        [scenario["variation"]] if "variation" in scenario else [],
    )
    if len(parameters) != len(variations):
        message = f"Scenario {name!r} needs one variation per parameter"
        raise ValueError(message)
    if len(parameters) != len(set(parameters)):
        message = f"DSA scenario {name!r} repeats a parameter"
        raise ValueError(message)
    return list(zip(parameters, variations, strict=True))


def validate_dsa_scenarios(document: object) -> list[DSAScenario]:
    """Validate the whole scenario list before running any perturbations."""
    scenarios = DSA_SCENARIOS_ADAPTER.validate_python(document, strict=True)
    names: set[str] = set()
    for scenario in scenarios:
        name = scenario["name"]
        if not name.strip():
            message = "DSA scenario name must not be blank"
            raise ValueError(message)
        if name in names:
            message = f"Duplicate DSA scenario name: {name!r}"
            raise ValueError(message)
        names.add(name)
        dsa_changes(scenario)
    return scenarios
