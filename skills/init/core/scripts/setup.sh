#!/usr/bin/env bash
# One-time setup of a clone: the pinned development tools (pyproject.toml)
# and the git hooks.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

if ! command -v uv >/dev/null; then
  echo "setup: install uv first (https://docs.astral.sh/uv/)" >&2
  exit 1
fi
uv sync
git config core.hooksPath scripts/hooks
echo "setup: done; scripts/check.sh runs every check"
