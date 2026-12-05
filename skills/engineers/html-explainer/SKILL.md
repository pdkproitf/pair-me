---
name: html-explainer
description: "Write or update a self-contained HTML page that explains code, a PR, or a report. Use when asked to explain a PR or code flow in HTML, or to build or edit a readable report page."
argument-hint: "[subject: PR url | branch | feature | report source] [template: code-flow | report] [out: tmp/{name}.html]"
metadata:
  phase: "document"
  input: "subject (PR url, branch, feature, or report source); optional template (code-flow | report) and output path"
  output: "one self-contained HTML file, checked against the page rules, plus its full path"
  dependencies: "python3; headless Chrome for screenshots; templates, assets and scripts bundled with this skill"
  author: "pdkproitf"
  tags: "documentation, html, explainer, report"
---

# HTML Explainer

Turn code, a PR, a run result or a review into one HTML page that a reader can follow without opening the source.
Every page follows the **Page rules** below. They come from real review feedback on generated pages.

## When to use

- "Make an HTML that explains this PR", "explain how this code works in HTML"
- "Update the html", "represent it in the html", "add a section / tab to the report", "too much text"
- Any request for a readable HTML page: a code explainer (a PR, a feature, a call flow drawn as an inline SVG behaviour-flow diagram) or a report page (bug review, ticket status, run compare, console or summary report)

Not for charts of data alone (use dataviz), UI design of an app (use ui-ux-pro-max), or Mermaid diagrams in markdown (use diagram-codeflow).

## Files

- `assets/base.css` — the one style. Do not edit it per page. Change it here, and every template follows.
- `templates/code-flow.html` — skeleton for a code or PR explainer.
- `templates/report.html` — skeleton for a report page: Summary, Status, Groups table, Cases with the evidence block.
- `scripts/sync_css.py` — copies `base.css` into every template. Run it after each `base.css` change.
- `scripts/check_page.py <page.html> [--shot out.png]` — checks the page rules and takes a headless Chrome screenshot.
- `scripts/page_kit.py` — helpers for the page generator: `ul` (list in a table cell), `badge`, `fl` (path that wraps), `table` (with How-to-read and column tooltips), `nav` (left menu), `page` (head + layout + menu + body). `python3 page_kit.py /tmp/demo.html` builds a demo page and checks it.
- `scripts/svg_flow.py` — helpers that draw the inline SVG flow diagram and state timeline (`Svg`, `node`, `diamond`, `edge`, `label`, `num`, `legend`, `lane_header`, `fork`, `join`, `time_axis`, `check_inventory`, `preview_page`, `warns`). `python3 svg_flow.py /tmp/demo.html` builds a demo.
- `scripts/audit_path.py <src_root> <file::Func> … [--inventory gen.py] [--all]` — lists what each traced function does that the diagram must draw (forks, callbacks, early returns, failures, drops), lists the callees not traced yet, and with `--inventory` prints every hit no `INVENTORY` item names (exit 1).
- A project can have its own template for one page type (for example `.claude/skills/ticket-workflow/templates/review-page.html`). The project template wins; these page rules still apply.

## Inputs

- **subject** — a PR, branch, feature or function. If it is not given, ask.
- **template** — [`code-flow`] for code, [`report`] for a review, status, compare, console or summary page. For another kind of page, reuse `base.css` classes and say which template is missing.
- **reference** — a page whose style the user names ("follow this style <file>"). Copy its layout and classes; do not invent a new style.
- **out** — [`tmp/{subject-slug}.html` in the project]. Create `tmp/` if it is missing.

## Steps

0. **New or existing file.**
   - Existing file (the user names it, or one already holds the subject): update it. Do not ask the file type. Do not create a second file.
   - Keep the content that is there. Change or remove a section only when the user asks, or when a rule below needs it (say so).
   - The page is rendered from a markdown file (same name, `.md`): update the `.md` first, then render the HTML again. Never let the two disagree.
   - New file: ask one question first, HTML or markdown, unless the user already said it.
1. **Read the code first.** Read the diff and only the source lines it points to. Note `file:line` for every function and the commit sha they were read at.
   - Code explainer: trace the request from its entry to its result, and list its stages (usually 3 to 5) with the owning function and `file:line`. The call flow is drawn from this list.
   - Code explainer: also take the inventory (see **Inventory before drawing**): every fork, decision, external call and caught failure on the path, changed or not.
   - Run `audit_path.py` on the entry function. Read every callee it lists under CALLEES NOT TRACED, add the ones on the path to the spec list, and run it again until the list holds only helpers you can name a reason to skip.
