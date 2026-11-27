---
name: central-workspace
description: "Bootstrap a project's AI workspace config and move hardcoded paths into it. Use when setting up a repo for AI tools, adding a new tool, or after major path changes."
metadata:
  phase: "orient"
  input: "optional — skill/file name (e.g. \"find-skills\", \"verify.md\") to check only that file; omit for full mode; pass \"validate\" for a read-only drift check"
  output: "{tool-config-path} (workspace.md) written, skill/command/agent files updated to config key references, auto-load file wired with governance directive"
  author: "pdkproitf"
  tags: "setup, workspace, configuration"
---

# central-workspace

## When to trigger

Use this skill when the user:
- asks to bootstrap or set up the AI workspace/config for this project
- wants hardcoded paths in skill/command/agent files replaced with config keys
- asks to onboard a new tool (Cursor, Copilot, Windsurf, etc.) to an existing skill setup
- another skill (e.g. `init`) needs to know whether an existing workspace file is current, without
  writing anything — invoke in **Validate mode**

## Modes

- **Full mode** (no argument) — bootstrap or reconcile `{tool-config-path}` for the whole project.
  Runs Steps 1–7, writes files, always asks for confirmation before any write.
- **Single-file mode** (a skill/file name given) — check and update just that file. Runs Steps
  1–4/6/7 scoped to it.
- **Validate mode** (argument `validate`) — read-only. Runs Step 1 and Step 2c only, reports drift,
  and returns without writing or prompting. This is what a caller like `init` should use to check
  an existing workspace file — it never escalates to full mode on its own; a drift report is
  information for the caller to relay to the user, not an instruction to auto-fix. `workspace.md`
  is typically git-tracked and shared across a team, so the decision to patch it belongs to the
  user, not to whichever skill happened to notice the drift first.

---

## Step 1 — Identify Current Tool

Read the system prompt — every tool injects its own identity (e.g. "You are Claude Code", "You are Cursor"). Name the tool from this alone.

Look up the tool in `references/tool-locations.md` to get its file locations, `{tool-config-path}`, and auto-load file. Carry `{tool-config-path}` through all steps.

Print: `Tool detected: {tool name}`

---

## Step 2 — Discover Files

If a skill/file name was provided, find and verify that file exists (match by name or path pattern). If not found, report error and stop.

Otherwise, list all skill, command, and agent files using the tool's locations from `references/tool-locations.md`.

Check if `{tool-config-path}` already exists — if so, note "config already present" and skip any keys it already defines.

**Validate mode stops here** — skip Step 3 onward, go straight to Step 2c then report.

---

## Step 2c — Detect drift against the schema

Compare the existing `{tool-config-path}` (if any) against **Reference: Config Schema Template**
in `references/config-schema-template.md` (read it now) — that template is the single source of truth for what a current workspace file should
contain. Do not let this list live anywhere else (e.g. duplicated into `init`); callers should
invoke this step via Validate mode rather than re-deriving the schema themselves.

Check three things:
- **Missing keys** — any key present in the schema's `## Paths` table but absent from the
  existing file's `## Paths` table (e.g. `system_context`, `service_manifest`,
  `docs_dictionary_file`).
- **Missing sections** — any `##` section the schema defines (e.g. `## Context Loading`) that the
  existing file lacks entirely.
- **Renamed keys still in use** — see **Renamed key — migration** in `references/path-key-map.md`
  (e.g. `docs_dictionary_dir`).

No workspace file at all is not drift — that's the absent case, handled by full mode's normal
bootstrap flow, not by this step.

**Validate mode report** (read-only, no prompt, no write):
```
central-workspace: validate.

Workspace file: {tool-config-path}  {present | absent}
Drift:          {none | one line per missing key/section/unmigrated key}
```

In full mode, feed this same drift list into Step 4's diff instead of re-deriving it.

---

## Step 3 — Extract Hardcoded Paths

