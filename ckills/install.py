"""Install skills from a source repo into a plugin's `skills/` directory.

`npx skills add` hardcodes its install target to `./.claude/skills/<name>/`.
We run it in a temp dir, then move each produced skill into the plugin's
`skills/` directory. The skills-lock.json npx emits is discarded — plugin
dirs don't need it.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

Runner = Callable[..., subprocess.CompletedProcess]


class InstallError(Exception):
    pass


@dataclass(frozen=True)
class InstallResult:
    moved: list[str]
    skipped: list[str]


def build_npx_command(source: str, skills: list[str] | None, all_skills: bool) -> list[str]:
    """Compose the `npx skills add` invocation.

    --agent claude-code pins the routing to Claude Code's layout.
    --copy disables the default symlink behavior; we want real files
    because the temp dir gets deleted.
    """
    cmd = ["npx", "skills", "add", source, "--agent", "claude-code", "--copy", "-y"]
    if all_skills:
        cmd.append("--all")
    elif skills:
        for name in skills:
            cmd.extend(["--skill", name])
    else:
        raise InstallError("must pass skills=[...] or all_skills=True")
    return cmd


def move_staged(staged_dir: Path, plugin_skills_dir: Path, *, force: bool) -> InstallResult:
    """Move each skill dir out of `staged_dir` into `plugin_skills_dir`.

    `staged_dir` is the `<tmp>/.claude/skills/` that `npx skills` produced.
    Returns what moved and what was skipped because of an existing target
    (when `force=False`).
    """
    moved: list[str] = []
    skipped: list[str] = []
    for entry in sorted(staged_dir.iterdir()):
        if not entry.is_dir():
            continue
        dest = plugin_skills_dir / entry.name
        if dest.exists():
            if not force:
                skipped.append(entry.name)
                continue
            shutil.rmtree(dest)
        shutil.move(str(entry), str(dest))
        moved.append(entry.name)
    return InstallResult(moved=moved, skipped=skipped)


def install_skills(
    *,
    source: str,
    plugin_skills_dir: Path,
    skills: list[str] | None = None,
    all_skills: bool = False,
    force: bool = False,
    runner: Runner = subprocess.run,
) -> InstallResult:
    """Run `npx skills add` in a temp dir, then move results into the plugin.

    `runner` is injected so tests can skip the real npx call.
    """
    plugin_skills_dir.mkdir(parents=True, exist_ok=True)
    cmd = build_npx_command(source, skills=skills, all_skills=all_skills)
    with tempfile.TemporaryDirectory(prefix="ckills-install-") as tmp:
        tmp_path = Path(tmp)
        proc = runner(cmd, cwd=tmp_path)
        if proc.returncode != 0:
            raise InstallError(f"`npx skills` exited with code {proc.returncode}")
        staged = tmp_path / ".claude" / "skills"
        if not staged.is_dir():
            raise InstallError(f"`npx skills` did not produce .claude/skills/ (expected at {staged})")
        return move_staged(staged, plugin_skills_dir, force=force)


def list_available(source: str, *, runner: Runner = subprocess.run) -> int:
    """Stream `npx skills add <source> -l` to stdout/stderr as-is."""
    proc = runner(["npx", "skills", "add", source, "-l"])
    return proc.returncode