2. **Pick one real story.** Use real values from the code or tests (names, dates, ids). One story runs through the whole page.
3. **Run the examples.** Run the real functions to get every example output. Do not estimate counts or results by hand.
4. **Copy the template** to `out` and replace each `{{placeholder}}`. Delete a section that does not apply. Keep the section order.
   - Code explainer: write a small generator script in `/tmp/<slug>/gen_page.py` that imports `svg_flow.py` and `page_kit.py`, builds each diagram, and prints `warns`. Splice the SVG text into the page.
   - Edit the generator, never the HTML. Run it again after every change, so the page and the generator never disagree.
   - Run the real functions for every example in the generator and assert the numbers the text states (rank, count, score).
5. **Check the page:**

   ```bash
   python3 ~/.claude/skills/html-explainer/scripts/check_page.py <page.html> --shot /tmp/<name>.png
   ```

   - ERROR (exit 1): unbalanced tags, a repeated id, an `href="#…"` with no target, a `{{` left, a network call. Fix all.
   - WARN: no Summary box at the top, long text that must be bullets, a table cell with 2 or more facts that is not a list, a page with 4 or more sections and no left menu, a section missing from the menu, short ids (`c1`) that the Summary does not explain or no list defines, a badge with no word, a table with no "How to read" box or no column tooltips, a table with no rows. Fix it, or tell the user why it stays.
   - By hand: every count agrees in each place that shows it (summary, status, groups, tables). Every function box has `file:line`.
   - Look at the screenshot: no overflow, no label collision, the closed boxes are closed.
   - Each SVG diagram: the generator prints no width warnings. Widen the box or shorten the text until it prints none.
   - Each SVG diagram: `audit_path.py <src_root> <every traced function> --inventory <generator>` prints `0 must-draw hit(s) not in the inventory`. Add each UNCOVERED hit to the drawing and the inventory, or remove the function from the path and say why.
   - Each SVG diagram: `--shot` is only 1400x2200, so screenshot each diagram alone in a tall window and look at it:

     ```bash
     python3 ~/.claude/skills/html-explainer/scripts/svg_flow.py --preview /tmp/flow.svg /tmp/flow.html
     google-chrome --headless=new --no-sandbox --hide-scrollbars --window-size=1100,1700 --screenshot=/tmp/flow.png file:///tmp/flow.html
     ```

   - Check: arrows meet the boxes, labels do not cross a line or a box, every lane joins again.
6. **Report the full path** of the file (the `/home/...` path, and the `file://wsl.localhost/...` path when the user is on Windows). Say what was run and what was not.

## Section order (code-flow)

0. Title, source line, **Summary**, How to read this page (closed).
1. The problem in one story — what the user did, what is stored, what goes wrong.
   - When the story or the diagrams use short ids (`c1`), list every id right under the story: id, text, role (see rule 13).
2. The idea — one line, before → after.
3. Call flow — an inline SVG behaviour-flow diagram (see **Flow diagrams**), plus a state timeline when a reader or API reads the state. Under them: closed detail boxes per stop and a closed "Where each box lives (file:line)" table.
3b. Parts and variants (optional, when the subject has 2 or more variants: rankers, strategies, providers, modes). See **Parts and variants**.
4. Function reference — input → output, with an example from a run.
5. Walkthrough when it works.
6. Walkthrough when it goes wrong, with the cause.
6b. The same input under every variant (optional): one table, one row per variant, run on the same input.
7. Cost — how often it runs, and what each run costs.
8. Suggested alternative, when the page comes from a review.

## Section order (report)

1. Title, source line (run folder, ticket or spec, build, date), **Summary**.
2. How to read this page (closed).
3. Status: fact chips, progress steps, counts by status.
4. Groups: count line, How to read, one table (one row per group).
5. Cases, by group: group cards, then one closed box per case with the evidence block.
6. Runs at the end (run, why, result), only when the page holds re-runs.

## Page rules (every page)

**1. Result first**
- Put a **Summary** box (`.summary`) right below the title: the verdict, the key numbers, the next action.
- When the user gives the verdict words, use them as written.
- Order: Summary → status → groups → detail. Name it "Summary", not "Conclusion".

**2. Less text**
- Bullets, never paragraphs. One fact per bullet. A `**Label:** value` line can stay one line.
- Every description or explanation is a list, in a table cell too. A cell with 2 or more facts is `ul.cell` (`page_kit.ul`), one fact per item.
- Keep each section short. Remove a section that adds no fact the reader needs ("the summary is enough").
- Prefer a visual part (badge, chip, stepper, table, chart) to a sentence.

