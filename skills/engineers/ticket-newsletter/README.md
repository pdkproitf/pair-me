# ticket-newsletter

> Group Jira tickets by shared root cause, so one change can fix a whole group.

---

## What it does

`ticket-newsletter` reads every ticket from a Jira filter or a JQL query and writes a digest:

- **TL;DR** — the groups with the most high-priority tickets, blockers, and cheap fixes that unblock a group
- **Groups** — tickets that share a root cause or an owning layer, each with a hypothesis for the one change that could fix the group
- **Load plan** — for each group, the specs in the project's `specs_dir` that already cover its tickets, and which tickets have no spec yet
- **Status roll-up** — a table of each group's tickets by status
- **Suggested fix order** — a checklist, blockers and cheap fixes first

You can also group by status or by assignee. Every ticket appears exactly once as a full entry. The skill never invents tickets.

---

## When to use

- "Read the tickets in this filter and group them by similar issue"
- "Which of these tickets can we fix together?"
- A daily status digest for a set of tickets

---

## Install

```bash
npx skills add pdkproitf/skills@ticket-newsletter
```

---

## Usage

**Claude Code:**
```
/ticket-newsletter filter 12345
/ticket-newsletter jql: "project = PROJ AND labels = memory" group: status save
```

**Other tools:**
```
@ticket-newsletter [filter: id | jql: "..."] [group: issue|status|assignee] [chars: 400] [save] [daily]
```

Needs an Atlassian (Jira) connection. `save` writes the digest to `~/ticket-newsletters/{date}-{filter}.md`.
