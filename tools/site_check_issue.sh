#!/usr/bin/env bash
# Files tools/site_check.py's verdict in one GitHub issue, labelled site-check (audit O1): opened, or brought up to
# date with a comment (which emails the repository's watchers), when next week isn't on the live site; closed, with
# a comment, once it is.
# Needs gh, GH_TOKEN, STATUS and TITLE from tools/site_check.py, its report (dist/site-check.md), and, after the
# Archive check republishes, CI_RUN and CI_RESULT: the CI run it started and how that run ended.
set -euo pipefail
label=site-check
report=dist/site-check.md
if [ -n "${CI_RUN:-}" ]; then
  printf '\nThe Archive check started CI to republish: %s/%s/actions/runs/%s (%s).\n' "$GITHUB_SERVER_URL" "$GITHUB_REPOSITORY" "$CI_RUN" "${CI_RESULT:-unknown}" >> "$report"
fi
if [ -n "${GITHUB_RUN_ID:-}" ]; then
  printf 'This check: %s/%s/actions/runs/%s\n' "$GITHUB_SERVER_URL" "$GITHUB_REPOSITORY" "$GITHUB_RUN_ID" >> "$report"
fi
gh label create "$label" --color d93f0b --description "Next week isn't on the live site" >/dev/null 2>&1 || true
num=$(gh issue list --label "$label" --state open --limit 1 --json number --jq '.[0].number // empty')
if [ "$STATUS" != ok ]; then
  if [ -z "$num" ]; then
    gh issue create --title "$TITLE" --label "$label" --body-file "$report"
  else
    gh issue edit "$num" --title "$TITLE" --body-file "$report"
    gh issue comment "$num" --body-file "$report"
  fi
elif [ -n "$num" ]; then
  gh issue comment "$num" --body "$TITLE, so this issue is closing."
  gh issue close "$num"
else
  echo "$TITLE; no open issue to update."
fi
