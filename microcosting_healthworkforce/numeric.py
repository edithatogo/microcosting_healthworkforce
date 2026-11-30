# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Validate scalar inputs and round exact quantities."""

from decimal import Decimal
from fractions import Fraction
from math import floor
from typing import Literal, cast

type RoundingTies = Literal["half_up", "half_even"]


def fraction_to_decimal(value: Fraction) -> Decimal:
    """Project an exact fraction once using the active Decimal context."""
    return Decimal(value.numerator) / Decimal(value.denominator)


def nearest_nonnegative_units(value: Fraction, ties: RoundingTies) -> int:
    """Round nonnegative exact units with a previously validated tie rule."""
    if ties == "half_even":
        return round(value)
    return floor(value + Fraction(1, 2))


def numeric(value: object) -> float:
    """Return a numeric summary or reject a nonnumeric scalar."""
    if not isinstance(value, (int, float)):
        message = "Expected a numeric summary from a nonempty numeric column"
        raise TypeError(message)
    return float(value)


def row_filter(value: object) -> dict[str, str | int | float | bool]:
    """Validate equality filters supplied by a scenario JSON record."""
    if value is None:
        return {}
    if not isinstance(value, dict):
        message = "Row filter must be a mapping"
        raise TypeError(message)
    result: dict[str, str | int | float | bool] = {}
    for key, item in cast("dict[object, object]", value).items():
        if not isinstance(key, str) or not isinstance(item, (str, int, float, bool)):
            message = "Row filter keys and values must be scalar"
            raise TypeError(message)
        result[key] = item
    return result