**3. Group the content**
- Put related items under a titled group. Start with a count line: "There are 5 bugs, grouped into 3 main groups."
- Group titles are headings (`h2` / `h3`), larger than the body text.
- Small fact groups go side by side as cards (`.grps` / `.grp`). Short facts go in chips (`.facts`).

**4. Tables for items with the same fields**
- Use one table for a list of items with the same fields (bugs and status, root causes, failed cases, runs).
- One table per subject. Do not repeat the same rows in a second table or list.

**5. Explain how to read**
- Each page and each table has a **How to read** box (`details.howto`), closed by default, 2–4 bullets.
- Each column header has a tooltip (`th title="…"`) that says what the column holds.
- Each number says its base and its formula: "177 / 223 (79%)", "50 (10) = median (p95)". A difference says what it means: "+1.4 points = 3 more correct answers".
- Explain a term the first time it appears.

**6. Hide the long detail**
- Keep the top of the page short. Put detail in closed boxes (`details`): each ticket, each case, each step.
- Use one id per box, so a link can open it.

**7. One evidence shape per case**
- Every case uses the evidence block (`dl.ev`): **Said** / **Asked** / **Reply** / **Recall** / **Judge**.
- Under it: **Cause** (`file:line` or hypothesis) and **Fix**, one line each.

**8. Results stay inside each item**
- Verification, status, actions and re-runs go inside the item they are about (the bug, the case).
- Do not add a separate global section that repeats them. A short list of runs at the end is allowed: run, why, result.

**9. Show where we are**
- Show progress as steps with a state: done / now / not started (`ol.steps` or a stepper).
- Each step shows its title and status, and opens for detail.
- Show the counts by status in each panel (Fixed 3 · Not tested 2), not as a sentence.

**10. Numbers are correct**
- Take each number from one source. Check that it agrees in every place that shows it.
- Say which run or runs a number comes from. A number from two runs says so.
- Do not show an empty table or a missing number. Say why the data is missing, or remove the table.

**11. Colour and badges carry meaning**
- Green = pass or fixed, red = fail or issue, amber = partial or open, grey = not tested, blue = info.
- A badge has a word too. Colour is never the only signal.
- Amber also marks the external or model call; red also marks a claim or row that is dropped.

**12. Style**
- Follow the reference page when the user names one.
- For charts, follow `dataviz`. For layout or accessibility questions, follow `ui-ux-pro-max`.

**13. Define before use**
- Every short id, code name or abbreviation is explained before the reader meets it, in the open (not in a closed box).
- The Summary has one bullet that says what the ids are: "Claim ids c1 … c6: 6 example claims, c2 is the answer (link to the list)".
- A list under the story gives each id: id, text, role. A table of scores does not replace it.
- Each diagram's How-to-read box has one key line with the same words.
- `check_page.py` warns when the Summary uses ids with no key, and when an id has no list item or row that starts with it.

**14. Mark the attribute that decides the choice**
- When variants differ by one fact the reader chooses on (needs a model, needs a flag, writes data, costs a call), mark it at every place the variant appears: Summary, overview table, section heading, diagram box, result table.
- Use a badge with a word, in two colours: blue `no X`, amber `needs X` (`page_kit.badge`). In a diagram use the box pill and a legend that says the words.
- Group the variants that need nothing first, and say "try these first".
- Say which part carries the fact: "only `CrossEncoderRanker` calls the model; no strategy calls it by itself".

**15. Left menu**
- A page with 4 or more `h2` sections has a sticky left menu (`nav.toc` in `div.layout`), so the reader can jump without scrolling back.
- One link per `h2`, and one nested link per variant `h3`. Every target has an id like `sec-<name>`. The Summary has `id="sec-summary"`.
- Menu text is short (1 to 3 words). Keyboard focus shows a ring. Each link is at least 32px high.
- Under 1000px the menu is a block above the page. No JavaScript.
- `check_page.py` warns when the menu is missing, or a section is not in it.

## Rules (code explainer)

- One term per concept. Explain a term the first time it appears.
- Every claim gets a concrete example: input, what happens now, what happens after.
- Colours carry meaning: blue = existing code, green = new, amber = store or external, red = wrong. Do not use them for decoration.
- One self-contained file. No external fonts, scripts or images.
- Do not put secrets, tokens or private data in the page.
- Write the file under the project; do not publish it. Ask first if the user wants to upload it.

## Flow diagrams (code explainer)

The call flow is a diagram, not text. Draw it as inline SVG with `scripts/svg_flow.py`.

**Flow diagram**
- One diagram shows the behaviour of one request, from the top down.
- Draw the whole request, from its entry to its result, even when the change touches only one stage. The reader then sees where the change sits.
- Draw unchanged or shared code at the same depth as changed code, coloured as existing code. Never collapse it into one box.
- A box whose text says "at once", "both", "2 searches" or "in parallel" must be lanes instead.
- One diagram covers one request. A second request (an admin job, then a user turn) gets its own diagram.

