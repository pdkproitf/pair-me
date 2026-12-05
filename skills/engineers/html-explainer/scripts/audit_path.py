"""Audit the traced path of a code-flow diagram: what the code does that the diagram must draw.

Usage:

    python3 audit_path.py <src_root> <file::Func> [<file::Class.method> ...] [--inventory gen.py] [--all]

- <src_root>: the source folder (paths in the specs and in the inventory are relative to it).
- Each spec names one function on the traced path: "client/api/recall.py::MemoryRecall._recall".
- --inventory: a Python file that defines INVENTORY or *_INVENTORY lists of (kind, "file:line", what).
  A must-draw hit whose file:line is not in any inventory item is printed as UNCOVERED, exit 1.
  Inventory paths may be shorter than the spec path: "canon/service.py:121" matches
  "mgraph/companion/canon/service.py:121".
- --all: also print the review hits (every if and every await), not only their count.

Must-draw hits, one per line, from the function body (nested functions included):
  fork      asyncio.gather / create_task / TaskGroup / run_in_executor: lanes
  callback  a keyword argument on_*= or a lambda passed to a call: draw it where the callee calls it
  early     return None / [] / () / {} / "": a diamond, or a line in the box it ends
  failure   except, raise: a red branch, or the reason it changes nothing
  drop      continue: a red box when it drops a row
Review hits (decide per hit): if, await (a store, model or external call is amber).

It also prints CALLEES NOT TRACED: functions the traced bodies call that are defined once under
<src_root> and are not in the spec list. Read each one; add it to the list or say why it stays out.
"""
from __future__ import annotations

import ast
import pathlib
import runpy
import sys

FORK_CALLS = {"gather", "create_task", "TaskGroup", "run_in_executor", "ensure_future", "as_completed"}
MUST = ("fork", "callback", "early", "failure", "drop")


def _defs(root: pathlib.Path) -> dict[str, list[tuple[str, int]]]:
    """Every function name under root: [(relative path, line)]."""
    found: dict[str, list[tuple[str, int]]] = {}
    for path in root.rglob("*.py"):
        if "__pycache__" in path.parts or "tests" in path.parts:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found.setdefault(node.name, []).append((str(path.relative_to(root)), node.lineno))
    return found


def _find(root: pathlib.Path, spec: str) -> tuple[str, ast.AST]:
    rel, _, name = spec.partition("::")
    tree = ast.parse((root / rel).read_text(encoding="utf-8"))
    parts = name.split(".")
    scope: list[ast.AST] = tree.body
    node = None
    for part in parts:
        node = next((n for n in scope if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                     and n.name == part), None)
        if node is None:
            sys.exit(f"not found: {spec}")
        scope = node.body
    return rel, node


def _call_name(call: ast.Call) -> str | None:
    f = call.func
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None


def _empty(value: ast.AST | None) -> bool:
    if value is None:
        return True
    if isinstance(value, ast.Constant) and value.value in (None, "", 0, False):
        return True
    return isinstance(value, (ast.List, ast.Tuple, ast.Dict, ast.Set)) and not getattr(value, "elts", getattr(value, "keys", []))


def _parents(fn: ast.AST) -> dict[ast.AST, ast.AST]:
    return {child: node for node in ast.walk(fn) for child in ast.iter_child_nodes(node)}


