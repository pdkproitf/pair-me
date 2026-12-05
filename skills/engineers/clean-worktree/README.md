# clean-worktree

> Clean up linked git worktrees safely — audit first, act only after confirmation.

`clean-worktree` runs in two strict steps. Step 1 is a read-only audit (via the bundled `scripts/audit.sh`) that checks every linked worktree for unpushed commits, open merges or rebases, local edits, untracked `tmp/` folders and doc files the main worktree lacks, then proposes one verdict per worktree (`PRUNE`, `KEEP`, `ASK`, `PUSH-FIRST`, `PATCH-THEN-FORCE`, `FORCE`, `REMOVE`). Step 2 runs only what the user confirmed: copy docs to main, save patches to `tmp/worktree-leftovers/`, push, remove, prune. It never deletes unpushed work, never force-pushes, never deletes branches, and needs per-worktree confirmation for any `--force` removal. The `worktree-auditor` agent can run step 1 in the background.

```bash
npx skills add pdkproitf/skills@clean-worktree
```
