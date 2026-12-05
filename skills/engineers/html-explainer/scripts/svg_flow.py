"""Draw an inline SVG behaviour-flow diagram (or a state timeline) for an html-explainer page.

The SVG uses only the page CSS variables from assets/base.css, so dark mode works.
It has no xmlns attribute, no script and no external link, so check_page.py passes.

Usage, in a page-specific generator script:

    import os, sys; sys.path.insert(0, os.path.expanduser("~/.claude/skills/html-explainer/scripts"))
    from svg_flow import Svg, node, diamond, edge, label, legend, group, fork, join, lane_header, warns

    S = Svg(960, 600, "Behaviour flow of one request", mid="flow")   # mid: unique per SVG on the page
    top = legend(S, groups=True)              # groups=True: the diagram has stage boundaries
    group(S, 20, top, 920, 120, "LOAD", "once per request · handler.handle",
          "handler.handle · handler.py:12")      # one dashed boundary per stage
    node(S, 320, top + 30, 320, 56, "store", [("t", "Load the record"), ("p", "status: new")],
         "load_record · store/records.py:42", n=1)
    edge(S, [(480, top + 86), (480, top + 120)])
    ...
    svg_text = S.render()          # splice into <div class="table-wrap">…</div>
    print(warns or "no width warnings")

Shapes and classes:

- node(...) cls: "old" existing code (blue), "store" store / LLM / external (amber),
  "bad" gap where it goes wrong (red; dash=True for a hypothesis), "new" result or new code (green),
  "plain" user input or neutral question (grey).
- group(...): a dashed boundary around one stage of the request, with a tab
  "STAGE · how often · owning code". Draw it before the boxes it holds.
- Text lines: ("t", title), ("s", small text), ("m", mono note), ("p", mono pill badge).
- Every shape gets a <title> tooltip: give the function and file:line there.
- warns collects every text line that is wider than its box. Fix all of them before splicing.

Run this file to build a small demo:

    python3 svg_flow.py /tmp/svg-demo.html     # a page with base.css inlined, for a screenshot
    python3 svg_flow.py /tmp/svg-demo.svg      # the SVG alone

Preview SVG files you generated, in a page with base.css inlined:

    python3 svg_flow.py --preview /tmp/flow.svg [/tmp/timeline.svg] /tmp/flow.html
"""
import pathlib
from html import escape as e

LINE_H = {"t": 17, "s": 15, "m": 15}
CHAR_W = {"t": 7.4, "s": 6.0, "m": 6.6, "p": 6.6, "hdr": 7.1, "lbl": 6.8, "grpt": 7.0}
warns = []

CSS = """
  .n { stroke-width: 1.5; }
  .n.old { fill: var(--old); stroke: var(--old-line); }
  .n.store { fill: var(--store); stroke: var(--store-line); }
  .n.bad { fill: var(--bad); stroke: var(--bad-line); }
  .n.new { fill: var(--new); stroke: var(--new-line); }
  .n.plain { fill: var(--box); stroke: var(--line); }
  .n.dash { stroke-dasharray: 5 4; }
  g.node:hover .n { stroke-width: 3; }
  g.node { cursor: help; }
  .t { fill: var(--fg); font: 600 13px var(--sans); }
  .s { fill: var(--fg); font: 12px var(--sans); }
  .m { fill: var(--muted); font: 11px var(--mono); }
  .pill { fill: var(--bg); stroke: var(--muted); stroke-width: 1; }
  .pt { fill: var(--fg); font: 600 11px var(--mono); }
  .edge { stroke: var(--muted); stroke-width: 1.6; fill: none; }
  .edge.bad { stroke: var(--bad-line); }
  .ah { fill: var(--muted); } .ahb { fill: var(--bad-line); }
  .lbl { fill: var(--muted); font: 600 11px var(--mono); }
  .lbl.bad { fill: var(--bad-fg); }
  .hdr { fill: var(--fg); }
  .hdt { fill: var(--bg); font: 600 11px var(--mono); letter-spacing: .04em; }
  .num { fill: var(--fg); } .numt { fill: var(--bg); font: 700 12px var(--sans); }
  .grp { fill: none; stroke: var(--line); stroke-width: 1.4; stroke-dasharray: 7 5; }
  .grptab { fill: var(--bg); stroke: var(--line); stroke-width: 1.2; }
  .grpt { fill: var(--fg); font: 700 11px var(--mono); letter-spacing: .05em; }
  .grps { fill: var(--muted); font: 11px var(--mono); }
  g.grpg:hover .grp { stroke: var(--fg); }
"""


