from __future__ import annotations

import pathlib
import subprocess
from typing import Any

import pytest

from ckills.install import (
    InstallError,
    build_npx_command,
    install_skills,
    move_staged,
)


def test_build_npx_command_with_specific_skills() -> None:
    cmd = build_npx_command("vercel-labs/agent-skills", skills=["a", "b"], all_skills=False)
    assert cmd == [
        "npx",
        "skills",
        "add",
        "vercel-labs/agent-skills",
        "--agent",
        "claude-code",
        "--copy",
        "-y",
        "--skill",
        "a",
        "--skill",
        "b",
    ]


def test_build_npx_command_with_all() -> None:
    cmd = build_npx_command("src", skills=None, all_skills=True)
    assert cmd[-1] == "--all"


def test_build_npx_command_without_selection_raises() -> None:
    with pytest.raises(InstallError, match="must pass skills=.* or all_skills=True"):
        build_npx_command("src", skills=None, all_skills=False)


def test_move_staged_moves_new_skill(tmp_path: pathlib.Path) -> None:
    staged = tmp_path / "staged"
    dest = tmp_path / "dest"
    (staged / "deploy-to-vercel").mkdir(parents=True)
    (staged / "deploy-to-vercel" / "SKILL.md").write_text("# deploy")
    dest.mkdir()

    result = move_staged(staged, dest, force=False)

    assert result.moved == ["deploy-to-vercel"]
    assert result.skipped == []
    assert (dest / "deploy-to-vercel" / "SKILL.md").read_text() == "# deploy"
    assert not (staged / "deploy-to-vercel").exists()


def test_move_staged_skips_existing_without_force(tmp_path: pathlib.Path) -> None:
    staged = tmp_path / "staged"
    dest = tmp_path / "dest"
    (staged / "dup").mkdir(parents=True)
    (staged / "dup" / "SKILL.md").write_text("new")
    (dest / "dup").mkdir(parents=True)
    (dest / "dup" / "SKILL.md").write_text("old")

    result = move_staged(staged, dest, force=False)

    assert result.moved == []
    assert result.skipped == ["dup"]
    # Existing content is preserved.
    assert (dest / "dup" / "SKILL.md").read_text() == "old"


def test_move_staged_overwrites_with_force(tmp_path: pathlib.Path) -> None:
    staged = tmp_path / "staged"
    dest = tmp_path / "dest"
    (staged / "dup").mkdir(parents=True)
    (staged / "dup" / "SKILL.md").write_text("new")
    (dest / "dup").mkdir(parents=True)
    (dest / "dup" / "SKILL.md").write_text("old")

    result = move_staged(staged, dest, force=True)

    assert result.moved == ["dup"]
    assert (dest / "dup" / "SKILL.md").read_text() == "new"


def test_install_skills_uses_injected_runner(tmp_path: pathlib.Path) -> None:
    """Wire up a fake runner that simulates npx writing to .claude/skills/."""
    plugin_skills = tmp_path / "plugin" / "skills"

    def fake_runner(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        cwd = pathlib.Path(kwargs["cwd"])
        skill_dir = cwd / ".claude" / "skills" / "my-skill"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text("# my-skill")
        return subprocess.CompletedProcess(cmd, 0)

    result = install_skills(
        source="src",
        plugin_skills_dir=plugin_skills,
        skills=["my-skill"],
        runner=fake_runner,
    )

    assert result.moved == ["my-skill"]
    assert (plugin_skills / "my-skill" / "SKILL.md").read_text() == "# my-skill"


def test_install_skills_raises_when_runner_fails(tmp_path: pathlib.Path) -> None:
    def failing_runner(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(cmd, 7)

    with pytest.raises(InstallError, match="exited with code 7"):
        install_skills(
            source="src",
            plugin_skills_dir=tmp_path / "plugin" / "skills",
            skills=["x"],
            runner=failing_runner,
        )


def test_install_skills_raises_when_no_staging_dir(tmp_path: pathlib.Path) -> None:
    """If npx succeeds but produces nothing, surface the failure."""

    def empty_runner(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(cmd, 0)

    with pytest.raises(InstallError, match="did not produce .claude/skills/"):
        install_skills(
            source="src",
            plugin_skills_dir=tmp_path / "plugin" / "skills",
            skills=["x"],
            runner=empty_runner,
        )
