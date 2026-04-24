"""ckills CLI — Typer entrypoint."""

from __future__ import annotations

from pathlib import Path

import typer

from ckills.install import InstallError, install_skills, list_available
from ckills.plugins import PluginError, discover_plugins, find_repo_root, resolve_plugin

app = typer.Typer(
    name="ckills",
    help="Install Claude Code skills into plugin directories via `npx skills`.",
    no_args_is_help=True,
)


def _resolve_root(root: Path | None) -> Path:
    """Use an explicit --root if provided, else derive from the git repo root."""
    if root is not None:
        return root.resolve()
    try:
        return find_repo_root()
    except PluginError as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(code=2) from e


@app.command("list-plugins")
def list_plugins_cmd(
    root: Path = typer.Option(
        None,
        "--root",
        "-r",
        help="Marketplace repo root. Defaults to the enclosing git repo.",
    ),
) -> None:
    """List plugin directories that can receive skills."""
    r = _resolve_root(root)
    plugins = discover_plugins(r)
    if not plugins:
        typer.secho(f"no plugin dirs found under {r}", err=True, fg=typer.colors.YELLOW)
        raise typer.Exit(code=1)
    for name in plugins:
        typer.echo(name)


@app.command("list-available")
def list_available_cmd(source: str = typer.Argument(..., help="Skill source, e.g. vercel-labs/agent-skills")) -> None:
    """Show the skills available at a source without installing."""
    code = list_available(source)
    if code != 0:
        raise typer.Exit(code=code)


@app.command()
def install(
    plugin: str = typer.Argument(..., help="Target plugin dir (e.g. marimo-plugin)."),
    source: str = typer.Argument(..., help="Skill source, e.g. vercel-labs/agent-skills."),
    skill: list[str] = typer.Option(None, "--skill", "-s", help="Skill name(s) to install. Repeat for multiple."),
    all_skills: bool = typer.Option(False, "--all", help="Install every skill in the source."),
    force: bool = typer.Option(False, "--force", help="Overwrite existing skill dirs."),
    root: Path = typer.Option(
        None,
        "--root",
        "-r",
        help="Marketplace repo root. Defaults to the enclosing git repo.",
    ),
) -> None:
    """Install skills from <source> into <plugin>/skills/."""
    if not skill and not all_skills:
        typer.echo("error: pass --skill NAME (repeatable) or --all", err=True)
        raise typer.Exit(code=2)

    r = _resolve_root(root)
    try:
        plugin_dir = resolve_plugin(r, plugin)
    except PluginError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(code=2) from e

    skills_dir = plugin_dir / "skills"
    try:
        result = install_skills(
            source=source,
            plugin_skills_dir=skills_dir,
            skills=skill or None,
            all_skills=all_skills,
            force=force,
        )
    except InstallError as e:
        typer.echo(f"install FAILED: {e}", err=True)
        raise typer.Exit(code=1) from e

    for name in result.moved:
        dest = skills_dir / name
        typer.secho(f"✓ {name} → {dest.relative_to(r)}", fg=typer.colors.GREEN)
    for name in result.skipped:
        typer.secho(
            f"✗ {name}: already exists at {(skills_dir / name).relative_to(r)} (use --force)",
            fg=typer.colors.YELLOW,
        )

    if not result.moved:
        raise typer.Exit(code=1)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
