# Service manifest projection

Read at Step 3.3 of `SKILL.md` before projecting `service-manifest.md`; re-read the Self-verify
section during Step 4.

## Field sources

| Manifest field | Source |
|---|---|
| `repo.remote` / `repo.branch` | `git remote get-url origin` + current default branch (the one fact not already in system.md) |
| `publishes.api` | system.md's **API Surface** section, one entry per row |
| `publishes.events` | system.md's **Events → Outbound (produced)** table |
| `consumes` (events) | system.md's **Events → Inbound (consumed)** table |
| `consumes` (calls) | system.md's **External Dependencies** section — reference the target **by service name**, resolved from the system name / base-URL env var; mark `unknown` if it can't be inferred |
| `owned_domain` | system.md's **Key Domain Models** (condensed to one line) |
| `constraints` | system.md's **Key Invariants** + any auth/SLA/compliance facts already surfaced there |
| `docs.*` | fixed paths — `CONTEXT.md`, `system.md`, `.docs/indexing/graphify/LESSONS.md` |

## Steps

Steps:
1. Open [templates/service-manifest.md](../templates/service-manifest.md)
2. Copy the fields above straight out of the system.md just rendered — do not re-query tools or
   re-derive facts already captured there
3. **Exception — preserve hand-added `consumes` entries.** A dependency reached through a shared
   library or config (no direct HTTP client to grep) won't show up in system.md. If a prior
   manifest has such an entry, carry it forward; this is the one place manual authorship survives
   re-projection

## Maintenance

**Maintenance:** CONTEXT.md and system.md are the two authored/reconciled docs — they're what
drift over time and what Step 1's reconcile logic applies to. The manifest has no independent
drift: re-projecting it after any system.md change (same `codebase-indexing` `detect_changes`
signal that triggers a reconcile) keeps it correct by construction. If system.md hasn't changed,
skip re-projecting the manifest too.

## Self-verify (Step 4)

**service-manifest.md:**
- Frontmatter parses as valid YAML; `type: service-manifest`; `service` matches `CONTEXT.md` / `system.md`.
- `repo.remote` and `repo.branch` are filled (not placeholders).
- **Every `publishes` entry traces to a row in this run's system.md** (API Surface / Events) — no field invented independently of system.md.
- `consumes` entries are summaries + pointers — **no inlined schemas or source**; every `consumes[].service` names a target (or is explicitly `unknown`).
- Hand-added `consumes` entries from a prior manifest (Step 3.3's exception) survived the re-projection.
- `docs:` pointers resolve on disk (skip `lessons` if graphify was unavailable).