**Inventory before drawing**
- The traced path is every function the entry calls, down to a store or model call or a pure helper. Read each callee's body; never stop at a call because its box is "not drawn here".
- Before the first box, list these items from the code on the traced path:
  - every `asyncio.gather`, `create_task` or thread pool: a fork with lanes
  - every `if` or early return (`return None`, `return []`) that changes which box runs next: a diamond
  - every `if` that changes a value inside one box: a line in that box, with its `file:line` in the tooltip
  - every store, model, embedder, vector index, cache or HTTP call: an amber box
  - every caught exception that ends the request or changes which box runs next, every fallback to another strategy, and every drop (a log, then `continue`): a red branch
  - every caught exception that only gives one box a fallback value (`except: return []`, "a plan from the user's words"): a line in that box that names the fallback, with the `except` line in the tooltip
  - every callback passed into a call (`on_plan=`, a hook, a `lambda`): see **Callbacks and shared values**
- Read each item's `file:line` from the source. Never write a line number from memory.
- Record each item in the generator as `INVENTORY = [(kind, "file:line", what)]`.
- Call `check_inventory(svg_text, INVENTORY, mid)` from `svg_flow.py` after `render()`: an item whose `file:line` is in no box tooltip is a warning, so `assert not warns` fails the build.
- After the first build, run `scripts/audit_path.py` on every traced function with `--inventory`. Every must-draw hit is an inventory item. An item may name the `if` or `except` line around a return, so one decision is one item.
- A box colour follows what the code calls, not what changed: a box that reads or writes a store is amber, even when the logic around the call changed.

**Callbacks and shared values**
- A callback runs inside the function it is passed to. Find the line where the callee calls it, and draw the callback's work starting there, inside the callee's boundary.
- Example: `turn_recall.run(on_plan=start_knowledge)` means the planner runs inside `run`. The companion task starts from inside it when the plan returns, not beside it.
- A value that 2 lanes use (one plan, one window, one embedding) is drawn once, where it is made. The fork comes after it, and its label names the value ("the same RecallPlan to both").
- Every "A before B" in the diagram cites the line where A is awaited before B starts. An order that comes only from a function name is a guess.

**Stages (boundaries)**
- Group the boxes by stage: one dashed boundary per stage (`group`). A request usually has 3 to 5 stages (for example strategy, search, rerank, order).
- The tab names the stage, how often it runs and the code that owns it: "SEARCH · one pass · RecallPipeline.search". The tooltip gives the owning function and `file:line`.
- Group by stage, not by function: a stage is a step a reader would name, and it may hold boxes from several files.
- A boundary holds boxes that run one after another. Work that runs at the same time goes in lanes inside a boundary, never in separate boundaries.
- Every boundary holds at least 1 numbered stop. The stop numbers run across the boundaries, in time order.
- An arrow that crosses a boundary may carry a label that says what crosses it ("rows and label back to the pipeline").
- Leave 30 px or more between two boundaries. Start the first one below the legend: `top = legend(S, groups=True)` returns that y and adds the "boundary: one stage" key.
- A small flow (fewer than 5 stops, one stage) needs no boundary.

**Shapes**
- Numbered circles (`n=` on `node`, or `num`) mark the stops, in time order.
- A decision is a diamond.
- Every arrow out of a diamond has a label with the answer ("yes: drain at once", "no").
- Work that runs at the same time goes in side-by-side lanes, each under a dark lane header (`lane_header`).
- Lanes start at a fork with a label that says how the lanes run ("same time · asyncio.gather · no lock") (`fork`).
- Lanes end at a join dot (`join`).
- Never draw sequential steps as lanes.
- Never draw a read path as a lane beside a write path.
- The read side goes in the state timeline, not in the flow.
- A gap or bug is a red box that branches off the decision where it happens, with a red arrow.
- A gap that is only a hypothesis has a dashed red border (`dash=True`).
- A loop is an arrow that returns to an earlier box, with a label ("yes: next batch").
- Colours: blue = existing code, amber = store, LLM or external, red = gap where it goes wrong, green = result or new, grey = user input or a neutral question.
- The legend sits inside the SVG, top-left, with the line "hover a box: function and file:line" (`legend`).
- Keep the text in a box short: a title and at most 3 short lines.
- The attribute that decides the choice (rule 14) is a pill in the box (`("p", "needs model · TEI")`), and the legend names the colours with the same words (`legend(S, items=[("store", "needs model"), ("old", "no model")])`).
- A box that drops claims or rows is red and says which ones and why.
- One diagram per variant. Run the real class on the same example for every diagram, and print its numbers in the boxes.
- The detail goes in the closed boxes below the diagram.

