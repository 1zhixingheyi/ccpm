#!/usr/bin/env bash
set -euo pipefail
LIST="backup/20250910_193237/MOVED.list"
while IFS=' -> ' read -r FROM TO; do
