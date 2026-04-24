"""Plugin-directory discovery for a Claude Code marketplace-style repo.

A plugin directory is any immediate child of the repo root that either
has a `.claude-plugin/plugin.json` or already contains a `skills/`
subdirectory. Dotfile dirs and known non-plugin dirs are excluded.
"""

from __future__ import annotations

import subprocess
from pathlib import Path


class PluginError(Exception):
    pass


def find_repo_root(start: Path | None = None) -> Path:
    """Resolve the repo root via `git rev-parse --show-toplevel`."""
    cwd = start or Path.cwd()
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=cwd,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise PluginError(f"not inside a git repo (cwd={cwd})") from e
    return Path(out)


def discover_plugins(root: Path) -> list[str]:
    """Return plugin directory names under `root`, sorted."""
    names: list[str] = []
    for child in root.iterdir():
        if not child.is_dir() or child.name.startswith("."):
            continue
        if (child / ".claude-plugin" / "plugin.json").is_file() or (child / "skills").is_dir():
            names.append(child.name)
    return sorted(names)


def resolve_plugin(root: Path, plugin: str) -> Path:
    """Return the resolved plugin path, creating `skills/` if absent."""
    candidates = discover_plugins(root)
    if plugin not in candidates:
        raise PluginError(f"unknown plugin '{plugin}'. valid plugins: {', '.join(candidates) or '(none found)'}")
    plugin_dir = root / plugin
    skills_dir = plugin_dir / "skills"
    skills_dir.mkdir(exist_ok=True)
    return plugin_dir
