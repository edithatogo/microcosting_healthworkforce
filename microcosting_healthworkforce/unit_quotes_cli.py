# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Price explicit quantities and reviewed unit-quote selections."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Annotated, Literal, Self
lazy from datetime import date

from pydantic import Field, TypeAdapter, model_validator

from microcosting_healthworkforce.advancement_effective import (
    Eb12ExperienceCase,
    Eb12ExperienceResult,
    Eb12ExperienceRule,
    price_eb12_experience,
)
from microcosting_healthworkforce.health_allowances import (
    HealthActivityRequest,
    HealthActivityResult,
    HealthWeeklyRequest,
    HealthWeeklyResult,
    price_health_activity,
    price_health_weekly,
)
from microcosting_healthworkforce.health_overtime import (
    HealthLeaveRequest,
    HealthLeaveResult,
    HealthOnCallRequest,
    HealthOnCallResult,
    HealthOvertimeRequest,
    HealthOvertimeResult,
    HealthRestRequest,
    HealthRestResult,
    HealthTimeOffRequest,
    HealthTimeOffResult,
    price_health_leave,
    price_health_on_call,
    price_health_overtime,
    price_health_rest,
    price_health_time_off,
)
from microcosting_healthworkforce.highest_quotes import (
    HighestQuoteCase,
    HighestQuoteResult,
    HighestQuoteRule,
    price_highest_quotes,
)
from microcosting_healthworkforce.minimum_engagement import (
    HourlyMinimumRequest,
    price_hourly_minimum,
)
from microcosting_healthworkforce.nsw_nursing_on_call import (
    NswNursingOnCallRequest,
    NswNursingOnCallResult,
    NswNursingRecallRequest,
    NswNursingRecallResult,
    NswNursingRestRequest,
    NswNursingRestResult,
    NswNursingShiftsRequest,
    NswNursingShiftsResult,
    price_nsw_nursing_on_call,
    price_nsw_nursing_recall,
    price_nsw_nursing_rest,
    price_nsw_nursing_shifts,
)
from microcosting_healthworkforce.nt_annual import (
    NTAnnualRequest,
    NTAnnualResult,
    price_nt_annual,
)
from microcosting_healthworkforce.nt_dental import (
    NTDentalRequest,
    NTDentalResult,
    price_nt_dental,
)
from microcosting_healthworkforce.nt_functions import (
    NTFunctionsRequest,
    NTFunctionsResult,
    NTHealthShiftsRequest,
    NTHealthShiftsResult,
    NTRosterRequest,
    NTRosterResult,
    NTSeparateRequest,
    NTSeparateResult,
    price_nt_functions,
    price_nt_health_shifts,
    price_nt_roster,
    price_nt_separate,
)
from microcosting_healthworkforce.nt_health import (
    NTHealthEventsRequest,
    price_nt_health_events,
)
from microcosting_healthworkforce.nt_increments import (
    NTIncrementRequest,
    NTIncrementResult,
    NTShiftSalaryRequest,
    NTShiftSalaryResult,
    price_nt_increments,
    price_nt_shift_salary,
)
from microcosting_healthworkforce.nt_medical_meals import (
    NTMedicalMealRequest,
    price_nt_medical_meals,
)
from microcosting_healthworkforce.nt_rural_retention import (
    NTRuralRetentionRequest,
    NTRuralRetentionResult,
    price_nt_rural_retention,
)
from microcosting_healthworkforce.nt_specialist_callback import (
    NTCallbackRequest,
    NTCallbackResult,
    NTClinicalAdviceRequest,
    NTClinicalAdviceResult,
    NTEmergencyDutyRequest,
    NTEmergencyDutyResult,
    NTExcessTravelCashRequest,
    NTExcessTravelCashResult,
    NTImmediateRosterRequest,
    NTImmediateRosterResult,
    NTMedicalOvertimeRequest,
    NTMedicalOvertimeResult,
    price_nt_clinical_advice,
    price_nt_emergency_duty,
    price_nt_excess_travel_cash,
    price_nt_immediate_roster,
    price_nt_medical_overtime,
    price_nt_specialist_callback,
)
from microcosting_healthworkforce.nt_standby import (
    NTStandbyRequest,
    NTStandbyResult,
    price_nt_standby,
)
from microcosting_healthworkforce.qas_ordinary import (
    QasIncrementRequest,
    QasIncrementResult,
    QasNightRequest,
    QasNightResult,
    QasOrdinaryRequest,
    QasOrdinaryResult,
    price_qas_increment,
    price_qas_night_coverage,
    price_qas_ordinary,
)
from microcosting_healthworkforce.sa_first_aid import (
    SaFirstAidRequest,
    SaFirstAidResult,
    price_sa_first_aid,
)
from microcosting_healthworkforce.sa_medicare_recall import (
    SaMedicareRecallRequest,
    SaMedicareRecallResult,
    price_sa_medicare_recall,
)
from microcosting_healthworkforce.sa_pegged_salary import (
    SaPeggedSalaryRequest,
    SaPeggedSalaryResult,
    price_sa_pegged_salary,
)
from microcosting_healthworkforce.sa_recall_vehicle import (
    SaRecallVehicleRequest,
    SaRecallVehicleResult,
    price_sa_recall_vehicle,
)
from microcosting_healthworkforce.sa_remote_contact import (
    SaRemoteContactRequest,
    SaRemoteContactResult,
    price_sa_remote_contacts,
)
from microcosting_healthworkforce.started_units import (
    MajorPortionResult,
    StartedUnitRule,
    StartedUnitWindow,
    price_major_portion_units,
)
from microcosting_healthworkforce.unit_quotes import (
    QuoteModel,
    QuoteQuantity,
    UnitQuoteRelease,
    UnitQuoteResult,
    price_units,
)


