# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Synthetic retrospective release selection and frozen replay examples."""

import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.condition_history import (
    ConditionHistory,
    ReleaseEdition,
    ReleasePin,
    release_sha256,
)
from microcosting_healthworkforce.conditions import (
    ConditionRelease,
    cost_condition_activity,
    cost_condition_snapshot,
)
from microcosting_healthworkforce.conditions_cli import main
from microcosting_healthworkforce.costing import Activity
from tests.checks import assert_that
from tests.test_conditions import condition
from tests.test_roster_costing import release


def editions() -> tuple[ReleaseEdition, ReleaseEdition]:
    """Construct a later-known correction to one historical effective period."""
    old = release()
    new = ConditionRelease.model_validate(
        {
            **old.model_dump(),
            "release_id": "corrected",
            "conditions": (
                condition("salary", "salary", "110000", "AUD/year"),
                old.conditions[1],
            ),
        },
    )
    return (
        ReleaseEdition(release=old, known_from=date(2026, 1, 1)),
        ReleaseEdition(
            release=new,
            known_from=date(2026, 6, 1),
            supersedes=old.release_id,
        ),
    )


def test_retrospective_correction_and_frozen_replay() -> None:
    """Knowledge date and work date select independently; old pins remain stable."""
    history = ConditionHistory(editions=editions())
    original, pin = history.select(date(2026, 3, 1))
    corrected, _ = history.select(date(2026, 7, 1))
    worked = date(2026, 2, 1)
    assert_that(
        cost_condition_snapshot(original, worked, Decimal(1)).total == Decimal(50),
    )
    assert_that(
        cost_condition_snapshot(corrected, worked, Decimal(1)).total == Decimal(55),
    )
    assert_that(history.replay(pin).release_id == original.release_id)
    assert_that(
        cost_condition_snapshot(history.replay(pin), worked, Decimal(1)).total
        == Decimal(50),
    )


def test_replay_rejects_unknown_early_or_changed_release() -> None:
    """A reused identity with changed terms cannot silently alter a prior run."""
    history = ConditionHistory(editions=editions())
    original, pin = history.select(date(2026, 3, 1))
    with pytest.raises(ValueError, match="No release known"):
        history.select(date(2025, 12, 31))
    with pytest.raises(ValueError, match="not known"):
        history.replay(
            ReleasePin(
                release_id="corrected",
                release_sha256=pin.release_sha256,
                knowledge_date=pin.knowledge_date,
            ),
        )
    modified = original.model_copy(
        update={
            "release_id": original.release_id,
            "conditions": editions()[1].release.conditions,
        },
    )
    changed = ConditionHistory(
        editions=(ReleaseEdition(release=modified, known_from=date(2026, 1, 1)),),
    )
    with pytest.raises(ValueError, match="hash mismatch"):
        changed.replay(pin)


def test_history_rejects_ambiguous_or_wrong_scope() -> None:
    """No implicit tie-break, branching or cross-employer release selection."""
    old, new = editions()
    with pytest.raises(ValueError, match="linear"):
        ConditionHistory(
            editions=(old, new.model_copy(update={"known_from": old.known_from})),
        )
    with pytest.raises(ValueError, match="linear"):
        ConditionHistory(editions=(old, new.model_copy(update={"supersedes": "other"})))
    with pytest.raises(ValueError, match="scope"):
        ConditionHistory(
            editions=(
                old,
                new.model_copy(
                    update={
                        "release": new.release.model_copy(update={"employer": "Other"}),
                    },
                ),
            ),
        )


def test_historical_selection_also_applies_to_dynamic_activity() -> None:
    """A pinned version produces reproducible dated activity costs."""
    history = ConditionHistory(editions=editions())
    old, pin = history.select(date(2026, 3, 1))
    later, _ = history.select(date(2026, 7, 1))
    start = datetime(2026, 2, 1, 9, tzinfo=UTC)
    activity = Activity(
        activity_id="a",
        resource_id="worker",
        starts_at=start,
        ends_at=start + timedelta(hours=1),
        resources=Decimal(1),
    )
    assert_that(cost_condition_activity(old, activity, "UTC").total == Decimal(50))
    assert_that(cost_condition_activity(later, activity, "UTC").total == Decimal(55))
    assert_that(
        cost_condition_activity(history.replay(pin), activity, "UTC").total
        == Decimal(50),
    )


def test_publication_metadata_changes_pin_only_when_supplied() -> None:
    """Unknown publication preserves legacy pins and known publication is hashed."""
    original = release()
    legacy_payload = original.model_dump(mode="json")
    for record in legacy_payload["sources"]["records"]:
        record.pop("published_on")
    legacy = ConditionRelease.model_validate_json(json.dumps(legacy_payload))
    assert_that(release_sha256(legacy) == release_sha256(original))
    updated = original.model_dump()
    updated["sources"]["records"][0]["published_on"] = date(2026, 6, 1)
    published = ConditionRelease.model_validate(updated)
    assert_that(release_sha256(published) != release_sha256(original))


