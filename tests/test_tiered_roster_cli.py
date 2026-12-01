# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Expose a reviewed tiered roster through the existing v2 CLI."""

import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.conditions_cli import (
    RosterRequest,
    TieredRosterRun,
    main,
)
from microcosting_healthworkforce.tiered_overtime import (
    TieredOvertimeRule,
    cost_tiered_overtime,
)
from tests.checks import assert_that

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples/dapane"
_RELEASE = _EXAMPLES / "tiered-roster-synthetic-release.json"
_REQUEST = _EXAMPLES / "tiered-roster-synthetic-request.json"


def test_tiered_roster_cli_retains_request_and_matches_library(tmp_path: Path) -> None:
    """Two cumulative tiers cost 615/4 with one base and explicit lineage."""
    release = ConditionRelease.model_validate_json(_RELEASE.read_bytes())
    request = RosterRequest.model_validate_json(_REQUEST.read_bytes())
    assert_that(isinstance(request.rule, TieredOvertimeRule))
    if not isinstance(request.rule, TieredOvertimeRule):
        msg = "Expected tiered rule"
        raise TypeError(msg)
    output = tmp_path / "result.json"
    args = [
        "--release",
        str(_RELEASE),
        "--roster",
        str(_REQUEST),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    actual = TypeAdapter(TieredRosterRun).validate_json(output.read_bytes())
    expected = cost_tiered_overtime(
        release,
        request.period,
        request.rule,
        request.activities,
        request.timezone,
    )
    assert_that(actual.result == expected and actual.request == request)
    assert_that(actual.release_sha256 == release_sha256(release))
    assert_that(actual.request_sha256 == sha256(_REQUEST.read_bytes()).hexdigest())
    assert_that(
        Fraction(
            actual.result.exact_total_numerator,
            actual.result.exact_total_denominator,
        )
        == Fraction(615, 4),
    )
    assert_that(
        [tier.premium for tier in actual.result.tiers]
        == [Fraction(165, 4), Fraction(25, 2)],
    )
    with pytest.raises(FileExistsError):
        main(args)


def test_tiered_roster_rejects_unqualified_source_before_output(tmp_path: Path) -> None:
    """The CLI cannot promote a mismatched source or silently fall back to one tier."""
    request = json.loads(_REQUEST.read_bytes())
    request["rule"]["source_sha256"] = "c" * 64
    invalid = tmp_path / "invalid.json"
    invalid.write_text(json.dumps(request))
    output = tmp_path / "result.json"
    with pytest.raises(ValueError, match="hash"):
        main(
            [
                "--release",
                str(_RELEASE),
                "--roster",
                str(invalid),
                "--output",
                str(output),
            ],
        )
    assert_that(not output.exists())
