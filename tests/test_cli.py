from __future__ import annotations

import pathlib

import pytest
from typer.testing import CliRunner

from main import app


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def test_list_plugins_prints_discovered(runner: CliRunner, fake_marketplace: pathlib.Path) -> None:
    result = runner.invoke(app, ["list-plugins", "--root", str(fake_marketplace)])
    assert result.exit_code == 0
    lines = result.stdout.strip().splitlines()
    assert lines == ["marimo-plugin", "skills-only-plugin"]


def test_list_plugins_exits_nonzero_when_empty(runner: CliRunner, tmp_path: pathlib.Path) -> None:
    result = runner.invoke(app, ["list-plugins", "--root", str(tmp_path)])
    assert result.exit_code == 1
    assert "no plugin dirs found" in result.stderr


def test_install_rejects_unknown_plugin(runner: CliRunner, fake_marketplace: pathlib.Path) -> None:
    result = runner.invoke(
        app,
        ["install", "ghost", "vercel-labs/agent-skills", "--skill", "x", "--root", str(fake_marketplace)],
    )
    assert result.exit_code == 2
    assert "unknown plugin 'ghost'" in result.stderr


def test_install_rejects_missing_selection(runner: CliRunner, fake_marketplace: pathlib.Path) -> None:
    result = runner.invoke(
        app,
        ["install", "marimo-plugin", "marimo-team/marimo-pair", "--root", str(fake_marketplace)],
    )
    assert result.exit_code == 2
    assert "--skill NAME" in result.stderr