class QuoteSnapshotRequest(QuoteModel):
    """An explicit common valuation date and nonempty unit-matched quantities."""

    mode: Literal["snapshot"]
    as_of: date
    quantities: tuple[QuoteQuantity, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def common_date(self) -> Self:
        """Snapshot quantities must all use the requested valuation date."""
        if any(q.valued_on != self.as_of for q in self.quantities):
            msg = "Every snapshot quantity must use the selected as_of date"
            raise ValueError(msg)
        return self


class QuoteEventsRequest(QuoteModel):
    """Already allocated dated quantities, with no inferred duration or split."""

    mode: Literal["events"]
    quantities: tuple[QuoteQuantity, ...] = Field(min_length=1)


class QuoteHighestRequest(QuoteModel):
    """Reviewed comparable alternatives for one or more explicit windows."""

    mode: Literal["highest"]
    rule: HighestQuoteRule
    cases: tuple[HighestQuoteCase, ...] = Field(min_length=1)


class QuoteEb12ExperienceRequest(QuoteModel):
    """Reviewed dated quantities and service for one EB12 appointment."""

    mode: Literal["eb12_experience"]
    rule: Eb12ExperienceRule
    cases: tuple[Eb12ExperienceCase, ...] = Field(min_length=1)


class QuoteMajorPortionRequest(QuoteModel):
    """Continuous reviewed groups with a checked major local-day selection."""

    mode: Literal["started_major_portion"]
    rule: StartedUnitRule
    windows: tuple[StartedUnitWindow, ...] = Field(min_length=1)


_HealthRequest = (
    HealthOnCallRequest
    | HealthOvertimeRequest
    | HealthRestRequest
    | HealthTimeOffRequest
    | HealthActivityRequest
    | HealthWeeklyRequest
    | HealthLeaveRequest
)


_PH2_REQUEST = (
    NTFunctionsRequest | NTHealthShiftsRequest | NTRosterRequest | NTSeparateRequest
)


type QuoteRequest = Annotated[
    QuoteSnapshotRequest
    | HourlyMinimumRequest
    | QasIncrementRequest
    | QasNightRequest
    | QasOrdinaryRequest
    | QuoteEventsRequest
    | QuoteHighestRequest
    | QuoteEb12ExperienceRequest
    | QuoteMajorPortionRequest
    | _HealthRequest
    | NswNursingOnCallRequest
    | NswNursingRecallRequest
    | NswNursingRestRequest
    | NswNursingShiftsRequest
    | SaFirstAidRequest
    | SaPeggedSalaryRequest
    | SaRemoteContactRequest
    | SaRecallVehicleRequest
    | SaMedicareRecallRequest
    | NTDentalRequest
    | NTIncrementRequest
    | NTShiftSalaryRequest
    | NTAnnualRequest
    | _PH2_REQUEST
    | NTHealthEventsRequest
    | NTRuralRetentionRequest
    | NTCallbackRequest
    | NTClinicalAdviceRequest
    | NTStandbyRequest
    | NTImmediateRosterRequest
    | NTEmergencyDutyRequest
    | NTExcessTravelCashRequest
    | NTMedicalMealRequest
    | NTMedicalOvertimeRequest,
    Field(discriminator="mode"),
]


@dataclass(frozen=True)
class _QuoteRun:
    schema_version: Literal[1]
    mode: str
    as_of: date | None
    request_sha256: str


@dataclass(frozen=True)
class UnitQuoteRun(_QuoteRun):
    """Explicit mode/date and exact request-byte hash beside the shared ledger."""

    mode: Literal["snapshot", "events", "nt_medical_meals", "nt_health_events"]
    result: UnitQuoteResult


@dataclass(frozen=True)
class HourlyMinimumRun(_QuoteRun):
    """Keep the reviewed rule and worked interval with the exact payment ledger."""

    mode: Literal["hourly_minimum"]
    as_of: None
    request: HourlyMinimumRequest
    result: UnitQuoteResult


@dataclass(frozen=True)
class QasIncrementRun(_QuoteRun):
    """One reviewed ACP increment with the complete input digest."""

    mode: Literal["qas_increment"]
    as_of: None
    result: QasIncrementResult


@dataclass(frozen=True)
class QasNightRun(_QuoteRun):
    """Bind the separate night coverage calculation to the input bytes."""

    mode: Literal["qas_night_coverage"]
    as_of: None
    result: QasNightResult


@dataclass(frozen=True)
class QasOrdinaryRun(_QuoteRun):
    """Bind reviewed ordinary hours and the wage ledger to the input bytes."""

    mode: Literal["qas_ordinary"]
    as_of: None
    result: QasOrdinaryResult


@dataclass(frozen=True)
class HighestQuoteRun(_QuoteRun):
    """The input-byte identity and complete highest-comparison result."""

    mode: Literal["highest"]
    as_of: None
    result: HighestQuoteResult


@dataclass(frozen=True)
class HealthLeaveRun(_QuoteRun):
    """Bind the reviewed leave period to the input bytes."""

    mode: Literal["health_leave"]
    as_of: None
    result: HealthLeaveResult


@dataclass(frozen=True)
class HealthActivityRun(_QuoteRun):
    """Bind the signed expense comparison to its input bytes."""

    mode: Literal["health_activity"]
    as_of: None
    result: HealthActivityResult


@dataclass(frozen=True)
class HealthWeeklyRun(_QuoteRun):
    """Bind weekly allowance limits and activity to the input bytes."""

    mode: Literal["health_weekly_allowances"]
    as_of: None
    result: HealthWeeklyResult


@dataclass(frozen=True)
class HealthOnCallRun(_QuoteRun):
    """Bind allowance blocks and separately priced recalls to the input bytes."""

    mode: Literal["health_on_call"]
    as_of: None
    result: HealthOnCallResult


@dataclass(frozen=True)
class HealthOvertimeRun(_QuoteRun):
    """Bind health industry overtime and recall costs to the input bytes."""

    mode: Literal["health_overtime"]
    as_of: None
    result: HealthOvertimeResult


@dataclass(frozen=True)
class HealthRestRun(_QuoteRun):
    """Bind post-overtime rest and roster prices to the input bytes."""

    mode: Literal["health_rest"]
    as_of: None
    result: HealthRestResult


@dataclass(frozen=True)
class HealthTimeOffRun(_QuoteRun):
    """Bind the agreement and allocation to the request bytes."""

    mode: Literal["health_time_off"]
    as_of: None
    result: HealthTimeOffResult


@dataclass(frozen=True)
class NswNursingShiftsRun(_QuoteRun):
    """Bind ordinary shifts and prices to the reviewed input."""

    mode: Literal["nsw_nursing_shifts"]
    as_of: None
    result: NswNursingShiftsResult


@dataclass(frozen=True)
class NswNursingRestRun(_QuoteRun):
    """Bind the reviewed rest window and prices to the original request."""

    mode: Literal["nsw_nursing_rest"]
    as_of: None
    result: NswNursingRestResult


@dataclass(frozen=True)
class NswNursingRecallRun(_QuoteRun):
    """Bind dated cash overtime and return evidence to the request bytes."""

    mode: Literal["nsw_nursing_recall"]
    as_of: None
    result: NswNursingRecallResult


@dataclass(frozen=True)
class NswNursingOnCallRun(_QuoteRun):
    """Bind the complete roster to the exact priced input."""

    mode: Literal["nsw_nursing_on_call"]
    as_of: None
    result: NswNursingOnCallResult


@dataclass(frozen=True)
class SaFirstAidRun(_QuoteRun):
    """Bind the exact input to the selected weekly or hourly allowance."""

    mode: Literal["sa_first_aid"]
    as_of: None
    result: SaFirstAidResult


@dataclass(frozen=True)
class SaPeggedSalaryRun(_QuoteRun):
    """Retain the salary path and each dated quantity adjustment."""

    mode: Literal["sa_pegged_salary"]
    as_of: None
    result: SaPeggedSalaryResult


@dataclass(frozen=True)
class SaRemoteContactRun(_QuoteRun):
    """Keep the exact request-byte identity beside the contact addition ledger."""

    mode: Literal["sa_remote_contact"]
    as_of: None
    result: SaRemoteContactResult


@dataclass(frozen=True)
class SaRecallVehicleRun(_QuoteRun):
    """Keep the request identity and the recall-vehicle distance decisions."""

    mode: Literal["sa_recall_vehicle"]
    as_of: None
    result: SaRecallVehicleResult


@dataclass(frozen=True)
class SaMedicareRecallRun(_QuoteRun):
    """Keep the request identity and exact procedural item terms."""

    mode: Literal["sa_medicare_recall"]
    as_of: None
    result: SaMedicareRecallResult


@dataclass(frozen=True)
class Eb12ExperienceRun(_QuoteRun):
    """Retain the request-byte identity with the complete progression ledger."""

    mode: Literal["eb12_experience"]
    as_of: None
    result: Eb12ExperienceResult


@dataclass(frozen=True)
class MajorPortionRun(_QuoteRun):
    """Retain request identity, local-day evidence and exact started-unit prices."""

    mode: Literal["started_major_portion"]
    as_of: None
    result: MajorPortionResult


@dataclass(frozen=True)
class NTIncrementRun(_QuoteRun):
    """Keep the history and decisions with the salary ledger."""

    mode: Literal["nt_increments"]
    as_of: None
    result: NTIncrementResult


@dataclass(frozen=True)
class NTShiftSalaryRun(_QuoteRun):
    """Retain the fortnight, reviewed ordinary salary and separate allowance."""

    mode: Literal["nt_shift_salary"]
    as_of: None
    result: NTShiftSalaryResult


@dataclass(frozen=True)
class NTDentalRun(_QuoteRun):
    """Keep reviewed dental assessments with the ordinary time ledger."""

    mode: Literal["nt_dental"]
    as_of: None
    result: NTDentalResult


@dataclass(frozen=True)
class NTFunctionsRun(_QuoteRun):
    """Bind the exact input to the PH2 salary comparison."""

    mode: Literal["nt_special_functions"]
    as_of: None
    result: NTFunctionsResult


@dataclass(frozen=True)
class NTHealthShiftsRun(_QuoteRun):
    """Bind the PH2 shift additions to their original roster."""

    mode: Literal["nt_health_shifts"]
    as_of: None
    result: NTHealthShiftsResult


@dataclass(frozen=True)
class NTRosterRun(_QuoteRun):
    """Bind standby and next-roster pay to the same PH2 return series."""

    mode: Literal["nt_health_roster"]
    as_of: None
    result: NTRosterResult


@dataclass(frozen=True)
class NTSeparateRun(_QuoteRun):
    """Bind the exact input to the PH2 attendance comparison."""

    mode: Literal["nt_separate_overtime"]
    as_of: None
    result: NTSeparateResult


@dataclass(frozen=True)
class NTAnnualRun(_QuoteRun):
    """Record the valuation date and annual reference separately from any payment."""

    mode: Literal["nt_annual"]
    as_of: date
    result: NTAnnualResult


@dataclass(frozen=True)
class NTRuralRetentionRun(_QuoteRun):
    """Keep the exact request identity with the assessed retention payments."""

    mode: Literal["nt_rural_retention"]
    as_of: None
    result: NTRuralRetentionResult


@dataclass(frozen=True)
class NTCallbackRun(_QuoteRun):
    """Keep the exact request identity and assessed callback payment."""

    mode: Literal["nt_specialist_callback"]
    as_of: None
    result: NTCallbackResult


@dataclass(frozen=True)
class NTClinicalAdviceRun(_QuoteRun):
    """Retain the input digest, telephone periods and exceptional returns."""

    mode: Literal["nt_clinical_advice"]
    as_of: None
    result: NTClinicalAdviceResult


@dataclass(frozen=True)
class NTMedicalOvertimeRun(_QuoteRun):
    """Keep the exact request identity and assessed salary-based payment."""

    mode: Literal["nt_medical_overtime"]
    as_of: None
    result: NTMedicalOvertimeResult


@dataclass(frozen=True)
class NTStandbyRun(_QuoteRun):
    """Preserve the selected standby authority, hours and price rows."""

    mode: Literal["nt_health_standby"]
    as_of: None
    result: NTStandbyResult


@dataclass(frozen=True)
class NTImmediateRosterRun(_QuoteRun):
    """Keep the input identity and the net standby prices."""

    mode: Literal["nt_immediate_roster"]
    as_of: None
    result: NTImmediateRosterResult


@dataclass(frozen=True)
class NTEmergencyDutyRun(_QuoteRun):
    """Keep the input identity and the clause 52 assessment."""

    mode: Literal["nt_emergency_duty"]
    as_of: None
    result: NTEmergencyDutyResult


@dataclass(frozen=True)
class NTExcessTravelCashRun(_QuoteRun):
    """Keep the complete travel claim and single-time price ledger."""

    mode: Literal["nt_excess_travel_cash"]
    as_of: None
    result: NTExcessTravelCashResult


def _advancement_run(
    release: UnitQuoteRelease,
    request: NTDentalRequest | NTIncrementRequest | QuoteEb12ExperienceRequest,
    request_sha256: str,
) -> _QuoteRun:
    if isinstance(request, NTIncrementRequest):
        return NTIncrementRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_increments(release, request),
        )
    if isinstance(request, NTDentalRequest):
        return NTDentalRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_dental(release, request),
        )
    return Eb12ExperienceRun(
        1,
        request.mode,
        None,
        request_sha256,
        price_eb12_experience(release, request.rule, request.cases),
    )


