#!/usr/bin/env bash
# Runs every check the project has; a task is done only when it passes.
#
#   scripts/check.sh            everything
#   scripts/check.sh --lint     only the guard, formatters and linters (fast)
#   scripts/check.sh --staged   the same on the staged files only; the
#                               pre-commit hook runs this
#
# What the game's own language needs is in scripts/stack.sh, once it is
# chosen: stackLint and stackFull, which use step, onFiles, mode and JOBS.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

readonly TOOLS=.venv/bin
# Half the processors, so that the computer stays usable.
JOBS=$(($(getconf _NPROCESSORS_ONLN) / 2))
readonly JOBS
export JOBS
if [[ ! -x $TOOLS/rumdl ]]; then
  echo "check: run scripts/setup.sh first" >&2
  exit 1
fi

mode=full
case "${1:-}" in
  "") ;;
  --lint) mode=lint ;;
  --staged) mode=staged ;;
  *)
    echo "usage: $0 [--lint | --staged]" >&2
    exit 2
    ;;
esac

failed=()
# Steps that this computer couldn't run; scripts/stack.sh adds them.
notRun=()
step() {
  local name=$1
  shift
  echo "== $name"
  if ! "$@"; then
    failed+=("$name")
  fi
}

# The files to check that match the patterns, NUL-separated: the staged ones
# in --staged mode, otherwise every file git tracks or would add.
listFiles() {
  if [[ $mode == staged ]]; then
    git diff --cached --name-only -z --diff-filter=ACMR -- "$@"
  else
    git ls-files -z --cached --others --exclude-standard -- "$@"
  fi
}

# Runs a tool on the files to check that match the patterns; skips the tool
# when there are none.
onFiles() {
  local patterns=()
  while [[ $1 != -- ]]; do
    patterns+=("$1")
    shift
  done
  shift
  listFiles "${patterns[@]}" | xargs -0 -r "$@"
}

# The linters read files from the working tree, so in --staged mode a staged
# file must have no unstaged edits on top: then what was checked is exactly
# what gets committed.
fullyStaged() {
  local file ok=0
  while IFS= read -r -d '' file; do
    if ! git diff --quiet -- "$file"; then
      echo "check: $file has unstaged changes; stage or stash them" >&2
      ok=1
    fi
  done < <(git diff --cached --name-only -z --diff-filter=ACMR)
  return $ok
}

readonly SHELL_FILES=('*.sh' 'scripts/hooks/*')
hasStack=false
if [[ -f scripts/stack.sh ]]; then
  # shellcheck source=/dev/null
  source scripts/stack.sh
  hasStack=true
fi

if [[ $mode == staged ]]; then
  step "staged files only" fullyStaged
  step "guard" scripts/guard.sh --staged
else
  step "guard" scripts/guard.sh --all
fi
step "ruff format" onFiles '*.py' -- $TOOLS/ruff format --check
step "ruff check" onFiles '*.py' -- $TOOLS/ruff check
step "shfmt" onFiles "${SHELL_FILES[@]}" -- $TOOLS/shfmt -d
step "shellcheck" onFiles "${SHELL_FILES[@]}" -- $TOOLS/shellcheck
step "rumdl" onFiles '*.md' -- $TOOLS/rumdl check --no-cache
if $hasStack; then
  stackLint
  if [[ $mode == full ]]; then
    stackFull
  fi
fi

if ((${#failed[@]})); then
  echo "check: FAILED:$(printf ' %s;' "${failed[@]}")" >&2
  exit 1
fi
if ((${#notRun[@]})); then
  echo "check: passed, but NOT RUN here:$(printf ' %s;' "${notRun[@]}")"
  exit 0
fi
echo "check: all passed"
