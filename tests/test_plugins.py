from __future__ import annotations

import pathlib

import pytest

from ckills.plugins import PluginError, discover_plugins, resolve_plugin


def test_discover_plugins_finds_plugin_json_and_skills_dirs(fake_marketplace: pathlib.Path) -> None:
    assert discover_plugins(fake_marketplace) == ["marimo-plugin", "skills-only-plugin"]


def test_discover_plugins_excludes_hidden_and_bare(fake_marketplace: pathlib.Path) -> None:
    found = discover_plugins(fake_marketplace)
    assert ".hidden" not in found
    assert "bare-plugin" not in found


def test_resolve_plugin_creates_skills_dir_when_absent(fake_marketplace: pathlib.Path) -> None:
    # Both existing fixture plugins already have skills/ — make a fresh one
    # that only has plugin.json, then resolve should mkdir skills/.
    new = fake_marketplace / "new-plugin"
    (new / ".claude-plugin").mkdir(parents=True)
    (new / ".claude-plugin" / "plugin.json").write_text("{}")

    resolved = resolve_plugin(fake_marketplace, "new-plugin")
    assert resolved == new
    assert (new / "skills").is_dir()


def test_resolve_plugin_rejects_unknown(fake_marketplace: pathlib.Path) -> None:
    with pytest.raises(PluginError, match="unknown plugin 'nope'"):
        resolve_plugin(fake_marketplace, "nope")
