#!/usr/bin/env bash
set -euo pipefail
LIST="backup/20250910_193311/MOVED.list"
while IFS=' -> ' read -r FROM TO; do
  [ -n "$FROM" ] || continue
  if [ -e "$TO" ]; then
    mkdir -p "$(dirname "$FROM")"
    mv "$TO" "$FROM"
    echo "rollback: $TO -> $FROM"
  fi
done < "$LIST"
