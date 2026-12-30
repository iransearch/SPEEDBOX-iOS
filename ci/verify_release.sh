#!/bin/bash
# Check the actual draft asset and put a private, direct link in the run summary.
set -euo pipefail
file=$1
name=$(basename "$file")
digest=$(shasum -a 256 "$file" | awk '{print $1}')
size=$(wc -c < "$file" | tr -d '[:space:]')
test "$size" -gt 0
for delay in 0 3 6 12 20; do
  sleep "$delay"
  if url=$(gh api "repos/$GITHUB_REPOSITORY/releases?per_page=30" | jq -er \
    --arg suffix "-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT" \
    --arg name "$name" --arg digest "sha256:$digest" --argjson size "$size" \
    --arg prefix "https://github.com/$GITHUB_REPOSITORY/releases/download/" '
    [ .[] | select(.draft and (.tag_name | endswith($suffix)))
      | .assets[] | select(.state == "uploaded" and .name == $name and
        .size == $size and .digest == $digest)
      | .browser_download_url | select(startswith($prefix) and endswith("/" + $name))
    ] | if length == 1 then .[0] else empty end'); then
    printf '[%s](%s) · %s bytes\n\nSHA-256 `%s`\n' "$name" "$url" "$size" "$digest" >> "$GITHUB_STEP_SUMMARY"
    echo "Verified private GitHub asset $name ($size bytes) SHA-256 $digest"
    exit 0
  fi
done
echo "GitHub did not confirm the expected private asset." >&2
exit 1
