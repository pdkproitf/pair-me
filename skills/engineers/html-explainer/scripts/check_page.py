"""Check one HTML page against the html-explainer page rules.

Usage: python3 check_page.py <page.html> [--shot <out.png>]

ERROR lines (exit 1): broken structure. WARN lines: a page rule is not met; fix it or say why.
"""
import html.parser, pathlib, re, shutil, subprocess, sys

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Tags(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.errors = [], []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
        else:
            self.errors.append(f"line {self.getpos()[0]}: </{tag}> does not close <{self.stack[-1][0] if self.stack else '-'}>")


def text_of(fragment):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment)).strip()


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    page = pathlib.Path(args[0])
    t = page.read_text(encoding="utf-8")
    body = re.sub(r"<(style|script)\b.*?</\1>", "", t, flags=re.S)
    errors, warns = [], []

    p = Tags(); p.feed(t)
    errors += p.errors + [f"line {n}: <{tag}> is not closed" for tag, n in p.stack]
    ids = re.findall(r'\bid="([^"]+)"', t)
    errors += [f'id "{i}" repeats' for i in sorted({i for i in ids if ids.count(i) > 1})]
    errors += [f'href="#{h}" has no target' for h in sorted(set(re.findall(r'href="#([^"]+)"', t)) - set(ids))]
    if "{{" in t:
        errors.append(f"{t.count('{{')} placeholder(s) left ({{{{)")
    if re.search(r'<(script|img|link|iframe)\b[^>]*\b(src|href)="https?:', t, re.I) or re.search(r"@import|url\(\s*['\"]?https?:", t):
        errors.append("network call: an external script, image, style or font")

    first_h2 = body.find("<h2")
    if 'class="summary' not in body[: first_h2 if first_h2 > 0 else len(body)]:
        warns.append("no Summary box above the first section (result first)")

    for m in re.finditer(r"<(p|li|dd|td)\b[^>]*>(.*?)</\1>", body, re.S):
        txt = text_of(m.group(2))
        sentences = len(re.findall(r"[.!?](\s|$)", txt))
        if len(txt.split()) > 60 or sentences > 2:
            warns.append(f"long text in <{m.group(1)}> ({len(txt.split())} words): \"{txt[:70]}...\" — split into bullets")

    prev = 0
    for m in re.finditer(r"<table\b.*?</table>", body, re.S):
        table = m.group(0)
        head = re.search(r"<th(?=[\s>])", table)
        before = body[prev:m.start()]
        cut = max(before.rfind("<h2"), before.rfind("<h3"), before.rfind("<details"))
        has_howto = 'class="howto' in before[cut:] if cut >= 0 else 'class="howto' in before
        name = text_of(re.search(r"<tr\b.*?</tr>", table, re.S).group(0))[:50] if "<tr" in table else "?"
        untitled = bool(head and re.search(r"<th(?=[\s>])(?![^>]*title=)[^>]*>", table))
        if not has_howto or untitled:
            miss = [x for x, bad in (('a "How to read" box', not has_howto), ("a tooltip (title=) on each column", untitled)) if bad]
            warns.append(f'table "{name}": add {" and ".join(miss)}')
        rows = re.findall(r"<tr\b", re.search(r"<tbody\b.*?</tbody>", table, re.S).group(0)) if "<tbody" in table else []
        if "<tbody" in table and not rows:
            warns.append(f'table "{name}": no data rows — remove it or say why the data is missing')
        prev = m.end()

    for line in errors:
        print("ERROR", line)
    for line in warns:
        print("WARN ", line)
    print(f"{page.name}: {len(errors)} error(s), {len(warns)} warning(s)")

    if "--shot" in args:
        out = args[args.index("--shot") + 1]
        chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
        if not chrome:
            print("WARN  no headless Chrome found; take the screenshot by hand")
        else:
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1400,2200",
                            f"--screenshot={out}", page.resolve().as_uri()], capture_output=True, timeout=60)
            print(f"screenshot: {out}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
