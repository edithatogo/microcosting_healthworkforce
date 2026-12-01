# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Exercise a fictional reviewed minimum and tiered overtime request."""

import json
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from microcosting_healthworkforce.condition_history import release_sha256
from microcosting_healthworkforce.conditions import ConditionRelease
from microcosting_healthworkforce.conditions_cli import (
    TieredMinimumRequest,
    TieredMinimumRun,
    main,
)
from microcosting_healthworkforce.rule_interaction import (
    cost_minimum_with_tiered_overtime,
)
from tests.checks import assert_that

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples/dapane"
_RELEASE = _EXAMPLES / "tiered-roster-synthetic-release.json"
_REQUEST = _EXAMPLES / "minimum-tiered-synthetic-request.json"


def test_cli_preserves_request_and_exact_interaction(tmp_path: Path) -> None:
    """The installed interface retains input identity and the exact 815/4 result."""
    output = tmp_path / "result.json"
    args = [
        "--release",
        str(_RELEASE),
        "--minimum-tiered",
        str(_REQUEST),
        "--output",
        str(output),
    ]
    assert_that(main(args) == 0)
    actual = TypeAdapter(TieredMinimumRun).validate_json(output.read_bytes())
    release = ConditionRelease.model_validate_json(_RELEASE.read_bytes())
    request = TieredMinimumRequest.model_validate_json(_REQUEST.read_bytes())
    assert_that(actual.request == request)
    assert_that(actual.request_sha256 == sha256(_REQUEST.read_bytes()).hexdigest())
    assert_that(actual.release_sha256 == release_sha256(release))
    assert_that(
        actual.result
        == cost_minimum_with_tiered_overtime(
            release,
            request.period,
            request.rules,
            request.activity,
            request.timezone,
        ),
    )
    assert_that(
        Fraction(
            actual.result.exact_total_numerator,
            actual.result.exact_total_denominator,
        )
        == Fraction(815, 4),
    )
    with pytest.raises(FileExistsError):
        main(args)


def test_cli_rejects_unreviewed_interaction_before_output(tmp_path: Path) -> None:
    """An unreviewed interaction is rejected before a result file exists."""
    request = json.loads(_REQUEST.read_bytes())
    request["rules"]["reviewed"] = False
    invalid = tmp_path / "invalid.json"
    invalid.write_text(json.dumps(request))
    output = tmp_path / "result.json"
    with pytest.raises(ValueError, match="review"):
        main(
            [
                "--release",
                str(_RELEASE),
                "--minimum-tiered",
                str(invalid),
                "--output",
                str(output),
            ],
        )
    assert_that(not output.exists())
