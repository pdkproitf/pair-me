---
name: pr-review
description: Review a pull request end to end — explain what problem it solves, why, and how it works; on confirmation, check it against the current base branch for work already shipped, evaluate the design (ownership layer, regex and hardcoded values, per-file need, feature flags, contracts, prompt size, code pattern, genericity, security, performance, failure modes, scope, timezones, hidden defaults, tests) against the repo's own standards, and run specialist review agents (code, tests, comments, silent failures, types, simplification); then give one verdict, one recommendation and a report. Drafts inline and summary comments, and posts or approves on GitHub or Bitbucket only on request — re-runs update the summary in place and never duplicate inline comments. Re-reviews a PR after new commits. Use for "review this PR", "review and comment on this PR", "post review comments", "evaluate this PR's approach", "what does this PR do", "should we approve it", "do we still need this PR", "re-review the latest change".
argument-hint: "[PR url or number, or branch name] [aspects: comments tests errors types code simplify all] [parallel]"
metadata:
  phase: "review"
  input: "PR url (Bitbucket or GitHub), PR number, or branch name; optional review aspects and 'parallel'; repo checked out locally"
  output: "chat report: understanding, overlaps, design, findings, recommendation; on request, draft and post inline + summary PR comments and approve"
  dependencies: "git; gh CLI for GitHub; BITBUCKET_AUTH and curl for Bitbucket; six specialist review agents vendored in agents/ (Apache-2.0, from pr-review-toolkit)"
---

# PR Review

Review a pull request so the reader knows what it does, whether it should exist in
this form, and what to do with it.

The expensive failure this skill exists to prevent is approving a PR that rebuilds
something the base branch already shipped, or a heuristic that overrides a smarter
component.

## Guards

- Read-only. Never merge, commit, push, or check out files.
- Never comment on, approve, or decline the PR unless the user explicitly says so
  (Phase 6). A request such as "review and comment on this PR" counts as saying so.
- Never edit the PR title or description.
- Never run `git checkout -- .`, `git reset --hard`, `git clean`, or any command
  that overwrites the working tree. The user may have work in progress.
- Use `git fetch` and read refs with `git show`, `git diff`, `git log`. Do not
  switch branches.
- Conflict resolution is out of scope. If the user asks for it, do it as a separate
  task in a worktree, and ask before committing.

## Inputs

Parse from the user's request. Defaults are in brackets.

- **PR** — URL, number, or branch name [the PR for the current branch].
- **aspects** — which specialist passes to run: `comments`, `tests`, `errors`,
  `types`, `code`, `simplify`, or `all` [`all`]. Take them from the request
  ("review the tests on this PR" → `tests`). If an argument placeholder arrives
  unsubstituted, ignore it and use the default.
- **parallel** — run the specialist passes at the same time instead of one by one
  [off].

## Phase 1 — Understand

1. Resolve the PR.
   - From the remote URL: `github.com` → GitHub; `bitbucket.org` → Bitbucket.
   - GitHub:
     ```bash
     gh pr view "$ID" --json number,title,body,headRefName,baseRefName,headRefOid,state
     gh pr diff "$ID"
     ```
   - Bitbucket:
     ```bash
     curl -sS -u "$BITBUCKET_AUTH" \
       "https://api.bitbucket.org/2.0/repositories/$WS/$SLUG/pullrequests/$ID"
     curl -sS -L -u "$BITBUCKET_AUTH" \
       "https://api.bitbucket.org/2.0/repositories/$WS/$SLUG/pullrequests/$ID/diff"
     ```
   - If `BITBUCKET_AUTH` is unset, point the user to `bb-auth-setup` and stop.
   - Branch name given instead: `git fetch origin` and use
     `git diff origin/$BASE...origin/$BRANCH`.
2. Load context.
   - Load the project's Tier 0 docs if the workspace defines them.
   - If `graphify-out/graph.json` exists, run `graphify query` on the touched areas
     before reading source.
   - Read only the source lines the diff or the graph points to.
