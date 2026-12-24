#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
# Files tools/site_check.py's verdict in one GitHub issue, labelled site-check (audit O1): opened, or brought up to
# date with a comment (which emails the repository's watchers), when next week isn't on the live site; closed, with
# a comment, once it is.
# Needs gh, GH_TOKEN, STATUS and TITLE from tools/site_check.py, its report (dist/site-check.md), and, after the
# Archive check republishes, CI_RUN and CI_RESULT: the CI run it started and how that step ended.
# A republish that didn't pass opens the issue too, whatever the page says (audit O11, 14 Dec 2026): the page may
# carry next week from an earlier publish while main's newer draft, or a takedown, never reached it.
set -euo pipefail
label=site-check
report=dist/site-check.md
if [ -n "${CI_RUN:-}" ]; then
  printf '\nThe Archive check started CI to republish: %s/%s/actions/runs/%s (%s).\n' "$GITHUB_SERVER_URL" "$GITHUB_REPOSITORY" "$CI_RUN" "${CI_RESULT:-unknown}" >> "$report"
elif [ -n "${CI_RESULT:-}" ]; then
  printf '\nThe Archive check tried to start CI to republish, and that step ended: %s.\n' "$CI_RESULT" >> "$report"
fi
if [ -n "${CI_RESULT:-}" ] && [ "$CI_RESULT" != success ] && [ "$STATUS" = ok ]; then
  STATUS=republish-failed
  TITLE="$TITLE, but republishing ended: $CI_RESULT"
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
