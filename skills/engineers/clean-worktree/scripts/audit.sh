#!/usr/bin/env bash
# Read-only audit of every linked git worktree of the current repository.
# Prints one block per worktree with facts and a proposed verdict.
# It never changes a worktree, a branch, or a file. `git fetch` is the only network call.
#
# Usage: audit.sh [--no-fetch] [--keep name1,name2,...] [--docs ".docs .claude"]
set -uo pipefail

FETCH=1
KEEP=""
DOC_DIRS=".docs .claude"
while [ $# -gt 0 ]; do
  case "$1" in
    --no-fetch) FETCH=0 ;;
    --keep) KEEP=",$2,"; shift ;;
    --docs) DOC_DIRS="$2"; shift ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

MAIN=$(git worktree list --porcelain | awk '/^worktree/{print $2; exit}')
[ -n "$MAIN" ] || { echo "not inside a git repository" >&2; exit 2; }
cd "$MAIN" || exit 2

[ "$FETCH" = 1 ] && git fetch -q --all --prune 2>&1 | tail -2

DEFAULT=$(git symbolic-ref -q --short refs/remotes/origin/HEAD 2>/dev/null || echo origin/main)

echo "MAIN $MAIN  branch=$(git rev-parse --abbrev-ref HEAD)  default=$DEFAULT"
echo

