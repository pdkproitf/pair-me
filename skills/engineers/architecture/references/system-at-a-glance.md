# System at a Glance diagram (optional CONTEXT.md section)

Read from Step 3.1 of `SKILL.md` on every run, before deciding whether to offer, add, re-derive,
or skip the diagram; re-read the Self-verify section during Step 4 if the diagram is present.

## What it is

A single mermaid flowchart at the **bottom** of CONTEXT.md: components and their runtime as nodes,
transport and payload on the arrows (`HTTPS · /orders`, `AMQP · order.created`, `JDBC`). Topology
alone would just restate `system.md`'s Data Flow — topology *with* transport and tech is the one
view neither Data Flow nor Tech Stack gives on its own, which is the only reason this section
earns its lines.

## When to generate it

**Never generate it unprompted.** Decide which case applies:

| Situation | Action |
|---|---|
| Fresh generation | **Ask once**, after the four required sections are written. Offer it, describe what it adds in one line, and default to **no** — a repo that doesn't want it should get there by saying nothing. |
| Reconcile, diagram already present | Re-derive it from this run's facts. Don't ask — it's already opted in. |
| Reconcile, diagram absent | **Don't ask, don't add.** Its absence is a prior decision. Only add it if the user asks for it in this run. |
| User explicitly requested a diagram | Generate it; skip the ask. |

## How to render it

**Render it after Step 3.2**, appending to the CONTEXT.md already written, so every node and label
can be checked against the `system.md` just rendered. Like `service-manifest.md`, this is a
*projection*, not independent authorship: nodes trace to Architecture Map rows, File Index entries,
or External Dependencies systems; transports and versions trace to Tech Stack, External
Dependencies, or Events. Invent nothing here that isn't already recorded there.

Constraints live in the template's authoring rules — ≤12 nodes, ≤25 lines, component granularity
only (`Order Service`, never `OrderController`, since this file stays PM-readable).

## Self-verify (Step 4)

**CONTEXT.md's "System at a Glance" (only if present):**
- Section is **last** in the file; the mermaid block opens `flowchart` and is ≤25 lines with ≤12 nodes.
- **Every node traces to system.md** — an Architecture Map row, a File Index entry, or an External
  Dependencies system. Anything outside this repo is marked `(external)`.
- **Every arrow carries a transport**, and each transport/version appears in system.md's Tech Stack,
  External Dependencies, or Events. An unlabelled arrow means the section is duplicating Data Flow
  instead of adding to it — label it or cut it.
- **No class or method names** — component granularity only, same rule as the rest of this file.
- Nothing else in the layer references this section; if it can't be made to trace cleanly, **delete
  it rather than ship a diagram that disagrees with system.md.**
