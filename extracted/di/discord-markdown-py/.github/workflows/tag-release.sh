#!/usr/bin/env bash
# Create a lightweight release tag (e.g. "@discord/markdown-wasm@0.17.0") on $GITHUB_SHA
# for each argument, through the GitHub API with $GH_TOKEN. A tag that already points at
# $GITHUB_SHA is left alone; one that points elsewhere fails the step, since that version
# was released from a different commit.
set -euo pipefail

status=0
for tag in "$@"; do
  existing=$(gh api "repos/$GITHUB_REPOSITORY/git/ref/tags/$tag" --jq .object.sha 2>/dev/null || true)
  if [ "$existing" = "$GITHUB_SHA" ]; then
    echo "$tag already points at $GITHUB_SHA"
  elif [ -n "$existing" ]; then
    echo "::error title=Tag $tag::$tag already exists at $existing, not $GITHUB_SHA"
    status=1
  else
    gh api "repos/$GITHUB_REPOSITORY/git/refs" -f ref="refs/tags/$tag" -f sha="$GITHUB_SHA" >/dev/null
    echo "Tagged $GITHUB_SHA as $tag"
  fi
done
exit "$status"
