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
- `scripts/svg_flow.py` — helpers that draw the inline SVG flow diagram and state timeline (`Svg`, `node`, `diamond`, `edge`, `label`, `num`, `legend`, `lane_header`, `fork`, `join`, `time_axis`, `preview_page`, `warns`). `python3 svg_flow.py /tmp/demo.html` builds a demo.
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
2. **Pick one real story.** Use real values from the code or tests (names, dates, ids). One story runs through the whole page.
3. **Run the examples.** Run the real functions to get every example output. Do not estimate counts or results by hand.
4. **Copy the template** to `out` and replace each `{{placeholder}}`. Delete a section that does not apply. Keep the section order.
   - Code explainer: write a small generator script in `/tmp/` that imports `svg_flow.py`, builds each diagram, and prints `warns`. Splice the SVG text into the page.
5. **Check the page:**

   ```bash
   python3 ~/.claude/skills/html-explainer/scripts/check_page.py <page.html> --shot /tmp/<name>.png
   ```

   - ERROR (exit 1): unbalanced tags, a repeated id, an `href="#…"` with no target, a `{{` left, a network call. Fix all.
   - WARN: no Summary box at the top, long text that must be bullets, a table with no "How to read" box or no column tooltips, a table with no rows. Fix it, or tell the user why it stays.
   - By hand: every count agrees in each place that shows it (summary, status, groups, tables). Every function box has `file:line`.
   - Look at the screenshot: no overflow, no label collision, the closed boxes are closed.
   - Each SVG diagram: the generator prints no width warnings. Widen the box or shorten the text until it prints none.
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
2. The idea — one line, before → after.
3. Call flow — an inline SVG behaviour-flow diagram (see **Flow diagrams**), plus a state timeline when a reader or API reads the state. Under them: closed detail boxes per stop and a closed "Where each box lives (file:line)" table.
4. Function reference — input → output, with an example from a run.
5. Walkthrough when it works.
6. Walkthrough when it goes wrong, with the cause.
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

**12. Style**
- Follow the reference page when the user names one.
- For charts, follow `dataviz`. For layout or accessibility questions, follow `ui-ux-pro-max`.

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
- A count line and a closed "How to read the diagrams" box go above the first diagram.
- One closed `details` box per stop that needs detail, each with its own id.
- A closed "Where each box lives (file:line)" box holds one table: Stop / Box / Function / file:line / What it does.
- That table has its own How to read box and a `th title` on each column.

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