def _nt_ph2_run(
    release: UnitQuoteRelease,
    request: _PH2_REQUEST,
    request_sha256: str,
) -> _QuoteRun:
    if isinstance(request, NTFunctionsRequest):
        return NTFunctionsRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_functions(release, request),
        )
    if isinstance(request, NTHealthShiftsRequest):
        return NTHealthShiftsRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_health_shifts(release, request),
        )
    if isinstance(request, NTRosterRequest):
        return NTRosterRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_roster(release, request),
        )
    return NTSeparateRun(
        1,
        request.mode,
        None,
        request_sha256,
        price_nt_separate(release, request),
    )


def _nt_allowance_run(
    release: UnitQuoteRelease,
    request: NTAnnualRequest
    | NTClinicalAdviceRequest
    | NTRuralRetentionRequest
    | NTShiftSalaryRequest
    | NTHealthEventsRequest
    | _PH2_REQUEST,
    request_sha256: str,
) -> _QuoteRun:
    if isinstance(request, _PH2_REQUEST):
        return _nt_ph2_run(release, request, request_sha256)
    if isinstance(request, NTClinicalAdviceRequest):
        return NTClinicalAdviceRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_clinical_advice(release, request),
        )
    if isinstance(request, NTHealthEventsRequest):
        return UnitQuoteRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_health_events(release, request),
        )
    if isinstance(request, NTShiftSalaryRequest):
        return NTShiftSalaryRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_shift_salary(release, request),
        )
    if isinstance(request, NTAnnualRequest):
        return NTAnnualRun(
            1,
            request.mode,
            request.as_of,
            request_sha256,
            price_nt_annual(release, request),
        )
    return NTRuralRetentionRun(
        1,
        request.mode,
        None,
        request_sha256,
        price_nt_rural_retention(release, request),
    )


