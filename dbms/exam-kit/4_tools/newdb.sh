#!/usr/bin/env bash
# Build a fresh SQLite database from schema (+ optional data) in ONE command.
#   ./newdb.sh out.db schema.sql [data.sql]
# Overwrites out.db each run (no stale-state bugs between attempts).
set -euo pipefail
out=$1; schema=$2; data=${3:-}
rm -f "$out"
sqlite3 "$out" < "$schema"
[ -n "$data" ] && sqlite3 "$out" < "$data"
sqlite3 "$out" "PRAGMA foreign_keys=ON;"
echo "== built $out =="
sqlite3 -init "$(dirname "$0")/sqliterc" "$out" ".tables"
