# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and releases use [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

### Added

- Native OpenCode discovery, frontmatter, CLI compatibility, and upstream drift checks.
- Upstream skill provenance and reviewed revision tracking.
- Update, removal, collision, and agent installation guidance.

### Changed

- Replaced the custom config-directory installation with the native `skills`
  configuration and standard OpenCode skill directories.
- Scoped Ruff mutation examples and added unsafe-fix previews.
- Synced with upstream Astral skill revisions from 2026-11-09: `uv format`
  and `uv check` guidance, project-environment tool runs with `uv run`,
  lockfile enforcement with `uv sync --locked`, Ruff `extend-select` defaults
  and display-only fix suggestions, and ty's `import-not-found` rule name.
- Raised validation tool pins to the latest releases: ty 1.4.0, Ruff 0.17.7,
  uv 0.13.15 (setup-uv v10.4.2), and PyYAML 6.0.4.
- Moved to OpenCode 2.x: CI installs the checksum-verified 2.5.1 release, the
  smoke test discovers skills through `opencode api skill.list` on a private,
  isolated server, and the docs use the `skills` array, `opencode reload`, and
  `permissions` rules.
- Updated GitHub workflow actions to their current major releases and use the
  official `astral-sh/setup-uv` action for pinned uv installation and caching.

### Fixed

- Removed the unsupported `uv sync --dev` option.
- Replaced ty's unsupported JSON output example.
- Corrected ty file-level suppression syntax.
- Removed the inaccurate `mypy --strict` to `ty check --error-on-warning` mapping.
- Used the matching `unresolved-reference` rule in the ty suppression example.
- Restored the upstream MIT copyright notice.
