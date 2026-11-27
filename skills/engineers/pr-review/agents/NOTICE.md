# Third-party agent definitions

The six `*.md` agent definitions in this directory are **unmodified copies** of the
agents from Anthropic's official `pr-review-toolkit` plugin. They are vendored here
so that the `pr-review` skill is self-contained and installs its
dependencies along with itself via `npx skills add`.

| Field | Value |
| --- | --- |
| Upstream project | `pr-review-toolkit` |
| Author | Anthropic (support@anthropic.com) |
| Marketplace | `claude-plugins-official` |
| License | Apache License 2.0 — see [`LICENSE`](./LICENSE) |
| Vendored on | 2026-07-20 |

## Vendored files

Recorded so a future re-sync can tell at a glance whether upstream has moved.

| File | SHA-256 |
| --- | --- |
| `code-reviewer.md` | `019395c3ce457460115cc703e2f4a86fed4bbe560dc58355051c4d877155d366` |
| `code-simplifier.md` | `976ddb22b84bc5a714216531a75db5e73169554add6b953442beeedb49b56891` |
| `comment-analyzer.md` | `4a9c1f2eb8234a4b9231983e75739663d512e1aed242388964a165a719b84698` |
| `pr-test-analyzer.md` | `fcb1cde9ba7b21694b508766a8d6a79bc91bed9982f828f816210059934f46b4` |
| `silent-failure-hunter.md` | `fa9b0daec5a267e7e66435cc48b3328301fc9f70c3af259fe248881327a1babc` |
| `type-design-analyzer.md` | `c1cf67843d3c4fd27ddf6b24aa92521414b16c01610e7f7e87212c7b8681198d` |

## Modification policy

**Keep these files byte-identical to upstream.** Provenance lives in this file
precisely so the agent definitions themselves stay clean copies — that keeps
re-syncing a diff rather than a merge.

Organisation- or project-specific review standards should *not* be added here. The agents already
read each repository's `CLAUDE.md` for project-specific conventions, which is the
intended extension point — see "Load standards" in the skill's
[`SKILL.md`](../SKILL.md).

## Re-syncing with upstream

```bash
SRC=~/.claude/plugins/marketplaces/claude-plugins-official/plugins/pr-review-toolkit
DST=skills/engineers/pr-review/agents

# what changed upstream?
for f in "$SRC"/agents/*.md; do
  diff -q "$f" "$DST/$(basename "$f")" >/dev/null || echo "CHANGED: $(basename "$f")"
done

# pull the changes, then refresh the hashes above
cp "$SRC"/agents/*.md "$DST"/
(cd "$DST" && shasum -a 256 *.md)
```
