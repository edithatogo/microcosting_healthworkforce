# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price reviewed meal occasions under AE534347 and reissued Determination 1/2026."""

from datetime import date, datetime, time, timedelta
from fractions import Fraction
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import (
    AwareDatetime,
    BeforeValidator,
    Field,
    StrictBool,
    TypeAdapter,
    model_validator,
)

from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)
lazy from microcosting_healthworkforce.started_units import TimedExposure

_DARWIN = ZoneInfo("Australia/Darwin")
_AGREEMENT = "nt-medical-2026-schedule-1-2"
_AGREEMENT_SHA = "2e7a4f330c6debc74fbfa9468f61cc7abf4222a34ab1cf3832c19e4d8397c9b3"
_DETERMINATION = "nt-allowances-determination-reissued-held"
_DETERMINATION_SHA = "7a57e3845c210e1977c2c4d3b25c6f2504d1206569bff4eb0ccc2b701d9ced08"
_MEAL_AUD = 27
_WEEKEND = 5
type MealPeriod = Literal["midnight", "morning", "midday", "evening"]
_WINDOWS: dict[MealPeriod, tuple[int, int]] = {
    "midnight": (0, 1),
    "morning": (7, 9),
    "midday": (12, 14),
    "evening": (18, 19),
}


# Literal alone also accepts 1 and 0. Require actual review decisions.
_decision = BeforeValidator(TypeAdapter(StrictBool).validate_python)
type _Required = Annotated[Literal[True], _decision]
type _Excluded = Annotated[Literal[False], _decision]


class _Occasion(QuoteModel):
    day: date = Field(ge=date(2026, 10, 20), lt=date(2027, 1, 1))
    period: MealPeriod
    attendance: TimedExposure
    basis: str

    @property
    def window(self) -> tuple[datetime, datetime]:
        start, end = _WINDOWS[self.period]
        return (
            datetime.combine(self.day, time(start), _DARWIN),
            datetime.combine(self.day, time(end), _DARWIN),
        )


class _Continuous(_Occasion):
    """Extra duty starts at ordinary finish and spans the next meal period."""

    clause: Literal["38.1a"]
    ceo_no_return_home: _Required
    continuous_without_meal: _Required

    @model_validator(mode="after")
    def through_next_period(self) -> Self:
        """Do not skip an intervening period or count a partial one."""
        start, end = self.window
        previous = max(
            datetime.combine(
                self.day if hour < start.hour else self.day - timedelta(days=1),
                time(hour),
                _DARWIN,
            )
            for hour, _ in _WINDOWS.values()
        )
        if (
            not previous < self.attendance.starts_at <= start
            or self.attendance.ends_at < end
        ):
            msg = "Continuous duty must cover the next meal period"
            raise ValueError(msg)
        return self


class _UnpaidBreak(_Occasion):
    ceo_no_return_home: _Required
    break_payable: _Excluded
    meal_break: TimedExposure

    @model_validator(mode="after")
    def within_window(self) -> Self:
        """Limit the method to breaks wholly inside a recognised period."""
        start, end = self.window
        if self.meal_break.starts_at < start or self.meal_break.ends_at > end:
            msg = "Unpaid meal break falls outside the selected period"
            raise ValueError(msg)
        return self


class _OrdinaryBoundary(_UnpaidBreak):
    """A break between required extra duty and the relevant ordinary boundary."""

    clause: Literal["38.1b", "38.1d"]
    ordinary_boundary: AwareDatetime

    @model_validator(mode="after")
    def ordered(self) -> Self:
        """Check the direction of the break relative to ordinary duty."""
        before, after = (
            (self.ordinary_boundary, self.attendance.starts_at)
            if self.clause == "38.1b"
            else (self.attendance.ends_at, self.ordinary_boundary)
        )
        if before > self.meal_break.starts_at or self.meal_break.ends_at > after:
            msg = "Unpaid break must separate extra duty and ordinary duty"
            raise ValueError(msg)
        return self


class _AdditionalDay(_UnpaidBreak):
    """An additional attendance including a break and work beyond it."""

    clause: Literal["38.1c"]
    additional_to_weekly_hours: _Required
    rostered_day_off: bool

    @model_validator(mode="after")
    def extends_beyond(self) -> Self:
        """Check that duty extends beyond the unpaid break."""
        if (
            self.attendance.starts_at >= self.meal_break.starts_at
            or self.attendance.ends_at <= self.meal_break.ends_at
        ):
            msg = "Additional duty must extend beyond the meal break"
            raise ValueError(msg)
        return self


