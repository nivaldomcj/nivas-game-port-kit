#!/usr/bin/env bash
# Runs a Windows program on a Mac, in Wine: with settings of its own in
# build/wine, without windows and without Wine's own messages.
#
#   scripts/wine.sh <program.exe> [its arguments]
#   GOOS=windows GOARCH=amd64 go -C src test -exec "$PWD/scripts/wine.sh" ./sound
set -euo pipefail

if ! command -v wine >/dev/null; then
  echo "wine.sh: install Wine: brew install --cask wine-stable" >&2
  exit 2
fi
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export WINEPREFIX=$root/build/wine WINEDEBUG=${WINEDEBUG:--all} MVK_CONFIG_LOG_LEVEL=1
# No .NET, no web pages and no windows: nothing that asks or shows something.
export WINEDLLOVERRIDES="${WINEDLLOVERRIDES-mscoree,mshtml=;winemac.drv=}"
mkdir -p "$WINEPREFIX"
exec wine "$@"
