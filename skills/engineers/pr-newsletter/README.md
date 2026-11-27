# pr-newsletter

> A digest of the pull requests created or merged across your projects in a time window.

---

## What it does

`pr-newsletter` finds every git repo under a root folder (default `~/projects`), fetches the PRs created or merged in the window (default: the last day) from Bitbucket and GitHub, reads each one, and writes a digest:

- **TL;DR** — the 3 to 5 most impactful merged changes and any risks the PRs state
- **Body** — grouped by project then feature (default), or by feature or by author
- **By author** — a roll-up table of merged, open, and declined PRs

Routine PRs (version bumps, deploy config, bot PRs) get one line; code and behaviour changes get a short explanation, what changed, how, and what problem it solves. Every fetched PR appears exactly once. A failing repo is reported but does not stop the run.

---

## When to use

- "What was merged this week?"
- A daily or weekly PR digest for a team
- Catching up after time away

---

## Install

```bash
npx skills add pdkproitf/skills@pr-newsletter
```

---

## Usage

**Claude Code:**
```
/pr-newsletter
/pr-newsletter since 7d projects: my-api,my-web group: feature save
```

**Other tools:**
```
@pr-newsletter [since: 1d|7d|2w|YYYY-MM-DD] [until: YYYY-MM-DD] [projects: a,b] [group: project|feature|author] [save] [daily]
```

Bitbucket needs `BITBUCKET_AUTH` (set up by `bb-auth-setup`); GitHub needs the `gh` CLI. `save` writes the digest to `~/pr-newsletters/{date}.md`.
