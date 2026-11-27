---
name: ticket-newsletter
description: Ticket newsletter — read Jira tickets from a filter or JQL, group them by related issue (the same root cause or owning layer, so one change can fix the group), show the status of each, and write a digest with TL;DR, groups, status roll-up and a suggested fix order. Use for "ticket newsletter", "group these tickets", "read the tickets in filter N and group by similar issue", "which tickets can we fix together", "status digest of the memory tickets", or to schedule one every day. Do not trigger to split one ticket into bugs (ticket-triage) or to write a reply to the reporter (ticket-reply).
argument-hint: "[filter: 12345 | jql: \"...\"] [group: issue|status|assignee] [chars: 400] [save] [daily]"
metadata:
  phase: "plan"
  input: "Jira filter id or JQL; grouping mode; description chars; save/daily flags"
  output: "markdown digest: TL;DR, related-issue groups with load plan, status roll-up, suggested fix order; optionally saved"
  dependencies: "Atlassian (Jira) connection; python3; bundled scripts/compact_issues.py; specs_dir from the workspace config"
---

# Ticket Newsletter

Turn a set of Jira tickets into a digest grouped by related issue.

## Inputs

Parse from the user's request. Defaults are in brackets.

- **filter** — Jira filter id, from a URL such as `.../issues/?filter=12345`. Becomes JQL `filter = {id}`.
- **jql** — raw JQL. Use it instead of **filter** when the user gives JQL.
- **site** — Atlassian cloud id or host [the site the Atlassian connection returns; ask if there are several].
- **group** — `issue`, `status`, or `assignee` [`issue`].
- **chars** — description characters to read per ticket [`400`].
- **save** — also write the digest to `~/ticket-newsletters/{YYYY-MM-DD}-{filter}.md` [off].
- **daily** — schedule a recurring run (see Scheduling) [off].

If no filter and no JQL is given, ask for one. Do not guess a filter.

## Step 1 — Fetch

- Call `mcp__atlassian__searchJiraIssuesUsingJql` with:
  - `jql`: `{filter or jql} ORDER BY updated DESC`
  - `fields`: `["summary","status","priority","assignee","components","labels","updated","description"]`
  - `maxResults`: `100`
  - `responseContentFormat`: `markdown`
- If the response has `nextPageToken`, fetch the next pages until all tickets are read.
- If the result is too large, the harness saves it to a file and gives the path. Go to Step 2 with that path.
- On an auth error, tell the user to reconnect the Atlassian connector. Stop. Never invent tickets.

## Step 2 — Compact

Run the compact script on each saved file. `jq` may be missing, so use this script.

```bash
python3 -I ~/.claude/skills/ticket-newsletter/scripts/compact_issues.py {saved_file} --chars 400
```

- The output has one line per ticket: key, status, priority, assignee, updated date, summary, description head.
- The first line gives `total=N`. Check that N matches the ticket count. Do not skip tickets.
- If the summary and description head are not enough to place a ticket, call `mcp__atlassian__getJiraIssue` for that ticket only.
- At the end of the digest, say how much of each description you read.

## Step 3 — Group

Layout follows **group**:

- **issue** (default) — top level is a related-issue group. Tickets in one group share a root cause or an owning layer, so one change can fix them together.
- **status** — top level is the status (`To Do`, `In Progress`, `In Review`, `Done`). Issue groups go inside each status.
- **assignee** — top level is the assignee. Issue groups go inside each assignee.

Signals for issue groups, strongest first:

- The same failing mechanism in the description (for example "expiry computed in UTC" and "no end time for right-now states" are both claim time windows).
- The same component, module or service tag in the title (for example `[billing]`).
- Linked tickets, or tickets that name each other.
- The same user-visible symptom.

Rules:

- Name each group by the mechanism, not by the symptom ("Claim time windows and expiry", not "Wrong answers").
- A ticket can fit two groups. Put it in its main group. Add `See also: {group}` in the other group.
- Umbrella or goal tickets (objectives, crunch items, OKRs) go into one `Umbrella and platform` group at the end. Name the groups each umbrella covers.
- Inside a group, sort tickets by status: `In Review`, `In Progress`, `To Do`, then `Done`. Sort by priority inside each status.
- Mark each group's shared change as a hypothesis. It comes from the ticket text, not from the code.

## Step 3b — Load plan (specs per group)

Find the specs that could be loaded to work on each group. Use the project's `specs_dir` from `.claude/workspace.md` [`.docs/specs`]. Skip this step if no project or `specs_dir` is known, and say so in the digest.

- **Covered** — a spec whose file name or text names the ticket key (`grep -l "{key}" {specs_dir}/*.md`).
- **Related** — a spec whose H1 title matches the group's mechanism but names none of its keys. List it as context, not as coverage.
- Read only the H1 line and the ticket keys of each spec. Do not read whole specs.
- In each group, list covered specs first. Show which ticket each spec covers.
- Tickets with no covered spec go under `No spec`, with the command to write one.

## Step 4 — Write

Structure:

1. **Header line** — filter or JQL, ticket count, status split, priority split.
2. **TL;DR** — 3 to 5 bullets. Give the groups with the most High tickets, any ticket that blocks others, and any cheap fix that unblocks a group.
3. **Body** — grouped per Step 3.
4. **Status roll-up** — table of the tickets in each group by status.
5. **Suggested fix order** — checkboxes. Put blockers and cheap fixes first.

```markdown
Filter {id} · {N} tickets ({todo} To Do / {inprog} In Progress / {review} In Review / {done} Done) · {high} High

## TL;DR
- {group}: {why it matters} ({keys})

# 1. {Group name} ({count})
**Shared change (hypothesis):** one line — the single change that could fix the group.

**Load plan:**
- Covered: `/implement {specs_dir}/{spec}.md` — {spec H1} — covers **{key}**, **{key}**
- Related: `{specs_dir}/{spec}.md` — {spec H1} — context only, names no ticket in this group
- No spec: {key}, {key} — `/feature {key} {one-line goal}`

### [{key}]({site_url}/browse/{key}) · {STATUS} · {priority} · {assignee} · **Spec: {spec file stem}** or **No spec**
- **Short explain:** one line — what the user sees.
- **Cause hint:** one line from the ticket text, or "not stated".

See also: [{key}] in {other group}

# Umbrella and platform ({count})
- [{key}] · {STATUS} · {priority} — {objective}; covers groups {n, m}

# Status roll-up
| Group | To Do | In Progress | In Review | Done | High |
|---|---|---|---|---|---|

# Suggested fix order
- [ ] {key or group} — {reason}
```

Rules:

- Every ticket heading ends with `**Spec: {stem}**` when a covered spec names it, or `**No spec**`.
- Every fetched ticket appears exactly once as a full entry. Other mentions use `See also:`.
- Keep ticket keys, numbers, versions, environment names and quoted user lines exact.
- Write ticket summaries in your own words. Keep them short.
- Use plain words. Explain any term a new reader may not know the first time it appears.
- Empty result: say "No tickets match {filter or jql}".

If **save** is set, write the digest to `~/ticket-newsletters/{YYYY-MM-DD}-{filter}.md` and state the path.

## Scheduling

- For "every day" requests, confirm the time first.
- Then call `CronCreate` with a prompt like `/ticket-newsletter filter 12345 save`.
- Pick a minute that is not round, for example `13 9 * * 1-5`.
- The job is session-only by default. Pass `durable: true` only when the user asks for it to survive restarts.
- Tell the user that recurring jobs expire after 7 days.
