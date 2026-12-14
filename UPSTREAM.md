# Upstream skill sources

This project uses the Astral skill guidance from
[`astral-sh/claude-code-plugins`](https://github.com/astral-sh/claude-code-plugins)
as source material for its native OpenCode skills.

Reviewed upstream commits (per source path, recorded in `upstream.json`):

- `ruff`: `225270e1e9d7ddf37aaaeb9f840282acc4d2ae99`
- `ty`: `855418fb9ebfada49a8345a5c3ada9db2cdc2419`
- `uv`: `855418fb9ebfada49a8345a5c3ada9db2cdc2419`

Only these upstream files are source inputs:

- `plugins/astral/skills/uv/SKILL.md`
- `plugins/astral/skills/ruff/SKILL.md`
- `plugins/astral/skills/ty/SKILL.md`

All other files and behavior in the upstream repository are outside this
project's scope. OpenCode-specific frontmatter, installation, validation, and
release documentation are maintained here.

Run `python3 scripts/check_upstream.py` to detect newer commits to the three
source paths. This is a drift sentinel, not proof that local adaptations match
upstream. Review source changes before updating `upstream.json` and the local
skills.