# Files that never move between worktrees: local settings hold secrets, worktrees hold other checkouts.
skip_doc() {
  case "$1" in
    .claude/worktrees/*|.claude/settings.local.json|*.env|*.key|*credentials*|*secret*) return 0 ;;
  esac
  return 1
}

git worktree list --porcelain | awk '/^worktree/{print $2}' | tail -n +2 | while read -r W; do
  NAME=$(basename "$W")
  echo "== $NAME  $W"

  if [ ! -d "$W" ]; then
    echo "   verdict: PRUNE  (folder is gone; run git worktree prune)"
    echo
    continue
  fi

  BRANCH=$(git -C "$W" symbolic-ref -q --short HEAD || echo "(detached $(git -C "$W" rev-parse --short HEAD))")
  UPSTREAM=none
  if git -C "$W" symbolic-ref -q HEAD >/dev/null; then
    UPSTREAM=$(git -C "$W" for-each-ref --format='%(upstream:short)' "$(git -C "$W" symbolic-ref -q HEAD)")
    [ -n "$UPSTREAM" ] || UPSTREAM=none
  fi
  echo "   branch=$BRANCH  upstream=$UPSTREAM"

  # Commits that exist on no remote branch. Works for detached HEAD and branches without upstream.
  UNPUSHED=$(git -C "$W" rev-list --count HEAD --not --remotes)
  UNPUSHED_CODE=$(git -C "$W" rev-list --count --no-merges HEAD --not --remotes)
  IN_DEFAULT=$(git -C "$W" rev-list --count --no-merges HEAD --not "$DEFAULT")
  if [ "$UNPUSHED" -gt 0 ]; then
    echo "   unpushed: $UNPUSHED commits ($UNPUSHED_CODE non-merge)"
    git -C "$W" log --oneline -5 HEAD --not --remotes | sed 's/^/     /'
  fi
  [ "$IN_DEFAULT" -eq 0 ] && echo "   every non-merge commit is already in $DEFAULT"

  # A merge, rebase or cherry-pick that is still open.
  GITDIR=$(git -C "$W" rev-parse --git-dir)
  OPEN_OP=""
  for f in MERGE_HEAD REBASE_HEAD CHERRY_PICK_HEAD rebase-merge rebase-apply; do
    [ -e "$GITDIR/$f" ] && OPEN_OP="$OPEN_OP $f"
  done
  CONFLICTS=$(git -C "$W" diff --name-only --diff-filter=U | wc -l)
  [ -n "$OPEN_OP" ] && echo "   open operation:$OPEN_OP  conflicts=$CONFLICTS"

  # Working-tree changes, split into code, tmp/, and doc files.
  MODIFIED=$(git -C "$W" status --porcelain --untracked-files=no | grep -v -E "^.. ($(echo $DOC_DIRS | sed 's/ /|/g'))/" | wc -l)
  UNTRACKED_CODE=$(git -C "$W" ls-files -o --exclude-standard | grep -v -E "^(tmp/|$(echo $DOC_DIRS | sed 's/ /\/|/g')/)" | wc -l)
  HAS_TMP=0; [ -d "$W/tmp" ] && [ -n "$(git -C "$W" ls-files -o --exclude-standard tmp | head -1)" ] && HAS_TMP=1
  [ "$MODIFIED" -gt 0 ] && { echo "   modified tracked files: $MODIFIED"; git -C "$W" status --porcelain --untracked-files=no | head -5 | sed 's/^/     /'; }
  [ "$UNTRACKED_CODE" -gt 0 ] && { echo "   untracked files outside tmp/ and docs: $UNTRACKED_CODE"; git -C "$W" ls-files -o --exclude-standard | grep -v -E "^(tmp/|$(echo $DOC_DIRS | sed 's/ /\/|/g')/)" | head -5 | sed 's/^/     /'; }
  [ "$HAS_TMP" = 1 ] && echo "   untracked tmp/ folder: $(git -C "$W" ls-files -o --exclude-standard tmp | wc -l) files, $(du -sh "$W/tmp" | cut -f1); top: $(ls "$W/tmp" | head -5 | tr '\n' ' ')"
  # git worktree remove refuses any untracked file, including docs already copied to main.
  UNTRACKED_ALL=$(git -C "$W" ls-files -o --exclude-standard | wc -l)

  # Doc files: untracked, ignored or modified copies that differ from the main worktree.
    DOCS=$( cd "$W" && {
      git ls-files -o -m --exclude-standard -- $DOC_DIRS 2>/dev/null
      git ls-files -o -i --exclude-standard -- $DOC_DIRS 2>/dev/null
    } | sort -u )
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    skip_doc "$f" && continue
    [ -f "$W/$f" ] || continue
    if [ ! -f "$MAIN/$f" ]; then
      echo "   doc COPY      $f  (missing in main)"
    elif cmp -s "$W/$f" "$MAIN/$f"; then
      :
    else
      LINES=$(diff "$W/$f" "$MAIN/$f" | grep -c '^[<>]')
      if [ "$W/$f" -nt "$MAIN/$f" ]; then
        echo "   doc NEWER     $f  (worktree copy is newer, $LINES lines differ)"
      else
        echo "   doc OLDER     $f  (main copy is newer, $LINES lines differ)"
      fi
    fi
  done <<< "$DOCS"

  # HTML pages under tmp/ that look like documentation (skip copies of app source).
  if [ "$HAS_TMP" = 1 ]; then
    find "$W/tmp" -name '*.html' -not -path '*/node_modules/*' -not -path '*/src/*' -not -path '*/static/*' 2>/dev/null |
    while read -r h; do
      T=$(grep -o -m1 '<title>[^<]*' "$h" | sed 's/<title>//')
      MATCH=$(find "$MAIN/.docs" -name "$(basename "$h")" 2>/dev/null | head -1)
      if [ -z "$MATCH" ]; then
        echo "   tmp-html COPY ${h#$W/}  \"$T\"  (not in main .docs)"
      elif ! cmp -s "$h" "$MATCH"; then
        echo "   tmp-html DIFF ${h#$W/}  \"$T\"  (differs from ${MATCH#$MAIN/})"
      fi
    done
  fi

  # Proposed verdict. The skill decides; this is the default.
  if [ -n "$KEEP" ] && [[ "$KEEP" == *",$NAME,"* ]]; then
    V="KEEP  (user asked to keep)"
  elif [ -n "$OPEN_OP" ]; then
    V="ASK  (open$OPEN_OP; never touch without the user)"
  elif [ "$UNPUSHED_CODE" -gt 0 ]; then
    V="PUSH-FIRST  ($UNPUSHED_CODE commits exist only here)"
  elif [ "$MODIFIED" -gt 0 ] || [ "$UNTRACKED_CODE" -gt 0 ]; then
    V="PATCH-THEN-FORCE  (save changes, then remove with --force)"
  elif [ "$UNPUSHED" -gt 0 ] && [ "$IN_DEFAULT" -eq 0 ]; then
    V="REMOVE  (only a merge commit is unpushed; its content is in $DEFAULT)"
  elif [ "$UNPUSHED" -gt 0 ]; then
    V="PUSH-FIRST  (only merge commits are unpushed; push or drop)"
  elif [ "$UNTRACKED_ALL" -gt 0 ]; then
    V="FORCE  (only untracked tmp/ or doc files block removal; copy docs first)"
  else
    V="REMOVE"
  fi
  echo "   verdict: $V"
  echo
done
