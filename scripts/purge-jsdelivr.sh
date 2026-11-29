#!/usr/bin/env bash
# Purge jsDelivr's cache for the given repo-relative files so the CDN serves
# the new bytes within minutes instead of up to 7 days (branch-ref cache).
# Usage: scripts/purge-jsdelivr.sh icons/qx/apps/ChatGPT.png [...]
#        git diff --name-only A B -- icons | scripts/purge-jsdelivr.sh
set -uo pipefail
REPO="${GITHUB_REPOSITORY:-chenran71ran-oss/QX-icons}"
REF="${PURGE_REF:-main}"
files=("$@")
if [ ${#files[@]} -eq 0 ] && [ ! -t 0 ]; then
  mapfile -t files
fi
fail=0
for f in "${files[@]}"; do
  [ -n "$f" ] || continue
  url="https://purge.jsdelivr.net/gh/${REPO}@${REF}/${f}"
  if curl -fsS --retry 3 --max-time 30 "$url" -o /dev/null; then
    echo "purged $f"
  else
    echo "WARNING: purge failed for $f" >&2
    fail=1
  fi
done
# A failed purge only delays the CDN update; never fail the workflow for it.
exit 0
