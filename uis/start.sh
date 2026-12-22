#!/bin/sh
set -eu
start() {
  cd "/uis/$1"
  exec ./node_modules/.bin/next dev --webpack --hostname 0.0.0.0 --port "$2"
}
start website 3000 &
site=$!
start backoffice 3001 &
admin=$!
trap 'kill "$site" "$admin" 2>/dev/null || true' EXIT
trap 'exit 0' INT TERM
wait -n