def text_w(style, s):
    """Estimated pixel width of one text line in the given style."""
    return len(s) * CHAR_W[style]


class Svg:
    """One diagram. mid must be unique per SVG on the page: it names the arrow markers."""

    def __init__(self, w, h, aria_label, mid):
        self.w, self.h, self.aria_label, self.mid = w, h, aria_label, str(mid)
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def render(self):
        m = self.mid
        arrow = 'viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"'
        defs = (f'<defs><marker id="ah{m}" {arrow}><path d="M0,0 L10,5 L0,10 z" class="ah"/></marker>'
                f'<marker id="ahb{m}" {arrow}><path d="M0,0 L10,5 L0,10 z" class="ahb"/></marker></defs>')
        return (f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{e(self.aria_label)}" '
                f'style="width:100%;min-width:760px;height:auto;display:block"><style>{CSS}</style>{defs}\n'
                + "\n".join(self.parts) + "\n</svg>")


def lines_block(svg, cx, y, h, lines, maxw):
    """Draw text lines centred at cx inside the band y..y+h. lines: [(style, text)], style t / s / m / p (pill)."""
    heights = [26 if st == "p" else LINE_H[st] for st, _ in lines]
    cy = y + (h - sum(heights)) / 2
    for (st, tx), lh in zip(lines, heights):
        if st == "p":
            w = text_w("p", tx) + 18
            if w > maxw:
                warns.append(f"{svg.mid}: pill too wide: {tx!r} {w:.0f} > {maxw:.0f}")
            svg.add(f'<rect class="pill" x="{cx - w / 2:.1f}" y="{cy + 3:.1f}" width="{w:.1f}" height="20" rx="10"/>')
            svg.add(f'<text class="pt" x="{cx}" y="{cy + 17:.1f}" text-anchor="middle">{e(tx)}</text>')
        else:
            if text_w(st, tx) > maxw:
                warns.append(f"{svg.mid}: text too wide: {tx!r} {text_w(st, tx):.0f} > {maxw:.0f}")
            svg.add(f'<text class="{st}" x="{cx}" y="{cy + lh * 0.78:.1f}" text-anchor="middle">{e(tx)}</text>')
        cy += lh


def num(svg, x, y, n):
    """Numbered circle: marks a stop of the flow, in time order."""
    svg.add(f'<circle class="num" cx="{x}" cy="{y}" r="11"/>'
            f'<text class="numt" x="{x}" y="{y + 4.2}" text-anchor="middle">{n}</text>')


def node(svg, x, y, w, h, cls, lines, tip, n=None, rx=10, dash=False):
    """Rounded box with a tooltip. n puts a numbered circle on the top-left corner. rx=22 for a start or end box."""
    d = " dash" if dash else ""
    svg.add(f'<g class="node"><title>{e(tip)}</title><rect class="n {cls}{d}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}"/>')
    lines_block(svg, x + w / 2, y, h, lines, w - 16)
    if n is not None:
        num(svg, x, y, n)
    svg.add("</g>")


def diamond(svg, cx, y, w, h, cls, lines, tip):
    """Decision. Top point at (cx, y); left and right points at y + h/2; bottom at y + h."""
    pts = f"{cx},{y} {cx + w / 2},{y + h / 2} {cx},{y + h} {cx - w / 2},{y + h / 2}"
    svg.add(f'<g class="node"><title>{e(tip)}</title><polygon class="n {cls}" points="{pts}"/>')
    lines_block(svg, cx, y, h, lines, w * 0.62)
    svg.add("</g>")


def edge(svg, pts, bad=False, arrow=True):
    """Polyline through pts [(x, y), …]. bad=True draws it red (the path into a gap)."""
    d = "M" + " L".join(f"{x},{y}" for x, y in pts)
    mk = f' marker-end="url(#ah{"b" if bad else ""}{svg.mid})"' if arrow else ""
    svg.add(f'<path class="edge{" bad" if bad else ""}" d="{d}"{mk}/>')


def label(svg, x, y, s, anchor="start", bad=False):
    """Arrow label: the answer of a decision ("yes: …", "no"), or how a fork or loop runs."""
    svg.add(f'<text class="lbl{" bad" if bad else ""}" x="{x}" y="{y}" text-anchor="{anchor}">{e(s)}</text>')