3. Load standards. Each repository has its own conventions, and a review that
   ignores them produces confident, irrelevant findings.
   - Read `CLAUDE.md` and `AGENTS.md` at the root and in the packages the PR
     touches. When `CLAUDE.md` only points at `AGENTS.md`, follow the pointer.
   - Read the tooling config that encodes conventions: `.eslintrc`, `.prettierrc`,
     `pyproject.toml`, `.editorconfig`, and similar.
   - If the repo has neither file, keep findings to defects that stand on their own.
     Never invent a house style or import one from another project. Note it as a
     caveat, and suggest the team add one.
4. Load the ticket. Take the Jira key from the title, branch or description
   (`PROJ-2836`) and read the ticket. Check that the PR fixes the scenario the
   ticket reports, with the ticket's own input. Say so when no ticket is linked.
   A change can be clean, typed and tested and still solve the wrong problem — that
   finding is High.
5. Explain:
   - **Problem** — what goes wrong for the user today, in plain words.
   - **Root cause** — why the current code produces it.
   - **Solution** — what the PR changes.
   - **How it works** — numbered steps through the new flow, with `file:line`.

## Phase 2 — Overlap check and evaluate

Ask first:

> Run the overlap check and design review against the current base branch? It fetches the base branch and reads it. Nothing is modified.

If the user says no, skip to Phase 3 and say in the report that Phase 2 was skipped.

### Overlap

1. `git fetch origin $BASE`.
2. Compare the PR with the current base: `git log origin/$BASE --oneline` since the PR's merge base, and `git diff $MERGE_BASE origin/$BASE` on the files and concepts the PR touches.
3. Look for:
   - features the base branch already shipped while the PR was open;
   - parallel designs of one concept (two enums, two resolvers, two config keys);
   - files that will conflict;
   - other open PRs on the same ticket or the same files. List them with
     `pullrequests?q=state="OPEN"` (Bitbucket) or `gh pr list` (GitHub). For each,
     answer: do we still need this PR, which approach is better, and should the
     two merge into one.
4. Report each overlap as Expected / Found / Impact / Proposed. Say which version
   is better and why (correctness, timezone handling, coverage).

### Evaluate

Check each item. Skip the ones the PR does not touch.

- **Ownership layer.** Does each decision live in the component that owns it? Flag
  code that overrides an upstream decider (for example a regex that overrides an
  LLM planner's answer).
- **Hardcoded heuristics** (regex, keyword lists, markers):
  - coverage gaps: other phrasings, other languages;
  - false positives, and what a wrong match costs downstream;
  - whether it overrides or only backs up a smarter component;
  - whether eval data shows it is needed.
- **Hardcoded values** (constants, limits, thresholds, floors, weights, string
  literals):
  - whether the value is tuned on one eval set;
  - whether it bypasses a scoring or decision step (a floor that skips a filter);
  - whether it belongs in config or a shared constant, and whether two places
    hold two copies of it;
  - where it is configured today, and why this number and not a near one
    (6400, not 6000 or 6200);
  - whether it ties the code to one model, store or region when that choice is
    already managed elsewhere (a token budget written for one model).
- **Code pattern.**
  - Reuses existing helpers and the codebase's patterns (name the pattern it
    follows or breaks). Prefer the pattern the surrounding code already uses over
    the one you would choose.
  - Follows the repo's linter and style config from Phase 1.
  - No second implementation of a concept that exists (two resolvers, two
    filters, two warning sets).
  - No module-level mutable state; no logic duplicated across branches; a new
    case is added in one place.
  - Pure logic kept apart from I/O; functions small enough to test.
- **Per-file need.** For each changed file, say why the PR needs it. Flag:
  - files the fix does not need: docs, scripts, `CLAUDE.md`, unrelated
    refactors;
  - test files changed when the behavior they test did not change;
  - a new file or module that an existing one should hold.
