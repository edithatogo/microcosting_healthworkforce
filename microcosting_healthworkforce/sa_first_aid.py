# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""SA public sector medical scientists, clause 5.3.2.4, one reviewed week."""

from dataclasses import dataclass
from datetime import time, timedelta
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo
lazy from datetime import date

from microcosting_healthworkforce.started_units import (
    LocalDayPortion,
    StartedUnitWindow,
    local_day_portions,
    started_unit_count,
)
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)

_ADELAIDE = ZoneInfo("Australia/Adelaide")
_WEEKLY_DAYS = 3
_HOUR_US = 3_600_000_000
# Held editions with the same threshold. Prices stay in the selected release.
_EDITIONS = {
    "sa-medical-scientists-june-2020": (
        "489b138adbec353b062b3131aa513aee6b2ceaf60b88380f3d9d75ff92dc07d6"
    ),
    "sa-medical-scientists-may-2021": (
        "27762982d716e81e3cff3b244938e758bf0d6865648a905febd8174eb03acdc0"
    ),
    "sa-medical-scientists-swc-2021": (
        "432c5515ee8d3c3d3141d70b022e19fe412ca5380854f4b8bcf97cc87e8b7e5b"
    ),
    "sa-medical-scientists-swc-2022": (
        "5707e28c1bd8d851fd98d6e40f86dd58c69bc52894a8d684a6fb48cd3ef1d7c5"
    ),
    "sa-medical-scientists-swc-2023": (
        "4b805454a012d51394cebc306c46a236687d8ff2c8b6ae672ae5c354aa50dfb0"
    ),
    "sa-medical-scientists-swc-2024": (
        "5ee7c33db7a5c1f2441093c14bcec6180127c9747340f8d444f62bae35d84790"
    ),
    "sa-medical-scientists-july-2025": (
        "78ddb3cc01f106a3abd78936d81ee0d4452f523afb5e1245017ea9a547c104da"
    ),
    "sa-medical-scientists-nov-2025": (
        "faa30cedf6dd3f95dee4ae2dba54b02c51c7aa88d47242a44448f163b32c7624"
    ),
}


class SaFirstAidRequest(QuoteModel):
    """One complete week of required availability and explicit hourly grouping."""

    mode: Literal["sa_first_aid"] = "sa_first_aid"
    week: StartedUnitWindow
    hour_grouping: Literal["week", "local_day"] | None


@dataclass(frozen=True)
class SaFirstAidResult:
    """Retain the local dates, exact durations and one mutually exclusive charge."""

    request: SaFirstAidRequest
    required_days: tuple[LocalDayPortion, ...]
    prices: UnitQuoteResult


def _required_days(
    week: StartedUnitWindow,
    known: date,
) -> tuple[LocalDayPortion, ...]:
    start = week.starts_at.astimezone(_ADELAIDE)
    end = week.ends_at.astimezone(_ADELAIDE)
    if (
        start.time() != time.min
        or end.time() != time.min
        or end.date() - start.date() != timedelta(days=7)
        or week.valued_on != start.date()
    ):
        msg = "Supply a complete Adelaide week valued at its first local date"
        raise ValueError(msg)
    if week.known_on > known or (
        week.input_kind == "observed_case_evidence"
        and week.known_on < end.date() - timedelta(days=1)
    ):
        msg = "Week evidence is outside the knowledge window"
        raise ValueError(msg)
    days: dict[date, int] = {}
    for interval in week.checked_intervals():
        for part in local_day_portions(interval, _ADELAIDE):
            days[part.day] = days.get(part.day, 0) + part.microseconds
    return tuple(LocalDayPortion(day, us) for day, us in days.items())


def price_sa_first_aid(
    release: UnitQuoteRelease,
    request: SaFirstAidRequest,
) -> SaFirstAidResult:
    """Check the selected first aid quote and price one week or started hours."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = SaFirstAidRequest.model_validate(request.model_dump())
    week = request.week
    days = _required_days(week, release.as_known_on)
    weekly = len(days) >= _WEEKLY_DAYS
    unit, suffix = ("week", "weekly") if weekly else ("hour", "hourly")
    quote = next((q for q in release.quotes if q.quote_id == week.quote_id), None)
    if (
        release.jurisdiction != "SA"
        or release.currency != "AUD"
        or quote is None
        or _EDITIONS.get(quote.source_id) != quote.source_sha256
        or quote.component != f"{quote.source_id}-first-aid-{suffix}"
        or quote.unit != unit
        or quote.starts_on > week.valued_on
        or quote.ends_on < week.ends_at.astimezone(_ADELAIDE).date()
    ):
        msg = f"Require the SA {suffix} first aid quote for one edition and whole week"
        raise ValueError(msg)
    if weekly != (request.hour_grouping is None):
        msg = "Specify a grouping only for hourly payment"
        raise ValueError(msg)
    units = 1
    if not weekly:
        durations = tuple(day.microseconds for day in days)
        if request.hour_grouping == "week":
            durations = (sum(durations),)
        units = sum(started_unit_count(us, _HOUR_US) for us in durations)
    quantity = QuoteQuantity(
        quantity_id=week.window_id,
        quote_id=week.quote_id,
        unit=unit,
        quantity=Decimal(units),
        valued_on=week.valued_on,
        quantity_kind=(
            "observed_use"
            if weekly and week.input_kind == "observed_case_evidence"
            else "analyst_assumption"
        ),
        basis=week.basis,
    )
    return SaFirstAidResult(request, days, price_units(release, (quantity,)))
