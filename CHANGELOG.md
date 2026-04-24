# Changelog

All notable changes to ckills are recorded here. The format loosely follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); the project is
pre-1.0 and does not yet commit to semver.

## Unreleased

## 0.1.0 — 2026-04-23

### Added

- Initial release.
- `ckills list-plugins` — auto-discover marketplace plugin dirs.
- `ckills list-available <source>` — pass-through to `npx skills add -l`.
- `ckills install <plugin> <source>` — install skills from a source repo into `<plugin>/skills/`,
  bridging `npx skills`'s hardcoded `.claude/skills/` layout onto the marketplace plugin layout.
