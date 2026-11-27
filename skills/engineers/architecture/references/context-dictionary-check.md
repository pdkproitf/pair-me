# Context dictionary consistency check

Read during Step 4 of `SKILL.md` when `docs_dictionary_file` exists.

**Context dictionary consistency (flag only, don't edit):**
- If `docs_dictionary_file` exists, check its `## Core Context` rows still point at the artifacts
  this run actually wrote (`docs_context`, `system_context`, `service_manifest`). That section is
  owned by `central-workspace` — **never edit it here.** If a row is missing, stale, or points at a
  path this run didn't produce, report it under `Context dictionary may be stale:` and recommend
  re-running `central-workspace`.
