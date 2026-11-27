# Posting comments and approval

Used by Phase 6 of `pr-review`. Run only after the user says to post or approve.

1. Write the payloads into a script in a new `/tmp` directory, and run it with
   `python3 -I`. Do not paste bodies into shell quoting — the LaTeX severity is
   full of `$`.
2. Find what an earlier run already posted, so a re-run never duplicates. Match
   comments by your own account, not by a marker in the text.
   - Own account — GitHub: `gh api user --jq .login`. Bitbucket:
     `GET /2.0/user` → `account_id`.
   - Existing comments — GitHub has two endpoints, and both need checking:
     `repos/$OWNER/$REPO/pulls/$ID/comments` (inline) and
     `repos/$OWNER/$REPO/issues/$ID/comments` (summary). Bitbucket has one:
     `/2.0/repositories/$WS/$SLUG/pullrequests/$ID/comments` (inline ones carry
     `inline.path`). Fetch every page.
   - Keep your own comments. Key inline ones as `path:line`. GitHub returns
     `line` as null once a later commit makes the comment outdated, so fall back
     to `original_line`; on Bitbucket fall back from `inline.to` to `inline.from`.
   - The summary is your own top-level comment that starts with `## PR review`.
3. Post the inline comments first, so the summary knows which findings failed to
   anchor:
   - Skip a finding whose `path:line` already has one of your comments. Do not
     rewrite it; the original is tied to the commit where the finding was found.
   - Bitbucket: `POST /2.0/repositories/$WS/$SLUG/pullrequests/$ID/comments` with
     `{"content": {"raw": ...}, "inline": {"path": ..., "to": LINE}}`.
   - GitHub: `gh api repos/$OWNER/$REPO/pulls/$ID/comments` with `commit_id` (the
     head commit), `path`, `line`, `side: RIGHT`. For a range, add `start_line`
     and `start_side: RIGHT`.
   - If an anchor is rejected (the line is outside the diff, HTTP 422 on GitHub),
     list that finding in the summary with a `file:line` prefix.
4. Post the summary last. If an earlier summary exists, update it in place rather
   than posting a second one — a stale summary reads as current:
   - GitHub: `PATCH repos/$OWNER/$REPO/issues/comments/$CID` (no PR number in the
     path). New: `POST repos/$OWNER/$REPO/issues/$ID/comments`.
   - Bitbucket: `PUT /2.0/repositories/$WS/$SLUG/pullrequests/$ID/comments/$CID`.
     New: `POST .../pullrequests/$ID/comments`.
5. Approve only when the user asked for it, after the comments:
   - Bitbucket: `POST .../pullrequests/$ID/approve` with no body and no
     `Content-Type` header. A JSON content type with an empty body returns 400.
   - GitHub: `gh pr review "$ID" --approve`, or `--request-changes --body ...`.
6. Check that every new comment returns HTTP 201, every update HTTP 200, and the
   approval returns `"approved": true`. Report the comment links, the number
   skipped as already posted, and any failure. Show the full Phase 4 report in
   chat as well; the PR summary carries the verdict only.