Read every file from Step 2. Scan prose/instruction text only — skip bash code blocks and skip these directories: `lib/`, `test/`, `tests/`, `app/`, `assets/`, `node_modules/`, `.git/`

Look for:
- Backtick paths: `` `.docs/specs/` ``, `` `.docs/CONTEXT.md` ``
- Quoted paths: `".docs/specs/"`, `'.docs/'`
- Plain prose: "save to .docs/specs/", "read .docs/CONTEXT.md"

Build a deduplicated table mapping each path to its proposed config key (read `references/path-key-map.md` for the Path → Config Key map, the ignored directories, and the renamed-key migration rule). Unknown paths → ask the user to name the key in Step 4.

If a single file was specified and nothing is found, note: "No hardcoded paths found in {filename} — no updates needed" and stop here.

If no argument was given and nothing found → note "no paths extracted — will use defaults" and continue.

---

## Step 4 — Propose Changes

**If a single file was specified:**
- Show the extracted paths from that file only
- Show which config keys will replace the hardcoded paths
- Ask: `Update {filename} with config key references? [y/n]`
- Skip writing workspace.md — focus only on updating the single file

**If no argument was given (full mode):**
- Compose the full `{tool-config-path}` content:
  - **Paths**: Start with all keys from the schema template in `references/config-schema-template.md` (defaults). Override with any extracted paths from Step 3.
  - **All other sections**: standard defaults from the schema template
- Show the extraction summary and the full proposed file
- If `{tool-config-path}` already exists, show only the diff (new/changed keys). Do not overwrite keys already correctly defined.
- Ask: `Confirm? [y to proceed / n to cancel / e to edit paths]`

Stop and wait. Do not write any files before confirmation.

---

## Step 5 — Write workspace.md

**If a single file was specified:** Skip this step — only update the individual file.

**If full mode:** Write confirmed content to `{tool-config-path}`. Create the directory if needed.

If a legacy workspace file exists elsewhere, extract any content not already captured and append it under `## Project Notes`. Leave the old file in place until the user confirms migration.

---

## Step 5b — Seed the Context Dictionary

**If a single file was specified:** Skip this step.

The dictionary at `docs_dictionary_file` is the map agents read first. It has **two sections with
two writers** — this skill owns `## Core Context` (the role-gated layer, derived from the Paths
table above); the `document` skill owns `## Features` (the keyword-matched layer).

If `docs_dictionary_file` doesn't exist, create it with the skeleton below. If it exists, insert or
refresh **only** the `## Core Context` section — **never touch `## Features`**, and never delete
entries you didn't write.

```markdown
# Context Dictionary

The map of this project's documentation. Read this file first, then load only what the task
needs — see `# WORKSPACE` → Context Loading for tiers, reader roles, and rules.

## Core Context

Always-available docs, gated by reader role rather than keywords.

| File | Read by | When |
|---|---|---|
| `docs_context` | in-repo agent | session start — business orientation |
| `system_context` | in-repo agent | session start (engineering) — technical reference |
| `todo_file` | in-repo agent | session start — active work |
| `service_manifest` | orchestrator; dependent repos' agents | cross-repo aggregation / integration — **never** read by this repo's own agent |
| `docs_dir/indexing/graphify/LESSONS.md` | in-repo agent | architecture / pattern work (if graphify ran) |

## Features

<!-- Auto-generated by the `document` skill — one entry per feature. Do not hand-edit. -->
```

Resolve each `key` to its configured path when writing. Two cases both involve a missing file on
disk but call for opposite handling — judge by **applicability**, not by existence:

- **Structurally inapplicable — omit the row.** The target will never be generated because the
  situation doesn't call for it (e.g. `service_manifest` in a repo that will never be part of a
  multi-repo platform, or `LESSONS.md` when graphify is unavailable).
- **Not generated yet — keep the row, mark it pending.** The target is a normal, expected artifact
  that simply hasn't been produced yet (e.g. `system_context`/`service_manifest` before
  `architecture` has ever run). Keep the row and append "— pending, run `architecture`" in the
  "When" column instead of dropping it. Dropping it would force `architecture`'s own self-verify
  (which checks the dictionary's `## Core Context` rows point at what it wrote) to report the
  dictionary as stale after every single run, when re-adding the row is this skill's job, not
  something to detect-and-flag in a loop.