- **Feature flags.** A new flag reuses the codebase's flag mechanism, is read in
  one place inside the module that owns the behavior, and defaults to off. Flag a
  second flag helper, or a flag value threaded through callers that do not use it.
- **Contracts.** Changes to API responses, DTOs, events or stream payloads:
  which consumers break, whether the change sits in the folder that owns the
  contract (for example the module's own DTO, or the stream's folder), and
  whether the service manifest needs an update.
- **Prompts.** For a changed prompt, give a table of size before and after, in
  characters and in tokens against the model's budget. Say what the new text
  pushes out. Prompt examples must not reuse test or dataset lines.
- **Generic.** Works for other languages, stores, schema shapes and phrasings, or
  the PR states the limit. Run the code on one input outside the PR's tests to
  check.
- **Security.** Authentication and authorization checks on sensitive actions,
  input validation and injection surfaces, secrets or credentials in the diff,
  and data exposed in logs or API responses.
- **Performance.** Inefficient algorithms, nested loops over large inputs, N+1
  queries, unbounded result sets, and repeated work that could be hoisted or
  cached. State the concrete cost ("one query per row, over an unbounded list"),
  not a general worry.
- **Failure modes.** For each new external call (store, model, network): what
  happens on timeout or error, and whether one failure takes down sibling calls
  in the same `gather`. Give the timeout and retry values and check them against
  the caller's latency budget. Flag errors that are caught and silently dropped.
- **Scope.** One concern per PR. Flag a PR that bundles changes that can merge
  on their own.
- **Stack.** Dependency PRs not yet in the base branch, their open findings, and
  the landing order.
- **Time handling.** Dates resolved on the user's local calendar, not UTC; clocks
  tz-aware.
- **Hidden defaults.** A missing value silently becoming a real value (a missing
  field parsed as a default enum member), which stops callers from telling "not
  given" from "given".
- **Tests.** Positive and negative case for every new rule. Tests stay simple.

### Specialist passes

Six specialist agents add depth on one artifact each. Their definitions are in
[`agents/`](./agents/) — see Specialist agents below for installation.

| Aspect | Agent | Run when |
|---|---|---|
| `code` | `code-reviewer` | always |
| `tests` | `pr-test-analyzer` | test files changed |
| `comments` | `comment-analyzer` | comments or docs added or changed |
| `errors` | `silent-failure-hunter` | error handling changed |
| `types` | `type-design-analyzer` | types added or changed |
| `simplify` | `code-simplifier` | last, after the other passes |

1. Pick the passes: the requested **aspects**, limited to the ones whose "Run
   when" holds.
2. Check which agents exist before launching any. A missing agent fails at
   launch, and finding that out after other passes ran wastes the review.
   - Missing agent → run a general-purpose subagent with that agent's file from
     `agents/` as its instructions.
   - No subagents at all → do the pass yourself.
3. Brief each agent with: the diff scope (base and head), the standards content
   from Phase 1 (pass the text — the agents look for `CLAUDE.md` by name only),
   the ticket's expected behavior, and the Evaluate items it is best placed to
   cover. Name security and performance explicitly in the `code-reviewer` brief;
   it does not prioritize them unless asked.
4. Run the passes one by one, or all at once when **parallel** is set.
5. Merge their output into the findings below. Attribute each finding to its
   aspect (`tests`), not to an agent that did not run. Drop duplicates of Evaluate
   findings.

### Findings

Each finding gets `file:line`, severity, aspect when it came from a specialist
pass, and a concrete failure scenario (input → wrong result). Read the source to
verify each finding before reporting it — this applies to agent output too. Drop
any finding you cannot verify.

Severity:

- **High** — must fix before merge.
- **Medium** — should fix.
- **Low** — suggestion.

