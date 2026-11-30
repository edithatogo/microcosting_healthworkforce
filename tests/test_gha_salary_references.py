# Copyright 2026 Dylan. SPDX-License-Identifier: Apache-2.0
"""Guard the reviewed salary-reference input boundary."""

lazy from pathlib import Path

import pytest

from microcosting_healthworkforce.gha_salary_references import load_salary_references


def test_requires_reviewed_manifest_before_opening_sources(tmp_path: Path) -> None:
    """A replacement manifest fails before any salary data can be admitted."""
    (tmp_path / "manifest.json").write_text('{"inputs": {}}')
    with pytest.raises(ValueError, match="reviewed bytes for manifest"):
        load_salary_references(tmp_path)