type _NursingOrOnCallRequest = (
    NswNursingOnCallRequest
    | NswNursingRecallRequest
    | NswNursingRestRequest
    | NswNursingShiftsRequest
    | _HealthRequest
    | NTStandbyRequest
)


def _health_run(
    release: UnitQuoteRelease,
    request: _HealthRequest,
    request_sha256: str,
) -> _QuoteRun:
    if isinstance(request, HealthLeaveRequest):
        run = HealthLeaveRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_health_leave(release, request),
        )
    elif isinstance(request, HealthActivityRequest):
        run = HealthActivityRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_health_activity(release, request),
        )
    elif isinstance(request, HealthWeeklyRequest):
        run = HealthWeeklyRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_health_weekly(release, request),
        )
    elif isinstance(request, HealthOnCallRequest):
        run = HealthOnCallRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_health_on_call(release, request),
        )
    elif isinstance(request, HealthTimeOffRequest):
        run = HealthTimeOffRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_health_time_off(release, request),
        )
    elif isinstance(request, HealthRestRequest):
        run = HealthRestRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_health_rest(release, request),
        )
    else:
        run = HealthOvertimeRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_health_overtime(release, request),
        )
    return run


def _nursing_or_on_call_run(
    release: UnitQuoteRelease,
    request: _NursingOrOnCallRequest,
    request_sha256: str,
) -> _QuoteRun:
    if isinstance(request, NswNursingShiftsRequest):
        return NswNursingShiftsRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nsw_nursing_shifts(release, request),
        )
    if isinstance(request, NswNursingRestRequest):
        return NswNursingRestRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nsw_nursing_rest(release, request),
        )
    if isinstance(request, NswNursingRecallRequest):
        return NswNursingRecallRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nsw_nursing_recall(release, request),
        )
    if isinstance(request, NswNursingOnCallRequest):
        return NswNursingOnCallRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nsw_nursing_on_call(release, request),
        )
    if isinstance(request, NTStandbyRequest):
        return NTStandbyRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_standby(release, request),
        )
    return _health_run(release, request, request_sha256)


