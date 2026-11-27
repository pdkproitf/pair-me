#!/usr/bin/env python3
"""Compact a saved Jira search result into one line per issue.

Input: the JSON file the harness saves when searchJiraIssuesUsingJql output is too
large, or any JSON with issues.nodes[] / issues[] holding {key, fields}.
Output: one line per issue: key | status | priority | assignee | updated | summary || description head.
"""
import argparse
import json
import re
import sys


def issues_of(data):
    # Newer Atlassian responses wrap the result in a top-level "data" key.
    if isinstance(data, dict) and "issues" not in data and isinstance(data.get("data"), dict):
        data = data["data"]
    issues = data.get("issues", data)
    if isinstance(issues, dict):
        issues = issues.get("nodes", [])
    return issues


def name_of(value):
    if isinstance(value, dict):
        return value.get("name") or value.get("displayName") or ""
    return value or ""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("--chars", type=int, default=400, help="description characters per issue")
    args = parser.parse_args()

    with open(args.path, encoding="utf-8") as handle:
        issues = issues_of(json.load(handle))

    print(f"total={len(issues)}")
    for issue in issues:
        fields = issue.get("fields", {})
        desc = fields.get("description") or ""
        if not isinstance(desc, str):
            desc = json.dumps(desc)
        desc = re.sub(r"\s+", " ", desc)[: args.chars]
        summary = re.sub(r"\s+", " ", fields.get("summary") or "").strip()
        print(
            " | ".join(
                [
                    issue.get("key", "?"),
                    name_of(fields.get("status")),
                    name_of(fields.get("priority")),
                    name_of(fields.get("assignee")) or "Unassigned",
                    (fields.get("updated") or "")[:10],
                    summary,
                ]
            )
            + " || "
            + desc
        )


if __name__ == "__main__":
    sys.exit(main())
