# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Check observed annual hours separately from entitlements and assumptions."""

import json
from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
lazy from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from microcosting_healthworkforce.capacity_costing import (
    CapacityLoss,
    CapacityScenarioInputs,
    capacity_scenario,
)
from microcosting_healthworkforce.conditions_cli import CapacityReceipt, main
from microcosting_healthworkforce.psa_analysis import StatisticalWeight
from microcosting_healthworkforce.psa_simulation import PSAScenario
from microcosting_healthworkforce.workbook_assumption_lineage import (
    link_capacity_loss_origins,
)
from tests.checks import assert_that
from tests.test_paid_leave import policy
from tests.test_roster_costing import release
from tests.test_workbook_assumption_lineage import origin, scenario_lineage

_WHEN = date(2026, 6, 1)
_OBSERVED = {
    "loss_id": "leave",
    "hours": "40/3",
    "quantity_kind": "observed_use",
    "period_start": "2025-01-01",
    "period_end": "2026-01-01",
    "paid_hours": "2000",
    "recorded_on": "2026-01-10",
    "release_id": "synthetic",
    "source_sha256": "a" * 64,
    "record_id": "annual-total-1",
    "basis": "Synthetic annual absence register for this grade",
}
_ASSUMED = {"loss_id": "training", "hours": "20/3"}


def _request(*losses: dict[str, str]) -> bytes:
    return json.dumps(
        {
            "losses": losses,
            "cover_hours": "10",
            "cover_hourly_cost": "60",
            "losses_disjoint": True,
        },
    ).encode()


def test_mixed_hours_keep_exact_costs_and_separate_origins(tmp_path: Path) -> None:
    """Re-read both kinds of loss through the release-bound CLI receipt."""
    source = tmp_path / "release.json"
    source.write_text(release().model_dump_json())
    request = tmp_path / "request.json"
    request.write_text(
        json.dumps(
            {"as_of": _WHEN.isoformat(), **json.loads(_request(_OBSERVED, _ASSUMED))},
        ),
    )
    output = tmp_path / "receipt.json"
    args = [
        "--release",
        str(source),
        "--capacity-receipt",
        str(request),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    receipt = TypeAdapter(CapacityReceipt).validate_json(output.read_bytes())
    assert_that(receipt.request_sha256 == sha256(request.read_bytes()).hexdigest())
    result = receipt.result
    assert_that(result.productive_hours == Decimal(1980))
    assert_that(result.paid_cost == Decimal(100000))
    assert_that(result.incremental_cover_cost == Decimal(600))
    assert_that(
        Fraction(
            result.exact_productive_rate_numerator,
            result.exact_productive_rate_denominator,
        )
        == Fraction(100600, 1980),
    )
    observed, assumed = result.assumptions.losses
    assert_that(observed.model_dump(mode="json") == _OBSERVED)
    assert_that(isinstance(assumed, CapacityLoss))
    lineage = scenario_lineage()
    assert_that(
        link_capacity_loss_origins(lineage, result.assumptions, ()).unlinked_loss_ids
        == ("training",),
    )
    with pytest.raises(ValueError, match="Observed"):
        link_capacity_loss_origins(lineage, result.assumptions, (origin(),))


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("source_sha256", "no digest"),
        ("record_id", " "),
        ("record_id", "annual-total-1 "),
        ("basis", ""),
        ("quantity_kind", "entitlement"),
        ("quantity_kind", "statistical_weight"),
        ("period_end", "2025-07-01"),
        ("period_start", "2026-01-01"),
        ("recorded_on", "2025-12-30"),
        ("hours", "2001"),
        ("hours", "NaN"),
        ("paid_hours", "0"),
        ("weight", "2"),
        ("distribution", "gamma"),
    ],
)
def test_reject_invalid_observation(key: str, value: str) -> None:
    """Partial windows and other kinds of record cannot stand in for use."""
    with pytest.raises(ValidationError):
        CapacityScenarioInputs.model_validate_json(_request({**_OBSERVED, key: value}))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"release_id": "other"}, "release"),
        ({"paid_hours": "1976"}, "paid hours"),
        ({"recorded_on": "2026-02-01"}, "knowledge"),
    ],
)
def test_observation_must_match_release(change: dict[str, str], message: str) -> None:
    """Even a plausible total must fit the dated evidence and exposure."""
    conditions = release().model_copy(update={"as_known_at": date(2026, 1, 31)})
    inputs = CapacityScenarioInputs.model_validate_json(
        _request({**_OBSERVED, **change}),
    )
    with pytest.raises(ValueError, match=message):
        capacity_scenario(conditions, _WHEN, inputs)


def test_multiple_records_require_distinct_evidence_in_one_window() -> None:
    """A renamed record cannot be counted twice or silently pooled across years."""
    second = {**_OBSERVED, "loss_id": "other", "hours": "0"}
    with pytest.raises(ValueError, match="Duplicate observation"):
        CapacityScenarioInputs.model_validate_json(_request(_OBSERVED, second))
    second["record_id"] = "annual-total-2"
    inputs = CapacityScenarioInputs.model_validate_json(_request(_OBSERVED, second))
    assert_that(capacity_scenario(release(), _WHEN, inputs).assumptions == inputs)
    second.update(period_start="2024-01-01", period_end="2025-01-01")
    with pytest.raises(ValueError, match="same annual"):
        CapacityScenarioInputs.model_validate_json(_request(_OBSERVED, second))


@pytest.mark.parametrize("start", ["2025-01-02", "2024-12-26"])
def test_annual_payroll_periods_and_observation_cutoff(start: str) -> None:
    """Allow complete 52 and 53 week years and date evidence on the final day."""
    record = {**_OBSERVED, "period_start": start, "recorded_on": "2025-12-31"}
    inputs = CapacityScenarioInputs.model_validate_json(_request(record))
    assert_that(capacity_scenario(release(), _WHEN, inputs).assumptions == inputs)
    record["recorded_on"] = "2026-06-02"
    future = CapacityScenarioInputs.model_validate_json(_request(record))
    with pytest.raises(ValueError, match="knowledge"):
        capacity_scenario(release(), _WHEN, future)


def test_other_record_types_cannot_supply_capacity_hours() -> None:
    """Do not interpret a leave right, a row weight or a distribution as hours."""
    weight = StatisticalWeight(jurisdiction="A", personnel_type="one", share=1.0)
    scenario = PSAScenario.model_validate(
        {
            "parameter_to_vary": "rate",
            "distribution": {"type": "normal", "mean": 1.0, "std_dev": 0.1},
        },
    )
    for record in (policy(), weight, scenario.distribution):
        with pytest.raises(ValidationError):
            CapacityScenarioInputs.model_validate_json(
                _request(record.model_dump(mode="json")),
            )
