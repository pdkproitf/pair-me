# Legacy layer migration

Read from Step 1 of `SKILL.md` when the layer-state check finds a legacy layer.

- **Legacy directory layer** (`.context/business.md` + `.context/system.md`, or the older `.context/business.md` + `interface.md` + `implementation.md`): migrate — write the merged content to the current `docs_context` file and its sibling `system.md`, then delete the old `.context/` directory. Report the migration explicitly.
- **Legacy monolithic file** (an existing `.docs/CONTEXT.md` or `.docs/ARCHITECTURE.md` with everything in one file, no companion `system.md`): migrate — split its content into the business sections (→ `docs_context`) and technical/interface sections (→ new `system.md`), per each template. Report the migration explicitly.
