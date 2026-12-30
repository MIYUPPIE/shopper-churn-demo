#!/usr/bin/env bash
# Pushes the churn demo's history to its own public repo (github.com/MIYUPPIE/shopper-churn-demo).
# The code lives at spike/churn_app in the Documents repo, whose origin must never get these
# commits (public, unrelated history). `git subtree split` rebuilds the same commits every time,
# so each push is a fast-forward. Only committed work is pushed; uncommitted files are listed.
#
#   scripts/push-github.sh            push main
set -euo pipefail
REPO=MIYUPPIE/shopper-churn-demo
REMOTE="https://github.com/$REPO.git"

ROOT=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
P=$(git -C "$ROOT" rev-parse --show-prefix)
cd "$(git -C "$ROOT" rev-parse --show-toplevel)"
[ -n "$P" ] || { echo "expected spike/churn_app inside the Documents repo" >&2; exit 1; }

if ! gh repo view "$REPO" --json name >/dev/null 2>&1; then
  echo "refusing: gh cannot see $REPO" >&2
  exit 1
fi
DIRTY=$(git status --porcelain -- "$P")
if [ -n "$DIRTY" ]; then
  echo "note: not pushed (uncommitted):" >&2
  echo "$DIRTY" | sed 's/^/  /' >&2
fi

SHA=$(git subtree split --prefix="${P%/}" 2>/dev/null)
if git log --name-only --format= "$SHA" | grep -iE '\.(xlsx|xls|csv)$|secrets\.toml$|\.env$'; then
  echo "refusing: survey data or a secrets file is in the history (the repo is public)" >&2
  exit 1
fi
git push "$REMOTE" "$SHA:refs/heads/main"
echo "pushed $SHA to $REPO main"
