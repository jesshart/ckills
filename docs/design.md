# Design

## The core mismatch

`npx skills` is Claude Code's skill installer. It hardcodes its install target:

```
./.claude/skills/<skill-name>/
```

This is correct for a single-project setup. A Claude Code **marketplace repo** holds many plugins, each with its own `skills/` directory:

```
my-marketplace/
├── marimo-plugin/
│   ├── .claude-plugin/plugin.json
│   └── skills/<skill-name>/SKILL.md
├── notebook-plugin/
│   └── skills/<skill-name>/SKILL.md
└── ...
```

There is no `npx skills` flag to redirect the target directory. So naively running `npx skills add …` at the repo root puts skills in `./.claude/skills/…`, not in any plugin. Running it inside a plugin creates `<plugin>/.claude/skills/…`, which the plugin manifest does not load.

## Strategy

`ckills install <plugin> <source>` does the bridging:

1. Resolve the marketplace repo root (git repo root unless `--root` is passed).
2. Resolve the plugin directory; create `skills/` if it doesn't exist.
3. Run `npx skills add <source> --agent claude-code --copy -y …` inside a `tempfile.TemporaryDirectory()`.
4. Walk the produced `<tmp>/.claude/skills/` and move each skill directory into `<plugin>/skills/`.
5. Discard the tempdir (and `skills-lock.json` along with it).

`--copy` is required: skills are copied, not symlinked, so they survive the tempdir being deleted. Without it `npx skills` would symlink `.claude/skills/<name>` into `node_modules/…` inside the tempdir, and we'd move a dangling symlink.

## Plugin discovery

A directory is a plugin target iff both:

1. It's an immediate child of the repo root, and
2. It contains `.claude-plugin/plugin.json` **or** already has a `skills/` subdirectory.

Hidden dirs (names starting with `.`) and dirs missing both markers are excluded.

## Safety

- Refuses to overwrite an existing `<plugin>/skills/<name>/` unless `--force` is passed.
- Validates the plugin name against the auto-discovered set before invoking `npx`, so typos fail fast without a network call.
- Requires either `--skill NAME` (repeatable) or `--all`. No selection means no install — we don't want to accept the interactive picker by default from a CI-leaning CLI.

## What ckills is not

- Not a skill authoring tool (`npx skills init` already does that).
- Not a skill updater — re-run with `--force` to overwrite.
- Not a registry. Sources are passed through to `npx skills` unchanged, which accepts GitHub `owner/repo` shorthand or full URLs.
