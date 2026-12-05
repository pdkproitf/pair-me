---
name: clean-worktree
description: "Use when asked to clean, prune or remove git worktrees, or to find which worktrees hold unpushed code. Audits every linked worktree, proposes one action each, and after confirmation copies docs, saves patches, pushes, removes and prunes."
metadata:
  phase: "maintenance"
  input: "optional keep list of worktree names; optional doc dirs (default .docs .claude)"
  output: "per-worktree proposal, then a report of what was copied, saved, pushed and removed"
  dependencies: "git, bash, bundled scripts/audit.sh"
  author: "pdkproitf"
  tags: "git, worktree, cleanup"
---

# Clean worktree

Two steps, always in this order:

1. **Audit and propose.** Read-only. Ends with a proposal and questions.
2. **Process.** Runs only what the user confirmed in step 1.

Never merge the two steps. Never run step 2 in the same turn as step 1.

## When to trigger

- The user asks to clean, prune or remove worktrees.
- The user asks which worktrees hold unpushed code or leftover files.
- `git worktree list` shows many entries and the user wants them reduced.

## Step 1 — Audit and propose

Run the bundled audit script (`scripts/audit.sh`, next to this file) from inside the repository:

```bash
bash <skill-dir>/scripts/audit.sh [--keep name1,name2] [--no-fetch] [--docs ".docs .claude"]
```

- It runs `git fetch --all --prune` first, so "unpushed" is measured against the current remotes. Pass `--no-fetch` only when the user forbids network calls.
- It treats the first entry of `git worktree list` as the main worktree. The main worktree can sit on any branch, not only the default branch.
- It never changes a file, branch or worktree.

### What the audit reports per worktree

- **branch / upstream** — `(detached <sha>)` for a detached HEAD, `upstream=none` for a branch without tracking.
- **unpushed** — commits that exist on no remote branch (`git rev-list HEAD --not --remotes`). This catches detached HEADs and branches without an upstream, which `@{u}..HEAD` misses.
  - The non-merge count separates real work from merge-only commits.
  - "every non-merge commit is already in origin/main" means the branch's work has shipped.
- **open operation** — `MERGE_HEAD`, `REBASE_HEAD`, `CHERRY_PICK_HEAD`, `rebase-merge`, `rebase-apply`, plus the conflict count.
- **modified tracked files** and **untracked files outside tmp/ and docs** — code that a removal would lose.
- **untracked tmp/ folder** — file count, size and top entries, so the user can judge whether it holds probes or results worth keeping.
- **doc lines** — untracked, ignored or modified files under the doc dirs, compared with the main worktree:
  - `doc COPY` — main lacks the file.
  - `doc NEWER` — the worktree copy is newer than main's (mtime), with the count of differing lines.
  - `doc OLDER` — main's copy is newer.
  - Identical files are not printed.
  - Local settings and secret-shaped files (`settings.local.json`, `*.env`, `*.key`, `*credentials*`, `*secret*`) are never listed.
- **tmp-html** — HTML pages under `tmp/` that are not app source copies (paths under `src/` or `static/` are skipped). `COPY` means main's `.docs` lacks a page with that name; `DIFF` means main has one with different content.
- **verdict** — the default action, described below.

### Verdicts

| Verdict | Meaning | Default action |
| --- | --- | --- |
| `PRUNE` | Folder is gone, only git metadata is left | `git worktree prune` |
| `KEEP` | The user asked to keep it | Nothing |
| `ASK` | A merge, rebase or cherry-pick is open | Ask the user: finish or abort. Never touch it yourself |
| `PUSH-FIRST` | Commits exist only in this worktree | Push (or `push -u` without upstream), then remove |
| `PATCH-THEN-FORCE` | Local code edits or untracked code files | Save a patch, then `remove --force` |
| `FORCE` | Only untracked `tmp/` or doc files block removal | Copy docs first, then `remove --force` |
| `REMOVE` | Nothing local; a plain `git worktree remove` succeeds | Remove |

