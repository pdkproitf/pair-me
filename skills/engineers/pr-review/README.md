# pr-review

> Review a pull request end to end — what it does, whether it should exist in this form, and what to do with it — and post the findings on the PR when you ask.

---

## What it does

`pr-review` resolves the PR (GitHub or Bitbucket), loads the repo's standards (`CLAUDE.md`, `AGENTS.md`, lint and format config) and the linked ticket, and explains what problem the PR solves, why, and how it works. On confirmation it goes further:

- **Overlap check** — compares the PR with the current base branch to catch work that has already shipped, or a heuristic that overrides a smarter component
- **Design evaluation** — ownership layer, regex and hardcoded values, per-file need, feature flags, contracts, prompt size, code pattern, genericity, security, performance, failure modes, scope, timezones, hidden defaults, tests
- **Specialist passes** — six review agents (code, tests, comments, silent failures, types, simplification), picked by what the PR changed, run one by one or in parallel
- **One verdict, one recommendation** — plus a report with only the caveats that limit how far the review can be trusted

It is read-only: it never merges, commits, pushes, or switches branches. When you ask, it drafts and then posts:

- **Inline comments**, one per verified finding, as Severity / Comment / Suggestion (colour-coded on GitHub)
- **A summary comment** of under ten lines: the verdict, fixes in order, and findings that could not anchor to the diff
- **An approval or request for changes**, if you ask for one

Re-runs match your own earlier comments: they update the summary in place and skip inline comments already posted. Comments carry no attribution line. Re-run it after new commits to re-review.

The six agent definitions in `agents/` are unmodified copies from Anthropic's `pr-review-toolkit` plugin, under the Apache License 2.0. See `agents/NOTICE.md` for where they come from and how to re-sync them.

---

## When to use

- You were asked to review a PR and want the full picture before commenting
- You want the review posted on the PR, inline and as a summary
- You suspect a PR rebuilds something the base branch already has
- You need to decide whether to approve, request changes, or close a PR
- New commits landed on a PR you already reviewed

---

## Install

```bash
npx skills add pdkproitf/skills@pr-review
```

Then copy the review agents into the agent directory your tool reads (optional — without them the skill runs each pass with a general-purpose agent):

```bash
mkdir -p .claude/agents
cp skills/engineers/pr-review/agents/*.md .claude/agents/
```

---

## Usage

**Claude Code:**
```
/pr-review 482
/pr-review https://github.com/org/repo/pull/482 tests errors
/pr-review 482 all parallel
```

**Other tools:**
```
@pr-review [PR url, number, or branch name] [comments | tests | errors | types | code | simplify | all] [parallel]
```

Then say "draft comments", "post it", or "approve it". Bitbucket needs `BITBUCKET_AUTH` (set up by `bb-auth-setup`); GitHub needs the `gh` CLI.
