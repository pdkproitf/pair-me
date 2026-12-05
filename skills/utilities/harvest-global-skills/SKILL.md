---
name: harvest-global-skills
description: "Bring skill and agent edits made in a global install back into this skills repository. Use when skills were edited or created in the installed copy and the repo should catch up, without reverting newer repo work."
metadata:
  phase: "maintenance"
  input: "path to the skills repo (default: current directory); optional list of skill or agent names"
  output: "an inventory of differences, then merged repo files and, on request, commits"
  dependencies: "git, python3, bundled scripts/inventory.py; commit skill"
  author: "pdkproitf"
  tags: "skills, sync, maintenance, agents"
---

# harvest-global-skills

Installed skills and agents drift away from their source repository. Sometimes someone edits the installed copy in place. Sometimes they create a new skill or agent there first. This skill finds that work and brings it into the repo.

The repo copy is the base, because it is usually the newer one. Most global-only lines are old text that the repo changed on purpose. Copying a global folder over the repo would undo that work.

Three steps, always in this order:

1. **Inventory.** Read-only. Ends with a list and questions for the user.
2. **Merge.** Runs only what the user confirmed.
3. **Verify and report.**

## When to trigger

- The user asks to "update this folder from global skills", "pull my global skills into the repo", or "check for new skills or agents I created globally".
- A skill was edited or tested in the installed location, and the edits need to come back.
- Before a release, to check that no work exists only in the installed copy.

Do not use this skill to install repo skills into the global location. That is the other direction, and the skill installer already does it (for example `npx skills add <owner>/<repo> --all --global`).

## Step 1 — Inventory

### 1a. Find the locations

Find these locations before you run anything:

- **Repo:** the repo root, which holds `skills/<category>/<name>/` and `agents/`. Repo skills are nested by category, while global skills are flat. The script matches the two sides by folder name.
- **Global skills folder and global agents folder:** take them from the workspace config. If the config does not name them, use the tool's documented defaults. Common ones:

  | Tool | Skills | Agents |
  |---|---|---|
  | Claude Code | `~/.claude/skills/` | `~/.claude/agents/` |
  | Shared installer store (`npx skills`) | `~/.agents/skills/` (often the target of the links in the tool folder) | — |

  If the folders are still unknown, ask the user.
- **Installer lock file:** for example `~/.agents/.skill-lock.json`. It records which package each installed skill came from. Without it, every global-only skill shows as `unknown-new`.
- **Old repo names:** the lock file can record this repo under a former name, for example after the GitHub repo was renamed. Pass each old name with `--own`.

Run `git status` in the repo. If it shows uncommitted work, tell the user, so your merge does not get mixed into it.

### 1b. Run the inventory

```bash
python3 -I <skill-dir>/scripts/inventory.py --repo <repo> \
  --skills <global-skills> --agents <global-agents> \
  --lock <lock-file> [--own <owner>/<old-repo-name>]
```

The script compares every installed item with the repo item of the same name. It skips `evals/`, `__pycache__/` and `*.pyc`, and it writes nothing. It prints a skills table and an agents table, and folds 3 or more items from one package into a single row, for example `gstack* (56)`.

| Group | Meaning | Default action |
|---|---|---|
| `same` | No difference | Nothing |
| `stale-desc` | Only the `description` or `argument-hint` lines differ | Nothing. The repo text is newer. |
| `repo-ahead` | Only the repo has extra lines | Nothing |
| `review` | The global copy has other lines that are not in the repo | Check the history (1c) |
| `review-newer` | Same as `review`, and a global file is newer than the repo's last commit for that item | Check first. In-place edits are most likely here. |
| `own-new` | Only global. The lock file says it came from this repo. | Offer to restore it |
| `unknown-new` | Only global. No package records it. It may be the user's own work, or a plugin or tool install. | Ask the user |
| `third-party` | Only global. The lock file names another package. | Skip. Report the source. |
| `not-installed` | Only in the repo | Report only |

Treat the group as a suggestion. You make the final call in 1c.

### 1c. Check every review item against history

Check each global-only hunk against the repo's history (`git log -p --follow -- <repo-path>`) and against the item's `references/` files. The hunk is **stale**, and must never be put back, when the repo:

- rewrote it: new description, `author` and `tags` added, wording changed;
- moved it into a reference file;
- made it generic: company names, ticket keys, internal hosts or home paths replaced by placeholders;
- removed tool-specific syntax: slash commands, argument placeholders, hardcoded install paths;
- hardened it: pinned or inspected installers, safer commands.

The hunk is **new** only when it is missing from the repo now and also missing from the repo's history. A typical case is a whole new section, script or rule that was written in the installed copy.

Items with only a few global-only lines take a minute to check yourself. For many large `review` items, you can give each independent group to its own worker in parallel. The brief names the paths, the stale rules above, and the repo commits that renamed or moved content. It also tells the worker to edit only the repo copy and not to commit.

For `unknown-new` items, look for signs of origin before you ask the user: an author line, a license, a reference to a package's setup command, or a name family that matches an installed plugin. An agent that names one AI model or vendor is not tool-agnostic, so mark it as "needs a decision".

### 1d. Show the list and stop

Show the user:

- one skills table and one agents table, each giving the name, group and a one-line note;
- the review items that hold real new content, with a short summary of each new hunk;
- the `unknown-new` items, with what you found about their origin.

Ask which new items to add, and confirm the merges. Then stop. Never run Step 2 in the same turn as Step 1.

## Step 2 — Merge (only what the user confirmed)

- **Merge with the repo as the base.** Port only the new hunks. Keep the repo's description, `metadata` (`author`, `tags`) and "When to use" sections.
- **Adapt new items to repo conventions.**
  - Use the frontmatter format and lead the description with "Use when".
  - Add a one-paragraph `README.md`.
  - Add the item to its category `README.md` and to the project-structure tree in the workspace config.
  - Add new agents to `agents/`, with a line in the agents tree.
- **Remove private details.** Replace company names, ticket keys, internal hosts and absolute home paths with generic placeholders. Replace hardcoded install paths with `<skill-dir>/...` or with "wherever skills are installed".
- **Stay tool-agnostic.** Remove slash commands, argument placeholders and other tool-specific syntax.
- **Keep safety intact.** Never undo a hardening the repo already has. Keep every confirmation gate in a skill you copy.
- **Never edit the global copies.** Never copy `evals/`, `__pycache__/` or `*.pyc`.

## Step 3 — Verify and report

1. Run any demo or self-check that a merged script provides. At the least, syntax-check each changed script: `bash -n` for shell, `python3 -m py_compile` for Python. Remove the `__pycache__/` that `py_compile` creates.
2. Search the changed files for leftover private strings: home paths, company names, the global install path.
3. Run the inventory again. A merged item now shows as `repo-ahead` or `stale-desc`. Any `review` item that is left must be one you skipped on purpose.
4. Report each item: added, merged (one line per hunk), or skipped and why. List any unrelated bugs you noticed, but do not fix them.
5. Commit only when the user asks. Use the commit skill, with one commit per logical item, for example `feat(<skill>): ...`. Push only when the user asks.
6. If the user agrees, refresh the global copies from the repo so the two sides match again. Use the skill installer for installer-managed links. Copy by hand only for real folders that the user names.