def _nt_duty_run(
    release: UnitQuoteRelease,
    request: (
        NTCallbackRequest
        | NTImmediateRosterRequest
        | NTEmergencyDutyRequest
        | NTExcessTravelCashRequest
        | NTMedicalMealRequest
        | NTMedicalOvertimeRequest
    ),
    request_sha256: str,
) -> _QuoteRun:
    if isinstance(request, NTCallbackRequest):
        return NTCallbackRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_specialist_callback(release, request),
        )
    if isinstance(request, NTMedicalOvertimeRequest):
        return NTMedicalOvertimeRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_medical_overtime(release, request),
        )
    if isinstance(request, NTMedicalMealRequest):
        return UnitQuoteRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_medical_meals(release, request),
        )
    if isinstance(request, NTImmediateRosterRequest):
        return NTImmediateRosterRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_immediate_roster(release, request),
        )
    if isinstance(request, NTEmergencyDutyRequest):
        return NTEmergencyDutyRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_nt_emergency_duty(release, request),
        )
    return NTExcessTravelCashRun(
        1,
        request.mode,
        None,
        request_sha256,
        price_nt_excess_travel_cash(release, request),
    )


def _qas_run(
    release: UnitQuoteRelease,
    request: QasIncrementRequest | QasNightRequest | QasOrdinaryRequest,
    request_sha256: str,
) -> _QuoteRun:
    if isinstance(request, QasIncrementRequest):
        return QasIncrementRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_qas_increment(release, request),
        )
    if isinstance(request, QasNightRequest):
        return QasNightRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_qas_night_coverage(release, request),
        )
    return QasOrdinaryRun(
        1,
        request.mode,
        None,
        request_sha256,
        price_qas_ordinary(release, request),
    )


