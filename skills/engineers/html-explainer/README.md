# html-explainer

> One self-contained HTML page a reader can follow without opening the source.

---

## What it does

`html-explainer` writes or updates a styled, self-contained HTML page of one of two kinds:

- **Code explainer** — a PR, a feature, or a call flow, with an inline SVG behaviour-flow diagram
- **Report page** — a bug review, ticket status, run comparison, console output, or summary report

Every page follows the same page rules: result first, bullets instead of paragraphs, grouped facts, tables with a "How to read" note, collapsed boxes for detail, and one evidence shape per case.

The skill ships with:

- `assets/base.css` — the one shared style
- `templates/code-flow.html` and `templates/report.html` — page skeletons
- `scripts/svg_flow.py` — helpers that draw the flow diagram and state timeline
- `scripts/check_page.py` — checks a page against the rules and takes a headless Chrome screenshot
- `scripts/sync_css.py` — copies `base.css` into the templates after a style change

---

## When to use

- "Make an HTML page that explains this PR"
- "Explain how this code works, in HTML"
- "Add a section or tab to the report", or "this page has too much text"

Not for data charts alone, app UI design, or Mermaid diagrams in markdown (use `diagram-codeflow` for those).

---

## Install

```bash
npx skills add pdkproitf/skills@html-explainer
```

---

## Usage

**Claude Code:**
```
/html-explainer https://github.com/org/repo/pull/482
/html-explainer checkout flow template: code-flow out: tmp/checkout.html
```

**Other tools:**
```
@html-explainer [subject] [template: code-flow | report] [out: path]
```

The page checker needs Python 3; screenshots also need headless Chrome.