`REMOVE` also covers a branch whose only unpushed commit is a merge and whose non-merge commits are all in the default branch. Dropping that merge loses nothing.

### Doc decisions

Apply these defaults and list each one in the proposal:

- `doc COPY` → copy the file into the main worktree at the same path.
- `doc NEWER` → copy the worktree copy over main's. If the file is a shared tracker (`TODO.md`, `system.md`, `doc_dictionary.md`, `CONTEXT.md`), do not overwrite. Save the worktree copy to `tmp/worktree-leftovers/<worktree>.<file>` and show the diff instead, because main may hold newer items that the worktree copy lacks.
- `doc OLDER` → keep main's copy. Save the worktree copy to `tmp/worktree-leftovers/` only if more than 50 lines differ, and tell the user to check it.
- `tmp-html COPY` → open the file's `<title>` and first heading. If it explains code, a feature or a report, propose copying it to `.docs/core/`. If it is app UI, a test fixture or a generated artefact, leave it.
- Never commit the copied docs unless the user asks. Repositories differ on whether `.docs/` is tracked.

### Proposal format

Group the worktrees by verdict, as bullets, with concrete names, counts and commit subjects:

```
## 1. Unpushed code
- `arango` (`feature/benchmark-arango`): 6 commits, including `fix(arango): back off with jitter`. Proposed: push.
## 2. Local changes
- `gold50` (detached): 9 modified files in ingest. Proposed: save patch, force remove.
## 3. Docs to move to main
- 13 specs missing in main: ...
## 4. Safe to remove
- ...
## Questions
- <one question per ASK verdict and per force removal batch>
```

End step 1 there. Wait for the user.

## Step 2 — Process

Run only what the user confirmed. The user's keep list overrides every verdict.

Order matters. Copy and save before anything can delete:

1. **Copy docs** into the main worktree, as decided in step 1. Use `cp --update=none` for `COPY` so an existing file is never overwritten by accident.
2. **Save local changes** into `tmp/worktree-leftovers/` in the main worktree:
   - `git -C <wt> diff HEAD --binary > tmp/worktree-leftovers/<name>.patch` for tracked edits (staged and unstaged).
   - `git -C <wt> ls-files -o --exclude-standard -z | grep -zv '^tmp/' | tar -C <wt> --null -T - -czf tmp/worktree-leftovers/<name>.untracked.tgz` for untracked code files. Skip when there are none.
   - Save `tmp/` folders the user wants to keep the same way.
   - Check that each patch file is non-empty before going on.
3. **Push** the confirmed branches: `git -C <wt> push`, or `git -C <wt> push -u origin <branch>` without upstream. Report the PR link that the remote prints.
4. **Remove** worktrees with a plain `git worktree remove <path>` first. Collect the ones that fail.
5. **Force remove** only the failures that the user confirmed by name: `git worktree remove --force <path>`. `--force` is destructive and needs per-instance confirmation. Ask again if the user did not name them.
6. **Prune**: `git worktree prune`.
7. **Re-run the audit** with `--no-fetch` and report what is left.

### Hard rules

- Never touch a worktree with an open merge, rebase or cherry-pick.
- Never discard edits with `git checkout -- .`, `git restore`, `git reset --hard` or `git clean`. Removal with `--force` after a saved patch is the only discard path.
- Never delete local branches. Removing a worktree keeps its branch, so the work stays reachable.
- Never remove the main worktree.
- Never force-push. Never rebase or amend to make a push work.
- Never copy or display secret-shaped files.
- Patches go to `tmp/worktree-leftovers/` in the main worktree, never into a worktree that is about to be removed.

## Final report

- Docs copied (names), docs saved for review (names and line counts).
- Patches and archives saved (paths).
- Branches pushed (with PR link if printed).
- Worktrees removed (count), worktrees left with their verdict and the reason.
