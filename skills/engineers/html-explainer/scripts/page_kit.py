"""Helpers for the page-specific generator script of an html-explainer page.

Usage (the generator lives in /tmp/<slug>/gen_page.py; edit the generator, never the HTML):

    import os, sys; sys.path.insert(0, os.path.expanduser("~/.claude/skills/html-explainer/scripts"))
    from page_kit import e, ul, badge, fl, table, nav, page

    body = f'''<h1>…</h1>
    <div class="summary" id="sec-summary"><b>Summary</b>…</div>
    <h2 id="sec-problem">The problem</h2> …'''
    toc = [("sec-summary", "Summary", []), ("sec-problem", "The problem", []),
           ("sec-parts", "Parts", [("sec-cascade", "Cascade")])]
    pathlib.Path(out).write_text(page("Title", body, toc), encoding="utf-8")

- ul(*items)            a list for a table cell that holds 2 or more facts (class "cell")
- badge(kind, text)     a status pill: kind is ok / bad / warn / info / none. The text always says the meaning
- fl(path, line)        a <code>path:line</code> that wraps at "/" so a table column does not overflow
- table(heads, rows, howto, nowrap=())   a table with a "How to read" box and a tooltip on each column
- nav(toc, body)        the left menu; asserts every target id exists in body
- page(title, body, toc=None)   head from templates/code-flow.html + layout + menu + body

Run `python3 page_kit.py /tmp/demo.html` to build a small page and check it with check_page.py.
"""
import html
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BADGES = ("ok", "bad", "warn", "info", "none")


def e(s):
    return html.escape(str(s), quote=True)


def ul(*items):
    """A list inside a table cell. Items are HTML."""
    return '<ul class="cell">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def badge(kind, text):
    assert kind in BADGES, kind
    return f'<span class="bd {kind}">{e(text)}</span>'


def fl(path, line):
    return f"<code>{e(path).replace('/', '/<wbr>')}:{line}</code>"


def table(heads, rows, howto, nowrap=()):
    """heads: [(title, tooltip)]. rows: lists of cell HTML. howto: list of HTML bullets (2 to 4)."""
    assert all(len(r) == len(heads) for r in rows), "a row has a different number of cells than heads"
    th = "".join(f'<th title="{e(t)}">{e(h)}</th>' for h, t in heads)

    def cell(i, c):
        return f'<td style="white-space:nowrap">{c}</td>' if i in nowrap else f"<td>{c}</td>"

    trs = "\n".join("<tr>" + "".join(cell(i, c) for i, c in enumerate(r)) + "</tr>" for r in rows)
    how = "".join(f"<li>{h}</li>" for h in howto)
    return (f'<details class="howto"><summary>How to read this table</summary><div class="body"><ul>{how}</ul></div></details>\n'
            f'<div class="table-wrap">\n<table>\n<thead><tr>{th}</tr></thead>\n<tbody>\n{trs}\n</tbody>\n</table>\n</div>')


def nav(toc, body):
    """toc: [(id, text, [(sub_id, sub_text)])]. Every id must exist in body."""
    out = []
    for sid, text, subs in toc:
        for target in [sid] + [s[0] for s in subs]:
            assert f'id="{target}"' in body, f"menu link #{target} has no target in the page"
        inner = "".join(f'<li><a href="#{a}">{e(t)}</a></li>' for a, t in subs)
        out.append(f'<li><a href="#{sid}">{e(text)}</a>{f"<ul>{inner}</ul>" if subs else ""}</li>')
    return ('<nav class="toc" aria-label="Page sections">\n<p class="toc-t">On this page</p>\n<ul>\n'
            + "\n".join(out) + "\n</ul>\n</nav>\n")


def page(title, body, toc=None, template="code-flow.html"):
    """The whole page. toc=None gives a page without the left menu (fewer than 4 h2 sections)."""
    assert "{{" not in body, "a placeholder is left in the body"
    head = (ROOT / "templates" / template).read_text(encoding="utf-8").split("<body>")[0].replace("{{TITLE}}", e(title))
    if toc:
        return head + '<body>\n<div class="layout">\n' + nav(toc, body) + "<main>\n" + body + "</main>\n</div>\n</body>\n</html>\n"
    return head + "<body>\n<main>\n" + body + "</main>\n</body>\n</html>\n"


def demo(out):
    sys.path.insert(0, str(ROOT / "scripts"))
    from svg_flow import Svg, legend, node, warns

    S = Svg(960, 130, "Demo: a variant that needs the model", mid="demo")
    legend(S, items=[("store", "needs model"), ("old", "no model")])
    node(S, 330, 44, 300, 62, "store", [("t", "Score the pairs"), ("p", "needs model · TEI")], "CrossEncoderRanker.rank · rankers/cross_encoder.py:20")
    assert not warns, warns
    parts = table(
        [("Variant", "The variant name"), ("Needs model", "Whether it calls the model. The word and the colour say the same thing"),
         ("What it does", "One fact per bullet")],
        [[f"<code>HEURISTIC</code>", badge("info", "no model"), ul("Reads the graded relevance", "Keeps today's order")],
         [f"<code>HS_RERANK_1</code>", badge("warn", "needs model · TEI"), ul("Sends the best 4 pairs to the model", "Drops rows below the floor")]],
        ["Blue badge <b>no model</b>: no call. Amber badge <b>needs model · TEI</b>: one call per pass.", "The variants with no model come first: try them first."])
    body = f"""<h1>Demo page</h1>
<p class="sub">demo · branch <code>demo</code> · head <code>0000000</code></p>
<div class="summary" id="sec-summary"><b>Summary</b>
  <ul>
    <li>Claim ids <code>c1</code> … <code>c2</code>: 2 example claims, <code>c2</code> is the answer (<a href="#sec-entities">the list</a>).</li>
    <li>{badge("info", "no model")} <code>HEURISTIC</code>. {badge("warn", "needs model · TEI")} <code>HS_RERANK_1</code>.</li>
  </ul>
</div>
<h2 id="sec-problem">The problem</h2>
<p class="count" id="sec-entities">There are 2 claims, ids <code>c1</code> to <code>c2</code>.</p>
<ul>
  <li><code>c1</code> "Niko is a man" · filler</li>
  <li><code>c2</code> "Robert was born Min-jun" · the answer</li>
</ul>
<h2 id="sec-parts">Parts and variants</h2>
<p class="count">There are 2 variants. 1 needs the model; 1 does not.</p>
{parts}
<h3 id="sec-model">HS_RERANK_1 {badge("warn", "needs model · TEI")}</h3>
<ul><li>One diagram per variant.</li></ul>
<div class="table-wrap">{S.render()}</div>
<h2 id="sec-cost">Cost</h2>
<ul><li>One model call per pass.</li></ul>
<h2 id="sec-where">Where we are</h2>
<ul><li>Demo only.</li></ul>
"""
    toc = [("sec-summary", "Summary", []), ("sec-problem", "The problem", []),
           ("sec-parts", "Parts and variants", [("sec-model", "HS_RERANK_1")]), ("sec-cost", "Cost", []), ("sec-where", "Where we are", [])]
    pathlib.Path(out).write_text(page("Demo page", body, toc), encoding="utf-8")
    print(f"wrote {out}")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_page.py"), out], capture_output=True, text=True)
    print(r.stdout.strip())
    return r.returncode


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 page_kit.py <demo.html>")
    sys.exit(demo(sys.argv[1]))
