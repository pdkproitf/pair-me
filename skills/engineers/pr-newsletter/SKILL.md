---
name: pr-newsletter
description: PR newsletter — fetch pull requests created or merged in a time window (default last 1 day) across all local projects or named ones (Bitbucket + GitHub), understand each, and write a digest with TL;DR, grouped by project then feature (or by feature/author), plus an author roll-up. Use for "PR newsletter", "what was merged this week", "summarize recent PRs", "daily PR digest", or to schedule one every day.
argument-hint: "[since: 1d|7d|2w|YYYY-MM-DD] [until: YYYY-MM-DD] [projects: name1,name2] [group: project|feature|author] [save] [daily]"
metadata:
  phase: "review"
  input: "time window (since/until), optional project names, grouping mode, save/daily flags"
  output: "markdown digest: TL;DR, PRs grouped by project/feature/author, author roll-up; optionally saved to ~/pr-newsletters/"
  dependencies: "git; python3; gh CLI for GitHub; BITBUCKET_AUTH and curl for Bitbucket; bundled scripts/fetch_prs.py"
---

# PR Newsletter

Turn recent pull requests into a feature-grouped digest.

## Inputs

Parse from the user's request; defaults in brackets.

- **since** — `Nd`, `Nw`, or `YYYY-MM-DD` [`1d`]. "last week" = `7d`, "today" = `1d`.
- **until** — `YYYY-MM-DD`, inclusive [now].
- **projects** — local directory names under the root, comma-separated [all repos].
- **root** — folder holding the clones [`~/projects`].
- **group** — `project`, `feature`, or `author` [`project`].
- **save** — also write the digest to `~/pr-newsletters/{YYYY-MM-DD}.md` [off].
- **daily** — schedule a recurring run (see Scheduling) [off].

## Step 1 — Fetch

Run with the Bitbucket token loaded from the shell profile. Never print the token.

```bash
source ~/.shell/bitbucket-auth >/dev/null 2>&1; python3 -I ~/.claude/skills/pr-newsletter/scripts/fetch_prs.py \
  --since 7d [--until 2026-11-11] [--projects my-api,my-web] [--out FILE]
```

The script:
- Finds git repos one level under the root and reads their `origin` remote.
- Fetches each unique remote once (clones sharing a remote are merged).
- Bitbucket uses `BITBUCKET_AUTH`; GitHub uses the `gh` CLI.
- Keeps PRs **created** or **merged** in the window, any state.
- Adds a changed-file list when a PR has no real description.

Failure handling — report per repo, do not stop:
- `HTTP 401/403/404` on Bitbucket → token expired or repo renamed. Suggest `/bb-auth-setup`, or check the remote URL.
- `gh failed` → suggest `! gh auth login`.
- All repos failed → stop and report; never invent PRs.

## Step 2 — Understand

The last line of the fetch output gives the JSON path (a new private temp directory unless `--out` was given). Read it with a short Python script; print `title`, `state`, `author`, `description`, `files` per PR. If output is large, read the saved file in chunks — do not skip PRs.

- Base each summary on the description. When it is empty, use `files`; for merged PRs, `git log origin/main --grep` in the local clone can add the merge message.
- Do not read full diffs unless the user asks.
- Say which summaries came from files only.

## Step 3 — Group

Layout follows **group** (`project` default, `feature`, or `author`):

- **project** — top level is the repo; features inside each repo. Pure infra repos (charts, deployment, terraform, ops) go into one combined `Infra & tooling` section at the end, sub-grouped by repo.
- **feature** — top level is the feature across all repos; repo shown in each PR heading.
- **author** — top level is the author; features inside each author.

Feature clustering signals: ticket prefix (PROJ-3049 across PRs = one feature), shared module/path, title scope (`fix(billing)`), and description topic. Put CI/tooling/dependency bumps in their own feature group, last within the section. When a feature spans repos in `project` mode, list it under each repo and add `See also: {repo} #{id}`.

## Step 4 — Write

Structure:

1. **Header line** — window, repo count, PR count, merged/open/declined split.
2. **TL;DR** — 3 to 5 bullets: the most impactful merged changes, plus any stated risk. One line each.
3. **Body** — grouped per Step 3.
4. **By author** — roll-up table (omit when `group` is `author`).

```markdown
Window {start}..{end} · {N} repos · {M} PRs ({merged} merged / {open} open / {declined} declined)

## TL;DR
- {impactful change} ({repo} #{id})

# {repo-short} ({count})
## 1. {Feature name}

### PR: [{repo-short} #{id}]({url}) · {author} · {STATE}
- **Short explain:** one line.
- **What:** type of change and ticket.
- **How:** implementation — modules, flags, mechanisms. Bullets if more than one step.
- **Problem solved:** user-visible symptom before; result/metric after when given.

# Infra & tooling
## {repo-short} ({count})
- [#{id}]({url}) · {author} · {STATE} — {one-line what and why}

# By author
| Author | Merged | Open | Declined | Features |
|---|---|---|---|---|
```

Short form: use the one-line bullet (as in `Infra & tooling`) for routine PRs — chart/value bumps, image tags, version releases, deploy config, dependency bumps, bot PRs. Use the full four-bullet form for code and behaviour changes. Sort the author table by total PRs, descending.

Rules:
- Every fetched PR appears exactly once in the body. Declined or superseded PRs get one line pointing to their replacement.
- Keep numbers, flag names, file paths and ticket IDs exact.
- Flag risks the PR itself states (merge-order dependencies, required follow-ups, major version jumps).
- Short repo labels: drop the `service-` prefix (`service-billing` → `billing`).
- Empty window → say "No PRs created or merged in {window}" per repo.

If **save** is set, write the digest to `~/pr-newsletters/{YYYY-MM-DD}.md` and state the path.

## Scheduling

"Every day" requests: confirm the time, then use `CronCreate` with a prompt like `/pr-newsletter since 1d save`. Pick a non-round minute (for example `7 9 * * 1-5`). Session-only by default; pass `durable: true` only when the user asks for it to survive restarts. Tell the user recurring jobs expire after 7 days.
