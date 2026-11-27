#!/usr/bin/env python3
"""Fetch pull requests created or merged in a time window across local git projects.

Discovers repos under --root (one level deep), reads each `origin` remote, and
queries Bitbucket Cloud (BITBUCKET_AUTH="email:token") or GitHub (`gh` CLI).
Repos that share a remote are fetched once. Writes one JSON file and prints a
one-line summary per repo.

Usage:
  fetch_prs.py [--since 1d|7d|2w|YYYY-MM-DD] [--until YYYY-MM-DD]
               [--projects name1,name2] [--root ~/projects] [--out FILE]
"""
import argparse
import base64
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

DESC_LIMIT = 3000
BB_HOST = "https://api.bitbucket.org/"
BB_API = BB_HOST + "2.0/repositories"


def parse_since(value, now):
    m = re.fullmatch(r"(\d+)([dw])", value)
    if m:
        days = int(m.group(1)) * (7 if m.group(2) == "w" else 1)
        return now - dt.timedelta(days=days)
    return dt.datetime.fromisoformat(value).replace(tzinfo=dt.timezone.utc)


def parse_remote(url):
    """Return (host, owner, repo) for SSH or HTTPS remotes, or None."""
    m = re.search(r"(bitbucket\.org|github\.com)[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    if not m:
        return None
    host = "bitbucket" if "bitbucket" in m.group(1) else "github"
    return host, m.group(2), m.group(3)


def discover(root, names):
    repos = {}
    for entry in sorted(os.listdir(root)):
        path = os.path.join(root, entry)
        if names and entry not in names:
            continue
        if not os.path.isdir(os.path.join(path, ".git")) and not os.path.isfile(os.path.join(path, ".git")):
            continue
        try:
            url = subprocess.run(["git", "-C", path, "remote", "get-url", "origin"],
                                 capture_output=True, text=True, check=True).stdout.strip()
        except subprocess.CalledProcessError:
            continue
        parsed = parse_remote(url)
        if parsed:
            repos.setdefault(parsed, []).append(entry)
    return repos


def in_window(created, merged, start, end):
    def ok(ts):
        return ts is not None and start <= ts <= end
    return ok(created) or ok(merged)


def ts(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def bb_get(url, auth):
    # The token goes only to the Bitbucket API, over HTTPS. Pagination follows
    # "next" links from the response, so check every URL, not only the first.
    if not url.startswith(BB_HOST):
        raise RuntimeError(f"refusing non-Bitbucket URL: {url[:80]}")
    req = urllib.request.Request(url, headers={"Authorization": "Basic " + auth})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fetch_bitbucket(owner, repo, start, end, auth):
    params = [("state", s) for s in ("OPEN", "MERGED", "DECLINED", "SUPERSEDED")]
    params += [("pagelen", "50"), ("q", f'updated_on>={start.strftime("%Y-%m-%dT%H:%M:%SZ")}')]
    url = f"{BB_API}/{owner}/{repo}/pullrequests?" + urllib.parse.urlencode(params)
    out = []
    while url:
        page = bb_get(url, auth)
        for p in page.get("values", []):
            created = ts(p["created_on"])
            merged = ts(p.get("closed_on")) if p["state"] == "MERGED" else None
            if not in_window(created, merged, start, end):
                continue
            item = {
                "id": p["id"], "title": p["title"], "state": p["state"],
                "author": p["author"].get("display_name"),
                "created": p["created_on"][:10], "merged": merged.date().isoformat() if merged else None,
                "branch": p["source"]["branch"]["name"],
                "url": p["links"]["html"]["href"],
                "description": (p.get("description") or "")[:DESC_LIMIT],
            }
            if len(item["description"].strip()) < 40:
                item["files"] = bb_diffstat(owner, repo, p["id"], auth)
            out.append(item)
        url = page.get("next")
    return out


def bb_diffstat(owner, repo, pr_id, auth):
    try:
        data = bb_get(f"{BB_API}/{owner}/{repo}/pullrequests/{pr_id}/diffstat?pagelen=50", auth)
    except urllib.error.URLError:
        return []
    return [f'{(v.get("new") or v["old"])["path"]} +{v["lines_added"]}/-{v["lines_removed"]}'
            for v in data.get("values", [])]


def fetch_github(owner, repo, start, end):
    fields = "number,title,state,author,createdAt,mergedAt,headRefName,url,body,files"
    cmd = ["gh", "pr", "list", "--repo", f"{owner}/{repo}", "--state", "all", "--limit", "200",
           "--search", f"updated:>={start.date().isoformat()}", "--json", fields]
    data = json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)
    out = []
    for p in data:
        created, merged = ts(p["createdAt"]), ts(p.get("mergedAt"))
        if not in_window(created, merged, start, end):
            continue
        body = (p.get("body") or "")[:DESC_LIMIT]
        item = {
            "id": p["number"], "title": p["title"], "state": p["state"],
            "author": (p.get("author") or {}).get("login"),
            "created": p["createdAt"][:10], "merged": merged.date().isoformat() if merged else None,
            "branch": p["headRefName"], "url": p["url"], "description": body,
        }
        if len(body.strip()) < 40:
            item["files"] = [f'{f["path"]} +{f["additions"]}/-{f["deletions"]}' for f in p.get("files") or []]
        out.append(item)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="1d")
    ap.add_argument("--until")
    ap.add_argument("--projects", default="")
    ap.add_argument("--root", default=os.path.expanduser("~/projects"))
    ap.add_argument("--out", help="output JSON path [a new private temp directory]")
    args = ap.parse_args()

    now = dt.datetime.now(dt.timezone.utc)
    start = parse_since(args.since, now)
    end = (dt.datetime.fromisoformat(args.until).replace(tzinfo=dt.timezone.utc) + dt.timedelta(days=1)
           if args.until else now)
    names = {n.strip() for n in args.projects.split(",") if n.strip()}

    bb_raw = os.environ.get("BITBUCKET_AUTH", "")
    bb_auth = base64.b64encode(bb_raw.encode()).decode() if bb_raw else ""

    result = {"window": {"start": start.isoformat(), "end": end.isoformat()}, "repos": []}
    for (host, owner, repo), local in discover(args.root, names).items():
        entry = {"host": host, "repo": f"{owner}/{repo}", "local_dirs": local, "prs": [], "error": None}
        try:
            if host == "bitbucket":
                if not bb_auth:
                    raise RuntimeError("BITBUCKET_AUTH not set")
                entry["prs"] = fetch_bitbucket(owner, repo, start, end, bb_auth)
            else:
                entry["prs"] = fetch_github(owner, repo, start, end)
        except urllib.error.HTTPError as e:
            entry["error"] = f"HTTP {e.code}: {e.read()[:200].decode(errors='replace')}"
        except (subprocess.CalledProcessError, FileNotFoundError) as e:
            entry["error"] = f"gh failed: {getattr(e, 'stderr', e)}".strip()[:200]
        except Exception as e:  # report and continue with the other repos
            entry["error"] = str(e)[:200]
        result["repos"].append(entry)
        status = entry["error"] or f'{len(entry["prs"])} PRs'
        print(f'{entry["repo"]} ({",".join(local)}): {status}')

    if not args.out:
        args.out = os.path.join(tempfile.mkdtemp(prefix="pr-newsletter-"), "prs.json")
    with open(args.out, "w") as f:
        json.dump(result, f, indent=1)
    print(f"window {start.date()}..{end.date()} -> {args.out}")
    return 0 if any(r["error"] is None for r in result["repos"]) else 1


if __name__ == "__main__":
    sys.exit(main())
