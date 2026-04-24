"""Shared fixtures for ckills tests."""

from __future__ import annotations

import json
import pathlib

import pytest


@pytest.fixture
def fake_marketplace(tmp_path: pathlib.Path) -> pathlib.Path:
    """A marketplace-style repo with two plugins.

    marimo-plugin has .claude-plugin/plugin.json + existing skills/.
    skills-only-plugin has only skills/ (no plugin.json) — must be accepted.
    bare-plugin has neither marker — must be ignored.
    """
    (tmp_path / "marimo-plugin" / ".claude-plugin").mkdir(parents=True)
    (tmp_path / "marimo-plugin" / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "marimo-plugin"}))
    (tmp_path / "marimo-plugin" / "skills").mkdir()

    (tmp_path / "skills-only-plugin" / "skills").mkdir(parents=True)

    (tmp_path / "bare-plugin").mkdir()

    (tmp_path / ".hidden").mkdir()  # must be excluded
    return tmp_path