---

## Step 6 — Update Files

Replace hardcoded paths in **prose text** with config key references. Leave bash code blocks unchanged.

| Before | After |
|--------|-------|
| `"save to .docs/specs/"` | `"save to specs_dir"` |
| `"read .docs/CONTEXT.md"` | `"read docs_context"` |
| `"read .docs/system.md"` | `"read system_context"` |
| `` `docs_dictionary_dir` `` | `` `docs_dictionary_file` `` *(renamed key — see migration note in `references/path-key-map.md`)* |
| `"Read workspace.md first to load..."` | *(remove line — workspace loads via auto-load file)* |

**If a single file was specified:**
- Update only that file with replacements
- Report: `{filename}: {N} replacements made`
- Skip auto-load file update

**If full mode:**
- Replace hardcoded paths in every file from Step 2
- Report files updated and replacement count after each batch
- **Update the auto-load file for the detected tool.** Always use the `{tool-config-path}`
  resolved in Step 1 — never hardcode a literal path here, since it differs per tool:

  - **Claude Code** (`CLAUDE.md`): this tool supports `@path` markdown imports. Prepend an
    import line, then the governance directive on the next line — don't inline the file's
    content:
    ```
    @{tool-config-path}
    All tasks and skills operate under `# WORKSPACE`. Its rules and path keys are authoritative — skill-level defaults apply only when a key is not defined there.
    ```
  - **Cursor** (`.cursorrules`), **GitHub Copilot** (`.github/copilot-instructions.md`),
    **Windsurf** (`.windsurfrules`), **Cline** (`.clinerules`), **OpenAI Codex** (`AGENTS.md`):
    none of these support file imports, so prepend the **full content** of `{tool-config-path}`
    directly into the auto-load file, with a sync header:
    ```
    <!-- central-workspace: keep in sync with {tool-config-path} — re-run to update -->
    ```
  - Skip if already present, for any tool.

---

## Step 7 — Report

**If a single file was specified:**
```
central-workspace: single-file check complete.

File:            {filename}
Paths extracted: {key} → {path} ({N} occurrences) ...
Replacements:    {N}

Next step:
  Review {filename} — changes are ready to commit
```

**If full mode:**
```
central-workspace complete.

Tool:            {detected tool}
Files analyzed:  {N}
Paths extracted: {key} → {path} ({N} files, {N} occurrences) ...
Files updated:   {N} ({total} replacements)
Auto-load file:  {file}  {created|updated|skipped}
Dictionary:      {docs_dictionary_file}  {created|Core Context refreshed|unchanged}
Pending targets: {Core Context rows marked "pending" because their file doesn't exist yet | none}
Key migrations:  {docs_dictionary_dir → docs_dictionary_file | none}

Next steps:
  1. Review {tool-config-path} — fill in any {placeholder} values
  2. Commit the auto-load file ({tool-dir}/ is typically gitignored)
  3. Other developers: clone → run central-workspace → done
  4. Consider granting standing permission to create/edit {tool-config-path} (e.g. via Claude
     Code's `update-config` skill, if available) so future central-workspace runs don't need a
     per-write confirmation
```

---

## References

Detail that is not needed on every run lives under `references/`. Read each file at the step that names it:

- `references/tool-locations.md` — per-tool detection, skill/command/agent file locations, workspace path, and auto-load file. Read in Step 1 and Step 2.
- `references/path-key-map.md` — Path → Config Key map, the `docs_dictionary_dir` → `docs_dictionary_file` migration rule, and ignored directories. Read in Step 2c, Step 3, and Step 6.
- `references/config-schema-template.md` — the Config Schema Template, the single source of truth for a current `{tool-config-path}`. Read in Step 2c and Step 4.
