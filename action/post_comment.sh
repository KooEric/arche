#!/usr/bin/env bash
# Post (or update) the Arche PR impact comment. Never fails the job: exit 0 always.
# Usage: post_comment.sh COMMENT_FILE
# Env: GH_TOKEN, GITHUB_REPOSITORY, PR_NUMBER

MARKER='<!-- arche:pr-impact -->'
FILE="${1:-}"

skip() {
  echo "::warning::Arche PR comment not posted: $1"
  echo "skipped"
  exit 0
}

[ -n "${GITHUB_REPOSITORY:-}" ] || skip "GITHUB_REPOSITORY is not set"
[ -n "${PR_NUMBER:-}" ] || skip "PR_NUMBER is not set"
[ -n "$FILE" ] || skip "no comment file given"
[ -r "$FILE" ] || skip "comment file is not readable"

JQ_FILTER=".[] | select(.user.login == \"github-actions[bot]\" and (.body | startswith(\"$MARKER\"))) | .id"
LIST_URL="repos/$GITHUB_REPOSITORY/issues/$PR_NUMBER/comments"

if ! LIST_OUT="$(gh api --paginate "$LIST_URL" --jq "$JQ_FILTER")"; then
  skip "could not list existing comments (check pull-requests: write permission)"
fi

EXISTING_ID="$(printf '%s\n' "$LIST_OUT" | grep -v '^[[:space:]]*$' | head -n 1)"

if [ -n "$EXISTING_ID" ]; then
  if gh api -X PATCH "repos/$GITHUB_REPOSITORY/issues/comments/$EXISTING_ID" -F "body=@$FILE" >/dev/null; then
    echo "updated $EXISTING_ID"
  else
    skip "could not update the comment (check pull-requests: write permission)"
  fi
else
  if gh api -X POST "$LIST_URL" -F "body=@$FILE" >/dev/null; then
    echo "created"
  else
    skip "could not create the comment (check pull-requests: write permission)"
  fi
fi
exit 0