def _sa_run(
    release: UnitQuoteRelease,
    request: SaFirstAidRequest
    | SaPeggedSalaryRequest
    | SaRecallVehicleRequest
    | SaMedicareRecallRequest
    | SaRemoteContactRequest,
    request_sha256: str,
) -> _QuoteRun:
    if isinstance(request, SaFirstAidRequest):
        return SaFirstAidRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_sa_first_aid(release, request),
        )
    if isinstance(request, SaPeggedSalaryRequest):
        return SaPeggedSalaryRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_sa_pegged_salary(release, request),
        )
    if isinstance(request, SaRecallVehicleRequest):
        return SaRecallVehicleRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_sa_recall_vehicle(release, request),
        )
    if isinstance(request, SaMedicareRecallRequest):
        return SaMedicareRecallRun(
            1,
            request.mode,
            None,
            request_sha256,
            price_sa_medicare_recall(release, request),
        )
    return SaRemoteContactRun(
        1,
        request.mode,
        None,
        request_sha256,
        price_sa_remote_contacts(release, request),
    )


def _quantity_run(
    release: UnitQuoteRelease,
    request: QuoteSnapshotRequest | QuoteEventsRequest | HourlyMinimumRequest,
    request_sha256: str,
) -> UnitQuoteRun | HourlyMinimumRun:
    """Price supplied quantities or a reviewed hourly engagement."""
    if isinstance(request, HourlyMinimumRequest):
        return HourlyMinimumRun(
            1,
            request.mode,
            None,
            request_sha256,
            request,
            price_hourly_minimum(release, request),
        )
    return UnitQuoteRun(
        1,
        request.mode,
        request.as_of if isinstance(request, QuoteSnapshotRequest) else None,
        request_sha256,
        price_units(release, request.quantities),
    )