@pytest.mark.parametrize(
    ("mode", "payload", "flags"),
    [
        ("--snapshot-receipt", {"as_of": "2026-02-01", "hours": "2"}, ()),
        (
            "--activity-receipt",
            {
                "activity_id": "synthetic",
                "resource_id": "worker",
                "resources": "1",
                "starts_at": "2026-02-01T09:00:00Z",
                "ends_at": "2026-02-01T11:00:00Z",
            },
            ("--timezone", "UTC"),
        ),
    ],
)
def test_cost_cli_selects_correction_and_replays_original(
    tmp_path: Path,
    mode: str,
    payload: dict[str, str],
    flags: tuple[str, ...],
) -> None:
    """Price the same February work with two knowledge dates and a frozen pin."""
    original, correction = editions()
    original_history = ConditionHistory(editions=(original,))
    history = tmp_path / "history.json"
    history.write_text(original_history.model_dump_json(), encoding="utf-8")
    request = tmp_path / "work.json"
    request.write_text(json.dumps(payload), encoding="utf-8")
    args = ["--history", str(history), mode, str(request), *flags]

    first = tmp_path / "first.json"
    assert_that(
        main([*args, "--knowledge-date", "2026-03-01", "--output", str(first)]) == 0,
    )
    previous = json.loads(first.read_bytes())
    assert_that(previous["history_sha256"] == sha256(history.read_bytes()).hexdigest())
    assert_that(previous["schema_version"] == 1)
    pin = tmp_path / "pin.json"
    pin.write_text(json.dumps(previous["release_pin"]), encoding="utf-8")
    assert_that(
        ReleasePin.model_validate_json(pin.read_bytes()).release_id
        == original.release.release_id,
    )
    request_sha256 = sha256(request.read_bytes()).hexdigest()
    assert_that(previous["output"]["request_sha256"] == request_sha256)
    assert_that(previous["output"]["result"]["total"] == "100")

    history.write_text(
        ConditionHistory(editions=(original, correction)).model_dump_json(),
        encoding="utf-8",
    )
    updated = tmp_path / "updated.json"
    assert_that(
        main([*args, "--knowledge-date", "2026-06-01", "--output", str(updated)]) == 0,
    )
    later = json.loads(updated.read_bytes())
    assert_that(later["release_pin"]["release_id"] == correction.release.release_id)
    assert_that(later["output"]["result"]["total"] == "110")

    replay = tmp_path / "replay.json"
    assert_that(main([*args, "--replay-pin", str(pin), "--output", str(replay)]) == 0)
    repeated = json.loads(replay.read_bytes())
    assert_that(repeated["history_sha256"] == sha256(history.read_bytes()).hexdigest())
    assert_that(repeated["history_sha256"] != previous["history_sha256"])
    assert_that(repeated["release_pin"] == previous["release_pin"])
    assert_that(repeated["output"] == previous["output"])


def test_cost_cli_rejects_changed_release_and_misplaced_selectors(
    tmp_path: Path,
) -> None:
    """A changed edition or ambiguous source choice cannot write a result."""
    old, later = editions()
    initial = ConditionHistory(editions=(old,))
    _, frozen = initial.select(date(2026, 3, 1))
    changed = old.release.model_copy(update={"conditions": later.release.conditions})
    history_path = tmp_path / "history.json"
    history_path.write_text(
        ConditionHistory(
            editions=(ReleaseEdition(release=changed, known_from=old.known_from),),
        ).model_dump_json(),
        encoding="utf-8",
    )
    pin_path = tmp_path / "pin.json"
    pin_path.write_text(frozen.model_dump_json(), encoding="utf-8")
    request = tmp_path / "snapshot.json"
    request.write_text('{"as_of":"2026-02-01","hours":"2"}', encoding="utf-8")
    output = tmp_path / "result.json"
    args = ["--snapshot", str(request), "--output", str(output)]
    history = ["--history", str(history_path)]
    with pytest.raises(ValueError, match="Pinned release content hash mismatch"):
        main([*args, *history, "--replay-pin", str(pin_path)])
    with pytest.raises(ValueError, match="No release known"):
        main([*args, *history, "--knowledge-date", "2025-12-31"])
    with pytest.raises(SystemExit):
        main([*args, *history])
    with pytest.raises(SystemExit):
        main(
            [
                *args,
                *history,
                "--knowledge-date",
                "2026-03-01",
                "--workbook-origins",
                "origins.json",
            ],
        )
    with pytest.raises(SystemExit):
        main([*args, "--release", "unused.json", "--knowledge-date", "2026-03-01"])
    assert_that(not output.exists())