class _Overtime(_Occasion):
    """Reviewed weekend or holiday overtime with an explicit meal disposition."""

    clause: Literal["48.13"]
    unpaid_break_impracticable: _Required
    outcome: Literal["meal_provided", "meal_unavailable_cash_approved"]

    @model_validator(mode="after")
    def through_period(self) -> Self:
        """Use actual authorised overtime, excluding any minimum payment tail."""
        start, end = self.window
        if self.attendance.starts_at > start or self.attendance.ends_at < end:
            msg = "Overtime must cover the recognised period"
            raise ValueError(msg)
        return self


type _Meal = Annotated[
    _Continuous | _OrdinaryBoundary | _AdditionalDay | _Overtime,
    Field(discriminator="clause"),
]


class NTMedicalMealRequest(QuoteModel):
    """Reviewed additional duties for one appointment with no agency override."""

    mode: Literal["nt_medical_meals"]
    quote_id: str
    agency_override: _Excluded
    quantity_kind: Literal["observed_use", "analyst_assumption"]
    public_holidays: tuple[date, ...]
    occasions: tuple[_Meal, ...] = Field(min_length=1)


def _check_occasion(
    release: UnitQuoteRelease,
    meal: _Meal,
    holidays: tuple[date, ...],
) -> None:
    if isinstance(meal, (_AdditionalDay, _Overtime)) and not (
        meal.day.weekday() >= _WEEKEND
        or meal.day in holidays
        or (isinstance(meal, _AdditionalDay) and meal.rostered_day_off)
    ):
        msg = "Meal requires a weekend, declared holiday or eligible rostered day off"
        raise ValueError(msg)
    # An overnight shift may cross the agreement's commencement. Review
    # both endpoints and any ordinary-duty boundary as well as the meal.
    days = {
        meal.day,
        meal.attendance.starts_at.astimezone(_DARWIN).date(),
        (
            meal.attendance.ends_at.astimezone(_DARWIN) - timedelta(microseconds=1)
        ).date(),
    }
    if isinstance(meal, _OrdinaryBoundary):
        days.add(meal.ordinary_boundary.astimezone(_DARWIN).date())
    for day in days:
        agreement = (
            release.sources.require_applicable(
                _AGREEMENT,
                day,
                release.jurisdiction,
                release.employer,
                release.classification,
            )
            .require_published_by(release.as_known_on)
            .require_retrieved_by(release.as_known_on)
        )
        if agreement.sha256 != _AGREEMENT_SHA:
            msg = "Meal requires the reviewed medical agreement edition"
            raise ValueError(msg)


def price_nt_medical_meals(
    release: UnitQuoteRelease,
    request: NTMedicalMealRequest,
) -> UnitQuoteResult:
    """Price one cash break or record a supplied meal at zero cash per occasion."""
    release = UnitQuoteRelease.model_validate(release.model_dump())
    request = NTMedicalMealRequest.model_validate(request.model_dump())
    quote = next((q for q in release.quotes if q.quote_id == request.quote_id), None)
    if (
        release.jurisdiction != "NT"
        or release.currency != "AUD"
        or quote is None
        or quote.component != "overtime-meal"
        or quote.unit != "break"
        or quote.source_id != _DETERMINATION
        or quote.source_sha256 != _DETERMINATION_SHA
        or quote.amount != _MEAL_AUD
    ):
        msg = "Use the reviewed NT 2026 determination meal quote in AUD per break"
        raise ValueError(msg)
    quantities: list[QuoteQuantity] = []
    for meal in request.occasions:
        _check_occasion(release, meal, request.public_holidays)
        provided = isinstance(meal, _Overtime) and meal.outcome == "meal_provided"
        outcome = "provided" if provided else "cash"
        quantities.append(
            QuoteQuantity(
                quantity_id=f"{meal.day}:{meal.period}",
                quote_id=quote.quote_id,
                unit=quote.unit,
                quantity=Fraction(0 if provided else 1),
                valued_on=meal.day,
                quantity_kind=request.quantity_kind,
                basis=f"AE534347 cl {meal.clause} ({outcome}) — {meal.basis}",
            ),
        )
    return price_units(release, tuple(quantities))
