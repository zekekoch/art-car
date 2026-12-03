#!/bin/bash
# SessionStart hook. Prints, for the agent's context:
#   1. whether this checkout is behind origin or has uncommitted work
#      (two Macs and cloud sessions share this repo; a stale checkout has
#      cost a day before, see "Learned" on project.html);
#   2. the top of docs/status.md.
# Read-only: it fetches, it never pulls, merges or commits. Every failure is
# a printed note; the hook always exits 0 so the session starts regardless.

ROOT="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}"
cd "$ROOT" 2>/dev/null || { echo "[art-car] cannot cd to $ROOT"; exit 0; }

echo "[art-car] session start, $(hostname -s 2>/dev/null || echo unknown host)"

if git rev-parse --git-dir >/dev/null 2>&1; then
  branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)
  if git fetch --quiet origin 2>/dev/null; then
    upstream=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null)
    if [ -n "$upstream" ]; then
      behind=$(git rev-list --count "HEAD..$upstream" 2>/dev/null || echo 0)
      ahead=$(git rev-list --count "$upstream..HEAD" 2>/dev/null || echo 0)
      if [ "$behind" -gt 0 ]; then
        echo "[art-car] STALE CHECKOUT: $branch is $behind commit(s) behind $upstream. Tell Zeke and pull before relying on any file here."
      fi
      if [ "$ahead" -gt 0 ]; then
        echo "[art-car] $branch has $ahead commit(s) not pushed to $upstream."
      fi
      if [ "$behind" -eq 0 ] && [ "$ahead" -eq 0 ]; then
        echo "[art-car] $branch is level with $upstream."
      fi
    else
      echo "[art-car] branch $branch has no upstream: its commits exist only on this machine."
    fi
  else
    echo "[art-car] git fetch failed (offline?): cannot tell whether this checkout is current."
  fi
  dirty=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
  if [ "$dirty" -gt 0 ]; then
    echo "[art-car] $dirty uncommitted or untracked path(s), possibly from another session in this folder:"
    git status --porcelain 2>/dev/null | head -10
  fi
fi

if [ -f docs/status.md ]; then
  echo
  echo "[art-car] docs/status.md (first 30 lines):"
  head -30 docs/status.md
fi
exit 0
