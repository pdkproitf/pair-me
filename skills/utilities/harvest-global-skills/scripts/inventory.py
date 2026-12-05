#!/usr/bin/env python3
"""Compare installed (global) skills and agents with a skills repository.

Read-only. Prints two markdown tables (skills, agents) with a suggested group
for every item, so the caller can review before merging anything.

Usage:
  python3 -I inventory.py --repo <repo-dir> --skills <global-skills-dir>
                          [--agents <global-agents-dir>] [--lock <lock-file>]
                          [--own <owner/name> ...]

  --repo    skills repository root (contains skills/<category>/<name>/ and agents/)
  --skills  folder the AI tool loads global skills from
  --agents  folder the AI tool loads global agents from (optional)
  --lock    skill installer lock file mapping skill -> source package (optional)
  --own     extra source names that count as this repo (e.g. an old repo name)

Groups printed (suggestions, not verdicts):
  same            no difference
  stale-desc      global differs only in description / argument-hint lines
  review          global has other content not in the repo; check history
  review-newer    as review, and a global file is newer than the repo's last commit
  repo-ahead      only the repo has extra lines
  own-new         only global; lock file says it came from this repo
  unknown-new     only global; no package records it (own work, or a tool or plugin install)
  third-party     only global; lock file names another package
  not-installed   only in the repo
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys

SKIP_DIRS = {"evals", "__pycache__", ".git"}
SKIP_EXT = (".pyc",)
DESC_LINE = re.compile(r"^\s*(description|argument-hint)\s*:")


def files_under(root):
    """Relative paths of comparable files under root (follows symlinks)."""
    out = {}
    if os.path.isfile(root):
        return {os.path.basename(root): root}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            if f.endswith(SKIP_EXT):
                continue
            full = os.path.join(dirpath, f)
            out[os.path.relpath(full, root)] = full
    return out


def read_lines(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().splitlines()
    except OSError:
        return []


def compare(global_path, repo_path):
    """Return (global_only_lines, repo_only_lines, desc_only, newest_global_mtime)."""
    g, r = files_under(global_path), files_under(repo_path)
    g_only, r_only, desc_only, newest = 0, 0, True, 0.0
    for rel in sorted(set(g) | set(r)):
        gl = read_lines(g[rel]) if rel in g else []
        rl = read_lines(r[rel]) if rel in r else []
        if rel in g:
            newest = max(newest, os.path.getmtime(g[rel]))
        for line in difflib.ndiff(rl, gl):
            if line.startswith("+ "):
                g_only += 1
                if line[2:].strip() and not DESC_LINE.match(line[2:]):
                    desc_only = False
            elif line.startswith("- "):
                r_only += 1
    return g_only, r_only, desc_only, newest


def last_commit_time(repo, path):
    try:
        out = subprocess.run(
            ["git", "-C", repo, "log", "-1", "--format=%ct", "--", path],
            capture_output=True, text=True, check=False,
        ).stdout.strip()
        return float(out) if out else 0.0
    except OSError:
        return 0.0


def repo_slug(repo):
    try:
        url = subprocess.run(
            ["git", "-C", repo, "remote", "get-url", "origin"],
            capture_output=True, text=True, check=False,
        ).stdout.strip()
    except OSError:
        return ""
    m = re.search(r"[:/]([^/:]+/[^/]+?)(?:\.git)?$", url)
    return m.group(1) if m else ""


def load_lock(path):
    if not path or not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return {k: v.get("source", "") for k, v in data.get("skills", {}).items()}


def kind(path):
    return "link" if os.path.islink(path) else "real"


def classify_pair(repo, name, gpath, rpath):
    g_only, r_only, desc_only, newest = compare(gpath, rpath)
    if g_only == 0 and r_only == 0:
        group = "same"
    elif g_only == 0:
        group = "repo-ahead"
    elif desc_only:
        group = "stale-desc"
    elif newest > last_commit_time(repo, os.path.relpath(rpath, repo)):
        group = "review-newer"
    else:
        group = "review"
    return group, f"+{g_only} global / +{r_only} repo"


def collapse_families(rows, min_size=3):
    """Fold 3+ global-only rows sharing a name prefix, group and source into one."""
    fam = {}
    for row in rows:
        name, group, _, _, where = row
        if group in ("third-party", "unknown-new"):
            prefix = re.split(r"[-_]", name.lstrip("_"))[0]
            fam.setdefault((prefix, group, where), []).append(row)
    folded, out = set(), []
    for (prefix, group, where), members in fam.items():
        if len(members) >= min_size:
            folded.update(m[0] for m in members)
            out.append((f"{prefix}* ({len(members)})", group, members[0][2], "-", where))
    out.extend(r for r in rows if r[0] not in folded)
    return out


def table(title, rows):
    order = ["review-newer", "review", "own-new", "unknown-new", "stale-desc",
             "repo-ahead", "third-party", "not-installed", "same"]
    rows = collapse_families(rows)
    rows.sort(key=lambda r: (order.index(r[1]), r[0]))
    print(f"## {title}\n")
    print("| Name | Group | Install | Lines | Source / repo path |")
    print("|---|---|---|---|---|")
    for name, group, inst, lines, where in rows:
        print(f"| {name} | {group} | {inst} | {lines} | {where} |")
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--skills", required=True)
    ap.add_argument("--agents")
    ap.add_argument("--lock")
    ap.add_argument("--own", action="append", default=[])
    a = ap.parse_args()

    repo = os.path.abspath(os.path.expanduser(a.repo))
    gskills = os.path.expanduser(a.skills)
    lock = load_lock(os.path.expanduser(a.lock) if a.lock else None)
    own = {s for s in [repo_slug(repo), *a.own] if s}

    # Repo skills: skills/<category>/<name>/SKILL.md
    repo_skills = {}
    for cat in sorted(os.listdir(os.path.join(repo, "skills"))):
        cdir = os.path.join(repo, "skills", cat)
        if not os.path.isdir(cdir):
            continue
        for name in os.listdir(cdir):
            if os.path.isfile(os.path.join(cdir, name, "SKILL.md")):
                repo_skills[name] = os.path.join(cdir, name)

    global_skills = {}
    if os.path.isdir(gskills):
        for name in os.listdir(gskills):
            p = os.path.join(gskills, name)
            if os.path.isfile(os.path.join(p, "SKILL.md")):
                global_skills[name] = p

    rows = []
    for name in sorted(set(repo_skills) | set(global_skills)):
        g, r = global_skills.get(name), repo_skills.get(name)
        if g and r:
            group, lines = classify_pair(repo, name, g, r)
            rows.append((name, group, kind(g), lines, os.path.relpath(r, repo)))
        elif r:
            rows.append((name, "not-installed", "-", "-", os.path.relpath(r, repo)))
        else:
            src = lock.get(name, "")
            group = ("own-new" if src in own else "third-party") if src else "unknown-new"
            rows.append((name, group, kind(g), "-", src or "no lock entry"))
    table("Skills", rows)

    if a.agents:
        gagents = os.path.expanduser(a.agents)
        ragents_dir = os.path.join(repo, "agents")
        ragents = {f: os.path.join(ragents_dir, f) for f in os.listdir(ragents_dir)
                   if f.endswith(".md")} if os.path.isdir(ragents_dir) else {}
        gag = {f: os.path.join(gagents, f) for f in os.listdir(gagents)
               if f.endswith(".md")} if os.path.isdir(gagents) else {}
        rows = []
        for f in sorted(set(ragents) | set(gag)):
            name = f[:-3]
            g, r = gag.get(f), ragents.get(f)
            if g and r:
                group, lines = classify_pair(repo, name, g, r)
                rows.append((name, group, kind(g), lines, os.path.relpath(r, repo)))
            elif r:
                rows.append((name, "not-installed", "-", "-", os.path.relpath(r, repo)))
            else:
                rows.append((name, "unknown-new", kind(g), "-", "no lock for agents"))
        table("Agents", rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
