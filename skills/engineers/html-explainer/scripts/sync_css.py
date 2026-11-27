"""Copy assets/base.css into the <style> block of every template, so each template stays self-contained."""
import pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
css = (root / "assets" / "base.css").read_text(encoding="utf-8")
for tpl in sorted((root / "templates").glob("*.html")):
    text = tpl.read_text(encoding="utf-8")
    new, n = re.subn(r"(<style>\n).*?(</style>)", lambda m: m.group(1) + css + m.group(2), text, count=1, flags=re.S)
    if n != 1:
        sys.exit(f"{tpl.name}: no <style> block")
    if new != text:
        tpl.write_text(new, encoding="utf-8")
    print(f"{tpl.name}: css in sync")