**State timeline (read side)**
- Draw it as a second diagram, only when a reader or API reads the state (for example, what /recall sees).
- Columns are the states in time order, under a "time" arrow (`time_axis`).
- Rows are what each part looks like in that state.
- The last row is what the reader does, coloured by behaviour.
- A failure branches off the state where it happens, in red.

**Interaction and markup**
- Each box has an SVG `<title>` tooltip with the function and `file:line`.
- CSS hover makes the border thicker.
- No JavaScript, no external fonts, scripts or images.
- No `xmlns` attribute: `check_page.py` reads the URL as a network call.
- Give each SVG on the page its own `mid`, so the arrow marker ids do not repeat.
- Style the SVG only with the page CSS variables (`--old`, `--store`, `--bad`, `--new`, `--box`, `--line`, `--fg`, `--bg`, `--muted`, `--sans`, `--mono` and the `-line` / `-fg` variants), so dark mode works.
- The SVG has `role="img"`, an `aria-label`, and `style="width:100%;min-width:760px;height:auto;display:block"`.
- Wrap each SVG in `<div class="table-wrap">`, so a narrow screen scrolls it sideways.

**Under the diagrams**
- A count line and a closed "How to read the diagrams" box go above the first diagram. The count line names the stops and the stages: "A recall pass runs 9 stops, grouped into 4 stages".
- When the diagram has boundaries, the How to read box has one bullet for them: "A dashed boundary is one stage. Its tab names the stage and the code that runs it."
- One closed `details` box per stop that needs detail, each with its own id.
- A closed "Where each box lives (file:line)" box holds one table: Stop / Stage / Box / Function / file:line / What it does. Drop the Stage column when the diagram has no boundary.
- That table has its own How to read box and a `th title` on each column.

## Parts and variants (code explainer, optional)

Use it when the subject is a family of 2 or more variants (rankers, strategies, providers, modes). The template has the blocks.

- Count line first: "There are N variants. K need X; N-K do not."
- One overview table, one row per variant: name, the badge for the deciding fact (rule 14), where it lives (`file:line`), what it does as a `ul.cell`.
- When variants nest or combine (strategies built from rankers), add a second table: which names are built on which variant, split by the deciding fact.
- One `h3` per variant with its badge, 2 to 4 bullets with real values from a run, and its own diagram.
- Every diagram runs the real class on the same example, so the numbers agree across the page.
- Close with "The same input under every variant": one row per variant, the order it serves, and where the answer sits (green in, amber cut, red missing).
- Put each variant `h3` in the left menu under its section.

## Class reference (`base.css`)

| Class | Use |
|---|---|
| `.step.old / .new / .store` | A function or component box for a small inline sequence. Not for the call flow (use the SVG diagram). Inside: `.fn`, `.where`, `p` |
| `.parallel` + `.lane-title` | Side-by-side jobs in a small inline sequence; one column below 800px. Not for the call flow |
| `.arrow` | Text between boxes (`↓`) in a small inline sequence. Not for the call flow |
| `.ex`, `.ex.good`, `.ex.bad` | Callout: story, works, goes wrong |
| `ol.trace` | Numbered trace inside a callout |
| `.tag.new / .old / .store` | Small label next to a function name |
| `.legend` + `.l-old / .l-new / .l-store` | Colour key |
| `.table-wrap > table` | Scrolling table with `thead` and `tbody`; `th title="…"` for the column tooltip |
| `.summary` | Result box below the title (first child `<b>Summary</b>`, then a `ul`) |
| `details.howto` + `.body` | "How to read" box, closed by default |
| `details` + `.body` | Closed box for one item (ticket, case, step) |
| `.grps > .grp` + `.grp-t` | Fact groups side by side |
| `ul.facts > li.fact` + `b` | Fact chips: `<b>Label</b>value` |
| `.bd.ok / .bad / .warn / .info / .none` | Status badge |
| `.cnt` | Count next to a box title |
| `dl.ev` (`.good`) | Evidence block: `dt` Said / Asked / Reply / Recall / Judge, `dd` value |
| `ol.steps > li.done / .now` | Progress steps |
| `p.count` | Count line above a group: "There are N …, grouped into M groups." |
| `div.layout > nav.toc + main` | Page with the sticky left menu. `nav.toc` has `p.toc-t` and a `ul` of links; a nested `ul` holds the variant links |
| `ul.cell` | List inside a table cell: one fact per item |