def main(argv: list[str] | None = None) -> int:
    """Validate a request, call the selected calculator and create one new output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    release_bytes = args.release.read_bytes()
    request_bytes = args.request.read_bytes()
    try:
        release = UnitQuoteRelease.model_validate_json(release_bytes)
        request = TypeAdapter(QuoteRequest).validate_json(request_bytes)
        request_sha256 = sha256(request_bytes).hexdigest()
        run: _QuoteRun
        if isinstance(
            request,
            QasIncrementRequest | QasNightRequest | QasOrdinaryRequest,
        ):
            run = _qas_run(release, request, request_sha256)
        elif isinstance(request, QuoteHighestRequest):
            run = HighestQuoteRun(
                1,
                request.mode,
                None,
                request_sha256,
                price_highest_quotes(request.rule, release, request.cases),
            )
        elif isinstance(
            request,
            NTDentalRequest | NTIncrementRequest | QuoteEb12ExperienceRequest,
        ):
            run = _advancement_run(release, request, request_sha256)
        elif isinstance(request, QuoteMajorPortionRequest):
            run = MajorPortionRun(
                1,
                request.mode,
                None,
                request_sha256,
                price_major_portion_units(request.rule, release, request.windows),
            )
        elif isinstance(
            request,
            NswNursingOnCallRequest
            | NswNursingRecallRequest
            | NswNursingRestRequest
            | NswNursingShiftsRequest
            | _HealthRequest
            | NTStandbyRequest,
        ):
            run = _nursing_or_on_call_run(release, request, request_sha256)
        elif isinstance(
            request,
            (
                NTCallbackRequest,
                NTMedicalMealRequest,
                NTMedicalOvertimeRequest,
                NTImmediateRosterRequest,
                NTEmergencyDutyRequest,
                NTExcessTravelCashRequest,
            ),
        ):
            run = _nt_duty_run(release, request, request_sha256)
        elif isinstance(
            request,
            NTAnnualRequest
            | NTClinicalAdviceRequest
            | NTRuralRetentionRequest
            | NTShiftSalaryRequest
            | NTHealthEventsRequest
            | _PH2_REQUEST,
        ):
            run = _nt_allowance_run(release, request, request_sha256)
        elif isinstance(
            request,
            (
                SaFirstAidRequest,
                SaPeggedSalaryRequest,
                SaRecallVehicleRequest,
                SaMedicareRecallRequest,
                SaRemoteContactRequest,
            ),
        ):
            run = _sa_run(release, request, request_sha256)
        else:
            run = _quantity_run(release, request, request_sha256)
        output_bytes = TypeAdapter(type(run)).dump_json(run, indent=2)
    except ValueError as error:
        parser.error(str(error))
    output_bytes += b"\n"
    with args.output.open("xb") as output:
        output.write(output_bytes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