def _anchors(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> tuple[int, ...]:
    """The node's line, then the lines of the if and except blocks around it, innermost first.
    An inventory item may name any of them: "if row is None: return" is one decision."""
    lines = [node.lineno]
    while node in parents:
        node = parents[node]
        if isinstance(node, (ast.If, ast.ExceptHandler)):
            lines.append(node.lineno)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            break
    return tuple(lines)


def _hits(rel: str, fn: ast.AST, src: list[str]) -> list[tuple[str, str, str, tuple[int, ...]]]:
    out = []
    parents = _parents(fn)
    current = None

    def add(kind: str, line: int) -> None:
        anchors = _anchors(current, parents) if kind in ("early", "drop", "failure") else (line,)
        out.append((kind, f"{rel}:{line}", src[line - 1].strip()[:90], anchors))

    cancel = _cancel_handlers(fn)
    for node in ast.walk(fn):
        current = node
        if any(node is h or _inside(node, h) for h in cancel):
            continue  # except CancelledError: raise passes a cancel on; nothing to draw
        if isinstance(node, ast.Call):
            name = _call_name(node)
            if name in FORK_CALLS:
                add("fork", node.lineno)
            for kw in node.keywords:
                # A sort or group key is local ordering, not work handed to another component.
                if kw.arg == "key":
                    continue
                if (kw.arg or "").startswith("on_") or isinstance(kw.value, ast.Lambda):
                    add("callback", kw.value.lineno)
            for arg in node.args:
                if isinstance(arg, ast.Lambda):
                    add("callback", arg.lineno)
        elif isinstance(node, ast.Return) and node is not fn and _empty(node.value):
            add("early", node.lineno)
        elif isinstance(node, ast.ExceptHandler):
            add("failure", node.lineno)
        elif isinstance(node, ast.Raise) and not _unreachable(node):
            add("failure", node.lineno)
        elif isinstance(node, ast.Continue):
            add("drop", node.lineno)
        elif isinstance(node, ast.If):
            add("if", node.lineno)
        elif isinstance(node, ast.Await):
            add("await", node.lineno)
    return sorted(set(out), key=lambda h: int(h[1].rsplit(":", 1)[1]))


def _cancel_handlers(fn: ast.AST) -> list[ast.ExceptHandler]:
    def names(t):
        if t is None:
            return []
        if isinstance(t, ast.Tuple):
            return [n for e in t.elts for n in names(e)]
        return [t.attr if isinstance(t, ast.Attribute) else getattr(t, "id", "")]
    return [h for h in ast.walk(fn) if isinstance(h, ast.ExceptHandler) and "CancelledError" in names(h.type)]


def _inside(node: ast.AST, parent: ast.AST) -> bool:
    return any(child is node for child in ast.walk(parent))


def _unreachable(node: ast.Raise) -> bool:
    """raise AssertionError(...): a guard the code never reaches, nothing to draw."""
    exc = node.exc.func if isinstance(node.exc, ast.Call) else node.exc
    return isinstance(exc, ast.Name) and exc.id == "AssertionError"


def _callees(fn: ast.AST) -> set[str]:
    return {name for node in ast.walk(fn) if isinstance(node, ast.Call) and (name := _call_name(node))}


def _inventory(path: str) -> set[str]:
    names = runpy.run_path(path)
    lines = set()
    for key, value in names.items():
        if key.endswith("INVENTORY") and isinstance(value, (list, tuple)):
            lines.update(item[1] for item in value)
    return lines


def _covered(where: str, anchors: tuple[int, ...], inventory: set[str]) -> bool:
    """Whether an inventory item names this line or one of its anchors (the if or except around it)."""
    path = where.rsplit(":", 1)[0]
    return any(f"{path}:{n}" == item or f"{path}:{n}".endswith("/" + item) for n in anchors for item in inventory)


def main(argv: list[str]) -> int:
    show_all = "--all" in argv
    argv = [a for a in argv if a != "--all"]
    inv_path = None
    if "--inventory" in argv:
        i = argv.index("--inventory")
        inv_path = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if len(argv) < 2:
        sys.exit(__doc__)
    root, specs = pathlib.Path(argv[0]), argv[1:]
    inventory = _inventory(inv_path) if inv_path else None
    traced = {spec.rsplit(".", 1)[-1].rsplit("::", 1)[-1] for spec in specs}
    defs = _defs(root)
    uncovered = 0
    called: set[str] = set()
    for spec in specs:
        rel, fn = _find(root, spec)
        src = (root / rel).read_text(encoding="utf-8").splitlines()
        hits = _hits(rel, fn, src)
        called |= _callees(fn)
        print(f"\n== {spec}  ({rel}:{fn.lineno})")
        review = 0
        for kind, where, text, anchors in hits:
            if kind not in MUST:
                review += 1
                if show_all:
                    print(f"   review   {where:55} {text}")
                continue
            mark = ""
            if inventory is not None and not _covered(where, anchors, inventory):
                mark, uncovered = "UNCOVERED ", uncovered + 1
            print(f"   {mark}{kind:9}{where:55} {text}")
        print(f"   ({review} review hits: if / await{'' if show_all else '; --all prints them'})")
    missing = sorted(name for name in called - traced
                     if len(defs.get(name, [])) == 1 and not name.startswith("__"))
    print("\nCALLEES NOT TRACED (defined once under the root; read each, then add it or say why not):")
    for name in missing:
        rel, line = defs[name][0]
        print(f"   {name:32} {rel}:{line}")
    if inventory is not None:
        print(f"\n{uncovered} must-draw hit(s) not in the inventory")
    return 1 if uncovered else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
