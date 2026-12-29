#!/usr/bin/env bash
# One-time setup of a clone: the pinned development tools (pyproject.toml),
# what the game's own language needs (scripts/stack.sh) and the git hooks.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

# First: it is what refuses the game's files.
git config core.hooksPath scripts/hooks
if ! command -v uv >/dev/null; then
  echo "setup: install uv first (https://docs.astral.sh/uv/)" >&2
  exit 1
fi
uv sync
if [[ -f scripts/stack.sh ]]; then
  # shellcheck source=/dev/null
  source scripts/stack.sh
  if declare -F stackSetup >/dev/null; then
    stackSetup
  fi
fi
echo "setup: done; scripts/check.sh runs every check"