def legend(svg, x=14, y=12, items=None, hint="hover a box: function and file:line", groups=False):
    """Colour key, top-left. items: [(cls, text)]; the default is the four meaning colours.
    groups=True adds the "boundary: one stage" key, for a diagram drawn with group().
    Returns the y below the legend: start the first group() there or lower."""
    items = items or [("old", "existing code"), ("store", "store or LLM call"),
                      ("bad", "gap: where it goes wrong"), ("new", "result")]
    for i, (cls, txt) in enumerate(items):
        yy = y + i * 20
        svg.add(f'<rect class="n {cls}" x="{x}" y="{yy}" width="14" height="14" rx="3"/>'
                f'<text class="m" x="{x + 22}" y="{yy + 11}">{e(txt)}</text>')
    yy = y + len(items) * 20
    if hint:
        svg.add(f'<text class="m" x="{x}" y="{yy + 12}">{e(hint)}</text>')
        yy += 20
    if groups:
        svg.add(f'<rect class="grp" x="{x}" y="{yy + 2}" width="14" height="14" rx="3"/>'
                f'<text class="m" x="{x + 22}" y="{yy + 13}">boundary: one stage</text>')
        yy += 20
    return yy + 14


def group(svg, x, y, w, h, title, sub, tip):
    """Dashed boundary around the boxes of one stage, with a tab on its top edge.
    title: the stage name in capitals ("SEARCH"). sub: how often it runs and the code that
    owns it ("one pass · RecallPipeline.search"). tip: the owning function and file:line.
    Draw it before the boxes it holds, and leave 30 px or more between two groups."""
    tab_w = text_w("grpt", title) + text_w("m", " · " + sub) + 24
    if tab_w > w - 32:
        warns.append(f"{svg.mid}: group tab too wide: {title!r} {tab_w:.0f} > {w - 32:.0f}")
    svg.add(f'<g class="node grpg"><title>{e(tip)}</title>'
            f'<rect class="grp" x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/>'
            f'<rect class="grptab" x="{x + 16}" y="{y - 11}" width="{tab_w:.0f}" height="22" rx="6"/>'
            f'<text x="{x + 28}" y="{y + 4}"><tspan class="grpt">{e(title)}</tspan>'
            f'<tspan class="grps"> · {e(sub)}</tspan></text></g>')


def lane_header(svg, cx, y, w, text, tip=None, h=26):
    """Dark lane header centred at cx. Use it only for work that runs at the same time."""
    if text_w("hdr", text) > w - 12:
        warns.append(f"{svg.mid}: lane header too wide: {text!r} {text_w('hdr', text):.0f} > {w - 12:.0f}")
    body = (f'<rect class="hdr" x="{cx - w / 2}" y="{y}" width="{w}" height="{h}" rx="4"/>'
            f'<text class="hdt" x="{cx}" y="{y + h / 2 + 4}" text-anchor="middle">{e(text)}</text>')
    svg.add(f'<g class="node"><title>{e(tip)}</title>{body}</g>' if tip else body)


def fork(svg, cx, y_from, y_bar, lane_xs, y_to, how, n=None):
    """Split into lanes: a line from (cx, y_from) to a bar at y_bar, then an arrow down to y_to at each lane x.
    how says how the lanes run, e.g. "same time · asyncio.gather · no lock". n numbers the fork stop."""
    edge(svg, [(cx, y_from), (cx, y_bar)], arrow=False)
    edge(svg, [(min(lane_xs), y_bar), (max(lane_xs), y_bar)], arrow=False)
    for x in lane_xs:
        edge(svg, [(x, y_bar), (x, y_to)])
    if n is not None:
        num(svg, cx, y_bar, n)
    label(svg, cx + 20, y_bar - 7, how)


def join(svg, ends, y_bar, cx, y_to):
    """Join lanes again. ends: [(x, y_end)] or [(x, y_end, bad)]; each drops to the bar at y_bar.
    A dot at (cx, y_bar), then an arrow down to y_to."""
    xs = []
    for end in ends:
        x, y_end, bad = (*end, False)[:3]
        edge(svg, [(x, y_end), (x, y_bar)], bad=bad, arrow=False)
        xs.append(x)
    edge(svg, [(min(xs + [cx]), y_bar), (max(xs + [cx]), y_bar)], arrow=False)
    svg.add(f'<circle class="num" cx="{cx}" cy="{y_bar}" r="4"/>')
    edge(svg, [(cx, y_bar), (cx, y_to)])


def time_axis(svg, x0, x1, y=14, text="time"):
    """Arrow left to right above the state columns of a state timeline."""
    edge(svg, [(x0, y), (x1, y)])
    label(svg, x0, y - 6, text)


def check_inventory(svg_text, inventory, mid):
    """Warn for each inventory item whose file:line no box tooltip names.
    inventory: [(kind, "file:line", what)] — every fork, decision, store or model call and
    caught failure on the traced path (see audit_path.py). Call it after render()."""
    import re
    tips = " ".join(re.findall(r"<title>(.*?)</title>", svg_text, re.S))
    for kind, where, what in inventory:
        if where not in tips:
            warns.append(f"{mid}: inventory item not drawn: {kind} {where} ({what})")