Number the findings, so the user can pick them by number or severity ("comment the
first 3", "approve with medium").

## Phase 3 — Recommend

- One verdict: **Approve**, **Approve with comments**, or **Request changes**,
  with the reason in one line.
- One recommended path. Do not list every option.
- What to keep, what to drop, what to port onto the base branch.
- Ordered next steps: measure (eval scenarios) → fix → remove what is not needed.

## Phase 4 — Report

Report in chat, in this order:

1. **Understanding** — problem, root cause, solution, how it works.
2. **Overlaps** — Expected / Found / Impact / Proposed, or "Phase 2 skipped".
3. **Design** — one short block each:
   - **Regex and hardcoding:** each pattern and value, what it decides, and
     whether it decides meaning or only mechanics;
   - **Pattern:** what is good and what is weak, with `file:line`;
   - **Approach:** ownership, and whether the design fits the problem;
   - **Generic:** what it works for and where it stops.
   Write "none" for an empty block.
4. **Findings** — most severe first.
5. **Recommendation** — the verdict, the path and next steps.

State any step that failed or was skipped, and why. Report a caveat only when it
changes how far the review can be trusted:

- an agent or pass failed, so an aspect went uncovered;
- the repo has no standards file, so findings are limited to standalone defects;
- tests or builds could not run, so correctness is unverified.

Do not list which agents ran, which were correctly skipped, or which standards file
was read.

## Phase 5 — Draft comments (on request)

Run when the user asks to suggest, draft or post comments. Show drafts in chat;
post nothing.

- Draft only the findings the user picked. With no pick, draft all of them.
- One inline comment per verified finding, anchored to its `file:line` on the PR
  head commit. No comment for a finding you could not verify.
- Write each inline comment as labelled lines:

  ```
  - **Severity:** High · errors
  - **Comment:** `user` is read on this line before the `if (!user)` guard below
    runs, so a payload without `user` throws a 500 instead of returning 400.
  - **Suggestion:** Could we move the guard above this line?
  ```

  - **Severity** — `High`, `Medium` or `Low`, then the aspect when it came from a
    specialist pass. On GitHub, colour it with inline LaTeX:
    `$\color{red}{\text{High}}$`, `$\color{orange}{\text{Medium}}$`,
    `$\color{green}{\text{Low}}$`. Bitbucket does not render it; use plain bold.
  - **Comment** — the claim, then a concrete scenario with the PR's own names and
    values: input, then the wrong result.
  - **Suggestion** — the fix, phrased as a question: "Could we ...?". Omit the
    line when there is no actionable fix; do not restate the problem.
- Write in plain English. No attribution or sign-off lines.
- Findings with no diff line (tests, overlaps, landing order) go into the summary.
- One top-level summary comment, under ten lines. Detail lives on the lines it
  refers to; do not repeat it here. It starts with the fixed heading `## PR review`
  (Phase 6 finds it by this heading on re-runs), then:
  - the verdict and the counts in the first line ("**Request changes** — 2 high,
    3 medium, 1 low. Details inline."); when the verdict is to approve, say so;
  - what to keep, in one line;
  - the fixes needed before merge, in order, as short pointers to their inline
    comments — not re-descriptions;
  - findings that cannot anchor to a diff line;
  - landing order and branch conflicts;
  - the caveats from Phase 4.
  Omit any block that does not apply.
- End by asking whether to post inline comments plus the summary, or the summary
  only, and whether to approve.

## Phase 6 — Post (explicit approval only)

Run only after the user says to post or approve ("post it", "comment it", "go",
"approve it", "review and comment").

1. Write the payloads into a script in a new `/tmp` directory, and run it with
   `python3 -I`. Do not paste bodies into shell quoting — the LaTeX severity is
   full of `$`.
2. Find what an earlier run already posted, so a re-run never duplicates. Match
   comments by your own account, not by a marker in the text.
   - Own account — GitHub: `gh api user --jq .login`. Bitbucket:
     `GET /2.0/user` → `account_id`.
   - Existing comments — GitHub has two endpoints, and both need checking:
     `repos/$OWNER/$REPO/pulls/$ID/comments` (inline) and
     `repos/$OWNER/$REPO/issues/$ID/comments` (summary). Bitbucket has one:
     `/2.0/repositories/$WS/$SLUG/pullrequests/$ID/comments` (inline ones carry
     `inline.path`). Fetch every page.
   - Keep your own comments. Key inline ones as `path:line`. GitHub returns
     `line` as null once a later commit makes the comment outdated, so fall back
     to `original_line`; on Bitbucket fall back from `inline.to` to `inline.from`.
   - The summary is your own top-level comment that starts with `## PR review`.
3. Post the inline comments first, so the summary knows which findings failed to
   anchor:
   - Skip a finding whose `path:line` already has one of your comments. Do not
     rewrite it; the original is tied to the commit where the finding was found.
   - Bitbucket: `POST /2.0/repositories/$WS/$SLUG/pullrequests/$ID/comments` with
     `{"content": {"raw": ...}, "inline": {"path": ..., "to": LINE}}`.
   - GitHub: `gh api repos/$OWNER/$REPO/pulls/$ID/comments` with `commit_id` (the
     head commit), `path`, `line`, `side: RIGHT`. For a range, add `start_line`
     and `start_side: RIGHT`.
   - If an anchor is rejected (the line is outside the diff, HTTP 422 on GitHub),
     list that finding in the summary with a `file:line` prefix.
4. Post the summary last. If an earlier summary exists, update it in place rather
   than posting a second one — a stale summary reads as current:
   - GitHub: `PATCH repos/$OWNER/$REPO/issues/comments/$CID` (no PR number in the
     path). New: `POST repos/$OWNER/$REPO/issues/$ID/comments`.
   - Bitbucket: `PUT /2.0/repositories/$WS/$SLUG/pullrequests/$ID/comments/$CID`.
     New: `POST .../pullrequests/$ID/comments`.
5. Approve only when the user asked for it, after the comments:
   - Bitbucket: `POST .../pullrequests/$ID/approve` with no body and no
     `Content-Type` header. A JSON content type with an empty body returns 400.
   - GitHub: `gh pr review "$ID" --approve`, or `--request-changes --body ...`.
6. Check that every new comment returns HTTP 201, every update HTTP 200, and the
   approval returns `"approved": true`. Report the comment links, the number
   skipped as already posted, and any failure. Show the full Phase 4 report in
   chat as well; the PR summary carries the verdict only.

## Phase 7 — Re-review (on request)

Run when the user says the PR changed ("reload the latest change", "re-review").

1. Fetch the PR again and note the new head commit.
2. Read the diff from the last reviewed head to the new head, not the whole PR.
3. List the open comments on the PR. For each, say whether the new commits fix
   it, with `file:line`.
4. Check the new commits for new findings, with the Phase 2 items and the
   specialist passes that apply.
5. Give the verdict again. If the user asks to post, Phase 6 updates the summary
   and adds only the new inline comments.

## Specialist agents

The six definitions in [`agents/`](./agents/) are unmodified copies from
Anthropic's `pr-review-toolkit` plugin, under the Apache License 2.0. See
[`agents/NOTICE.md`](./agents/NOTICE.md) for their source and how to re-sync them.

Install them by copying them into the agent directory your tool reads, for example:

```bash
mkdir -p .claude/agents
cp skills/engineers/pr-review/agents/*.md .claude/agents/
```

Or install the upstream `pr-review-toolkit` plugin, which stays current on its own.

- **code-reviewer** — checks compliance with the repo's standards, finds bugs,
  reviews general quality.
- **pr-test-analyzer** — reviews behavioral test coverage and finds critical gaps.
- **comment-analyzer** — checks comments against the code and finds comment rot.
- **silent-failure-hunter** — finds silent failures, swallowed errors and weak
  catch blocks.
- **type-design-analyzer** — rates type encapsulation and how well types express
  invariants.
- **code-simplifier** — suggests clearer, simpler code that keeps behavior.