def preview_page(svgs, out):
    """Write a page with base.css inlined around the SVG strings, for a tall headless Chrome screenshot."""
    css = (pathlib.Path(__file__).resolve().parent.parent / "assets" / "base.css").read_text(encoding="utf-8")
    body = "\n".join(f'<div class="table-wrap">{s}</div>' for s in svgs)
    pathlib.Path(out).write_text(
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>preview</title>'
        f"<style>\n{css}</style></head><body><main>\n{body}\n</main></body></html>\n", encoding="utf-8")


def demo():
    """Generic demo: 2 stages in group() boundaries, a decision with a red gap,
    2 lanes at the same time, a join, a result."""
    S = Svg(960, 760, "Demo behaviour flow: load a record, check it, score and count at the same time, reply", mid="demo")
    top = legend(S, groups=True)
    cx = 480
    node(S, 300, 14, 360, 44, "plain", [("t", "User: sends a request for record 42")], "The request body.", rx=22)
    edge(S, [(cx, 58), (cx, top + 30)])
    group(S, 20, top, 920, 210, "LOAD", "once per request · handler.handle", "handler.handle · handler.py:12")
    y = top + 30
    node(S, 320, y, 320, 62, "store", [("t", "Load the record (store)"), ("p", "status: new")],
         "load_record · store/records.py:42", n=1)
    edge(S, [(cx, y + 62), (cx, y + 92)])
    diamond(S, cx, y + 92, 300, 80, "plain", [("t", "Record found?")], "handler.py:30 (if record is None)")
    edge(S, [(630, y + 132), (680, y + 132)], bad=True)
    label(S, 640, y + 124, "no", bad=True)
    node(S, 680, y + 102, 250, 60, "bad", [("t", "Gap: no 404 for a missing"), ("s", "The handler returns 500.")],
         "handler.py:31 · hypothesis: the None check is missing", dash=True)
    edge(S, [(cx, y + 172), (cx, y + 214)], arrow=False)
    label(S, cx + 10, y + 190, "yes")
    g2 = top + 240
    group(S, 20, g2, 920, 330, "SCORE", "once per record · handler.score", "handler.score · handler.py:38")
    fork(S, cx, y + 214, g2 + 40, [220, 740], g2 + 60, "same time · asyncio.gather", n=2)
    lane_header(S, 220, g2 + 60, 300, "LANE A · SCORE (1 TASK)", "handler.py:40 (asyncio.gather)")
    lane_header(S, 740, g2 + 60, 300, "LANE B · COUNT (1 TASK)", "handler.py:40 (asyncio.gather)")
    edge(S, [(220, g2 + 86), (220, g2 + 106)])
    node(S, 80, g2 + 106, 280, 62, "store", [("t", "Score the record (LLM)"), ("m", "2 attempts, then score 0")],
         "score · scoring/llm.py:88")
    edge(S, [(740, g2 + 86), (740, g2 + 106)])
    node(S, 600, g2 + 106, 280, 62, "old", [("t", "Add 1 to the view counter"), ("p", "views: 7 → 8")],
         "bump_views · store/counters.py:17")
    join(S, [(220, g2 + 168), (740, g2 + 168)], g2 + 200, cx, g2 + 230)
    node(S, 320, g2 + 230, 320, 62, "old", [("t", "Build the reply"), ("m", "score + views")], "build_reply · handler.py:52", n=3)
    edge(S, [(cx, g2 + 292), (cx, g2 + 356)])
    node(S, 300, g2 + 356, 360, 44, "new", [("t", "Reply: score 0.82, views 8")], "The response body.", rx=22)
    S.h = g2 + 420
    return S.render()


if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    if len(args) >= 3 and args[0] == "--preview":
        preview_page([pathlib.Path(a).read_text(encoding="utf-8") for a in args[1:-1]], args[-1])
        print(f"wrote {args[-1]}")
        sys.exit(0)
    if len(args) != 1:
        sys.exit("usage: python3 svg_flow.py <out.svg | out.html>\n"
                 "       python3 svg_flow.py --preview <in.svg> [<in2.svg> …] <out.html>")
    out = args[0]
    svg_text = demo()
    if out.endswith(".html"):
        preview_page([svg_text], out)
    else:
        pathlib.Path(out).write_text(svg_text, encoding="utf-8")
    print(f"wrote {out}")
    print("width warnings:", *warns, sep="\n  ") if warns else print("no width warnings")
